import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    # App Settings
    app_name: str = "Sentinel Zero"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    
    # Database Settings
    # Defaulting to local sentinel_zero DB as requested
    database_url: str = os.getenv("DATABASE_URL", "postgresql://postgres:(1tchy)Scrott@localhost:5432/sentinel_zero")
    
    # Exchange Settings
    # CCXT will use these for public data; keys optional for now
    exchange_list: List[str] = ["binance", "coinbase"]
    
    # Tier Settings (Signal Delays in Minutes)
    tier_delay_free: int = 15
    tier_delay_pro: int = 0
    tier_delay_whale: int = 0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
