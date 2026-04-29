import pytest
from app.services.candidates import is_type_compatible


class TestTypeCompatibility:
    def test_practice_in_practice(self):
        ok, fallback = is_type_compatible("practice", "practice")
        assert ok and not fallback

    def test_practice_in_lab(self):
        ok, fallback = is_type_compatible("practice", "lab")
        assert ok and not fallback

    def test_lecture_in_lecture(self):
        ok, fallback = is_type_compatible("lecture", "lecture")
        assert ok and not fallback

    def test_lecture_in_practice_fallback(self):
        ok, fallback = is_type_compatible("lecture", "practice")
        assert ok and fallback

    def test_lecture_in_lab_forbidden(self):
        ok, fallback = is_type_compatible("lecture", "lab")
        assert not ok

    def test_lab_in_lab(self):
        ok, fallback = is_type_compatible("lab", "lab")
        assert ok and not fallback

    def test_lab_in_practice_forbidden(self):
        ok, fallback = is_type_compatible("lab", "practice")
        assert not ok
