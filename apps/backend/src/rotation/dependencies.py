import uuid

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_session
from src.rotation import service
from src.rotation.models import RotationJob, RotationTask


async def valid_job_id(
    job_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> RotationJob:
    return await service.get_job(session, job_id)


async def valid_task_id(
    task_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> RotationTask:
    return await service.get_task(session, task_id)
