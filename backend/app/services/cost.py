from __future__ import annotations
from datetime import date

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Classroom, Discipline, LessonInstance, LessonStatus
from app.core.config import settings
from app.config.assignment_weights import DEFAULT_EQUIPMENT_BY_TYPE


def compute_cost(
    classroom: Classroom,
    original_classroom: Classroom | None,
    required_capacity: int,
    lesson_type: str,
    is_type_fallback: bool,
    discipline: Discipline | None,
    daily_load: int,
) -> tuple[float, list[dict]]:
    breakdown = []

    building_penalty = 0.0
    if original_classroom and classroom.building != original_classroom.building:
        building_penalty = settings.BUILDING_PENALTY
    breakdown.append({
        "factor": "building_penalty",
        "value": building_penalty,
        "comment": f"Тот же корпус ({classroom.building})" if building_penalty == 0 else f"Другой корпус ({classroom.building}, исходный {original_classroom.building if original_classroom else '?'})",
    })

    floor_penalty = 0.0
    if original_classroom and classroom.floor is not None and original_classroom.floor is not None:
        floor_penalty = abs(classroom.floor - original_classroom.floor) * settings.FLOOR_PENALTY
    breakdown.append({
        "factor": "floor_penalty",
        "value": floor_penalty,
        "comment": f"Разница этажей: {abs((classroom.floor or 0) - (original_classroom.floor or 0))}" if floor_penalty > 0 else "Тот же этаж",
    })

    capacity_penalty = 0.0
    if classroom.capacity is not None:
        if classroom.capacity < required_capacity:
            capacity_penalty = (required_capacity - classroom.capacity) * settings.UNDER_PENALTY
            breakdown.append({
                "factor": "capacity_under",
                "value": capacity_penalty,
                "comment": f"Недобор мест: -{required_capacity - classroom.capacity}",
            })
        elif classroom.capacity > required_capacity:
            capacity_penalty = (classroom.capacity - required_capacity) * settings.OVER_PENALTY
            breakdown.append({
                "factor": "capacity_over",
                "value": capacity_penalty,
                "comment": f"Избыток мест: +{classroom.capacity - required_capacity}",
            })
        else:
            breakdown.append({"factor": "capacity_match", "value": 0, "comment": "Вместимость совпадает"})
    else:
        breakdown.append({"factor": "capacity_unknown", "value": 0, "comment": "Вместимость неизвестна"})

    type_mismatch = 0.0
    if is_type_fallback:
        type_mismatch = settings.TYPE_PENALTY
    breakdown.append({
        "factor": "type_mismatch",
        "value": type_mismatch,
        "comment": "Тип совпадает" if not is_type_fallback else f"Допустимое несовпадение типа ({classroom.room_type})",
    })

    equipment_penalty = 0.0
    required_equip = set()
    if discipline and discipline.required_equipment:
        required_equip = set(discipline.required_equipment)
    else:
        required_equip = set(DEFAULT_EQUIPMENT_BY_TYPE.get(lesson_type, []))

    if required_equip and classroom.equipment:
        missing = required_equip - set(classroom.equipment or [])
        equipment_penalty = len(missing) * settings.MISSING_EQUIPMENT_PENALTY
        if missing:
            breakdown.append({
                "factor": "equipment_missing",
                "value": equipment_penalty,
                "comment": f"Отсутствует оборудование: {', '.join(missing)}",
            })
        else:
            breakdown.append({"factor": "equipment_match", "value": 0, "comment": "Оборудование в наличии"})
    elif required_equip:
        equipment_penalty = len(required_equip) * settings.MISSING_EQUIPMENT_PENALTY
        breakdown.append({
            "factor": "equipment_missing",
            "value": equipment_penalty,
            "comment": "Нет данных об оборудовании аудитории",
        })
    else:
        breakdown.append({"factor": "equipment_not_required", "value": 0, "comment": "Оборудование не требуется"})

    load_penalty = daily_load * settings.LOAD_PENALTY
    breakdown.append({
        "factor": "daily_load",
        "value": load_penalty,
        "comment": f"В этот день в аудитории уже {daily_load} занятий" if daily_load > 0 else "Аудитория свободна в этот день",
    })

    total = (
        settings.W_BUILDING * building_penalty
        + settings.W_FLOOR * floor_penalty
        + settings.W_CAPACITY * capacity_penalty
        + settings.W_TYPE * type_mismatch
        + settings.W_EQUIPMENT * equipment_penalty
        + settings.W_DAILY_LOAD * load_penalty
    )

    return total, breakdown


async def get_daily_load(session: AsyncSession, classroom_id: int, target_date: date) -> int:
    stmt = select(func.count()).where(
        LessonInstance.classroom_id == classroom_id,
        LessonInstance.date == target_date,
        LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
    )
    result = await session.execute(stmt)
    return result.scalar() or 0
