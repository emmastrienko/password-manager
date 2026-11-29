from enum import StrEnum


class CredentialStatus(StrEnum):
    ACTIVE = "active"
    # A new password is waiting to be set on the real site (see the rotation module).
    ROTATION_PENDING = "rotation_pending"


class RevealPurpose(StrEnum):
    """Why a password was decrypted; kept in the audit log ("бачив" vs "скопіював")."""

    VIEW = "view"
    COPY = "copy"


class SecretState(StrEnum):
    PENDING = "pending"  # generated, not yet confirmed on the site
    ACTIVE = "active"  # the password that works today
    RETIRED = "retired"  # history


MAX_SECRET_LENGTH = 512
MAX_COMMENT_LENGTH = 20_000  # sanitized HTML


def password_context(credential_id: object) -> str:
    """Associated data that binds an encrypted password to its credential."""
    return f"credential:{credential_id}:password"


def comment_context(credential_id: object) -> str:
    return f"credential:{credential_id}:comment"
