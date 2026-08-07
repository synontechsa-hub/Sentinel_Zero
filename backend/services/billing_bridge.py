import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.models.user import User

logger = logging.getLogger(__name__)

class BillingBridge:
    """
    Bridge service to integrate with Synonimity/Services/billing_service logic.
    Handles user tier updates and subscription expiration checks.
    """
    def __init__(self, db: Session):
        self.db = db

    def update_subscription(self, user_id: str, tier: str, provider: str, expires_at: datetime):
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"User {user_id} not found during billing update")
            return False
            
        user.subscription_tier = tier
        user.payment_provider = provider
        user.subscription_expires_at = expires_at
        
        self.db.commit()
        return True

    def check_expiration(self, user: User):
        if user.subscription_tier == "free":
            return True
            
        if user.subscription_expires_at:
            expires_at = user.subscription_expires_at.replace(tzinfo=timezone.utc) if user.subscription_expires_at.tzinfo is None else user.subscription_expires_at
            if datetime.now(timezone.utc) > expires_at:
                # Revert to free if expired
                user.subscription_tier = "free"
                self.db.commit()
                return False
            
        return True
