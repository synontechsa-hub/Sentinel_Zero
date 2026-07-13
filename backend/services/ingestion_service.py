import ccxt
import logging
from sqlalchemy.orm import Session
from backend.models.market import MarketData
from backend.core.config import settings

logger = logging.getLogger(__name__)

class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        # Initialize exchange connections (Public API)
        self.exchanges = {}
        for exchange_id in settings.exchange_list:
            try:
                exchange_class = getattr(ccxt, exchange_id)
                self.exchanges[exchange_id] = exchange_class()
            except Exception as e:
                logger.error(f"Failed to initialize exchange {exchange_id}: {e}")

    async def fetch_ticker(self, pair: str, exchange_id: str = "binance"):
        exchange = self.exchanges.get(exchange_id)
        if not exchange:
            return None
            
        try:
            ticker = exchange.fetch_ticker(pair)
            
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
            logger.error(f"Error fetching ticker for {pair} on {exchange_id}: {e}")
            return None
