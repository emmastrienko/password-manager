import pytest

from src.crypto import service as crypto
from src.crypto.config import CryptoConfig, crypto_settings
from src.crypto.exceptions import DecryptionFailed


def test_round_trip_with_unicode() -> None:
    blob = crypto.encrypt("пароль 🔑 with spaces ", context="credential:1:password")

    assert crypto.decrypt(blob, context="credential:1:password") == "пароль 🔑 with spaces "


def test_same_plaintext_encrypts_differently() -> None:
    first = crypto.encrypt("same", context="c")
    second = crypto.encrypt("same", context="c")

    assert first != second  # random nonce per value


def test_ciphertext_records_the_key_version() -> None:
    plaintext = "readable-plaintext-marker"
    blob = crypto.encrypt(plaintext, context="c")

    assert crypto.key_version_of(blob) == crypto_settings.ENCRYPTION_KEY_VERSION
    # Long enough that random ciphertext cannot contain it by chance (a single
    # character did, ~6% of runs).
    assert plaintext.encode() not in blob


def test_value_moved_to_another_record_does_not_decrypt() -> None:
    blob = crypto.encrypt("secret", context="credential:1:password")

    with pytest.raises(DecryptionFailed):
        crypto.decrypt(blob, context="credential:2:password")


def test_tampered_value_does_not_decrypt() -> None:
    blob = bytearray(crypto.encrypt("secret", context="c"))
    blob[-1] ^= 0x01

    with pytest.raises(DecryptionFailed):
        crypto.decrypt(bytes(blob), context="c")


@pytest.mark.parametrize("blob", [b"", b"\x01" + bytes(12)], ids=["empty", "header-only"])
def test_truncated_value_does_not_decrypt(blob: bytes) -> None:
    with pytest.raises(DecryptionFailed):
        crypto.decrypt(blob, context="c")


def test_unknown_key_version_does_not_decrypt() -> None:
    blob = bytes([99]) + crypto.encrypt("secret", context="c")[1:]

    with pytest.raises(DecryptionFailed):
        crypto.decrypt(blob, context="c")


@pytest.mark.parametrize("key", ["not base64!", "c2hvcnQ="], ids=["not-base64", "too-short"])
def test_rejects_invalid_keys(key: str) -> None:
    with pytest.raises(ValueError, match="ENCRYPTION_KEY"):
        CryptoConfig(ENCRYPTION_KEY=key)  # type: ignore[arg-type]
