#!/usr/bin/env python3
"""Oregon inspection ingest must not insert a visit that is already stored.

The 2026-12-06 run inserted 10,109 duplicates because complaint_id was left
null, so the unkeyed unique index did not see them as the May 17 rows (those
store the Event ID in complaint_id). A weekly re-run after those duplicates
are removed has to skip the same visits. These tests use an in-memory cursor
so they do not need Postgres.
"""

from __future__ import annotations

import csv
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scrapers.or_inspections_ingest import (  # noqa: E402
    INSP_INSERT_SQL,
    ingest,
    inspection_already_exists,
)

COLUMNS = [
    "Date",
    "Provider ID",
    "Name",
    "Type",
    "Event ID",
    "Inspection type(s)",
    "Deficiencies cited",
]
FACILITY_ID = "fac-1"
PROVIDER_ID = "OR-100"


def _csv_row(**overrides: str) -> dict[str, str]:
    row = {
        "Date": "05/17/2026",
        "Provider ID": PROVIDER_ID,
        "Name": "Test Home",
        "Type": "ALF",
        "Event ID": "",
        "Inspection type(s)": "Annual",
        "Deficiencies cited": "1",
    }
    row.update(overrides)
    return row


def _write_csv(directory: Path, rows: list[dict[str, str]]) -> Path:
    path = directory / "or_inspections.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _stored(
    *,
    complaint_id: str | None,
    inspection_date: date = date(2026, 5, 17),
    inspection_type: str = "standard",
    source_agency: str | None = "OR-ODHS",
    source_event_id: str | None = None,
    facility_id: str = FACILITY_ID,
    total_deficiency_count: int | None = None,
) -> dict[str, Any]:
    return {
        "facility_id": facility_id,
        "inspection_date": inspection_date,
        "inspection_type": inspection_type,
        "complaint_id": complaint_id,
        "source_agency": source_agency,
        "source_event_id": source_event_id,
        "is_complaint": False,
        "total_deficiency_count": total_deficiency_count,
        "source_url": None,
    }


def _identity(row: dict[str, Any]) -> tuple[Any, ...]:
    return (
        row["facility_id"],
        row["complaint_id"],
        row["source_agency"],
        row["source_event_id"],
        row["inspection_date"],
        row["inspection_type"],
        row["total_deficiency_count"],
    )


class _Cursor:
    def __init__(self, db: "_Db") -> None:
        self.db = db
        self.rowcount = 0
        self._rows: list[tuple[Any, ...]] = []

    def __enter__(self) -> "_Cursor":
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def execute(self, sql: str, params: Any = None) -> None:
        self.db.statements += 1
        text = " ".join(sql.split()).strip().lower()
        if text.startswith("rollback to savepoint"):
            self.db.rollback_savepoint()
            return
        if text.startswith("release savepoint"):
            self.db.release_savepoint()
            return
        if text.startswith("savepoint"):
            self.db.push_savepoint()
            return
        if "join facilities" in text and "from inspections" in text:
            state_code = params[0]
            self._rows = []
            if state_code == "OR":
                self._rows = [_identity(row) for row in self.db.inspections]
            self.rowcount = len(self._rows)
            return
        if "from facilities" in text and "external_id, id" in text:
            state_code = params[0]
            self._rows = list(self.db.facilities.items()) if state_code == "OR" else []
            self.rowcount = len(self._rows)
            return
        if "from facilities" in text:
            state_code, external_id = params
            facility_id = self.db.facilities.get(external_id) if state_code == "OR" else None
            self._rows = [(facility_id,)] if facility_id else []
            self.rowcount = len(self._rows)
            return
        if "from inspections" in text and text.startswith("select"):
            facility_id = params["facility_id"]
            self._rows = [
                _identity(row)[1:]
                for row in self.db.inspections
                if row["facility_id"] == facility_id
            ]
            self.rowcount = len(self._rows)
            return
        if text.startswith("insert"):
            self.rowcount = 1 if self.db.insert(params) else 0
            self._rows = []
            return
        raise AssertionError(f"unexpected SQL: {sql}")

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._rows)


class _Db:
    """In-memory inspections table with the two existing unique indexes."""

    def __init__(
        self,
        facilities: dict[str, str] | None = None,
        inspections: list[dict[str, Any]] | None = None,
        refuse_inserts: bool = False,
    ) -> None:
        self.facilities = facilities if facilities is not None else {PROVIDER_ID: FACILITY_ID}
        self.inspections = list(inspections or [])
        self.refuse_inserts = refuse_inserts
        self.statements = 0
        self.insert_attempts = 0
        self._savepoints: list[int] = []
        self.committed = False

    def cursor(self) -> _Cursor:
        return _Cursor(self)

    def __enter__(self) -> "_Db":
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def commit(self) -> None:
        self.committed = True

    def push_savepoint(self) -> None:
        self._savepoints.append(len(self.inspections))

    def release_savepoint(self) -> None:
        if self._savepoints:
            self._savepoints.pop()

    def rollback_savepoint(self) -> None:
        if self._savepoints:
            keep = self._savepoints.pop()
            del self.inspections[keep:]

    def insert(self, params: dict[str, Any]) -> bool:
        self.insert_attempts += 1
        row = {
            "facility_id": params["facility_id"],
            "inspection_date": params["inspection_date"],
            "inspection_type": params["inspection_type"],
            "is_complaint": params["is_complaint"],
            "complaint_id": params.get("complaint_id"),
            "total_deficiency_count": params.get("total_deficiency_count"),
            "source_url": params.get("source_url"),
            "source_agency": params.get("source_agency"),
            "source_event_id": params.get("source_event_id"),
        }
        if self.refuse_inserts or self._conflicts(row):
            return False
        self.inspections.append(row)
        return True

    def _conflicts(self, row: dict[str, Any]) -> bool:
        """Mirror inspections_facility_date_type_agency_unkeyed and inspections_source_event_key."""
        for existing in self.inspections:
            if existing.get("source_event_id") is None and row.get("source_event_id") is None:
                existing_key = (
                    existing["facility_id"],
                    existing["inspection_date"],
                    existing["inspection_type"],
                    existing.get("source_agency") or "",
                    existing.get("complaint_id") or "",
                )
                new_key = (
                    row["facility_id"],
                    row["inspection_date"],
                    row["inspection_type"],
                    row.get("source_agency") or "",
                    row.get("complaint_id") or "",
                )
                if existing_key == new_key:
                    return True
            if existing.get("source_event_id") and row.get("source_event_id"):
                if (existing.get("source_agency"), existing["source_event_id"]) == (
                    row.get("source_agency"),
                    row["source_event_id"],
                ):
                    return True
        return False


class OregonInspectionIngestTests(unittest.TestCase):
    def _ingest(self, rows: list[dict[str, str]], db: _Db, *, dry_run: bool = False) -> Any:
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_csv(Path(tmp), rows)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                return ingest(path, dry_run, None, conn=db)

    def test_second_run_inserts_nothing(self) -> None:
        """A weekly re-run of the same file must not recreate the December duplicates."""
        rows = [
            _csv_row(Date="05/17/2026", **{"Event ID": "EV-1"}),
            _csv_row(Date="06/02/2026", **{"Event ID": "EV-2"}),
        ]
        db = _Db()
        first = self._ingest(rows, db)
        second = self._ingest(rows, db)

        self.assertEqual(first.inserted, 2)
        self.assertEqual(first.skipped_existing, 0)
        self.assertEqual(second.inserted, 0)
        self.assertEqual(second.skipped_existing, 2)
        self.assertEqual(len(db.inspections), 2)

    def test_repeated_csv_row_inserts_once(self) -> None:
        """The file itself sometimes repeats a visit. The second line is not a new visit."""
        rows = [
            _csv_row(**{"Event ID": "EV-1"}),
            _csv_row(**{"Event ID": "EV-1"}),
        ]
        db = _Db()
        result = self._ingest(rows, db)

        self.assertEqual(result.inserted, 1)
        self.assertEqual(result.skipped_existing, 1)
        self.assertEqual(len(db.inspections), 1)

    def test_may17_event_id_is_skipped(self) -> None:
        """May 17 rows already store the Event ID in complaint_id. The same id is not a new visit."""
        db = _Db(inspections=[_stored(complaint_id="EV-100", inspection_date=date(2026, 5, 17))])
        result = self._ingest(
            [_csv_row(Date="08/01/2026", **{"Event ID": "EV-100"})],
            db,
        )

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 1)
        self.assertEqual(len(db.inspections), 1)

    def test_blank_event_id_skips_keyed_row_on_same_visit(self) -> None:
        """A CSV row with no Event ID matches the visit by facility, date, and type.

        The deficiency count is not part of that match. A blank id must not
        create a second row beside a keyed May 17 visit, even when the counts differ.
        """
        db = _Db(inspections=[_stored(complaint_id="EV-100")])
        result = self._ingest([_csv_row(**{"Event ID": ""})], db)

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 1)
        self.assertEqual(db.insert_attempts, 0)

    def test_blank_event_id_on_a_different_date_is_inserted(self) -> None:
        """A missing Event ID only matches the same date and type. Another day is a different visit."""
        db = _Db(inspections=[_stored(complaint_id="EV-100")])
        result = self._ingest([_csv_row(Date="06/02/2026", **{"Event ID": ""})], db)

        self.assertEqual(result.inserted, 1)
        self.assertEqual(result.skipped_existing, 0)
        self.assertIsNone(db.inspections[-1]["complaint_id"])
        self.assertEqual(db.inspections[-1]["inspection_date"], date(2026, 6, 2))

    def test_keyed_csv_skips_june_unkeyed_row_when_deficiency_count_matches(self) -> None:
        """A blank complaint_id blocks a keyed row only when the deficiency count is the same."""
        db = _Db(inspections=[_stored(complaint_id=None, total_deficiency_count=1)])
        result = self._ingest([_csv_row(**{"Event ID": "EV-200", "Deficiencies cited": "1"})], db)

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 1)
        self.assertEqual(len(db.inspections), 1)

    def test_distinct_event_ids_on_the_same_day_both_insert(self) -> None:
        """Two real visits can share a facility, a date, and a type. Different Event IDs both stay."""
        db = _Db()
        result = self._ingest(
            [
                _csv_row(**{"Event ID": "EV-301"}),
                _csv_row(**{"Event ID": "EV-302"}),
            ],
            db,
        )

        self.assertEqual(result.inserted, 2)
        self.assertEqual(result.skipped_existing, 0)
        self.assertEqual(
            {row["complaint_id"] for row in db.inspections},
            {"EV-301", "EV-302"},
        )

    def test_new_visit_stores_event_id_as_complaint_id(self) -> None:
        """A new visit keeps the May 17 shape: complaint_id is the Event ID, source_event_id stays null."""
        db = _Db()
        result = self._ingest([_csv_row(**{"Event ID": "EV-400"})], db)

        self.assertEqual(result.inserted, 1)
        self.assertEqual(result.skipped_existing, 0)
        stored = db.inspections[0]
        self.assertEqual(stored["complaint_id"], "EV-400")
        self.assertEqual(stored["source_agency"], "OR-ODHS")
        self.assertEqual(stored["facility_id"], FACILITY_ID)
        self.assertIsNone(stored["source_event_id"])
        self.assertEqual(stored["inspection_date"], date(2026, 5, 17))
        self.assertEqual(stored["inspection_type"], "standard")

    def test_source_event_id_match_skips(self) -> None:
        """A row already keyed by (OR-ODHS, source_event_id) is the same visit as that Event ID."""
        db = _Db(
            inspections=[
                _stored(
                    complaint_id="OTHER",
                    source_event_id="EV-500",
                    inspection_date=date(2026, 1, 1),
                )
            ]
        )
        result = self._ingest(
            [_csv_row(Date="09/01/2026", **{"Event ID": "EV-500"})],
            db,
        )

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 1)

    def test_source_event_id_with_a_different_type_is_inserted(self) -> None:
        """source_event_id follows the same type rule as complaint_id."""
        db = _Db(
            inspections=[
                _stored(
                    complaint_id="OTHER",
                    source_event_id="EV-500",
                    inspection_type="complaint",
                )
            ]
        )
        result = self._ingest(
            [_csv_row(**{"Event ID": "EV-500", "Inspection type(s)": "Kitchen"})],
            db,
        )

        self.assertEqual(result.inserted, 1)
        self.assertEqual(result.skipped_existing, 0)
        self.assertEqual(db.inspections[-1]["inspection_type"], "Kitchen")

    def test_dry_run_performs_no_db_writes(self) -> None:
        """Dry run is for reading the file. It must not open or write the database."""
        db = _Db()
        with patch(
            "scrapers.or_inspections_ingest.get_conn",
            side_effect=AssertionError("dry-run connected"),
        ):
            result = self._ingest(
                [_csv_row(**{"Event ID": "EV-400"})],
                db,
                dry_run=True,
            )

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 0)
        self.assertEqual(db.inspections, [])
        self.assertEqual(db.statements, 0)
        self.assertEqual(db.insert_attempts, 0)
        self.assertFalse(db.committed)

    def test_same_event_id_with_a_different_type_is_inserted(self) -> None:
        """One Event ID can be two types. A removed type must be able to load again."""
        db = _Db(
            inspections=[
                _stored(complaint_id="EV-100", inspection_type="complaint", total_deficiency_count=2)
            ]
        )
        result = self._ingest(
            [_csv_row(**{"Event ID": "EV-100", "Inspection type(s)": "Kitchen", "Deficiencies cited": "2"})],
            db,
        )

        self.assertEqual(result.inserted, 1)
        self.assertEqual(result.skipped_existing, 0)
        inserted = db.inspections[-1]
        self.assertEqual(inserted["inspection_type"], "Kitchen")
        self.assertEqual(inserted["complaint_id"], "EV-100")

    def test_same_event_id_different_types_in_one_file_both_insert(self) -> None:
        """Rows already seen in this file keep the type with the Event ID."""
        db = _Db()
        result = self._ingest(
            [
                _csv_row(**{"Event ID": "EV-100", "Inspection type(s)": "Complaint"}),
                _csv_row(**{"Event ID": "EV-100", "Inspection type(s)": "Kitchen"}),
            ],
            db,
        )

        self.assertEqual(result.inserted, 2)
        self.assertEqual(result.skipped_existing, 0)
        self.assertEqual(
            {row["inspection_type"] for row in db.inspections},
            {"complaint", "Kitchen"},
        )

    def test_keyed_row_skips_blank_complaint_when_deficiency_count_matches(self) -> None:
        """A June–November row with no complaint id is the same visit when the count matches."""
        db = _Db(inspections=[_stored(complaint_id=None, total_deficiency_count=4)])
        result = self._ingest(
            [_csv_row(**{"Event ID": "EV-200", "Deficiencies cited": "4"})],
            db,
        )

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 1)
        self.assertEqual(len(db.inspections), 1)

    def test_keyed_row_inserts_when_blank_complaint_count_differs(self) -> None:
        """A different deficiency count is a different same-day visit, not a duplicate of the blank row."""
        db = _Db(inspections=[_stored(complaint_id=None, total_deficiency_count=4)])
        result = self._ingest(
            [_csv_row(**{"Event ID": "EV-200", "Deficiencies cited": "1"})],
            db,
        )

        self.assertEqual(result.inserted, 1)
        self.assertEqual(result.skipped_existing, 0)
        inserted = db.inspections[-1]
        self.assertEqual(inserted["complaint_id"], "EV-200")
        self.assertEqual(inserted["total_deficiency_count"], 1)

    def test_both_missing_deficiency_counts_still_skip_a_blank_complaint(self) -> None:
        """None matches None. A missing count is not a different visit."""
        db = _Db(inspections=[_stored(complaint_id=None, total_deficiency_count=None)])
        result = self._ingest(
            [_csv_row(**{"Event ID": "EV-200", "Deficiencies cited": ""})],
            db,
        )

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 1)

    def test_helper_queries_when_no_rows_were_preloaded(self) -> None:
        """The helper still answers from the cursor when the caller did not preload."""
        db = _Db(inspections=[_stored(complaint_id="EV-100", total_deficiency_count=1)])
        cur = db.cursor()

        self.assertTrue(
            inspection_already_exists(
                cur,
                FACILITY_ID,
                date(2026, 8, 1),
                "standard",
                "EV-100",
                1,
            )
        )
        self.assertFalse(
            inspection_already_exists(
                cur,
                FACILITY_ID,
                date(2026, 8, 1),
                "Kitchen",
                "EV-100",
                1,
            )
        )

    def test_insert_sql_records_complaint_id_and_ignores_conflicts(self) -> None:
        """The insert has to carry the Event ID, and a unique-index race must not raise."""
        compact = " ".join(INSP_INSERT_SQL.split())
        self.assertIn("complaint_id", compact)
        self.assertIn("%(complaint_id)s", compact)
        self.assertIn("ON CONFLICT DO NOTHING", compact)
        self.assertNotIn("source_event_id", compact)

    def test_conflict_do_nothing_counts_as_skipped(self) -> None:
        """If the insert hits the unique index anyway, that row was not inserted."""
        db = _Db(refuse_inserts=True)
        result = self._ingest([_csv_row(**{"Event ID": "EV-400"})], db)

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 1)
        self.assertEqual(db.insert_attempts, 1)
        self.assertEqual(db.inspections, [])

    def test_invalid_or_unmatched_rows_are_not_inserted(self) -> None:
        """A missing provider, a bad date, or an unknown home is not an inspection row."""
        db = _Db()
        result = self._ingest(
            [
                _csv_row(**{"Provider ID": "", "Event ID": "EV-1"}),
                _csv_row(**{"Provider ID": "NO-SUCH-HOME", "Event ID": "EV-2"}),
                _csv_row(Date="not-a-date", **{"Event ID": "EV-3"}),
            ],
            db,
        )

        self.assertEqual(result.inserted, 0)
        self.assertEqual(result.skipped_existing, 0)
        self.assertEqual(result.skipped_invalid_or_unmatched, 3)
        self.assertEqual(result.errors, 0)
        self.assertEqual(db.inspections, [])


if __name__ == "__main__":
    unittest.main()
