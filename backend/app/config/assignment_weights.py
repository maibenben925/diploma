from __future__ import annotations
BUILDING_PENALTY: float = 10.0
FLOOR_PENALTY: float = 1.0
UNDER_PENALTY: float = 5.0
OVER_PENALTY: float = 0.3
TYPE_PENALTY: float = 3.0
MISSING_EQUIPMENT_PENALTY: float = 4.0
LOAD_PENALTY: float = 0.5
SPLIT_PENALTY: float = 8.0
SWAP_PENALTY: float = 12.0

W_BUILDING: float = 1.0
W_FLOOR: float = 1.0
W_CAPACITY: float = 1.0
W_TYPE: float = 1.0
W_EQUIPMENT: float = 1.0
W_DAILY_LOAD: float = 1.0

DEFAULT_EQUIPMENT_BY_TYPE: dict[str, list[str]] = {
    "lecture": ["projector", "whiteboard"],
    "practice": ["whiteboard"],
    "lab": ["pc"],
}
