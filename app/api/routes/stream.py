import asyncio
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import redis.asyncio as redis
from app.api.core.config import settings

router = APIRouter()

async def event_generator():
    """
    Asynchronous generator that connects to Redis, subscribes to the channel,
    and yields Server-Sent Events (SSE) indefinitely.
    """
    # Use async Redis client so we don't block the FastAPI event loop!
    redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    pubsub = redis_client.pubsub()
    
    # Subscribe to the exact channel Celery is publishing to
    await pubsub.subscribe("leads_channel")
    print("Started listening to leads_channel via SSE...")
    
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                json_data = message["data"]
                
                yield f"data: {json_data}\n\n"
                
    except asyncio.CancelledError:
        print("Client disconnected from SSE stream.")
    finally:
        await pubsub.unsubscribe("leads_channel")
        await pubsub.close()
        await redis_client.aclose()

@router.get("/stream")
async def stream_leads():
    """
    The endpoint the Frontend will connect to using `new EventSource('/stream')`
    """
    return StreamingResponse(event_generator(), media_type="text/event-stream")
