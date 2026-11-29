"""HTTP layer for access: parse the request, call the service, shape the response."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.access import service
from src.access.schemas import (
    AccessGrant,
    CredentialGrantee,
    GrantResult,
    MyCredentialFilters,
    MyCredentialPage,
    RevokeResult,
    UserAccess,
)
from src.auth.dependencies import get_active_user, require_admin
from src.credentials.dependencies import valid_credential_id
from src.credentials.models import Credential
from src.database import get_session
from src.dependencies import client_ip
from src.pagination import PaginationParams, pagination_params
from src.users.dependencies import valid_user_id
from src.users.models import AppUser

router = APIRouter(tags=["access"])

# Managing grants is admin-only. The check is router-level so it runs before the user
# lookup: non-admins cannot probe which user IDs exist.
admin_router = APIRouter(
    prefix="/users/{user_id}/access", tags=["access"], dependencies=[Depends(require_admin)]
)


@router.get(
    "/me/credentials",
    response_model=MyCredentialPage,
    summary="Passwords granted to me, directly or through clients",
)
async def my_credentials(
    filters: MyCredentialFilters = Depends(),
    page: PaginationParams = Depends(pagination_params),
    user: AppUser = Depends(get_active_user),
    db: AsyncSession = Depends(get_session),
) -> MyCredentialPage:
    items, total, source_total, sources = await service.list_my_credentials(db, user, filters, page)
    return MyCredentialPage.model_validate(
        {
            "items": items,
            "total": total,
            "source_total": source_total,
            "sources": sources,
            "limit": page.limit,
            "offset": page.offset,
        }
    )


@router.get(
    "/credentials/{credential_id}/access",
    response_model=list[CredentialGrantee],
    # Admin check first, so non-admins cannot probe which IDs exist.
    dependencies=[Depends(require_admin)],
    summary="Who can see a password, and how (admin)",
)
async def credential_access(
    credential: Credential = Depends(valid_credential_id), db: AsyncSession = Depends(get_session)
) -> list[CredentialGrantee]:
    return await service.credential_grantees(db, credential)


@admin_router.get("", response_model=UserAccess, summary="What a user can see and why (admin)")
async def user_access(
    user: AppUser = Depends(valid_user_id), db: AsyncSession = Depends(get_session)
) -> UserAccess:
    return await service.user_access(db, user)


@admin_router.post(
    "", response_model=GrantResult, summary="Grant passwords and whole clients (admin)"
)
async def grant(
    data: AccessGrant,
    user: AppUser = Depends(valid_user_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> GrantResult:
    return await service.grant(db, user, data, admin, ip)


@admin_router.delete(
    "/credentials/{credential_id}",
    response_model=RevokeResult,
    summary="Revoke a direct grant on one password (admin)",
)
async def revoke_credential(
    credential_id: uuid.UUID,
    user: AppUser = Depends(valid_user_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> RevokeResult:
    return await service.revoke_credential(db, user, credential_id, admin, ip)


@admin_router.delete(
    "/clients/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke a grant on a whole client (admin)",
)
async def revoke_client(
    client_id: uuid.UUID,
    user: AppUser = Depends(valid_user_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.revoke_client(db, user, client_id, admin, ip)
