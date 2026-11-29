"""Authentication use cases.

Public functions (`login`, `refresh`, `logout`, `change_password`) are complete
transactions and commit. Helpers without a commit (`issue_tokens`,
`revoke_all_sessions`) are building blocks other services call inside their own
transaction.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.auth import security
from src.auth.config import auth_settings
from src.auth.exceptions import (
    AccountInactive,
    AccountLocked,
    InvalidCredentials,
    InvalidToken,
    PasswordContainsPersonalInfo,
    SamePassword,
)
from src.auth.models import RefreshToken
from src.auth.password_rules import find_issue, personal_inputs
from src.users.constants import UserStatus
from src.users.models import AppUser
from src.utils import utcnow


@dataclass(frozen=True, slots=True)
class TokenPair:
    access_token: str
    refresh_token: str
    refresh_expires_at: datetime


@dataclass(frozen=True, slots=True)
class SignedIn:
    user: AppUser
    tokens: TokenPair


# ---- Use cases ----


async def login(session: AsyncSession, login: str, password: str, ip: str | None) -> SignedIn:
    user = await _authenticate(session, login, password, ip)
    tokens = await issue_tokens(session, user)
    await session.commit()
    return SignedIn(user=user, tokens=tokens)


async def refresh(session: AsyncSession, raw_refresh: str) -> SignedIn:
    """Rotate the refresh token: the presented one is revoked and a new pair is issued."""
    stored = await session.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == security.hash_refresh_token(raw_refresh))
        .with_for_update()
    )
    now = utcnow()
    if stored is None or stored.revoked_at is not None or stored.expires_at <= now:
        raise InvalidToken

    user = await session.get(AppUser, stored.user_id)
    if user is None or user.deleted_at is not None or user.status != UserStatus.ACTIVE:
        raise InvalidToken

    stored.revoked_at = now
    tokens = await issue_tokens(session, user)
    await session.commit()
    return SignedIn(user=user, tokens=tokens)


async def logout(session: AsyncSession, raw_refresh: str | None, ip: str | None) -> None:
    if not raw_refresh:
        return
    user_id = await session.scalar(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == security.hash_refresh_token(raw_refresh),
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=utcnow())
        .returning(RefreshToken.user_id)
    )
    if user_id is not None:
        audit_service.record(session, AuditAction.LOGOUT, actor_id=user_id, ip=ip)
    await session.commit()


async def change_password(
    session: AsyncSession, user: AppUser, current_password: str, new_password: str, ip: str | None
) -> SignedIn:
    if not await run_in_threadpool(security.verify_password, user.password_hash, current_password):
        raise InvalidCredentials
    if current_password == new_password:
        raise SamePassword
    # The schema already checked length and strength; only the owner's details are new here.
    if find_issue(new_password, personal_inputs(user.login, user.full_name)) is not None:
        raise PasswordContainsPersonalInfo

    user.password_hash = await run_in_threadpool(security.hash_password, new_password)
    user.must_change_password = False
    await revoke_all_sessions(session, user)
    audit_service.record(
        session,
        AuditAction.PASSWORD_CHANGED,
        actor_id=user.id,
        entity_type=AuditEntity.USER,
        entity_id=user.id,
        ip=ip,
    )
    tokens = await issue_tokens(session, user)
    await session.commit()
    return SignedIn(user=user, tokens=tokens)


# ---- Building blocks (no commit) ----


async def issue_tokens(session: AsyncSession, user: AppUser) -> TokenPair:
    raw, token_hash = security.new_refresh_token()
    expires_at = utcnow() + auth_settings.REFRESH_TOKEN_TTL
    session.add(RefreshToken(user_id=user.id, token_hash=token_hash, expires_at=expires_at))
    return TokenPair(
        access_token=security.create_access_token(user.id, user.token_version),
        refresh_token=raw,
        refresh_expires_at=expires_at,
    )


async def revoke_all_sessions(session: AsyncSession, user: AppUser) -> None:
    """Kill every session of the user: access tokens fail the version check on the next request."""
    user.token_version += 1
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


# ---- Internals ----


async def _authenticate(
    session: AsyncSession, login: str, password: str, ip: str | None
) -> AppUser:
    """Check credentials with per-account lockout. Failed attempts are committed right away."""
    now = utcnow()
    user: AppUser | None = await session.scalar(
        select(AppUser).where(AppUser.login == login, AppUser.deleted_at.is_(None))
    )

    if user is None:
        # Same hashing cost as a real check, so timing does not reveal valid logins.
        await run_in_threadpool(security.verify_password, security.DUMMY_PASSWORD_HASH, password)
        await _record_failed_login(session, None, login, ip)
        raise InvalidCredentials

    if user.locked_until is not None and user.locked_until > now:
        raise AccountLocked

    if not await run_in_threadpool(security.verify_password, user.password_hash, password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= auth_settings.MAX_FAILED_LOGINS:
            user.failed_login_attempts = 0
            user.locked_until = now + auth_settings.LOCKOUT_DURATION
        await _record_failed_login(session, user, login, ip)
        raise InvalidCredentials

    if user.status != UserStatus.ACTIVE:
        raise AccountInactive

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    if security.password_needs_rehash(user.password_hash):
        user.password_hash = await run_in_threadpool(security.hash_password, password)
    audit_service.record(session, AuditAction.LOGIN_SUCCEEDED, actor_id=user.id, ip=ip)
    return user


async def _record_failed_login(
    session: AsyncSession, user: AppUser | None, login: str, ip: str | None
) -> None:
    audit_service.record(
        session,
        AuditAction.LOGIN_FAILED,
        actor_id=user.id if user else None,
        meta={"login": login},
        ip=ip,
    )
    # Committed even though the request fails: lockout counters must persist.
    await session.commit()
