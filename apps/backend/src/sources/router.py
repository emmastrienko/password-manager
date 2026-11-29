"""HTTP layer for sources: parse the request, call the service, shape the response."""

from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import require_admin
from src.database import get_session
from src.dependencies import client_ip
from src.pagination import PaginationParams, pagination_params
from src.sources import service
from src.sources.dependencies import readable_source, valid_source_id
from src.sources.models import Source
from src.sources.schemas import SourceCreate, SourceFilters, SourcePage, SourceRead, SourceUpdate
from src.storage.config import storage_settings
from src.users.models import AppUser

# Management is admin-only. The check is router-level so it runs before the ID lookup:
# non-admins cannot probe which IDs exist.
router = APIRouter(prefix="/sources", tags=["sources"], dependencies=[Depends(require_admin)])
# Logos are also shown to users who were granted a password of the source.
reader_router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("", response_model=SourcePage, summary="List sources (admin)")
async def list_sources(
    filters: SourceFilters = Depends(),
    page: PaginationParams = Depends(pagination_params),
    _: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
) -> SourcePage:
    items, total, credential_total = await service.list_sources(db, filters, page)
    return SourcePage.model_validate(
        {
            "items": items,
            "total": total,
            "credential_total": credential_total,
            "limit": page.limit,
            "offset": page.offset,
        }
    )


@router.post(
    "", response_model=SourceRead, status_code=status.HTTP_201_CREATED, summary="Create (admin)"
)
async def create_source(
    data: SourceCreate,
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> Source:
    return await service.create_source(db, data, admin, ip)


@router.get("/{source_id}", response_model=SourceRead, summary="Source details (admin)")
async def get_source(
    source: Source = Depends(valid_source_id), _: AppUser = Depends(require_admin)
) -> Source:
    return source


@router.patch("/{source_id}", response_model=SourceRead, summary="Edit a source (admin)")
async def update_source(
    data: SourceUpdate,
    source: Source = Depends(valid_source_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> Source:
    return await service.update_source(db, source, data, admin, ip)


@router.delete(
    "/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a source with all its passwords (admin)",
)
async def delete_source(
    source: Source = Depends(valid_source_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.delete_source(db, source, admin, ip)


@reader_router.get(
    "/{source_id}/logo", response_class=FileResponse, summary="Logo (admin or granted user)"
)
async def get_logo(source: Source = Depends(readable_source)) -> FileResponse:
    logo = service.get_logo(source)
    return FileResponse(
        logo.path, media_type=logo.media_type, headers={"Cache-Control": "private, no-store"}
    )


@router.put("/{source_id}/logo", response_model=SourceRead, summary="Upload a logo (admin)")
async def set_logo(
    file: UploadFile = File(...),
    source: Source = Depends(valid_source_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> Source:
    data = await file.read(storage_settings.MAX_IMAGE_BYTES + 1)
    return await service.set_logo(db, source, data, admin, ip)


@router.delete(
    "/{source_id}/logo", status_code=status.HTTP_204_NO_CONTENT, summary="Remove logo (admin)"
)
async def delete_logo(
    source: Source = Depends(valid_source_id),
    admin: AppUser = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
    ip: str | None = Depends(client_ip),
) -> None:
    await service.delete_logo(db, source, admin, ip)
