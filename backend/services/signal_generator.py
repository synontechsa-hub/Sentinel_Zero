import logging
from typing import List, Optional
from decimal import Decimal
import pandas as pd
import uuid

from backend.models.market import MarketData
from backend.models.signal import Signal
from backend.core.config import settings

logger = logging.getLogger(__name__)

from backend.services.sentiment_service import SentimentService
from backend.services.event_publisher import publisher
from backend.services.notification_service import NotificationService

class SignalGenerator:
    """
    Advanced Confluence Engine for signal generation.
    Requires agreement between technical indicators and global news sentiment.
    """
    def __init__(self):
        self.sentiment_service = SentimentService()
        self.notification_service = NotificationService()

    async def generate_signal(self, pair_name: str, recent_data: List[MarketData]) -> Optional[Signal]:
        """
        Analyzes recent data and returns a Signal if confluence is detected.
        """
        if len(recent_data) < 30:
            return None

        # 1. Technical Analysis
        df = pd.DataFrame([
            {"time": d.captured_at, "close": float(d.price)} 
            for d in recent_data
        ])

        # RSI (14)
        delta = df['close'].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, 1e-10)
        df['RSI'] = 100 - (100 / (1 + rs))

        # EMA (20)
        df['EMA_20'] = df['close'].ewm(span=20, adjust=False).mean()

        # MACD Histogram (12, 26, 9)
        ema_12 = df['close'].ewm(span=12, adjust=False).mean()
        ema_26 = df['close'].ewm(span=26, adjust=False).mean()
        macd_line = ema_12 - ema_26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        df['MACDh_12_26_9'] = macd_line - signal_line
        
        last_row = df.iloc[-1]
        prev_row = df.iloc[-2]
        current_price = Decimal(str(last_row['close']))
        
        signal_type = None
        reasons = []
        
        # Bullish Technical setup
        if (last_row['RSI'] < 40 or last_row['close'] > last_row['EMA_20']) and last_row['MACDh_12_26_9'] > prev_row['MACDh_12_26_9']:
            signal_type = "long"
            reasons.append(f"Tech: Bullish RSI/EMA/MACD")

        # Bearish Technical setup
        elif (last_row['RSI'] > 60 or last_row['close'] < last_row['EMA_20']) and last_row['MACDh_12_26_9'] < prev_row['MACDh_12_26_9']:
            signal_type = "short"
            reasons.append(f"Tech: Bearish RSI/EMA/MACD")

        if not signal_type:
            return None

        # 2. Sentiment Verification (Strict Cancellation)
        sentiment_score = await self.sentiment_service.get_pair_sentiment(pair_name)
        
        if signal_type == "long":
            if sentiment_score < 0.3: # Needs at least 0.3 Bullish conviction
                logger.info(f"Signal CANCELLED for {pair_name}: Bullish Tech but Neutral/Bearish Sentiment ({sentiment_score:.2f})")
                return None
            reasons.append(f"Sentiment: Bullish ({sentiment_score:.2f})")
            
        elif signal_type == "short":
            if sentiment_score > -0.3: # Needs at least -0.3 Bearish conviction
                logger.info(f"Signal CANCELLED for {pair_name}: Bearish Tech but Neutral/Bullish Sentiment ({sentiment_score:.2f})")
                return None
            reasons.append(f"Sentiment: Bearish ({sentiment_score:.2f})")

        # 3. Final Signal Creation
        tp_multiplier = Decimal("1.03") if signal_type == "long" else Decimal("0.97")
        sl_multiplier = Decimal("0.985") if signal_type == "long" else Decimal("1.015")
        
        signal = Signal(
            id=uuid.uuid4(),
            pair_name=pair_name,
            signal_type=signal_type,
            entry_price=current_price,
            target_price=current_price * tp_multiplier,
            stop_loss=current_price * sl_multiplier,
            confidence_score=0.92, # Premium confidence due to Confluence + Sentiment
            reasoning=" + ".join(reasons),
            model_version="Sentinel_v2.0_SentimentAware",
            status="active",
            min_tier_required="free"
        )
        
        # 4. Trigger Real-Time Alerts
        publisher.publish_event("new_signal", {
            "id": str(signal.id),
            "pair_name": signal.pair_name,
            "type": signal.signal_type,
            "price": float(signal.entry_price)
        })
        
        await self.notification_service.send_signal_alert(
            pair=signal.pair_name,
            signal_type=signal.signal_type,
            price=float(signal.entry_price),
            tp=float(signal.target_price),
            sl=float(signal.stop_loss),
            reasoning=signal.reasoning
        )
        
        return signal

    @staticmethod
    def analyze_rsi(prices: List[float]) -> float:
        """Helper to calculate current RSI for a list of close prices."""
        if len(prices) < 14:
            return 50.0
        df = pd.DataFrame({"close": prices})
        delta = df['close'].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, 1e-10)
        rsi = 100 - (100 / (1 + rs))
        val = rsi.iloc[-1]
        return round(float(val), 2) if not pd.isna(val) else 50.0
