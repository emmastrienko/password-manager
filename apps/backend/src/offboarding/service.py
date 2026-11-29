"""One-click offboarding (US-20): end the person's access and change every password they
could see, in one transaction. It composes the users, access and rotation domains."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.access import service as access_service
from src.access.queries import accessible_credential_ids
from src.audit import service as audit_service
from src.audit.constants import AuditAction, AuditEntity
from src.audit.models import AuditLog
from src.auth import service as auth_service
from src.credentials.models import Credential
from src.offboarding.schemas import OffboardCredential, OffboardPreview
from src.rotation import service as rotation_service
from src.rotation.constants import RotationTrigger
from src.rotation.models import RotationJob
from src.users import service as users_service
from src.users.constants import UserStatus
from src.users.exceptions import CannotModifySelf, UserOffboarded
from src.users.models import AppUser
from src.utils import utcnow

# ---- Queries ----


async def preview(session: AsyncSession, user: AppUser) -> OffboardPreview:
    """What offboarding will change; the confirmation dialog shows it."""
    credentials = await _accessible_credentials(session, user.id)
    revealed = await _revealed_by(session, user.id, [c.id for c in credentials])
    return OffboardPreview(
        credentials=[
            OffboardCredential.model_validate(
                {"credential": credential, "revealed": credential.id in revealed}
            )
            for credential in credentials
        ]
    )


# ---- Use cases ----


async def offboard(
    session: AsyncSession, user: AppUser, actor: AppUser, ip: str | None = None
) -> RotationJob:
    if user.id == actor.id:
        raise CannotModifySelf
    # Lock the person and re-read their status: if two admins offboard them at the same
    # moment, the second waits here and then sees "already offboarded" instead of
    # starting a second job.
    await session.refresh(user, with_for_update=True)
    if user.status == UserStatus.OFFBOARDED:
        raise UserOffboarded
    await users_service.ensure_not_last_admin(session, user)

    # Read the access before revoking it: these are the passwords the person could know.
    credentials = await _accessible_credentials(session, user.id)
    ids = [credential.id for credential in credentials]
    revealed = await _revealed_by(session, user.id, ids)

    user.status = UserStatus.OFFBOARDED
    user.offboarded_at = utcnow()
    await auth_service.revoke_all_sessions(session, user)
    revoked = await access_service.revoke_all_for_user(session, user.id, actor)
    job = await rotation_service.start(
        session,
        ids,
        RotationTrigger.OFFBOARDING,
        actor,
        ip,
        target_user=user,
        priority_ids=revealed,
        # Offboarding someone without access still blocks them and leaves a record.
        allow_empty=True,
    )
    audit_service.record(
        session,
        AuditAction.USER_OFFBOARDED,
        actor_id=actor.id,
        entity_type=AuditEntity.USER,
        entity_id=user.id,
        meta={"job_id": str(job.id), "revoked_access": revoked, "credentials": len(ids)},
        ip=ip,
    )
    await session.commit()
    return await rotation_service.get_job(session, job.id)


# ---- Internals ----


async def _accessible_credentials(session: AsyncSession, user_id: uuid.UUID) -> list[Credential]:
    result = await session.scalars(
        select(Credential)
        .where(accessible_credential_ids(user_id), Credential.deleted_at.is_(None))
        .order_by(Credential.login, Credential.id)
    )
    return list(result.unique().all())


async def _revealed_by(
    session: AsyncSession, user_id: uuid.UUID, credential_ids: list[uuid.UUID]
) -> set[uuid.UUID]:
    """Passwords the person actually opened or copied: they are changed first."""
    if not credential_ids:
        return set()
    rows = await session.scalars(
        select(AuditLog.entity_id)
        .where(
            AuditLog.actor_id == user_id,
            AuditLog.action == AuditAction.CREDENTIAL_REVEALED,
            AuditLog.entity_id.in_(credential_ids),
        )
        .distinct()
    )
    return {entity_id for entity_id in rows if entity_id is not None}
