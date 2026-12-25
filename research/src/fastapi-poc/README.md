# FastAPI POC: payment events

A small API that accepts payment events, validates them and stores them in SQLite.

## Run

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs to try every endpoint in the browser.

## Try it

```bash
curl -i -X POST http://127.0.0.1:8000/events \
  -H "Content-Type: application/json" \
  -d '{"psp":"stripe","event_id":"evt_001","type":"captured","amount_minor":1999,"currency":"EUR","occurred_at":"2026-12-23T10:00:00Z"}'
```

Run it twice: the first call returns `201`, the second `200` with the same record.
Change `1999` to `19.99` and you get a `422` that names the bad field.

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness check |
| `POST /events` | Store an event; duplicates are ignored |
| `GET /events?type=refunded&limit=10` | List, newest first |
| `GET /events/{id}` | Fetch one, or `404` |

## What it demonstrates

| FastAPI feature | Where in `main.py` |
|---|---|
| Request validation | `EventIn` |
| Response shaping | `response_model=EventOut` |
| Dependency injection with cleanup | `get_db` and `Db` |
| Startup and shutdown | `lifespan` |
| Path and query parameters | `get_event`, `list_events` |
| Error responses | `HTTPException` in `get_event` |
| Generated OpenAPI docs | `/docs`, no extra code |

## Test

```bash
python -m pytest
```

## Not included

Authentication, webhook signature checks, migrations and structured logging.
A repeated `event_id` with a different payload returns the original record; a real service should flag it.
