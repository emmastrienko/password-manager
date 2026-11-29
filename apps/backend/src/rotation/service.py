"""Password rotation use cases. Every public use case is one transaction and commits.

Rotation is two-phase (PLAN.md, D1): the new password is stored as *pending* and only
becomes active when a provider or an admin confirms that the site uses it. Until then,
users with access keep seeing the old password, which still works, so a rotation never
locks anyone out.
"""

import uuid
from collections.abc import Collection, Sequence
from typing import Any

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql._typing import _ColumnExpressionOrStrLabelArgument

from src.access.queries import accessible_credential_ids
from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.audit.models import AuditLog
from src.credentials import service as credentials_service
from src.credentials.constants import CredentialStatus, RevealPurpose, SecretState
from src.credentials.models import Credential, CredentialSecret
from src.pagination import PaginationParams
from src.passwords.generator import generate_password
from src.passwords.schemas import PasswordPolicy
from src.rotation import tasks
from src.rotation.constants import JobStatus, RotationTrigger, TaskStatus
from src.rotation.exceptions import (
    NothingToRotate,
    RotationJobNotFound,
    RotationTaskClosed,
    RotationTaskNotFound,
)
from src.rotation.models import RotationJob, RotationTask
from src.rotation.providers.base import RotationContext, RotationOutcome
from src.rotation.providers.registry import get_provider
from src.rotation.schemas import (
    JobFilters,
    JobProgress,
    RotationJobDetail,
    RotationJobRead,
    RotationTaskRead,
    TaskExposure,
    TaskFilters,
)
from src.search import contains
from src.sources.models import Source
from src.users.models import AppUser
from src.utils import utcnow

# ---- Queries ----


async def list_jobs(
    session: AsyncSession, filters: JobFilters, page: PaginationParams
) -> tuple[list[RotationJobRead], int]:
    query = select(RotationJob)
    if filters.trigger:
        query = query.where(RotationJob.trigger == filters.trigger)
    if filters.status:
        query = query.where(RotationJob.status == filters.status)
    total = await session.scalar(select(func.count()).select_from(query.subquery())) or 0
    jobs = (
        await session.scalars(
            query.order_by(RotationJob.created_at.desc(), RotationJob.id)
            .limit(page.limit)
            .offset(page.offset)
        )
    ).all()
    progress = await _progress(session, [job.id for job in jobs])
    return [_job_read(job, progress.get(job.id)) for job in jobs], total


async def get_job(session: AsyncSession, job_id: uuid.UUID) -> RotationJob:
    job = await session.get(RotationJob, job_id, populate_existing=True)
    if job is None:
        raise RotationJobNotFound
    return job


async def job_detail(session: AsyncSession, job: RotationJob) -> RotationJobDetail:
    job_tasks = (
        await session.scalars(
            select(RotationTask)
            .where(RotationTask.job_id == job.id)
            .order_by(*_queue_order())
            .execution_options(populate_existing=True)
        )
    ).all()
    progress = await _progress(session, [job.id])
    return RotationJobDetail.model_validate(
        {
            **_job_read(job, progress.get(job.id)).model_dump(),
            "tasks": await _task_reads(session, job_tasks),
        }
    )


async def list_tasks(
    session: AsyncSession, filters: TaskFilters, page: PaginationParams
) -> tuple[list[RotationTaskRead], int, int]:
    """The manual queue by default: priority tasks first, then the oldest."""
    query = select(RotationTask).join(RotationTask.credential).join(Credential.source)
    if filters.status:
        query = query.where(RotationTask.status == filters.status)
    if filters.q:
        query = query.where(
            or_(contains(Credential.login, filters.q), contains(Source.name, filters.q))
        )
    total = await session.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = await session.scalars(
        query.order_by(*_queue_order()).limit(page.limit).offset(page.offset)
    )
    return (
        await _task_reads(session, items.unique().all()),
        total,
        await open_task_count(session),
    )


async def _task_reads(
    session: AsyncSession, task_list: Sequence[RotationTask]
) -> list[RotationTaskRead]:
    exposures = await _exposures(session, task_list)
    return [
        RotationTaskRead.model_validate(task).model_copy(
            update={"exposure": exposures.get(task.id)}
        )
        for task in task_list
    ]


async def _exposures(
    session: AsyncSession, task_list: Sequence[RotationTask]
) -> dict[uuid.UUID, TaskExposure]:
    """For jobs about a person: the last time that person opened or copied each password."""
    if not task_list:
        return {}
    job_targets = await session.execute(
        select(RotationJob.id, RotationJob.target_user_id).where(
            RotationJob.id.in_({task.job_id for task in task_list}),
            RotationJob.target_user_id.is_not(None),
        )
    )
    targets = {job_id: user_id for job_id, user_id in job_targets.tuples() if user_id is not None}
    wanted = {
        (targets[task.job_id], task.credential_id) for task in task_list if task.job_id in targets
    }
    if not wanted:
        return {}
    rows = await session.execute(
        select(AuditLog.actor_id, AuditLog.entity_id, AuditLog.meta, AuditLog.created_at)
        .where(
            AuditLog.action == AuditAction.CREDENTIAL_REVEALED,
            AuditLog.actor_id.in_({user_id for user_id, _ in wanted}),
            AuditLog.entity_id.in_({credential_id for _, credential_id in wanted}),
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())  # same-moment reveals: last wins
    )
    latest: dict[tuple[uuid.UUID, uuid.UUID], TaskExposure] = {}
    for actor_id, entity_id, meta, created_at in rows.tuples():
        key = (actor_id, entity_id)
        if key in wanted and key not in latest:
            # Reveals logged before the purpose was recorded count as views.
            purpose = RevealPurpose(meta.get("purpose", RevealPurpose.VIEW))
            latest[key] = TaskExposure(purpose=purpose, at=created_at)
    return {
        task.id: latest[(targets[task.job_id], task.credential_id)]
        for task in task_list
        if task.job_id in targets and (targets[task.job_id], task.credential_id) in latest
    }


async def open_task_count(session: AsyncSession) -> int:
    return (
        await session.scalar(
            select(func.count(RotationTask.id)).where(
                RotationTask.status == TaskStatus.MANUAL_REQUIRED
            )
        )
        or 0
    )


async def get_task(session: AsyncSession, task_id: uuid.UUID) -> RotationTask:
    task = await session.get(RotationTask, task_id, populate_existing=True)
    if task is None:
        raise RotationTaskNotFound
    return task


# ---- Use cases ----


async def rotate_credential(
    session: AsyncSession, credential: Credential, actor: AppUser, ip: str | None = None
) -> RotationJob:
    """US-24: change one password."""
    job = await start(session, [credential.id], RotationTrigger.SINGLE, actor, ip)
    await session.commit()
    return await get_job(session, job.id)


async def rotate_for_user(
    session: AsyncSession, user: AppUser, actor: AppUser, ip: str | None = None
) -> RotationJob:
    """US-23: change every password the user can see, without touching their access."""
    ids = list(
        await session.scalars(
            select(Credential.id).where(
                accessible_credential_ids(user.id), Credential.deleted_at.is_(None)
            )
        )
    )
    job = await start(session, ids, RotationTrigger.BULK_USER, actor, ip, target_user=user)
    await session.commit()
    return await get_job(session, job.id)


async def rotate_for_source(
    session: AsyncSession, source: Source, actor: AppUser, ip: str | None = None
) -> RotationJob:
    """US-27: change every password of a source, e.g. after a breach on the service side."""
    ids = list(
        await session.scalars(
            select(Credential.id).where(
                Credential.source_id == source.id, Credential.deleted_at.is_(None)
            )
        )
    )
    job = await start(session, ids, RotationTrigger.BULK_SOURCE, actor, ip, target_source=source)
    await session.commit()
    return await get_job(session, job.id)


async def reveal_pending(
    session: AsyncSession, task: RotationTask, actor: AppUser, ip: str | None = None
) -> str:
    """The new password, for the admin who is changing it on the site. Audited."""
    _ensure_open(task)
    password = await credentials_service.pending_password(session, task.credential)
    _audit(session, AuditAction.ROTATION_PENDING_REVEALED, task, actor, ip)
    await session.commit()
    return password


async def confirm_task(
    session: AsyncSession, task: RotationTask, actor: AppUser, ip: str | None = None
) -> RotationTask:
    """US-22: the site now uses the new password; it becomes the active one."""
    _ensure_open(task)
    await credentials_service.activate_pending(session, task.credential)
    _close(task, TaskStatus.DONE, actor)
    await session.flush()
    await tasks.refresh_job_status(session, [task.job_id])
    _audit(session, AuditAction.ROTATION_CONFIRMED, task, actor, ip)
    await session.commit()
    return await get_task(session, task.id)


async def cancel_task(
    session: AsyncSession,
    task: RotationTask,
    note: str | None,
    actor: AppUser,
    ip: str | None = None,
) -> RotationTask:
    """US-26: drop the pending password (e.g. the site rejected it); the old one stays."""
    _ensure_open(task)
    await _retire_pending_secret(session, task.credential_id)
    task.credential.status = CredentialStatus.ACTIVE
    _close(task, TaskStatus.CANCELLED, actor)
    task.note = note
    await session.flush()
    await tasks.refresh_job_status(session, [task.job_id])
    _audit(session, AuditAction.ROTATION_CANCELLED, task, actor, ip)
    await session.commit()
    return await get_task(session, task.id)


# ---- Building blocks (no commit) ----


async def start(
    session: AsyncSession,
    credential_ids: Collection[uuid.UUID],
    trigger: RotationTrigger,
    actor: AppUser,
    ip: str | None,
    *,
    target_user: AppUser | None = None,
    target_source: Source | None = None,
    priority_ids: Collection[uuid.UUID] = (),
    allow_empty: bool = False,
) -> RotationJob:
    """Create a job and a pending password for each credential, then hand each one to
    its source's provider. Credentials that already have a pending change are skipped:
    that change still has to be confirmed or cancelled first."""
    credentials = await _lock(session, credential_ids)
    to_rotate = [c for c in credentials if c.status != CredentialStatus.ROTATION_PENDING]
    if not to_rotate and not allow_empty:
        raise NothingToRotate
    job = RotationJob(
        trigger=trigger,
        status=JobStatus.RUNNING,
        target_user_id=target_user.id if target_user else None,
        target_source_id=target_source.id if target_source else None,
        initiated_by_id=actor.id,
        skipped_count=len(credentials) - len(to_rotate),
    )
    session.add(job)
    await session.flush()
    for credential in to_rotate:
        await _rotate_one(session, job, credential, credential.id in priority_ids, actor)
    await session.flush()
    await tasks.refresh_job_status(session, [job.id])
    audit_service.record(
        session,
        AuditAction.ROTATION_STARTED,
        actor_id=actor.id,
        entity_type=AuditEntity.ROTATION_JOB,
        entity_id=job.id,
        meta={
            "trigger": trigger.value,
            "tasks": len(to_rotate),
            "skipped": job.skipped_count,
            **({"user_id": str(target_user.id)} if target_user else {}),
            **({"source_id": str(target_source.id)} if target_source else {}),
        },
        ip=ip,
    )
    return job


# ---- Internals ----


async def _rotate_one(
    session: AsyncSession,
    job: RotationJob,
    credential: Credential,
    priority: bool,
    actor: AppUser,
) -> None:
    source = credential.source
    policy = (
        PasswordPolicy.model_validate(source.password_policy) if source.password_policy else None
    )
    password = generate_password(policy)
    secret = await credentials_service.add_pending_secret(session, credential, password, actor)
    provider = get_provider(source.rotation_provider)
    result = await provider.rotate(
        RotationContext(login=credential.login, new_password=password, source_url=source.url)
    )
    task = RotationTask(
        job_id=job.id,
        credential_id=credential.id,
        pending_secret_id=secret.id,
        provider=provider.key,
        status=TaskStatus.MANUAL_REQUIRED,
        priority=priority,
        note=result.note,
    )
    session.add(task)
    if result.outcome == RotationOutcome.DONE:
        await credentials_service.activate_pending(session, credential)
        task.status = TaskStatus.DONE
        task.completed_at = utcnow()
        await session.flush()
        _audit(session, AuditAction.ROTATION_COMPLETED, task, None, None)
    # MANUAL_REQUIRED, and provider errors too: v1 has no retry worker, so a person
    # finishes the change; the provider's note says what went wrong.


async def _lock(session: AsyncSession, ids: Collection[uuid.UUID]) -> list[Credential]:
    """Load and lock the credentials, so two rotations cannot race on one password."""
    if not ids:
        return []
    result = await session.scalars(
        select(Credential)
        .where(Credential.id.in_(ids), Credential.deleted_at.is_(None))
        .order_by(Credential.id)
        .with_for_update(of=Credential)
        .execution_options(populate_existing=True)
    )
    return list(result.unique().all())


async def _retire_pending_secret(session: AsyncSession, credential_id: uuid.UUID) -> None:
    await session.execute(
        update(CredentialSecret)
        .where(
            CredentialSecret.credential_id == credential_id,
            CredentialSecret.state == SecretState.PENDING,
        )
        .values(state=SecretState.RETIRED, retired_at=utcnow())
        .execution_options(synchronize_session=False)
    )


async def _progress(
    session: AsyncSession, job_ids: list[uuid.UUID]
) -> dict[uuid.UUID, JobProgress]:
    if not job_ids:
        return {}
    rows = await session.execute(
        select(RotationTask.job_id, RotationTask.status, func.count(RotationTask.id))
        .where(RotationTask.job_id.in_(job_ids))
        .group_by(RotationTask.job_id, RotationTask.status)
    )
    counts: dict[uuid.UUID, dict[TaskStatus, int]] = {}
    for job_id, status, count in rows:
        counts.setdefault(job_id, {})[status] = count
    return {
        job_id: JobProgress(
            total=sum(by_status.values()),
            done=by_status.get(TaskStatus.DONE, 0),
            manual_required=by_status.get(TaskStatus.MANUAL_REQUIRED, 0),
            cancelled=by_status.get(TaskStatus.CANCELLED, 0),
        )
        for job_id, by_status in counts.items()
    }


def _job_read(job: RotationJob, progress: JobProgress | None) -> RotationJobRead:
    empty = JobProgress(total=0, done=0, manual_required=0, cancelled=0)
    return RotationJobRead.model_validate(
        {
            "id": job.id,
            "trigger": job.trigger,
            "status": job.status,
            "target_user": job.target_user,
            "target_source": job.target_source,
            "initiated_by": job.initiated_by,
            "skipped_count": job.skipped_count,
            "created_at": job.created_at,
            "finished_at": job.finished_at,
            "progress": progress or empty,
        }
    )


def _queue_order() -> tuple[_ColumnExpressionOrStrLabelArgument[Any], ...]:
    return (
        RotationTask.priority.desc(),
        RotationTask.created_at,
        RotationTask.id,
    )


def _ensure_open(task: RotationTask) -> None:
    if task.status != TaskStatus.MANUAL_REQUIRED:
        raise RotationTaskClosed


def _close(task: RotationTask, status: TaskStatus, actor: AppUser) -> None:
    task.status = status
    task.completed_by_id = actor.id
    task.completed_at = utcnow()


def _audit(
    session: AsyncSession,
    action: AuditAction,
    task: RotationTask,
    actor: AppUser | None,
    ip: str | None,
) -> None:
    audit_service.record(
        session,
        action,
        actor_id=actor.id if actor else None,
        entity_type=AuditEntity.CREDENTIAL,
        entity_id=task.credential_id,
        meta={"job_id": str(task.job_id), "task_id": str(task.id)},
        ip=ip,
    )
