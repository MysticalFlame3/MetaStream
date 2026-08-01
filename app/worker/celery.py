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
    


@celery_app.task(name="process_lead_payload")
def process_lead_payload(payload: dict):
    """
    Celery Background Task: Handles the actual work asynchronously.
    """
    print(f"Celery Worker Processing payload: {payload}")
    # TODO: Add logic to fetch lead data from Graph API, save to DB, and push to SSE
    return True
