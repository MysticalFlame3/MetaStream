from fastapi import FastAPI
from app.api.routes import webhook
from app.api.routes import stream

# This is the "app" instance that uvicorn is looking for
app = FastAPI(title="Meta Leads Webhook PoC")

app.include_router(webhook.router, prefix="/webhook", tags=["webhook"])

@app.get("/")
async def root():
    return {"message": "Webhook Server is running!"}

app.include_router(stream.router, tags=["stream"])