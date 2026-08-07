import pytest
import uuid
from datetime import datetime, timedelta, timezone
from backend.models.user import User
from backend.models.market import MarketData
from backend.models.signal import Signal, SignalResult

from unittest.mock import AsyncMock

def test_signal_lifecycle_e2e(client, db_session, monkeypatch):
    # Mock sentiment to return bullish score for confluence test
    monkeypatch.setattr(
        "backend.services.sentiment_service.SentimentService.get_pair_sentiment",
        AsyncMock(return_value=0.5)
    )

    # Mock fetch_ticker to return deterministic data without network calls
    async def mock_fetch_ticker(self, pair, **kwargs):
        market_entry = MarketData(
            pair_name=pair,
            price=35000.0,
            captured_at=datetime.now(timezone.utc)
        )
        self.db.add(market_entry)
        self.db.commit()
        self.db.refresh(market_entry)
        return market_entry

    monkeypatch.setattr(
        "backend.services.ingestion_service.IngestionService.fetch_ticker",
        mock_fetch_ticker
    )

    # 1. Setup - Create a mock user
    user_id = uuid.uuid4()
    user = User(id=user_id, email="test@example.com", subscription_tier="pro")
    db_session.add(user)
    db_session.commit()

    # 2. Ingestion & Analysis - Trigger debug scan for BTC/USDT
    for i in range(35):
        price = 60000.0 - (i * 800.0) if i < 33 else 32000.0 + ((i - 32) * 1500.0)
        market_data = MarketData(
            pair_name="BTC/USDT",
            price=price,
            captured_at=datetime.now(timezone.utc) - timedelta(minutes=35-i)
        )
        db_session.add(market_data)
    db_session.commit()

    # Trigger scan
    response = client.post("/api/v1/debug/scan?pair=BTC/USDT")
    assert response.status_code == 200
    assert "Signal generated" in response.json()["message"]
    signal_id = response.json()["signal"]["id"]

    # 3. Retrieval - Verify signal appears in the feed for Pro user
    response = client.get(f"/api/v1/signals?user_id={user_id}")
    assert response.status_code == 200
    signals = response.json()
    assert any(s["id"] == signal_id for s in signals)

    # 4. Tier-Gating - Verify signal is HIDDEN for Free user (due to 15m delay)
    free_user_id = uuid.uuid4()
    free_user = User(id=free_user_id, email="free@example.com", subscription_tier="free")
    db_session.add(free_user)
    db_session.commit()

    response = client.get(f"/api/v1/signals?user_id={free_user_id}")
    assert response.status_code == 200
    signals = response.json()
    assert not any(s["id"] == signal_id for s in signals)

    # 5. Evaluation - Mock price hit target and trigger evaluation
    # Get the signal to find the target price
    signal_uuid = uuid.UUID(signal_id)
    signal = db_session.query(Signal).filter(Signal.id == signal_uuid).first()
    
    # Add a market snapshot that hits the target price
    target_hit_data = MarketData(
        pair_name="BTC/USDT",
        price=signal.target_price + 100,
        captured_at=datetime.now(timezone.utc)
    )
    db_session.add(target_hit_data)
    db_session.commit()

    # Trigger evaluation
    response = client.post("/api/v1/debug/evaluate")
    assert response.status_code == 200

    # 6. Verification - Check if signal is closed and result recorded
    db_session.refresh(signal)
    assert signal.status == "hit_tp"
    
    result = db_session.query(SignalResult).filter(SignalResult.signal_id == signal_uuid).first()
    assert result is not None
    assert result.outcome == "hit_tp"
    assert result.pnl_pct > 0
