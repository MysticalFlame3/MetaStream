import celery
import os
from celery import Celery
from app.api.core.config import settings

redis_url = settings.REDIS_URL

celery_app = Celery(
    "webhook_tasks",
    broker = redis_url,
    backend = redis_url,
    include = ["app.worker.tasks"]
)

celery_app.conf.update(
    task_acks_late = True,
    worker_prefetch_multiplier = 1,
)