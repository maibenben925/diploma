import pytest
from app.db.models.teacher import normalize_name


class TestTeacherNormalization:
    def test_simple_name(self):
        assert normalize_name("Иванов И. И.") == "иванов и. и."

    def test_extra_spaces(self):
        assert normalize_name("  Иванов   И.И.  ") == "иванов и.и."

    def test_cyrillic(self):
        result = normalize_name("Зосимов С. О.")
        assert result == "зосимов с. о."
