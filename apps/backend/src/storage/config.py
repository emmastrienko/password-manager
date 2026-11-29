from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class StorageConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    MEDIA_DIR: Path = Path("media")
    MAX_IMAGE_BYTES: int = 2 * 1024 * 1024


storage_settings = StorageConfig()
