from uuid import uuid4

from sqlalchemy import text, inspect, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.models import User


async def test_database_connection(
    db_engine: AsyncEngine,
) -> None:
    async with db_engine.connect() as connection:
        result = await connection.execute(
            text("SELECT current_database()")
        )

        assert result.scalar_one() == "llmops_test"


async def test_database_schema(
    db_engine: AsyncEngine,
    db_schema: None,
) -> None:
    # Arrange
    expected_tables = {
        "user",
        "oauth_accounts",
        "chat_sessions",
        "chat_messages",
    }

    # Act
    async with db_engine.connect() as connection:
        tables = await connection.run_sync(
            lambda conn: inspect(conn).get_table_names()
        )

    # Assert
    assert expected_tables.issubset(set(tables))


async def test_database_session_isolation(
    db_session: AsyncSession,
    db_engine: AsyncEngine,
) -> None:
    # Arrange
    user = User(
        id=uuid4(),
        email=f"{uuid4()}@example.com",
        hashed_password="test_password_hash",
        is_active=True,
        is_verified=False,
        is_superuser=False,
    )

    # Act
    db_session.add(user)
    await db_session.commit()

    # Assert - user exists inside the test session
    result = await db_session.execute(
        select(User).where(User.id == user.id)
    )

    assert result.scalar_one_or_none() is not None

    # Assert - user is not visible to an independent connection
    async with db_engine.connect() as connection:
        result = await connection.execute(
            select(User.id).where(User.id == user.id)
        )

        assert result.scalar_one_or_none() is None
