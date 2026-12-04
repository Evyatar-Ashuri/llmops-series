import os

os.environ["DATABASE_URL"] = (
    "postgresql+asyncpg://"
    "test_user:test_password@localhost:5433/llmops_test"
)

os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["OAUTH_STATE_SECRET"] = "test-oauth-state-secret"
os.environ["GOOGLE_CLIENT_ID"] = "test-google-client-id"
os.environ["GOOGLE_CLIENT_SECRET"] = "test-google-client-secret"
os.environ["ENABLE_LOCAL_AUTH"] = "false"
os.environ["ENV"] = "testing"

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.routes.auth import include_auth_routers
from app.auth.database import get_async_session
from unittest.mock import AsyncMock

from app.auth.service import google_oauth_client

from collections.abc import AsyncGenerator
from app.models import Base

import pytest
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    create_async_engine,
    AsyncSession
)


@pytest.fixture(scope="session")
def test_database_url() -> str:
    return (
        "postgresql+asyncpg://"
        "test_user:test_password@localhost:5433/llmops_test"
    )


@pytest.fixture
async def db_engine(
    test_database_url: str,
) -> AsyncGenerator[AsyncEngine, None]:
    engine = create_async_engine(test_database_url)

    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
async def db_schema(
    db_engine: AsyncEngine,
) -> AsyncGenerator[None, None]:
    async with db_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield


@pytest.fixture
async def db_session(
    db_engine: AsyncEngine,
    db_schema: None,
) -> AsyncGenerator[AsyncSession, None]:

    async with db_engine.connect() as connection:
        transaction = await connection.begin()

        try:
            async with AsyncSession(
                bind=connection,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session

        finally:
            await transaction.rollback()


@pytest.fixture
def test_app(db_session: AsyncSession) -> FastAPI:
    app = FastAPI()

    include_auth_routers(app)

    async def override_get_async_session() -> AsyncGenerator[
        AsyncSession, None
    ]:
        yield db_session

    app.dependency_overrides[get_async_session] = (
        override_get_async_session
    )

    return app


@pytest.fixture
async def api_client(
    test_app: FastAPI,
) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=test_app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        yield client


@pytest.fixture
def mock_google_oauth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        google_oauth_client,
        "get_access_token",
        AsyncMock(
            return_value={
                "access_token": "mock-access-token",
                "refresh_token": "mock-refresh-token",
                "expires_at": 2000000000,
            }
        ),
    )

    monkeypatch.setattr(
        google_oauth_client,
        "get_id_email",
        AsyncMock(
            return_value=(
                "google-user-123",
                "google-user@example.com",
            )
        ),
    )
