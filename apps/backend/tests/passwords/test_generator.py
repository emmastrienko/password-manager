import string

import pytest
from pydantic import ValidationError

from src.passwords.constants import AMBIGUOUS, DEFAULT_SYMBOLS
from src.passwords.generator import generate_password, generate_temporary_password
from src.passwords.schemas import PasswordPolicy

SAMPLES = 200

POLICIES = [
    PasswordPolicy(),
    PasswordPolicy(length=8),
    PasswordPolicy(length=64, symbols=False),
    PasswordPolicy(length=12, lowercase=False, uppercase=False, symbols=False),
    PasswordPolicy(length=16, symbol_set="!_-"),
    PasswordPolicy(length=24, exclude_ambiguous=True),
]


def _classes(policy: PasswordPolicy) -> list[str]:
    classes = []
    if policy.lowercase:
        classes.append(string.ascii_lowercase)
    if policy.uppercase:
        classes.append(string.ascii_uppercase)
    if policy.digits:
        classes.append(string.digits)
    if policy.symbols:
        classes.append(policy.symbol_set)
    return classes


@pytest.mark.parametrize("policy", POLICIES, ids=lambda p: p.model_dump_json())
def test_generated_passwords_follow_the_policy(policy: PasswordPolicy) -> None:
    allowed = set("".join(_classes(policy)))
    if policy.exclude_ambiguous:
        allowed -= AMBIGUOUS

    for _ in range(SAMPLES):
        password = generate_password(policy)

        assert len(password) == policy.length
        assert set(password) <= allowed
        for char_class in _classes(policy):
            assert any(c in char_class for c in password), f"missing class in {password!r}"


def test_passwords_are_not_repeated() -> None:
    passwords = {generate_password() for _ in range(SAMPLES)}

    assert len(passwords) == SAMPLES


def test_temporary_password_is_readable() -> None:
    password = generate_temporary_password()

    assert len(password) == 16
    assert not set(password) & AMBIGUOUS
    assert not set(password) & set(DEFAULT_SYMBOLS)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"lowercase": False, "uppercase": False, "digits": False, "symbols": False},
        {"length": 7},
        {"length": 129},
        {"symbol_set": "abc"},
        {"symbol_set": ""},
    ],
)
def test_invalid_policies_are_rejected(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        PasswordPolicy.model_validate(kwargs)
