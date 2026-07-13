import logging
from typing import List, Optional
from decimal import Decimal
import pandas as pd
import pandas_ta as ta
import uuid

from backend.models.market import MarketData
from backend.models.signal import Signal
from backend.core.config import settings

logger = logging.getLogger(__name__)

class SignalGenerator:
    """
    Advanced Confluence Engine for signal generation.
    Requires agreement between multiple technical indicators (RSI, EMA, MACD).
    """

    def generate_signal(self, pair_name: str, recent_data: List[MarketData]) -> Optional[Signal]:
        """
        Analyzes recent data and returns a Signal if confluence is detected.
        """
        if len(recent_data) < 30: # Need enough data for MACD and EMAs
            return None

        # Convert to Pandas DataFrame
        df = pd.DataFrame([
            {"time": d.captured_at, "close": float(d.price)} 
            for d in recent_data
        ])
        
        # Calculate Indicators using pandas-ta
        df['RSI'] = df.ta.rsi(length=14)
        df['EMA_20'] = df.ta.ema(length=20)
        df['EMA_50'] = df.ta.ema(length=50)
        macd = df.ta.macd()
        df = pd.concat([df, macd], axis=1)
        
        last_row = df.iloc[-1]
        prev_row = df.iloc[-2]
        
        current_price = Decimal(str(last_row['close']))
        
        signal_type = None
        reasons = []
        
        # --- BULLISH CONFLUENCE ---
        # 1. RSI Oversold (< 35)
        # 2. Price > EMA 20 (Strong short-term momentum)
        # 3. MACD Histogram is positive or turning positive
        if last_row['RSI'] < 35 and last_row['close'] > last_row['EMA_20']:
            if last_row['MACDh_12_26_9'] > prev_row['MACDh_12_26_9']:
                signal_type = "long"
                reasons.append(f"RSI Oversold ({last_row['RSI']:.1f})")
                reasons.append("Positive EMA_20 breakout")
                reasons.append("Bullish MACD momentum")

        # --- BEARISH CONFLUENCE ---
        # 1. RSI Overbought (> 65)
        # 2. Price < EMA 20
        # 3. MACD Histogram is negative or turning negative
        elif last_row['RSI'] > 65 and last_row['close'] < last_row['EMA_20']:
            if last_row['MACDh_12_26_9'] < prev_row['MACDh_12_26_9']:
                signal_type = "short"
                reasons.append(f"RSI Overbought ({last_row['RSI']:.1f})")
                reasons.append("Negative EMA_20 breakout")
                reasons.append("Bearish MACD momentum")

        if signal_type:
            tp_multiplier = Decimal("1.03") if signal_type == "long" else Decimal("0.97")
            sl_multiplier = Decimal("0.985") if signal_type == "long" else Decimal("1.015")
            
            return Signal(
                id=uuid.uuid4(),
                pair_name=pair_name,
                signal_type=signal_type,
                entry_price=current_price,
                target_price=current_price * tp_multiplier,
                stop_loss=current_price * sl_multiplier,
                confidence_score=0.85, # Higher confidence due to confluence
                reasoning=" + ".join(reasons),
                model_version="Sentinel_v1.1_Confluence",
                status="active",
                min_tier_required="free"
            )
            
        return None
