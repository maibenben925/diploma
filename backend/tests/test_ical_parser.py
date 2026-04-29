import pytest
from app.services.ical_importer import parse_summary, map_time_to_pair, PAIR_SLOTS
from app.db.models import LessonType


class TestParseSummary:
    def test_valid_summary_with_single_teacher(self):
        name, lt, teachers = parse_summary("Математика (Практические) [Иванов И. И.]")
        assert name == "Математика"
        assert lt == LessonType.practice
        assert teachers == ["Иванов И. И."]

    def test_valid_summary_with_multiple_teachers(self):
        name, lt, teachers = parse_summary("Физика (Лекции) [Петров П. П.; Сидоров С. С.]")
        assert name == "Физика"
        assert lt == LessonType.lecture
        assert teachers == ["Петров П. П.", "Сидоров С. С."]

    def test_valid_summary_lab(self):
        name, lt, teachers = parse_summary("Программирование (Лабораторные) [Зосимов С. О.]")
        assert lt == LessonType.lab

    def test_invalid_summary(self):
        name, lt, teachers = parse_summary("Some random text")
        assert name == "Some random text"
        assert lt == LessonType.practice
        assert teachers == []

    def test_unknown_type_defaults_to_practice(self):
        name, lt, teachers = parse_summary("Философия (Семинар) [Иванов И. И.]")
        assert lt == LessonType.practice


class TestMapTimeToPair:
    def test_exact_pair_start(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Moscow")
        dt = datetime(2026, 4, 20, 9, 0, tzinfo=tz)
        pair, non_standard = map_time_to_pair(dt)
        assert pair == 1
        assert not non_standard

    def test_within_tolerance(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Moscow")
        dt = datetime(2026, 4, 20, 8, 58, tzinfo=tz)
        pair, non_standard = map_time_to_pair(dt)
        assert pair == 1
        assert not non_standard

    def test_upper_tolerance(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Moscow")
        dt = datetime(2026, 4, 20, 9, 5, tzinfo=tz)
        pair, non_standard = map_time_to_pair(dt)
        assert pair == 1
        assert not non_standard

    def test_beyond_tolerance(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Moscow")
        dt = datetime(2026, 4, 20, 9, 7, tzinfo=tz)
        pair, non_standard = map_time_to_pair(dt)
        assert non_standard

    def test_pair_2_start(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Moscow")
        dt = datetime(2026, 4, 20, 10, 50, tzinfo=tz)
        pair, non_standard = map_time_to_pair(dt)
        assert pair == 2
        assert not non_standard

    def test_non_standard_time(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Europe/Moscow")
        dt = datetime(2026, 4, 20, 7, 30, tzinfo=tz)
        pair, non_standard = map_time_to_pair(dt)
        assert non_standard
