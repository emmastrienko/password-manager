import pytest
from httpx import ASGITransport, AsyncClient

from src.config import settings
from src.constants import Environment
from src.main import create_app


async def test_liveness_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_readiness_checks_database(client: AsyncClient) -> None:
    response = await client.get("/api/health/ready")

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("environment", "docs_visible"),
    [
        (Environment.LOCAL, True),
        (Environment.STAGING, True),
        (Environment.TESTING, False),
        (Environment.PRODUCTION, False),
    ],
)
async def test_openapi_visible_only_in_local_and_staging(
    monkeypatch: pytest.MonkeyPatch, environment: Environment, docs_visible: bool
) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)
    transport = ASGITransport(app=create_app())

    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        schema = await ac.get("/api/openapi.json")
        docs = await ac.get("/api/docs")

    assert (schema.status_code == 200) is docs_visible
    assert (docs.status_code == 200) is docs_visible
