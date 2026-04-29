from __future__ import annotations

import pytest
from app.services.cost import compute_cost


class FakeClassroom:
    def __init__(self, number="А-321", building="А", floor=3, capacity=30,
                 room_type="practice", equipment=None):
        self.number = number
        self.building = building
        self.floor = floor
        self.capacity = capacity
        self.room_type = room_type
        self.equipment = equipment or ["whiteboard"]


class FakeDiscipline:
    def __init__(self, name="Test", required_equipment=None):
        self.name = name
        self.required_equipment = required_equipment or []


class TestCostFunction:
    def test_same_building_no_penalty(self):
        orig = FakeClassroom(building="А", floor=3)
        cand = FakeClassroom(building="А", floor=3, capacity=30)
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, None, 0)
        building_items = [b for b in breakdown if b["factor"] == "building_penalty"]
        assert building_items[0]["value"] == 0

    def test_different_building_penalty(self):
        orig = FakeClassroom(building="А", floor=3)
        cand = FakeClassroom(building="Б", floor=1, capacity=30)
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, None, 0)
        building_items = [b for b in breakdown if b["factor"] == "building_penalty"]
        assert building_items[0]["value"] > 0

    def test_floor_diff_penalty(self):
        orig = FakeClassroom(building="А", floor=3)
        cand = FakeClassroom(building="А", floor=5, capacity=30)
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, None, 0)
        floor_items = [b for b in breakdown if b["factor"] == "floor_penalty"]
        assert floor_items[0]["value"] == 2.0

    def test_capacity_over_penalty(self):
        orig = FakeClassroom(building="А", floor=3, capacity=30)
        cand = FakeClassroom(building="А", floor=3, capacity=100)
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, None, 0)
        over_items = [b for b in breakdown if "capacity_over" in b["factor"]]
        assert over_items and over_items[0]["value"] > 0

    def test_capacity_under_penalty(self):
        orig = FakeClassroom(building="А", floor=3, capacity=30)
        cand = FakeClassroom(building="А", floor=3, capacity=20)
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, None, 0)
        under_items = [b for b in breakdown if "capacity_under" in b["factor"]]
        assert under_items and under_items[0]["value"] > 0

    def test_type_mismatch_penalty(self):
        orig = FakeClassroom(room_type="lecture", capacity=100)
        cand = FakeClassroom(room_type="practice", capacity=100)
        cost, breakdown = compute_cost(cand, orig, 80, "lecture", True, None, 0)
        type_items = [b for b in breakdown if b["factor"] == "type_mismatch"]
        assert type_items[0]["value"] > 0

    def test_daily_load_penalty(self):
        orig = FakeClassroom(building="А", floor=3)
        cand = FakeClassroom(building="А", floor=3, capacity=30)
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, None, 2)
        load_items = [b for b in breakdown if b["factor"] == "daily_load"]
        assert load_items[0]["value"] > 0

    def test_no_original_classroom(self):
        cand = FakeClassroom(building="А", floor=3, capacity=30)
        cost, breakdown = compute_cost(cand, None, 25, "practice", False, None, 0)
        assert cost >= 0

    def test_equipment_missing_penalty(self):
        orig = FakeClassroom(building="А", floor=3)
        cand = FakeClassroom(building="А", floor=3, capacity=30, equipment=["whiteboard"])
        disc = FakeDiscipline(required_equipment=["projector", "pc"])
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, disc, 0)
        equip_items = [b for b in breakdown if "equipment" in b["factor"] and b["value"] > 0]
        assert equip_items

    def test_total_cost_is_sum(self):
        orig = FakeClassroom(building="А", floor=3, capacity=30)
        cand = FakeClassroom(building="Б", floor=5, capacity=50)
        cost, breakdown = compute_cost(cand, orig, 25, "practice", False, None, 0)
        from app.config.assignment_weights import W_BUILDING, W_FLOOR, W_CAPACITY
        expected_sum = sum(b["value"] for b in breakdown)
        assert abs(cost - expected_sum) < 0.01
