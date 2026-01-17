"""Base task class with retry and callback logic."""

import logging
from typing import Any

import httpx
from celery import Task

from worker.config import get_worker_settings

logger = logging.getLogger(__name__)
settings = get_worker_settings()


class BaseToolTask(Task):
    """Base task class with automatic callback on completion."""

    abstract = True
    autoretry_for = (Exception,)
    retry_backoff = True
    retry_backoff_max = 600
    retry_jitter = True
    max_retries = 3

    def on_success(self, retval: Any, task_id: str, args: tuple, kwargs: dict) -> None:
        """Called when task succeeds - sends callback to API."""
        tool_call_id = kwargs.get("tool_call_id")
        if tool_call_id:
            self._send_callback(
                tool_call_id=tool_call_id,
                status="completed",
                result=retval,
            )

    def on_failure(
        self,
        exc: Exception,
        task_id: str,
        args: tuple,
        kwargs: dict,
        einfo: Any,
    ) -> None:
        """Called when task fails - sends callback to API."""
        tool_call_id = kwargs.get("tool_call_id")
        if tool_call_id:
            self._send_callback(
                tool_call_id=tool_call_id,
                status="failed",
                error=str(exc),
            )

    def _send_callback(
        self,
        tool_call_id: str,
        status: str,
        result: Any = None,
        error: str | None = None,
    ) -> None:
        """Send callback to the API with tool result."""
        callback_url = f"{settings.api_base_url}/api/v1/chat/callback"
        payload = {
            "tool_call_id": tool_call_id,
            "status": status,
        }
        if result is not None:
            payload["result"] = result
        if error:
            payload["error"] = error

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(callback_url, json=payload)
                response.raise_for_status()
                logger.info(f"Callback sent successfully for tool_call_id={tool_call_id}")
        except Exception as e:
            logger.error(f"Failed to send callback for tool_call_id={tool_call_id}: {e}")
