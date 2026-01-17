"""Chat API endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from long_running_agents.db import get_db_session
from long_running_agents.schemas import (
    CallbackRequest,
    CallbackResponse,
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
)
from long_running_agents.services import ChatService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


async def get_chat_service(
    session: AsyncSession = Depends(get_db_session),
) -> ChatService:
    """Get chat service instance."""
    return ChatService(session)


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    """
    Send a message to start or continue a conversation.

    If conversation_id is provided, continues that conversation.
    Otherwise, creates a new conversation.

    Returns immediately. If tools are called, is_complete will be False
    and pending_tool_calls will contain the tools being executed.
    """
    try:
        return await service.chat(request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        logger.exception("Error processing chat request")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/callback", response_model=CallbackResponse)
async def callback(
    request: CallbackRequest,
    service: ChatService = Depends(get_chat_service),
) -> CallbackResponse:
    """
    Callback endpoint for Celery workers to submit tool results.

    When all pending tools for a conversation are complete,
    this resumes the agent to generate the final response.
    """
    try:
        return await service.handle_callback(request)
    except Exception as e:
        logger.exception("Error processing callback")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/{conversation_id}/history", response_model=ConversationHistoryResponse)
async def get_history(
    conversation_id: str,
    service: ChatService = Depends(get_chat_service),
) -> ConversationHistoryResponse:
    """
    Get the message history for a conversation.

    Returns all messages in order, plus whether there are pending tool calls.
    """
    try:
        return await service.get_history(conversation_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        logger.exception("Error fetching history")
        raise HTTPException(status_code=500, detail=str(e)) from e
