import json
import asyncio
import logging
from typing import List
from fastapi import WebSocket
import redis.asyncio as redis

logger = logging.getLogger("sentinel.ws")

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.redis_client = None
        self.pubsub = None

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WS Client connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WS Client disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Broadcast a message to all connected clients."""
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception:
                dead_connections.append(connection)
        
        for dead in dead_connections:
            self.disconnect(dead)

    async def setup_redis_listener(self, redis_url: str):
        """
        Listen to Redis channel and broadcast events to all WS clients.
        This allows the Worker process to trigger WS updates in the API process.
        """
        try:
            self.redis_client = redis.from_url(redis_url)
            self.pubsub = self.redis_client.pubsub()
            await self.pubsub.subscribe("sentinel_events")
            
            logger.info("Redis WS Listener started on channel 'sentinel_events'")
            
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    event_data = json.loads(message["data"])
                    await self.broadcast(event_data)
        except Exception as e:
            logger.error(f"Redis WS Listener Error: {e}")

manager = ConnectionManager()
