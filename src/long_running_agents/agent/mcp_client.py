"""MCP Client using the official MCP SDK."""

import json
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import TextContent

from long_running_agents.config import get_settings

logger = logging.getLogger(__name__)


class MCPClient:
    """Client for interacting with the MCP server using the official SDK."""

    def __init__(self, base_url: str | None = None):
        """Initialize the MCP client."""
        settings = get_settings()
        self.base_url = base_url or settings.mcp_server_url
        self._tools_cache: list[dict[str, Any]] | None = None

    @asynccontextmanager
    async def _get_session(self) -> AsyncGenerator[ClientSession, None]:
        """Create a client session connected to the MCP server."""
        url = f"{self.base_url}/mcp"
        # Nested context managers required: ClientSession depends on streamable_http_client output
        async with streamable_http_client(url) as (read_stream, write_stream, _):  # noqa: SIM117
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                yield session

    async def list_tools(self) -> list[dict[str, Any]]:
        """Get list of available tools from MCP server."""
        if self._tools_cache is not None:
            return self._tools_cache

        async with self._get_session() as session:
            result = await session.list_tools()
            self._tools_cache = [
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "inputSchema": tool.inputSchema if hasattr(tool, 'inputSchema') else {},
                }
                for tool in result.tools
            ]
            return self._tools_cache

    async def call_tool(
        self,
        tool_name: str,
        tool_input: dict[str, Any],
        tool_call_id: str,
    ) -> dict[str, Any]:
        """
        Call a tool on the MCP server.

        Returns the tool result or pending status for async tools.
        """
        # Add tool_call_id to the arguments for tracking
        arguments = {
            **tool_input,
            "tool_call_id": tool_call_id,
        }

        async with self._get_session() as session:
            result = await session.call_tool(tool_name, arguments=arguments)

            # Parse the result content
            response: dict[str, Any] = {
                "tool_call_id": tool_call_id,
                "is_error": result.isError if hasattr(result, 'isError') else False,
            }

            # Extract content from the result
            for content in result.content:
                if isinstance(content, TextContent):
                    # Try to parse as JSON if it looks like JSON
                    try:
                        response["result"] = json.loads(content.text)
                    except json.JSONDecodeError:
                        response["result"] = content.text
                elif hasattr(content, 'text'):
                    response["result"] = content.text

            # Check if this is a pending async task
            if isinstance(response.get("result"), dict):
                result_data = response["result"]
                if result_data.get("status") == "pending":
                    response["celery_task_id"] = result_data.get("celery_task_id")
                    response["status"] = "pending"

            return response

    def get_tools_as_openai_format(
        self, tools: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Convert MCP tools to OpenAI function calling format."""
        openai_tools = []
        for tool in tools:
            # Get the input schema, filtering out the tool_call_id parameter
            # since that's added internally by our client
            input_schema = tool.get("inputSchema", {"type": "object", "properties": {}})
            if isinstance(input_schema, dict):
                properties = input_schema.get("properties", {})
                # Remove tool_call_id from visible parameters if present
                if "tool_call_id" in properties:
                    properties = {k: v for k, v in properties.items() if k != "tool_call_id"}
                    input_schema = {**input_schema, "properties": properties}
                    if "required" in input_schema and "tool_call_id" in input_schema["required"]:
                        input_schema["required"] = [
                            r for r in input_schema["required"] if r != "tool_call_id"
                        ]

            openai_tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool.get("description", ""),
                        "parameters": input_schema,
                    },
                }
            )
        return openai_tools
