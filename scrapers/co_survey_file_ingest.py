#!/usr/bin/env python3
"""Add Colorado survey visits from the workbook layout CDPHE has used since December 2026.

The May 2026 workbook is read by co_hfq_records_ingest.py. The newer one has one
sheet, no complaint file, different column names (`FacilityID`, `EventId`) and
dates as Excel day numbers. This only adds visits we do not hold. It never
changes a stored visit, and it lists every visit it leaves out.

    python3 scrapers/co_survey_file_ingest.py FILE --as-of 2026-12-15
    python3 scrapers/co_survey_file_ingest.py FILE --as-of 2026-12-15 --unpublished-only --apply

Dry-run is the default.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import uuid
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scrapers.co_hfq_parse import InspectionRecord, assemble, canonical_id, survey_from_cells  # noqa: E402

AGENCY = "CO-CDPHE"

# New column name: the name co_hfq_parse reads.
COLUMNS = {
    "FacilityID": "Facility ID",
    "FacilityName": "Facility Name",
    "FacilityTypeCode": "Facility Type Code",
    "EventId": "EVENTID",
    "RegSetID": "REGSETID",
    "CitationCode": "Citation Code",
    "CitationTitle": "Citation Title",
    "RegulationText": "Regulation Text",
    "RegulationTextOverflow1": "Regulation Text_Overflow1",
    "Ss": "Ss",
    "FacilityPlanOfCorrection": "Facility Plan of Correction",
    "FacilityPlanOfCorrectionOverflow1": "Facility Plan of Correction_Overflow1",
    "FacilityPlanOfCorrectionOverflow2": "Facility Plan of Correction_Overflow2",
    "InspectionDate": "Inspection Date",
    "InspectionType": "Inspection Type",
}
# The layout splits one finding over eight columns. All of them are joined.
FINDING_COLUMNS = ["CitationText", *(f"CitationTextOverflow{n}" for n in range(1, 8))]

# Excel read ids such as 2301E9 and event 81E111 as numbers. The id is lost.
# The text "2301E9" is a real id, so only Excel's own spelling (8.1e+112) counts.
_MANGLED = re.compile(r"^\d+(\.\d+)?e\+\d+$", re.IGNORECASE)


def excel_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        days = int(float(value))
    except (TypeError, ValueError):
        return None
    return date(1899, 12, 30) + timedelta(days=days) if days > 0 else None


def id_was_mangled(value: Any) -> bool:
    """True for an id Excel turned into a power of ten, which no longer names a home or a visit."""
    if isinstance(value, float) and value >= 1e9:
        return True
    return bool(_MANGLED.match(str(value).strip()))


def cells_from_row(row: dict[str, Any]) -> dict[str, Any]:
    cells = {old: row.get(new) for new, old in COLUMNS.items()}
    cells["Inspection Date"] = excel_date(row.get("InspectionDate"))
    cells["Citation Text"] = "".join(
        str(row[name]) for name in FINDING_COLUMNS if row.get(name) not in (None, "", "NULL")
    )
    return cells


def read_rows(path: Path) -> list[dict[str, Any]]:
    import openpyxl

    sheet = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    headers: list[str] | None = None
    rows: list[dict[str, Any]] = []
    for values in sheet.iter_rows(values_only=True):
        if headers is None:
            labels = [str(cell).strip() if cell is not None else "" for cell in values]
            if "FacilityID" in labels and "EventId" in labels:
                headers = labels
                missing = [name for name in (*COLUMNS, *FINDING_COLUMNS) if name not in labels]
                if missing:
                    raise SystemExit(f"{path.name} is missing columns: {', '.join(missing)}")
            continue
        if any(cell is not None for cell in values):
            rows.append({name: value for name, value in zip(headers, values, strict=False) if name})
    if headers is None:
        raise SystemExit(f"No header row found in {path.name}")
    return rows


def parse_rows(rows: list[dict[str, Any]], known: set[str], as_of: date) -> tuple[list[InspectionRecord], Counter[str]]:
    left_out: Counter[str] = Counter()
    surveys = []
    for number, row in enumerate(rows, 1):
        if id_was_mangled(row.get("FacilityID")) or id_was_mangled(row.get("EventId")):
            left_out["id damaged by Excel"] += 1
            continue
        surveys.append(survey_from_cells(str(number), cells_from_row(row)))
    assembly = assemble([], surveys, known_facility_ids=known, as_of=as_of)
    left_out.update(row.reason or "quarantined" for row in assembly.quarantines())
    return assembly.inspections, left_out


def visits_to_add(
    visits: list[InspectionRecord], stored: set[str], wanted: set[str] | None
) -> list[InspectionRecord]:
    """Visits we do not hold.

    The May file stored some complaint visits under `home|event|complaint`. The
    same event arrives here under its rule set, so adding it would count it twice.
    """
    return [
        visit
        for visit in visits
        if visit.event_key not in stored
        and f"{visit.facility_id}|{visit.event_id}|complaint" not in stored
        and (wanted is None or visit.facility_id in wanted)
    ]


def write(conn: Any, visits: list[InspectionRecord], ids: dict[str, str], as_of: date, source: str) -> list[str]:
    from psycopg.types.json import Json

    from scrapers.co_hfq_records_ingest import INSERT_DEFICIENCY_SQL, INSERT_INSPECTION_SQL

    added: list[str] = []
    with conn.cursor() as cur:
        for visit in visits:
            inspection_id = str(uuid.uuid4())
            cur.execute(
                INSERT_INSPECTION_SQL,
                {
                    "id": inspection_id,
                    "facility_id": ids[visit.facility_id],
                    "inspection_date": visit.inspection_date,
                    "inspection_type": visit.inspection_type_label,
                    # This layout has no complaint file. The state's type names a complaint visit.
                    "is_complaint": "complaint" in visit.inspection_type_label.lower(),
                    "complaint_id": None,
                    "total_deficiency_count": len(visit.deficiencies),
                    "source_agency": AGENCY,
                    "source_event_id": visit.event_key,
                    "raw_data": Json(
                        {
                            "co_event_key": visit.event_key,
                            "co_event_id": visit.event_id,
                            "co_regset_id": visit.regset_id,
                            "date_source": "survey",
                            "inspection_type_label": visit.inspection_type_label,
                            "complaint_findings": None,
                            "allegation": None,
                            "tag_list": None,
                            "inspection_comments": visit.inspection_comments,
                            "facility_type_code": visit.type_code,
                            "records_as_of": as_of.isoformat(),
                            "draft_source": source,
                        }
                    ),
                },
            )
            for item in visit.deficiencies:
                cur.execute(
                    INSERT_DEFICIENCY_SQL,
                    {
                        "inspection_id": inspection_id,
                        "code": item.citation_code,
                        "scope": item.scope,
                        "severity": item.severity,
                        "class": item.severity_letter,
                        "immediate_jeopardy": item.immediate_jeopardy,
                        "description": item.regulation_text,
                        "inspector_narrative": item.inspector_narrative,
                        "plan_of_correction": item.plan_of_correction,
                        "state_severity_raw": item.severity_letter,
                        "cited_date": visit.inspection_date,
                    },
                )
            added.append(inspection_id)
    return added


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True, help="the day CDPHE sent the file")
    parser.add_argument("--unpublished-only", action="store_true", help="leave homes that have a live page alone")
    parser.add_argument("--apply", action="store_true", help="write. Omit to dry-run")
    args = parser.parse_args()

    import psycopg

    rows = read_rows(args.file)
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        homes = conn.execute(
            """
            SELECT external_id, id::text, coalesce(publishable, false)
              FROM facilities
             WHERE state_code = 'CO' AND co_care_setting = 'ALR' AND external_id IS NOT NULL
            """
        ).fetchall()
        stored = {
            row[0]
            for row in conn.execute(
                "SELECT raw_data->>'co_event_key' FROM inspections WHERE source_agency = %s", (AGENCY,)
            )
            if row[0]
        }
        ids = {canonical_id(row[0]): row[1] for row in homes}
        wanted = {canonical_id(row[0]) for row in homes if not row[2]} if args.unpublished_only else None
        visits, left_out = parse_rows(rows, set(ids), args.as_of)
        new = visits_to_add(visits, stored, wanted)
        print(f"{len(rows)} rows, {len(visits)} visits read, {len(new)} not held")
        print("Rows left out: " + (", ".join(f"{k} {v}" for k, v in left_out.items()) or "none"))
        for visit in new:
            print(f"  {visit.event_key}  {visit.inspection_date}  {len(visit.deficiencies)} citations")
        if not args.apply:
            print("Dry-run only. No database writes.")
            return
        added = write(conn, new, ids, args.as_of, args.file.name)
        conn.commit()
        print(f"Added {len(added)} visits:")
        for inspection_id in added:
            print(f"  {inspection_id}")


if __name__ == "__main__":
    main()
