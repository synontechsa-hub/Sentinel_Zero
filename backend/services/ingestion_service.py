import ccxt
import logging
from sqlalchemy.orm import Session
from backend.models.market import MarketData
from backend.core.config import settings

logger = logging.getLogger(__name__)

import asyncio

class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        # Initialize exchange connections (Public API)
        self.exchanges = {}
        for exchange_id in settings.exchange_list:
            try:
                exchange_class = getattr(ccxt, exchange_id)
                self.exchanges[exchange_id] = exchange_class()
                # Set a polite timeout for the public API
                self.exchanges[exchange_id].timeout = 10000 
            except Exception as e:
                logger.error(f"Failed to initialize exchange {exchange_id}: {e}")

    async def fetch_ticker(self, pair: str, exchange_id: str = "binance", retries: int = 3):
        exchange = self.exchanges.get(exchange_id)
        if not exchange:
            return None
            
        for attempt in range(retries):
            try:
                # CCXT fetch_ticker is usually synchronous, so run it in a worker thread
                ticker = await asyncio.to_thread(exchange.fetch_ticker, pair)
                
                # Create market data record
                market_entry = MarketData(
                    pair_name=pair,
                    price=ticker['last'],
                    volume_24h=ticker['quoteVolume']
                )
                
                self.db.add(market_entry)
                self.db.commit()
                self.db.refresh(market_entry)
                
                return market_entry
            except Exception as e:
                logger.warning(f"Ingestion Attempt {attempt+1} failed for {pair}: {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(2 ** attempt) # Exponential backoff
                else:
                    logger.error(f"Max retries reached for {pair} on {exchange_id}")
                    return None
