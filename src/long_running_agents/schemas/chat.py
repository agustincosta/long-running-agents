"""Chat API schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request to send a message to the chat."""

    message: str = Field(..., min_length=1, description="User message")
    conversation_id: str | None = Field(
        None, description="Existing conversation ID to continue"
    )
    user_id: str | None = Field(None, description="Optional user identifier")


class PendingToolCallResponse(BaseModel):
    """Information about a pending tool call."""

    tool_call_id: str
    tool_name: str
    tool_input: dict[str, Any]
    celery_task_id: str | None = None


class ChatResponse(BaseModel):
    """Response from the chat endpoint."""

    conversation_id: str
    message: str | None = Field(None, description="Assistant response if available")
    is_complete: bool = Field(
        description="Whether the response is complete or waiting for tools"
    )
    pending_tool_calls: list[PendingToolCallResponse] = Field(
        default_factory=list,
        description="List of pending tool calls if is_complete is False",
    )


class CallbackRequest(BaseModel):
    """Request from Celery worker with tool result."""

    tool_call_id: str = Field(..., description="ID of the tool call")
    status: str = Field(..., description="Status: completed or failed")
    result: Any = Field(None, description="Tool result if successful")
    error: str | None = Field(None, description="Error message if failed")


class CallbackResponse(BaseModel):
    """Response to callback request."""

    success: bool
    conversation_id: str | None = None
    message: str | None = None


class MessageResponse(BaseModel):
    """A message in conversation history."""

    id: str
    role: str
    content: str
    tool_call_id: str | None = None
    sequence_number: int
    created_at: datetime


class ConversationHistoryResponse(BaseModel):
    """Response containing conversation history."""

    conversation_id: str
    messages: list[MessageResponse]
    has_pending_tools: bool = False
    pending_tool_calls: list[PendingToolCallResponse] = Field(
        default_factory=list,
        description="Details of pending tool calls if has_pending_tools is True",
    )


class ConversationSummary(BaseModel):
    """Summary of a conversation for list views."""

    id: str
    title: str | None = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ConversationListResponse(BaseModel):
    """Response containing list of conversations."""

    conversations: list[ConversationSummary]
    total: int


class ToolsListResponse(BaseModel):
    """Response containing list of available tools."""

    tools: list["ToolDefinition"]


# Import ToolDefinition for the forward reference
from long_running_agents.schemas.tool import ToolDefinition  # noqa: E402

ToolsListResponse.model_rebuild()
