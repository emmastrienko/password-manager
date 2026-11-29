from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import require_admin
from src.database import get_session
from src.dependencies import client_ip
from src.offboarding import service
from src.offboarding.schemas import OffboardPreview
from src.rotation import service as rotation_service
from src.rotation.schemas import RotationJobDetail
from src.users.dependencies import valid_user_id
from src.users.models import AppUser

router = APIRouter(
    prefix="/users/{user_id}/offboard",
    tags=["offboarding"],
    dependencies=[Depends(require_admin)],
)


@router.get(
    "",
    response_model=OffboardPreview,
    summary="The passwords offboarding will change, the ones the user opened first (admin)",
)
async def preview(
    user: AppUser = Depends(valid_user_id), db: AsyncSession = Depends(get_session)
) -> OffboardPreview:
    return await service.preview(db, user)


@router.post(
    "",
    response_model=RotationJobDetail,
    summary="Offboard: block, end sessions, revoke access, start password changes (admin)",
)
async def offboard(
    user: AppUser = Depends(valid_user_id),
    actor: AppUser = Depends(require_admin),
    ip: str | None = Depends(client_ip),
    db: AsyncSession = Depends(get_session),
) -> RotationJobDetail:
    job = await service.offboard(db, user, actor, ip)
    return await rotation_service.job_detail(db, job)
