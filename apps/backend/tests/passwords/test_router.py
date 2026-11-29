from httpx import AsyncClient


async def test_admin_can_generate_password_with_policy(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    response = await client.post(
        "/api/passwords/generate",
        json={"policy": {"length": 32, "symbols": False}},
        headers=admin_headers,
    )

    assert response.status_code == 200
    password = response.json()["password"]
    assert len(password) == 32
    assert password.isalnum()


async def test_generate_uses_default_policy_without_body(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    response = await client.post("/api/passwords/generate", headers=admin_headers)

    assert response.status_code == 200
    assert len(response.json()["password"]) == 20


async def test_member_cannot_generate_passwords(
    client: AsyncClient, member_headers: dict[str, str]
) -> None:
    response = await client.post("/api/passwords/generate", headers=member_headers)

    assert response.status_code == 403
    assert response.json()["code"] == "admin_required"
