"""Chat service for handling conversations."""

import asyncio
import json
import logging
from typing import TYPE_CHECKING

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from long_running_agents.agent import create_agent_graph
from long_running_agents.config import get_settings
from long_running_agents.db import Repository
from long_running_agents.models import ToolCallStatus
from long_running_agents.schemas import (
    CallbackRequest,
    CallbackResponse,
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    MessageResponse,
    PendingToolCallResponse,
)

if TYPE_CHECKING:
    from langgraph.graph import StateGraph
    from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)
settings = get_settings()

# Timeout for database/agent operations (in seconds)
CHECKPOINTER_TIMEOUT = 30
AGENT_INVOKE_TIMEOUT = 120


class ChatService:
    """Service for managing chat conversations with the agent."""

    def __init__(self, session: AsyncSession):
        """Initialize chat service with database session."""
        self.session = session
        self.repo = Repository(session)

    async def _invoke_agent(
        self,
        conversation_id: str,
        thread_id: str,
        user_message: str,
    ) -> dict:
        """Invoke the agent with timeout protection."""
        logger.debug(
            f"Creating checkpointer for conversation {conversation_id}, "
            f"conn_string: {settings.database_url_psycopg[:50]}..."
        )

        try:
            async with asyncio.timeout(CHECKPOINTER_TIMEOUT):
                checkpointer_cm = AsyncPostgresSaver.from_conn_string(
                    settings.database_url_psycopg
                )
                checkpointer = await checkpointer_cm.__aenter__()
        except TimeoutError as timeout_error:
            logger.error(
                f"Timeout connecting to checkpointer database for conversation {conversation_id}"
            )
            raise RuntimeError(
                "Database connection timeout - unable to connect to checkpointer"
            ) from timeout_error
        except Exception as e:
            logger.exception(f"Failed to create checkpointer: {e}")
            raise RuntimeError(f"Failed to connect to checkpointer database: {e}") from e

        try:
            logger.debug("Setting up checkpointer...")
            async with asyncio.timeout(CHECKPOINTER_TIMEOUT):
                await checkpointer.setup()

            graph: StateGraph = create_agent_graph(checkpointer)
            config = {"configurable": {"thread_id": thread_id}}

            # Get existing state or create new
            state = await graph.aget_state(config)
            messages = list(state.values.get("messages", [])) if state.values else []
            messages.append(HumanMessage(content=user_message))

            logger.debug(f"Invoking agent with {len(messages)} messages...")
            async with asyncio.timeout(AGENT_INVOKE_TIMEOUT):
                return await graph.ainvoke(
                    {
                        "messages": messages,
                        "conversation_id": conversation_id,
                        "pending_tool_calls": [],
                        "waiting_for_tools": False,
                        "should_interrupt": False,
                        "error": None,
                    },
                    config,
                )
        except TimeoutError as timeout_error:
            logger.error(f"Agent invocation timeout for conversation {conversation_id}")
            raise RuntimeError("Agent invocation timeout") from timeout_error
        finally:
            try:
                await checkpointer_cm.__aexit__(None, None, None)
            except Exception as e:
                logger.warning(f"Error closing checkpointer: {e}")

    async def _resume_agent(
        self,
        conversation_id: str,
        thread_id: str,
        tool_message: ToolMessage,
    ) -> dict:
        """Resume the agent after tool completion with timeout protection."""
        logger.debug(f"Resuming agent for conversation {conversation_id}")

        try:
            async with asyncio.timeout(CHECKPOINTER_TIMEOUT):
                checkpointer_cm = AsyncPostgresSaver.from_conn_string(
                    settings.database_url_psycopg
                )
                checkpointer = await checkpointer_cm.__aenter__()
        except TimeoutError as e:
            timeout_error = e
            logger.error(
                f"Timeout connecting to checkpointer database for conversation {conversation_id}"
            )
            raise RuntimeError(
                "Database connection timeout - unable to connect to checkpointer"
            ) from timeout_error
        except Exception as e:
            logger.exception(f"Failed to create checkpointer: {e}")
            raise RuntimeError(f"Failed to connect to checkpointer database: {e}") from e

        try:
            async with asyncio.timeout(CHECKPOINTER_TIMEOUT):
                await checkpointer.setup()

            graph = create_agent_graph(checkpointer)
            config = {"configurable": {"thread_id": thread_id}}

            # Get current state and add tool message
            state = await graph.aget_state(config)
            messages = list(state.values.get("messages", []))
            messages.append(tool_message)

            logger.debug(f"Resuming agent with {len(messages)} messages...")
            async with asyncio.timeout(AGENT_INVOKE_TIMEOUT):
                return await graph.ainvoke(
                    {
                        "messages": messages,
                        "conversation_id": conversation_id,
                        "pending_tool_calls": [],
                        "waiting_for_tools": False,
                        "should_interrupt": False,
                        "error": None,
                    },
                    config,
                )
        except TimeoutError as timeout_error:
            logger.error(f"Agent resume timeout for conversation {conversation_id}")
            raise RuntimeError("Agent resume timeout") from timeout_error
        finally:
            try:
                await checkpointer_cm.__aexit__(None, None, None)
            except Exception as e:
                logger.warning(f"Error closing checkpointer: {e}")

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """
        Process a chat message.

        Creates or continues a conversation, invokes the agent,
        and handles tool calls asynchronously.
        """
        # Get or create conversation
        if request.conversation_id:
            conversation = await self.repo.get_conversation(request.conversation_id)
            if not conversation:
                raise ValueError(f"Conversation {request.conversation_id} not found")
        else:
            conversation = await self.repo.create_conversation(
                user_id=request.user_id,
            )

        # Store user message
        await self.repo.add_message(
            conversation_id=conversation.id,
            role="user",
            content=request.message,
        )

        # Invoke the agent with timeout protection
        result = await self._invoke_agent(
            conversation_id=conversation.id,
            thread_id=conversation.langgraph_thread_id,
            user_message=request.message,
        )

        # Process result
        pending_tool_calls = result.get("pending_tool_calls", [])
        waiting_for_tools = result.get("waiting_for_tools", False)

        # Get the assistant's response
        assistant_message = None
        for msg in reversed(result.get("messages", [])):
            if isinstance(msg, AIMessage):
                if msg.content:
                    assistant_message = msg.content
                break

        # Store assistant message if we have one
        if assistant_message:
            await self.repo.add_message(
                conversation_id=conversation.id,
                role="assistant",
                content=assistant_message,
            )

        # Store pending tool calls in database
        pending_responses = []
        for tc in pending_tool_calls:
            await self.repo.create_tool_call(
                conversation_id=conversation.id,
                tool_name=tc["tool_name"],
                tool_input=tc["tool_input"],
                openai_tool_call_id=tc["tool_call_id"],
                celery_task_id=tc.get("celery_task_id"),
            )
            pending_responses.append(
                PendingToolCallResponse(
                    tool_call_id=tc["tool_call_id"],
                    tool_name=tc["tool_name"],
                    tool_input=tc["tool_input"],
                    celery_task_id=tc.get("celery_task_id"),
                )
            )

        await self.session.commit()

        return ChatResponse(
            conversation_id=conversation.id,
            message=assistant_message,
            is_complete=not waiting_for_tools,
            pending_tool_calls=pending_responses,
        )

    async def handle_callback(self, request: CallbackRequest) -> CallbackResponse:
        """
        Handle a callback from the Celery worker with tool results.

        Resumes the agent conversation with the tool result.
        """
        # Find the tool call by OpenAI tool_call_id
        tool_call = await self.repo.get_tool_call_by_openai_id(request.tool_call_id)
        if not tool_call:
            logger.warning(f"Tool call {request.tool_call_id} not found")
            return CallbackResponse(
                success=False,
                message=f"Tool call {request.tool_call_id} not found",
            )

        # Update tool call status using the database UUID
        status = (
            ToolCallStatus.COMPLETED
            if request.status == "completed"
            else ToolCallStatus.FAILED
        )
        await self.repo.update_tool_call_status(
            tool_call_id=tool_call.id,
            status=status,
            error_message=request.error,
            tool_output={"result": request.result} if request.result else None,
        )

        # Get conversation
        conversation = await self.repo.get_conversation(tool_call.conversation_id)
        if not conversation:
            return CallbackResponse(
                success=False,
                message="Conversation not found",
            )

        # Check if there are other pending tool calls
        pending = await self.repo.get_pending_tool_calls(conversation.id)
        pending = [p for p in pending if p.id != tool_call.id]

        if pending:
            # Still waiting for other tools
            await self.session.commit()
            return CallbackResponse(
                success=True,
                conversation_id=conversation.id,
                message="Tool result recorded, waiting for other tools",
            )

        # All tools complete, resume agent
        tool_result = (
            json.dumps(request.result)
            if request.result
            else json.dumps({"error": request.error})
        )

        # Create tool message
        tool_message = ToolMessage(
            content=tool_result,
            tool_call_id=request.tool_call_id,
        )

        # Store tool result message (use database UUID, not OpenAI tool_call_id)
        await self.repo.add_message(
            conversation_id=conversation.id,
            role="tool",
            content=tool_result,
            tool_call_id=tool_call.id,
        )

        # Resume agent with timeout protection
        result = await self._resume_agent(
            conversation_id=conversation.id,
            thread_id=conversation.langgraph_thread_id,
            tool_message=tool_message,
        )

        # Get final response
        assistant_message = None
        for msg in reversed(result.get("messages", [])):
            if isinstance(msg, AIMessage) and msg.content:
                assistant_message = msg.content
                break

        if assistant_message:
            await self.repo.add_message(
                conversation_id=conversation.id,
                role="assistant",
                content=assistant_message,
            )

        await self.session.commit()

        return CallbackResponse(
            success=True,
            conversation_id=conversation.id,
            message=assistant_message,
        )

    async def get_history(
        self, conversation_id: str
    ) -> ConversationHistoryResponse:
        """Get conversation history."""
        conversation = await self.repo.get_conversation(conversation_id)
        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")

        messages = await self.repo.get_messages(conversation_id)
        pending = await self.repo.get_pending_tool_calls(conversation_id)

        # Convert pending tool calls to response format
        pending_responses = [
            PendingToolCallResponse(
                tool_call_id=tc.openai_tool_call_id or str(tc.id),
                tool_name=tc.tool_name,
                tool_input=tc.tool_input,
                celery_task_id=tc.celery_task_id,
            )
            for tc in pending
        ]

        return ConversationHistoryResponse(
            conversation_id=conversation_id,
            messages=[
                MessageResponse(
                    id=msg.id,
                    role=msg.role,
                    content=msg.content,
                    tool_call_id=msg.tool_call_id,
                    sequence_number=msg.sequence_number,
                    created_at=msg.created_at,
                )
                for msg in messages
            ],
            has_pending_tools=len(pending) > 0,
            pending_tool_calls=pending_responses,
        )
