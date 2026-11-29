from typing import Annotated, Literal

from pydantic import AfterValidator, BeforeValidator, StringConstraints
from pydantic_core import PydanticCustomError

from src.auth.password_rules import MAX_PASSWORD_LENGTH, PasswordIssue, find_issue
from src.schemas import CustomModel
from src.users.schemas import UserRead, normalize_login

_ISSUE_MESSAGES = {
    PasswordIssue.TOO_SHORT: "Password is too short",
    PasswordIssue.TOO_LONG: "Password is too long",
    PasswordIssue.TOO_WEAK: "Password is too easy to guess",
    PasswordIssue.PERSONAL_INFO: "Password must not contain your login or name",
}


def validate_new_password(password: str) -> str:
    """Field validator: the error `type` is the code the frontend translates."""
    issue = find_issue(password)
    if issue is not None:
        raise PydanticCustomError(issue.value, _ISSUE_MESSAGES[issue])
    return password


# Passwords are never trimmed: leading and trailing spaces are part of the secret.
PasswordStr = Annotated[
    str, StringConstraints(strip_whitespace=False, min_length=1, max_length=MAX_PASSWORD_LENGTH)
]
NewPasswordStr = Annotated[
    str, StringConstraints(strip_whitespace=False), AfterValidator(validate_new_password)
]


class LoginRequest(CustomModel):
    login: Annotated[str, BeforeValidator(normalize_login), StringConstraints(max_length=64)]
    password: PasswordStr


class ChangePasswordRequest(CustomModel):
    current_password: PasswordStr
    new_password: NewPasswordStr


class AuthResponse(CustomModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserRead
