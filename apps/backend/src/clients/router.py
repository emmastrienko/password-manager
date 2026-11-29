"""HTTP layer for clients: parse the request, call the service, shape the response."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.access import service as access_service
from src.access.schemas import ClientGrantee
from src.auth.dependencies import require_admin
from src.clients import service
from src.clients.dependencies import valid_client_id
from src.clients.models import Client
from src.clients.schemas import ClientCreate, ClientFilters, ClientPage, ClientRead, ClientUpdate
from src.database import get_session
from src.dependencies import client_ip
from src.pagination import PaginationParams, pagination_params
from src.users.models import AppUser

# Router-level check: it runs before the ID lookup, so non-admins cannot probe IDs.
router = APIRouter(prefix="/clients", tags=["clients"], dependencies=[Depends(require_admin)])


@router.get("", response_model=ClientPage, summary="List clients (admin)")
async def list_clients(
    filters: ClientFilters = Depends(),
    page: PaginationParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_session),
) -> ClientPage:
    items, total, credential_total = await service.list_clients(db, filters, page)
    return ClientPage.model_validate(
        {
            "items": items,
            "total": total,
            "credential_total": credential_total,
            "limit": page.limit,
            "offset": page.offset,
        }
    )


@router.post(
    "", response_model=ClientRead, status_code=status.HTTP_201_CREATED, summary="Create (admin)"
)
async def create_client(
    data: ClientCreate,
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> Client:
    return await service.create_client(db, data, admin, ip)


@router.get("/{client_id}", response_model=ClientRead, summary="Client details (admin)")
async def get_client(client: Client = Depends(valid_client_id)) -> Client:
    return client


@router.patch("/{client_id}", response_model=ClientRead, summary="Edit a client (admin)")
async def update_client(
    data: ClientUpdate,
    client: Client = Depends(valid_client_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> Client:
    return await service.update_client(db, client, data, admin, ip)


@router.delete(
    "/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a client; unlinks its passwords and revokes access through it (admin)",
)
async def delete_client(
    client: Client = Depends(valid_client_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.delete_client(db, client, admin, ip)


@router.get(
    "/{client_id}/access",
    response_model=list[ClientGrantee],
    summary="Users with access to the whole client (admin)",
)
async def client_access(
    client: Client = Depends(valid_client_id), db: AsyncSession = Depends(get_session)
) -> list[ClientGrantee]:
    return await access_service.client_grantees(db, client)
