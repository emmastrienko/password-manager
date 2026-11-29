from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import security
from src.auth.config import auth_settings
from src.auth.constants import CSRF_HEADER, CSRF_HEADER_VALUE
from src.auth.exceptions import (
    AdminRequired,
    CsrfHeaderMissing,
    InvalidToken,
    PasswordChangeRequired,
)
from src.database import get_session
from src.exceptions import NotAuthenticated
from src.users.constants import UserStatus
from src.users.models import AppUser

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: AsyncSession = Depends(get_session),
) -> AppUser:
    """Authenticated user, even one who still has to change the temporary password."""
    if credentials is None:
        raise NotAuthenticated
    claims = security.decode_access_token(credentials.credentials)
    user = await session.get(AppUser, claims.user_id)
    if (
        user is None
        or user.deleted_at is not None
        or user.status != UserStatus.ACTIVE
        or user.token_version != claims.token_version
    ):
        raise InvalidToken
    return user


async def get_active_user(user: AppUser = Depends(get_current_user)) -> AppUser:
    """Authenticated user who is allowed to use the app (temporary password already changed)."""
    if user.must_change_password:
        raise PasswordChangeRequired
    return user


async def require_admin(user: AppUser = Depends(get_active_user)) -> AppUser:
    if not user.is_admin:
        raise AdminRequired
    return user


async def refresh_cookie(request: Request) -> str | None:
    return request.cookies.get(auth_settings.REFRESH_COOKIE_NAME)


async def require_csrf_header(request: Request) -> None:
    if request.headers.get(CSRF_HEADER) != CSRF_HEADER_VALUE:
        raise CsrfHeaderMissing
