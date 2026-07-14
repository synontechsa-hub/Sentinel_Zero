import pytest
from backend.services.whatsapp_service import WhatsAppService

@pytest.mark.asyncio
async def test_whatsapp_signal_format():
    service = WhatsAppService()
    # Mock parameters
    pair = "BTC/USDT"
    signal_type = "long"
    entry = 65000.0
    tp = 67000.0
    sl = 64000.0
    reasoning = "Tech: Bullish RSI + Sentiment: Bullish 0.45"
    
    # We verify it doesn't crash during formatting
    # Since it's in mock mode (no API keys), it will just log
    result = await service.send_signal(
        to_number="+123456789",
        pair=pair,
        signal_type=signal_type,
        entry=entry,
        tp=tp,
        sl=sl,
        reasoning=reasoning
    )
    
    assert result is True

@pytest.mark.asyncio
async def test_whatsapp_win_format():
    service = WhatsAppService()
    result = await service.send_win_alert(
        to_number="+123456789",
        pair="ETH/USDT",
        pnl=5.25
    )
    assert result is True
