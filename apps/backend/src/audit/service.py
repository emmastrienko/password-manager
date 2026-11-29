import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.audit.constants import AuditAction, AuditEntity
from src.audit.models import AuditLog


def record(
    session: AsyncSession,
    action: AuditAction,
    *,
    actor_id: uuid.UUID | None = None,
    entity_type: AuditEntity | None = None,
    entity_id: uuid.UUID | None = None,
    meta: dict[str, Any] | None = None,
    ip: str | None = None,
) -> None:
    """Add an audit row to the current transaction; it is committed together with the change."""
    session.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            meta=meta or {},
            ip=ip,
        )
    )
