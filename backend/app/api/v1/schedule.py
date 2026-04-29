from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db
from app.db.models import (
    Classroom, LessonInstance, LessonTemplate, LessonTemplateTeacher,
    LessonTemplateGroup, Teacher, Group, Discipline, Incident,
    IncidentClassroom, IncidentStatus, Booking, BookingStatus, LessonStatus,
)
from app.schemas.schedule import (
    ScheduleGridResponse, PairSlot, ClassroomInfo, Cell, CellLesson, DayInfo,
)

router = APIRouter(prefix="/schedule", tags=["schedule"])

PAIR_SLOTS = [
    PairSlot(number=1, start="09:00", end="10:35"),
    PairSlot(number=2, start="10:50", end="12:25"),
    PairSlot(number=3, start="12:40", end="14:15"),
    PairSlot(number=4, start="14:30", end="16:05"),
    PairSlot(number=5, start="16:20", end="17:55"),
    PairSlot(number=6, start="18:00", end="19:25"),
    PairSlot(number=7, start="19:35", end="21:00"),
]


@router.get("/grid", response_model=ScheduleGridResponse)
async def get_schedule_grid(
    date_from: date = Query(...),
    date_to: date = Query(...),
    building: Optional[str] = Query(None),
    classroom_ids: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    classroom_stmt = select(Classroom)
    if building:
        classroom_stmt = classroom_stmt.where(Classroom.building == building)
    if classroom_ids:
        ids = [int(x) for x in classroom_ids.split(",") if x.strip().isdigit()]
        if ids:
            classroom_stmt = classroom_stmt.where(Classroom.id.in_(ids))
    classroom_result = await db.execute(classroom_stmt)
    classrooms = list(classroom_result.scalars().all())
    classroom_map = {c.id: c for c in classrooms}
    classroom_id_set = set(classroom_map.keys())

    lesson_stmt = select(LessonInstance).where(
        and_(
            LessonInstance.date >= date_from,
            LessonInstance.date <= date_to,
            LessonInstance.classroom_id.in_(classroom_id_set),
        )
    )
    lesson_result = await db.execute(lesson_stmt)
    lessons = list(lesson_result.scalars().all())

    template_ids = list(set(l.template_id for l in lessons))
    template_map = {}
    if template_ids:
        tpl_stmt = select(LessonTemplate).where(LessonTemplate.id.in_(template_ids))
        tpl_result = await db.execute(tpl_stmt)
        for tpl in tpl_result.scalars().all():
            template_map[tpl.id] = tpl

    discipline_ids = list(set(t.discipline_id for t in template_map.values() if t))
    discipline_map = {}
    if discipline_ids:
        disc_stmt = select(Discipline).where(Discipline.id.in_(discipline_ids))
        disc_result = await db.execute(disc_stmt)
        for d in disc_result.scalars().all():
            discipline_map[d.id] = d

    teacher_links = {}
    if template_ids:
        tl_stmt = select(LessonTemplateTeacher).where(
            LessonTemplateTeacher.template_id.in_(template_ids)
        )
        tl_result = await db.execute(tl_stmt)
        for tl in tl_result.scalars().all():
            teacher_links.setdefault(tl.template_id, []).append(tl.teacher_id)

    all_teacher_ids = list(set(tid for tids in teacher_links.values() for tid in tids))
    teacher_map = {}
    if all_teacher_ids:
        t_stmt = select(Teacher).where(Teacher.id.in_(all_teacher_ids))
        t_result = await db.execute(t_stmt)
        for t in t_result.scalars().all():
            teacher_map[t.id] = t

    group_links = {}
    if template_ids:
        gl_stmt = select(LessonTemplateGroup).where(
            LessonTemplateGroup.template_id.in_(template_ids)
        )
        gl_result = await db.execute(gl_stmt)
        for gl in gl_result.scalars().all():
            group_links.setdefault(gl.template_id, []).append(gl.group_id)

    all_group_ids = list(set(gid for gids in group_links.values() for gid in gids))
    group_map = {}
    if all_group_ids:
        g_stmt = select(Group).where(Group.id.in_(all_group_ids))
        g_result = await db.execute(g_stmt)
        for g in g_result.scalars().all():
            group_map[g.id] = g

    incident_stmt = select(Incident).where(
        and_(
            Incident.status == IncidentStatus.active,
        )
    )
    incident_result = await db.execute(incident_stmt)
    active_incidents = list(incident_result.scalars().all())

    incident_classroom_map = {}
    for inc in active_incidents:
        ic_stmt = select(IncidentClassroom).where(IncidentClassroom.incident_id == inc.id)
        ic_result = await db.execute(ic_stmt)
        for ic in ic_result.scalars().all():
            incident_classroom_map.setdefault(ic.classroom_id, []).append(inc)

    booking_stmt = select(Booking).where(
        and_(
            Booking.date >= date_from,
            Booking.date <= date_to,
            Booking.status.in_([BookingStatus.confirmed, BookingStatus.draft]),
            Booking.classroom_id.in_(classroom_id_set),
        )
    )
    booking_result = await db.execute(booking_stmt)
    bookings = list(booking_result.scalars().all())

    booking_map = {}
    for b in bookings:
        for pn in (b.pair_numbers or []):
            booking_map[(b.classroom_id, b.date, pn)] = b

    lesson_by_slot = {}
    for l in lessons:
        key = (l.classroom_id, l.date, l.pair_number)
        lesson_by_slot[key] = l

    days = []
    current = date_from
    while current <= date_to:
        dow = current.weekday() + 1
        if 1 <= dow <= 5:
            cells = []
            for c in classrooms:
                for ps in PAIR_SLOTS:
                    key = (c.id, current, ps.number)
                    cell_lesson = None
                    cell_incident = None
                    cell_booking = None

                    li = lesson_by_slot.get(key)
                    if li and li.classroom_id in classroom_id_set:
                        tpl = template_map.get(li.template_id)
                        disc_name = None
                        lt = None
                        teacher_names = []
                        group_codes = []
                        if tpl:
                            disc = discipline_map.get(tpl.discipline_id)
                            disc_name = disc.name if disc else None
                            lt = tpl.lesson_type.value if tpl.lesson_type else None
                            for tid in teacher_links.get(tpl.id, []):
                                t = teacher_map.get(tid)
                                if t:
                                    teacher_names.append(t.full_name)
                            for gid in group_links.get(tpl.id, []):
                                g = group_map.get(gid)
                                if g:
                                    group_codes.append(g.code)

                        cell_lesson = CellLesson(
                            id=li.id,
                            discipline=disc_name,
                            lesson_type=lt,
                            teachers=teacher_names,
                            groups=group_codes,
                            status=li.status.value,
                            was_moved=li.status == LessonStatus.moved,
                        )

                    inc_list = incident_classroom_map.get(c.id, [])
                    for inc in inc_list:
                        if inc.starts_at.date() <= current <= inc.ends_at.date():
                            cell_incident = {"id": inc.id, "reason": inc.reason.value}
                            break

                    b = booking_map.get(key)
                    if b:
                        cell_booking = {"id": b.id, "title": b.title}

                    cells.append(Cell(
                        classroom_id=c.id,
                        pair_number=ps.number,
                        lesson=cell_lesson,
                        incident=cell_incident,
                        booking=cell_booking,
                    ))

            days.append(DayInfo(date=current, day_of_week=dow, cells=cells))
        current += __import__("datetime").timedelta(days=1)

    return ScheduleGridResponse(
        date_from=date_from,
        date_to=date_to,
        pair_slots=PAIR_SLOTS,
        classrooms=[
            ClassroomInfo(id=c.id, number=c.number, capacity=c.capacity, building=c.building, floor=c.floor)
            for c in classrooms
        ],
        days=days,
    )


@router.get("/lessons")
async def list_lessons(
    date: Optional[date] = Query(None),
    pair_number: Optional[int] = Query(None),
    classroom_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    teacher_id: Optional[int] = Query(None),
    group_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(LessonInstance)

    if date:
        stmt = stmt.where(LessonInstance.date == date)
    if pair_number:
        stmt = stmt.where(LessonInstance.pair_number == pair_number)
    if classroom_id:
        stmt = stmt.where(LessonInstance.classroom_id == classroom_id)
    if status:
        stmt = stmt.where(LessonInstance.status == LessonStatus(status))

    if teacher_id or group_id:
        sub_tpl_ids = set()

        if teacher_id:
            tl_stmt = select(LessonTemplateTeacher.template_id).where(
                LessonTemplateTeacher.teacher_id == teacher_id
            )
            tl_result = await db.execute(tl_stmt)
            sub_tpl_ids.update(tl_result.scalars().all())

        if group_id:
            gl_stmt = select(LessonTemplateGroup.template_id).where(
                LessonTemplateGroup.group_id == group_id
            )
            gl_result = await db.execute(gl_stmt)
            sub_tpl_ids.update(gl_result.scalars().all())

        if sub_tpl_ids:
            stmt = stmt.where(LessonInstance.template_id.in_(sub_tpl_ids))
        else:
            return []

    stmt = stmt.order_by(LessonInstance.date, LessonInstance.pair_number).offset(offset).limit(limit)
    result = await db.execute(stmt)
    instances = list(result.scalars().all())

    response = []
    for li in instances:
        tpl_stmt = select(LessonTemplate).where(LessonTemplate.id == li.template_id)
        tpl_result = await db.execute(tpl_stmt)
        tpl = tpl_result.scalar_one_or_none()

        disc_name = None
        lt = None
        teacher_names = []
        group_codes = []

        if tpl:
            disc_stmt = select(Discipline).where(Discipline.id == tpl.discipline_id)
            disc_result = await db.execute(disc_stmt)
            disc = disc_result.scalar_one_or_none()
            disc_name = disc.name if disc else None
            lt = tpl.lesson_type.value if tpl.lesson_type else None

            tl_stmt2 = (
                select(Teacher.full_name)
                .join(LessonTemplateTeacher, LessonTemplateTeacher.teacher_id == Teacher.id)
                .where(LessonTemplateTeacher.template_id == tpl.id)
            )
            tl_result2 = await db.execute(tl_stmt2)
            teacher_names = list(tl_result2.scalars().all())

            gl_stmt2 = (
                select(Group.code)
                .join(LessonTemplateGroup, LessonTemplateGroup.group_id == Group.id)
                .where(LessonTemplateGroup.template_id == tpl.id)
            )
            gl_result2 = await db.execute(gl_stmt2)
            group_codes = list(gl_result2.scalars().all())

        cl_stmt = select(Classroom).where(Classroom.id == li.classroom_id) if li.classroom_id else None
        cl_number = None
        if cl_stmt:
            cl_result = await db.execute(cl_stmt)
            cl = cl_result.scalar_one_or_none()
            cl_number = cl.number if cl else None

        orig_number = None
        if li.original_classroom_id:
            oc_stmt = select(Classroom).where(Classroom.id == li.original_classroom_id)
            oc_result = await db.execute(oc_stmt)
            oc = oc_result.scalar_one_or_none()
            orig_number = oc.number if oc else None

        response.append({
            "id": li.id,
            "template_id": li.template_id,
            "date": str(li.date),
            "pair_number": li.pair_number,
            "classroom_id": li.classroom_id,
            "secondary_classroom_id": li.secondary_classroom_id,
            "original_classroom_id": li.original_classroom_id,
            "status": li.status.value,
            "incident_id": li.incident_id,
            "notes": li.notes,
            "non_standard_time": li.non_standard_time,
            "has_conflict": li.has_conflict,
            "discipline": disc_name,
            "lesson_type": lt,
            "teachers": teacher_names,
            "groups": group_codes,
            "classroom_number": cl_number,
            "original_classroom_number": orig_number,
        })

    return response


@router.get("/lessons/{lesson_id}")
async def get_lesson(lesson_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(LessonInstance).where(LessonInstance.id == lesson_id)
    result = await db.execute(stmt)
    li = result.scalar_one_or_none()
    if not li:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Lesson not found")

    return await _lesson_detail(db, li)


async def _lesson_detail(db: AsyncSession, li: LessonInstance) -> dict:
    tpl_stmt = select(LessonTemplate).where(LessonTemplate.id == li.template_id)
    tpl_result = await db.execute(tpl_stmt)
    tpl = tpl_result.scalar_one_or_none()

    disc_name = None
    lt = None
    teacher_names = []
    group_codes = []
    if tpl:
        disc_stmt = select(Discipline).where(Discipline.id == tpl.discipline_id)
        disc_result = await db.execute(disc_stmt)
        disc = disc_result.scalar_one_or_none()
        disc_name = disc.name if disc else None
        lt = tpl.lesson_type.value if tpl.lesson_type else None

        tl_stmt = (
            select(Teacher.full_name)
            .join(LessonTemplateTeacher, LessonTemplateTeacher.teacher_id == Teacher.id)
            .where(LessonTemplateTeacher.template_id == tpl.id)
        )
        tl_result = await db.execute(tl_stmt)
        teacher_names = list(tl_result.scalars().all())

        gl_stmt = (
            select(Group.code)
            .join(LessonTemplateGroup, LessonTemplateGroup.group_id == Group.id)
            .where(LessonTemplateGroup.template_id == tpl.id)
        )
        gl_result = await db.execute(gl_stmt)
        group_codes = list(gl_result.scalars().all())

    cl_number = None
    if li.classroom_id:
        cl_stmt = select(Classroom).where(Classroom.id == li.classroom_id)
        cl_result = await db.execute(cl_stmt)
        cl = cl_result.scalar_one_or_none()
        cl_number = cl.number if cl else None

    orig_number = None
    if li.original_classroom_id:
        oc_stmt = select(Classroom).where(Classroom.id == li.original_classroom_id)
        oc_result = await db.execute(oc_stmt)
        oc = oc_result.scalar_one_or_none()
        orig_number = oc.number if oc else None

    return {
        "id": li.id,
        "template_id": li.template_id,
        "date": str(li.date),
        "pair_number": li.pair_number,
        "classroom_id": li.classroom_id,
        "secondary_classroom_id": li.secondary_classroom_id,
        "original_classroom_id": li.original_classroom_id,
        "status": li.status.value,
        "incident_id": li.incident_id,
        "notes": li.notes,
        "non_standard_time": li.non_standard_time,
        "has_conflict": li.has_conflict,
        "discipline": disc_name,
        "lesson_type": lt,
        "teachers": teacher_names,
        "groups": group_codes,
        "classroom_number": cl_number,
        "original_classroom_number": orig_number,
    }
