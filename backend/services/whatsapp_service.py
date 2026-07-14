import logging
from twilio.rest import Client
from backend.core.config import settings

logger = logging.getLogger("sentinel.whatsapp")

class WhatsAppService:
    """
    Service for sending trading signals via Twilio WhatsApp API.
    """
    def __init__(self):
        self.enabled = bool(settings.twilio_account_sid and settings.twilio_auth_token)
        if self.enabled:
            self.client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        else:
            self.client = None

    async def send_signal(self, to_number: str, pair: str, signal_type: str, entry: float, tp: float, sl: float, reasoning: str):
        """
        Formats and sends a high-quality trading signal via WhatsApp.
        """
        emoji = "🚀" if signal_type == "long" else "📉"
        message = (
            f"*SENTINEL ZERO SIGNAL* {emoji}\n\n"
            f"*Asset:* {pair}\n"
            f"*Action:* {signal_type.upper()}\n\n"
            f"*Entry:* {entry:,.2f}\n"
            f"*Target (TP):* {tp:,.2f}\n"
            f"*Stop Loss (SL):* {sl:,.2f}\n\n"
            f"*Intelligence:* {reasoning}\n\n"
            f"_Not financial advice._"
        )

        if not self.enabled:
            logger.info(f"WhatsApp Mock to {to_number}:\n{message}")
            return True

        try:
            self.client.messages.create(
                from_=settings.twilio_whatsapp_from,
                body=message,
                to=f"whatsapp:{to_number}"
            )
            logger.info(f"WhatsApp alert sent to {to_number} for {pair}")
            return True
        except Exception as e:
            logger.error(f"Failed to send WhatsApp alert: {e}")
            return False

    async def send_win_alert(self, to_number: str, pair: str, pnl: float):
        """Sends a celebration message on TP hit."""
        message = (
            f"✅ *SENTINEL ZERO WIN*\n\n"
            f"{pair} hit Target Price!\n"
            f"*Profit:* +{pnl:.2f}% 🚀💰"
        )
        
        if not self.enabled:
            logger.info(f"WhatsApp Win Mock to {to_number}:\n{message}")
            return True

        try:
            self.client.messages.create(
                from_=settings.twilio_whatsapp_from,
                body=message,
                to=f"whatsapp:{to_number}"
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send WhatsApp win alert: {e}")
            return False
