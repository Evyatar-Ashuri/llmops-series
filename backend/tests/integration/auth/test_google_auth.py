import os
from datetime import datetime, timedelta, timezone

from fastapi_users.jwt import generate_jwt
from fastapi_users.router.oauth import STATE_TOKEN_AUDIENCE
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def test_google_registration(
    api_client: AsyncClient,
    db_session: AsyncSession,
    mock_google_oauth: None,
) -> None:
    # Arrange
    state = generate_jwt(
        {
            "aud": STATE_TOKEN_AUDIENCE,
            "exp": int(
                (
                    datetime.now(timezone.utc)
                    + timedelta(minutes=10)
                ).timestamp()
            ),
        },
        os.environ["OAUTH_STATE_SECRET"],
    )

    # Act
    response = await api_client.get(
        "/auth/google/callback",
        params={
            "code": "mock-authorization-code",
            "state": state,
        },
        follow_redirects=False,
    )

    # Assert - successful authentication
    assert response.status_code == 302
    assert "rag_auth" in response.cookies

    # Assert - user persisted in the database
    result = await db_session.execute(
        select(User).where(
            User.email == "google-user@example.com"
        )
    )

    user = result.scalar_one()

    assert user.is_active is True
    assert user.is_verified is True
    assert user.is_superuser is False
