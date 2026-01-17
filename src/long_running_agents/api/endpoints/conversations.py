"""Conversations API endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from long_running_agents.db import Repository, get_db_session
from long_running_agents.schemas import (
    ConversationListResponse,
    ConversationSummary,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/conversations", tags=["conversations"])


async def get_repository(
    session: AsyncSession = Depends(get_db_session),
) -> Repository:
    """Get repository instance."""
    return Repository(session)


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    user_id: str | None = Query(None, description="Filter by user ID"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of conversations"),
    offset: int = Query(0, ge=0, description="Number of conversations to skip"),
    repository: Repository = Depends(get_repository),
) -> ConversationListResponse:
    """
    List all conversations with pagination.

    Returns conversations sorted by most recently updated.
    """
    try:
        conversations_with_counts, total = await repository.list_conversations(
            user_id=user_id,
            limit=limit,
            offset=offset,
        )

        summaries = [
            ConversationSummary(
                id=str(conv.id),
                title=conv.title,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                message_count=message_count,
            )
            for conv, message_count in conversations_with_counts
        ]

        return ConversationListResponse(
            conversations=summaries,
            total=total,
        )
    except Exception as e:
        logger.exception("Error listing conversations")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    repository: Repository = Depends(get_repository),
) -> dict[str, bool]:
    """
    Delete a conversation and all its messages.
    """
    try:
        deleted = await repository.delete_conversation(conversation_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error deleting conversation")
        raise HTTPException(status_code=500, detail=str(e)) from e
