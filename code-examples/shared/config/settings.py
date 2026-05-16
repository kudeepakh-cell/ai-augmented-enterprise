"""
Shared — config/settings.py
Centralized settings via pydantic-settings (reads from .env).
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # App
    app_env: str = "development"
    log_level: str = "INFO"

    # AI
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    ai_timeout: int = 30
    ai_max_retries: int = 3

    # Database
    database_url: str = "postgresql://localhost:5432/aibook"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Rate limiting
    rate_limit_per_minute: int = 60

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
