"""Tests for services."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from long_running_agents.db import Repository
from long_running_agents.models import ToolCallStatus


@pytest.mark.asyncio
class TestRepository:
    """Tests for Repository."""

    async def test_create_conversation(self, test_session: AsyncSession):
        """Test creating a conversation."""
        repo = Repository(test_session)
        conversation = await repo.create_conversation(
            user_id="user-123",
            title="Test Conversation",
        )

        assert conversation.id is not None
        assert conversation.user_id == "user-123"
        assert conversation.title == "Test Conversation"
        assert conversation.langgraph_thread_id is not None

    async def test_get_conversation(self, test_session: AsyncSession):
        """Test getting a conversation by ID."""
        repo = Repository(test_session)
        created = await repo.create_conversation(user_id="user-123")

        fetched = await repo.get_conversation(created.id)

        assert fetched is not None
        assert fetched.id == created.id
        assert fetched.user_id == "user-123"

    async def test_get_nonexistent_conversation(self, test_session: AsyncSession):
        """Test getting a nonexistent conversation."""
        repo = Repository(test_session)
        result = await repo.get_conversation("nonexistent-id")
        assert result is None

    async def test_add_message(self, test_session: AsyncSession):
        """Test adding a message to a conversation."""
        repo = Repository(test_session)
        conversation = await repo.create_conversation()

        message = await repo.add_message(
            conversation_id=conversation.id,
            role="user",
            content="Hello, world!",
        )

        assert message.id is not None
        assert message.role == "user"
        assert message.content == "Hello, world!"
        assert message.sequence_number == 1

    async def test_message_sequence_numbers(self, test_session: AsyncSession):
        """Test that message sequence numbers increment correctly."""
        repo = Repository(test_session)
        conversation = await repo.create_conversation()

        msg1 = await repo.add_message(
            conversation_id=conversation.id,
            role="user",
            content="First message",
        )
        msg2 = await repo.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content="Second message",
        )

        assert msg1.sequence_number == 1
        assert msg2.sequence_number == 2

    async def test_get_messages(self, test_session: AsyncSession):
        """Test getting messages for a conversation."""
        repo = Repository(test_session)
        conversation = await repo.create_conversation()

        await repo.add_message(
            conversation_id=conversation.id,
            role="user",
            content="Message 1",
        )
        await repo.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content="Message 2",
        )

        messages = await repo.get_messages(conversation.id)

        assert len(messages) == 2
        assert messages[0].content == "Message 1"
        assert messages[1].content == "Message 2"

    async def test_create_tool_call(self, test_session: AsyncSession):
        """Test creating a tool call."""
        repo = Repository(test_session)
        conversation = await repo.create_conversation()

        tool_call = await repo.create_tool_call(
            conversation_id=conversation.id,
            tool_name="weather",
            tool_input={"location": "London"},
            celery_task_id="celery-123",
        )

        assert tool_call.id is not None
        assert tool_call.tool_name == "weather"
        assert tool_call.tool_input == {"location": "London"}
        assert tool_call.status == ToolCallStatus.PENDING

    async def test_update_tool_call_status(self, test_session: AsyncSession):
        """Test updating tool call status."""
        repo = Repository(test_session)
        conversation = await repo.create_conversation()

        tool_call = await repo.create_tool_call(
            conversation_id=conversation.id,
            tool_name="weather",
            tool_input={"location": "London"},
        )

        updated = await repo.update_tool_call_status(
            tool_call_id=tool_call.id,
            status=ToolCallStatus.COMPLETED,
            tool_output={"temperature": "20°C"},
        )

        assert updated.status == ToolCallStatus.COMPLETED
        assert updated.tool_output == {"temperature": "20°C"}
        assert updated.completed_at is not None

    async def test_get_pending_tool_calls(self, test_session: AsyncSession):
        """Test getting pending tool calls."""
        repo = Repository(test_session)
        conversation = await repo.create_conversation()

        # Create pending tool call
        await repo.create_tool_call(
            conversation_id=conversation.id,
            tool_name="weather",
            tool_input={"location": "London"},
        )

        # Create completed tool call
        completed_tc = await repo.create_tool_call(
            conversation_id=conversation.id,
            tool_name="translate",
            tool_input={"text": "Hello"},
        )
        await repo.update_tool_call_status(
            tool_call_id=completed_tc.id,
            status=ToolCallStatus.COMPLETED,
        )

        pending = await repo.get_pending_tool_calls(conversation.id)

        assert len(pending) == 1
        assert pending[0].tool_name == "weather"
