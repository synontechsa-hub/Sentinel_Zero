import logging
from typing import Dict, Any
from backend.core.config import settings

logger = logging.getLogger(__name__)

from backend.services.whatsapp_service import WhatsAppService

class NotificationService:
    """
    Service for sending push notifications via Firebase Cloud Messaging (FCM) and WhatsApp.
    """
    def __init__(self):
        self.enabled = getattr(settings, "fcm_enabled", False)
        self.whatsapp = WhatsAppService()

    async def send_signal_alert(self, pair: str, signal_type: str, price: float, tp: float = 0, sl: float = 0, reasoning: str = ""):
        """
        Sends alerts via all enabled channels.
        """
        # 1. FCM (Existing logic)
        title = f"🚀 New {signal_type.upper()} Signal!"
        body = f"{pair} entry at {price:.2f}."
        
        if not self.enabled:
            logger.info(f"FCM Mock: {title}")
        else:
            # FCM implementation logic here...
            pass

        # 2. WhatsApp (The new "Elite" channel)
        if settings.admin_phone_number:
            await self.whatsapp.send_signal(
                to_number=settings.admin_phone_number,
                pair=pair,
                signal_type=signal_type,
                entry=price,
                tp=tp,
                sl=sl,
                reasoning=reasoning
            )

    async def send_closure_alert(self, pair: str, outcome: str, pnl: float):
        """
        Sends closure alerts.
        """
        # 1. FCM
        if not self.enabled:
            logger.info(f"FCM Closure Mock: {pair} {outcome}")

        # 2. WhatsApp
        if outcome == "hit_tp" and settings.admin_phone_number:
            await self.whatsapp.send_win_alert(
                to_number=settings.admin_phone_number,
                pair=pair,
                pnl=pnl
            )
