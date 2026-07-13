import logging
import httpx
from typing import Optional
from backend.core.config import settings

logger = logging.getLogger(__name__)

class SentimentService:
    """
    Service for fetching market sentiment from CryptoPanic API.
    """
    def __init__(self):
        self.api_url = "https://cryptopanic.com/api/v1/posts/"
        self.api_key = getattr(settings, "cryptopanic_api_key", None)

    async def get_pair_sentiment(self, pair: str) -> float:
        """
        Returns a normalized sentiment score between -1.0 and 1.0.
        0.0 is neutral.
        """
        if not self.api_key:
            return 0.0 # Placeholder/Neutral
            
        try:
            # Example API call (simplified logic)
            # In production, we'd filter by 'currencies' and aggregate community votes
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.api_url, 
                    params={"auth_token": self.api_key, "currencies": pair.split('/')[0]}
                )
                if response.status_code == 200:
                    data = response.json()
                    # Placeholder aggregation logic:
                    # In a real engine, we'd loop through posts and count 'bullish' vs 'bearish' votes
                    return 0.5 # Example: Positive news detected
                return 0.0
        except Exception as e:
            logger.error(f"Error fetching sentiment for {pair}: {e}")
            return 0.0
