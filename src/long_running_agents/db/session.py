"""Database session management with lifecycle-based singleton pattern."""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from long_running_agents.models import Base

if TYPE_CHECKING:
    from long_running_agents.config.settings import Settings


class DatabaseSessionManager:
    """Manages database engine and session factory lifecycle.

    This class ensures that the engine and session factory are created once
    during application startup and disposed properly during shutdown.
    """

    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    def init(self, settings: "Settings") -> None:
        """Initialize the database engine and session factory.

        Should be called once during application startup via FastAPI lifespan.
        """
        if self._engine is not None:
            raise RuntimeError("DatabaseSessionManager is already initialized")

        self._engine = create_async_engine(
            settings.database_url,
            echo=settings.debug,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )

        self._session_factory = async_sessionmaker(
            self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

    async def close(self) -> None:
        """Dispose the database engine and clean up connections.

        Should be called during application shutdown via FastAPI lifespan.
        """
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None

    @property
    def engine(self) -> AsyncEngine:
        """Get the database engine."""
        if self._engine is None:
            raise RuntimeError(
                "DatabaseSessionManager is not initialized. "
                "Ensure the application lifespan has started."
            )
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Get the session factory singleton."""
        if self._session_factory is None:
            raise RuntimeError(
                "DatabaseSessionManager is not initialized. "
                "Ensure the application lifespan has started."
            )
        return self._session_factory


# Singleton instance
_db_manager = DatabaseSessionManager()


def get_db_manager() -> DatabaseSessionManager:
    """Get the database session manager singleton."""
    return _db_manager


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Get the session factory singleton."""
    return _db_manager.session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting async database sessions."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Initialize database tables."""
    engine = _db_manager.engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
