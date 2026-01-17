"""Celery application configuration."""

from celery import Celery

from .config import get_worker_settings

settings = get_worker_settings()

celery_app = Celery(
    "long_running_agents",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "worker.tasks.weather_task",
        "worker.tasks.translate_task",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,
)
