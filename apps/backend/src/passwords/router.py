from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import require_admin
from src.database import get_session
from src.passwords.generator import generate_password
from src.passwords.schemas import GeneratedPassword, GenerateRequest
from src.sources import service as sources_service

router = APIRouter(prefix="/passwords", tags=["passwords"], dependencies=[Depends(require_admin)])


@router.post(
    "/generate",
    response_model=GeneratedPassword,
    summary="Generate a password by a policy or by a source's policy (admin)",
)
async def generate(
    data: GenerateRequest = Body(default_factory=GenerateRequest),
    db: AsyncSession = Depends(get_session),
) -> GeneratedPassword:
    policy = data.policy
    if policy is None and data.source_id is not None:
        policy = await sources_service.password_policy(db, data.source_id)
    return GeneratedPassword(password=generate_password(policy))
