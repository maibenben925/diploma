import pytest


class TestPairSlots:
    def test_pair_slots_definition(self):
        from app.services.ical_importer import PAIR_SLOTS
        assert len(PAIR_SLOTS) == 7
        assert 1 in PAIR_SLOTS
        assert 7 in PAIR_SLOTS
        assert PAIR_SLOTS[1] == ("09:00", "10:35")
        assert PAIR_SLOTS[7] == ("19:35", "21:00")

    def test_pair_start_times(self):
        from app.services.ical_importer import PAIR_START_TIMES
        assert PAIR_START_TIMES[1] == "09:00"
        assert PAIR_START_TIMES[4] == "14:30"
