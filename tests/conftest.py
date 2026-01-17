"""Pytest configuration and fixtures."""

import asyncio
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import JSON, StaticPool, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from long_running_agents.config import Settings
from long_running_agents.db import get_db_session
from long_running_agents.main import app
from long_running_agents.models import Base

# Test database URL (SQLite for testing)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


# Patch JSONB to JSON for SQLite compatibility
@event.listens_for(Base.metadata, "before_create")
def _set_sqlite_jsonb_to_json(target, connection, **kw):
    """Convert JSONB columns to JSON for SQLite compatibility."""
    if connection.dialect.name == "sqlite":
        for table in target.tables.values():
            for column in table.columns:
                if isinstance(column.type, JSONB):
                    column.type = JSON()


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_settings() -> Settings:
    """Get test settings."""
    return Settings(
        app_env="test",
        debug=True,
        database_url=TEST_DATABASE_URL,
        openai_api_key="test-key",
    )


@pytest.fixture
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture
async def test_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def test_client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test HTTP client with database session override."""

    async def override_get_db():
        yield test_session

    app.dependency_overrides[get_db_session] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def mock_openai():
    """Mock OpenAI client for testing."""
    with patch("langchain_openai.ChatOpenAI") as mock:
        mock_llm = MagicMock()
        mock_llm.ainvoke = AsyncMock(
            return_value=MagicMock(
                content="This is a test response.",
                tool_calls=[],
            )
        )
        mock_llm.bind_tools = MagicMock(return_value=mock_llm)
        mock.return_value = mock_llm
        yield mock


@pytest.fixture
def mock_mcp_client():
    """Mock MCP client for testing."""
    with patch("long_running_agents.agent.nodes.MCPClient") as mock:
        mock_instance = MagicMock()
        mock_instance.list_tools = AsyncMock(
            return_value=[
                {
                    "name": "weather",
                    "description": "Get weather",
                    "inputSchema": {"type": "object"},
                }
            ]
        )
        mock_instance.get_tools_as_openai_format = MagicMock(
            return_value=[
                {
                    "type": "function",
                    "function": {
                        "name": "weather",
                        "description": "Get weather",
                        "parameters": {"type": "object"},
                    },
                }
            ]
        )
        mock.return_value = mock_instance
        yield mock_instance
