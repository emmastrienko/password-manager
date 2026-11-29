"""Credential use cases. Every public function without a leading underscore is one
transaction and commits, except `delete_for_source`, a building block for sources."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, Select, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from src.access.queries import accessible_credential_ids, effective_access
from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.clients.exceptions import ClientNotFound
from src.clients.models import Client
from src.credentials.comments import sanitize_comment
from src.credentials.constants import (
    CredentialStatus,
    RevealPurpose,
    SecretState,
    comment_context,
    password_context,
)
from src.credentials.exceptions import (
    CredentialChanged,
    CredentialLoginTaken,
    CredentialNotFound,
    CredentialRotationPending,
)
from src.credentials.models import Credential, CredentialSecret
from src.credentials.schemas import (
    CredentialCreate,
    CredentialFilters,
    CredentialSearch,
    CredentialSecrets,
    CredentialUpdate,
    SourceCredentialRead,
)
from src.crypto import service as crypto
from src.pagination import PaginationParams
from src.rotation import tasks as rotation_tasks
from src.search import contains
from src.sources.models import Source
from src.users.models import AppUser
from src.utils import utcnow

# ---- Queries ----


async def list_for_source(
    session: AsyncSession, source: Source, filters: CredentialFilters, page: PaginationParams
) -> tuple[list[SourceCredentialRead], int, int, Sequence[AppUser]]:
    """One page of the source's passwords with how many people see each, the number of
    people who see any of the filtered passwords, and the options for the user filter."""
    in_source = [Credential.deleted_at.is_(None), Credential.source_id == source.id]
    conditions = list(in_source)
    if filters.q:
        conditions.append(
            or_(
                contains(Credential.login, filters.q),
                Credential.client_id.in_(
                    select(Client.id).where(contains(Client.full_name, filters.q))
                ),
            )
        )
    if filters.user_id:
        conditions.append(accessible_credential_ids(filters.user_id))
    items, total = await list_page(session, conditions, page)

    access = effective_access()
    user_total = (
        await session.scalar(
            select(func.count(func.distinct(access.c.user_id))).where(
                access.c.credential_id.in_(select(Credential.id).where(*conditions))
            )
        )
        or 0
    )
    counts: dict[uuid.UUID, int] = {
        credential_id: count
        for credential_id, count in await session.execute(
            select(access.c.credential_id, func.count(func.distinct(access.c.user_id)))
            .where(access.c.credential_id.in_([item.id for item in items]))
            .group_by(access.c.credential_id)
        )
    }
    users = await session.scalars(
        select(AppUser)
        .where(
            AppUser.deleted_at.is_(None),
            AppUser.id.in_(
                select(access.c.user_id).where(
                    access.c.credential_id.in_(select(Credential.id).where(*in_source))
                )
            ),
        )
        .order_by(func.lower(AppUser.full_name), AppUser.id)
    )
    reads = [
        SourceCredentialRead.model_validate(item).model_copy(
            update={"user_count": counts.get(item.id, 0)}
        )
        for item in items
    ]
    return reads, total, user_total, users.all()


async def search_credentials(
    session: AsyncSession, filters: CredentialSearch, page: PaginationParams
) -> tuple[Sequence[Credential], int]:
    """All passwords (admin): by login or source name, optionally of one source/client."""
    return await list_page(session, search_conditions(filters), page)


async def get_credential(session: AsyncSession, credential_id: uuid.UUID) -> Credential:
    credential = await session.scalar(
        _not_deleted()
        .where(Credential.id == credential_id)
        # Reload an instance already in the session: source/client may have changed.
        .execution_options(populate_existing=True)
    )
    if credential is None:
        raise CredentialNotFound
    return credential


# ---- Query building blocks (shared with access) ----


def search_conditions(filters: CredentialSearch) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = [Credential.deleted_at.is_(None)]
    if filters.q:
        conditions.append(
            or_(
                contains(Credential.login, filters.q),
                Credential.source_id.in_(select(Source.id).where(contains(Source.name, filters.q))),
            )
        )
    if filters.source_id:
        conditions.append(Credential.source_id == filters.source_id)
    if filters.client_id:
        conditions.append(Credential.client_id == filters.client_id)
    return conditions


async def list_page(
    session: AsyncSession, conditions: Sequence[ColumnElement[bool]], page: PaginationParams
) -> tuple[Sequence[Credential], int]:
    total = await session.scalar(select(func.count(Credential.id)).where(*conditions)) or 0
    items = await session.scalars(
        select(Credential)
        .where(*conditions)
        .order_by(func.lower(Credential.login), Credential.id)
        .limit(page.limit)
        .offset(page.offset)
    )
    return items.unique().all(), total


# ---- Commands ----


async def create_credential(
    session: AsyncSession, source: Source, data: CredentialCreate, actor: AppUser, ip: str | None
) -> Credential:
    await _ensure_login_free(session, source.id, data.login)
    if data.client_id:
        await _ensure_client_exists(session, data.client_id)

    # The id is needed before INSERT: it is part of the encryption context.
    credential_id: uuid.UUID = await session.scalar(select(func.uuidv7()))  # type: ignore[assignment]
    credential = Credential(
        id=credential_id,
        source_id=source.id,
        client_id=data.client_id,
        login=data.login,
        comment_enc=_encrypt_comment(credential_id, data.comment),
    )
    session.add(credential)
    session.add(_new_secret(credential_id, data.password, actor))
    _audit(session, AuditAction.CREDENTIAL_CREATED, credential, actor, ip, {"login": data.login})
    await session.commit()
    return await get_credential(session, credential_id)


async def update_credential(
    session: AsyncSession,
    credential: Credential,
    data: CredentialUpdate,
    expected_version: int,
    actor: AppUser,
    ip: str | None,
) -> Credential:
    """Apply an edit made on `expected_version`; refuses if someone saved in between."""
    if credential.version != expected_version:
        raise CredentialChanged
    changes = data.model_dump(exclude_unset=True)

    if changes.get("login") and changes["login"].lower() != credential.login.lower():
        await _ensure_login_free(session, credential.source_id, changes["login"])
    if changes.get("login"):
        credential.login = changes["login"]
    if "client_id" in changes and changes["client_id"] != credential.client_id:
        if changes["client_id"]:
            await _ensure_client_exists(session, changes["client_id"])
        credential.client_id = changes["client_id"]
    if "comment" in changes:
        credential.comment_enc = _encrypt_comment(credential.id, changes["comment"])
    if changes.get("password"):
        # Overwriting now would be undone when the pending change is confirmed.
        if credential.status == CredentialStatus.ROTATION_PENDING:
            raise CredentialRotationPending
        await _replace_password(session, credential, changes["password"], actor)
        _audit(session, AuditAction.CREDENTIAL_PASSWORD_CHANGED, credential, actor, ip)

    _audit(
        session, AuditAction.CREDENTIAL_UPDATED, credential, actor, ip, {"fields": sorted(changes)}
    )
    try:
        await session.commit()
    except StaleDataError as error:  # a concurrent save won the race after our check
        await session.rollback()
        raise CredentialChanged from error
    # Re-read: updated_at is set by the database and the client may have changed.
    return await get_credential(session, credential.id)


async def delete_credential(
    session: AsyncSession, credential: Credential, actor: AppUser, ip: str | None
) -> None:
    credential.deleted_at = utcnow()
    await rotation_tasks.cancel_for_credentials(
        session, [credential.id], actor.id, "The password was deleted"
    )
    _audit(session, AuditAction.CREDENTIAL_DELETED, credential, actor, ip)
    await session.commit()


async def reveal(
    session: AsyncSession,
    credential: Credential,
    actor: AppUser,
    ip: str | None,
    purpose: RevealPurpose = RevealPurpose.VIEW,
) -> CredentialSecrets:
    """Decrypt the current password and the comment. Every call is audited, with why."""
    secret = await session.scalar(
        select(CredentialSecret).where(
            CredentialSecret.credential_id == credential.id,
            CredentialSecret.state == SecretState.ACTIVE,
        )
    )
    if secret is None:
        raise CredentialNotFound
    secrets = CredentialSecrets(
        password=crypto.decrypt(secret.ciphertext, context=password_context(credential.id)),
        comment=(
            crypto.decrypt(credential.comment_enc, context=comment_context(credential.id))
            if credential.comment_enc
            else None
        ),
    )
    _audit(session, AuditAction.CREDENTIAL_REVEALED, credential, actor, ip, {"purpose": purpose})
    await session.commit()
    return secrets


# ---- Building blocks (no commit) ----


async def delete_for_source(session: AsyncSession, source_id: uuid.UUID, actor: AppUser) -> int:
    """Soft-delete every credential of a source; returns how many were deleted."""
    deleted = list(
        await session.scalars(
            update(Credential)
            .where(Credential.source_id == source_id, Credential.deleted_at.is_(None))
            .values(deleted_at=utcnow())
            .returning(Credential.id)
            .execution_options(synchronize_session=False)
        )
    )
    await rotation_tasks.cancel_for_credentials(
        session, deleted, actor.id, "The source was deleted"
    )
    return len(deleted)


async def add_pending_secret(
    session: AsyncSession, credential: Credential, password: str, actor: AppUser
) -> CredentialSecret:
    """Store a new password as pending: users keep the active one until it is confirmed
    that the site uses the new one (two-phase rotation)."""
    secret = CredentialSecret(
        credential_id=credential.id,
        ciphertext=crypto.encrypt(password, context=password_context(credential.id)),
        state=SecretState.PENDING,
        created_by_id=actor.id,
    )
    session.add(secret)
    credential.status = CredentialStatus.ROTATION_PENDING
    await session.flush()
    return secret


async def activate_pending(session: AsyncSession, credential: Credential) -> None:
    """The site now uses the pending password: it becomes active, the old one history."""
    now = utcnow()
    await session.execute(
        update(CredentialSecret)
        .where(
            CredentialSecret.credential_id == credential.id,
            CredentialSecret.state == SecretState.ACTIVE,
        )
        .values(state=SecretState.RETIRED, retired_at=now)
        .execution_options(synchronize_session=False)
    )
    await session.execute(
        update(CredentialSecret)
        .where(
            CredentialSecret.credential_id == credential.id,
            CredentialSecret.state == SecretState.PENDING,
        )
        .values(state=SecretState.ACTIVE, activated_at=now)
        .execution_options(synchronize_session=False)
    )
    credential.status = CredentialStatus.ACTIVE
    credential.password_changed_at = now


async def pending_password(session: AsyncSession, credential: Credential) -> str:
    """Decrypt the pending password (for the admin changing it on the site)."""
    secret = await session.scalar(
        select(CredentialSecret).where(
            CredentialSecret.credential_id == credential.id,
            CredentialSecret.state == SecretState.PENDING,
        )
    )
    if secret is None:
        raise CredentialNotFound
    return crypto.decrypt(secret.ciphertext, context=password_context(credential.id))


async def unlink_client(session: AsyncSession, client_id: uuid.UUID) -> int:
    """Detach every credential from a client being deleted; returns how many."""
    result = await session.execute(
        update(Credential)
        .where(Credential.client_id == client_id)
        .values(client_id=None)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount  # type: ignore[attr-defined, no-any-return]


# ---- Internals ----


def _not_deleted() -> Select[tuple[Credential]]:
    return select(Credential).where(Credential.deleted_at.is_(None))


async def _ensure_login_free(session: AsyncSession, source_id: uuid.UUID, login: str) -> None:
    taken = await session.scalar(
        _not_deleted().where(
            Credential.source_id == source_id, func.lower(Credential.login) == login.lower()
        )
    )
    if taken is not None:
        raise CredentialLoginTaken


async def _ensure_client_exists(session: AsyncSession, client_id: uuid.UUID) -> None:
    found = await session.scalar(
        select(Client.id).where(Client.id == client_id, Client.deleted_at.is_(None))
    )
    if found is None:
        raise ClientNotFound


def _new_secret(credential_id: uuid.UUID, password: str, actor: AppUser) -> CredentialSecret:
    return CredentialSecret(
        credential_id=credential_id,
        ciphertext=crypto.encrypt(password, context=password_context(credential_id)),
        state=SecretState.ACTIVE,
        created_by_id=actor.id,
        activated_at=utcnow(),
    )


async def _replace_password(
    session: AsyncSession, credential: Credential, password: str, actor: AppUser
) -> None:
    """The current password becomes history; the new one is active right away."""
    now = utcnow()
    await session.execute(
        update(CredentialSecret)
        .where(
            CredentialSecret.credential_id == credential.id,
            CredentialSecret.state == SecretState.ACTIVE,
        )
        .values(state=SecretState.RETIRED, retired_at=now)
        .execution_options(synchronize_session=False)
    )
    session.add(_new_secret(credential.id, password, actor))
    credential.password_changed_at = now


def _encrypt_comment(credential_id: uuid.UUID, html: str | None) -> bytes | None:
    cleaned = sanitize_comment(html)
    return crypto.encrypt(cleaned, context=comment_context(credential_id)) if cleaned else None


def _audit(
    session: AsyncSession,
    action: AuditAction,
    credential: Credential,
    actor: AppUser,
    ip: str | None,
    meta: dict[str, object] | None = None,
) -> None:
    audit_service.record(
        session,
        action,
        actor_id=actor.id,
        entity_type=AuditEntity.CREDENTIAL,
        entity_id=credential.id,
        meta={"source_id": str(credential.source_id), **(meta or {})},
        ip=ip,
    )
