import base64
import binascii

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

KEY_BYTES = 32  # AES-256


class CryptoConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Base64 of 32 random bytes. Kept out of the database on purpose: a DB dump alone
    # must not be enough to read stored passwords.
    ENCRYPTION_KEY: SecretStr
    # Written into every ciphertext so a future key rotation can tell old data apart.
    ENCRYPTION_KEY_VERSION: int = Field(default=1, ge=1, le=255)

    @field_validator("ENCRYPTION_KEY")
    @classmethod
    def check_key(cls, value: SecretStr) -> SecretStr:
        try:
            raw = base64.urlsafe_b64decode(value.get_secret_value())
        except (binascii.Error, ValueError) as error:
            raise ValueError("ENCRYPTION_KEY must be base64") from error
        if len(raw) != KEY_BYTES:
            raise ValueError(f"ENCRYPTION_KEY must decode to {KEY_BYTES} bytes")
        return value

    @property
    def key(self) -> bytes:
        return base64.urlsafe_b64decode(self.ENCRYPTION_KEY.get_secret_value())


crypto_settings = CryptoConfig()
