from __future__ import annotations
import numpy as np
from scipy.optimize import linear_sum_assignment
from typing import Sequence

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import (
    Classroom, LessonInstance, LessonTemplate, LessonTemplateGroup,
    LessonTemplateTeacher, Group, Discipline,
    LessonStatus, LessonType, IncidentClassroom,
)
from app.services.candidates import get_free_classrooms, get_required_capacity, get_lesson_type, get_original_classroom, is_type_compatible
from app.services.cost import compute_cost, get_daily_load
from app.schemas.recommendation import RecommendationResult, CostBreakdownItem, AlternativeAssignment


async def recommend_assignments(
    session: AsyncSession,
    lesson_ids: list[int],
) -> list[RecommendationResult]:
    results: list[RecommendationResult] = []

    if not lesson_ids:
        return results

    stmt = select(LessonInstance).where(LessonInstance.id.in_(lesson_ids))
    result = await session.execute(stmt)
    lessons = list(result.scalars().all())

    lesson_data = []
    all_candidate_classrooms = set()

    for lesson in lessons:
        lt = await get_lesson_type(session, lesson)
        rc = await get_required_capacity(session, lesson)
        orig_classroom = await get_original_classroom(session, lesson)

        template_stmt = select(LessonTemplate).where(LessonTemplate.id == lesson.template_id)
        tpl_result = await session.execute(template_stmt)
        template = tpl_result.scalar_one_or_none()

        discipline = None
        if template:
            disc_stmt = select(Discipline).where(Discipline.id == template.discipline_id)
            disc_result = await session.execute(disc_stmt)
            discipline = disc_result.scalar_one_or_none()

        candidates = await get_free_classrooms(
            session, lesson.date, lesson.pair_number, lt, rc
        )

        candidate_dicts = []
        for classroom, is_fallback in candidates:
            daily_load = await get_daily_load(session, classroom.id, lesson.date)
            cost_val, breakdown = compute_cost(
                classroom, orig_classroom, rc, lt, is_fallback, discipline, daily_load
            )
            candidate_dicts.append({
                "classroom": classroom,
                "cost": cost_val,
                "breakdown": breakdown,
                "is_fallback": is_fallback,
            })
            all_candidate_classrooms.add(classroom.id)

        lesson_data.append({
            "lesson": lesson,
            "lesson_type": lt,
            "required_capacity": rc,
            "original_classroom": orig_classroom,
            "discipline": discipline,
            "candidates": candidate_dicts,
        })

    if not lesson_data:
        return results

    n = len(lesson_data)
    all_classroom_ids = list(all_candidate_classrooms)
    m = len(all_classroom_ids)

    if m == 0:
        for ld in lesson_data:
            results.append(RecommendationResult(
                lesson_id=ld["lesson"].id,
                assignment_type="none",
                suggested_classroom_id=None,
                total_cost=0,
                breakdown=[],
                alternatives=[],
            ))
        return results

    k = max(n, m)
    cost_matrix = np.full((k, k), 1e9, dtype=np.float64)

    for i, ld in enumerate(lesson_data):
        for cand in ld["candidates"]:
            cid = cand["classroom"].id
            j = all_classroom_ids.index(cid)
            cost_matrix[i][j] = cand["cost"]

        for j in range(m, k):
            cost_matrix[i][j] = settings.NO_ASSIGNMENT_COST

    for i in range(n, k):
        for j in range(k):
            cost_matrix[i][j] = 0

    row_ind, col_ind = linear_sum_assignment(cost_matrix)

    assignment_map = {}
    for r, c in zip(row_ind, col_ind):
        if r < n:
            assignment_map[r] = c

    for i, ld in enumerate(lesson_data):
        assigned_col = assignment_map.get(i)

        if assigned_col is None or assigned_col >= m:
            results.append(RecommendationResult(
                lesson_id=ld["lesson"].id,
                assignment_type="none",
                suggested_classroom_id=None,
                total_cost=0,
                breakdown=[],
                alternatives=[],
            ))
            continue

        assigned_cid = all_classroom_ids[assigned_col]
        best_cand = None
        for cand in ld["candidates"]:
            if cand["classroom"].id == assigned_cid:
                best_cand = cand
                break

        if best_cand is None:
            results.append(RecommendationResult(
                lesson_id=ld["lesson"].id,
                assignment_type="none",
                suggested_classroom_id=None,
                total_cost=0,
                breakdown=[],
                alternatives=[],
            ))
            continue

        sorted_candidates = sorted(ld["candidates"], key=lambda c: c["cost"])
        alternatives = []
        for cand in sorted_candidates[1:4]:
            alternatives.append(AlternativeAssignment(
                classroom_id=cand["classroom"].id,
                total_cost=cand["cost"],
                short_reason=_short_reason(cand["breakdown"]),
            ))

        results.append(RecommendationResult(
            lesson_id=ld["lesson"].id,
            assignment_type="direct",
            suggested_classroom_id=assigned_cid,
            total_cost=best_cand["cost"],
            breakdown=[CostBreakdownItem(**item) for item in best_cand["breakdown"]],
            alternatives=alternatives,
        ))

    return results


def _short_reason(breakdown: list[dict]) -> str:
    significant = [b for b in breakdown if b["value"] > 0]
    if not significant:
        return "Оптимальный вариант"
    return ", ".join(b["comment"] for b in significant[:3])
