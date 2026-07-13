from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.models.signal import SignalResult

class AnalyticsService:
    @staticmethod
    def get_global_stats(db: Session):
        """
        Calculates win-rate and total PnL across all closed signals.
        """
        total_signals = db.query(SignalResult).count()
        if total_signals == 0:
            return {
                "active_signals": 0,
                "win_rate": "0%",
                "total_pnl": "0.0%"
            }
            
        wins = db.query(SignalResult).filter(SignalResult.outcome == "hit_tp").count()
        win_rate = (wins / total_signals) * 100
        
        total_pnl = db.query(func.sum(SignalResult.pnl_pct)).scalar() or 0.0
        
        from backend.models.signal import Signal
        active_count = db.query(Signal).filter(Signal.status == "active").count()
        
        return {
            "active_signals": active_count,
            "win_rate": f"{win_rate:.0f}%",
            "total_pnl": f"{'+' if total_pnl > 0 else ''}{total_pnl:.1f}%"
        }
