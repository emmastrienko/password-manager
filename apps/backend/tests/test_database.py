from collections.abc import AsyncIterator

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_session
from src.main import app
from src.users.models import AppUser


async def test_one_session_per_request_across_the_dependency_chain(
    client: AsyncClient, session: AsyncSession, admin: AppUser, admin_headers: dict[str, str]
) -> None:
    """GET /users/{id} resolves the current user and the target user through separate
    dependencies; FastAPI must hand all of them the same, single session."""
    opened = 0

    async def counting_session() -> AsyncIterator[AsyncSession]:
        nonlocal opened
        opened += 1
        yield session

    app.dependency_overrides[get_session] = counting_session

    response = await client.get(f"/api/users/{admin.id}", headers=admin_headers)

    assert response.status_code == 200
    assert opened == 1
