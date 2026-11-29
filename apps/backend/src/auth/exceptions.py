from fastapi import status

from src.exceptions import DomainError, NotAuthenticated, PermissionDenied


class InvalidCredentials(NotAuthenticated):
    code = "invalid_credentials"
    message = "Invalid login or password"


class InvalidToken(NotAuthenticated):
    code = "invalid_token"
    message = "Token is invalid or expired"


class AccountLocked(DomainError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    code = "account_locked"
    message = "Too many failed attempts, try again later"


class AccountInactive(PermissionDenied):
    code = "account_inactive"
    message = "Account is blocked or offboarded"


class PasswordChangeRequired(PermissionDenied):
    code = "password_change_required"
    message = "Password must be changed before continuing"


class AdminRequired(PermissionDenied):
    code = "admin_required"
    message = "Admin role required"


class CsrfHeaderMissing(PermissionDenied):
    code = "csrf_header_missing"
    message = "Missing CSRF header"


class SamePassword(DomainError):
    code = "same_password"
    message = "New password must differ from the current one"


class PasswordContainsPersonalInfo(DomainError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "password_contains_personal_info"
    message = "Password must not contain your login or name"
