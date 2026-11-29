from fastapi import status

from src.exceptions import Conflict, DomainError, NotFound


class CredentialNotFound(NotFound):
    code = "credential_not_found"
    message = "Credential not found"


class CredentialLoginTaken(Conflict):
    code = "credential_login_taken"
    message = "This source already has an account with this login"


class CredentialChanged(Conflict):
    code = "credential_changed"
    message = "The credential was changed by someone else; reload and try again"


class VersionRequired(DomainError):
    status_code = status.HTTP_428_PRECONDITION_REQUIRED
    code = "version_required"
    message = "Send the If-Match header with the version you edited"


class CredentialRotationPending(Conflict):
    code = "credential_rotation_pending"
    message = "A password change is pending; confirm or cancel it first"
