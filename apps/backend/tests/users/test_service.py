"""Service-level guards that the API cannot reach on its own.

Through the API the actor is always an active admin other than the target, so at least one
active admin always remains. The guard still protects other callers (offboarding, CLI).
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.users import service
from src.users.constants import UserRole, UserStatus
from src.users.exceptions import LastAdmin
from src.users.schemas import UserUpdate
from tests.factories import create_user


@pytest.mark.parametrize(
    "change",
    [UserUpdate(status=UserStatus.BLOCKED), UserUpdate(role=UserRole.USER)],
    ids=["block", "demote"],
)
async def test_last_active_admin_cannot_be_blocked_or_demoted(
    session: AsyncSession, change: UserUpdate
) -> None:
    only_admin = await create_user(session, login="only-admin", role=UserRole.ADMIN)
    actor = await create_user(session, login="actor")

    with pytest.raises(LastAdmin):
        await service.update_user(session, only_admin, change, actor)


async def test_last_active_admin_cannot_be_deleted(session: AsyncSession) -> None:
    only_admin = await create_user(session, login="only-admin", role=UserRole.ADMIN)
    actor = await create_user(session, login="actor")

    with pytest.raises(LastAdmin):
        await service.delete_user(session, only_admin, actor)


async def test_blocked_admins_do_not_count_as_remaining_admins(session: AsyncSession) -> None:
    target = await create_user(session, login="target", role=UserRole.ADMIN)
    await create_user(
        session, login="blocked-admin", role=UserRole.ADMIN, status=UserStatus.BLOCKED
    )
    actor = await create_user(session, login="actor")

    with pytest.raises(LastAdmin):
        await service.update_user(session, target, UserUpdate(status=UserStatus.BLOCKED), actor)


async def test_create_admin_for_cli(session: AsyncSession) -> None:
    user = await service.create_admin(session, "root", "Головний Адмін", "a-long-cli-password")

    assert user.is_admin
    assert user.must_change_password is False
