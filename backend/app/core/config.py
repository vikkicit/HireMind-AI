"""Environment-based application configuration."""

from pathlib import Path
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve backend/.env reliably regardless of current working directory
_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a .env file."""

    # General application metadata
    app_name: str = "HireMind AI"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    # Allowed frontend origins (local development and production CORS)
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://hiremind-ai-vikkicit-2026.vercel.app",
    ]

    # Gemini AI configuration (load values from environment / backend/.env)
    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: float = 30.0

    # Placeholder environment variables for future steps (never hardcode secrets)
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
