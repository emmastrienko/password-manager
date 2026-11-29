"""Access use cases. Every public function without a leading underscore is one
transaction and commits, except the `revoke_*_for_*` building blocks used by
the clients and users services."""

import uuid
from collections import defaultdict
from collections.abc import Sequence

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.access.exceptions import AccessNotFound
from src.access.models import ClientAccess, CredentialAccess
from src.access.queries import accessible_credential_ids, effective_access, has_access
from src.access.schemas import (
    AccessGrant,
    AccessibleCredential,
    ClientGrant,
    ClientGrantee,
    CredentialGrantee,
    GrantResult,
    MyCredentialFilters,
    RevokeResult,
    UserAccess,
)
from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.clients.exceptions import ClientNotFound
from src.clients.models import Client
from src.clients.schemas import ClientRef
from src.credentials import service as credentials_service
from src.credentials.exceptions import CredentialNotFound
from src.credentials.models import Credential
from src.credentials.schemas import CredentialRead, CredentialSearch
from src.pagination import PaginationParams
from src.sources.models import Source
from src.users.constants import UserStatus
from src.users.exceptions import UserOffboarded
from src.users.models import AppUser
from src.users.schemas import UserRef
from src.utils import utcnow

# ---- Queries ----


async def can_access(session: AsyncSession, user_id: uuid.UUID, credential_id: uuid.UUID) -> bool:
    return bool(await session.scalar(select(has_access(user_id, credential_id))))


async def can_see_source(session: AsyncSession, user_id: uuid.UUID, source_id: uuid.UUID) -> bool:
    """True if the user can see at least one password of the source (e.g. for its logo)."""
    found = await session.scalar(
        select(Credential.id)
        .where(
            Credential.source_id == source_id,
            Credential.deleted_at.is_(None),
            accessible_credential_ids(user_id),
        )
        .limit(1)
    )
    return found is not None


async def list_my_credentials(
    session: AsyncSession, user: AppUser, filters: MyCredentialFilters, page: PaginationParams
) -> tuple[Sequence[Credential], int, int, Sequence[Source]]:
    """The passwords granted to the user (directly or through clients), with the number
    of their sources under the same filters and the options for the source filter."""
    mine = accessible_credential_ids(user.id)
    conditions = [
        mine,
        *credentials_service.search_conditions(
            CredentialSearch(q=filters.q, source_id=filters.source_id)
        ),
    ]
    items, total = await credentials_service.list_page(session, conditions, page)
    source_total = (
        await session.scalar(
            select(func.count(func.distinct(Credential.source_id))).where(*conditions)
        )
        or 0
    )
    sources = await session.scalars(
        select(Source)
        .where(
            Source.id.in_(select(Credential.source_id).where(Credential.deleted_at.is_(None), mine))
        )
        .order_by(func.lower(Source.name), Source.id)
    )
    return items, total, source_total, sources.all()


async def user_access(session: AsyncSession, user: AppUser) -> UserAccess:
    """Everything the user can see and why (US-15): direct grants and client grants."""
    access = effective_access()
    direct: set[uuid.UUID] = set()
    via: defaultdict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
    for credential_id, client_id in await session.execute(
        select(access.c.credential_id, access.c.via_client_id).where(access.c.user_id == user.id)
    ):
        if client_id is None:
            direct.add(credential_id)
        else:
            via[credential_id].add(client_id)

    credential_ids = direct | via.keys()
    credentials = await session.scalars(
        select(Credential)
        .join(Source, Source.id == Credential.source_id)
        .where(Credential.id.in_(credential_ids))
        .order_by(func.lower(Source.name), func.lower(Credential.login), Credential.id)
    )
    grants = (
        await session.execute(
            select(ClientAccess.granted_at, Client)
            .join(Client, Client.id == ClientAccess.client_id)
            .where(
                ClientAccess.user_id == user.id,
                ClientAccess.revoked_at.is_(None),
                Client.deleted_at.is_(None),
            )
            .order_by(func.lower(Client.full_name), Client.id)
        )
    ).all()
    clients = {client.id: client for _, client in grants}
    counts = await _credential_counts(session, list(clients))

    def refs(client_ids: set[uuid.UUID]) -> list[ClientRef]:
        found = [clients[client_id] for client_id in client_ids if client_id in clients]
        return [ClientRef.model_validate(c) for c in sorted(found, key=lambda c: c.full_name)]

    return UserAccess(
        credentials=[
            AccessibleCredential(
                credential=CredentialRead.model_validate(credential),
                direct=credential.id in direct,
                via_clients=refs(via[credential.id]),
            )
            for credential in credentials.unique()
        ],
        clients=[
            ClientGrant(
                client=ClientRef.model_validate(client),
                credential_count=counts.get(client.id, 0),
                granted_at=granted_at,
            )
            for granted_at, client in grants
        ],
    )


async def client_grantees(session: AsyncSession, client: Client) -> list[ClientGrantee]:
    rows = await session.execute(
        select(ClientAccess.granted_at, AppUser)
        .join(AppUser, AppUser.id == ClientAccess.user_id)
        .where(
            ClientAccess.client_id == client.id,
            ClientAccess.revoked_at.is_(None),
            AppUser.deleted_at.is_(None),
        )
        .order_by(func.lower(AppUser.full_name), AppUser.id)
    )
    return [
        ClientGrantee(user=UserRef.model_validate(user), granted_at=granted_at)
        for granted_at, user in rows
    ]


async def credential_grantees(
    session: AsyncSession, credential: Credential
) -> list[CredentialGrantee]:
    """Everyone who can see the password (ТЗ 4.4), with how and since when."""
    direct = await session.execute(
        select(CredentialAccess.granted_at, AppUser)
        .join(AppUser, AppUser.id == CredentialAccess.user_id)
        .where(
            CredentialAccess.credential_id == credential.id,
            CredentialAccess.revoked_at.is_(None),
            AppUser.deleted_at.is_(None),
        )
    )
    found: dict[uuid.UUID, CredentialGrantee] = {
        user.id: CredentialGrantee(
            user=UserRef.model_validate(user), granted_at=granted_at, direct=True, via_client=None
        )
        for granted_at, user in direct
    }
    if credential.client is not None:
        client = ClientRef.model_validate(credential.client)
        for grantee in await client_grantees(session, credential.client):
            known = found.get(grantee.user.id)
            if known is None:
                found[grantee.user.id] = CredentialGrantee(
                    user=grantee.user,
                    granted_at=grantee.granted_at,
                    direct=False,
                    via_client=client,
                )
            else:
                known.via_client = client
                known.granted_at = min(known.granted_at, grantee.granted_at)
    # The database orders names by its collation, like every other list.
    order = await session.scalars(
        select(AppUser.id)
        .where(AppUser.id.in_(found))
        .order_by(func.lower(AppUser.full_name), AppUser.id)
    )
    return [found[user_id] for user_id in order]


# ---- Commands ----


async def grant(
    session: AsyncSession, user: AppUser, data: AccessGrant, actor: AppUser, ip: str | None
) -> GrantResult:
    """Grant passwords and whole clients; grants that already exist are skipped."""
    if user.status == UserStatus.OFFBOARDED:
        raise UserOffboarded
    credential_ids = await _existing_credentials(session, set(data.credential_ids))
    client_ids = await _existing_clients(session, set(data.client_ids))

    new_credentials = credential_ids - set(
        await session.scalars(
            select(CredentialAccess.credential_id).where(
                CredentialAccess.user_id == user.id,
                CredentialAccess.revoked_at.is_(None),
                CredentialAccess.credential_id.in_(credential_ids),
            )
        )
    )
    new_clients = client_ids - set(
        await session.scalars(
            select(ClientAccess.client_id).where(
                ClientAccess.user_id == user.id,
                ClientAccess.revoked_at.is_(None),
                ClientAccess.client_id.in_(client_ids),
            )
        )
    )

    for credential_id in sorted(new_credentials):
        session.add(
            CredentialAccess(user_id=user.id, credential_id=credential_id, granted_by_id=actor.id)
        )
        _audit(
            session,
            AuditAction.ACCESS_GRANTED,
            AuditEntity.CREDENTIAL,
            credential_id,
            user,
            actor,
            ip,
        )
    for client_id in sorted(new_clients):
        session.add(ClientAccess(user_id=user.id, client_id=client_id, granted_by_id=actor.id))
        _audit(session, AuditAction.ACCESS_GRANTED, AuditEntity.CLIENT, client_id, user, actor, ip)
    await session.commit()
    return GrantResult(credentials_added=len(new_credentials), clients_added=len(new_clients))


async def revoke_credential(
    session: AsyncSession,
    user: AppUser,
    credential_id: uuid.UUID,
    actor: AppUser,
    ip: str | None,
) -> RevokeResult:
    """Revoke a direct grant. The user may keep seeing the password through a client."""
    grant_row = await session.scalar(
        select(CredentialAccess).where(
            CredentialAccess.user_id == user.id,
            CredentialAccess.credential_id == credential_id,
            CredentialAccess.revoked_at.is_(None),
        )
    )
    if grant_row is None:
        raise AccessNotFound
    grant_row.revoked_at = utcnow()
    grant_row.revoked_by_id = actor.id
    _audit(
        session, AuditAction.ACCESS_REVOKED, AuditEntity.CREDENTIAL, credential_id, user, actor, ip
    )
    await session.commit()
    return RevokeResult(still_accessible=await can_access(session, user.id, credential_id))


async def revoke_client(
    session: AsyncSession, user: AppUser, client_id: uuid.UUID, actor: AppUser, ip: str | None
) -> None:
    grant_row = await session.scalar(
        select(ClientAccess).where(
            ClientAccess.user_id == user.id,
            ClientAccess.client_id == client_id,
            ClientAccess.revoked_at.is_(None),
        )
    )
    if grant_row is None:
        raise AccessNotFound
    grant_row.revoked_at = utcnow()
    grant_row.revoked_by_id = actor.id
    _audit(session, AuditAction.ACCESS_REVOKED, AuditEntity.CLIENT, client_id, user, actor, ip)
    await session.commit()


# ---- Building blocks (no commit) ----


async def revoke_all_for_user(session: AsyncSession, user_id: uuid.UUID, actor: AppUser) -> int:
    """Revoke every grant of a user (deletion, and later offboarding); returns how many."""
    revoked = 0
    for model in (CredentialAccess, ClientAccess):
        result = await session.execute(
            update(model)
            .where(model.user_id == user_id, model.revoked_at.is_(None))
            .values(revoked_at=utcnow(), revoked_by_id=actor.id)
            .execution_options(synchronize_session=False)
        )
        revoked += result.rowcount  # type: ignore[attr-defined]
    return revoked


async def revoke_for_client(session: AsyncSession, client_id: uuid.UUID, actor: AppUser) -> int:
    """Revoke every grant on a client being deleted; returns how many."""
    result = await session.execute(
        update(ClientAccess)
        .where(ClientAccess.client_id == client_id, ClientAccess.revoked_at.is_(None))
        .values(revoked_at=utcnow(), revoked_by_id=actor.id)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount  # type: ignore[attr-defined, no-any-return]


# ---- Internals ----


async def _existing_credentials(session: AsyncSession, ids: set[uuid.UUID]) -> set[uuid.UUID]:
    """Any unknown or deleted ID fails the whole request (nothing is granted)."""
    if not ids:
        return set()
    found = set(
        await session.scalars(
            select(Credential.id).where(Credential.id.in_(ids), Credential.deleted_at.is_(None))
        )
    )
    if found != ids:
        raise CredentialNotFound
    return found


async def _existing_clients(session: AsyncSession, ids: set[uuid.UUID]) -> set[uuid.UUID]:
    if not ids:
        return set()
    found = set(
        await session.scalars(
            select(Client.id).where(Client.id.in_(ids), Client.deleted_at.is_(None))
        )
    )
    if found != ids:
        raise ClientNotFound
    return found


async def _credential_counts(
    session: AsyncSession, client_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    if not client_ids:
        return {}
    rows = await session.execute(
        select(Credential.client_id, func.count(Credential.id))
        .where(Credential.client_id.in_(client_ids), Credential.deleted_at.is_(None))
        .group_by(Credential.client_id)
    )
    return {client_id: count for client_id, count in rows if client_id is not None}


def _audit(
    session: AsyncSession,
    action: AuditAction,
    entity_type: AuditEntity,
    entity_id: uuid.UUID,
    user: AppUser,
    actor: AppUser,
    ip: str | None,
) -> None:
    audit_service.record(
        session,
        action,
        actor_id=actor.id,
        entity_type=entity_type,
        entity_id=entity_id,
        meta={"user_id": str(user.id)},
        ip=ip,
    )
