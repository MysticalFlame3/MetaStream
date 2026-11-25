# ⚡ MetaStream

> **High-throughput, real-time CRM and lead sync pipeline for Meta (Facebook & Instagram) Lead Ads.**  
> Eliminates manual CSV exports and polling delays by streaming Meta Ad leads directly into an interactive React CRM dashboard in **under 500ms** via FastAPI, Celery, Redis, and Server-Sent Events (SSE).

---

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Framework-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&logo=vite&logoColor=white)](https://vitejs.dev/)
[![Celery](https://img.shields.io/badge/Celery-Distributed_Tasks-37814A?style=flat-square&logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![Redis](https://img.shields.io/badge/Redis-Pub%2FSub_%26_Broker-DC382D?style=flat-square&logo=redis&logoColor=white)](https://redis.io/)
[![MySQL](https://img.shields.io/badge/Database-MySQL_%2B_SQLAlchemy-4479A1?style=flat-square&logo=mysql&logoColor=white)](https://www.mysql.com/)

---

## 📌 Problem & Solution

Responding to incoming leads within **5 minutes** results in up to a **21x increase in qualification rates**. However, typical Meta Lead Ad workflows rely on:
- Manual CSV downloads from Meta Business Suite.
- Periodic batch polling that incurs Meta Graph API rate limits.
- Expensive third-party automation tools with task limits and latency delays.

**MetaStream** replaces these with an event-driven ingestion engine:
1. Meta submits signed webhooks to FastAPI.
2. Webhooks are validated cryptographically via constant-time HMAC-SHA256.
3. Webhook processing is decoupled into a **two-tier Celery pipeline**: a fast receiver splits the batch, and isolated workers fetch lead details from Meta's Graph API.
4. Processed leads are committed to MySQL and broadcast through Redis Pub/Sub to a React frontend via **Server-Sent Events (SSE)** in `<500ms`.

---

## 🏗️ Architecture & Pipeline Flow

```mermaid
sequenceDiagram
    autonumber
    actor Lead as User on Facebook/Instagram
    participant Meta as Meta Graph API
    participant API as FastAPI Gateway (/webhook)
    participant Redis as Redis (Broker + PubSub)
    participant Receiver as Celery Receiver (process_meta_lead)
    participant Worker as Celery Worker (process_single_lead)
    participant DB as MySQL Database
    participant SSE as SSE Streamer (/stream)
    participant UI as React CRM Dashboard

    Lead->>Meta: Submits Lead Form
    Meta->>API: POST /webhook (X-Hub-Signature-256)
    API->>API: Verify HMAC-SHA256 signature
    API->>Redis: Enqueue payload to Celery
    API-->>Meta: 200 {"status": "success"} (<25ms)
    
    Receiver->>Redis: Dequeue payload batch
    Receiver->>Redis: Dispatch isolated process_single_lead(leadgen_id)
    
    Worker->>Meta: GET /v18.0/{leadgen_id} (fetch_lead)
    Meta-->>Worker: Return field_data, created_time, form_id
    Worker->>DB: Persist lead (Leads model)
    Worker->>Redis: PUBLISH "leads_channel" (JSON payload)
    
    SSE->>Redis: Subscribed to "leads_channel"
    Redis-->>SSE: New lead event
    SSE-->>UI: data: {lead_data} via EventSource
    UI->>UI: Deduplicate & render animated lead card (<500ms)
```

---

## ⚡ Core Technical Highlights

### 1. Two-Tier Asynchronous Task Decoupling
To avoid blocking Meta's webhook delivery (which causes webhook retries or timeouts), processing is split across two Celery tasks:
- **`process_lead_payload` (`process_meta_lead`)**: Lightweight receiver. Strips the batch payload structure (`entry -> changes -> leadgen_id`) and immediately spawns isolated child tasks without performing network or database I/O.
- **`process_single_lead`**: Dedicated worker that executes `fetch_lead()`, manages database persistence, and pushes notifications. Configured with `acks_late=True` and `worker_prefetch_multiplier=1` to guarantee fair task scheduling.

### 2. Idempotent Ingestion & Crash Recovery
If a worker commits the lead record to MySQL but crashes immediately before publishing to Redis:
- Retrying the task raises a SQLAlchemy `IntegrityError` due to the `unique=True` constraint on `leadgen_id`.
- The task catches `IntegrityError`, performs `db.rollback()`, and **still broadcasts the payload to Redis Pub/Sub**, ensuring the frontend never misses an update.

### 3. Dead Letter Queue (DLQ) with Exponential Backoff
Transient HTTP errors during Meta Graph API requests trigger automatic retries with exponential backoff:
$$\text{delay} = 2^{\text{retries}} \quad (2\text{s}, 4\text{s}, 8\text{s}, 16\text{s})$$
If retries exceed the limit (`max_retries=5`), the failed payload is wrapped in a Pydantic `DLQPayload` schema and routed to a dedicated `dead_letter_queue` consumed by `process_dead_letter`.

### 4. Cryptographic HMAC-SHA256 Verification
Incoming webhook requests are validated against the `X-Hub-Signature-256` header in constant time using `hmac.compare_digest` to prevent timing attacks.

### 5. Efficient SSE Streaming over Redis Pub/Sub
Rather than holding persistent two-way WebSocket connections or polling endpoints, the `/stream` endpoint uses an asynchronous Redis subscriber yielding standard `text/event-stream` payloads directly to the client's native `EventSource`.

---

## 📂 Project Structure

```text
MetaStream/
├── app/
│   ├── api/
│   │   ├── core/
│   │   │   └── config.py           # Pydantic Settings (.env configuration)
│   │   ├── db/
│   │   │   ├── models.py           # SQLAlchemy Leads model (leadgen_id, raw_lead_data)
│   │   │   └── session.py          # MySQL Engine & SessionLocal setup
│   │   ├── routes/
│   │   │   ├── stream.py           # Asynchronous SSE event generator (/stream)
│   │   │   └── webhook.py          # Meta GET (verify) & POST (HMAC + ingest)
│   │   └── services/
│   │       └── meta_graph.py       # Graph API client (v18.0 fetch_lead)
│   ├── schemas/
│   │   └── dlq.py                  # Pydantic schema for Dead Letter Queue payloads
│   ├── worker/
│   │   ├── celery.py               # Celery app configuration (acks_late, prefetch=1)
│   │   └── tasks.py                # process_meta_lead, process_single_lead, DLQ task
│   └── main.py                     # FastAPI entrypoint & CORS middleware
├── frontend/
│   ├── src/
│   │   ├── App.jsx                 # Live dashboard with EventSource & deduplication
│   │   ├── App.css                 # Dark theme, pulse indicator, slide-in animations
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── vite.config.js
│   └── package.json                # React 19, Vite 8, Oxlint
├── .env.example
├── requirements.txt
├── LICENSE
└── README.md
```

---

## 🔌 API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Service health check (`{"message": "Webhook Server is running!"}`) |
| `GET` | `/webhook/` | Meta Webhook Handshake (validates `hub.mode`, `hub.verify_token`, returns `hub.challenge`) |
| `POST` | `/webhook/` | Webhook Receiver (verifies `X-Hub-Signature-256` and schedules Celery task) |
| `GET` | `/stream` | Server-Sent Events stream (`text/event-stream` from Redis `leads_channel`) |

---

## ⚙️ Configuration (`.env`)

Create a `.env` file in the root directory:

```env
# Meta App Credentials
META_VERIFY_TOKEN=your_custom_verification_token
META_APP_SECRET=your_meta_app_secret
META_ACCESS_TOKEN=your_page_or_system_user_access_token

# Redis Connection
REDIS_URL=redis://localhost:6379/0

# Database Connection (MySQL)
# Default format configured in app/api/db/session.py:
# mysql+pymysql://root:root@localhost:3306/meta_leads_db
```

---

## 🚀 Setup & Execution

### Prerequisites
- Python 3.11+
- Node.js 18+ & npm
- Redis Server
- MySQL Database (`meta_leads_db`)

### 1. Start Redis & MySQL
Ensure Redis and MySQL are running locally:
```bash
# Example with Docker:
docker run -d -p 6379:6379 --name metastream-redis redis:7-alpine
docker run -d -p 3306:3306 --name metastream-mysql -e MYSQL_ROOT_PASSWORD=root -e MYSQL_DATABASE=meta_leads_db mysql:8
```

### 2. Backend Setup
```bash
# Clone repository
git clone https://github.com/MysticalFlame3/MetaStream.git
cd MetaStream

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Terminal 1: Start FastAPI Webhook Server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Start Celery Worker
celery -A app.worker.celery.celery_app worker --loglevel=info -P gevent
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 🧪 Testing with Meta Webhooks

1. **Expose your local server via a tunnel:**
   ```bash
   ngrok http 8000
   ```
2. **Configure in Meta App Dashboard:**
   - Go to **Webhooks** ➔ **Page** ➔ **Subscribe to this object**.
   - **Callback URL:** `https://<your-tunnel>.ngrok-free.app/webhook/`
   - **Verify Token:** Matching `META_VERIFY_TOKEN` from your `.env`.
   - Subscribe to the **`leadgen`** event field.
3. **Trigger Test Leads:**
   - Use the [Meta Lead Ads Testing Tool](https://developers.facebook.com/tools/lead-ads-testing/) to send dummy lead payloads.
   - The card will animate into the React dashboard in real time.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
