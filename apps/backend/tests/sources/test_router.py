import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.audit.constants import AuditAction
from src.audit.models import AuditLog
from src.credentials.models import Credential
from src.users.models import AppUser
from tests.factories import create_credential, create_source

PNG = b"\x89PNG\r\n\x1a\n" + bytes(32)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/sources"),
        ("POST", "/api/sources"),
        ("GET", "/api/sources/00000000-0000-7000-8000-000000000000"),
        ("DELETE", "/api/sources/00000000-0000-7000-8000-000000000000"),
    ],
)
async def test_sources_are_admin_only(
    client: AsyncClient, member_headers: dict[str, str], method: str, path: str
) -> None:
    response = await client.request(method, path, headers=member_headers, json={"name": "X"})

    assert response.status_code == 403


async def test_create_and_read_source(client: AsyncClient, admin_headers: dict[str, str]) -> None:
    response = await client.post(
        "/api/sources",
        json={
            "name": "  Facebook ",
            "url": "https://facebook.com",
            "password_policy": {"length": 24, "symbols": False},
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Facebook"
    assert body["url"] == "https://facebook.com/"
    assert body["password_policy"]["length"] == 24
    assert body["credential_count"] == 0
    assert body["has_logo"] is False

    detail = await client.get(f"/api/sources/{body['id']}", headers=admin_headers)
    assert detail.json()["name"] == "Facebook"


@pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://files.example.com", "not a url"])
async def test_only_http_links_are_accepted(
    client: AsyncClient, admin_headers: dict[str, str], url: str
) -> None:
    response = await client.post(
        "/api/sources", json={"name": "X", "url": url}, headers=admin_headers
    )

    assert response.status_code == 422


async def test_names_are_unique_ignoring_case(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    await create_source(session, name="Gmail")

    response = await client.post("/api/sources", json={"name": "GMAIL"}, headers=admin_headers)

    assert response.status_code == 409
    assert response.json()["code"] == "source_name_taken"


async def test_list_counts_credentials_with_the_same_filter(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    gmail = await create_source(session, name="Gmail")
    facebook = await create_source(session, name="Facebook")
    await create_credential(session, gmail, admin, login="a@example.com")
    await create_credential(session, gmail, admin, login="b@example.com")
    await create_credential(session, facebook, admin, login="page-admin")

    everything = (await client.get("/api/sources", headers=admin_headers)).json()
    filtered = (await client.get("/api/sources?q=gma", headers=admin_headers)).json()

    assert [s["name"] for s in everything["items"]] == ["Facebook", "Gmail"]
    assert everything["total"] == 2
    assert everything["credential_total"] == 3
    assert [s["credential_count"] for s in everything["items"]] == [1, 2]
    assert filtered["total"] == 1
    assert filtered["credential_total"] == 2


async def test_update_source(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session, name="Gmail")

    response = await client.patch(
        f"/api/sources/{source.id}",
        json={"name": "Google Mail", "url": None, "password_policy": {"length": 30}},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Google Mail"
    assert response.json()["url"] is None
    assert response.json()["password_policy"]["length"] == 30


async def test_delete_source_removes_its_credentials(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session)
    credential = await create_credential(session, source, admin)

    response = await client.delete(f"/api/sources/{source.id}", headers=admin_headers)

    assert response.status_code == 204
    assert (await client.get(f"/api/sources/{source.id}", headers=admin_headers)).status_code == 404
    deleted_at = await session.scalar(
        select(Credential.deleted_at).where(Credential.id == credential.id)
    )
    assert deleted_at is not None
    audit = await session.scalar(
        select(AuditLog).where(AuditLog.action == AuditAction.SOURCE_DELETED)
    )
    assert audit is not None
    assert audit.meta["deleted_credentials"] == 1


async def test_deleted_name_can_be_reused(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session, name="Gmail")
    await client.delete(f"/api/sources/{source.id}", headers=admin_headers)

    response = await client.post("/api/sources", json={"name": "Gmail"}, headers=admin_headers)

    assert response.status_code == 201


async def test_logo_upload_download_and_remove(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session)
    url = f"/api/sources/{source.id}/logo"

    assert (await client.get(url, headers=admin_headers)).status_code == 404

    uploaded = await client.put(
        url, files={"file": ("logo.png", PNG, "image/png")}, headers=admin_headers
    )
    assert uploaded.json()["has_logo"] is True

    logo = await client.get(url, headers=admin_headers)
    assert logo.status_code == 200
    assert logo.headers["content-type"] == "image/png"

    assert (await client.delete(url, headers=admin_headers)).status_code == 204
    assert (await client.get(url, headers=admin_headers)).status_code == 404


async def test_svg_logos_are_rejected(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session)

    response = await client.put(
        f"/api/sources/{source.id}/logo",
        files={"file": ("logo.svg", b"<svg onload='x()'/>", "image/svg+xml")},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_image"


async def test_generate_uses_the_source_policy(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session, password_policy={"length": 40, "symbols": False})

    response = await client.post(
        "/api/passwords/generate", json={"source_id": str(source.id)}, headers=admin_headers
    )

    password = response.json()["password"]
    assert len(password) == 40
    assert password.isalnum()
