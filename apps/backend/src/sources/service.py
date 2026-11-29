"""Source use cases. Every public function is one transaction and commits."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import with_expression

from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.credentials import service as credentials_service
from src.credentials.models import Credential
from src.pagination import PaginationParams
from src.passwords.schemas import PasswordPolicy
from src.search import contains
from src.sources.exceptions import LogoNotFound, SourceNameTaken, SourceNotFound
from src.sources.models import Source
from src.sources.schemas import SourceCreate, SourceFilters, SourceUpdate
from src.storage import service as storage_service
from src.storage.constants import StorageFolder
from src.storage.service import StoredFile
from src.users.models import AppUser
from src.utils import utcnow

# ---- Queries ----


async def list_sources(
    session: AsyncSession, filters: SourceFilters, page: PaginationParams
) -> tuple[Sequence[Source], int, int]:
    """Returns the page, the number of sources and the number of their credentials,
    all computed with the same filters so dashboard counters match the list."""
    conditions = _filters(filters)
    total = await session.scalar(select(func.count(Source.id)).where(*conditions)) or 0
    credential_total = (
        await session.scalar(
            select(func.count(Credential.id))
            .join(Source, Credential.source_id == Source.id)
            .where(Credential.deleted_at.is_(None), *conditions)
        )
        or 0
    )
    items = await session.scalars(
        _with_counts()
        .where(*conditions)
        .order_by(func.lower(Source.name), Source.id)
        .limit(page.limit)
        .offset(page.offset)
    )
    return items.all(), total, credential_total


async def get_source(session: AsyncSession, source_id: uuid.UUID) -> Source:
    source = await session.scalar(
        _with_counts()
        .where(Source.id == source_id, Source.deleted_at.is_(None))
        # Refresh an instance already in the session so the count is current.
        .execution_options(populate_existing=True)
    )
    if source is None:
        raise SourceNotFound
    return source


async def password_policy(session: AsyncSession, source_id: uuid.UUID) -> PasswordPolicy | None:
    source = await get_source(session, source_id)
    return PasswordPolicy.model_validate(source.password_policy) if source.password_policy else None


def get_logo(source: Source) -> StoredFile:
    if source.logo_path is None:
        raise LogoNotFound
    return storage_service.open_image(source.logo_path)


# ---- Commands ----


async def create_source(
    session: AsyncSession, data: SourceCreate, actor: AppUser, ip: str | None
) -> Source:
    await _ensure_name_free(session, data.name)
    source = Source(
        name=data.name,
        url=data.url,
        password_policy=data.password_policy.model_dump() if data.password_policy else None,
    )
    session.add(source)
    await session.flush()
    _audit(session, AuditAction.SOURCE_CREATED, source, actor, ip, {"name": source.name})
    await session.commit()
    return await get_source(session, source.id)


async def update_source(
    session: AsyncSession, source: Source, data: SourceUpdate, actor: AppUser, ip: str | None
) -> Source:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name") and changes["name"].lower() != source.name.lower():
        await _ensure_name_free(session, changes["name"])
    if changes.get("name"):
        source.name = changes["name"]
    if "url" in changes:
        source.url = changes["url"]
    if "password_policy" in changes:
        source.password_policy = changes["password_policy"]  # already a dict (or None)
    _audit(session, AuditAction.SOURCE_UPDATED, source, actor, ip, {"fields": sorted(changes)})
    await session.commit()
    return await get_source(session, source.id)


async def delete_source(
    session: AsyncSession, source: Source, actor: AppUser, ip: str | None
) -> None:
    """Soft-delete the source together with all of its credentials."""
    deleted_credentials = await credentials_service.delete_for_source(session, source.id, actor)
    source.deleted_at = utcnow()
    _audit(
        session,
        AuditAction.SOURCE_DELETED,
        source,
        actor,
        ip,
        {"name": source.name, "deleted_credentials": deleted_credentials},
    )
    await session.commit()


async def set_logo(
    session: AsyncSession, source: Source, data: bytes, actor: AppUser, ip: str | None
) -> Source:
    new_path = await storage_service.save_image(data, StorageFolder.SOURCE_LOGOS, str(source.id))
    old_path, source.logo_path = source.logo_path, new_path
    _audit(session, AuditAction.SOURCE_LOGO_UPDATED, source, actor, ip)
    await session.commit()
    if old_path:
        await storage_service.delete(old_path)
    return await get_source(session, source.id)


async def delete_logo(
    session: AsyncSession, source: Source, actor: AppUser, ip: str | None
) -> None:
    old_path, source.logo_path = source.logo_path, None
    if old_path is None:
        return
    _audit(session, AuditAction.SOURCE_LOGO_UPDATED, source, actor, ip, {"removed": True})
    await session.commit()
    await storage_service.delete(old_path)


# ---- Internals ----


def _with_counts() -> Select[tuple[Source]]:
    """Sources with the number of their non-deleted credentials."""
    credential_count = (
        select(func.count(Credential.id))
        .where(Credential.source_id == Source.id, Credential.deleted_at.is_(None))
        .correlate(Source)
        .scalar_subquery()
    )
    return select(Source).options(with_expression(Source.credential_count, credential_count))


def _filters(filters: SourceFilters) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = [Source.deleted_at.is_(None)]
    if filters.q:
        conditions.append(or_(contains(Source.name, filters.q), contains(Source.url, filters.q)))
    if filters.source_id:
        conditions.append(Source.id == filters.source_id)
    return conditions


async def _ensure_name_free(session: AsyncSession, name: str) -> None:
    taken = await session.scalar(
        select(Source.id).where(
            Source.deleted_at.is_(None), func.lower(Source.name) == name.lower()
        )
    )
    if taken is not None:
        raise SourceNameTaken


def _audit(
    session: AsyncSession,
    action: AuditAction,
    source: Source,
    actor: AppUser,
    ip: str | None,
    meta: dict[str, object] | None = None,
) -> None:
    audit_service.record(
        session,
        action,
        actor_id=actor.id,
        entity_type=AuditEntity.SOURCE,
        entity_id=source.id,
        meta=meta,
        ip=ip,
    )
