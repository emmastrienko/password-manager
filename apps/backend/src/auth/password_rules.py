"""Rules for account passwords, following NIST SP 800-63B (rev. 4).

- Length is what matters: at least 12 characters, at most 128 (the cap also bounds the
  cost of hashing). Length is counted in Unicode characters, not bytes.
- No composition rules ("one digit, one symbol…"): they push people to `Password1!`.
  Instead every password is checked by zxcvbn, which rejects common and breached-style
  passwords, dictionary words, keyboard patterns, repeats, sequences and dates.
- Passwords built from the person's own login or name are rejected.
- Every character is allowed, spaces included, and nothing is trimmed.
"""

import re
import unicodedata
from collections.abc import Iterable
from enum import StrEnum

from zxcvbn import zxcvbn

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
# zxcvbn: 3 = "safely unguessable: moderate protection from offline slow-hash attacks".
MIN_STRENGTH_SCORE = 3
# zxcvbn refuses input over 72 characters; anything this long is strong for length alone.
_SCORED_PREFIX = 72
# Shorter name parts ("Ян", "Ок") would reject too many unrelated passwords.
_MIN_PERSONAL_WORD = 4


class PasswordIssue(StrEnum):
    TOO_SHORT = "password_too_short"
    TOO_LONG = "password_too_long"
    TOO_WEAK = "password_too_weak"
    PERSONAL_INFO = "password_contains_personal_info"


def normalize(password: str) -> str:
    """NFKC, so the same password typed on different keyboards hashes the same way."""
    return unicodedata.normalize("NFKC", password)


def personal_inputs(*values: str | None) -> list[str]:
    """A login and a full name split into the words a person might reuse."""
    words: list[str] = []
    for value in values:
        if value:
            words.append(value)
            words.extend(part for part in re.split(r"[\s._-]+", value) if len(part) > 2)
    return words


def find_issue(password: str, user_inputs: Iterable[str] = ()) -> PasswordIssue | None:
    password = normalize(password)
    if len(password) < MIN_PASSWORD_LENGTH:
        return PasswordIssue.TOO_SHORT
    if len(password) > MAX_PASSWORD_LENGTH:
        return PasswordIssue.TOO_LONG

    inputs = [value.lower() for value in user_inputs]
    # zxcvbn's dictionaries are English-centric and miss Cyrillic names inside a password,
    # so containing the login or a name part is checked directly as well.
    lowered = password.lower()
    if any(len(word) >= _MIN_PERSONAL_WORD and word in lowered for word in inputs):
        return PasswordIssue.PERSONAL_INFO

    result = zxcvbn(password[:_SCORED_PREFIX], user_inputs=inputs)
    if result["score"] >= MIN_STRENGTH_SCORE:
        return None
    uses_personal_info = any(
        match.get("dictionary_name") == "user_inputs" for match in result["sequence"]
    )
    return PasswordIssue.PERSONAL_INFO if uses_personal_info else PasswordIssue.TOO_WEAK
