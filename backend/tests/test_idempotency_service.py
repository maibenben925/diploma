import pytest

from app.services.idempotency import get_record, save_record


class FakeScalarResult:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class FakeSession:
    def __init__(self, existing=None):
        self.existing = existing
        self.added = []
        self.flushed = False

    async def execute(self, _stmt):
        return FakeScalarResult(self.existing)

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        self.flushed = True


@pytest.mark.asyncio
async def test_get_record_returns_existing():
    existing = {"id": 1}
    session = FakeSession(existing=existing)
    result = await get_record(session, "k1", "POST:/api/v1/recommendations/apply")
    assert result == existing


@pytest.mark.asyncio
async def test_save_record_persists_payload():
    session = FakeSession(existing=None)
    result = await save_record(
        session,
        key="k2",
        endpoint="POST:/api/v1/recommendations/apply",
        response_payload={"applied": [{"lesson_id": 1, "success": True}]},
        status_code=200,
    )
    assert session.flushed
    assert len(session.added) == 1
    assert result.key == "k2"
    assert result.status_code == 200

