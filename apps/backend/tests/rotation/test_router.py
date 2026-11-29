"""Two-phase password rotation (US-22 … US-27)."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.audit.constants import AuditAction
from src.audit.models import AuditLog
from src.credentials.models import Credential
from src.users.models import AppUser
from tests.factories import create_credential, create_source

OLD_PASSWORD = "S3cret-Value-1"  # noqa: S105  # the factory's default


async def _post(client: AsyncClient, path: str, headers: dict[str, str], **kwargs: Any) -> Any:
    response = await client.post(path, headers=headers, **kwargs)
    assert response.status_code == 200, response.text
    return response.json()


async def _reveal(client: AsyncClient, credential: Credential, headers: dict[str, str]) -> str:
    body = await _post(client, f"/api/credentials/{credential.id}/reveal", headers)
    return body["password"]  # type: ignore[no-any-return]


async def test_rotation_is_admin_only(client: AsyncClient, member_headers: dict[str, str]) -> None:
    some_id = uuid.uuid4()
    for method, path in [
        ("POST", f"/api/credentials/{some_id}/rotate"),
        ("POST", f"/api/users/{some_id}/rotate"),
        ("POST", f"/api/sources/{some_id}/rotate"),
        ("GET", "/api/rotation/jobs"),
        ("GET", f"/api/rotation/jobs/{some_id}"),
        ("GET", "/api/rotation/tasks"),
        ("POST", f"/api/rotation/tasks/{some_id}/reveal"),
        ("POST", f"/api/rotation/tasks/{some_id}/confirm"),
        ("POST", f"/api/rotation/tasks/{some_id}/cancel"),
    ]:
        response = await client.request(method, path, headers=member_headers, json={})
        assert response.status_code == 403, (method, path)


async def test_confirming_makes_the_new_password_active(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
) -> None:
    """US-24, US-22: the old password stays in use until the change is confirmed."""
    source = await create_source(session, password_policy={"length": 24})
    credential = await create_credential(session, source, admin)

    job = await _post(client, f"/api/credentials/{credential.id}/rotate", admin_headers)
    assert job["trigger"] == "single"
    assert job["status"] == "needs_attention"
    assert job["progress"] == {"total": 1, "done": 0, "manual_required": 1, "cancelled": 0}
    task = job["tasks"][0]
    assert task["provider"] == "manual"
    assert task["credential"]["status"] == "rotation_pending"

    # Readers still get the old password; the admin sees the new one in the task.
    assert await _reveal(client, credential, admin_headers) == OLD_PASSWORD
    pending = await _post(client, f"/api/rotation/tasks/{task['id']}/reveal", admin_headers)
    new_password = pending["password"]
    assert len(new_password) == 24  # the source's policy
    assert new_password != OLD_PASSWORD

    confirmed = await _post(client, f"/api/rotation/tasks/{task['id']}/confirm", admin_headers)
    assert confirmed["status"] == "done"
    assert confirmed["completed_by"]["id"] == str(admin.id)
    assert confirmed["credential"]["status"] == "active"
    assert await _reveal(client, credential, admin_headers) == new_password

    job = (await client.get(f"/api/rotation/jobs/{job['id']}", headers=admin_headers)).json()
    assert job["status"] == "done"
    assert job["finished_at"] is not None

    again = await client.post(f"/api/rotation/tasks/{task['id']}/confirm", headers=admin_headers)
    assert again.status_code == 409
    assert again.json()["code"] == "rotation_task_closed"

    actions = set(
        await session.scalars(select(AuditLog.action).where(AuditLog.action.like("rotation.%")))
    )
    assert actions == {
        AuditAction.ROTATION_STARTED,
        AuditAction.ROTATION_PENDING_REVEALED,
        AuditAction.ROTATION_CONFIRMED,
    }


async def test_cancelling_keeps_the_old_password(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
) -> None:
    """US-26"""
    credential = await create_credential(session, await create_source(session), admin)
    job = await _post(client, f"/api/credentials/{credential.id}/rotate", admin_headers)
    task_id = job["tasks"][0]["id"]

    cancelled = await _post(
        client,
        f"/api/rotation/tasks/{task_id}/cancel",
        admin_headers,
        json={"note": "Сайт не прийняв пароль"},
    )
    assert cancelled["status"] == "cancelled"
    assert cancelled["note"] == "Сайт не прийняв пароль"
    assert cancelled["credential"]["status"] == "active"
    assert await _reveal(client, credential, admin_headers) == OLD_PASSWORD
    pending = await client.post(f"/api/rotation/tasks/{task_id}/reveal", headers=admin_headers)
    assert pending.status_code == 409


async def test_a_pending_change_blocks_edits_and_a_second_rotation(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
) -> None:
    source = await create_source(session)
    pending = await create_credential(session, source, admin, login="pending")
    await create_credential(session, source, admin, login="other")
    await _post(client, f"/api/credentials/{pending.id}/rotate", admin_headers)

    again = await client.post(f"/api/credentials/{pending.id}/rotate", headers=admin_headers)
    assert again.status_code == 409
    assert again.json()["code"] == "nothing_to_rotate"

    current = (
        await client.get(f"/api/sources/{source.id}/credentials", headers=admin_headers)
    ).json()["items"]
    version = next(c["version"] for c in current if c["login"] == "pending")
    edit = await client.patch(
        f"/api/credentials/{pending.id}",
        json={"password": "Another-Passw0rd!"},
        headers={**admin_headers, "If-Match": f'"{version}"'},
    )
    assert edit.status_code == 409
    assert edit.json()["code"] == "credential_rotation_pending"

    # US-27: the whole source; the already pending password is skipped, not doubled.
    job = await _post(client, f"/api/sources/{source.id}/rotate", admin_headers)
    assert job["trigger"] == "bulk_source"
    assert job["target_source"]["id"] == str(source.id)
    assert job["skipped_count"] == 1
    assert [t["credential"]["login"] for t in job["tasks"]] == ["other"]


async def test_queue_lists_open_tasks_priority_first(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
) -> None:
    source = await create_source(session)
    first = await create_credential(session, source, admin, login="first")
    second = await create_credential(session, source, admin, login="second")
    for credential in (first, second):
        await _post(client, f"/api/credentials/{credential.id}/rotate", admin_headers)

    queue = (await client.get("/api/rotation/tasks", headers=admin_headers)).json()
    assert queue["open_total"] == 2
    assert [t["credential"]["login"] for t in queue["items"]] == ["first", "second"]

    await _post(client, f"/api/rotation/tasks/{queue['items'][0]['id']}/confirm", admin_headers)
    queue = (await client.get("/api/rotation/tasks?q=seco", headers=admin_headers)).json()
    assert queue["open_total"] == 1
    assert [t["credential"]["login"] for t in queue["items"]] == ["second"]
    done = (await client.get("/api/rotation/tasks?status=done", headers=admin_headers)).json()
    assert [t["credential"]["login"] for t in done["items"]] == ["first"]


async def test_provider_that_changes_the_password_itself(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
) -> None:
    """An API provider finishes the change without a person; a failure falls back to the
    manual queue with the provider's note."""
    source = await create_source(session)
    source.rotation_provider = "fake"
    ok = await create_credential(session, source, admin, login="ok@example.com")
    await create_credential(session, source, admin, login="fail@example.com")

    job = await _post(client, f"/api/sources/{source.id}/rotate", admin_headers)
    tasks = {t["credential"]["login"]: t for t in job["tasks"]}
    assert tasks["ok@example.com"]["status"] == "done"
    assert tasks["fail@example.com"]["status"] == "manual_required"
    assert tasks["fail@example.com"]["note"]
    assert job["status"] == "needs_attention"
    assert await _reveal(client, ok, admin_headers) != OLD_PASSWORD


async def test_deleting_a_password_cancels_its_open_task(
    client: AsyncClient,
    session: AsyncSession,
    admin: AppUser,
    admin_headers: dict[str, str],
) -> None:
    credential = await create_credential(session, await create_source(session), admin)
    job = await _post(client, f"/api/credentials/{credential.id}/rotate", admin_headers)

    version = job["tasks"][0]["credential"]["version"]
    deleted = await client.delete(
        f"/api/credentials/{credential.id}",
        headers={**admin_headers, "If-Match": f'"{version}"'},
    )
    assert deleted.status_code == 204, deleted.text

    job = (await client.get(f"/api/rotation/jobs/{job['id']}", headers=admin_headers)).json()
    assert job["status"] == "done"
    assert job["tasks"][0]["status"] == "cancelled"
