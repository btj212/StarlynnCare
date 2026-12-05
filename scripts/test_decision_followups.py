"""The follow-up after a records or tour request must not invent a score or a future inspection."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.decision_followups import address_blocked, follow_up_note


class DecisionFollowupTests(unittest.TestCase):
    def test_a_california_records_note_explains_the_optional_inspection_email(self) -> None:
        note = follow_up_note("records_email", "Harbor House", "CA")
        assert note is not None
        self.assertNotIn("score", note["summary"].lower())
        self.assertIn("not a score", note["details"])
        self.assertIn("after that state's check finishes", note["details"])

    def test_missouri_and_colorado_do_not_promise_a_later_inspection_email(self) -> None:
        for code in ("MO", "CO"):
            note = follow_up_note("records_email", "Plain Home", code)
            assert note is not None
            self.assertIn("does not email when a new inspection is posted", note["details"])
            self.assertNotIn("check finishes", note["details"])

    def test_a_hidden_texas_page_is_not_emailed(self) -> None:
        self.assertIsNone(follow_up_note("records_email", "San Antonio Home", "TX"))
        self.assertIsNone(follow_up_note("tour_pack", "San Antonio Home", "TX"))

    def test_a_tour_note_is_not_a_rating(self) -> None:
        note = follow_up_note("tour_pack", "Harbor House", "WA")
        assert note is not None
        self.assertIn("not a rating", note["details"])

    def test_other_products_are_not_this_note(self) -> None:
        self.assertIsNone(follow_up_note("facility_watch", "Harbor House", "CA"))
        self.assertIsNone(follow_up_note("monthly_update", "Harbor House", "CA"))

    def test_ned_is_blocked(self) -> None:
        self.assertTrue(address_blocked("NedBerke@gmail.com"))
        self.assertFalse(address_blocked("family@example.com"))


if __name__ == "__main__":
    unittest.main()
