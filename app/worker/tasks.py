import requests
import json
from celery.exceptions import MaxRetriesExceededError
from sqlalchemy.exc import IntegrityError

from app.api.services.meta_graph import fetch_lead
from app.api.db.models import Leads
from app.api.db.session import SessionLocal
from app.worker.celery import celery_app
from app.schemas.dlq import DLQPayload
from app.api.core.config import settings
import redis

redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

@celery_app.task(bind = True, acks_late = True, max_retries = 5, name = "process_meta_lead")
def process_lead_payload(self, payload:dict):
    """
    RECEIVER TASK: 
    Its ONLY job is to strip the webhook payload and rapidly enqueue 
    individual tasks. It does zero network or database calls.
    """
    print(f"Receiver Task: Splitting batch payload")

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            leadgen_id = change.get("value", {}).get("leadgen_id")
            
            if leadgen_id:
                # Spawn a single, isolated Celery task for THIS SPECIFIC lead
                process_single_lead.delay(str(leadgen_id))
                
    return True

@celery_app.task(bind=True, acks_late=True, max_retries=5, name="process_single_lead")
def process_single_lead(self, leadgen_id: str):
    """
    WORKER TASK: 
    Processes ONE isolated lead.
    """
    
    db = SessionLocal()
    
    try:
        lead_data = fetch_lead(leadgen_id=str(leadgen_id))
            
        # Catch IntegrityError to handle Race Conditions safely
        try:
            new_lead = Leads(
                leadgen_id=str(leadgen_id),
                raw_lead_data=lead_data
            )
            db.add(new_lead)
            db.commit()
            print(f"Successfully saved Lead {leadgen_id} to database!")
            redis_client.publish("leads_channel", json.dumps(lead_data)) 
            
        except IntegrityError:
            db.rollback()
            print(f"Lead {leadgen_id}  already exists in database. Publishing to SSE anyway to ensure delivery")
            # THE IDEMPOTENT FIX:
            # Imagine Worker A successfully saves the lead to the database, 
            # but crashes right before publishing to Redis. 
            # When Worker B retries the task, it will hit this IntegrityError.
            # If we don't publish it here, the frontend will NEVER receive it!
            redis_client.publish("leads_channel", json.dumps(lead_data))

        return {"status": "success", "leadgen_id": leadgen_id}

    except requests.exceptions.RequestException as exc:
        retry_delay = 2 ** self.request.retries
        print(f"HTTP fail: Retrying in {retry_delay}s...")
        
        try:
            raise self.retry(exc=exc, countdown=retry_delay)
        except MaxRetriesExceededError:
            print("Max Retries Exceeded! Routing to Dead Letter Queue.")
            failed_data = DLQPayload(
                original_payload={"leadgen_id": leadgen_id}, 
                error_reason=str(exc),
                retry_count=self.request.retries
            )
            celery_app.send_task(
                "process_dead_letter",
                args=[failed_data.model_dump()],
                queue="dead_letter_queue"
            )
            return False

    except Exception as e:
        print(f"Unexpected Error processing lead: {e}")
        db.rollback()
        raise e 
    
    finally:
        db.close()


@celery_app.task(name="process_dead_letter", queue="dead_letter_queue")
def process_dead_letter(raw_dict: dict):
    """
    Dedicated consumer for the Dead Letter Queue.
    """
    validated_data = DLQPayload(**raw_dict)
    
    print(f"[DLQ Worker] Received payload that failed {validated_data.retry_count} times.")
    print(f"[DLQ Worker] Reason: {validated_data.error_reason}")
    print(f"[DLQ Worker] Original Data: {validated_data.original_payload}")
        
    return True
