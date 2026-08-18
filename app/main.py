from fastapi import FastAPI
from app.api.routes import webhook
from app.api.routes import stream
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="Meta Leads Webhook PoC")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook.router, prefix="/webhook", tags=["webhook"])

@app.get("/")
async def root():
    return {"message": "Webhook Server is running!"}

app.include_router(stream.router, tags=["stream"])