"""Tool-related schemas."""

from typing import Any

from pydantic import BaseModel


class ToolInput(BaseModel):
    """Input for a tool call."""

    tool_name: str
    tool_input: dict[str, Any]


class ToolDefinition(BaseModel):
    """Definition of a tool."""

    name: str
    description: str
    input_schema: dict[str, Any]
