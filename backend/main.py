from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from backend.core.config import settings
from backend.models.database import get_db
from backend.models.signal import Signal
from backend.models.user import User
from backend.services.tier_service import TierService
from backend.services.ingestion_service import IngestionService
from backend.services.signal_generator import SignalGenerator
from backend.services.evaluation_service import EvaluationService
from backend.services.analytics_service import AnalyticsService

import asyncio
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start background evaluation loop
    task = asyncio.create_with_task_group if False else asyncio.create_task(evaluation_loop())
    yield
    task.cancel()

async def evaluation_loop():
    """
    Background loop to evaluate signals every 30 seconds.
    """
    while True:
        try:
            # We need a new session for each loop iteration
            from backend.models.database import SessionLocal
            db = SessionLocal()
            try:
                evaluator = EvaluationService(db)
                await evaluator.evaluate_active_signals()
            finally:
                db.close()
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Error in evaluation loop: {e}")
        
        await asyncio.sleep(30) # 30 seconds as approved

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan
)

@app.get("/health")
async def health_check():
    return {
        "status": "online",
        "app": settings.app_name,
        "version": "1.1"
    }

@app.get("/api/v1/signals")
async def get_signals(user_id: str, db: Session = Depends(get_db)):
    """
    Fetch signals with tier-gating logic applied.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        # Fallback for demo/testing if user doesn't exist
        user = User(subscription_tier="free")
        
    signals = db.query(Signal).filter(Signal.status == "active").all()
    
    visible_signals = []
    for signal in signals:
        if TierService.can_view_signal(user, signal):
            visible_signals.append(signal)
        else:
            # Optionally return "Locked" placeholder
            pass
            
    return visible_signals

@app.get("/api/v1/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Global performance analytics."""
    return AnalyticsService.get_global_stats(db)

@app.post("/api/v1/debug/scan")
async def debug_scan(pair: str = "BTC/USDT", db: Session = Depends(get_db)):
    """
    Manual trigger for data ingestion and signal generation (Debug only).
    """
    ingestion = IngestionService(db)
    generator = SignalGenerator()
    
    # 1. Fetch latest data
    market_entry = await ingestion.fetch_ticker(pair)
    if not market_entry:
        raise HTTPException(status_code=500, detail="Failed to fetch market data")
        
    # 2. Get recent history for analysis
    from backend.models.market import MarketData
    recent_data = db.query(MarketData).filter(MarketData.pair_name == pair).order_by(MarketData.captured_at.desc()).limit(20).all()
    recent_data.reverse() # Analysis needs chronological order
    
    # 3. Analyze and Generate
    new_signal = generator.generate_signal(pair, recent_data)
    if new_signal:
        db.add(new_signal)
        db.commit()
        db.refresh(new_signal)
        return {"message": "Signal generated", "signal": new_signal}
        
    return {"message": "Scan complete, no signal triggered", "rsi": generator.analyze_rsi([float(d.price) for d in recent_data])}

@app.post("/api/v1/debug/evaluate")
async def debug_evaluate(db: Session = Depends(get_db)):
    """Manual trigger for evaluation (Debug only)."""
    evaluator = EvaluationService(db)
    await evaluator.evaluate_active_signals()
    return {"message": "Evaluation complete"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
