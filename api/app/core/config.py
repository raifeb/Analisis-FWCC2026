"""Backend configuration settings using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CHESSPULSE API"
    app_version: str = "2.0.0"
    artifacts_dir: str = "artifacts/chess"
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173,"
        "http://localhost:3000,http://127.0.0.1:3000,"
        "https://fwcc-ui-2026.vercel.app,https://fwcc-2026.vercel.app"
    )
    rate_limit_per_minute: int = 240
    project_root: Path = Path(__file__).resolve().parents[3]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
