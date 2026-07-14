import asyncio
import logging
import signal
import sys
from backend.models.database import SessionLocal
from backend.services.evaluation_service import EvaluationService
from backend.services.maintenance_service import MaintenanceService
from backend.services.ingestion_service import IngestionService
from backend.services.signal_generator import SignalGenerator
from backend.services.event_publisher import publisher
from backend.core.config import settings

# Configure logging for the worker
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("sentinel.worker")

class SentinelWorker:
    def __init__(self):
        self.running = True

    async def run(self):
        logger.info("Sentinel Zero Evaluation Worker started")
        loop_count = 0
        while self.running:
            try:
                db = SessionLocal()
                try:
                    # 1. Ingestion & Analysis for Major Pairs
                    ingestion = IngestionService(db)
                    generator = SignalGenerator()
                    for pair in settings.major_pairs:
                        # Fetch latest data
                        market_entry = await ingestion.fetch_ticker(pair)
                        if market_entry:
                            # Analyze and Generate if confluence exists
                            from backend.models.market import MarketData
                            recent_data = db.query(MarketData).filter(
                                MarketData.pair_name == pair
                            ).order_by(MarketData.captured_at.desc()).limit(30).all()
                            recent_data.reverse()
                            
                            new_signal = await generator.generate_signal(pair, recent_data)
                            if new_signal:
                                db.add(new_signal)
                                db.commit()
                                logger.info(f"Worker: Generated new signal for {pair}")

                    # 2. Evaluate Active Signals (Every 30s)
                    evaluator = EvaluationService(db)
                    await evaluator.evaluate_active_signals()
                    
                    # 3. Run Maintenance (Every Hour)
                    if loop_count % 120 == 0:
                        maintenance = MaintenanceService(db)
                        maintenance.prune_old_market_data(days=30)
                finally:
                    db.close()
            except Exception as e:
                logger.error(f"Error in worker heartbeat: {e}")
            
            loop_count += 1
            await asyncio.sleep(30)

    def stop(self, *args):
        logger.info("Shutting down worker...")
        self.running = False

if __name__ == "__main__":
    worker = SentinelWorker()
    
    # Handle graceful shutdown
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    # Simple signal handling for Windows compatibility
    try:
        loop.run_until_complete(worker.run())
    except KeyboardInterrupt:
        worker.stop()
    finally:
        loop.close()
