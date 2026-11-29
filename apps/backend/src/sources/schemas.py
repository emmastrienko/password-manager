import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, AnyHttpUrl, Field, StringConstraints, computed_field

from src.pagination import Page
from src.passwords.schemas import PasswordPolicy
from src.schemas import CustomModel

SourceNameStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
# Only http(s) links: a `javascript:` URL rendered as a link would be an XSS vector.
SourceUrlStr = Annotated[AnyHttpUrl, AfterValidator(str), Field(max_length=500)]


class SourceRef(CustomModel):
    """Compact form, embedded in credential lists that span several sources."""

    id: uuid.UUID
    name: str
    url: str | None = None  # e.g. "Відкрити сайт" next to a password that must be changed there
    logo_path: str | None = Field(default=None, exclude=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_logo(self) -> bool:
        return self.logo_path is not None


class SourceRead(CustomModel):
    id: uuid.UUID
    name: str
    url: str | None
    password_policy: PasswordPolicy | None
    credential_count: int
    created_at: datetime
    logo_path: str | None = Field(default=None, exclude=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_logo(self) -> bool:
        return self.logo_path is not None


class SourceCreate(CustomModel):
    name: SourceNameStr
    url: SourceUrlStr | None = None
    password_policy: PasswordPolicy | None = None


class SourceUpdate(CustomModel):
    name: SourceNameStr | None = None
    url: SourceUrlStr | None = None
    password_policy: PasswordPolicy | None = None


class SourceFilters(CustomModel):
    # Matches the name or the address.
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    # The source filter (select with search) on the sources page.
    source_id: uuid.UUID | None = None


class SourcePage(Page[SourceRead]):
    # Counter for the dashboard card, computed with the same filters as the list.
    credential_total: int
