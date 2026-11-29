"""A rotation job groups the password changes started by one action (offboarding, a bulk
change, a single password); each task tracks one credential's new pending secret."""

import uuid
from datetime import datetime

from sqlalchemy import Enum, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.credentials.models import Credential
from src.models import Base, UUIDPrimaryKeyMixin
from src.rotation.constants import JobStatus, RotationTrigger, TaskStatus
from src.sources.models import Source
from src.users.models import AppUser


def _enum(enum: type[RotationTrigger] | type[JobStatus] | type[TaskStatus], name: str) -> Enum:
    return Enum(
        enum,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=24,
        values_callable=lambda members: [member.value for member in members],
    )


class RotationJob(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "rotation_job"

    trigger: Mapped[RotationTrigger] = mapped_column(_enum(RotationTrigger, "trigger"))
    status: Mapped[JobStatus] = mapped_column(_enum(JobStatus, "status"))
    target_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("app_user.id", ondelete="SET NULL"), index=True
    )
    target_source_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("source.id", ondelete="SET NULL")
    )
    initiated_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("app_user.id", ondelete="SET NULL")
    )
    # Credentials left out because a rotation was already pending for them.
    skipped_count: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)

    target_user: Mapped[AppUser | None] = relationship(foreign_keys=[target_user_id], lazy="joined")
    target_source: Mapped[Source | None] = relationship(lazy="joined")
    initiated_by: Mapped[AppUser | None] = relationship(
        foreign_keys=[initiated_by_id], lazy="joined"
    )


class RotationTask(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "rotation_task"
    __table_args__ = (
        # At most one open task per credential (it also has at most one pending secret).
        Index(
            "rotation_task_one_open_key",
            "credential_id",
            unique=True,
            postgresql_where=text("status = 'manual_required'"),
        ),
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rotation_job.id", ondelete="CASCADE"), index=True
    )
    credential_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("credential.id", ondelete="CASCADE"), index=True
    )
    pending_secret_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("credential_secret.id", ondelete="SET NULL")
    )
    provider: Mapped[str] = mapped_column(String(40))
    status: Mapped[TaskStatus] = mapped_column(_enum(TaskStatus, "status"), index=True)
    # The offboarded user actually revealed this password: change it first.
    priority: Mapped[bool] = mapped_column(default=False, server_default="false")
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    completed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("app_user.id", ondelete="SET NULL")
    )
    completed_at: Mapped[datetime | None] = mapped_column(default=None)

    credential: Mapped[Credential] = relationship(lazy="joined", innerjoin=True)
    completed_by: Mapped[AppUser | None] = relationship(lazy="joined")
