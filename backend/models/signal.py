import uuid
from sqlalchemy import Column, String, DECIMAL, Float, TIMESTAMP, ForeignKey, TEXT
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from backend.models.database import Base

class Signal(Base):
    __tablename__ = "signals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pair_name = Column(String(20), nullable=False, index=True)
    signal_type = Column(String(10), nullable=False) # long or short
    entry_price = Column(DECIMAL, nullable=False)
    target_price = Column(DECIMAL, nullable=True)
    stop_loss = Column(DECIMAL, nullable=True)
    confidence_score = Column(Float, default=0.0)
    model_version = Column(String(50), nullable=True)
    reasoning = Column(TEXT, nullable=True)
    status = Column(String(20), default="active", index=True) # active, hit_tp, hit_sl, expired
    min_tier_required = Column(String(50), default="free")
    created_at = Column(TIMESTAMP, server_default=func.now(), index=True)

class SignalResult(Base):
    __tablename__ = "signal_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    signal_id = Column(UUID(as_uuid=True), ForeignKey("signals.id"), unique=True, nullable=False, index=True)
    outcome = Column(String(20), nullable=False) # hit_tp, hit_sl, expired
    pnl_pct = Column(DECIMAL, nullable=True)
    duration_hours = Column(Float, nullable=True)
    closed_at = Column(TIMESTAMP, server_default=func.now())
