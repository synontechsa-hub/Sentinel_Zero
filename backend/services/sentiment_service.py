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
            return 0.0
            
        try:
            currency = pair.split('/')[0]
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.api_url, 
                    params={
                        "auth_token": self.api_key, 
                        "currencies": currency,
                        "kind": "news",
                        "filter": "hot"
                    }
                )
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("results", [])
                    
                    if not results:
                        return 0.0
                    
                    total_score = 0.0
                    for post in results:
                        votes = post.get("votes", {})
                        # Calculate net sentiment for this post
                        bullish = votes.get("positive", 0) + votes.get("liked", 0) + votes.get("important", 0)
                        bearish = votes.get("negative", 0) + votes.get("disliked", 0)
                        
                        net = bullish - bearish
                        total = bullish + bearish
                        
                        if total > 0:
                            total_score += (net / total)
                            
                    return max(-1.0, min(1.0, total_score / len(results)))
                return 0.0
        except Exception as e:
            logger.error(f"Error fetching sentiment for {pair}: {e}")
            return 0.0
