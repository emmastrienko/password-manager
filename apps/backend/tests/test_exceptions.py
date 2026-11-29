from httpx import ASGITransport, AsyncClient

from src.exceptions import Conflict, NotFound
from src.main import create_app


async def test_domain_errors_are_rendered_as_code_and_message() -> None:
    app = create_app()

    @app.get("/boom-not-found")
    async def boom_not_found() -> None:
        raise NotFound

    @app.get("/boom-conflict")
    async def boom_conflict() -> None:
        raise Conflict("Credential was changed by another admin")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        not_found = await ac.get("/boom-not-found")
        conflict = await ac.get("/boom-conflict")

    assert not_found.status_code == 404
    assert not_found.json() == {"code": "not_found", "message": "Not found"}
    assert conflict.status_code == 409
    assert conflict.json() == {
        "code": "conflict",
        "message": "Credential was changed by another admin",
    }
