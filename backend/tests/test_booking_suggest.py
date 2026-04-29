from datetime import date

import pytest

from app.services import bookings as bookings_service


class FakeClassroom:
    def __init__(self, cid: int, number: str, capacity: int, room_type: str, equipment=None):
        self.id = cid
        self.number = number
        self.building = "А"
        self.floor = 3
        self.capacity = capacity
        self.room_type = room_type
        self.equipment = equipment or []


@pytest.mark.asyncio
async def test_suggest_classrooms_intersects_all_pairs(monkeypatch):
    c1 = FakeClassroom(1, "А-301", 60, "lecture", ["projector"])
    c2 = FakeClassroom(2, "А-302", 60, "lecture", ["projector"])

    async def fake_free_classrooms(_session, _date, pair_number, _lt, _cap):
        if pair_number == 3:
            return [(c1, False), (c2, False)]
        return [(c2, False)]

    async def fake_get_daily_load(_session, _classroom_id, _date):
        return 0

    def fake_compute_cost(classroom, *_args, **_kwargs):
        return (10.0 if classroom.id == 2 else 20.0, [{"factor": "x", "value": 1.0, "comment": "ok"}])

    monkeypatch.setattr(bookings_service, "get_free_classrooms", fake_free_classrooms)
    monkeypatch.setattr(bookings_service, "get_daily_load", fake_get_daily_load)
    monkeypatch.setattr(bookings_service, "compute_cost", fake_compute_cost)

    result = await bookings_service.suggest_classrooms(
        session=object(),
        target_date=date(2026, 5, 14),
        pair_numbers=[3, 4],
        expected_capacity=40,
        required_room_type="lecture",
        required_equipment=[],
    )

    assert len(result) == 1
    assert result[0]["classroom_id"] == 2


@pytest.mark.asyncio
async def test_suggest_classrooms_respects_required_equipment(monkeypatch):
    c1 = FakeClassroom(1, "А-301", 60, "lecture", ["projector"])
    c2 = FakeClassroom(2, "А-302", 60, "lecture", ["projector", "pc"])

    async def fake_free_classrooms(_session, _date, _pair_number, _lt, _cap):
        return [(c1, False), (c2, False)]

    async def fake_get_daily_load(_session, _classroom_id, _date):
        return 0

    def fake_compute_cost(_classroom, *_args, **_kwargs):
        return (5.0, [{"factor": "x", "value": 0.0, "comment": "ok"}])

    monkeypatch.setattr(bookings_service, "get_free_classrooms", fake_free_classrooms)
    monkeypatch.setattr(bookings_service, "get_daily_load", fake_get_daily_load)
    monkeypatch.setattr(bookings_service, "compute_cost", fake_compute_cost)

    result = await bookings_service.suggest_classrooms(
        session=object(),
        target_date=date(2026, 5, 14),
        pair_numbers=[3],
        expected_capacity=40,
        required_room_type="lecture",
        required_equipment=["pc"],
    )

    assert len(result) == 1
    assert result[0]["classroom_id"] == 2

