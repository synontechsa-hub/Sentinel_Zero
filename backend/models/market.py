from sqlalchemy import Column, String, DECIMAL, Float, TIMESTAMP, Integer
from sqlalchemy.sql import func
from backend.models.database import Base

class MarketData(Base):
    __tablename__ = "market_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    pair_name = Column(String(20), nullable=False, index=True)
    price = Column(DECIMAL, nullable=False)
    volume_24h = Column(DECIMAL, nullable=True)
    rsi_14 = Column(Float, nullable=True)
    sentiment_score = Column(Float, nullable=True)
    captured_at = Column(TIMESTAMP, server_default=func.now(), index=True)
