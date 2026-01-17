"""Integration tests for chat endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient
from langchain_core.messages import AIMessage


@pytest.mark.asyncio
class TestChatEndpoint:
    """Tests for /api/v1/chat endpoint."""

    async def test_health_check(self, test_client: AsyncClient):
        """Test health check endpoint."""
        response = await test_client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    async def test_chat_new_conversation(
        self, test_client: AsyncClient, mock_openai, mock_mcp_client
    ):
        """Test starting a new conversation."""
        # Mock the LangGraph and checkpointer
        with patch(
            "long_running_agents.services.chat_service.AsyncPostgresSaver"
        ) as mock_saver:
            mock_checkpointer = MagicMock()
            mock_checkpointer.__aenter__ = AsyncMock(return_value=mock_checkpointer)
            mock_checkpointer.__aexit__ = AsyncMock(return_value=None)
            mock_checkpointer.setup = AsyncMock()
            mock_saver.from_conn_string.return_value = mock_checkpointer

            with patch(
                "long_running_agents.services.chat_service.create_agent_graph"
            ) as mock_graph:
                mock_compiled = MagicMock()
                mock_compiled.aget_state = AsyncMock(
                    return_value=MagicMock(values={})
                )
                mock_compiled.ainvoke = AsyncMock(
                    return_value={
                        "messages": [AIMessage(content="Hello! How can I help?")],
                        "pending_tool_calls": [],
                        "waiting_for_tools": False,
                    }
                )
                mock_graph.return_value = mock_compiled

                response = await test_client.post(
                    "/api/v1/chat",
                    json={"message": "Hello!"},
                )

                assert response.status_code == 200
                data = response.json()
                assert "conversation_id" in data
                assert data["is_complete"] is True
                assert data["message"] == "Hello! How can I help?"

    async def test_chat_missing_message(self, test_client: AsyncClient):
        """Test chat with missing message."""
        response = await test_client.post(
            "/api/v1/chat",
            json={},
        )
        assert response.status_code == 422  # Validation error

    async def test_chat_empty_message(self, test_client: AsyncClient):
        """Test chat with empty message."""
        response = await test_client.post(
            "/api/v1/chat",
            json={"message": ""},
        )
        assert response.status_code == 422


@pytest.mark.asyncio
class TestCallbackEndpoint:
    """Tests for /api/v1/chat/callback endpoint."""

    async def test_callback_tool_not_found(self, test_client: AsyncClient):
        """Test callback with nonexistent tool call."""
        response = await test_client.post(
            "/api/v1/chat/callback",
            json={
                "tool_call_id": "nonexistent-id",
                "status": "completed",
                "result": {"data": "test"},
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
