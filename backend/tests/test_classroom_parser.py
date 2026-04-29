import pytest
from app.db.models.classroom import parse_classroom_number


class TestClassroomParser:
    def test_simple_number(self):
        building, floor = parse_classroom_number("А-321")
        assert building == "А"
        assert floor == 3

    def test_multi_digit_floor(self):
        building, floor = parse_classroom_number("Б-1115")
        assert building == "Б"
        assert floor == 11

    def test_single_digit_floor(self):
        building, floor = parse_classroom_number("В-201")
        assert building == "В"
        assert floor == 2

    def test_latin_letter(self):
        building, floor = parse_classroom_number("L-101")
        assert building == "L"
        assert floor == 1
