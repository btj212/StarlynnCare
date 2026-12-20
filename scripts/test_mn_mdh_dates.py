"""MN visit dates: MDH's resolvedDate can fall long after the report is posted.

Why it matters: the visit date drives "newest inspection", the 12- and
36-month windows and each home's timeline. A complaint concluded in
February 2025 was stored as October 2026 because resolvedDate moved when
MDH closed the case, so the home looked recently investigated when it was not.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers.mn_mdh_to_bundle import build_inspection_entry  # noqa: E402


def _entry(resolved: str | None, inserted: str | None) -> dict:
    return build_inspection_entry(
        {"resolvedDate": resolved, "insertDate": inserted, "nbr": "X1", "link": "https://example.test/X1.pdf"},
        "complaint",
    )


class MnVisitDateTest(unittest.TestCase):
    def test_resolved_before_posting_is_the_visit_date(self) -> None:
        # The usual case: the survey ends, the report posts about a month later.
        self.assertEqual(_entry("11/02/2026", "12/01/2026")["inspection_date"], "2026-11-02")

    def test_resolved_after_posting_is_capped_at_posting(self) -> None:
        # Report concluded 2025-02-18, posted 2025-03-11, resolvedDate 2026-10-28.
        e = _entry("10/28/2026", "03/11/2025")
        self.assertEqual(e["inspection_date"], "2025-03-11")
        # The raw MDH dates are kept as published.
        self.assertEqual(e["raw_data"]["resolved_date"], "2026-10-28")
        self.assertEqual(e["raw_data"]["insert_date"], "2025-03-11")

    def test_future_resolved_date_never_becomes_the_visit_date(self) -> None:
        self.assertEqual(_entry("12/21/2026", "12/17/2026")["inspection_date"], "2026-12-17")

    def test_missing_dates_fall_back(self) -> None:
        self.assertEqual(_entry(None, "12/17/2026")["inspection_date"], "2026-12-17")
        self.assertEqual(_entry("12/01/2026", None)["inspection_date"], "2026-12-01")
        self.assertEqual(_entry(None, None)["inspection_date"], "")


if __name__ == "__main__":
    unittest.main()
