#!/usr/bin/env python3
"""Missouri same-day duplicate guard.

The flag is off unless a run asks for it. Off, every fixture inserts, because
two event ids on the same day are two visits until someone proves a copy.
These tests use the fixture JSON and a fake cursor. They do not connect.
"""

from __future__ import annotations

import json
import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO
from pathlib import Path
from typing import Any
from unittest.mock import patch

from scrapers import mo_inspections_ingest as ingest
from scrapers.inspection_dedupe import mo_find_duplicate

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "mo_dedupe" / "mo_dedupe_cases.json"


def _cases() -> list[dict[str, Any]]:
    return json.loads(FIXTURE.read_text())["cases"]


def _wants_skip(label: str) -> bool:
    return label.startswith("skip")


class _Cursor:
    def __init__(self, log: list[str]) -> None:
        self.log = log
        self.sql = ""

    def __enter__(self) -> _Cursor:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def execute(self, sql: str, _params: object = None) -> None:
        self.sql = " ".join(sql.split())
        self.log.append(self.sql)

    def executemany(self, sql: str, _params: object = None) -> None:
        self.log.append(" ".join(sql.split()))

    def fetchall(self) -> list[dict[str, Any]]:
        if "FROM facilities" in self.sql:
            return [{"external_id": "100", "id": "fac-1"}]
        return []

    def fetchone(self) -> dict[str, Any] | None:
        compact = self.sql.lower()
        if "returning" in compact:
            return {"id": "insp-1"}
        if "mo_source_rows" in compact:
            return {"n": 0}
        if "from deficiencies" in compact:
            return {"n": 0}
        if "count(" in compact:
            return {"n": 1}
        return None


class _Conn:
    def __init__(self, log: list[str]) -> None:
        self.log = log

    def __enter__(self) -> _Conn:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def cursor(self) -> _Cursor:
        return _Cursor(self.log)

    def transaction(self) -> _Conn:
        return self


class MissouriDedupeGuardTests(unittest.TestCase):
    def test_fixture_cases_follow_the_flags(self) -> None:
        """Class B skips only with the flag on. Zero-finding pairs need the second flag too."""
        for case in _cases():
            event = case["new_event_from_oct31_workbook_row"]
            existing = [case["existing_jun29_row"]]
            off = mo_find_duplicate(event, existing)
            zero_only = mo_find_duplicate(
                event,
                existing,
                include_zero_findings=True,
            )
            on = mo_find_duplicate(event, existing, skip_same_day=True)
            both = mo_find_duplicate(
                event,
                existing,
                skip_same_day=True,
                include_zero_findings=True,
            )
            self.assertIsNone(off, case["case_id"])
            self.assertIsNone(zero_only, case["case_id"])
            if _wants_skip(case["expected_flag_on"]):
                self.assertIsNotNone(on, case["case_id"])
                assert on is not None
                self.assertEqual(on[0], "MO_same_day_same_findings", case["case_id"])
            else:
                self.assertIsNone(on, case["case_id"])
            if _wants_skip(case["expected_zero_finding_flag_on"]):
                self.assertIsNotNone(both, case["case_id"])
            else:
                self.assertIsNone(both, case["case_id"])

    def test_default_run_does_not_call_the_guard(self) -> None:
        """A normal ingest still writes the event. The guard stays out of that path."""
        event = {
            "event_id": "NEW1",
            "facility_number": "100",
            "facility_id_raw": "100N",
            "facility_type": "RCF",
            "event_date": date(2024, 1, 2),
            "survey_category": "STATE LICENSURE",
            "inspection_type": "routine",
            "is_complaint": False,
            "deficiencies": [],
        }
        log: list[str] = []

        def connect(*_args: object, **_kwargs: object) -> _Conn:
            return _Conn(log)

        output = StringIO()
        with (
            patch.object(ingest, "load_env"),
            patch.object(ingest, "load_excel", return_value=[(2, {})]),
            patch.object(
                ingest,
                "assemble",
                return_value={"events": [event], "ledger": []},
            ),
            patch.object(ingest, "database_url", return_value="postgresql://unused"),
            patch.object(ingest.psycopg, "connect", side_effect=connect),
            patch.object(ingest.inspection_dedupe, "mo_find_duplicate") as guard,
            redirect_stdout(output),
        ):
            ingest.run(Path("unused.xlsx"), False)

        guard.assert_not_called()
        joined = "\n".join(log)
        self.assertIn("INSERT INTO inspections", joined)
        self.assertNotIn("survey_category", joined)
        self.assertNotIn("same-day duplicates", output.getvalue())


if __name__ == "__main__":
    unittest.main()
