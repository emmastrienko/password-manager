"""Password hashing and token primitives. No database access here."""

import hashlib
import secrets
import uuid
from dataclasses import dataclass

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from src.auth.config import auth_settings
from src.auth.constants import ACCESS_TOKEN_TYPE
from src.auth.exceptions import InvalidToken
from src.auth.password_rules import normalize
from src.utils import utcnow

_hasher = PasswordHasher()

# Verified against when a login does not exist, so response time does not reveal valid logins.
DUMMY_PASSWORD_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(normalize(password))


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, normalize(password))
    except (VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


@dataclass(frozen=True, slots=True)
class AccessTokenClaims:
    user_id: uuid.UUID
    token_version: int


def create_access_token(user_id: uuid.UUID, token_version: int) -> str:
    now = utcnow()
    payload = {
        "sub": str(user_id),
        "ver": token_version,
        "type": ACCESS_TOKEN_TYPE,
        "iat": now,
        "exp": now + auth_settings.ACCESS_TOKEN_TTL,
    }
    return jwt.encode(
        payload, auth_settings.JWT_SECRET.get_secret_value(), algorithm=auth_settings.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> AccessTokenClaims:
    try:
        payload = jwt.decode(
            token,
            auth_settings.JWT_SECRET.get_secret_value(),
            algorithms=[auth_settings.JWT_ALGORITHM],
            options={"require": ["sub", "ver", "type", "exp"]},
        )
        if payload["type"] != ACCESS_TOKEN_TYPE:
            raise InvalidToken
        return AccessTokenClaims(
            user_id=uuid.UUID(payload["sub"]), token_version=int(payload["ver"])
        )
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise InvalidToken from exc


def new_refresh_token() -> tuple[str, str]:
    """Return (raw token for the cookie, hash for the database)."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_refresh_token(raw)


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
