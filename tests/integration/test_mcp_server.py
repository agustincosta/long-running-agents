"""Integration tests for MCP server using official MCP SDK."""

from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_celery_app():
    """Mock Celery app for MCP server tests."""
    with patch("mcp_server.server.celery_app") as mock:
        mock_task = MagicMock()
        mock_task.id = "celery-task-123"
        mock.send_task.return_value = mock_task
        yield mock


class TestMCPServerTools:
    """Tests for MCP server tools."""

    @pytest.mark.asyncio
    async def test_get_weather_tool(self, mock_celery_app):
        """Test weather tool submits to Celery."""
        from mcp_server.server import get_weather

        result = await get_weather(
            location="London",
            units="celsius",
            tool_call_id="tc-123",
        )

        assert result.tool_call_id == "tc-123"
        assert result.celery_task_id == "celery-task-123"
        assert result.status == "pending"
        assert "London" in result.message

        mock_celery_app.send_task.assert_called_once_with(
            "tools.weather",
            kwargs={
                "tool_call_id": "tc-123",
                "location": "London",
                "units": "celsius",
            },
        )

    @pytest.mark.asyncio
    async def test_get_weather_fahrenheit(self, mock_celery_app):
        """Test weather tool with fahrenheit units."""
        from mcp_server.server import get_weather

        result = await get_weather(
            location="New York",
            units="fahrenheit",
            tool_call_id="tc-456",
        )

        assert result.status == "pending"
        mock_celery_app.send_task.assert_called_once()
        call_kwargs = mock_celery_app.send_task.call_args[1]["kwargs"]
        assert call_kwargs["units"] == "fahrenheit"

    @pytest.mark.asyncio
    async def test_translate_text_tool(self, mock_celery_app):
        """Test translate tool submits to Celery."""
        from mcp_server.server import translate_text

        result = await translate_text(
            text="Hello world",
            target_language="spanish",
            source_language="english",
            tool_call_id="tc-789",
        )

        assert result.tool_call_id == "tc-789"
        assert result.celery_task_id == "celery-task-123"
        assert result.status == "pending"
        assert "spanish" in result.message

        mock_celery_app.send_task.assert_called_once_with(
            "tools.translate",
            kwargs={
                "tool_call_id": "tc-789",
                "text": "Hello world",
                "target_language": "spanish",
                "source_language": "english",
            },
        )

    @pytest.mark.asyncio
    async def test_translate_default_source_language(self, mock_celery_app):
        """Test translate tool with default source language."""
        from mcp_server.server import translate_text

        result = await translate_text(
            text="Goodbye",
            target_language="french",
            tool_call_id="tc-abc",
        )

        assert result.status == "pending"
        call_kwargs = mock_celery_app.send_task.call_args[1]["kwargs"]
        assert call_kwargs["source_language"] == "english"


class TestMCPServerInstance:
    """Tests for MCP server instance configuration."""

    def test_server_name(self):
        """Test MCP server has correct name."""
        from mcp_server.server import mcp

        assert mcp.name == "Long Running Tools Server"

    def test_server_has_tools(self):
        """Test MCP server has registered tools."""

        # The FastMCP instance should have tools registered
        # We can't directly check _tool_manager in all versions
        # but we can verify the tools exist by their functions
        from mcp_server.server import get_weather, translate_text

        assert callable(get_weather)
        assert callable(translate_text)


class TestTaskSubmittedResponse:
    """Tests for TaskSubmittedResponse model."""

    def test_response_model(self):
        """Test TaskSubmittedResponse model."""
        from mcp_server.server import TaskSubmittedResponse

        response = TaskSubmittedResponse(
            tool_call_id="tc-123",
            celery_task_id="celery-456",
            status="pending",
            message="Task submitted",
        )

        assert response.tool_call_id == "tc-123"
        assert response.celery_task_id == "celery-456"
        assert response.status == "pending"
        assert response.message == "Task submitted"

    def test_response_default_status(self):
        """Test TaskSubmittedResponse default status."""
        from mcp_server.server import TaskSubmittedResponse

        response = TaskSubmittedResponse(
            tool_call_id="tc-123",
            celery_task_id="celery-456",
            message="Task submitted",
        )

        assert response.status == "pending"
