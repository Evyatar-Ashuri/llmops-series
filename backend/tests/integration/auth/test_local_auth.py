from httpx import AsyncClient


async def test_local_registration_disabled(
    api_client: AsyncClient,
) -> None:
    # Act
    response = await api_client.post("/auth/register")

    # Assert
    assert response.status_code == 404


async def test_local_login_disabled(
    api_client: AsyncClient,
) -> None:
    # Act
    response = await api_client.post("/auth/jwt/login")

    # Assert
    assert response.status_code == 404
