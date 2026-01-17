"""Application settings with singleton pattern."""

from functools import lru_cache

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: str = Field(default="development")
    debug: bool = Field(default=False)
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/long_running_agents"
    )
    database_url_sync: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/long_running_agents"
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_url_psycopg(self) -> str:
        """Return a plain PostgreSQL URL for use with psycopg directly.

        LangGraph's AsyncPostgresSaver uses psycopg directly (not via SQLAlchemy),
        so it needs a plain postgresql:// URL, not postgresql+psycopg://.
        """
        # Strip the SQLAlchemy dialect prefix (+asyncpg or +psycopg)
        url = self.database_url_sync
        if "+psycopg" in url:
            url = url.replace("+psycopg", "")
        elif "+asyncpg" in url:
            url = url.replace("+asyncpg", "")
        return url

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")

    # Celery
    celery_broker_url: str = Field(default="redis://localhost:6379/0")
    celery_result_backend: str = Field(default="redis://localhost:6379/0")

    # MCP Server
    mcp_server_url: str = Field(default="http://localhost:8001")

    # API (for callbacks)
    api_base_url: str = Field(default="http://localhost:8000")

    # OpenAI
    openai_api_key: str = Field(default="")
    openai_model: str = Field(default="gpt-4o-mini")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance (singleton)."""
    return Settings()
