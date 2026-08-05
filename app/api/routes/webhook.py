import os
import hmac
import hashlib
from fastapi import APIRouter, Request, HTTPException, BackgroundTasks
from dotenv import load_dotenv
from app.api.core.config import settings
from app.worker.tasks import process_lead_payload

router = APIRouter()

my_secret_token = settings.meta_verify_token
META_APP_SECRET = settings.META_APP_SECRET

@router.get("/")
async def verify_webhook(request: Request):
    """
    Meta Webhook Verification Endpoint.
    """
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and token == "my_secret_token":
        return int(challenge)
    
    raise HTTPException(status_code = 403, detail = "Forbidden: Invalid verify token")
    

# 3. Payload Signature Verification Function

def verify_signature(signature_header: str, payload_body: bytes) -> bool:
    if not signature_header or not META_APP_SECRET:
        return False
    expected_signature = "sha256=" + hmac.new(
        META_APP_SECRET.encode("utf-8"),
        payload_body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature_header, expected_signature)


@router.post("/")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Endpoint to receive Meta Lead Webhook events.
    """
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")

    if not verify_signature(signature, body):
        raise HTTPException(status_code=403, detail="Forbidden: Invalid signature")

    try:
        import json
        payload = json.loads(body)
    except Exception:
        raise HTTPException(status_code=400, detail="Bad Request: Invalid JSON")
    
    # 2. TRIGGER CELERY: Run it in a threadpool so it never blocks the HTTP response!
    background_tasks.add_task(process_lead_payload.delay, payload)
    
    return {"status": "success"}
