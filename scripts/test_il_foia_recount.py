"""Tests for scrapers/il_foia_recount.py.

The recount replaces Illinois citation rows on the live site, so it must only
touch visits whose stored rows differ from the cell, and it must never write
without the reviewed change count.
"""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers import il_foia_recount as recount  # noqa: E402

X = "_x000D_\n"


def _row(tags: str, stored_count: int | None, stored_codes: list[str]) -> dict:
    return {
        "inspection_id": "insp-1",
        "source_event_id": "00170000",
        "stored_count": stored_count,
        "publishable": True,
        "tags": tags,
        "stored_codes": stored_codes,
    }


class PlanTests(unittest.TestCase):
    def test_a_none_cell_with_a_false_citation_goes_to_zero(self) -> None:
        # IDPH wrote none; the old parser stored one placeholder citation.
        plan = recount.plan_visit(_row("180127" + X + "NONE", 1, ["IL-00170000-1"]))
        self.assertIsNotNone(plan)
        self.assertEqual(plan["new_count"], 0)
        self.assertEqual(plan["citations"], [])
        self.assertEqual(recount.bucket(plan), "citations to zero")

    def test_a_visit_already_matching_is_left_alone(self) -> None:
        plan = recount.plan_visit(_row("295.4010 a) 1), T2, $500", 1, ["295.4010"]))
        self.assertIsNone(plan)

    def test_old_format_codes_are_rewritten_even_when_the_count_holds(self) -> None:
        plan = recount.plan_visit(_row("295.4010 a) 1), T2, $500", 1, ["295.4010 a) 1)"]))
        self.assertIsNotNone(plan)
        self.assertEqual(recount.bucket(plan), "same count, rows corrected")

    def test_a_note_without_a_rule_or_none_becomes_unknown(self) -> None:
        plan = recount.plan_visit(_row("SEE ATTACHED", 1, ["IL-00170000-1"]))
        self.assertIsNotNone(plan)
        self.assertIsNone(plan["new_count"])
        self.assertEqual(recount.bucket(plan), "becomes unknown")


class GuardTests(unittest.TestCase):
    def test_write_without_a_confirmed_count_exits_before_the_database(self) -> None:
        buffer = io.StringIO()
        with redirect_stderr(buffer):
            self.assertEqual(recount.main(["--write"]), 2)
        self.assertIn("--confirm-changes", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
