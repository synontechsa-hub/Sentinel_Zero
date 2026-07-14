import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    # App Settings
    app_name: str = os.getenv("APP_NAME", "Sentinel Zero")
    debug: bool = os.getenv("DEBUG", "True").lower() == "true"
    api_v1_prefix: str = "/api/v1"
    
    # Database Settings
    database_url: str = os.getenv("DATABASE_URL")
    test_database_url: str = os.getenv("TEST_DATABASE_URL")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # Exchange Settings
    exchange_list: List[str] = ["binance", "coinbase"]
    major_pairs: List[str] = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT"]
    
    # WhatsApp Settings (Twilio)
    twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "")
    twilio_whatsapp_from: str = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886") # Sandbox number
    admin_phone_number: str = os.getenv("ADMIN_PHONE_NUMBER", "") # For testing alerts
    
    # Tier Settings (Signal Delays in Minutes)
    tier_delay_free: int = int(os.getenv("TIER_DELAY_FREE", "15"))
    tier_delay_pro: int = int(os.getenv("TIER_DELAY_PRO", "0"))
    tier_delay_whale: int = int(os.getenv("TIER_DELAY_WHALE", "0"))

    # Pydantic will automatically read from .env if present
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
