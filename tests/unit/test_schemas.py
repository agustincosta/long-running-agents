"""Tests for Pydantic schemas."""

import pytest
from pydantic import ValidationError

from long_running_agents.schemas import (
    CallbackRequest,
    ChatRequest,
    ChatResponse,
    PendingToolCallResponse,
)


class TestChatRequest:
    """Tests for ChatRequest schema."""

    def test_valid_request(self):
        """Test valid chat request."""
        request = ChatRequest(message="Hello, how are you?")
        assert request.message == "Hello, how are you?"
        assert request.conversation_id is None
        assert request.user_id is None

    def test_with_conversation_id(self):
        """Test chat request with conversation ID."""
        request = ChatRequest(
            message="Continue conversation",
            conversation_id="test-conv-id",
            user_id="user-123",
        )
        assert request.message == "Continue conversation"
        assert request.conversation_id == "test-conv-id"
        assert request.user_id == "user-123"

    def test_empty_message_fails(self):
        """Test that empty message fails validation."""
        with pytest.raises(ValidationError):
            ChatRequest(message="")


class TestChatResponse:
    """Tests for ChatResponse schema."""

    def test_complete_response(self):
        """Test complete chat response."""
        response = ChatResponse(
            conversation_id="conv-123",
            message="Hello! How can I help?",
            is_complete=True,
            pending_tool_calls=[],
        )
        assert response.conversation_id == "conv-123"
        assert response.message == "Hello! How can I help?"
        assert response.is_complete is True
        assert response.pending_tool_calls == []

    def test_response_with_pending_tools(self):
        """Test response with pending tool calls."""
        pending = PendingToolCallResponse(
            tool_call_id="tc-1",
            tool_name="weather",
            tool_input={"location": "London"},
            celery_task_id="celery-123",
        )
        response = ChatResponse(
            conversation_id="conv-123",
            message=None,
            is_complete=False,
            pending_tool_calls=[pending],
        )
        assert response.is_complete is False
        assert len(response.pending_tool_calls) == 1
        assert response.pending_tool_calls[0].tool_name == "weather"


class TestCallbackRequest:
    """Tests for CallbackRequest schema."""

    def test_successful_callback(self):
        """Test successful callback request."""
        request = CallbackRequest(
            tool_call_id="tc-123",
            status="completed",
            result={"temperature": "20°C"},
        )
        assert request.tool_call_id == "tc-123"
        assert request.status == "completed"
        assert request.result == {"temperature": "20°C"}
        assert request.error is None

    def test_failed_callback(self):
        """Test failed callback request."""
        request = CallbackRequest(
            tool_call_id="tc-123",
            status="failed",
            error="Connection timeout",
        )
        assert request.status == "failed"
        assert request.error == "Connection timeout"
        assert request.result is None
