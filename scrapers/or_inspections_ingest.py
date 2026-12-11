#!/usr/bin/env python3
"""
Oregon Inspections CSV Ingest — OR Universe, Phase 1.

Ingests the full Inspections export from ltclicensing.oregon.gov.

Actual CSV columns (as downloaded 2026-05-16):
  Date | Provider ID | Name | Type | Event ID | Inspection type(s) | Deficiencies cited

NOTE: The Inspections CSV does NOT contain PDF report URLs. The PDF pipeline
(or_pdf_download.py) must source URLs from individual facility detail pages.
For Phase 1 this means or_pdf_inventory stays empty until a separate scrape
of detail pages is added. The structured violation counts are still captured.

Inspection type(s) field values observed:
  "Monitoring", "Standard", "Complaint", "Initial", "Annual", "Revisit", etc.
  These are mapped to is_complaint / is_relicensure / is_followup.

Re-runs skip a visit that is already stored. The CSV "Event ID" is written to
inspections.complaint_id and source_event_id is left null, matching the
2026-05-17 rows (source_agency 'OR-ODHS'). The same Event ID with a different
inspection type is a different row. A blank complaint_id blocks a keyed row
only when the deficiency count matches. ON CONFLICT DO NOTHING is the backstop.

Usage:
  python3 scrapers/or_inspections_ingest.py --input data/or_inspections.csv
  python3 scrapers/or_inspections_ingest.py --input data/or_inspections.csv --dry-run
  python3 scrapers/or_inspections_ingest.py --input data/or_inspections.csv --limit 100
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_CODE = "OR"
SOURCE_AGENCY = "OR-ODHS"
SOURCE_URL = "https://ltclicensing.oregon.gov/Inspections"


def load_env() -> None:
    for name in (".env.local", ".env"):
        p = REPO_ROOT / name
        if p.is_file():
            from dotenv import load_dotenv

            load_dotenv(p)
            return


def get_conn() -> Any:
    import psycopg

    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        raise RuntimeError("DATABASE_URL / POSTGRES_URL not set")
    return psycopg.connect(url)


def parse_date(raw: str) -> date | None:
    raw = raw.strip()
    if not raw:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            pass
    return None


def parse_inspection_types(types_str: str) -> tuple[bool, str]:
    """
    Parse the "Inspection type(s)" field.
    Returns (is_complaint, inspection_type_label).
    """
    t = types_str.strip().lower()
    is_complaint = "complaint" in t
    if "revisit" in t or "follow-up" in t or "followup" in t or "monitoring" in t:
        label = "follow-up"
    elif "complaint" in t:
        label = "complaint"
    elif "annual" in t or "standard" in t or "relicensure" in t or "routine" in t:
        label = "standard"
    elif "initial" in t:
        label = "initial"
    else:
        label = types_str.strip() or "standard"
    return is_complaint, label


def parse_deficiency_count(raw: str) -> int | None:
    if not raw:
        return None
    try:
        return int(float(raw))
    except (ValueError, TypeError):
        return None


def _text_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _as_date(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.date()
    return value


# Identity columns for one facility. The skip decision is made in Python so a
# missing Event ID and a legacy blank complaint_id are both visible to tests
# without a live database. facility_id is the only filter: a tighter WHERE
# could hide a row the rules still need to see.
# complaint_id, source_agency, source_event_id, inspection_date,
# inspection_type, total_deficiency_count
_INSPECTION_IDENTITY_SQL = """
SELECT complaint_id, source_agency, source_event_id, inspection_date,
       inspection_type, total_deficiency_count
FROM inspections
WHERE facility_id = %(facility_id)s
"""

VisitIdentity = tuple[Any, Any, Any, Any, Any, Any]


def _same_type(stored_type: Any, inspection_type: str) -> bool:
    return str(stored_type or "").strip() == inspection_type.strip()


def stored_visit_matches(
    row: VisitIdentity,
    inspection_date: date,
    inspection_type: str,
    event_id: str | None,
    total_deficiency_count: int | None,
    source_agency: str = SOURCE_AGENCY,
) -> bool:
    """Return True when a stored inspections row is the same visit as this CSV row.

    The facility_id filter is applied by the query that produced `row`.

    A non-empty Event ID matches a stored complaint_id, or a stored
    (source_agency, source_event_id) pair, only when inspection_type also
    matches. One Event ID can be two types on the same day (complaint and
    Kitchen). Removing one type must not block that type from loading again.
    The date may differ: the May 17 shape still stores the Event ID on
    complaint_id and leaves source_event_id null.

    A CSV row with no Event ID matches any stored row for this facility,
    date, and type under this agency or a blank agency. The deficiency count
    is not consulted, so a blank id cannot sit beside a keyed or unkeyed row.

    A keyed CSV row matches a stored row whose complaint_id is blank only
    when the facility, date, type, and total_deficiency_count all match.
    None equals None. A different count is a different visit. Two non-empty
    Event IDs stay two rows even on the same day and type.
    """
    complaint_id, row_agency, source_event_id, row_date, row_type, stored_count = row
    incoming_event = _text_or_none(event_id)
    stored_complaint = _text_or_none(complaint_id)
    stored_event = _text_or_none(source_event_id)
    same_type = _same_type(row_type, inspection_type)

    if incoming_event and same_type:
        if stored_complaint == incoming_event:
            return True
        if (row_agency or "").strip() == source_agency and stored_event == incoming_event:
            return True

    agency_key = (row_agency or "").strip()
    if agency_key not in (source_agency, ""):
        return False
    if _as_date(row_date) != inspection_date:
        return False
    if not same_type:
        return False
    if incoming_event is None:
        return True
    if stored_complaint is None:
        return stored_count == total_deficiency_count
    return False


def inspection_already_exists(
    cur: Any,
    facility_id: Any,
    inspection_date: date,
    inspection_type: str,
    event_id: str | None,
    total_deficiency_count: int | None,
    source_agency: str = SOURCE_AGENCY,
    known_rows: list[VisitIdentity] | None = None,
) -> bool:
    """True when this visit is already stored for the facility.

    `known_rows` is the identity of visits already loaded for this facility,
    including rows inserted earlier in this run. Each row carries
    inspection_type and total_deficiency_count. When the list is omitted, the
    helper reads `inspections` for `facility_id`.
    """
    if known_rows is None:
        cur.execute(_INSPECTION_IDENTITY_SQL, {"facility_id": facility_id})
        known_rows = list(cur.fetchall())
    for row in known_rows:
        if stored_visit_matches(
            row,
            inspection_date,
            inspection_type,
            event_id,
            total_deficiency_count,
            source_agency,
        ):
            return True
    return False


def _load_facilities(cur: Any) -> dict[str, Any]:
    """One read of Oregon provider ids. A query per CSV row made these loads take hours."""
    cur.execute(
        """
        SELECT external_id, id
        FROM facilities
        WHERE state_code = %s AND external_id IS NOT NULL
        """,
        (STATE_CODE,),
    )
    return {
        external_id: facility_id
        for external_id, facility_id in cur.fetchall()
        if external_id
    }


def _load_inspection_index(cur: Any) -> dict[Any, list[VisitIdentity]]:
    """One read of stored Oregon visit identities, keyed by facility."""
    cur.execute(
        """
        SELECT i.facility_id, i.complaint_id, i.source_agency, i.source_event_id,
               i.inspection_date, i.inspection_type, i.total_deficiency_count
        FROM inspections i
        JOIN facilities f ON f.id = i.facility_id
        WHERE f.state_code = %s
        """,
        (STATE_CODE,),
    )
    index: dict[Any, list[VisitIdentity]] = {}
    for (
        facility_id,
        complaint_id,
        source_agency,
        source_event_id,
        inspection_date,
        inspection_type,
        total_deficiency_count,
    ) in cur.fetchall():
        index.setdefault(facility_id, []).append(
            (
                complaint_id,
                source_agency,
                source_event_id,
                inspection_date,
                inspection_type,
                total_deficiency_count,
            )
        )
    return index


INSP_INSERT_SQL = """
INSERT INTO inspections (
    facility_id, inspection_date,
    inspection_type, is_complaint,
    complaint_id,
    total_deficiency_count, source_url, source_agency
)
VALUES (
    %(facility_id)s, %(inspection_date)s,
    %(inspection_type)s, %(is_complaint)s,
    %(complaint_id)s,
    %(total_deficiency_count)s, %(source_url)s, %(source_agency)s
)
ON CONFLICT DO NOTHING
"""


@dataclass
class IngestResult:
    inserted: int = 0
    skipped_existing: int = 0
    skipped_invalid_or_unmatched: int = 0
    errors: int = 0


def _print_result(result: IngestResult) -> None:
    print(
        "  Inspections: "
        f"inserted={result.inserted} "
        f"skipped_existing={result.skipped_existing} "
        f"skipped_invalid_or_unmatched={result.skipped_invalid_or_unmatched} "
        f"errors={result.errors}"
    )


def ingest(
    input_path: Path,
    dry_run: bool,
    limit: int | None,
    conn: Any | None = None,
) -> IngestResult:
    with open(input_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        all_rows = list(reader)

    if limit:
        all_rows = all_rows[:limit]

    print(f"  Loaded {len(all_rows)} rows from {input_path.name}")
    result = IngestResult()

    if dry_run:
        for row in all_rows[:5]:
            pid = row.get("Provider ID", "")
            dt = row.get("Date", "")
            typ = row.get("Inspection type(s)", "")
            defs = row.get("Deficiencies cited", "")
            eid = row.get("Event ID", "")
            print(f"    pid={pid:12s}  date={dt}  eid={eid:10s}  type={typ:20s}  defs={defs}")
        print("  ... (dry-run, no DB writes)")
        _print_result(result)
        return result

    own_conn = conn is None
    if own_conn:
        conn = get_conn()

    with conn:
        with conn.cursor() as cur:
            fac_map = _load_facilities(cur)
            inspection_index = _load_inspection_index(cur)

        for row in all_rows:
            external_id = (row.get("Provider ID") or "").strip()
            if not external_id:
                result.skipped_invalid_or_unmatched += 1
                continue

            inspection_date = parse_date(row.get("Date") or "")
            if not inspection_date:
                result.skipped_invalid_or_unmatched += 1
                continue

            event_id = (row.get("Event ID") or "").strip() or None
            types_raw = row.get("Inspection type(s)") or ""
            def_count = parse_deficiency_count(row.get("Deficiencies cited") or "")
            is_complaint, insp_type = parse_inspection_types(types_raw)

            try:
                with conn.cursor() as cur:
                    # Savepoint: lets us rollback only this row on failure.
                    cur.execute("SAVEPOINT sp_insp")
                    try:
                        facility_id = fac_map.get(external_id)
                        if not facility_id:
                            cur.execute("RELEASE SAVEPOINT sp_insp")
                            result.skipped_invalid_or_unmatched += 1
                            continue

                        known = inspection_index.setdefault(facility_id, [])
                        if inspection_already_exists(
                            cur,
                            facility_id,
                            inspection_date,
                            insp_type,
                            event_id,
                            def_count,
                            SOURCE_AGENCY,
                            known,
                        ):
                            cur.execute("RELEASE SAVEPOINT sp_insp")
                            result.skipped_existing += 1
                            continue

                        cur.execute(
                            INSP_INSERT_SQL,
                            {
                                "facility_id": facility_id,
                                "inspection_date": inspection_date,
                                "inspection_type": insp_type,
                                "is_complaint": is_complaint,
                                "complaint_id": event_id,
                                "total_deficiency_count": def_count,
                                "source_url": SOURCE_URL,
                                "source_agency": SOURCE_AGENCY,
                            },
                        )
                        # A conflict inserts nothing. Count it as already stored
                        # so a race or a repeated key cannot look like a new visit.
                        inserted_row = cur.rowcount != 0
                        if not inserted_row:
                            result.skipped_existing += 1
                        cur.execute("RELEASE SAVEPOINT sp_insp")
                        if inserted_row:
                            # The next CSV line has to see this visit, including its
                            # type and deficiency count. A repeated line is a skip.
                            # A second type for the same Event ID is not.
                            known.append(
                                (
                                    event_id,
                                    SOURCE_AGENCY,
                                    None,
                                    inspection_date,
                                    insp_type,
                                    def_count,
                                )
                            )
                            result.inserted += 1
                    except Exception as exc:
                        cur.execute("ROLLBACK TO SAVEPOINT sp_insp")
                        cur.execute("RELEASE SAVEPOINT sp_insp")
                        print(f"  WARN: {external_id} {inspection_date} — {exc}", file=sys.stderr)
                        result.errors += 1
            except Exception as exc_outer:
                print(f"  WARN outer: {external_id} — {exc_outer}", file=sys.stderr)
                result.errors += 1

        conn.commit()

    _print_result(result)
    print(
        "  NOTE: No PDF URLs in Inspections CSV. or_pdf_inventory will be seeded "
        "separately when facility detail-page scraping is added."
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest OR Inspections CSV.")
    parser.add_argument("--input", required=True, help="Path to Inspections CSV")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    load_env()
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    ingest(input_path, args.dry_run, args.limit)


if __name__ == "__main__":
    main()
