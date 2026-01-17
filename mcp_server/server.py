"""MCP Server using the official MCP SDK."""

import logging

from celery import Celery
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

from .config import get_mcp_settings

logger = logging.getLogger(__name__)
settings = get_mcp_settings()

# Create Celery app for submitting tasks
celery_app = Celery(
    "mcp_server",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

# Create MCP server instance
mcp = FastMCP(
    name="Long Running Tools Server",
    instructions=(
        "Server providing long-running tools like weather and translation. "
        "Tools are executed asynchronously via Celery workers."
    ),
    host=settings.host,
    port=settings.port,
    debug=settings.debug,
)


# Response models for structured output
class TaskSubmittedResponse(BaseModel):
    """Response when a task is submitted for async execution."""

    tool_call_id: str = Field(description="The ID of the tool call")
    celery_task_id: str = Field(description="The Celery task ID for tracking")
    status: str = Field(default="pending", description="Task status")
    message: str = Field(description="Human-readable status message")


class WeatherResult(BaseModel):
    """Weather information for a location."""

    location: str = Field(description="The requested location")
    temperature: str = Field(description="Current temperature")
    condition: str = Field(description="Weather condition (sunny, cloudy, etc.)")
    humidity: str = Field(description="Humidity percentage")
    wind_speed: str = Field(description="Wind speed")
    units: str = Field(description="Temperature units used")


class TranslationResult(BaseModel):
    """Translation result."""

    original_text: str = Field(description="The original text")
    translated_text: str = Field(description="The translated text")
    source_language: str = Field(description="Source language")
    target_language: str = Field(description="Target language")
    confidence: float = Field(description="Translation confidence score")


@mcp.tool()
async def get_weather(
    location: str,
    units: str = "celsius",
    tool_call_id: str = "",
) -> TaskSubmittedResponse:
    """
    Get current weather information for a location.

    This is a long-running tool that submits the request to a worker queue.
    The result will be delivered via callback when ready.

    Args:
        location: The city or location to get weather for (e.g., 'London', 'New York')
        units: Temperature units - 'celsius' or 'fahrenheit' (default: celsius)
        tool_call_id: Unique identifier for this tool call (for tracking async results)

    Returns:
        TaskSubmittedResponse with the task ID for tracking
    """
    logger.info(f"Submitting weather task for location={location}, units={units}")

    # Submit task to Celery
    task = celery_app.send_task(
        "tools.weather",
        kwargs={
            "tool_call_id": tool_call_id,
            "location": location,
            "units": units,
        },
    )

    return TaskSubmittedResponse(
        tool_call_id=tool_call_id,
        celery_task_id=task.id,
        status="pending",
        message=f"Weather request for {location} submitted. Task ID: {task.id}",
    )


@mcp.tool()
async def translate_text(
    text: str,
    target_language: str,
    source_language: str = "english",
    tool_call_id: str = "",
) -> TaskSubmittedResponse:
    """
    Translate text from one language to another.

    This is a long-running tool that submits the request to a worker queue.
    The result will be delivered via callback when ready.

    Args:
        text: The text to translate
        target_language: The language to translate to (e.g., 'spanish', 'french', 'german')
        source_language: The source language (default: 'english')
        tool_call_id: Unique identifier for this tool call (for tracking async results)

    Returns:
        TaskSubmittedResponse with the task ID for tracking
    """
    logger.info(
        f"Submitting translate task: text='{text[:50]}...', "
        f"target={target_language}, source={source_language}"
    )

    # Submit task to Celery
    task = celery_app.send_task(
        "tools.translate",
        kwargs={
            "tool_call_id": tool_call_id,
            "text": text,
            "target_language": target_language,
            "source_language": source_language,
        },
    )

    return TaskSubmittedResponse(
        tool_call_id=tool_call_id,
        celery_task_id=task.id,
        status="pending",
        message=f"Translation to {target_language} submitted. Task ID: {task.id}",
    )


def create_mcp_server() -> FastMCP:
    """Create and return the MCP server instance."""
    return mcp
