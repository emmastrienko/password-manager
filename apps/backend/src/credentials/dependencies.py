import re
import uuid

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from src.access import service as access_service
from src.auth.dependencies import get_active_user
from src.credentials import service
from src.credentials.exceptions import CredentialNotFound, VersionRequired
from src.credentials.models import Credential
from src.database import get_session
from src.users.models import AppUser

_ETAG = re.compile(r'^\s*(?:W/)?"?(\d+)"?\s*$')


async def valid_credential_id(
    credential_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> Credential:
    return await service.get_credential(session, credential_id)


async def readable_credential(
    credential_id: uuid.UUID,
    user: AppUser = Depends(get_active_user),
    session: AsyncSession = Depends(get_session),
) -> Credential:
    """A credential the user may read: admins any, users only granted ones. Others get
    404, not 403, so a user cannot learn which IDs exist (US-05)."""
    if not user.is_admin and not await access_service.can_access(session, user.id, credential_id):
        raise CredentialNotFound
    return await service.get_credential(session, credential_id)


async def expected_version(if_match: str | None = Header(default=None)) -> int:
    """The version the client edited, from `If-Match: "<version>"` (optimistic locking)."""
    match = _ETAG.match(if_match or "")
    if match is None:
        raise VersionRequired
    return int(match.group(1))


def etag(credential: Credential) -> str:
    return f'"{credential.version}"'
