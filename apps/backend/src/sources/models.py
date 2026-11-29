from typing import Any

from sqlalchemy import Index, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, query_expression

from src.models import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Source(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A site or service whose accounts are stored (Gmail, Facebook, a client's CRM…)."""

    __tablename__ = "source"
    __table_args__ = (
        # Case-insensitive unique name among non-deleted sources.
        Index(
            "source_name_key",
            text("lower(name)"),
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    name: Mapped[str] = mapped_column(String(120))
    url: Mapped[str | None] = mapped_column(String(500))
    logo_path: Mapped[str | None] = mapped_column(String(255))
    # A `PasswordPolicy`; NULL means the default policy.
    password_policy: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # Which rotation provider changes passwords on this site (see src/rotation/providers).
    rotation_provider: Mapped[str] = mapped_column(
        String(40), default="manual", server_default="manual"
    )

    # Filled by queries that ask for it (see sources.service); not a column.
    credential_count: Mapped[int] = query_expression()
