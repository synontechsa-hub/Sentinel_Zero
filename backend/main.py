import uuid
import asyncio
from contextlib import asynccontextmanager
from typing import List
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.websocket_manager import manager
import logging
import os
from backend.models.database import get_db, SessionLocal
from backend.models.market import MarketData
from backend.models.signal import Signal
from backend.models.user import User
from backend.services.tier_service import TierService
from backend.services.ingestion_service import IngestionService
from backend.services.signal_generator import SignalGenerator
from backend.services.evaluation_service import EvaluationService
from backend.services.analytics_service import AnalyticsService

logger = logging.getLogger("sentinel.main")

from backend.routers import auth

async def run_periodic_scans():
    scanner_logger = logging.getLogger("sentinel.scanner")
    scanner_logger.info("Background scanner task started.")
    scan_interval = int(os.getenv("SCAN_INTERVAL_SECONDS", "300"))
    try:
        while True:
            db = SessionLocal()
            try:
                ingestion = IngestionService(db)
                generator = SignalGenerator()
                
                scanner_logger.info("Executing scheduled market scan...")
                for pair in settings.major_pairs:
                    try:
                        # 1. Fetch latest data
                        market_entry = await ingestion.fetch_ticker(pair)
                        if not market_entry:
                            scanner_logger.warning(f"Scanner: Failed to fetch market data for {pair}")
                            continue
                            
                        # 2. Get recent history
                        recent_data = db.query(MarketData).filter(
                            MarketData.pair_name == pair
                        ).order_by(MarketData.captured_at.desc()).limit(40).all()
                        recent_data.reverse()
                        
                        # 3. Analyze and generate signals
                        new_signal = await generator.generate_signal(pair, recent_data)
                        if new_signal:
                            db.add(new_signal)
                            db.commit()
                            db.refresh(new_signal)
                            scanner_logger.info(f"Scanner: Signal generated for {pair}: {new_signal.signal_type} at {new_signal.entry_price}")
                    except Exception as e:
                        scanner_logger.error(f"Scanner: Error scanning pair {pair}: {e}")
            except Exception as e:
                scanner_logger.error(f"Scanner error during scan pass: {e}")
            finally:
                db.close()
                
            await asyncio.sleep(scan_interval)
    except asyncio.CancelledError:
        scanner_logger.info("Background scanner task cancelled.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start Redis WebSocket Listener
    ws_task = asyncio.create_task(manager.setup_redis_listener(settings.redis_url))
    # Start Background Scanner Task
    scanner_task = asyncio.create_task(run_periodic_scans())
    yield
    ws_task.cancel()
    scanner_task.cancel()

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.websocket("/ws/signals")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

app.include_router(auth.router, prefix=settings.api_v1_prefix)

@app.get("/")
async def root():
    return {"message": "Welcome to Sentinel Zero API"}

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
    try:
        query_id = uuid.UUID(user_id)
    except (ValueError, TypeError):
        query_id = user_id
        
    user = db.query(User).filter(User.id == query_id).first()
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
    recent_data = db.query(MarketData).filter(MarketData.pair_name == pair).order_by(MarketData.captured_at.desc()).limit(40).all()
    recent_data.reverse() # Analysis needs chronological order
    
    # 3. Analyze and Generate
    new_signal = await generator.generate_signal(pair, recent_data)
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
