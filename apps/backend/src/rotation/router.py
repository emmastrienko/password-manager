from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import require_admin
from src.credentials.dependencies import valid_credential_id
from src.credentials.models import Credential
from src.database import get_session
from src.dependencies import client_ip
from src.pagination import Page, PaginationParams, pagination_params
from src.rotation import service
from src.rotation.dependencies import valid_job_id, valid_task_id
from src.rotation.models import RotationJob, RotationTask
from src.rotation.schemas import (
    JobFilters,
    PendingPassword,
    RotationJobDetail,
    RotationJobRead,
    RotationTaskRead,
    TaskCancel,
    TaskFilters,
    TaskPage,
)
from src.sources.dependencies import valid_source_id
from src.sources.models import Source
from src.users.dependencies import valid_user_id
from src.users.models import AppUser

router = APIRouter(tags=["rotation"], dependencies=[Depends(require_admin)])


# ---- Starting a rotation ----


@router.post(
    "/credentials/{credential_id}/rotate",
    response_model=RotationJobDetail,
    summary="Change one password (admin)",
)
async def rotate_credential(
    credential: Credential = Depends(valid_credential_id),
    actor: AppUser = Depends(require_admin),
    ip: str | None = Depends(client_ip),
    db: AsyncSession = Depends(get_session),
) -> RotationJobDetail:
    job = await service.rotate_credential(db, credential, actor, ip)
    return await service.job_detail(db, job)


@router.post(
    "/users/{user_id}/rotate",
    response_model=RotationJobDetail,
    summary="Change every password the user can see; access stays (admin)",
)
async def rotate_for_user(
    user: AppUser = Depends(valid_user_id),
    actor: AppUser = Depends(require_admin),
    ip: str | None = Depends(client_ip),
    db: AsyncSession = Depends(get_session),
) -> RotationJobDetail:
    job = await service.rotate_for_user(db, user, actor, ip)
    return await service.job_detail(db, job)


@router.post(
    "/sources/{source_id}/rotate",
    response_model=RotationJobDetail,
    summary="Change every password of a source (admin)",
)
async def rotate_for_source(
    source: Source = Depends(valid_source_id),
    actor: AppUser = Depends(require_admin),
    ip: str | None = Depends(client_ip),
    db: AsyncSession = Depends(get_session),
) -> RotationJobDetail:
    job = await service.rotate_for_source(db, source, actor, ip)
    return await service.job_detail(db, job)


# ---- Jobs and the manual queue ----


@router.get("/rotation/jobs", response_model=Page[RotationJobRead], summary="Rotation jobs")
async def list_jobs(
    filters: JobFilters = Depends(),
    page: PaginationParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_session),
) -> Page[RotationJobRead]:
    items, total = await service.list_jobs(db, filters, page)
    return Page[RotationJobRead](items=items, total=total, limit=page.limit, offset=page.offset)


@router.get(
    "/rotation/jobs/{job_id}",
    response_model=RotationJobDetail,
    summary="A job with the state of each password",
)
async def get_job(
    job: RotationJob = Depends(valid_job_id), db: AsyncSession = Depends(get_session)
) -> RotationJobDetail:
    return await service.job_detail(db, job)


@router.get(
    "/rotation/tasks",
    response_model=TaskPage,
    summary="Password changes; by default the manual queue, priority first",
)
async def list_tasks(
    filters: TaskFilters = Depends(),
    page: PaginationParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_session),
) -> TaskPage:
    items, total, open_total = await service.list_tasks(db, filters, page)
    return TaskPage.model_validate(
        {
            "items": items,
            "total": total,
            "limit": page.limit,
            "offset": page.offset,
            "open_total": open_total,
        }
    )


@router.post(
    "/rotation/tasks/{task_id}/reveal",
    response_model=PendingPassword,
    summary="The new password, to set it on the site (audited)",
)
async def reveal_pending(
    task: RotationTask = Depends(valid_task_id),
    actor: AppUser = Depends(require_admin),
    ip: str | None = Depends(client_ip),
    db: AsyncSession = Depends(get_session),
) -> PendingPassword:
    return PendingPassword(password=await service.reveal_pending(db, task, actor, ip))


@router.post(
    "/rotation/tasks/{task_id}/confirm",
    response_model=RotationTaskRead,
    summary="The site uses the new password: make it active",
)
async def confirm_task(
    task: RotationTask = Depends(valid_task_id),
    actor: AppUser = Depends(require_admin),
    ip: str | None = Depends(client_ip),
    db: AsyncSession = Depends(get_session),
) -> RotationTask:
    return await service.confirm_task(db, task, actor, ip)


@router.post(
    "/rotation/tasks/{task_id}/cancel",
    response_model=RotationTaskRead,
    summary="Drop the new password; the old one stays active",
)
async def cancel_task(
    data: TaskCancel,
    task: RotationTask = Depends(valid_task_id),
    actor: AppUser = Depends(require_admin),
    ip: str | None = Depends(client_ip),
    db: AsyncSession = Depends(get_session),
) -> RotationTask:
    return await service.cancel_task(db, task, data.note, actor, ip)
