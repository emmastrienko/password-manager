import uuid
from datetime import timedelta

import jwt
import pytest

from src.auth import security
from src.auth.config import auth_settings
from src.auth.exceptions import InvalidToken
from src.utils import utcnow


def test_password_hash_round_trip() -> None:
    password_hash = security.hash_password("s3cret-password")

    assert password_hash.startswith("$argon2id$")
    assert security.verify_password(password_hash, "s3cret-password")
    assert not security.verify_password(password_hash, "wrong-password")


def test_verify_password_rejects_malformed_hash() -> None:
    assert not security.verify_password("not-a-hash", "anything")


def test_access_token_round_trip() -> None:
    user_id = uuid.uuid4()

    claims = security.decode_access_token(security.create_access_token(user_id, 3))

    assert claims.user_id == user_id
    assert claims.token_version == 3


def _encode(payload: dict[str, object], secret: str | None = None) -> str:
    key = secret or auth_settings.JWT_SECRET.get_secret_value()
    return jwt.encode(payload, key, algorithm=auth_settings.JWT_ALGORITHM)


@pytest.mark.parametrize(
    "token",
    [
        "garbage",
        _encode({"sub": str(uuid.uuid4()), "ver": 0, "type": "access", "exp": utcnow()}),
        _encode(
            {"sub": str(uuid.uuid4()), "ver": 0, "type": "access", "exp": utcnow() + timedelta(1)},
            secret="another-secret-that-is-long-enough-too",
        ),
        _encode(
            {"sub": str(uuid.uuid4()), "ver": 0, "type": "refresh", "exp": utcnow() + timedelta(1)}
        ),
        _encode({"sub": "not-a-uuid", "ver": 0, "type": "access", "exp": utcnow() + timedelta(1)}),
        _encode({"sub": str(uuid.uuid4()), "type": "access", "exp": utcnow() + timedelta(1)}),
    ],
    ids=["garbage", "expired", "wrong-secret", "wrong-type", "bad-subject", "no-version"],
)
def test_invalid_access_tokens_are_rejected(token: str) -> None:
    with pytest.raises(InvalidToken):
        security.decode_access_token(token)


def test_refresh_token_is_stored_as_hash() -> None:
    raw, token_hash = security.new_refresh_token()

    assert raw != token_hash
    assert security.hash_refresh_token(raw) == token_hash
    assert len(token_hash) == 64
