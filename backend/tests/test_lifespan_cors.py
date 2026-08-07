import pytest
from backend.main import run_periodic_scans
from unittest.mock import AsyncMock, patch

def test_cors_preflight_headers(client):
    # Send OPTIONS request to test CORS middleware
    response = client.options(
        "/api/v1/signals",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        }
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") in ["*", "http://localhost:3000"]
    assert "GET" in response.headers.get("access-control-allow-methods", "")

@pytest.mark.asyncio
async def test_run_periodic_scans_execution(db_session, monkeypatch):
    # Mock settings.major_pairs to only scan a single mock pair
    monkeypatch.setattr("backend.core.config.settings.major_pairs", ["BTC/USDT"])
    
    # Mock ingestion service to return a dummy market entry
    from backend.models.market import MarketData
    mock_market = MarketData(pair_name="BTC/USDT", price=50000.0)
    
    mock_fetch = AsyncMock(return_value=mock_market)
    monkeypatch.setattr("backend.services.ingestion_service.IngestionService.fetch_ticker", mock_fetch)
    
    # Mock signal generator to avoid full technical math requirements
    mock_signal = AsyncMock(return_value=None)
    monkeypatch.setattr("backend.services.signal_generator.SignalGenerator.generate_signal", mock_signal)
    
    # Run a single loop iteration and exit by using a mocked asyncio.sleep that raises asyncio.CancelledError
    async def mock_sleep(seconds):
        raise asyncio.CancelledError()
        
    import asyncio
    monkeypatch.setattr(asyncio, "sleep", mock_sleep)
    
    # Execute scanner loop
    await run_periodic_scans()
    
    # Verify fetch_ticker was called
    mock_fetch.assert_called_once_with("BTC/USDT")
