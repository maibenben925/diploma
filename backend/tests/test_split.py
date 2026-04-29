from __future__ import annotations

import pytest
from app.services.split import are_neighbors, _get_room_number_part


class FakeClassroom:
    def __init__(self, number, building, floor):
        self.number = number
        self.building = building
        self.floor = floor
        self.capacity = 30
        self.room_type = "practice"
        self.equipment = ["whiteboard"]


class TestNeighborDetection:
    def test_same_floor_neighbors(self):
        c1 = FakeClassroom("А-321", "А", 3)
        c2 = FakeClassroom("А-323", "А", 3)
        assert are_neighbors(c1, c2)

    def test_different_building_not_neighbors(self):
        c1 = FakeClassroom("А-321", "А", 3)
        c2 = FakeClassroom("Б-321", "Б", 3)
        assert not are_neighbors(c1, c2)

    def test_different_floor_not_neighbors(self):
        c1 = FakeClassroom("А-321", "А", 3)
        c2 = FakeClassroom("А-221", "А", 2)
        assert not are_neighbors(c1, c2)

    def test_too_far_not_neighbors(self):
        c1 = FakeClassroom("А-321", "А", 3)
        c2 = FakeClassroom("А-330", "А", 3)
        assert not are_neighbors(c1, c2)

    def test_room_number_part(self):
        assert _get_room_number_part("А-321") == 321
        assert _get_room_number_part("Б-1115") == 1115
        assert _get_room_number_part("invalid") is None

    def test_adjacent_neighbors(self):
        c1 = FakeClassroom("А-321", "А", 3)
        c2 = FakeClassroom("А-322", "А", 3)
        assert are_neighbors(c1, c2)
