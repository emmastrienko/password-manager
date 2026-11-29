import uuid
from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from src.pagination import Page
from src.schemas import CustomModel
from src.users.schemas import FullNameStr, PhoneStr


class ClientRef(CustomModel):
    """Compact form, embedded in credentials and access lists."""

    id: uuid.UUID
    full_name: str


class ClientRead(CustomModel):
    id: uuid.UUID
    full_name: str
    phone: str | None
    credential_count: int
    # Distinct sources among the client's passwords.
    source_count: int
    created_at: datetime


class ClientCreate(CustomModel):
    full_name: FullNameStr
    phone: PhoneStr | None = None


class ClientUpdate(CustomModel):
    full_name: FullNameStr | None = None
    phone: PhoneStr | None = None


class ClientFilters(CustomModel):
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None


class ClientPage(Page[ClientRead]):
    # Counter for the dashboard card, computed with the same filters as the list.
    credential_total: int
