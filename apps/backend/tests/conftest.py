"""Test setup.

Tests run against a real PostgreSQL database (`TEST_DATABASE_URL`). The schema is built
by the Alembic migrations once per session; every test runs inside a transaction that is
rolled back afterwards, so services may `commit()` freely.
"""

import os
import tempfile
from pathlib import Path

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://pm:pm@localhost:5432/pm_test"
)

# Must be set before `src` is imported: settings are read at import time.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["ENVIRONMENT"] = "testing"
os.environ["JWT_SECRET"] = "test-only-secret-that-is-at-least-32-characters"
os.environ["ENCRYPTION_KEY"] = "dGVzdC1vbmx5LWtleS10aGF0LWlzLTMyLWJ5dGVzISE="  # 32 bytes
os.environ["REFRESH_COOKIE_SECURE"] = "false"  # the test client talks plain http
os.environ["MEDIA_DIR"] = str(Path(tempfile.mkdtemp(prefix="pm-test-media-")))

import asyncio  # noqa: E402
from collections.abc import AsyncIterator  # noqa: E402

import asyncpg  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config as AlembicConfig  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import make_url  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from src.database import engine, get_session  # noqa: E402
from src.main import app  # noqa: E402
from src.users.constants import UserRole  # noqa: E402
from src.users.models import AppUser  # noqa: E402
from tests.factories import auth_headers, create_user  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]


async def _recreate_database() -> None:
    url = make_url(TEST_DATABASE_URL)
    conn = await asyncpg.connect(
        host=url.host, port=url.port, user=url.username, password=url.password, database="postgres"
    )
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)')
        await conn.execute(f'CREATE DATABASE "{url.database}"')
    finally:
        await conn.close()


def _run_migrations() -> None:
    config = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")


@pytest.fixture(scope="session", autouse=True)
async def _database() -> AsyncIterator[None]:
    await _recreate_database()
    # Alembic's env.py calls asyncio.run(), which needs a thread without a running loop.
    await asyncio.to_thread(_run_migrations)
    yield
    await engine.dispose()


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    async with engine.connect() as connection:
        transaction = await connection.begin()
        db_session = AsyncSession(
            bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        )
        try:
            yield db_session
        finally:
            await db_session.close()
            await transaction.rollback()


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def override_session() -> AsyncIterator[AsyncSession]:
        yield session

    app.dependency_overrides[get_session] = override_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def admin(session: AsyncSession) -> AppUser:
    return await create_user(
        session, login="admin", full_name="Адмін Тестовий", role=UserRole.ADMIN
    )


@pytest.fixture
async def member(session: AsyncSession) -> AppUser:
    return await create_user(session, login="member", full_name="Іван Петренко")


@pytest.fixture
def admin_headers(admin: AppUser) -> dict[str, str]:
    return auth_headers(admin)


@pytest.fixture
def member_headers(member: AppUser) -> dict[str, str]:
    return auth_headers(member)
