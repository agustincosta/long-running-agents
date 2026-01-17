"""Generic repository pattern for database operations."""

from datetime import UTC
from typing import Any
from uuid import uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from long_running_agents.models import Conversation, Message, ToolCall, ToolCallStatus


class Repository:
    """Repository for database operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # Conversation operations
    async def create_conversation(
        self,
        langgraph_thread_id: str | None = None,
        user_id: str | None = None,
        title: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Conversation:
        """Create a new conversation."""
        conversation = Conversation(
            langgraph_thread_id=langgraph_thread_id or str(uuid4()),
            user_id=user_id,
            title=title,
            metadata_=metadata or {},
        )
        self.session.add(conversation)
        await self.session.flush()
        return conversation

    async def get_conversation(self, conversation_id: str) -> Conversation | None:
        """Get a conversation by ID."""
        result = await self.session.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        return result.scalar_one_or_none()

    async def get_conversation_by_thread_id(
        self, thread_id: str
    ) -> Conversation | None:
        """Get a conversation by LangGraph thread ID."""
        result = await self.session.execute(
            select(Conversation).where(Conversation.langgraph_thread_id == thread_id)
        )
        return result.scalar_one_or_none()

    async def list_conversations(
        self,
        user_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[tuple[Conversation, int]], int]:
        """
        List conversations with pagination and message counts.

        Returns a tuple of (conversations with message counts, total count).
        """
        # Base query for conversations
        base_query = select(Conversation)
        if user_id:
            base_query = base_query.where(Conversation.user_id == user_id)

        # Get total count
        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        # Get conversations with message counts using a subquery
        message_count_subquery = (
            select(
                Message.conversation_id,
                func.count(Message.id).label("message_count"),
            )
            .group_by(Message.conversation_id)
            .subquery()
        )

        query = (
            select(Conversation, func.coalesce(message_count_subquery.c.message_count, 0))
            .outerjoin(
                message_count_subquery,
                Conversation.id == message_count_subquery.c.conversation_id,
            )
            .order_by(Conversation.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )

        if user_id:
            query = query.where(Conversation.user_id == user_id)

        result = await self.session.execute(query)
        conversations_with_counts = [(row[0], row[1]) for row in result.all()]

        return conversations_with_counts, total

    async def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and all related records."""
        conversation = await self.get_conversation(conversation_id)
        if not conversation:
            return False

        await self.session.delete(conversation)
        await self.session.flush()
        return True

    # Message operations
    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        tool_call_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Message:
        """Add a message to a conversation."""
        # Get the next sequence number
        result = await self.session.execute(
            select(Message.sequence_number)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sequence_number.desc())
            .limit(1)
        )
        last_seq = result.scalar_one_or_none()
        next_seq = (last_seq or 0) + 1

        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            tool_call_id=tool_call_id,
            sequence_number=next_seq,
            metadata_=metadata or {},
        )
        self.session.add(message)
        await self.session.flush()
        return message

    async def get_messages(
        self, conversation_id: str, limit: int | None = None
    ) -> list[Message]:
        """Get messages for a conversation."""
        query = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sequence_number)
        )
        if limit:
            query = query.limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    # ToolCall operations
    async def create_tool_call(
        self,
        conversation_id: str,
        tool_name: str,
        tool_input: dict[str, Any],
        openai_tool_call_id: str | None = None,
        checkpoint_id: str | None = None,
        celery_task_id: str | None = None,
    ) -> ToolCall:
        """Create a new tool call record."""
        tool_call = ToolCall(
            conversation_id=conversation_id,
            tool_name=tool_name,
            tool_input=tool_input,
            openai_tool_call_id=openai_tool_call_id,
            checkpoint_id=checkpoint_id,
            celery_task_id=celery_task_id,
            status=ToolCallStatus.PENDING,
        )
        self.session.add(tool_call)
        await self.session.flush()
        return tool_call

    async def get_tool_call(self, tool_call_id: str) -> ToolCall | None:
        """Get a tool call by UUID ID."""
        result = await self.session.execute(
            select(ToolCall).where(ToolCall.id == tool_call_id)
        )
        return result.scalar_one_or_none()

    async def get_tool_call_by_openai_id(
        self, openai_tool_call_id: str
    ) -> ToolCall | None:
        """Get a tool call by OpenAI tool call ID."""
        result = await self.session.execute(
            select(ToolCall).where(ToolCall.openai_tool_call_id == openai_tool_call_id)
        )
        return result.scalar_one_or_none()

    async def get_tool_call_by_celery_id(
        self, celery_task_id: str
    ) -> ToolCall | None:
        """Get a tool call by Celery task ID."""
        result = await self.session.execute(
            select(ToolCall).where(ToolCall.celery_task_id == celery_task_id)
        )
        return result.scalar_one_or_none()

    async def update_tool_call_status(
        self,
        tool_call_id: str,
        status: ToolCallStatus,
        error_message: str | None = None,
        tool_output: dict[str, Any] | None = None,
    ) -> ToolCall | None:
        """Update the status of a tool call."""
        tool_call = await self.get_tool_call(tool_call_id)
        if tool_call:
            tool_call.status = status
            if error_message:
                tool_call.error_message = error_message
            if tool_output:
                tool_call.tool_output = tool_output
            if status == ToolCallStatus.RUNNING:
                from datetime import datetime
                tool_call.started_at = datetime.now(UTC)
            elif status in (ToolCallStatus.COMPLETED, ToolCallStatus.FAILED):
                from datetime import datetime
                tool_call.completed_at = datetime.now(UTC)
            await self.session.flush()
        return tool_call

    async def get_pending_tool_calls(
        self, conversation_id: str
    ) -> list[ToolCall]:
        """Get pending tool calls for a conversation."""
        result = await self.session.execute(
            select(ToolCall)
            .where(ToolCall.conversation_id == conversation_id)
            .where(
                ToolCall.status.in_([ToolCallStatus.PENDING, ToolCallStatus.RUNNING])
            )
        )
        return list(result.scalars().all())
