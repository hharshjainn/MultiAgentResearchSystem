"""
Celery worker - async task queue for research jobs
"""
import asyncio
import logging
from datetime import datetime, timezone

from celery import Celery

from app.core.config import settings

logger = logging.getLogger(__name__)

# Create Celery app
celery_app = Celery(
    "research_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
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
    broker_connection_retry_on_startup=True,
    task_routes={
        "app.workers.tasks.run_research": {"queue": "research"},
    },
    task_soft_time_limit=600,  # 10 min soft limit
    task_time_limit=720,       # 12 min hard limit
)
