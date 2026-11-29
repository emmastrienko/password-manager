import uuid

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.clients.models import Client
from src.users.models import AppUser
from tests.factories import create_client, create_credential, create_source


async def test_clients_are_admin_only_and_ids_cannot_be_probed(
    client: AsyncClient, member_headers: dict[str, str]
) -> None:
    missing = uuid.uuid4()
    for method, path in [
        ("GET", "/api/clients"),
        ("POST", "/api/clients"),
        ("GET", f"/api/clients/{missing}"),
        ("PATCH", f"/api/clients/{missing}"),
        ("DELETE", f"/api/clients/{missing}"),
        ("GET", f"/api/clients/{missing}/access"),
    ]:
        response = await client.request(method, path, headers=member_headers, json={})
        assert response.status_code == 403, (method, path)


async def test_create_edit_and_list_with_counters(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    created = await client.post(
        "/api/clients",
        json={"full_name": "  ТОВ Ромашка ", "phone": "+380501112233"},
        headers=admin_headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["full_name"] == "ТОВ Ромашка"
    assert body["credential_count"] == 0

    source = await create_source(session)
    client_id = uuid.UUID(body["id"])
    owned = await create_client(session, full_name="Інший клієнт")
    await create_credential(
        session, source, admin, login="a", client=await session.get(Client, client_id)
    )
    await create_credential(session, source, admin, login="b", client=owned)

    page = (await client.get("/api/clients?q=ромаш", headers=admin_headers)).json()
    assert page["total"] == 1
    assert page["credential_total"] == 1  # same filter as the list
    assert page["items"][0]["credential_count"] == 1

    edited = await client.patch(
        f"/api/clients/{client_id}", json={"phone": None}, headers=admin_headers
    )
    assert edited.json()["phone"] is None


async def test_credentials_can_be_linked_and_unlinked(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session)
    owner = await create_client(session)

    created = await client.post(
        f"/api/sources/{source.id}/credentials",
        json={"login": "crm", "password": "Secret-1", "client_id": str(owner.id)},
        headers=admin_headers,
    )
    assert created.json()["client"] == {"id": str(owner.id), "full_name": owner.full_name}
    assert created.json()["source"]["name"] == source.name

    unlinked = await client.patch(
        f"/api/credentials/{created.json()['id']}",
        json={"client_id": None},
        headers={**admin_headers, "If-Match": created.headers["ETag"]},
    )
    assert unlinked.json()["client"] is None

    unknown = await client.post(
        f"/api/sources/{source.id}/credentials",
        json={"login": "x", "password": "Secret-1", "client_id": str(uuid.uuid4())},
        headers=admin_headers,
    )
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "client_not_found"


async def test_search_across_sources_by_client(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    gmail = await create_source(session, name="Gmail")
    crm = await create_source(session, name="CRM", url=None)
    owner = await create_client(session)
    await create_credential(session, gmail, admin, login="one", client=owner)
    await create_credential(session, crm, admin, login="two", client=owner)
    await create_credential(session, crm, admin, login="other")

    by_client = await client.get(f"/api/credentials?client_id={owner.id}", headers=admin_headers)
    assert sorted(c["login"] for c in by_client.json()["items"]) == ["one", "two"]

    by_source_name = await client.get("/api/credentials?q=crm", headers=admin_headers)
    assert by_source_name.json()["total"] == 2


async def test_delete_unlinks_passwords_and_revokes_access(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    member: AppUser,
    admin_headers: dict[str, str],
    member_headers: dict[str, str],
) -> None:
    source = await create_source(session)
    owner = await create_client(session)
    credential = await create_credential(session, source, admin, client=owner)
    await client.post(
        f"/api/users/{member.id}/access",
        json={"client_ids": [str(owner.id)]},
        headers=admin_headers,
    )
    assert (await client.get("/api/me/credentials", headers=member_headers)).json()["total"] == 1

    deleted = await client.delete(f"/api/clients/{owner.id}", headers=admin_headers)
    assert deleted.status_code == 204

    assert (await client.get("/api/me/credentials", headers=member_headers)).json()["total"] == 0
    kept = await client.get(f"/api/credentials/{credential.id}", headers=admin_headers)
    assert kept.status_code == 200  # the password belongs to the source and stays
    assert kept.json()["client"] is None
    gone = await client.get(f"/api/clients/{owner.id}", headers=admin_headers)
    assert gone.status_code == 404
