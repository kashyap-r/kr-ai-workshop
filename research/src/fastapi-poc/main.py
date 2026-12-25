"""FastAPI POC: a tiny payment-events API backed by SQLite.

Run:   uvicorn main:app --reload
Docs:  http://127.0.0.1:8000/docs
"""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import asynccontextmanager
from enum import Enum
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from pydantic import AwareDatetime, BaseModel, Field

DB_PATH = os.getenv("DB_PATH", "events.db")


# --- Models: request validation, response shape and docs all come from these ---


class EventType(str, Enum):
    authorised = "authorised"
    captured = "captured"
    refunded = "refunded"
    chargeback = "chargeback"


class EventIn(BaseModel):
    psp: str = Field(min_length=1, examples=["stripe"])
    event_id: str = Field(min_length=1, examples=["evt_001"])
    type: EventType
    # Integer minor units (1999 = EUR 19.99). strict=True rejects 19.99 and "1999".
    amount_minor: int = Field(strict=True, gt=0, le=10**12, examples=[1999])
    currency: str = Field(pattern=r"^[A-Z]{3}$", examples=["EUR"])
    occurred_at: AwareDatetime  # a timestamp without a timezone is rejected


class EventOut(EventIn):
    id: int


# --- Database: one connection per request, handed to endpoints by Depends ---


def connect() -> sqlite3.Connection:
    # FastAPI may run the dependency and the endpoint on different worker threads.
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once at startup (before yield) and once at shutdown (after it)."""
    conn = connect()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id           INTEGER PRIMARY KEY,
            psp          TEXT NOT NULL,
            event_id     TEXT NOT NULL,
            type         TEXT NOT NULL,
            amount_minor INTEGER NOT NULL,
            currency     TEXT NOT NULL,
            occurred_at  TEXT NOT NULL,
            UNIQUE (psp, event_id)
        )
        """
    )
    conn.close()
    yield


app = FastAPI(title="Payment Events POC", version="0.1.0", lifespan=lifespan)


# --- Endpoints ---
# Plain `def`, because sqlite3 blocks: FastAPI runs these in a thread pool.
# Use `async def` only when everything inside is awaitable.


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/events",
    response_model=EventOut,
    status_code=status.HTTP_201_CREATED,
    responses={200: {"model": EventOut, "description": "Duplicate: already stored"}},
)
def create_event(event: EventIn, response: Response, db: Db):
    """Store an event. Sending the same psp + event_id again returns the original."""
    cursor = db.execute(
        """
        INSERT INTO events (psp, event_id, type, amount_minor, currency, occurred_at)
        VALUES (:psp, :event_id, :type, :amount_minor, :currency, :occurred_at)
        ON CONFLICT (psp, event_id) DO NOTHING
        """,
        event.model_dump(mode="json"),
    )
    db.commit()
    if cursor.rowcount == 0:
        response.status_code = status.HTTP_200_OK
    row = db.execute(
        "SELECT * FROM events WHERE psp = ? AND event_id = ?",
        (event.psp, event.event_id),
    ).fetchone()
    return dict(row)


@app.get("/events", response_model=list[EventOut])
def list_events(
    db: Db,
    type: EventType | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    """List the newest events first, optionally filtered by type."""
    type_value = type.value if type else None
    rows = db.execute(
        "SELECT * FROM events WHERE ? IS NULL OR type = ? ORDER BY id DESC LIMIT ?",
        (type_value, type_value, limit),
    ).fetchall()
    return [dict(row) for row in rows]


@app.get("/events/{id}", response_model=EventOut)
def get_event(id: int, db: Db):
    row = db.execute("SELECT * FROM events WHERE id = ?", (id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return dict(row)
