from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pytest
from fastapi import HTTPException

from app.api.v1.recommendations import apply_recommendations, _slot_lock_key
from app.schemas.recommendation import ApplyRecommendationsRequest, ApplyRecommendationItem


@dataclass
class FakeLesson:
    id: int
    date: date
    pair_number: int


class FakeScalarResult:
    def __init__(self, values):
        self._values = values

    def scalars(self):
        return self

    def all(self):
        return self._values


class FakeBegin:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class FakeSession:
    def __init__(self, lessons):
        self.lessons = lessons
        self.execute_calls = 0

    def begin(self):
        return FakeBegin()

    async def execute(self, _stmt):
        # First execute in handler is lesson lookup query.
        self.execute_calls += 1
        if self.execute_calls == 1:
            return FakeScalarResult(self.lessons)
        return FakeScalarResult([])

    async def rollback(self):
        return None


@pytest.mark.asyncio
async def test_apply_recommendations_returns_cached_payload(monkeypatch):
    fake_db = FakeSession([])

    async def fake_get_record(_db, _key, _endpoint):
        class Record:
            response_payload = {"applied": [{"lesson_id": 9, "success": True}]}
        return Record()

    monkeypatch.setattr("app.api.v1.recommendations.get_record", fake_get_record)

    req = ApplyRecommendationsRequest(assignments=[ApplyRecommendationItem(lesson_id=9, classroom_id=5)])
    result = await apply_recommendations(req, "same-key", fake_db, "token")
    assert result["applied"][0]["lesson_id"] == 9


@pytest.mark.asyncio
async def test_apply_recommendations_missing_lesson_returns_404(monkeypatch):
    fake_db = FakeSession([])

    async def fake_get_record(_db, _key, _endpoint):
        return None

    async def fake_apply_assignment(_db, _assignment):
        return True

    monkeypatch.setattr("app.api.v1.recommendations.get_record", fake_get_record)
    monkeypatch.setattr("app.api.v1.recommendations.apply_assignment", fake_apply_assignment)

    req = ApplyRecommendationsRequest(assignments=[ApplyRecommendationItem(lesson_id=1, classroom_id=5)])
    with pytest.raises(HTTPException) as exc:
        await apply_recommendations(req, "new-key", fake_db, "token")
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "lesson_not_found"


def test_slot_lock_key_is_stable():
    key1 = _slot_lock_key(date(2026, 5, 14), 3, 45)
    key2 = _slot_lock_key(date(2026, 5, 14), 3, 45)
    key3 = _slot_lock_key(date(2026, 5, 14), 4, 45)
    assert key1 == key2
    assert key1 != key3

