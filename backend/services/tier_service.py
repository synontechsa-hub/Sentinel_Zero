from datetime import datetime, timedelta
from typing import Optional
from backend.models.user import User
from backend.models.signal import Signal
from backend.core.config import settings

class TierService:
    @staticmethod
    def can_view_signal(user: User, signal: Signal) -> bool:
        """
        Logic to determine if a user can view a signal based on tier and created_at.
        Free users see signals with a delay defined in settings.
        """
        if user.subscription_tier in ["pro", "whale"]:
            return True
            
        # For free users, check min_tier_required of the signal
        if signal.min_tier_required == "free":
            # Check for delay
            delay = timedelta(minutes=settings.tier_delay_free)
            if datetime.utcnow() >= (signal.created_at + delay):
                return True
                
        return False

    @staticmethod
    def get_signal_visibility_time(user: User, signal: Signal) -> datetime:
        """Returns the timestamp when the signal becomes visible to this user."""
        if user.subscription_tier in ["pro", "whale"]:
            return signal.created_at
            
        return signal.created_at + timedelta(minutes=settings.tier_delay_free)
