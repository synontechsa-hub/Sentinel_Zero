import json
import redis
import logging
from backend.core.config import settings

logger = logging.getLogger("sentinel.publisher")

class EventPublisher:
    """
    Service to publish events to Redis.
    Used by the Worker to notify the API process (WebSockets).
    """
    def __init__(self):
        try:
            self.redis_client = redis.from_url(settings.redis_url)
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None

    def publish_event(self, event_type: str, data: dict):
        if not self.redis_client:
            return
            
        message = {
            "type": event_type,
            "data": data
        }
        try:
            self.redis_client.publish("sentinel_events", json.dumps(message, default=str))
            logger.info(f"Published event: {event_type}")
        except Exception as e:
            logger.error(f"Failed to publish event: {e}")

publisher = EventPublisher()
