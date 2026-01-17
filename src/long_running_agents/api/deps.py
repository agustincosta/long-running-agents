"""API dependencies."""

from collections.abc import AsyncGenerator

from long_running_agents.db import get_db_session
from long_running_agents.services import ChatService


async def get_chat_service() -> AsyncGenerator[ChatService, None]:
    """Dependency for getting chat service with database session."""
    async for db_session in get_db_session():
        yield ChatService(db_session)
