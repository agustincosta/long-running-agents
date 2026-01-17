"""Celery worker configuration."""


from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    """Worker-specific settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    celery_broker_url: str = Field(default="redis://localhost:6379/0")
    celery_result_backend: str = Field(default="redis://localhost:6379/0")
    api_base_url: str = Field(default="http://localhost:8000")

    # Task defaults
    task_default_retry_delay: int = Field(default=60)
    task_max_retries: int = Field(default=3)


def get_worker_settings() -> WorkerSettings:
    """Get worker settings."""
    return WorkerSettings()
