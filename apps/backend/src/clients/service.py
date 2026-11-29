"""Client use cases. Every public function is one transaction and commits."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import with_expression

from src.access import service as access_service
from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.clients.exceptions import ClientNotFound
from src.clients.models import Client
from src.clients.schemas import ClientCreate, ClientFilters, ClientUpdate
from src.credentials import service as credentials_service
from src.credentials.models import Credential
from src.pagination import PaginationParams
from src.search import contains
from src.users.models import AppUser
from src.utils import utcnow

# ---- Queries ----


async def list_clients(
    session: AsyncSession, filters: ClientFilters, page: PaginationParams
) -> tuple[Sequence[Client], int, int]:
    """Returns the page, the number of clients and the number of their credentials,
    all computed with the same filters so dashboard counters match the list."""
    conditions = _filters(filters)
    total = await session.scalar(select(func.count(Client.id)).where(*conditions)) or 0
    credential_total = (
        await session.scalar(
            select(func.count(Credential.id))
            .join(Client, Credential.client_id == Client.id)
            .where(Credential.deleted_at.is_(None), *conditions)
        )
        or 0
    )
    items = await session.scalars(
        _with_counts()
        .where(*conditions)
        .order_by(func.lower(Client.full_name), Client.id)
        .limit(page.limit)
        .offset(page.offset)
    )
    return items.all(), total, credential_total


async def get_client(session: AsyncSession, client_id: uuid.UUID) -> Client:
    client = await session.scalar(
        _with_counts()
        .where(Client.id == client_id, Client.deleted_at.is_(None))
        # Refresh an instance already in the session so the count is current.
        .execution_options(populate_existing=True)
    )
    if client is None:
        raise ClientNotFound
    return client


# ---- Commands ----


async def create_client(
    session: AsyncSession, data: ClientCreate, actor: AppUser, ip: str | None
) -> Client:
    client = Client(full_name=data.full_name, phone=data.phone)
    session.add(client)
    await session.flush()
    _audit(session, AuditAction.CLIENT_CREATED, client, actor, ip, {"full_name": client.full_name})
    await session.commit()
    return await get_client(session, client.id)


async def update_client(
    session: AsyncSession, client: Client, data: ClientUpdate, actor: AppUser, ip: str | None
) -> Client:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("full_name"):
        client.full_name = changes["full_name"]
    if "phone" in changes:
        client.phone = changes["phone"]
    _audit(session, AuditAction.CLIENT_UPDATED, client, actor, ip, {"fields": sorted(changes)})
    await session.commit()
    return await get_client(session, client.id)


async def delete_client(
    session: AsyncSession, client: Client, actor: AppUser, ip: str | None
) -> None:
    """Soft-delete the client. Its passwords stay (they belong to the sources) but are
    unlinked, and everyone who had access through the client loses it."""
    unlinked = await credentials_service.unlink_client(session, client.id)
    revoked = await access_service.revoke_for_client(session, client.id, actor)
    client.deleted_at = utcnow()
    _audit(
        session,
        AuditAction.CLIENT_DELETED,
        client,
        actor,
        ip,
        {
            "full_name": client.full_name,
            "unlinked_credentials": unlinked,
            "revoked_access": revoked,
        },
    )
    await session.commit()


# ---- Internals ----


def _with_counts() -> Select[tuple[Client]]:
    """Clients with the number of their non-deleted credentials and of their sources."""

    def count(what: ColumnElement[int]) -> ColumnElement[int]:
        return (
            select(what)
            .where(Credential.client_id == Client.id, Credential.deleted_at.is_(None))
            .correlate(Client)
            .scalar_subquery()
        )

    return select(Client).options(
        with_expression(Client.credential_count, count(func.count(Credential.id))),
        with_expression(
            Client.source_count, count(func.count(func.distinct(Credential.source_id)))
        ),
    )


def _filters(filters: ClientFilters) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = [Client.deleted_at.is_(None)]
    if filters.q:
        conditions.append(
            or_(contains(Client.full_name, filters.q), contains(Client.phone, filters.q))
        )
    return conditions


def _audit(
    session: AsyncSession,
    action: AuditAction,
    client: Client,
    actor: AppUser,
    ip: str | None,
    meta: dict[str, object] | None = None,
) -> None:
    audit_service.record(
        session,
        action,
        actor_id=actor.id,
        entity_type=AuditEntity.CLIENT,
        entity_id=client.id,
        meta=meta,
        ip=ip,
    )
