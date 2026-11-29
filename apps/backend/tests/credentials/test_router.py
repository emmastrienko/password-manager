import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.audit.constants import AuditAction
from src.audit.models import AuditLog
from src.credentials.constants import SecretState
from src.credentials.models import Credential, CredentialSecret
from src.users.models import AppUser
from tests.factories import create_credential, create_source


async def _reveal(client: AsyncClient, credential_id: object, headers: dict[str, str]) -> dict:  # type: ignore[type-arg]
    response = await client.post(f"/api/credentials/{credential_id}/reveal", headers=headers)
    assert response.status_code == 200
    return response.json()  # type: ignore[no-any-return]


async def test_credentials_are_admin_only(
    client: AsyncClient, session: AsyncSession, admin: AppUser, member_headers: dict[str, str]
) -> None:
    source = await create_source(session)
    credential = await create_credential(session, source, admin)

    for method, path in [
        ("GET", "/api/credentials"),
        ("GET", f"/api/sources/{source.id}/credentials"),
        ("GET", f"/api/credentials/{credential.id}"),
    ]:
        assert (await client.request(method, path, headers=member_headers)).status_code == 403

    # Revealing is open to granted users; without a grant it looks like a missing ID.
    reveal = await client.post(f"/api/credentials/{credential.id}/reveal", headers=member_headers)
    assert reveal.status_code == 404


async def test_create_list_and_reveal(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session)

    created = await client.post(
        f"/api/sources/{source.id}/credentials",
        json={
            "login": " office@example.com ",
            "password": "  spaces are kept  ",
            "comment": "<p>PIN <strong>4821</strong></p><script>x()</script>",
        },
        headers=admin_headers,
    )

    assert created.status_code == 201
    assert created.headers["etag"] == '"1"'
    body = created.json()
    assert body["login"] == "office@example.com"
    assert body["has_comment"] is True
    assert "password" not in body and "comment" not in body

    listed = (
        await client.get(f"/api/sources/{source.id}/credentials", headers=admin_headers)
    ).json()
    assert listed["total"] == 1
    assert "password" not in listed["items"][0]

    secrets = await _reveal(client, body["id"], admin_headers)
    assert secrets == {
        "password": "  spaces are kept  ",
        "comment": "<p>PIN <strong>4821</strong></p>",
    }


async def test_passwords_and_comments_are_encrypted_at_rest(
    session: AsyncSession, admin: AppUser
) -> None:
    source = await create_source(session)
    credential = await create_credential(
        session, source, admin, password="Plain-Text-Password", comment="<p>backup code 99</p>"
    )

    secret = await session.scalar(
        select(CredentialSecret).where(CredentialSecret.credential_id == credential.id)
    )
    assert secret is not None
    assert b"Plain-Text-Password" not in secret.ciphertext
    assert credential.comment_enc is not None
    assert b"backup code" not in credential.comment_enc


async def test_reveal_is_audited(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    credential = await create_credential(session, await create_source(session), admin)

    await _reveal(client, credential.id, admin_headers)

    entry = await session.scalar(
        select(AuditLog).where(
            AuditLog.action == AuditAction.CREDENTIAL_REVEALED,
            AuditLog.entity_id == credential.id,
        )
    )
    assert entry is not None
    assert entry.actor_id == admin.id


async def test_login_is_unique_per_source_ignoring_case(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    gmail = await create_source(session, name="Gmail")
    facebook = await create_source(session, name="Facebook")
    await create_credential(session, gmail, admin, login="office@example.com")

    same_source = await client.post(
        f"/api/sources/{gmail.id}/credentials",
        json={"login": "OFFICE@example.com", "password": "x"},
        headers=admin_headers,
    )
    other_source = await client.post(
        f"/api/sources/{facebook.id}/credentials",
        json={"login": "office@example.com", "password": "x"},
        headers=admin_headers,
    )

    assert same_source.status_code == 409
    assert same_source.json()["code"] == "credential_login_taken"
    assert other_source.status_code == 201


async def test_password_change_keeps_history(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    credential = await create_credential(
        session, await create_source(session), admin, password="Old-Password-1"
    )

    response = await client.patch(
        f"/api/credentials/{credential.id}",
        json={"password": "New-Password-2"},
        headers={**admin_headers, "If-Match": '"1"'},
    )

    assert response.status_code == 200
    assert response.headers["etag"] == '"2"'
    assert (await _reveal(client, credential.id, admin_headers))["password"] == "New-Password-2"
    states = (
        await session.scalars(
            select(CredentialSecret.state)
            .where(CredentialSecret.credential_id == credential.id)
            .order_by(CredentialSecret.created_at, CredentialSecret.id)
        )
    ).all()
    assert states == [SecretState.RETIRED, SecretState.ACTIVE]
    changed = await session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.action == AuditAction.CREDENTIAL_PASSWORD_CHANGED)
    )
    assert changed == 1


async def test_edit_login_and_clear_comment(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    credential = await create_credential(
        session, await create_source(session), admin, comment="<p>note</p>"
    )

    response = await client.patch(
        f"/api/credentials/{credential.id}",
        json={"login": "new-login", "comment": None},
        headers={**admin_headers, "If-Match": "1"},
    )

    assert response.json()["login"] == "new-login"
    assert response.json()["has_comment"] is False
    assert (await _reveal(client, credential.id, admin_headers))["comment"] is None


async def test_stale_edit_is_rejected(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    """Two admins open the same row; the second save must not overwrite the first."""
    credential = await create_credential(session, await create_source(session), admin)
    url = f"/api/credentials/{credential.id}"

    first = await client.patch(
        url, json={"login": "first"}, headers={**admin_headers, "If-Match": '"1"'}
    )
    second = await client.patch(
        url, json={"login": "second"}, headers={**admin_headers, "If-Match": '"1"'}
    )

    assert first.status_code == 200
    assert second.status_code == 409
    assert second.json()["code"] == "credential_changed"
    assert (await client.get(url, headers=admin_headers)).json()["login"] == "first"


@pytest.mark.parametrize("header", [None, "", "abc"], ids=["missing", "empty", "garbage"])
async def test_edit_requires_if_match(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
    header: str | None,
) -> None:
    credential = await create_credential(session, await create_source(session), admin)
    headers = admin_headers if header is None else {**admin_headers, "If-Match": header}

    response = await client.patch(
        f"/api/credentials/{credential.id}", json={"login": "x"}, headers=headers
    )

    assert response.status_code == 428
    assert response.json()["code"] == "version_required"


async def test_delete_credential(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session)
    credential = await create_credential(session, source, admin)

    response = await client.delete(f"/api/credentials/{credential.id}", headers=admin_headers)

    assert response.status_code == 204
    assert (
        await client.get(f"/api/credentials/{credential.id}", headers=admin_headers)
    ).status_code == 404
    source_after = (await client.get(f"/api/sources/{source.id}", headers=admin_headers)).json()
    assert source_after["credential_count"] == 0


async def test_search_credentials_by_login(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    source = await create_source(session)
    await create_credential(session, source, admin, login="sales@example.com")
    await create_credential(session, source, admin, login="support@example.com")

    response = await client.get(
        f"/api/sources/{source.id}/credentials?q=SALES", headers=admin_headers
    )

    assert [c["login"] for c in response.json()["items"]] == ["sales@example.com"]


async def test_credential_count_ignores_deleted(session: AsyncSession, admin: AppUser) -> None:
    source = await create_source(session)
    await create_credential(session, source, admin, login="a")
    deleted = await create_credential(session, source, admin, login="b")
    deleted.deleted_at = func.now()
    await session.flush()

    remaining = await session.scalar(
        select(func.count())
        .select_from(Credential)
        .where(Credential.source_id == source.id, Credential.deleted_at.is_(None))
    )
    assert remaining == 1
