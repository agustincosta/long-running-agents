"""FastAPI main application entry point."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from long_running_agents.api import router
from long_running_agents.config import get_settings
from long_running_agents.db import get_db_manager

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application lifespan events.

    Initializes database engine and session factory on startup,
    and properly disposes connections on shutdown.
    """
    db_manager = get_db_manager()

    # Startup
    logger.info("Initializing database connection pool...")
    db_manager.init(settings)
    logger.info("Database connection pool initialized")

    yield

    # Shutdown
    logger.info("Closing database connections...")
    await db_manager.close()
    logger.info("Database connections closed")


app = FastAPI(
    title="Long Running Agents API",
    description="API for agents that execute long-running tools asynchronously",
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://frontend:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(router)


# Root health check (outside /api/v1)
@app.get("/health")
async def root_health() -> dict[str, str]:
    """Root health check endpoint."""
    return {"status": "healthy", "service": "long-running-agents"}


def main() -> None:
    """Run the API server."""
    uvicorn.run(
        "long_running_agents.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    main()
