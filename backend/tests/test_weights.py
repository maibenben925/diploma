import pytest
from app.config.assignment_weights import (
    BUILDING_PENALTY, FLOOR_PENALTY, UNDER_PENALTY, OVER_PENALTY,
    TYPE_PENALTY, MISSING_EQUIPMENT_PENALTY, LOAD_PENALTY,
    SPLIT_PENALTY, SWAP_PENALTY,
    W_BUILDING, W_FLOOR, W_CAPACITY, W_TYPE, W_EQUIPMENT, W_DAILY_LOAD,
)


class TestWeights:
    def test_all_positive(self):
        for w in [BUILDING_PENALTY, FLOOR_PENALTY, UNDER_PENALTY, OVER_PENALTY,
                  TYPE_PENALTY, MISSING_EQUIPMENT_PENALTY, LOAD_PENALTY,
                  SPLIT_PENALTY, SWAP_PENALTY,
                  W_BUILDING, W_FLOOR, W_CAPACITY, W_TYPE, W_EQUIPMENT, W_DAILY_LOAD]:
            assert w > 0

    def test_swap_penalty_greater_than_split(self):
        assert SWAP_PENALTY > SPLIT_PENALTY

    def test_building_penalty_major(self):
        assert BUILDING_PENALTY > TYPE_PENALTY
