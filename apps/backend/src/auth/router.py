"""HTTP layer for auth: request parsing, the refresh cookie and response models only."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import service
from src.auth.config import auth_settings
from src.auth.dependencies import get_current_user, refresh_cookie, require_csrf_header
from src.auth.schemas import AuthResponse, ChangePasswordRequest, LoginRequest
from src.database import get_session
from src.dependencies import client_ip
from src.exceptions import NotAuthenticated
from src.users.models import AppUser
from src.users.schemas import UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, value: str) -> None:
    response.set_cookie(
        auth_settings.REFRESH_COOKIE_NAME,
        value,
        max_age=int(auth_settings.REFRESH_TOKEN_TTL.total_seconds()),
        path=auth_settings.REFRESH_COOKIE_PATH,
        secure=auth_settings.REFRESH_COOKIE_SECURE,
        httponly=True,
        samesite="strict",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        auth_settings.REFRESH_COOKIE_NAME,
        path=auth_settings.REFRESH_COOKIE_PATH,
        secure=auth_settings.REFRESH_COOKIE_SECURE,
        httponly=True,
        samesite="strict",
    )


def _signed_in_response(response: Response, signed_in: service.SignedIn) -> AuthResponse:
    _set_refresh_cookie(response, signed_in.tokens.refresh_token)
    return AuthResponse(
        access_token=signed_in.tokens.access_token,
        expires_in=int(auth_settings.ACCESS_TOKEN_TTL.total_seconds()),
        user=UserRead.model_validate(signed_in.user),
    )


@router.post("/login", response_model=AuthResponse, summary="Log in with login and password")
async def login(
    data: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> AuthResponse:
    signed_in = await service.login(db, data.login, data.password, ip)
    return _signed_in_response(response, signed_in)


@router.post(
    "/refresh",
    response_model=AuthResponse,
    dependencies=[Depends(require_csrf_header)],
    summary="Exchange the refresh cookie for a new token pair",
)
async def refresh(
    response: Response,
    raw_refresh: str | None = Depends(refresh_cookie),
    db: AsyncSession = Depends(get_session),
) -> AuthResponse:
    if not raw_refresh:
        raise NotAuthenticated
    return _signed_in_response(response, await service.refresh(db, raw_refresh))


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf_header)],
    summary="Revoke the current refresh session",
)
async def logout(
    response: Response,
    raw_refresh: str | None = Depends(refresh_cookie),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.logout(db, raw_refresh, ip)
    _clear_refresh_cookie(response)


@router.get("/me", response_model=UserRead, summary="Current user")
async def me(user: AppUser = Depends(get_current_user)) -> AppUser:
    return user


@router.post(
    "/change-password",
    response_model=AuthResponse,
    summary="Change own password; all other sessions are signed out",
)
async def change_password(
    data: ChangePasswordRequest,
    response: Response,
    user: AppUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> AuthResponse:
    signed_in = await service.change_password(
        db, user, data.current_password, data.new_password, ip
    )
    return _signed_in_response(response, signed_in)
