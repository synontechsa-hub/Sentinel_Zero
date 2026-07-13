import logging
from typing import List, Dict
from decimal import Decimal
from datetime import datetime
import uuid

from backend.models.market import MarketData
from backend.models.signal import Signal
from backend.core.config import settings

logger = logging.getLogger(__name__)

class SignalGenerator:
    """
    Core engine for analyzing market data and generating trading signals.
    Initially focuses on deterministic Technical Analysis (RSI, EMA).
    """

    @staticmethod
    def analyze_rsi(prices: List[float], period: int = 14) -> float:
        """Simple RSI calculation logic."""
        if len(prices) < period + 1:
            return 50.0 # Neutral
            
        gains = []
        losses = []
        for i in range(1, len(prices)):
            diff = prices[i] - prices[i-1]
            if diff > 0:
                gains.append(diff)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(diff))
                
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100.0
            
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def generate_signal(self, pair_name: str, recent_data: List[MarketData]) -> Signal:
        """
        Analyzes recent snapshots and returns a Signal object if criteria are met.
        """
        if not recent_data or len(recent_data) < 5:
            return None

        prices = [float(d.price) for d in recent_data]
        current_price = Decimal(str(prices[-1]))
        
        # Simple Logic: RSI-based
        rsi = self.analyze_rsi(prices)
        
        signal_type = None
        reasoning = ""
        confidence = 0.0
        
        if rsi < 30:
            signal_type = "long"
            reasoning = f"Oversold condition detected (RSI: {rsi:.2f}). Potential bullish reversal."
            confidence = 0.75
        elif rsi > 70:
            signal_type = "short"
            reasoning = f"Overbought condition detected (RSI: {rsi:.2f}). Potential bearish correction."
            confidence = 0.75

        if signal_type:
            # Calculate basic TP/SL (e.g., 2% TP, 1% SL)
            tp_multiplier = Decimal("1.02") if signal_type == "long" else Decimal("0.98")
            sl_multiplier = Decimal("0.99") if signal_type == "long" else Decimal("1.01")
            
            return Signal(
                id=uuid.uuid4(),
                pair_name=pair_name,
                signal_type=signal_type,
                entry_price=current_price,
                target_price=current_price * tp_multiplier,
                stop_loss=current_price * sl_multiplier,
                confidence_score=confidence,
                reasoning=reasoning,
                model_version="Sentinel_v1.0_RSI",
                status="active",
                min_tier_required="free" # Default to free for initial testing
            )
            
        return None
