import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.constants import Environment
from src.seed import service
from src.seed.data import (
    ASSETS_DIR,
    DEMO_CLIENTS,
    DEMO_GRANTS,
    DEMO_PASSWORD,
    DEMO_SOURCES,
    DEMO_USERS,
)
from src.seed.exceptions import SeedNotAllowed
from src.sources.models import Source
from src.users.constants import UserRole, UserStatus
from src.users.models import AppUser
from tests.factories import create_user


async def _demo_users(session: AsyncSession) -> dict[str, AppUser]:
    rows = await session.scalars(
        select(AppUser).where(AppUser.login.in_([user.login for user in DEMO_USERS]))
    )
    return {user.login: user for user in rows}


async def test_creates_every_demo_user(session: AsyncSession) -> None:
    report = await service.seed_demo_data(session)

    users = await _demo_users(session)
    assert sorted(report.created) == sorted(users) == sorted(u.login for u in DEMO_USERS)
    assert {user.status for user in users.values()} == set(UserStatus)
    assert any(user.role == UserRole.ADMIN for user in users.values())
    assert users["viktor.polishchuk"].offboarded_at is not None


async def test_demo_password_signs_in(client: AsyncClient, session: AsyncSession) -> None:
    await service.seed_demo_data(session)

    response = await client.post(
        "/api/auth/login", json={"login": "demo.admin", "password": DEMO_PASSWORD}
    )

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"


async def test_running_twice_changes_nothing(session: AsyncSession) -> None:
    await create_user(session, login="ivan.petrenko", full_name="Вже існує")

    first = await service.seed_demo_data(session)
    second = await service.seed_demo_data(session)

    assert first.skipped == ["ivan.petrenko"]
    assert second.created == []
    assert (await _demo_users(session))["ivan.petrenko"].full_name == "Вже існує"
    count = await session.scalar(select(func.count()).select_from(AppUser))
    assert count == len(DEMO_USERS)


@pytest.mark.parametrize("environment", [Environment.STAGING, Environment.PRODUCTION])
async def test_refuses_deployed_environments(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch, environment: Environment
) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)

    with pytest.raises(SeedNotAllowed):
        await service.seed_demo_data(session)


async def test_creates_demo_sources_with_encrypted_passwords(session: AsyncSession) -> None:
    report = await service.seed_demo_data(session)

    assert sorted(report.sources_created) == sorted(s.name for s in DEMO_SOURCES)
    assert report.credentials_created == sum(len(s.credentials) for s in DEMO_SOURCES)
    instagram = await session.scalar(select(Source).where(Source.name == "Instagram"))
    assert instagram is not None
    assert instagram.password_policy is not None
    assert instagram.password_policy["length"] == 16
    assert instagram.password_policy["symbols"] is False

    again = await service.seed_demo_data(session)
    assert again.sources_created == []
    assert again.credentials_created == 0


async def test_creates_clients_and_grants_once(session: AsyncSession) -> None:
    report = await service.seed_demo_data(session)

    assert sorted(report.clients_created) == sorted(c.full_name for c in DEMO_CLIENTS)
    assert report.grants_added == sum(len(g.credentials) + len(g.clients) for g in DEMO_GRANTS)

    again = await service.seed_demo_data(session)
    assert again.clients_created == []
    assert again.grants_added == 0


async def test_adds_logos_and_photos_once(session: AsyncSession) -> None:
    report = await service.seed_demo_data(session)

    logos = [source.logo for source in DEMO_SOURCES if source.logo]
    photos = [
        user.login for user in DEMO_USERS if (ASSETS_DIR / "photos" / f"{user.login}.jpg").is_file()
    ]
    assert logos and photos
    assert report.images_added == len(logos) + len(photos)
    facebook = await session.scalar(select(Source).where(Source.name == "Facebook"))
    hosting = await session.scalar(select(Source).where(Source.name == "Хостинг"))
    assert facebook is not None and facebook.logo_path is not None
    assert hosting is not None and hosting.logo_path is None  # shows its first letter
    users = await _demo_users(session)
    assert users["demo.admin"].photo_path is not None
    assert users["taras.lysenko"].photo_path is None  # shows initials

    again = await service.seed_demo_data(session)
    assert again.images_added == 0
