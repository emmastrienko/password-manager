import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.security import verify_password
from src.users.constants import UserRole, UserStatus
from src.users.models import AppUser
from tests.factories import auth_headers, create_user

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"\x00" * 64

# ---- Authorization matrix: every admin-only endpoint × anonymous / member ----

ADMIN_ONLY_ENDPOINTS = [
    ("GET", "/api/users"),
    ("POST", "/api/users"),
    ("PATCH", "/api/users/{id}"),
    ("DELETE", "/api/users/{id}"),
    ("POST", "/api/users/{id}/reset-password"),
    ("PUT", "/api/users/{id}/photo"),
    ("DELETE", "/api/users/{id}/photo"),
]


@pytest.mark.parametrize(("method", "path"), ADMIN_ONLY_ENDPOINTS)
async def test_admin_only_endpoints_reject_anonymous(
    client: AsyncClient, member: AppUser, method: str, path: str
) -> None:
    response = await client.request(method, path.format(id=member.id))

    assert response.status_code == 401


@pytest.mark.parametrize(("method", "path"), ADMIN_ONLY_ENDPOINTS)
async def test_admin_only_endpoints_reject_members(
    client: AsyncClient, member: AppUser, member_headers: dict[str, str], method: str, path: str
) -> None:
    response = await client.request(method, path.format(id=member.id), headers=member_headers)

    assert response.status_code == 403


# ---- Viewing ----


async def test_member_can_view_self_but_not_others(
    client: AsyncClient, admin: AppUser, member: AppUser, member_headers: dict[str, str]
) -> None:
    own = await client.get(f"/api/users/{member.id}", headers=member_headers)
    other = await client.get(f"/api/users/{admin.id}", headers=member_headers)

    assert own.status_code == 200
    assert other.status_code == 403


async def test_unknown_user_returns_404(client: AsyncClient, admin_headers: dict[str, str]) -> None:
    response = await client.get(f"/api/users/{uuid.uuid4()}", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["code"] == "user_not_found"


async def test_list_users_searches_filters_and_counts(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    await create_user(session, login="olena", full_name="Олена Коваль", phone="+380501112233")
    await create_user(session, login="petro", full_name="Петро Коваль", status=UserStatus.BLOCKED)
    await create_user(session, login="taras", full_name="Тарас Шевчук")

    by_name = await client.get("/api/users", params={"q": "коваль"}, headers=admin_headers)
    by_phone = await client.get("/api/users", params={"q": "50111"}, headers=admin_headers)
    blocked = await client.get("/api/users", params={"status": "blocked"}, headers=admin_headers)
    paged = await client.get("/api/users", params={"limit": 2}, headers=admin_headers)

    assert {u["login"] for u in by_name.json()["items"]} == {"olena", "petro"}
    assert by_name.json()["total"] == 2
    assert [u["login"] for u in by_phone.json()["items"]] == ["olena"]
    assert [u["login"] for u in blocked.json()["items"]] == ["petro"]
    assert len(paged.json()["items"]) == 2
    assert paged.json()["total"] == 4  # the admin included


# ---- Creating ----


async def test_create_user_returns_one_time_temporary_password(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    response = await client.post(
        "/api/users",
        json={"login": "  New.User ", "full_name": "Нова Людина", "phone": "+380 (50) 123-45-67"},
        headers=admin_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["login"] == "new.user"
    assert body["user"]["role"] == "user"
    assert body["user"]["must_change_password"] is True

    user = await session.get(AppUser, uuid.UUID(body["user"]["id"]))
    assert user is not None
    assert verify_password(user.password_hash, body["temporary_password"])


async def test_create_user_rejects_taken_login(
    client: AsyncClient, member: AppUser, admin_headers: dict[str, str]
) -> None:
    response = await client.post(
        "/api/users", json={"login": "member", "full_name": "Двійник"}, headers=admin_headers
    )

    assert response.status_code == 409
    assert response.json()["code"] == "login_taken"


@pytest.mark.parametrize(
    "payload",
    [
        {"login": "ab", "full_name": "Короткий Логін"},
        {"login": "has space", "full_name": "Пробіл"},
        {"login": "valid", "full_name": "X"},
        {"login": "valid", "full_name": "Телефон", "phone": "not-a-phone"},
        {"login": "valid", "full_name": "Роль", "role": "superuser"},
    ],
)
async def test_create_user_validates_input(
    client: AsyncClient, admin_headers: dict[str, str], payload: dict[str, str]
) -> None:
    response = await client.post("/api/users", json=payload, headers=admin_headers)

    assert response.status_code == 422


# ---- Updating, blocking ----


async def test_update_user_fields(
    client: AsyncClient, member: AppUser, admin_headers: dict[str, str]
) -> None:
    response = await client.patch(
        f"/api/users/{member.id}",
        json={"full_name": "Іван Оновлений", "phone": "+380671234567", "role": "admin"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Іван Оновлений"
    assert response.json()["role"] == "admin"


async def test_blocking_a_user_kills_their_sessions(
    client: AsyncClient,
    member: AppUser,
    member_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    response = await client.patch(
        f"/api/users/{member.id}", json={"status": "blocked"}, headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "blocked"
    assert (await client.get("/api/auth/me", headers=member_headers)).status_code == 401


async def test_status_cannot_be_set_to_offboarded_via_edit(
    client: AsyncClient, member: AppUser, admin_headers: dict[str, str]
) -> None:
    response = await client.patch(
        f"/api/users/{member.id}", json={"status": "offboarded"}, headers=admin_headers
    )

    assert response.status_code == 422


@pytest.mark.parametrize("payload", [{"status": "blocked"}, {"role": "user"}])
async def test_admin_cannot_block_or_demote_self(
    client: AsyncClient, admin: AppUser, admin_headers: dict[str, str], payload: dict[str, str]
) -> None:
    response = await client.patch(f"/api/users/{admin.id}", json=payload, headers=admin_headers)

    assert response.status_code == 403
    assert response.json()["code"] == "cannot_modify_self"


async def test_admin_can_block_another_admin(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    other = await create_user(session, login="other-admin", role=UserRole.ADMIN)

    response = await client.patch(
        f"/api/users/{other.id}", json={"status": "blocked"}, headers=admin_headers
    )

    assert response.status_code == 200


async def test_unblocking_restores_access(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    user = await create_user(session, login="paused", status=UserStatus.BLOCKED)

    response = await client.patch(
        f"/api/users/{user.id}", json={"status": "active"}, headers=admin_headers
    )

    assert response.status_code == 200
    assert (await client.get("/api/auth/me", headers=auth_headers(user))).status_code == 200


async def test_offboarded_user_cannot_be_edited(
    client: AsyncClient, session: AsyncSession, admin_headers: dict[str, str]
) -> None:
    user = await create_user(session, login="gone", status=UserStatus.OFFBOARDED)

    response = await client.patch(
        f"/api/users/{user.id}", json={"full_name": "Повернувся"}, headers=admin_headers
    )

    assert response.status_code == 409
    assert response.json()["code"] == "user_offboarded"


async def test_rename_to_taken_login_is_refused(
    client: AsyncClient, member: AppUser, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    response = await client.patch(
        f"/api/users/{member.id}", json={"login": "admin"}, headers=admin_headers
    )

    assert response.status_code == 409


# ---- Deleting ----


async def test_deleted_user_disappears_and_frees_the_login(
    client: AsyncClient,
    member: AppUser,
    member_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    response = await client.delete(f"/api/users/{member.id}", headers=admin_headers)

    assert response.status_code == 204
    assert (await client.get(f"/api/users/{member.id}", headers=admin_headers)).status_code == 404
    assert (await client.get("/api/auth/me", headers=member_headers)).status_code == 401
    recreated = await client.post(
        "/api/users", json={"login": "member", "full_name": "Новий Іван"}, headers=admin_headers
    )
    assert recreated.status_code == 201


async def test_admin_cannot_delete_self(
    client: AsyncClient, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    response = await client.delete(f"/api/users/{admin.id}", headers=admin_headers)

    assert response.status_code == 403


# ---- Reset password ----


async def test_reset_password_issues_temporary_password_and_signs_out(
    client: AsyncClient,
    member: AppUser,
    member_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    response = await client.post(f"/api/users/{member.id}/reset-password", headers=admin_headers)

    assert response.status_code == 200
    temporary = response.json()["temporary_password"]
    assert verify_password(member.password_hash, temporary)
    assert member.must_change_password is True
    assert (await client.get("/api/auth/me", headers=member_headers)).status_code == 401

    login = await client.post("/api/auth/login", json={"login": "member", "password": temporary})
    assert login.status_code == 200
    assert login.json()["user"]["must_change_password"] is True


# ---- Photo ----


@pytest.mark.parametrize(
    ("data", "media_type"),
    [(PNG, "image/png"), (JPEG, "image/jpeg"), (WEBP, "image/webp")],
    ids=["png", "jpeg", "webp"],
)
async def test_photo_upload_and_download(
    client: AsyncClient,
    member: AppUser,
    member_headers: dict[str, str],
    admin_headers: dict[str, str],
    data: bytes,
    media_type: str,
) -> None:
    upload = await client.put(
        f"/api/users/{member.id}/photo",
        files={"file": ("avatar.bin", data, "application/octet-stream")},
        headers=admin_headers,
    )
    assert upload.status_code == 200
    assert upload.json()["has_photo"] is True

    # Users can see their own photo.
    download = await client.get(f"/api/users/{member.id}/photo", headers=member_headers)
    assert download.status_code == 200
    assert download.headers["content-type"] == media_type
    assert download.content == data


async def test_photo_upload_rejects_non_images_regardless_of_name(
    client: AsyncClient, member: AppUser, admin_headers: dict[str, str]
) -> None:
    response = await client.put(
        f"/api/users/{member.id}/photo",
        files={"file": ("avatar.png", b"<svg onload=alert(1)>", "image/png")},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_image"


async def test_photo_upload_rejects_large_files(
    client: AsyncClient, member: AppUser, admin_headers: dict[str, str]
) -> None:
    too_big = PNG + bytes(2 * 1024 * 1024)

    response = await client.put(
        f"/api/users/{member.id}/photo",
        files={"file": ("big.png", too_big, "image/png")},
        headers=admin_headers,
    )

    assert response.status_code == 413


async def test_replacing_and_removing_photo(
    client: AsyncClient, member: AppUser, admin_headers: dict[str, str]
) -> None:
    for data in (PNG, JPEG):
        await client.put(
            f"/api/users/{member.id}/photo", files={"file": ("a", data)}, headers=admin_headers
        )

    removed = await client.delete(f"/api/users/{member.id}/photo", headers=admin_headers)
    missing = await client.get(f"/api/users/{member.id}/photo", headers=admin_headers)

    assert removed.status_code == 204
    assert missing.status_code == 404


async def test_member_cannot_see_other_photos(
    client: AsyncClient, admin: AppUser, member_headers: dict[str, str]
) -> None:
    response = await client.get(f"/api/users/{admin.id}/photo", headers=member_headers)

    assert response.status_code == 403


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
async def test_non_admins_cannot_probe_user_ids(
    client: AsyncClient, member_headers: dict[str, str], method: str
) -> None:
    """A missing ID must answer like an existing one (403), not reveal itself with 404."""
    response = await client.request(
        method, "/api/users/00000000-0000-7000-8000-000000000000", headers=member_headers, json={}
    )

    assert response.status_code == 403
