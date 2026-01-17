"""Agent graph nodes."""

import json
import logging
from typing import Any
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage
from langchain_openai import ChatOpenAI

from long_running_agents.config import get_settings

from .mcp_client import MCPClient
from .state import AgentState, PendingToolCall

logger = logging.getLogger(__name__)
settings = get_settings()


async def agent_node(state: AgentState) -> dict[str, Any]:
    """
    Main agent node that invokes the LLM.

    Returns updated state with the LLM response.
    """
    mcp_client = MCPClient()

    # Get available tools
    tools = await mcp_client.list_tools()
    openai_tools = mcp_client.get_tools_as_openai_format(tools)

    # Create LLM with tools
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
    )

    if openai_tools:
        llm = llm.bind_tools(openai_tools)

    # Invoke LLM
    response = await llm.ainvoke(state["messages"])

    return {
        "messages": [response],
        "should_interrupt": False,
        "error": None,
    }


async def tool_router_node(state: AgentState) -> dict[str, Any]:
    """
    Routes tool calls to the MCP server for async execution.

    This node submits tool calls to Celery via MCP and sets up
    the state for interruption while waiting for results.
    """
    mcp_client = MCPClient()
    last_message = state["messages"][-1]

    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {
            "pending_tool_calls": [],
            "waiting_for_tools": False,
            "should_interrupt": False,
        }

    pending_calls: list[PendingToolCall] = []

    for tool_call in last_message.tool_calls:
        tool_call_id = tool_call.get("id") or str(uuid4())
        tool_name = tool_call["name"]
        tool_input = tool_call["args"]

        logger.info(f"Submitting tool call: {tool_name} with input: {tool_input}")

        try:
            # Submit to MCP server (which submits to Celery)
            result = await mcp_client.call_tool(
                tool_name=tool_name,
                tool_input=tool_input,
                tool_call_id=tool_call_id,
            )

            pending_calls.append(
                PendingToolCall(
                    tool_call_id=tool_call_id,
                    tool_name=tool_name,
                    tool_input=tool_input,
                    celery_task_id=result.get("celery_task_id"),
                )
            )
        except Exception as e:
            logger.error(f"Failed to submit tool call {tool_name}: {e}")
            # Return error as tool message
            return {
                "messages": [
                    ToolMessage(
                        content=json.dumps({"error": str(e)}),
                        tool_call_id=tool_call_id,
                    )
                ],
                "pending_tool_calls": [],
                "waiting_for_tools": False,
                "should_interrupt": False,
                "error": str(e),
            }

    return {
        "pending_tool_calls": pending_calls,
        "waiting_for_tools": True,
        "should_interrupt": True,  # Signal to interrupt and wait for callbacks
    }


def should_continue(state: AgentState) -> str:
    """
    Determine the next node based on current state.

    Returns:
        - "tools": if the last message has tool calls
        - "end": if no more processing needed
    """
    last_message = state["messages"][-1]

    # If we're waiting for tools or should interrupt, end this run
    if state.get("waiting_for_tools") or state.get("should_interrupt"):
        return "end"

    # If the last message has tool calls, route to tool handler
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"

    return "end"
