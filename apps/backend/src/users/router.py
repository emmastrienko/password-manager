"""HTTP layer for users: parse the request, call the service, shape the response."""

from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import require_admin
from src.database import get_session
from src.dependencies import client_ip
from src.pagination import Page, PaginationParams, pagination_params
from src.storage.config import storage_settings
from src.users import service
from src.users.dependencies import valid_user_id, viewable_user
from src.users.models import AppUser
from src.users.schemas import (
    TemporaryPassword,
    UserCreate,
    UserCreated,
    UserFilters,
    UserListItem,
    UserRead,
    UserUpdate,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=Page[UserListItem], summary="List users (admin)")
async def list_users(
    filters: UserFilters = Depends(),
    page: PaginationParams = Depends(pagination_params),
    _: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
) -> Page[UserListItem]:
    items, total = await service.list_users(db, filters, page)
    return Page[UserListItem].model_validate(
        {"items": items, "total": total, "limit": page.limit, "offset": page.offset}
    )


@router.post(
    "",
    response_model=UserCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user with a temporary password (admin)",
)
async def create_user(
    data: UserCreate,
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> UserCreated:
    user, temporary_password = await service.create_user(db, data, admin, ip)
    return UserCreated(user=UserRead.model_validate(user), temporary_password=temporary_password)


@router.get("/{user_id}", response_model=UserRead, summary="User details (admin or self)")
async def get_user(user: AppUser = Depends(viewable_user)) -> AppUser:
    return user


@router.patch("/{user_id}", response_model=UserRead, summary="Edit, block or unblock (admin)")
async def update_user(
    data: UserUpdate,
    admin: AppUser = Depends(require_admin),  # before the lookup: no ID probing
    user: AppUser = Depends(valid_user_id),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> AppUser:
    return await service.update_user(db, user, data, admin, ip)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete (admin)")
async def delete_user(
    admin: AppUser = Depends(require_admin),  # before the lookup: no ID probing
    user: AppUser = Depends(valid_user_id),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.delete_user(db, user, admin, ip)


@router.post(
    "/{user_id}/reset-password",
    response_model=TemporaryPassword,
    summary="Set a new temporary password and sign the user out (admin)",
)
async def reset_password(
    admin: AppUser = Depends(require_admin),  # before the lookup: no ID probing
    user: AppUser = Depends(valid_user_id),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> TemporaryPassword:
    return TemporaryPassword(temporary_password=await service.reset_password(db, user, admin, ip))


@router.get("/{user_id}/photo", response_class=FileResponse, summary="Photo (admin or self)")
async def get_photo(user: AppUser = Depends(viewable_user)) -> FileResponse:
    photo = service.get_photo(user)
    return FileResponse(
        photo.path, media_type=photo.media_type, headers={"Cache-Control": "private, no-store"}
    )


@router.put("/{user_id}/photo", response_model=UserRead, summary="Upload a photo (admin)")
async def set_photo(
    file: UploadFile = File(...),
    admin: AppUser = Depends(require_admin),  # before the lookup: no ID probing
    user: AppUser = Depends(valid_user_id),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> AppUser:
    # One byte past the limit is enough to detect an oversize file without reading all of it.
    data = await file.read(storage_settings.MAX_IMAGE_BYTES + 1)
    return await service.set_photo(db, user, data, admin, ip)


@router.delete(
    "/{user_id}/photo", status_code=status.HTTP_204_NO_CONTENT, summary="Remove photo (admin)"
)
async def delete_photo(
    admin: AppUser = Depends(require_admin),  # before the lookup: no ID probing
    user: AppUser = Depends(valid_user_id),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.delete_photo(db, user, admin, ip)
