import uuid
from datetime import datetime

from sqlalchemy import Enum, ForeignKey, Index, LargeBinary, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.clients.models import Client
from src.credentials.constants import CredentialStatus, SecretState
from src.models import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.sources.models import Source


def _enum_values(enum: type[CredentialStatus] | type[SecretState]) -> list[str]:
    return [member.value for member in enum]


class Credential(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """An account on a source. The password itself lives in `credential_secret`."""

    __tablename__ = "credential"
    __table_args__ = (
        # One account per login on a source (case-insensitive), among non-deleted rows.
        Index(
            "credential_source_id_login_key",
            "source_id",
            text("lower(login)"),
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("source.id", ondelete="RESTRICT"), index=True
    )
    # Optional owner; a grant on the client covers all of its credentials.
    client_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("client.id", ondelete="SET NULL"), index=True
    )
    login: Mapped[str] = mapped_column(String(255))
    # Sanitized rich-text HTML, encrypted: comments often hold PINs and backup codes.
    comment_enc: Mapped[bytes | None] = mapped_column(LargeBinary)
    status: Mapped[CredentialStatus] = mapped_column(
        Enum(
            CredentialStatus,
            name="status",
            native_enum=False,
            create_constraint=True,
            length=24,
            values_callable=_enum_values,
        ),
        default=CredentialStatus.ACTIVE,
    )
    password_changed_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # Optimistic lock: SQLAlchemy adds `WHERE version = :old` to every UPDATE and bumps it.
    version: Mapped[int] = mapped_column()

    # Always loaded with the credential (one join): every response shows both names.
    source: Mapped[Source] = relationship(lazy="joined", innerjoin=True)
    client: Mapped[Client | None] = relationship(lazy="joined")

    __mapper_args__ = {"version_id_col": version}


class CredentialSecret(UUIDPrimaryKeyMixin, Base):
    """One version of a credential's password, encrypted (see src.crypto)."""

    __tablename__ = "credential_secret"
    __table_args__ = (
        Index(
            "credential_secret_one_active_key",
            "credential_id",
            unique=True,
            postgresql_where=text("state = 'active'"),
        ),
        Index(
            "credential_secret_one_pending_key",
            "credential_id",
            unique=True,
            postgresql_where=text("state = 'pending'"),
        ),
    )

    credential_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("credential.id", ondelete="CASCADE"), index=True
    )
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary)
    state: Mapped[SecretState] = mapped_column(
        Enum(
            SecretState,
            name="state",
            native_enum=False,
            create_constraint=True,
            length=16,
            values_callable=_enum_values,
        )
    )
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("app_user.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    activated_at: Mapped[datetime | None] = mapped_column(default=None)
    retired_at: Mapped[datetime | None] = mapped_column(default=None)
