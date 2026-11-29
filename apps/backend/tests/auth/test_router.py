from datetime import timedelta

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.audit.constants import AuditAction
from src.audit.models import AuditLog
from src.auth.config import auth_settings
from src.users.constants import UserStatus
from src.users.models import AppUser
from src.utils import utcnow
from tests.factories import CSRF_HEADERS, DEFAULT_PASSWORD, auth_headers, create_user

COOKIE = auth_settings.REFRESH_COOKIE_NAME


async def _login(client: AsyncClient, login: str, password: str = DEFAULT_PASSWORD) -> Response:
    return await client.post("/api/auth/login", json={"login": login, "password": password})


async def _audit_count(session: AsyncSession, action: AuditAction) -> int:
    return (
        await session.scalar(
            select(func.count()).select_from(AuditLog).where(AuditLog.action == action)
        )
        or 0
    )


# ---- US-01: login ----


async def test_us01_login_returns_token_and_sets_refresh_cookie(
    client: AsyncClient, session: AsyncSession, member: AppUser
) -> None:
    response = await _login(client, "MEMBER")  # login is case-insensitive

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["login"] == "member"
    assert "password_hash" not in body["user"]

    cookie = response.headers["set-cookie"]
    assert f"{COOKIE}=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=strict" in cookie
    assert "Path=/api/auth" in cookie
    assert await _audit_count(session, AuditAction.LOGIN_SUCCEEDED) == 1


@pytest.mark.parametrize("login", ["member", "nobody"], ids=["wrong-password", "unknown-login"])
async def test_us01_failed_login_gives_the_same_generic_error(
    client: AsyncClient, session: AsyncSession, member: AppUser, login: str
) -> None:
    response = await _login(client, login, "wrong-password")

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_credentials"
    assert await _audit_count(session, AuditAction.LOGIN_FAILED) == 1


async def test_us01_account_locks_after_repeated_failures(
    client: AsyncClient, member: AppUser
) -> None:
    for _ in range(auth_settings.MAX_FAILED_LOGINS):
        assert (await _login(client, "member", "wrong-password")).status_code == 401

    # Even the correct password is refused while locked.
    response = await _login(client, "member")

    assert response.status_code == 429
    assert response.json()["code"] == "account_locked"


async def test_us01_lock_expires(client: AsyncClient, member: AppUser) -> None:
    member.locked_until = utcnow() - timedelta(seconds=1)

    assert (await _login(client, "member")).status_code == 200


async def test_us01_successful_login_resets_failed_attempts(
    client: AsyncClient, member: AppUser
) -> None:
    for _ in range(auth_settings.MAX_FAILED_LOGINS - 1):
        await _login(client, "member", "wrong-password")

    await _login(client, "member")

    assert member.failed_login_attempts == 0


@pytest.mark.parametrize("status", [UserStatus.BLOCKED, UserStatus.OFFBOARDED])
async def test_us01_inactive_user_cannot_log_in(
    client: AsyncClient, session: AsyncSession, status: UserStatus
) -> None:
    await create_user(session, login="inactive", status=status)

    response = await _login(client, "inactive")

    assert response.status_code == 403
    assert response.json()["code"] == "account_inactive"


# ---- Sessions ----


async def test_me_returns_current_user(
    client: AsyncClient, member: AppUser, member_headers: dict[str, str]
) -> None:
    response = await client.get("/api/auth/me", headers=member_headers)

    assert response.status_code == 200
    assert response.json()["id"] == str(member.id)


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer garbage"}, {"Authorization": "Basic Zm9vOmJhcg=="}],
    ids=["missing", "garbage", "wrong-scheme"],
)
async def test_me_requires_valid_token(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.get("/api/auth/me", headers=headers)

    assert response.status_code == 401


async def test_bumping_token_version_kills_sessions_immediately(
    client: AsyncClient, member: AppUser, member_headers: dict[str, str]
) -> None:
    member.token_version += 1

    response = await client.get("/api/auth/me", headers=member_headers)

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


async def test_blocked_user_token_stops_working(
    client: AsyncClient, member: AppUser, member_headers: dict[str, str]
) -> None:
    member.status = UserStatus.BLOCKED

    assert (await client.get("/api/auth/me", headers=member_headers)).status_code == 401


async def test_refresh_rotates_the_refresh_token(client: AsyncClient, member: AppUser) -> None:
    await _login(client, "member")
    first_cookie = client.cookies[COOKIE]

    response = await client.post("/api/auth/refresh", headers=CSRF_HEADERS)

    assert response.status_code == 200
    assert client.cookies[COOKIE] != first_cookie

    # The old refresh token is single-use.
    client.cookies.set(COOKIE, first_cookie, path="/api/auth")
    reused = await client.post("/api/auth/refresh", headers=CSRF_HEADERS)
    assert reused.status_code == 401


async def test_refresh_requires_csrf_header(client: AsyncClient, member: AppUser) -> None:
    await _login(client, "member")

    response = await client.post("/api/auth/refresh")

    assert response.status_code == 403
    assert response.json()["code"] == "csrf_header_missing"


async def test_refresh_without_cookie_is_rejected(client: AsyncClient) -> None:
    response = await client.post("/api/auth/refresh", headers=CSRF_HEADERS)

    assert response.status_code == 401


async def test_refresh_fails_for_blocked_user(client: AsyncClient, member: AppUser) -> None:
    await _login(client, "member")
    member.status = UserStatus.BLOCKED

    response = await client.post("/api/auth/refresh", headers=CSRF_HEADERS)

    assert response.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient, member: AppUser) -> None:
    await _login(client, "member")
    cookie = client.cookies[COOKIE]

    response = await client.post("/api/auth/logout", headers=CSRF_HEADERS)

    assert response.status_code == 204
    client.cookies.set(COOKIE, cookie, path="/api/auth")
    assert (await client.post("/api/auth/refresh", headers=CSRF_HEADERS)).status_code == 401


# ---- US-02: forced password change ----


async def test_us02_temporary_password_blocks_the_app_until_changed(
    client: AsyncClient, session: AsyncSession
) -> None:
    user = await create_user(session, login="newbie", must_change_password=True)
    headers = auth_headers(user)

    # Allowed: who am I, change password.
    assert (await client.get("/api/auth/me", headers=headers)).status_code == 200
    # Blocked: everything else.
    blocked = await client.get(f"/api/users/{user.id}", headers=headers)
    assert blocked.status_code == 403
    assert blocked.json()["code"] == "password_change_required"

    response = await client.post(
        "/api/auth/change-password",
        json={"current_password": DEFAULT_PASSWORD, "new_password": "a-brand-new-password"},
        headers=headers,
    )

    assert response.status_code == 200
    new_headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    assert (await client.get(f"/api/users/{user.id}", headers=new_headers)).status_code == 200
    # The old token was invalidated by the password change.
    assert (await client.get("/api/auth/me", headers=headers)).status_code == 401


async def test_change_password_requires_current_password(
    client: AsyncClient, member_headers: dict[str, str]
) -> None:
    response = await client.post(
        "/api/auth/change-password",
        json={"current_password": "wrong-password", "new_password": "a-brand-new-password"},
        headers=member_headers,
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("new_password", "code"),
    [
        ("Sh0rt!pass", "password_too_short"),
        ("password1234", "password_too_weak"),
        ("member-Lantern-Orbit", "password_contains_personal_info"),
        ("Петренко-Ліхтар-Орбіта", "password_contains_personal_info"),
        (DEFAULT_PASSWORD, "same_password"),
    ],
    ids=["too-short", "too-weak", "own-login", "own-name", "same-as-current"],
)
async def test_change_password_validates_new_password(
    client: AsyncClient, member_headers: dict[str, str], new_password: str, code: str
) -> None:
    response = await client.post(
        "/api/auth/change-password",
        json={"current_password": DEFAULT_PASSWORD, "new_password": new_password},
        headers=member_headers,
    )

    assert response.status_code in (400, 422)
    body = response.json()
    # Field-validator errors come back as FastAPI 422 details; service errors as {code}.
    codes = {body["code"]} if "code" in body else {error["type"] for error in body["detail"]}
    assert code in codes


async def test_passwords_are_not_trimmed(client: AsyncClient, session: AsyncSession) -> None:
    await create_user(session, login="spacey", password="  Vivid Lantern Orbit  ")

    assert (await _login(client, "spacey", "  Vivid Lantern Orbit  ")).status_code == 200
    assert (await _login(client, "spacey", "Vivid Lantern Orbit")).status_code == 401
