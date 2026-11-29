"""Rotation building blocks (no commit) that other domains call without importing the
rotation service, e.g. credentials cancelling open tasks when a password is deleted."""

import uuid
from collections.abc import Collection

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.credentials.constants import CredentialStatus, SecretState
from src.credentials.models import Credential, CredentialSecret
from src.rotation.constants import JobStatus, TaskStatus
from src.rotation.models import RotationJob, RotationTask
from src.utils import utcnow


async def discard_pending(session: AsyncSession, credential_ids: Collection[uuid.UUID]) -> None:
    """Retire the pending secrets; the active (old) password stays in use."""
    if not credential_ids:
        return
    now = utcnow()
    await session.execute(
        update(CredentialSecret)
        .where(
            CredentialSecret.credential_id.in_(credential_ids),
            CredentialSecret.state == SecretState.PENDING,
        )
        .values(state=SecretState.RETIRED, retired_at=now)
        .execution_options(synchronize_session=False)
    )
    await session.execute(
        update(Credential)
        .where(Credential.id.in_(credential_ids))
        .values(status=CredentialStatus.ACTIVE, version=Credential.version + 1)
        .execution_options(synchronize_session=False)
    )


async def cancel_for_credentials(
    session: AsyncSession,
    credential_ids: Collection[uuid.UUID],
    actor_id: uuid.UUID | None,
    note: str,
) -> None:
    """Close the open tasks of credentials that are going away (e.g. deleted)."""
    if not credential_ids:
        return
    job_ids = set(
        await session.scalars(
            update(RotationTask)
            .where(
                RotationTask.credential_id.in_(credential_ids),
                RotationTask.status == TaskStatus.MANUAL_REQUIRED,
            )
            .values(
                status=TaskStatus.CANCELLED,
                note=note,
                completed_by_id=actor_id,
                completed_at=utcnow(),
            )
            .returning(RotationTask.job_id)
            .execution_options(synchronize_session=False)
        )
    )
    await discard_pending(session, credential_ids)
    await refresh_job_status(session, job_ids)


async def refresh_job_status(session: AsyncSession, job_ids: Collection[uuid.UUID]) -> None:
    """A job needs attention while any task waits for a person; otherwise it is done."""
    for job_id in job_ids:
        open_tasks = await session.scalar(
            select(func.count(RotationTask.id)).where(
                RotationTask.job_id == job_id, RotationTask.status == TaskStatus.MANUAL_REQUIRED
            )
        )
        done = not open_tasks
        await session.execute(
            update(RotationJob)
            .where(RotationJob.id == job_id)
            .values(
                status=JobStatus.DONE if done else JobStatus.NEEDS_ATTENTION,
                finished_at=func.coalesce(RotationJob.finished_at, func.now()) if done else None,
            )
            .execution_options(synchronize_session=False)
        )
