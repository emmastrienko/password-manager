import uuid

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.access import service as access_service
from src.auth.dependencies import get_active_user
from src.database import get_session
from src.sources import service
from src.sources.exceptions import SourceNotFound
from src.sources.models import Source
from src.users.models import AppUser


async def valid_source_id(
    source_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> Source:
    return await service.get_source(session, source_id)


async def readable_source(
    source_id: uuid.UUID,
    user: AppUser = Depends(get_active_user),
    session: AsyncSession = Depends(get_session),
) -> Source:
    """A source the user may see: admins any, users those with a password granted to
    them. Others get 404 so IDs cannot be probed."""
    if not user.is_admin and not await access_service.can_see_source(session, user.id, source_id):
        raise SourceNotFound
    return await service.get_source(session, source_id)
