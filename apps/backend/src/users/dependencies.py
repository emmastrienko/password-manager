import uuid

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_active_user
from src.database import get_session
from src.exceptions import PermissionDenied
from src.users import service
from src.users.models import AppUser


async def valid_user_id(
    user_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> AppUser:
    return await service.get_user(session, user_id)


async def viewable_user(
    user: AppUser = Depends(valid_user_id), viewer: AppUser = Depends(get_active_user)
) -> AppUser:
    """A user record the viewer may read: admins see everyone, users only themselves."""
    if not viewer.is_admin and viewer.id != user.id:
        raise PermissionDenied
    return user
