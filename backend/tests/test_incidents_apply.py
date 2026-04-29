import pytest
from fastapi import HTTPException

from app.api.v1.incidents import apply_incident_recommendations
from app.schemas.incident import IncidentApplyRequest


class FakeBegin:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class FakeSession:
    def begin(self):
        return FakeBegin()

    async def execute(self, _stmt):
        return None


@pytest.mark.asyncio
async def test_apply_incident_recommendations_positive(monkeypatch):
    async def fake_apply_assignment(_db, _assignment):
        return True

    monkeypatch.setattr("app.services.lessons.apply_assignment", fake_apply_assignment)

    req = IncidentApplyRequest(assignments=[{"lesson_id": 1, "classroom_id": 2}])
    result = await apply_incident_recommendations(incident_id=10, data=req, db=FakeSession(), _="token")
    assert result["applied"] == [{"lesson_id": 1, "success": True}]


@pytest.mark.asyncio
async def test_apply_incident_recommendations_negative(monkeypatch):
    async def fake_apply_assignment(_db, _assignment):
        return False

    monkeypatch.setattr("app.services.lessons.apply_assignment", fake_apply_assignment)

    req = IncidentApplyRequest(assignments=[{"lesson_id": 1, "classroom_id": 2}])
    with pytest.raises(HTTPException) as exc:
        await apply_incident_recommendations(incident_id=10, data=req, db=FakeSession(), _="token")
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "apply_failed"

