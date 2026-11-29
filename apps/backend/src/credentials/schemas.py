import uuid
from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints, computed_field

from src.clients.schemas import ClientRef
from src.credentials.constants import MAX_COMMENT_LENGTH, MAX_SECRET_LENGTH, CredentialStatus
from src.schemas import CustomModel
from src.sources.schemas import SourceRef

CredentialLoginStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
# Stored exactly as typed: no trimming, any characters (the site decides what is valid).
SecretStr = Annotated[
    str, StringConstraints(strip_whitespace=False, min_length=1, max_length=MAX_SECRET_LENGTH)
]
CommentHtml = Annotated[str, StringConstraints(max_length=MAX_COMMENT_LENGTH)]
# Output side: the project-wide `str_strip_whitespace` would trim a revealed password too.
UntrimmedStr = Annotated[str, StringConstraints(strip_whitespace=False)]


class CredentialRead(CustomModel):
    """List/detail view. Never contains the password or the comment (see `reveal`)."""

    id: uuid.UUID
    source_id: uuid.UUID
    source: SourceRef
    client: ClientRef | None
    login: str
    status: CredentialStatus
    version: int
    password_changed_at: datetime
    created_at: datetime
    updated_at: datetime
    comment_enc: bytes | None = Field(default=None, exclude=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_comment(self) -> bool:
        return self.comment_enc is not None


class CredentialCreate(CustomModel):
    login: CredentialLoginStr
    password: SecretStr
    comment: CommentHtml | None = None
    client_id: uuid.UUID | None = None


class CredentialUpdate(CustomModel):
    """Partial update. `comment: null` clears the comment; omitting it keeps it."""

    login: CredentialLoginStr | None = None
    password: SecretStr | None = None
    comment: CommentHtml | None = None
    # `null` unlinks the client; omitting it keeps the current one.
    client_id: uuid.UUID | None = None


class CredentialSecrets(CustomModel):
    password: UntrimmedStr
    comment: UntrimmedStr | None


SearchStr = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)]


class CredentialFilters(CustomModel):
    """Search by login within one source."""

    q: SearchStr | None = None


class CredentialSearch(CustomModel):
    """Search across sources: by login or source name, optionally narrowed."""

    q: SearchStr | None = None
    source_id: uuid.UUID | None = None
    client_id: uuid.UUID | None = None
