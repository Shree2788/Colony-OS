"""
Colony.OS — Celery Application
Background task runner for LangGraph orchestration.
"""
from celery import Celery
from core.config import settings

celery_app = Celery(
    "colony_os",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["tasks.run_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,  # One task at a time per worker
    task_routes={
        "tasks.run_tasks.execute_run": {"queue": "runs"},
    },
)
