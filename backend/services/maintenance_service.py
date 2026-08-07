import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from backend.models.market import MarketData

logger = logging.getLogger(__name__)

class MaintenanceService:
    def __init__(self, db: Session):
        self.db = db

    def prune_old_market_data(self, days: int = 30):
        """
        Removes raw market snapshots older than the specified days to prevent DB bloat.
        """
        threshold = datetime.now(timezone.utc) - timedelta(days=days)
        try:
            count = self.db.query(MarketData).filter(
                MarketData.captured_at < threshold
            ).delete()
            self.db.commit()
            if count > 0:
                logger.info(f"Maintenance: Pruned {count} old market data records (older than {days} days)")
            return count
        except Exception as e:
            self.db.rollback()
            logger.error(f"Maintenance Error during pruning: {e}")
            return 0
