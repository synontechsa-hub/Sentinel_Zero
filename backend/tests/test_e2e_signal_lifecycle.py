import pytest
import uuid
from datetime import datetime, timedelta
from backend.models.user import User
from backend.models.market import MarketData
from backend.models.signal import Signal, SignalResult

def test_signal_lifecycle_e2e(client, db_session):
    # 1. Setup - Create a mock user
    user_id = str(uuid.uuid4())
    user = User(id=user_id, email="test@example.com", subscription_tier="pro")
    db_session.add(user)
    db_session.commit()

    # 2. Ingestion & Analysis - Trigger debug scan for BTC/USDT
    # We first need some historical market data for RSI analysis
    for i in range(20):
        # Create a sequence that looks like an oversold condition (dropping price)
        price = 60000 - (i * 1000)
        market_data = MarketData(
            pair_name="BTC/USDT",
            price=price,
            captured_at=datetime.utcnow() - timedelta(minutes=20-i)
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
    free_user_id = str(uuid.uuid4())
    free_user = User(id=free_user_id, email="free@example.com", subscription_tier="free")
    db_session.add(free_user)
    db_session.commit()

    response = client.get(f"/api/v1/signals?user_id={free_user_id}")
    assert response.status_code == 200
    signals = response.json()
    assert not any(s["id"] == signal_id for s in signals)

    # 5. Evaluation - Mock price hit target and trigger evaluation
    # Get the signal to find the target price
    signal = db_session.query(Signal).filter(Signal.id == signal_id).first()
    
    # Add a market snapshot that hits the target price
    target_hit_data = MarketData(
        pair_name="BTC/USDT",
        price=signal.target_price + 100,
        captured_at=datetime.utcnow()
    )
    db_session.add(target_hit_data)
    db_session.commit()

    # Trigger evaluation
    response = client.post("/api/v1/debug/evaluate")
    assert response.status_code == 200

    # 6. Verification - Check if signal is closed and result recorded
    db_session.refresh(signal)
    assert signal.status == "hit_tp"
    
    result = db_session.query(SignalResult).filter(SignalResult.signal_id == signal_id).first()
    assert result is not None
    assert result.outcome == "hit_tp"
    assert result.pnl_pct > 0
