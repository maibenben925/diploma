from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.core.config import settings
from app.main import app


class DummyResult:
    def __init__(self, scalar_value=None, items=None):
        self._scalar_value = scalar_value
        self._items = items or []

    def scalar(self):
        return 0 if self._scalar_value is None else self._scalar_value

    def scalar_one_or_none(self):
        return self._scalar_value

    def scalars(self):
        return self

    def all(self):
        return self._items


class DummySession:
    def begin(self):
        class Ctx:
            async def __aenter__(self):  # pragma: no cover
                return self

            async def __aexit__(self, exc_type, exc, tb):  # pragma: no cover
                return False

        return Ctx()

    async def execute(self, _stmt):
        return DummyResult(items=[])

    def add(self, _obj):
        return None

    async def commit(self):
        return None

    async def refresh(self, _obj):
        return None

    async def delete(self, _obj):
        return None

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


def _auth() -> dict[str, str]:
    return {"Authorization": f"Bearer {settings.ADMIN_TOKEN}"}


def test_schedule_grid_happy(client: TestClient):
    response = client.get(
        "/api/v1/schedule/grid",
        params={"date_from": "2026-05-05", "date_to": "2026-05-05"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "pair_slots" in body
    assert "classrooms" in body
    assert "days" in body


def test_schedule_lesson_not_found(client: TestClient):
    response = client.get("/api/v1/schedule/lessons/999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "lesson_not_found"


def test_classrooms_list_happy(client: TestClient):
    response = client.get("/api/v1/classrooms")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_classrooms_create_requires_auth(client: TestClient):
    response = client.post(
        "/api/v1/classrooms",
        json={"number": "А-321", "capacity": 30, "room_type": "practice", "equipment": []},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_directories_groups_happy(client: TestClient):
    response = client.get("/api/v1/groups")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_directories_patch_group_not_found(client: TestClient):
    response = client.patch("/api/v1/groups/777", headers=_auth(), json={"student_count": 33})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "group_not_found"


def test_incidents_preview_happy(client: TestClient, monkeypatch):
    async def fake_preview(_db, data):
        return {"affected_lessons": [], "classroom_ids": data.classroom_ids}

    monkeypatch.setattr("app.api.v1.incidents.preview_affected_lessons", fake_preview)
    response = client.post(
        "/api/v1/incidents/preview",
        headers=_auth(),
        json={
            "reason": "repair",
            "classroom_ids": [1],
            "starts_at": "2026-05-05T09:00:00",
            "ends_at": "2026-05-05T10:35:00",
        },
    )
    assert response.status_code == 200
    assert response.json()["classroom_ids"] == [1]


def test_incidents_resolve_not_found(client: TestClient, monkeypatch):
    async def fake_resolve(_db, _incident_id):
        return None

    monkeypatch.setattr("app.api.v1.incidents.resolve_incident", fake_resolve)
    response = client.patch("/api/v1/incidents/12/resolve", headers=_auth())
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "incident_not_found"


def test_lessons_cancel_happy(client: TestClient, monkeypatch):
    lesson = SimpleNamespace(id=10, status=SimpleNamespace(value="cancelled"))

    async def fake_cancel(_db, _lesson_id, _mode):
        return lesson

    monkeypatch.setattr("app.api.v1.lessons.cancel_lesson", fake_cancel)
    response = client.post("/api/v1/lessons/10/cancel", headers=_auth(), json={"mode": "cancel_only"})
    assert response.status_code == 200
    assert response.json() == {"id": 10, "status": "cancelled"}


def test_bookings_suggest_happy(client: TestClient, monkeypatch):
    async def fake_suggest(*_args, **_kwargs):
        return [{
            "classroom_id": 1,
            "number": "А-321",
            "building": "А",
            "floor": 3,
            "capacity": 50,
            "room_type": "lecture",
            "total_cost": 1.0,
            "short_reason": "ok",
        }]

    monkeypatch.setattr("app.api.v1.bookings.suggest_classrooms", fake_suggest)
    response = client.post(
        "/api/v1/bookings/suggest",
        headers=_auth(),
        json={"date": "2026-05-14", "pair_numbers": [3], "expected_capacity": 40},
    )
    assert response.status_code == 200
    assert response.json()[0]["classroom_id"] == 1


def test_admin_stats_happy(client: TestClient):
    response = client.get("/api/v1/admin/stats", headers=_auth())
    assert response.status_code == 200
    body = response.json()
    assert "classrooms" in body and "groups" in body and "bookings" in body


def test_admin_revert_negative(client: TestClient, monkeypatch):
    async def fake_revert(_db, _changelog_id):
        return False

    monkeypatch.setattr("app.api.v1.admin.revert_change", fake_revert)
    response = client.post("/api/v1/admin/changelog/10/revert", headers=_auth())
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "revert_not_possible"


def test_changelog_list_happy(client: TestClient, monkeypatch):
    entry = SimpleNamespace(
        id=1,
        created_at=datetime(2026, 5, 5, 10, 0, 0),
        entity_type="lesson_instance",
        entity_id=10,
        action="move",
        payload_before={},
        payload_after={},
        comment=None,
    )

    async def fake_get_changelog(_db, *_args):
        return [entry]

    monkeypatch.setattr("app.services.changelog.get_changelog", fake_get_changelog)
    response = client.get("/api/v1/changelog")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert response.json()[0]["id"] == 1

