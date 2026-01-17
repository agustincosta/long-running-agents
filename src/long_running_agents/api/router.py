"""API router configuration."""

from fastapi import APIRouter

from .endpoints import chat_router, conversations_router, health_router, tools_router

router = APIRouter(prefix="/api/v1")
router.include_router(chat_router)
router.include_router(conversations_router)
router.include_router(health_router)
router.include_router(tools_router)
