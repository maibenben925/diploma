from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.core.config import settings
from app.main import app
from app.schemas.booking import BookingConflictError


class DummyResult:
    def __init__(self, scalar=None, items=None):
        self._scalar = scalar
        self._items = items or []

    def scalar_one_or_none(self):
        return self._scalar

    def scalars(self):
        return self

    def all(self):
        return self._items


class DummyBegin:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class DummySession:
    def begin(self):
        return DummyBegin()

    async def execute(self, _stmt):
        return DummyResult(items=[])

    async def rollback(self):
        return None


@pytest.fixture
def client():
    async def override_db():
        yield DummySession()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {settings.ADMIN_TOKEN}"}


def test_health_public(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_protected_requires_token(client: TestClient):
    response = client.post("/api/v1/recommendations", json={"lesson_ids": [1]})
    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "unauthorized"


def test_validation_error_format(client: TestClient):
    response = client.post(
        "/api/v1/recommendations",
        headers=_auth_headers(),
        json={},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert "Request validation failed" in body["error"]["message"]


def test_bookings_conflict_response(client: TestClient, monkeypatch):
    async def fake_create_booking(_db, _data):
        return BookingConflictError(conflicts=[])

    monkeypatch.setattr("app.api.v1.bookings.create_booking", fake_create_booking)

    response = client.post(
        "/api/v1/bookings",
        headers=_auth_headers(),
        json={
            "classroom_id": 1,
            "date": "2026-05-14",
            "pair_numbers": [3, 4],
            "title": "Event",
        },
    )
    assert response.status_code == 409
    body = response.json()
    assert body["error"]["code"] == "classroom_occupied"


def test_recommendations_apply_returns_cached_payload(client: TestClient, monkeypatch):
    class Existing:
        response_payload = {"applied": [{"lesson_id": 1, "success": True}]}

    async def fake_get_record(_db, _key, _endpoint):
        return Existing()

    monkeypatch.setattr("app.api.v1.recommendations.get_record", fake_get_record)

    response = client.post(
        "/api/v1/recommendations/apply",
        headers={**_auth_headers(), "Idempotency-Key": "fixed-key"},
        json={"assignments": [{"lesson_id": 1, "classroom_id": 2}]},
    )
    assert response.status_code == 200
    assert response.json() == {"applied": [{"lesson_id": 1, "success": True}]}


def test_incident_apply_conflict_format(client: TestClient, monkeypatch):
    async def fake_apply_assignment(_db, _assignment):
        return False

    monkeypatch.setattr("app.services.lessons.apply_assignment", fake_apply_assignment)

    response = client.post(
        "/api/v1/incidents/5/apply",
        headers=_auth_headers(),
        json={"assignments": [{"lesson_id": 10, "classroom_id": 2}]},
    )
    assert response.status_code == 409
    body = response.json()
    assert body["error"]["code"] == "apply_failed"


def test_confirm_draft_booking_not_found(client: TestClient):
    response = client.post(
        "/api/v1/bookings/999/confirm",
        headers=_auth_headers(),
        json={"assignments": [{"lesson_id": 1, "classroom_id": 2}]},
    )
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "draft_booking_not_found"


def test_incidents_list_with_date_filters(client: TestClient):
    response = client.get(
        "/api/v1/incidents",
        params={"date_from": "2026-05-01", "date_to": "2026-05-31"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_recommendations_apply_happy_path(client: TestClient, monkeypatch):
    class DummyLesson:
        def __init__(self, lid, d, p):
            self.id = lid
            self.date = d
            self.pair_number = p

    class FakeScalars:
        def __init__(self, items):
            self._items = items

        def all(self):
            return self._items

    class FakeExecuteResult:
        def __init__(self, scalar=None, items=None):
            self._scalar = scalar
            self._items = items or []

        def scalar_one_or_none(self):
            return self._scalar

        def scalars(self):
            return FakeScalars(self._items)

    class SessionForApply:
        def __init__(self):
            self.calls = 0

        def begin(self):
            return DummyBegin()

        async def execute(self, _stmt):
            self.calls += 1
            # First select() fetches lessons by ids.
            if self.calls == 2:
                return FakeExecuteResult(
                    items=[DummyLesson(1, date(2026, 5, 14), 3)]
                )
            return FakeExecuteResult(items=[])

        async def rollback(self):
            return None

    async def override_db_apply():
        yield SessionForApply()

    async def fake_get_record(_db, _key, _endpoint):
        return None

    async def fake_save_record(_db, _key, _endpoint, _payload, _status):
        return None

    async def fake_apply_assignment(_db, _assignment):
        return True

    prev_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_db_apply
    monkeypatch.setattr("app.api.v1.recommendations.get_record", fake_get_record)
    monkeypatch.setattr("app.api.v1.recommendations.save_record", fake_save_record)
    monkeypatch.setattr("app.api.v1.recommendations.apply_assignment", fake_apply_assignment)

    try:
        response = client.post(
            "/api/v1/recommendations/apply",
            headers={**_auth_headers(), "Idempotency-Key": "new-key"},
            json={"assignments": [{"lesson_id": 1, "classroom_id": 2}]},
        )
    finally:
        if prev_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = prev_override

    assert response.status_code == 200
    assert response.json()["applied"] == [{"lesson_id": 1, "success": True}]

