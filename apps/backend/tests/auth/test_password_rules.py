import pytest

from src.auth import security
from src.auth.password_rules import PasswordIssue, find_issue, personal_inputs

NAME_INPUTS = personal_inputs("ivan.petrenko", "Іван Петренко")


@pytest.mark.parametrize(
    "password",
    [
        "Vivid-Lantern-Orbit-42",
        "correct horse battery staple",  # spaces are fine: passphrases are encouraged
        "kM8#vq2!Lp9z",
        "зелений-трамвай-на-даху",  # any script is allowed
        "x" * 3 + "Q7!vT2#pL9@w" * 10,  # long input is scored on a prefix, stays fast
    ],
)
def test_accepts_strong_passwords(password: str) -> None:
    assert find_issue(password, NAME_INPUTS) is None


@pytest.mark.parametrize(
    ("password", "issue"),
    [
        ("Sh0rt!pass", PasswordIssue.TOO_SHORT),
        ("a" * 129, PasswordIssue.TOO_LONG),
        ("aaaaaaaaaaaa", PasswordIssue.TOO_WEAK),  # repeats
        ("password1234", PasswordIssue.TOO_WEAK),  # common password
        ("Qwerty123456", PasswordIssue.TOO_WEAK),  # keyboard pattern
        ("abcdefghijkl", PasswordIssue.TOO_WEAK),  # sequence
        ("Password123!", PasswordIssue.TOO_WEAK),  # what composition rules produce
        ("ivan.petrenko2026", PasswordIssue.PERSONAL_INFO),  # own login
        ("Петренко-Іван-1990", PasswordIssue.PERSONAL_INFO),  # own name, Cyrillic
        ("великий-ПЕТРЕНКО-хліб", PasswordIssue.PERSONAL_INFO),  # case does not help
    ],
)
def test_rejects_weak_passwords(password: str, issue: PasswordIssue) -> None:
    assert find_issue(password, NAME_INPUTS) == issue


def test_length_counts_characters_not_bytes() -> None:
    # 12 Cyrillic letters are 24 bytes in UTF-8 but 12 characters.
    assert find_issue("ґ" * 11) == PasswordIssue.TOO_SHORT


def test_short_name_parts_are_not_treated_as_personal() -> None:
    assert find_issue("Яскравий-Ліхтар-Орбіта", personal_inputs("yan", "Ян Ок")) is None


def test_hashing_normalizes_unicode() -> None:
    composed = "café-Lantern-Orbit"  # é as one code point
    decomposed = "café-Lantern-Orbit"  # e + combining accent

    assert security.verify_password(security.hash_password(composed), decomposed)
