#!/usr/bin/env python3
"""The weekly Pennsylvania job adds only visits newer than the ones already read."""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))

from pa_dhs_inspections_scraper import unread_findings  # noqa: E402

LISTED = [{"inspection_date": date(2026, 9, 1)}, {"inspection_date": date(2026, 11, 2)}, {"inspection_date": date(2027, 1, 2)}]


def test_home_already_read_gets_only_newer_visits() -> None:
    assert unread_findings({"read_through": date(2026, 11, 2)}, LISTED) == LISTED[2:]


def test_other_homes_keep_every_visit() -> None:
    assert unread_findings({"read_through": None}, LISTED) == LISTED
    assert unread_findings({}, LISTED) == LISTED


if __name__ == "__main__":
    test_home_already_read_gets_only_newer_visits()
    test_other_homes_keep_every_visit()
    print("ok")
