"""User management use cases. Every public function is one transaction and commits."""

import uuid

from sqlalchemy import Select, func, or_, select, union
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from src.access import service as access_service
from src.access.models import ClientAccess
from src.access.queries import effective_access
from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.auth import security
from src.auth import service as auth_service
from src.credentials.models import Credential
from src.pagination import PaginationParams
from src.passwords.generator import generate_temporary_password
from src.search import contains
from src.storage import service as storage_service
from src.storage.constants import StorageFolder
from src.storage.service import StoredFile
from src.users.constants import UserRole, UserStatus
from src.users.exceptions import (
    CannotModifySelf,
    LastAdmin,
    LoginTaken,
    PhotoNotFound,
    UserNotFound,
    UserOffboarded,
)
from src.users.models import AppUser
from src.users.schemas import UserCreate, UserFilters, UserListItem, UserUpdate
from src.utils import utcnow

# ---- Queries ----


async def list_users(
    session: AsyncSession, filters: UserFilters, page: PaginationParams
) -> tuple[list[UserListItem], int]:
    query = _filtered(_not_deleted(), filters)
    total = await session.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = (
        await session.scalars(
            query.order_by(AppUser.full_name, AppUser.id).limit(page.limit).offset(page.offset)
        )
    ).all()
    counts = await _access_counts(session, [user.id for user in items])
    return [
        UserListItem.model_validate(user).model_copy(update=counts.get(user.id, {}))
        for user in items
    ], total


async def get_user(session: AsyncSession, user_id: uuid.UUID) -> AppUser:
    user = await session.scalar(_not_deleted().where(AppUser.id == user_id))
    if user is None:
        raise UserNotFound
    return user


def get_photo(user: AppUser) -> StoredFile:
    if user.photo_path is None:
        raise PhotoNotFound
    return storage_service.open_image(user.photo_path)


# ---- Commands ----


async def create_user(
    session: AsyncSession, data: UserCreate, actor: AppUser, ip: str | None = None
) -> tuple[AppUser, str]:
    """Create a user with a one-time temporary password, returned to show to the admin once."""
    await _ensure_login_free(session, data.login)
    temporary_password = generate_temporary_password()
    user = AppUser(
        login=data.login,
        full_name=data.full_name,
        phone=data.phone,
        role=data.role,
        password_hash=await run_in_threadpool(security.hash_password, temporary_password),
        must_change_password=True,
    )
    session.add(user)
    await session.flush()
    _audit(session, AuditAction.USER_CREATED, user, actor, ip, {"login": user.login})
    await session.commit()
    return user, temporary_password


async def create_admin(session: AsyncSession, login: str, full_name: str, password: str) -> AppUser:
    """Bootstrap an admin from the CLI with a password chosen by the operator."""
    await _ensure_login_free(session, login)
    user = AppUser(
        login=login,
        full_name=full_name,
        role=UserRole.ADMIN,
        password_hash=await run_in_threadpool(security.hash_password, password),
        must_change_password=False,
    )
    session.add(user)
    await session.flush()
    _audit(session, AuditAction.USER_CREATED, user, None, None, {"login": user.login})
    await session.commit()
    return user


async def update_user(
    session: AsyncSession, user: AppUser, data: UserUpdate, actor: AppUser, ip: str | None = None
) -> AppUser:
    if user.status == UserStatus.OFFBOARDED:
        raise UserOffboarded
    changes = data.model_dump(exclude_unset=True)

    demoted = "role" in changes and changes["role"] != user.role and user.is_admin
    blocked = changes.get("status") == UserStatus.BLOCKED and user.status == UserStatus.ACTIVE
    unblocked = changes.get("status") == UserStatus.ACTIVE and user.status == UserStatus.BLOCKED
    if (demoted or blocked) and user.id == actor.id:
        raise CannotModifySelf
    if demoted or blocked:
        await ensure_not_last_admin(session, user)
    if "login" in changes and changes["login"] != user.login:
        await _ensure_login_free(session, changes["login"], exclude_id=user.id)

    for field, value in changes.items():
        setattr(user, field, value)
    if blocked:
        await auth_service.revoke_all_sessions(session, user)

    if blocked:
        action = AuditAction.USER_BLOCKED
    elif unblocked:
        action = AuditAction.USER_UNBLOCKED
    else:
        action = AuditAction.USER_UPDATED
    _audit(session, action, user, actor, ip, {"fields": sorted(changes)})
    await session.commit()
    return user


async def delete_user(
    session: AsyncSession, user: AppUser, actor: AppUser, ip: str | None = None
) -> None:
    """Soft delete: the row stays for audit history, the login becomes free again."""
    if user.id == actor.id:
        raise CannotModifySelf
    await ensure_not_last_admin(session, user)
    user.deleted_at = utcnow()
    await auth_service.revoke_all_sessions(session, user)
    revoked = await access_service.revoke_all_for_user(session, user.id, actor)
    _audit(session, AuditAction.USER_DELETED, user, actor, ip, {"revoked_access": revoked})
    await session.commit()


async def reset_password(
    session: AsyncSession, user: AppUser, actor: AppUser, ip: str | None = None
) -> str:
    if user.status == UserStatus.OFFBOARDED:
        raise UserOffboarded
    temporary_password = generate_temporary_password()
    user.password_hash = await run_in_threadpool(security.hash_password, temporary_password)
    user.must_change_password = True
    user.failed_login_attempts = 0
    user.locked_until = None
    await auth_service.revoke_all_sessions(session, user)
    _audit(session, AuditAction.USER_PASSWORD_RESET, user, actor, ip)
    await session.commit()
    return temporary_password


async def set_photo(
    session: AsyncSession, user: AppUser, data: bytes, actor: AppUser, ip: str | None = None
) -> AppUser:
    new_path = await storage_service.save_image(data, StorageFolder.USER_PHOTOS, str(user.id))
    old_path, user.photo_path = user.photo_path, new_path
    _audit(session, AuditAction.USER_PHOTO_UPDATED, user, actor, ip)
    await session.commit()
    if old_path:
        await storage_service.delete(old_path)
    return user


async def delete_photo(
    session: AsyncSession, user: AppUser, actor: AppUser, ip: str | None = None
) -> None:
    old_path, user.photo_path = user.photo_path, None
    if old_path is None:
        return
    _audit(session, AuditAction.USER_PHOTO_UPDATED, user, actor, ip, {"removed": True})
    await session.commit()
    await storage_service.delete(old_path)


# ---- Building blocks (no commit) ----


async def ensure_not_last_admin(session: AsyncSession, user: AppUser) -> None:
    """Refuse a change that would leave the system without an active admin."""
    if not user.is_admin or user.status != UserStatus.ACTIVE:
        return
    other_active_admins = await session.scalar(
        select(func.count())
        .select_from(AppUser)
        .where(
            AppUser.deleted_at.is_(None),
            AppUser.role == UserRole.ADMIN,
            AppUser.status == UserStatus.ACTIVE,
            AppUser.id != user.id,
        )
    )
    if not other_active_admins:
        raise LastAdmin


# ---- Internals ----


def _not_deleted() -> Select[tuple[AppUser]]:
    return select(AppUser).where(AppUser.deleted_at.is_(None))


def _filtered(query: Select[tuple[AppUser]], filters: UserFilters) -> Select[tuple[AppUser]]:
    if filters.q:
        query = query.where(
            or_(
                contains(AppUser.full_name, filters.q),
                contains(AppUser.login, filters.q),
                contains(AppUser.phone, filters.q),
            )
        )
    access = effective_access()
    if filters.client_id is not None:
        # Through the client grant itself (even with no passwords yet) or any of its passwords.
        query = query.where(
            or_(
                AppUser.id.in_(
                    select(ClientAccess.user_id).where(
                        ClientAccess.client_id == filters.client_id,
                        ClientAccess.revoked_at.is_(None),
                    )
                ),
                AppUser.id.in_(
                    select(access.c.user_id)
                    .join(Credential, Credential.id == access.c.credential_id)
                    .where(Credential.client_id == filters.client_id)
                ),
            )
        )
    if filters.source_id is not None:
        query = query.where(
            AppUser.id.in_(
                select(access.c.user_id)
                .join(Credential, Credential.id == access.c.credential_id)
                .where(Credential.source_id == filters.source_id)
            )
        )
    if filters.status is not None:
        query = query.where(AppUser.status == filters.status)
    if filters.role is not None:
        query = query.where(AppUser.role == filters.role)
    return query


async def _access_counts(
    session: AsyncSession, user_ids: list[uuid.UUID]
) -> dict[uuid.UUID, dict[str, int]]:
    """Per user: the passwords they can see, their sources, and their clients (granted
    clients plus the clients of the visible passwords)."""
    if not user_ids:
        return {}
    access = effective_access()
    counts: dict[uuid.UUID, dict[str, int]] = {}
    for user_id, credentials, sources in await session.execute(
        select(
            access.c.user_id,
            func.count(func.distinct(access.c.credential_id)),
            func.count(func.distinct(Credential.source_id)),
        )
        .join(Credential, Credential.id == access.c.credential_id)
        .where(access.c.user_id.in_(user_ids))
        .group_by(access.c.user_id)
    ):
        counts[user_id] = {"credential_count": credentials, "source_count": sources}

    clients = union(
        select(ClientAccess.user_id, ClientAccess.client_id).where(
            ClientAccess.user_id.in_(user_ids), ClientAccess.revoked_at.is_(None)
        ),
        select(access.c.user_id, Credential.client_id)
        .join(Credential, Credential.id == access.c.credential_id)
        .where(access.c.user_id.in_(user_ids), Credential.client_id.is_not(None)),
    ).subquery()
    for user_id, client_count in await session.execute(
        select(clients.c.user_id, func.count()).group_by(clients.c.user_id)
    ):
        counts.setdefault(user_id, {})["client_count"] = client_count
    return counts


async def _ensure_login_free(
    session: AsyncSession, login: str, exclude_id: uuid.UUID | None = None
) -> None:
    query = _not_deleted().where(AppUser.login == login)
    if exclude_id is not None:
        query = query.where(AppUser.id != exclude_id)
    if await session.scalar(query) is not None:
        raise LoginTaken


def _audit(
    session: AsyncSession,
    action: AuditAction,
    user: AppUser,
    actor: AppUser | None,
    ip: str | None,
    meta: dict[str, object] | None = None,
) -> None:
    audit_service.record(
        session,
        action,
        actor_id=actor.id if actor else None,
        entity_type=AuditEntity.USER,
        entity_id=user.id,
        meta=meta,
        ip=ip,
    )
