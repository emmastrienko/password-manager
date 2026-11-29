"""Effective access: the union of direct grants and grants through a client.

Computed in SQL on every read and never copied into rows, so a client grant covers
credentials added to the client later, and revoking one path leaves the other intact.
"""

import uuid

from sqlalchemy import ColumnElement, Subquery, exists, literal, null, select, union_all

from src.access.models import ClientAccess, CredentialAccess
from src.credentials.models import Credential


def effective_access() -> Subquery:
    """Rows `(user_id, credential_id, via_client_id)`; `via_client_id` is NULL for direct
    grants. Deleted credentials are excluded on both paths."""
    direct = (
        select(
            CredentialAccess.user_id,
            CredentialAccess.credential_id,
            null().label("via_client_id"),
        )
        .join(Credential, Credential.id == CredentialAccess.credential_id)
        .where(CredentialAccess.revoked_at.is_(None), Credential.deleted_at.is_(None))
    )
    via_client = (
        select(
            ClientAccess.user_id,
            Credential.id.label("credential_id"),
            ClientAccess.client_id.label("via_client_id"),
        )
        .join(Credential, Credential.client_id == ClientAccess.client_id)
        .where(ClientAccess.revoked_at.is_(None), Credential.deleted_at.is_(None))
    )
    return union_all(direct, via_client).subquery("user_credential_access")


def accessible_credential_ids(user_id: uuid.UUID) -> ColumnElement[bool]:
    """`Credential.id IN (…)` for the credentials the user can see."""
    access = effective_access()
    return Credential.id.in_(select(access.c.credential_id).where(access.c.user_id == user_id))


def has_access(user_id: uuid.UUID, credential_id: uuid.UUID) -> ColumnElement[bool]:
    access = effective_access()
    return exists(
        select(literal(1)).where(
            access.c.user_id == user_id, access.c.credential_id == credential_id
        )
    )
