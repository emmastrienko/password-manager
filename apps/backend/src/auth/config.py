from datetime import timedelta

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuthConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    JWT_SECRET: SecretStr = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_TTL: timedelta = timedelta(minutes=10)
    REFRESH_TOKEN_TTL: timedelta = timedelta(days=14)

    REFRESH_COOKIE_NAME: str = "pm_refresh"
    REFRESH_COOKIE_PATH: str = "/api/auth"
    REFRESH_COOKIE_SECURE: bool = True

    MAX_FAILED_LOGINS: int = 5
    LOCKOUT_DURATION: timedelta = timedelta(minutes=15)


auth_settings = AuthConfig()  # JWT_SECRET comes from the environment
