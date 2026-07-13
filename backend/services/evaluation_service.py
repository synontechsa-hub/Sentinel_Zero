import logging
from datetime import datetime
from decimal import Decimal
from sqlalchemy.orm import Session
from backend.models.signal import Signal, SignalResult
from backend.models.market import MarketData

logger = logging.getLogger(__name__)

class EvaluationService:
    def __init__(self, db: Session):
        self.db = db

    async def evaluate_active_signals(self):
        """
        Check all active signals against the latest market price.
        Closes signals that hit Target Price or Stop Loss.
        """
        active_signals = self.db.query(Signal).filter(Signal.status == "active").all()
        
        for signal in active_signals:
            # Get latest price for this pair
            latest_data = self.db.query(MarketData).filter(
                MarketData.pair_name == signal.pair_name
            ).order_by(MarketData.captured_at.desc()).first()
            
            if not latest_data:
                continue
                
            current_price = latest_data.price
            outcome = None
            
            if signal.signal_type == "long":
                if current_price >= signal.target_price:
                    outcome = "hit_tp"
                elif current_price <= signal.stop_loss:
                    outcome = "hit_sl"
            elif signal.signal_type == "short":
                if current_price <= signal.target_price:
                    outcome = "hit_tp"
                elif current_price >= signal.stop_loss:
                    outcome = "hit_sl"
            
            # Check for expiry (24 hours as approved)
            if not outcome:
                duration = datetime.utcnow() - signal.created_at
                if duration.total_seconds() > 86400: # 24 Hours
                    outcome = "expired"
            
            if outcome:
                self._close_signal(signal, outcome, current_price)

    def _close_signal(self, signal: Signal, outcome: str, closing_price: Decimal):
        """Finalize the signal and record results."""
        signal.status = outcome
        
        # Calculate PnL %
        entry = signal.entry_price
        if signal.signal_type == "long":
            pnl_pct = ((closing_price - entry) / entry) * 100
        else:
            pnl_pct = ((entry - closing_price) / entry) * 100
            
        duration = datetime.utcnow() - signal.created_at
        
        result = SignalResult(
            signal_id=signal.id,
            outcome=outcome,
            pnl_pct=pnl_pct,
            duration_hours=duration.total_seconds() / 3600,
            closed_at=datetime.utcnow()
        )
        
        self.db.add(result)
        self.db.commit()
        logger.info(f"Signal {signal.id} ({signal.pair_name}) closed as {outcome} with {pnl_pct:.2f}% PnL")
