"""CYBERNARRATIVE — Backend application configuration."""

from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database — default to SQLite for zero-config local dev
    database_url: str = "sqlite+aiosqlite:///./cybernarrative.db"
    database_url_sync: str = "sqlite:///./cybernarrative.db"

    # Redis (optional for MVP)
    redis_url: str = "redis://localhost:6379/0"

    # External APIs
    newsapi_key: str = ""
    openai_api_key: str = ""

    # App
    app_env: str = "development"
    app_secret_key: str = "change-me-in-production"
    cors_origins: str = "http://localhost:3000"

    # Ingestion intervals (seconds)
    gdelt_poll_interval_seconds: int = 900
    rss_poll_interval_seconds: int = 300

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
