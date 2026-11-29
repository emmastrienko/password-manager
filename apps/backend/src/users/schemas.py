import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, StringConstraints, computed_field

from src.schemas import CustomModel
from src.users.constants import UserRole, UserStatus


def normalize_login(value: object) -> object:
    # Runs before the pattern check, which Pydantic applies to the raw input.
    return value.strip().lower() if isinstance(value, str) else value


LoginStr = Annotated[
    str,
    BeforeValidator(normalize_login),
    StringConstraints(min_length=3, max_length=64, pattern=r"^[a-z0-9._-]+$"),
]
FullNameStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
PhoneStr = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9][0-9 ()-]{5,22}[0-9]$")
]
EditableStatus = Literal[UserStatus.ACTIVE, UserStatus.BLOCKED]


class UserRef(CustomModel):
    """Compact form, embedded in access lists and rotation jobs."""

    id: uuid.UUID
    login: str
    full_name: str
    status: UserStatus


class UserRead(CustomModel):
    id: uuid.UUID
    login: str
    full_name: str
    phone: str | None
    role: UserRole
    status: UserStatus
    must_change_password: bool
    last_login_at: datetime | None
    created_at: datetime
    photo_path: str | None = Field(default=None, exclude=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_photo(self) -> bool:
        return self.photo_path is not None


class UserListItem(UserRead):
    """A row of the users list, with what the person can see (set by the service)."""

    client_count: int = 0
    source_count: int = 0
    credential_count: int = 0


class UserCreate(CustomModel):
    login: LoginStr
    full_name: FullNameStr
    phone: PhoneStr | None = None
    role: UserRole = UserRole.USER


class UserUpdate(CustomModel):
    login: LoginStr | None = None
    full_name: FullNameStr | None = None
    phone: PhoneStr | None = None
    role: UserRole | None = None
    status: EditableStatus | None = None


class UserCreated(CustomModel):
    user: UserRead
    temporary_password: str


class TemporaryPassword(CustomModel):
    temporary_password: str


class UserFilters(CustomModel):
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    status: UserStatus | None = None
    role: UserRole | None = None
    # People who can see a password of this client / source.
    client_id: uuid.UUID | None = None
    source_id: uuid.UUID | None = None
