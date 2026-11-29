"""One-click offboarding (US-20, US-21)."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.audit.constants import AuditAction
from src.audit.models import AuditLog
from src.offboarding import service
from src.users.constants import UserRole, UserStatus
from src.users.exceptions import UserOffboarded
from src.users.models import AppUser
from tests.factories import (
    auth_headers,
    create_client,
    create_credential,
    create_source,
    create_user,
)


async def test_offboarding_ends_access_and_rotates_what_the_user_could_see(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
    member_headers: dict[str, str],
) -> None:
    source = await create_source(session)
    owner = await create_client(session)
    direct = await create_credential(session, source, admin, login="direct")
    via_client = await create_credential(session, source, admin, login="via-client", client=owner)
    untouched = await create_credential(session, source, admin, login="untouched")
    grant = await client.post(
        f"/api/users/{member.id}/access",
        json={"credential_ids": [str(direct.id)], "client_ids": [str(owner.id)]},
        headers=admin_headers,
    )
    assert grant.status_code == 200
    # The member opened one of the passwords: it is changed first.
    opened = await client.post(f"/api/credentials/{via_client.id}/reveal", headers=member_headers)
    assert opened.status_code == 200

    preview = (await client.get(f"/api/users/{member.id}/offboard", headers=admin_headers)).json()
    assert {(c["credential"]["login"], c["revealed"]) for c in preview["credentials"]} == {
        ("direct", False),
        ("via-client", True),
    }

    response = await client.post(f"/api/users/{member.id}/offboard", headers=admin_headers)
    assert response.status_code == 200, response.text
    job = response.json()
    assert job["trigger"] == "offboarding"
    assert job["target_user"]["status"] == "offboarded"
    assert job["progress"]["manual_required"] == 2
    assert [(t["credential"]["login"], t["priority"]) for t in job["tasks"]] == [
        ("via-client", True),
        ("direct", False),
    ]
    assert untouched.id not in {t["credential"]["id"] for t in job["tasks"]}

    # The old token stops working on the very next request.
    assert (await client.get("/api/me/credentials", headers=member_headers)).status_code == 401
    access = (await client.get(f"/api/users/{member.id}/access", headers=admin_headers)).json()
    assert access == {"credentials": [], "clients": []}

    again = await client.post(f"/api/users/{member.id}/offboard", headers=admin_headers)
    assert again.status_code == 409
    assert again.json()["code"] == "user_offboarded"

    logged = await session.scalar(
        select(AuditLog).where(AuditLog.action == AuditAction.USER_OFFBOARDED)
    )
    assert logged is not None
    assert logged.meta["credentials"] == 2
    assert logged.meta["revoked_access"] == 2


async def test_offboarding_a_user_without_access_still_blocks_them(
    client: AsyncClient,
    member: AppUser,
    admin_headers: dict[str, str],
) -> None:
    response = await client.post(f"/api/users/{member.id}/offboard", headers=admin_headers)
    assert response.status_code == 200, response.text
    job = response.json()
    assert job["status"] == "done"
    assert job["tasks"] == []


async def test_offboarding_guards(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    own = await client.post(f"/api/users/{admin.id}/offboard", headers=admin_headers)
    assert own.status_code == 403
    assert own.json()["code"] == "cannot_modify_self"

    for method in ("GET", "POST"):
        response = await client.request(
            method, f"/api/users/{admin.id}/offboard", headers=member_headers
        )
        assert response.status_code == 403

    # Another admin may offboard the first one only while one active admin remains.
    other = await create_user(session, login="second.admin", role=UserRole.ADMIN)
    response = await client.post(f"/api/users/{admin.id}/offboard", headers=auth_headers(other))
    assert response.status_code == 200, response.text


async def test_tasks_say_when_the_person_last_saw_or_copied_a_password(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
    member_headers: dict[str, str],
) -> None:
    source = await create_source(session)
    viewed = await create_credential(session, source, admin, login="viewed")
    copied = await create_credential(session, source, admin, login="copied")
    unseen = await create_credential(session, source, admin, login="unseen")
    ids = [str(c.id) for c in (viewed, copied, unseen)]
    await client.post(
        f"/api/users/{member.id}/access", json={"credential_ids": ids}, headers=admin_headers
    )
    await client.post(f"/api/credentials/{viewed.id}/reveal", headers=member_headers)
    await client.post(f"/api/credentials/{copied.id}/reveal", headers=member_headers)
    await client.post(f"/api/credentials/{copied.id}/reveal?purpose=copy", headers=member_headers)
    # An admin's own reveal is not the departing person's exposure.
    await client.post(f"/api/credentials/{unseen.id}/reveal", headers=admin_headers)

    job = (await client.post(f"/api/users/{member.id}/offboard", headers=admin_headers)).json()

    exposure = {t["credential"]["login"]: t["exposure"] for t in job["tasks"]}
    assert exposure["viewed"]["purpose"] == "view"
    assert exposure["copied"]["purpose"] == "copy"  # the latest reveal wins
    assert exposure["unseen"] is None
    queue = (await client.get("/api/rotation/tasks", headers=admin_headers)).json()
    assert {t["credential"]["login"]: t["exposure"] is not None for t in queue["items"]} == {
        "viewed": True,
        "copied": True,
        "unseen": False,
    }


async def test_reveal_rejects_an_unknown_purpose(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    credential = await create_credential(session, await create_source(session), admin)

    response = await client.post(
        f"/api/credentials/{credential.id}/reveal?purpose=steal", headers=admin_headers
    )

    assert response.status_code == 422


async def test_offboarding_rereads_the_status_under_a_lock(
    session: AsyncSession, admin: AppUser, member: AppUser
) -> None:
    """A second admin who loaded the person before the first one offboarded them must not
    start another job: the status is read again, with the row locked."""
    # Someone else offboards the member; this session's copy is now out of date.
    await session.execute(
        update(AppUser)
        .where(AppUser.id == member.id)
        .values(status=UserStatus.OFFBOARDED)
        .execution_options(synchronize_session=False)
    )
    assert member.status == UserStatus.ACTIVE

    with pytest.raises(UserOffboarded):
        await service.offboard(session, member, admin)
