import pytest
from fastapi.testclient import TestClient

import main

EVENT = {
    "psp": "stripe",
    "event_id": "evt_001",
    "type": "captured",
    "amount_minor": 1999,
    "currency": "EUR",
    "occurred_at": "2026-12-23T10:00:00Z",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", str(tmp_path / "test.db"))
    with TestClient(main.app) as test_client:  # `with` triggers lifespan
        yield test_client


def test_create_then_get(client):
    created = client.post("/events", json=EVENT)
    assert created.status_code == 201
    fetched = client.get(f"/events/{created.json()['id']}")
    assert fetched.json() == {**EVENT, "id": 1}


def test_duplicate_is_stored_once(client):
    first = client.post("/events", json=EVENT)
    second = client.post("/events", json=EVENT)
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json() == second.json()
    assert len(client.get("/events").json()) == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"amount_minor": 19.99},
        {"amount_minor": 0},
        {"currency": "euro"},
        {"type": "unknown"},
        {"occurred_at": "2026-12-23T10:00:00"},
    ],
)
def test_invalid_input_is_rejected(client, bad):
    assert client.post("/events", json={**EVENT, **bad}).status_code == 422


def test_filter_and_limit(client):
    client.post("/events", json=EVENT)
    client.post("/events", json={**EVENT, "event_id": "evt_002", "type": "refunded"})
    refunds = client.get("/events", params={"type": "refunded"}).json()
    assert [e["event_id"] for e in refunds] == ["evt_002"]
    assert len(client.get("/events", params={"limit": 1}).json()) == 1
    assert client.get("/events", params={"limit": 0}).status_code == 422


def test_missing_event_is_404(client):
    assert client.get("/events/999").status_code == 404
