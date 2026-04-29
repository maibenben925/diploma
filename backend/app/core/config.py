from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/auditory_fund"
    ADMIN_TOKEN: str = "changeme"
    ICAL_BASE_URL: str = "https://schedule.misis.club/api/ical/group"
    GROUP_CODES: list[str] = []
    HORIZON_WEEKS: int = 16
    TIMEZONE: str = "Europe/Moscow"
    TIME_TOLERANCE_MIN: int = 5
    LOG_LEVEL: str = "INFO"

    BUILDING_FLOOR_DIGITS: dict[str, int] = {
        "А": 1,
        "Б": 2,
        "В": 1,
        "Г": 1,
        "Л": 1,
    }

    NO_ASSIGNMENT_COST: float = 1e6
    NEIGHBOR_DISTANCE: int = 2
    MIN_SPLIT_CAPACITY: int = 40
    SMALL_LOAD_RATIO: float = 0.4
    BOOKING_DRAFT_TTL_MIN: int = 15
    TOLERANCE: float = 0.1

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


settings = Settings()
