"""Health check endpoints."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Basic health check."""
    return {"status": "healthy"}


@router.get("/health/ready")
async def readiness_check() -> dict[str, str]:
    """Readiness check including dependencies."""
    # TODO: Add database and Redis connectivity checks
    return {"status": "ready"}
