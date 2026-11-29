"""Authenticated encryption of secrets (AES-256-GCM). No database, no FastAPI.

Stored format, one bytea value: ``key_version (1 byte) ‖ nonce (12 bytes) ‖ ciphertext+tag``.

Every value is bound to a `context` (e.g. ``credential:<id>:password``) through GCM's
associated data, so a ciphertext copied into another row or field fails to decrypt
instead of silently revealing the wrong secret.
"""

import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.crypto.config import crypto_settings
from src.crypto.exceptions import DecryptionFailed

NONCE_BYTES = 12
_HEADER_BYTES = 1 + NONCE_BYTES


def _cipher(key_version: int) -> AESGCM:
    if key_version != crypto_settings.ENCRYPTION_KEY_VERSION:
        # Only one key is configured today; a key ring is added together with key rotation.
        raise DecryptionFailed(f"No key for version {key_version}")
    return AESGCM(crypto_settings.key)


def encrypt(plaintext: str, *, context: str) -> bytes:
    key_version = crypto_settings.ENCRYPTION_KEY_VERSION
    nonce = os.urandom(NONCE_BYTES)  # random 96-bit nonce: safe far beyond our volume
    ciphertext = _cipher(key_version).encrypt(nonce, plaintext.encode(), context.encode())
    return bytes([key_version]) + nonce + ciphertext


def decrypt(blob: bytes, *, context: str) -> str:
    if len(blob) <= _HEADER_BYTES:
        raise DecryptionFailed("Ciphertext is too short")
    key_version, nonce, ciphertext = blob[0], blob[1:_HEADER_BYTES], blob[_HEADER_BYTES:]
    try:
        return _cipher(key_version).decrypt(nonce, ciphertext, context.encode()).decode()
    except InvalidTag as error:
        raise DecryptionFailed("Ciphertext was tampered with or belongs elsewhere") from error


def key_version_of(blob: bytes) -> int:
    """For future re-encryption jobs: which key a stored value was written with."""
    return blob[0]
