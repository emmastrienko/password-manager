import uuid
from typing import Self

from pydantic import Field, model_validator

from src.passwords.constants import DEFAULT_SYMBOLS
from src.schemas import CustomModel


class PasswordPolicy(CustomModel):
    """Rules for generated passwords. Sources will store one of these per site."""

    length: int = Field(default=20, ge=8, le=128)
    lowercase: bool = True
    uppercase: bool = True
    digits: bool = True
    symbols: bool = True
    symbol_set: str = Field(default=DEFAULT_SYMBOLS, min_length=1, max_length=64)
    exclude_ambiguous: bool = False

    @model_validator(mode="after")
    def check_consistency(self) -> Self:
        enabled = sum((self.lowercase, self.uppercase, self.digits, self.symbols))
        if enabled == 0:
            raise ValueError("At least one character class must be enabled")
        if self.length < enabled:
            raise ValueError("Length is shorter than the number of required character classes")
        if self.symbols and any(c.isalnum() or c.isspace() for c in self.symbol_set):
            raise ValueError("symbol_set may contain only punctuation characters")
        return self


class GenerateRequest(CustomModel):
    """Either an explicit policy, or a source whose policy to use; neither = defaults."""

    policy: PasswordPolicy | None = None
    source_id: uuid.UUID | None = None


class GeneratedPassword(CustomModel):
    password: str
