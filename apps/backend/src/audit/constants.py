from enum import StrEnum


class AuditAction(StrEnum):
    LOGIN_SUCCEEDED = "auth.login"
    LOGIN_FAILED = "auth.login_failed"
    LOGOUT = "auth.logout"
    PASSWORD_CHANGED = "auth.password_changed"

    USER_CREATED = "user.create"
    USER_UPDATED = "user.update"
    USER_BLOCKED = "user.block"
    USER_UNBLOCKED = "user.unblock"
    USER_DELETED = "user.delete"
    USER_PASSWORD_RESET = "user.reset_password"
    USER_PHOTO_UPDATED = "user.photo_update"
    USER_OFFBOARDED = "user.offboard"

    SOURCE_CREATED = "source.create"
    SOURCE_UPDATED = "source.update"
    SOURCE_DELETED = "source.delete"
    SOURCE_LOGO_UPDATED = "source.logo_update"

    CREDENTIAL_CREATED = "credential.create"
    CREDENTIAL_UPDATED = "credential.update"
    CREDENTIAL_PASSWORD_CHANGED = "credential.password_change"
    CREDENTIAL_DELETED = "credential.delete"
    CREDENTIAL_REVEALED = "credential.reveal"

    CLIENT_CREATED = "client.create"
    CLIENT_UPDATED = "client.update"
    CLIENT_DELETED = "client.delete"

    ACCESS_GRANTED = "access.grant"
    ACCESS_REVOKED = "access.revoke"

    ROTATION_STARTED = "rotation.start"
    ROTATION_CONFIRMED = "rotation.confirm"
    ROTATION_CANCELLED = "rotation.cancel"
    ROTATION_COMPLETED = "rotation.complete"  # done by a provider, no person involved
    ROTATION_PENDING_REVEALED = "rotation.reveal_pending"


class AuditEntity(StrEnum):
    USER = "user"
    SOURCE = "source"
    CREDENTIAL = "credential"
    CLIENT = "client"
    ROTATION_JOB = "rotation_job"
