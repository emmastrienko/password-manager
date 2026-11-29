"""HTTP layer for credentials: parse the request, call the service, shape the response.

Every response that returns a credential carries its version as an `ETag`; edits must
send it back in `If-Match`, so two admins cannot silently overwrite each other.
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_active_user, require_admin
from src.credentials import service
from src.credentials.constants import RevealPurpose
from src.credentials.dependencies import (
    etag,
    expected_version,
    readable_credential,
    valid_credential_id,
)
from src.credentials.models import Credential
from src.credentials.schemas import (
    CredentialCreate,
    CredentialFilters,
    CredentialRead,
    CredentialSearch,
    CredentialSecrets,
    CredentialUpdate,
    SourceCredentialPage,
)
from src.database import get_session
from src.dependencies import client_ip
from src.pagination import Page, PaginationParams, pagination_params
from src.sources.dependencies import valid_source_id
from src.sources.models import Source
from src.users.models import AppUser

# Management is admin-only; the router-level check runs before any ID lookup.
router = APIRouter(tags=["credentials"], dependencies=[Depends(require_admin)])
# Reading secrets: admins, and users the password was granted to (see readable_credential).
reader_router = APIRouter(tags=["credentials"])


@router.get(
    "/credentials",
    response_model=Page[CredentialRead],
    summary="All passwords, by login or source name; for the grant dialog (admin)",
)
async def search_credentials(
    filters: CredentialSearch = Depends(),
    page: PaginationParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_session),
) -> Page[CredentialRead]:
    items, total = await service.search_credentials(db, filters, page)
    return Page[CredentialRead].model_validate(
        {"items": items, "total": total, "limit": page.limit, "offset": page.offset}
    )


@router.get(
    "/sources/{source_id}/credentials",
    response_model=SourceCredentialPage,
    summary="Passwords of a source with who can see them, without secrets (admin)",
)
async def list_credentials(
    filters: CredentialFilters = Depends(),
    page: PaginationParams = Depends(pagination_params),
    source: Source = Depends(valid_source_id),
    db: AsyncSession = Depends(get_session),
) -> SourceCredentialPage:
    items, total, user_total, users = await service.list_for_source(db, source, filters, page)
    return SourceCredentialPage.model_validate(
        {
            "items": items,
            "total": total,
            "user_total": user_total,
            "users": users,
            "limit": page.limit,
            "offset": page.offset,
        }
    )


@router.post(
    "/sources/{source_id}/credentials",
    response_model=CredentialRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a password to a source (admin)",
)
async def create_credential(
    data: CredentialCreate,
    response: Response,
    source: Source = Depends(valid_source_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> Credential:
    credential = await service.create_credential(db, source, data, admin, ip)
    response.headers["ETag"] = etag(credential)
    return credential


@router.get(
    "/credentials/{credential_id}", response_model=CredentialRead, summary="Password (admin)"
)
async def get_credential(
    response: Response, credential: Credential = Depends(valid_credential_id)
) -> Credential:
    response.headers["ETag"] = etag(credential)
    return credential


@router.patch(
    "/credentials/{credential_id}",
    response_model=CredentialRead,
    summary="Edit login, password or comment; requires If-Match (admin)",
)
async def update_credential(
    data: CredentialUpdate,
    response: Response,
    version: int = Depends(expected_version),
    credential: Credential = Depends(valid_credential_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> Credential:
    updated = await service.update_credential(db, credential, data, version, admin, ip)
    response.headers["ETag"] = etag(updated)
    return updated


@router.delete(
    "/credentials/{credential_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a password (admin)",
)
async def delete_credential(
    credential: Credential = Depends(valid_credential_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.delete_credential(db, credential, admin, ip)


@reader_router.post(
    "/credentials/{credential_id}/reveal",
    response_model=CredentialSecrets,
    summary="Decrypt the password and comment; audited (admin or granted user)",
)
async def reveal(
    purpose: RevealPurpose = RevealPurpose.VIEW,
    credential: Credential = Depends(readable_credential),
    user: AppUser = Depends(get_active_user),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> CredentialSecrets:
    return await service.reveal(db, credential, user, ip, purpose)
