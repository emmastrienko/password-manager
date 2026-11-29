from typing import Any

from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.constants import Environment


class Config(BaseSettings):
    """Global settings. Domain modules keep their own settings in `<module>/config.py`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: PostgresDsn
    ENVIRONMENT: Environment = Environment.PRODUCTION
    CORS_ORIGINS: list[str] = []
    APP_VERSION: str = "0.1.0"


settings = Config()


def fastapi_app_configs() -> dict[str, Any]:
    # Docs live under /api so they are reachable through the same nginx proxy as the API.
    configs: dict[str, Any] = {
        "title": "Password Manager API",
        "version": settings.APP_VERSION,
        "openapi_url": "/api/openapi.json",
        "docs_url": "/api/docs",
        "redoc_url": None,
    }
    if not settings.ENVIRONMENT.shows_docs:
        configs["openapi_url"] = None  # also disables /api/docs
    return configs
