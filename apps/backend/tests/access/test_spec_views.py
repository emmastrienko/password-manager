"""Counts, filters and access lists the spec asks for on each page (ТЗ pages 1, 4, 5, 7)."""

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.users.models import AppUser
from tests.factories import create_client, create_credential, create_source, create_user


async def _get(client: AsyncClient, url: str, headers: dict[str, str]) -> dict:  # type: ignore[type-arg]
    response = await client.get(url, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


async def _grant(
    client: AsyncClient, user: AppUser, headers: dict[str, str], **ids: list[object]
) -> None:
    body = {key: [str(i) for i in values] for key, values in ids.items()}
    response = await client.post(f"/api/users/{user.id}/access", json=body, headers=headers)
    assert response.status_code == 200, response.text


async def test_source_page_counts_people_with_access_and_filters_by_user(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
    member: AppUser,
) -> None:
    other = await create_user(session, login="olha", full_name="Ольга Коваль")
    acme = await create_client(session, full_name="ТОВ Акме")
    source = await create_source(session)
    direct = await create_credential(session, source, admin, login="office@example.com")
    via_client = await create_credential(
        session, source, admin, login="ads@example.com", client=acme
    )
    await create_credential(session, source, admin, login="nobody@example.com")
    await _grant(client, member, admin_headers, credential_ids=[direct.id], client_ids=[acme.id])
    await _grant(client, other, admin_headers, credential_ids=[direct.id])

    page = await _get(client, f"/api/sources/{source.id}/credentials", admin_headers)
    counts = {item["login"]: item["user_count"] for item in page["items"]}
    assert counts == {"office@example.com": 2, "ads@example.com": 1, "nobody@example.com": 0}
    assert page["user_total"] == 2
    assert {user["full_name"] for user in page["users"]} == {"Іван Петренко", "Ольга Коваль"}

    # The user filter keeps the passwords that person can see; the counters follow it.
    mine = await _get(
        client, f"/api/sources/{source.id}/credentials?user_id={other.id}", admin_headers
    )
    assert [item["login"] for item in mine["items"]] == ["office@example.com"]
    assert mine["total"] == 1

    # Search covers the client's name, not only the login.
    found = await _get(client, f"/api/sources/{source.id}/credentials?q=акме", admin_headers)
    assert [item["id"] for item in found["items"]] == [str(via_client.id)]
    assert found["user_total"] == 1


async def test_password_access_list_says_how_each_person_got_it(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
    member: AppUser,
    member_headers: dict[str, str],
) -> None:
    other = await create_user(session, login="olha", full_name="Ольга Коваль")
    acme = await create_client(session, full_name="ТОВ Акме")
    source = await create_source(session)
    credential = await create_credential(session, source, admin, client=acme)
    await _grant(
        client, member, admin_headers, credential_ids=[credential.id], client_ids=[acme.id]
    )
    await _grant(client, other, admin_headers, client_ids=[acme.id])

    grantees = await _get(client, f"/api/credentials/{credential.id}/access", admin_headers)
    how = {g["user"]["full_name"]: (g["direct"], g["via_client"]["full_name"]) for g in grantees}
    assert how == {"Іван Петренко": (True, "ТОВ Акме"), "Ольга Коваль": (False, "ТОВ Акме")}

    # Admin only, and the same answer for any ID: no probing.
    response = await client.get(f"/api/credentials/{credential.id}/access", headers=member_headers)
    assert response.status_code == 403


async def test_users_list_counts_and_filters_by_client_and_source(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
    member: AppUser,
) -> None:
    acme = await create_client(session, full_name="ТОВ Акме")
    empty = await create_client(session, full_name="ТОВ Порожній")
    gmail = await create_source(session)
    slack = await create_source(session, name="Slack", url=None)
    await create_credential(session, gmail, admin, login="a@example.com", client=acme)
    await create_credential(session, slack, admin, login="b@example.com", client=acme)
    direct = await create_credential(session, slack, admin, login="c@example.com")
    await _grant(
        client, member, admin_headers, credential_ids=[direct.id], client_ids=[acme.id, empty.id]
    )

    page = await _get(client, "/api/users?q=Петренко", admin_headers)
    row = page["items"][0]
    # Two clients granted (one without passwords yet); three passwords on two sources.
    assert (row["client_count"], row["source_count"], row["credential_count"]) == (2, 2, 3)

    by_client = await _get(client, f"/api/users?client_id={empty.id}", admin_headers)
    assert [u["login"] for u in by_client["items"]] == ["member"]
    by_source = await _get(client, f"/api/users?source_id={gmail.id}", admin_headers)
    assert [u["login"] for u in by_source["items"]] == ["member"]
    nobody = await create_source(session, name="Jira", url=None)
    assert (await _get(client, f"/api/users?source_id={nobody.id}", admin_headers))["total"] == 0


async def test_sources_and_clients_lists_follow_the_spec(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    gmail = await create_source(session)
    await create_source(session, name="Slack", url="https://slack.com")
    acme = await create_client(session, full_name="ТОВ Акме")
    await create_credential(session, gmail, admin, login="a@example.com", client=acme)
    await create_credential(session, gmail, admin, login="b@example.com", client=acme)

    # Sources: search covers the address; the source filter narrows to one.
    by_url = await _get(client, "/api/sources?q=slack.com", admin_headers)
    assert [s["name"] for s in by_url["items"]] == ["Slack"]
    one = await _get(client, f"/api/sources?source_id={gmail.id}", admin_headers)
    assert [s["name"] for s in one["items"]] == ["Gmail"]
    assert one["credential_total"] == 2

    # Clients: how many sources their passwords are on.
    clients = await _get(client, "/api/clients", admin_headers)
    assert [(c["credential_count"], c["source_count"]) for c in clients["items"]] == [(2, 1)]


async def test_search_treats_wildcards_literally(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    await create_source(session, name="Gmail")
    await create_source(session, name="My_Site", url=None)

    underscore = await _get(client, "/api/sources?q=_", admin_headers)
    assert [s["name"] for s in underscore["items"]] == ["My_Site"]
    percent = await _get(client, "/api/sources?q=%25", admin_headers)
    assert percent["items"] == []
