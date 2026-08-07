import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    # App Settings
    app_name: str = "Sentinel Zero"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    
    # Database Settings
    database_url: str = "sqlite:///./sentinel_zero.db"
    test_database_url: str = "sqlite:///:memory:"
    redis_url: str = "redis://localhost:6379/0"
    
    # Exchange Settings
    exchange_list: List[str] = ["binance", "coinbase"]
    major_pairs: List[str] = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT"]
    
    # WhatsApp Settings (Twilio)
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886" # Sandbox number
    admin_phone_number: str = "" # For testing alerts
    
    # Tier Settings (Signal Delays in Minutes)
    tier_delay_free: int = 15
    tier_delay_pro: int = 0
    tier_delay_whale: int = 0

    # Pydantic will automatically read from .env if present
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"), 
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
