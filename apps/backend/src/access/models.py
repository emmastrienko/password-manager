"""Who may see which passwords.

Two kinds of grants: to one credential, or to a whole client (covering its current and
future credentials). Revoking keeps the row (`revoked_at`) as history; partial unique
indexes allow only one active grant per pair.
"""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, func, text
from sqlalchemy.orm import Mapped, mapped_column

from src.models import Base, UUIDPrimaryKeyMixin


class _Grant(UUIDPrimaryKeyMixin):
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("app_user.id", ondelete="CASCADE"), index=True
    )
    granted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("app_user.id", ondelete="SET NULL")
    )
    granted_at: Mapped[datetime] = mapped_column(server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(default=None)
    revoked_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("app_user.id", ondelete="SET NULL")
    )


class CredentialAccess(_Grant, Base):
    __tablename__ = "credential_access"
    __table_args__ = (
        Index(
            "credential_access_active_key",
            "user_id",
            "credential_id",
            unique=True,
            postgresql_where=text("revoked_at IS NULL"),
        ),
    )

    credential_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("credential.id", ondelete="CASCADE"), index=True
    )


class ClientAccess(_Grant, Base):
    __tablename__ = "client_access"
    __table_args__ = (
        Index(
            "client_access_active_key",
            "user_id",
            "client_id",
            unique=True,
            postgresql_where=text("revoked_at IS NULL"),
        ),
    )

    client_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("client.id", ondelete="CASCADE"), index=True
    )
