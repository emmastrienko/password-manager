import uuid
from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from src.clients.schemas import ClientRef
from src.credentials.schemas import CredentialRead
from src.pagination import Page
from src.schemas import CustomModel
from src.sources.schemas import SourceRef
from src.users.schemas import UserRef

# A grant dialog submits one page of checkboxes; this keeps a request bounded.
MAX_GRANT_ITEMS = 500


class AccessGrant(CustomModel):
    credential_ids: Annotated[list[uuid.UUID], Field(max_length=MAX_GRANT_ITEMS)] = []
    client_ids: Annotated[list[uuid.UUID], Field(max_length=MAX_GRANT_ITEMS)] = []


class GrantResult(CustomModel):
    """How many grants were new; ones that already existed are skipped."""

    credentials_added: int
    clients_added: int


class RevokeResult(CustomModel):
    # True when the user still sees the password through a client grant.
    still_accessible: bool


class AccessibleCredential(CustomModel):
    """A password the user can see, and why: directly, through clients, or both."""

    credential: CredentialRead
    direct: bool
    via_clients: list[ClientRef]


class ClientGrant(CustomModel):
    client: ClientRef
    credential_count: int
    granted_at: datetime


class UserAccess(CustomModel):
    credentials: list[AccessibleCredential]
    clients: list[ClientGrant]


class ClientGrantee(CustomModel):
    user: UserRef
    granted_at: datetime


class CredentialGrantee(CustomModel):
    """Someone who can see a password: directly, through its client, or both."""

    user: UserRef
    # The earliest grant that gives access.
    granted_at: datetime
    direct: bool
    via_client: ClientRef | None


class MyCredentialFilters(CustomModel):
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    source_id: uuid.UUID | None = None


class MyCredentialPage(Page[CredentialRead]):
    # Counter for the dashboard card, computed with the same filters as the list.
    source_total: int
    # Options for the source filter: every source the user has a password in.
    sources: list[SourceRef]
