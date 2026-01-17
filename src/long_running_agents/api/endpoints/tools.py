"""Tools API endpoints."""

import logging

from fastapi import APIRouter, HTTPException

from long_running_agents.agent.mcp_client import MCPClient
from long_running_agents.schemas import ToolDefinition, ToolsListResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("", response_model=ToolsListResponse)
async def list_tools() -> ToolsListResponse:
    """
    List all available MCP tools.

    Returns tool definitions including name, description, and input schema.
    """
    try:
        mcp_client = MCPClient()
        tools = await mcp_client.list_tools()

        tool_definitions = [
            ToolDefinition(
                name=tool["name"],
                description=tool.get("description", ""),
                input_schema=tool.get("inputSchema", {}),
            )
            for tool in tools
        ]

        return ToolsListResponse(tools=tool_definitions)
    except Exception as e:
        logger.exception("Error listing tools")
        raise HTTPException(status_code=500, detail=str(e)) from e
