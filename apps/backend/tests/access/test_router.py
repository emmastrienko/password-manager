"""Access control (US-05, US-12 … US-16)."""

import uuid

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.audit.constants import AuditAction
from src.audit.models import AuditLog
from src.users.constants import UserStatus
from src.users.models import AppUser
from tests.factories import (
    auth_headers,
    create_client,
    create_credential,
    create_source,
    create_user,
)


async def _grant(
    client: AsyncClient, user: AppUser, headers: dict[str, str], **ids: list[uuid.UUID]
) -> dict[str, int]:
    body = {key: [str(i) for i in values] for key, values in ids.items()}
    response = await client.post(f"/api/users/{user.id}/access", json=body, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


async def _mine(client: AsyncClient, headers: dict[str, str], query: str = "") -> dict:  # type: ignore[type-arg]
    response = await client.get(f"/api/me/credentials{query}", headers=headers)
    assert response.status_code == 200
    return response.json()  # type: ignore[no-any-return]


async def test_managing_access_is_admin_only(
    client: AsyncClient, member: AppUser, member_headers: dict[str, str]
) -> None:
    for user_id in (member.id, uuid.uuid4()):  # same answer for missing IDs: no probing
        base = f"/api/users/{user_id}/access"
        for method, path in [
            ("GET", base),
            ("POST", base),
            ("DELETE", f"{base}/credentials/{uuid.uuid4()}"),
            ("DELETE", f"{base}/clients/{uuid.uuid4()}"),
        ]:
            response = await client.request(method, path, headers=member_headers, json={})
            assert response.status_code == 403, (method, path)


async def test_user_sees_only_granted_passwords(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
    member_headers: dict[str, str],
) -> None:
    """US-05, US-12: a direct grant is visible at once; anything else is a 404."""
    source = await create_source(session)
    granted = await create_credential(session, source, admin, login="granted")
    hidden = await create_credential(session, source, admin, login="hidden")

    assert (await _mine(client, member_headers))["total"] == 0
    assert await _grant(client, member, admin_headers, credential_ids=[granted.id]) == {
        "credentials_added": 1,
        "clients_added": 0,
    }

    mine = await _mine(client, member_headers)
    assert [c["login"] for c in mine["items"]] == ["granted"]
    assert mine["source_total"] == 1
    assert [s["name"] for s in mine["sources"]] == [source.name]

    revealed = await client.post(f"/api/credentials/{granted.id}/reveal", headers=member_headers)
    assert revealed.json()["password"] == "S3cret-Value-1"
    for credential_id in (hidden.id, uuid.uuid4()):
        response = await client.post(
            f"/api/credentials/{credential_id}/reveal", headers=member_headers
        )
        assert response.status_code == 404

    audit = await session.scalar(
        select(AuditLog).where(AuditLog.action == AuditAction.ACCESS_GRANTED)
    )
    assert audit is not None
    assert audit.actor_id == admin.id
    assert audit.meta == {"user_id": str(member.id)}


async def test_client_grant_covers_future_passwords(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
    member_headers: dict[str, str],
) -> None:
    """US-13: access to a client includes passwords added to it later."""
    source = await create_source(session)
    owner = await create_client(session)
    await create_credential(session, source, admin, login="before", client=owner)
    await _grant(client, member, admin_headers, client_ids=[owner.id])

    await create_credential(session, source, admin, login="after", client=owner)
    await create_credential(session, source, admin, login="not-the-client")

    assert sorted(c["login"] for c in (await _mine(client, member_headers))["items"]) == [
        "after",
        "before",
    ]


async def test_access_paths_and_revoking_one_keeps_the_other(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
    member_headers: dict[str, str],
) -> None:
    """US-15, US-16: both paths are shown; revoking the direct one keeps the client one."""
    source = await create_source(session)
    owner = await create_client(session)
    credential = await create_credential(session, source, admin, client=owner)
    await _grant(
        client, member, admin_headers, credential_ids=[credential.id], client_ids=[owner.id]
    )

    access = (await client.get(f"/api/users/{member.id}/access", headers=admin_headers)).json()
    [entry] = access["credentials"]
    assert entry["direct"] is True
    assert entry["via_clients"] == [{"id": str(owner.id), "full_name": owner.full_name}]
    assert access["clients"][0]["credential_count"] == 1

    revoked = await client.delete(
        f"/api/users/{member.id}/access/credentials/{credential.id}", headers=admin_headers
    )
    assert revoked.json() == {"still_accessible": True}
    assert (await _mine(client, member_headers))["total"] == 1

    gone = await client.delete(
        f"/api/users/{member.id}/access/clients/{owner.id}", headers=admin_headers
    )
    assert gone.status_code == 204
    assert (await _mine(client, member_headers))["total"] == 0

    again = await client.delete(
        f"/api/users/{member.id}/access/clients/{owner.id}", headers=admin_headers
    )
    assert again.json()["code"] == "access_not_found"


async def test_grants_are_idempotent_and_all_or_nothing(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
) -> None:
    source = await create_source(session)
    credential = await create_credential(session, source, admin)

    await _grant(client, member, admin_headers, credential_ids=[credential.id])
    repeated = await _grant(client, member, admin_headers, credential_ids=[credential.id])
    assert repeated["credentials_added"] == 0

    other = await create_credential(session, source, admin, login="other")
    unknown = await client.post(
        f"/api/users/{member.id}/access",
        json={"credential_ids": [str(other.id), str(uuid.uuid4())]},
        headers=admin_headers,
    )
    assert unknown.status_code == 404
    access = (await client.get(f"/api/users/{member.id}/access", headers=admin_headers)).json()
    assert len(access["credentials"]) == 1  # `other` was not granted either


async def test_offboarded_users_cannot_get_access(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    gone = await create_user(session, login="gone", status=UserStatus.OFFBOARDED)
    source = await create_source(session)
    credential = await create_credential(session, source, admin)

    response = await client.post(
        f"/api/users/{gone.id}/access",
        json={"credential_ids": [str(credential.id)]},
        headers=admin_headers,
    )
    assert response.json()["code"] == "user_offboarded"


async def test_deleted_passwords_disappear_and_logo_follows_access(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
    member_headers: dict[str, str],
) -> None:
    source = await create_source(session)
    other = await create_source(session, name="Other")
    credential = await create_credential(session, source, admin)
    await _grant(client, member, admin_headers, credential_ids=[credential.id])

    # Granted source without a logo: "no logo"; any other source: "no source".
    logo = await client.get(f"/api/sources/{source.id}/logo", headers=member_headers)
    assert logo.json()["code"] == "logo_not_found"
    hidden = await client.get(f"/api/sources/{other.id}/logo", headers=member_headers)
    assert hidden.json()["code"] == "source_not_found"

    await client.delete(f"/api/credentials/{credential.id}", headers=admin_headers)
    assert (await _mine(client, member_headers))["total"] == 0


async def test_deleting_a_user_revokes_their_access(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    leaver = await create_user(session, login="leaver")
    source = await create_source(session)
    credential = await create_credential(session, source, admin)
    await _grant(client, leaver, admin_headers, credential_ids=[credential.id])

    await client.delete(f"/api/users/{leaver.id}", headers=admin_headers)

    revoked = await session.scalar(
        select(AuditLog.meta).where(AuditLog.action == AuditAction.USER_DELETED)
    )
    assert revoked == {"revoked_access": 1}
    # The deleted user's token no longer works at all.
    response = await client.get("/api/me/credentials", headers=auth_headers(leaver))
    assert response.status_code == 401
