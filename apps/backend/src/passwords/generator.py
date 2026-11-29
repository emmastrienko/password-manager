"""Policy-aware password generator. The only place in the system that creates passwords."""

import secrets

from src.passwords.constants import AMBIGUOUS, DIGITS, LOWERCASE, UPPERCASE
from src.passwords.schemas import PasswordPolicy

_random = secrets.SystemRandom()


def _character_pools(policy: PasswordPolicy) -> list[str]:
    pools = [
        pool
        for enabled, pool in (
            (policy.lowercase, LOWERCASE),
            (policy.uppercase, UPPERCASE),
            (policy.digits, DIGITS),
            (policy.symbols, policy.symbol_set),
        )
        if enabled
    ]
    if policy.exclude_ambiguous:
        pools = ["".join(c for c in pool if c not in AMBIGUOUS) for pool in pools]
    return [pool for pool in pools if pool]


def generate_password(policy: PasswordPolicy | None = None) -> str:
    """Return a password with at least one character from every enabled class."""
    policy = policy or PasswordPolicy()
    pools = _character_pools(policy)
    alphabet = "".join(pools)

    chars = [secrets.choice(pool) for pool in pools]
    chars += [secrets.choice(alphabet) for _ in range(policy.length - len(chars))]
    _random.shuffle(chars)
    return "".join(chars)


TEMPORARY_PASSWORD_POLICY = PasswordPolicy(length=16, symbols=False, exclude_ambiguous=True)


def generate_temporary_password() -> str:
    """Readable one-time password handed to a person; must be changed on first login."""
    return generate_password(TEMPORARY_PASSWORD_POLICY)
