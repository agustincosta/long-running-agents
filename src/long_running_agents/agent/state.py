"""Agent state definition."""

from typing import Annotated, Any

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class PendingToolCall(TypedDict):
    """A pending tool call waiting for async execution."""

    tool_call_id: str
    tool_name: str
    tool_input: dict[str, Any]
    celery_task_id: str | None


class AgentState(TypedDict):
    """State maintained by the agent graph."""

    # Conversation messages with reducer for proper merging
    messages: Annotated[list[AnyMessage], add_messages]

    # Conversation ID for database lookups
    conversation_id: str

    # Pending tool calls that are being executed asynchronously
    pending_tool_calls: list[PendingToolCall]

    # Whether the agent is waiting for tool results
    waiting_for_tools: bool

    # Flag to indicate if we should stop for async tool execution
    should_interrupt: bool

    # Error state
    error: str | None
