#!/usr/bin/env python3
"""Scrape inspector narratives from the Oregon LTC portal.

For each OR inspection with a stored Event ID (complaint_id), fetches:
    https://ltclicensing.oregon.gov/Inspections/Details?eventID={event_id}

Citation text is stored whole. This script does not delete deficiency rows.
A coded row is inserted when none exists, filled when a column is empty, or
extended when the new text is the stored text plus the characters an old cap
cut off. Anything else is left in place and logged.

The bare invocation writes, which is what facility_watch_scan.py calls.
--capped-only, --attached-only and --inspection-ids-file require exactly one
of --dry-run or --write and otherwise exit 2 before any network or database use.

Usage:
    python3 scrapers/or_inspection_narratives.py
    python3 scrapers/or_inspection_narratives.py --dry-run
    python3 scrapers/or_inspection_narratives.py --facility-id <uuid>
    python3 scrapers/or_inspection_narratives.py --capped-only --dry-run
    python3 scrapers/or_inspection_narratives.py --attached-only --write
    python3 scrapers/or_inspection_narratives.py --inspection-ids-file ids.txt --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import psycopg
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
# Run as `python3 scrapers/or_inspection_narratives.py` (weekly ingest, watch
# scan, workflow), the repo root is not on sys.path by default.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scrapers._http_helpers import make_session as make_http_session  # noqa: E402
from scrapers._summary_invalidation import (  # noqa: E402
    clear_stale_summaries,
    invalidate_after_deficiency_write,
    snapshot_citation_state,
)

BASE_URL = "https://ltclicensing.oregon.gov"
DETAILS_URL = f"{BASE_URL}/Inspections/Details"
REQUEST_DELAY = 1.2
SELECTION_DELAY = 2.0
RESEARCH_UA = "StarlynnCare-Research/1.0 (blake@starlynncare.com)"

TEXT_COLUMNS = ("description", "inspector_narrative", "plan_of_correction")
# How much of an ambiguous page text the diff file shows. Stored rows are not cut.
DIFF_PREVIEW = 120

LOOKUP_SQL = (
    "SELECT id, description, inspector_narrative, plan_of_correction "
    "FROM deficiencies WHERE inspection_id = %s AND code = %s "
    "ORDER BY created_at, id"
)

INSERT_SQL = """
INSERT INTO deficiencies (
    inspection_id, code, description,
    inspector_narrative, plan_of_correction,
    state_severity_raw
) VALUES (
    %s, %s, %s, %s, %s, 'OR-cited'
)
"""

RAW_NARRATIVE_SQL = "SELECT raw_data FROM inspections WHERE id = %s"

RAW_NARRATIVE_UPDATE_SQL = """
UPDATE inspections
SET raw_data = COALESCE(raw_data, '{}'::jsonb) || %s::jsonb
WHERE id = %s
  AND (
    raw_data IS NULL
    OR raw_data->>'narrative' IS NULL
    OR btrim(COALESCE(raw_data->>'narrative', '')) = ''
  )
"""

CAPPED_ONLY_SQL = (
    "SELECT DISTINCT i.id, i.complaint_id, i.inspection_date, i.inspection_type, "
    "f.name, f.external_id "
    "FROM inspections i "
    "JOIN facilities f ON f.id=i.facility_id "
    "JOIN deficiencies d ON d.inspection_id=i.id "
    "WHERE f.state_code='OR' AND i.source_agency='OR-ODHS' AND i.complaint_id IS NOT NULL "
    "AND (length(d.inspector_narrative)=8000 OR length(d.description)=2000 "
    "OR length(d.plan_of_correction)=4000)"
)

ATTACHED_ONLY_SQL = (
    "SELECT DISTINCT i.id, i.complaint_id, i.inspection_date, i.inspection_type, "
    "f.name, f.external_id "
    "FROM inspections i "
    "JOIN facilities f ON f.id=i.facility_id "
    "JOIN deficiencies d ON d.inspection_id=i.id "
    "WHERE f.state_code='OR' AND i.source_agency='OR-ODHS' AND i.complaint_id IS NOT NULL "
    "AND d.code IS NULL"
)

# Visits in the 36-month window that carry a citation count but no citation
# text. Oregon profiles cannot show these citations yet (MEMORY.md 2026-12-15).
# Adult foster home citations (V codes) keep their text in the narrative with
# an empty description, so either column counts as text.
MISSING_TEXT_SQL = (
    "SELECT i.id, i.complaint_id, i.inspection_date, i.inspection_type, "
    "f.name, f.external_id "
    "FROM inspections i "
    "JOIN facilities f ON f.id=i.facility_id "
    "WHERE f.state_code='OR' AND i.source_agency='OR-ODHS' AND i.complaint_id IS NOT NULL "
    "AND i.inspection_date >= CURRENT_DATE - INTERVAL '36 months' "
    "AND COALESCE(i.total_deficiency_count, 0) > 0 "
    "AND NOT EXISTS (SELECT 1 FROM deficiencies d WHERE d.inspection_id = i.id "
    "AND (NULLIF(BTRIM(d.description), '') IS NOT NULL "
    "OR NULLIF(BTRIM(d.inspector_narrative), '') IS NOT NULL))"
)

IDS_SQL = (
    "SELECT i.id, i.complaint_id, i.inspection_date, i.inspection_type, "
    "f.name, f.external_id "
    "FROM inspections i "
    "JOIN facilities f ON f.id=i.facility_id "
    "WHERE f.state_code='OR' AND i.source_agency='OR-ODHS' AND i.complaint_id IS NOT NULL "
    "AND i.id::text = ANY(%s)"
)


class ThrottleStop(Exception):
    def __init__(self, status: int) -> None:
        super().__init__(f"HTTP {status}")
        self.status = status


@dataclass
class NarrativeCounts:
    would_insert: int = 0
    would_fill: int = 0
    would_extend: int = 0
    unchanged: int = 0
    kept_longer: int = 0
    mismatch: int = 0
    ambiguous: int = 0
    would_fill_raw_narrative: int = 0
    startswith_fail: int = 0
    diff_lines: list[list[str]] = field(default_factory=list)

    def add(self, other: "NarrativeCounts") -> None:
        self.would_insert += other.would_insert
        self.would_fill += other.would_fill
        self.would_extend += other.would_extend
        self.unchanged += other.unchanged
        self.kept_longer += other.kept_longer
        self.mismatch += other.mismatch
        self.ambiguous += other.ambiguous
        self.would_fill_raw_narrative += other.would_fill_raw_narrative
        self.startswith_fail += other.startswith_fail
        self.diff_lines.extend(other.diff_lines)

    def as_dict(self) -> dict[str, int]:
        return {
            "would_insert": self.would_insert,
            "would_fill": self.would_fill,
            "would_extend": self.would_extend,
            "unchanged": self.unchanged,
            "kept_longer": self.kept_longer,
            "mismatch": self.mismatch,
            "ambiguous": self.ambiguous,
            "would_fill_raw_narrative": self.would_fill_raw_narrative,
            "startswith_fail": self.startswith_fail,
        }


def load_env() -> None:
    for name in (".env.local", ".env"):
        path = REPO_ROOT / name
        if path.is_file():
            load_dotenv(path)
            return


def get_conn() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        raise RuntimeError("DATABASE_URL not set")
    return psycopg.connect(url)


def make_session() -> requests.Session:
    """Session used by the bare watch-scan call. Unchanged from the previous loader."""
    session = requests.Session()
    session.headers["User-Agent"] = "StarlynnCare-bot/1.0 (+https://starlynn.care)"
    return session


def make_selection_session() -> requests.Session:
    """Selection modes do not use urllib3's retry list, so a 429 or 503 is visible."""
    return make_http_session(retry_total=0, user_agent=RESEARCH_UA)


def citation_accordion_present(html: str) -> bool:
    if re.search(r"id=[\"']tag[A-Za-z]\d+", html):
        return True
    if re.search(r"class=[\"'][^\"']*accordion", html, re.IGNORECASE):
        return True
    return False


def fetch_detail_html(
    session: requests.Session,
    event_id: str,
    *,
    stop_on_throttle: bool = False,
) -> str | None:
    """Return detail HTML, or None when the response is not a citation page.

    A non-200 status, an empty body, or a body without the citation accordion
    is a failure. The page is not parsed and nothing is stored.
    Selection modes stop the run on the first HTTP 429, 403, or 503.
    """
    params = {"eventID": event_id, "parentController": "Providers"}
    try:
        resp = session.get(DETAILS_URL, params=params, timeout=20)
    except Exception as exc:
        print(f"    HTTP error for {event_id}: {exc}", file=sys.stderr)
        return None
    status = getattr(resp, "status_code", 0)
    if stop_on_throttle and status in (429, 403, 503):
        print(f"    HTTP {status} for {event_id}; stopping", file=sys.stderr)
        raise ThrottleStop(status)
    if status != 200:
        print(f"    HTTP {status} for {event_id}", file=sys.stderr)
        return None
    body = resp.text or ""
    if not body.strip():
        print(f"    empty body for {event_id}", file=sys.stderr)
        return None
    if not citation_accordion_present(body):
        print(f"    no citation accordion for {event_id}", file=sys.stderr)
        return None
    return body


def split_narrative_and_poc(text: str) -> tuple[str, str]:
    """Split citation body into inspector narrative vs plan of correction."""
    poc_match = re.search(r"\n\s*1\.\s", text)
    if poc_match:
        narrative = text[: poc_match.start()].strip()
        poc = text[poc_match.start() :].strip()
    else:
        narrative = text.strip()
        poc = ""
    return narrative, poc


def split_description_and_narrative(body: str) -> tuple[str, str]:
    """Separate the regulation text from the finding. The finding starts at 'Based on'."""
    based_on_match = re.search(r"Based on\s", body, re.IGNORECASE)
    if based_on_match:
        description = body[: based_on_match.start()].strip()
        rest = body[based_on_match.start() :].strip()
    else:
        description = ""
        rest = body.strip()
    return description, rest


def parse_citations(html: str) -> list[dict[str, Any]]:
    """Parse citation accordion blocks. Text is returned whole."""
    soup = BeautifulSoup(html, "html.parser")
    citations: list[dict[str, Any]] = []

    for div in soup.find_all("div", id=re.compile(r"^tag[A-Z]\d+")):
        raw_id = div.get("id", "")
        code = raw_id.replace("tag", "", 1) if isinstance(raw_id, str) else ""

        paragraphs = [p.get_text(separator=" ", strip=True) for p in div.find_all("p")]
        if not paragraphs:
            raw = div.get_text(separator="\n", strip=True)
        else:
            raw = "\n\n".join(paragraphs)

        description, rest = split_description_and_narrative(raw)
        narrative, poc = split_narrative_and_poc(rest)

        citations.append(
            {
                "code": code,
                "description": description or None,
                "inspector_narrative": narrative or None,
                "plan_of_correction": poc or None,
            }
        )

    return citations


def classify_column(stored: str | None, new: str | None) -> str:
    """Decide one column. Never shortens stored text and never replaces it with empty."""
    new_text = "" if new is None else str(new)
    if new_text.strip() == "":
        return "skip_empty_new"
    stored_text = "" if stored is None else str(stored)
    if stored_text.strip() == "":
        return "fill"
    if new_text == stored_text:
        return "unchanged"
    if len(new_text) > len(stored_text) and new_text.startswith(stored_text):
        return "extend"
    if len(new_text) < len(stored_text) and stored_text.startswith(new_text):
        return "kept_longer"
    return "mismatch"


def _length(value: str | None) -> int:
    if value is None:
        return 0
    return len(value)


def narrative_value_empty(raw: object) -> bool:
    if raw is None:
        return True
    parsed: object = raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return True
    if not isinstance(parsed, dict):
        return True
    value = parsed.get("narrative")
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def group_citations_by_code(
    citations: list[dict[str, Any]],
) -> list[tuple[str, list[dict[str, Any]]]]:
    """Group one page's blocks by code, keeping page order inside each code."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for citation in citations:
        code = citation.get("code")
        if not code:
            continue
        key = str(code)
        if key not in grouped:
            order.append(key)
            grouped[key] = []
        grouped[key].append(citation)
    return [(code, grouped[code]) for code in order]


def _text_preview(value: str | None) -> str:
    text = "" if value is None else str(value)
    return f"{len(text)}:{text[:DIFF_PREVIEW]}"


def _ambiguous_diff(
    inspection_id: str,
    code: str,
    blocks: list[dict[str, Any]],
    stored_rows: list[tuple[Any, ...]],
) -> list[str]:
    """Page texts (length and first 120 characters) plus stored ids and lengths."""
    page = " | ".join(_text_preview(block.get("inspector_narrative")) for block in blocks)
    stored = " | ".join(
        f"id={row[0]} len={_length(row[2])}" for row in stored_rows
    )
    return [inspection_id, code, "", "ambiguous", stored, page]


def _note_ambiguous(
    counts: NarrativeCounts,
    inspection_id: str,
    code: str,
    blocks: list[dict[str, Any]],
    stored_rows: list[tuple[Any, ...]],
    message: str,
) -> None:
    counts.ambiguous += 1
    print(message, file=sys.stderr)
    counts.diff_lines.append(_ambiguous_diff(inspection_id, code, blocks, stored_rows))


def _note_planned_narrative(planned_adds: list[Any] | None, narrative: Any) -> None:
    if planned_adds is not None:
        planned_adds.append(narrative)


def _insert_citation(
    cur: Any,
    counts: NarrativeCounts,
    inspection_id: str,
    code: str,
    citation: dict[str, Any],
    *,
    dry_run: bool,
    planned_adds: list[Any] | None = None,
) -> None:
    counts.would_insert += 1
    for column in TEXT_COLUMNS:
        counts.diff_lines.append(
            _diff_row(
                inspection_id,
                code,
                column,
                "would_insert",
                None,
                citation.get(column),
            )
        )
    _note_planned_narrative(planned_adds, citation.get("inspector_narrative"))
    if dry_run:
        return
    cur.execute(
        INSERT_SQL,
        (
            inspection_id,
            code,
            citation.get("description"),
            citation.get("inspector_narrative"),
            citation.get("plan_of_correction"),
        ),
    )


def _plan_columns(
    citation: dict[str, Any],
    stored_row: tuple[Any, ...],
) -> tuple[bool, str, dict[str, str], list[tuple[str, str, Any, Any]]]:
    """Return whether the pair conflicts, the row id, the safe writes, and the column events."""
    row_id, stored_description, stored_narrative, stored_plan = stored_row
    stored = {
        "description": stored_description,
        "inspector_narrative": stored_narrative,
        "plan_of_correction": stored_plan,
    }
    updates: dict[str, str] = {}
    events: list[tuple[str, str, Any, Any]] = []
    failed = False
    for column in TEXT_COLUMNS:
        new_value = citation.get(column)
        action = classify_column(stored[column], new_value)
        events.append((column, action, stored[column], new_value))
        if action == "mismatch":
            failed = True
        elif action in ("fill", "extend"):
            updates[column] = str(new_value)
    return failed, str(row_id), updates, events


def _record_column_events(
    counts: NarrativeCounts,
    inspection_id: str,
    code: str,
    events: list[tuple[str, str, Any, Any]],
) -> None:
    recorded = {
        "fill": "would_fill",
        "extend": "would_extend",
        "kept_longer": "kept_longer",
        "mismatch": "mismatch",
        "skip_empty_new": "skip_empty_new",
    }
    for column, action, stored_value, new_value in events:
        if action == "unchanged":
            counts.unchanged += 1
            continue
        if action == "fill":
            counts.would_fill += 1
        elif action == "extend":
            counts.would_extend += 1
        elif action == "kept_longer":
            counts.kept_longer += 1
        elif action == "mismatch":
            counts.mismatch += 1
            print(
                f"MISMATCH {code} {column} "
                f"stored_len={_length(stored_value)} new_len={_length(new_value)}",
                file=sys.stderr,
            )
        counts.diff_lines.append(
            _diff_row(
                inspection_id,
                code,
                column,
                recorded.get(action, action),
                stored_value,
                new_value if isinstance(new_value, str) else None,
            )
        )


def _write_updates(cur: Any, row_id: str, updates: dict[str, str], *, dry_run: bool) -> None:
    if not updates or dry_run:
        return
    assignments = ", ".join(f"{column} = %s" for column in updates)
    cur.execute(
        f"UPDATE deficiencies SET {assignments} WHERE id = %s",
        tuple(updates[column] for column in updates) + (row_id,),
    )


def _apply_single_code(
    cur: Any,
    counts: NarrativeCounts,
    inspection_id: str,
    code: str,
    citation: dict[str, Any],
    rows: list[tuple[Any, ...]],
    *,
    dry_run: bool,
    planned_adds: list[Any] | None = None,
) -> None:
    if len(rows) > 1:
        _note_ambiguous(
            counts,
            inspection_id,
            code,
            [citation],
            rows,
            f"AMBIGUOUS {code}",
        )
        return
    if len(rows) == 0:
        _insert_citation(
            cur,
            counts,
            inspection_id,
            code,
            citation,
            dry_run=dry_run,
            planned_adds=planned_adds,
        )
        return
    failed, row_id, updates, events = _plan_columns(citation, rows[0])
    _record_column_events(counts, inspection_id, code, events)
    if failed:
        counts.startswith_fail += 1
        return
    if "inspector_narrative" in updates:
        _note_planned_narrative(planned_adds, updates["inspector_narrative"])
    _write_updates(cur, row_id, updates, dry_run=dry_run)


def _apply_repeated_code(
    cur: Any,
    counts: NarrativeCounts,
    inspection_id: str,
    code: str,
    blocks: list[dict[str, Any]],
    rows: list[tuple[Any, ...]],
    *,
    dry_run: bool,
    planned_adds: list[Any] | None = None,
) -> None:
    """Several blocks share a code. Insert all, pair all, or write nothing."""
    if len(rows) == 0:
        for block in blocks:
            _insert_citation(
                cur,
                counts,
                inspection_id,
                code,
                block,
                dry_run=dry_run,
                planned_adds=planned_adds,
            )
        return
    if len(rows) != len(blocks):
        _note_ambiguous(
            counts,
            inspection_id,
            code,
            blocks,
            rows,
            f"AMBIGUOUS {code} page={len(blocks)} stored={len(rows)}",
        )
        return
    plans = [_plan_columns(block, row) for block, row in zip(blocks, rows)]
    if any(failed for failed, _row_id, _updates, _events in plans):
        _note_ambiguous(
            counts,
            inspection_id,
            code,
            blocks,
            rows,
            f"AMBIGUOUS {code} repeated on page",
        )
        return
    for failed, row_id, updates, events in plans:
        _record_column_events(counts, inspection_id, code, events)
        if failed:
            continue
        if "inspector_narrative" in updates:
            _note_planned_narrative(planned_adds, updates["inspector_narrative"])
        _write_updates(cur, row_id, updates, dry_run=dry_run)


def _diff_row(
    inspection_id: str,
    code: str,
    column: str,
    action: str,
    stored: str | None,
    new: str | None,
) -> list[str]:
    return [
        inspection_id,
        code,
        column,
        action,
        str(_length(stored)),
        str(_length(new)),
    ]


def apply_citations(
    conn: Any,
    inspection_id: str,
    citations: list[dict[str, Any]],
    *,
    dry_run: bool,
) -> NarrativeCounts:
    """Compare parsed citations with stored coded rows and write only safe changes.

    Dry run issues the lookup SELECT and does not insert, update, or commit.
    Rows with a null code are never matched.
    """
    counts = NarrativeCounts()
    if not citations:
        return counts

    combined = "\n\n".join(
        c["inspector_narrative"] for c in citations if c.get("inspector_narrative")
    )

    with conn.cursor() as cur:
        previous_state = snapshot_citation_state(cur, [str(inspection_id)])
        planned_adds: list[Any] = []
        if not dry_run:
            cur.execute("SAVEPOINT sp_narr")
        try:
            for code, blocks in group_citations_by_code(citations):
                if dry_run:
                    for block in blocks:
                        print(
                            f"      [{code}] description_len={_length(block.get('description'))} "
                            f"narrative_len={_length(block.get('inspector_narrative'))} "
                            f"poc_len={_length(block.get('plan_of_correction'))}"
                        )
                cur.execute(LOOKUP_SQL, (inspection_id, code))
                rows = list(cur.fetchall())
                if len(blocks) == 1:
                    _apply_single_code(
                        cur,
                        counts,
                        inspection_id,
                        code,
                        blocks[0],
                        rows,
                        dry_run=dry_run,
                        planned_adds=planned_adds,
                    )
                else:
                    _apply_repeated_code(
                        cur,
                        counts,
                        inspection_id,
                        code,
                        blocks,
                        rows,
                        dry_run=dry_run,
                        planned_adds=planned_adds,
                    )

            cur.execute(RAW_NARRATIVE_SQL, (inspection_id,))
            raw_row = cur.fetchone()
            raw_value = raw_row[0] if raw_row else None
            if combined and narrative_value_empty(raw_value):
                counts.would_fill_raw_narrative += 1
                if not dry_run:
                    cur.execute(
                        RAW_NARRATIVE_UPDATE_SQL,
                        (json.dumps({"narrative": combined}), inspection_id),
                    )
            incoming = list((previous_state.get(str(inspection_id)) or {}).get("narratives") or [])
            incoming.extend(planned_adds)
            if dry_run:
                clear_stale_summaries(
                    cur,
                    previous_state=previous_state,
                    incoming_narratives={str(inspection_id): incoming},
                    dry_run=True,
                )
            else:
                invalidate_after_deficiency_write(cur, previous_state)
                cur.execute("RELEASE SAVEPOINT sp_narr")
        except Exception:
            if not dry_run:
                cur.execute("ROLLBACK TO SAVEPOINT sp_narr")
                cur.execute("RELEASE SAVEPOINT sp_narr")
            raise

    return counts


def write_diff_file(path: str, lines: list[list[str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for line in lines:
            writer.writerow(line)


def print_counts(counts: NarrativeCounts) -> None:
    print(
        "counts "
        f"would_insert={counts.would_insert} "
        f"would_fill={counts.would_fill} "
        f"would_extend={counts.would_extend} "
        f"unchanged={counts.unchanged} "
        f"kept_longer={counts.kept_longer} "
        f"mismatch={counts.mismatch} "
        f"ambiguous={counts.ambiguous} "
        f"would_fill_raw_narrative={counts.would_fill_raw_narrative} "
        f"startswith_fail={counts.startswith_fail}"
    )


def read_id_file(path: str) -> list[str]:
    ids: list[str] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        ids.append(stripped)
    return ids


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load Oregon inspection narratives.")
    parser.add_argument("--smoke", action="store_true", help="3 facilities, recent inspections")
    parser.add_argument("--publishable-only", action="store_true")
    parser.add_argument("--facility-id", help="Single facility UUID")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true", help="Fetch and compare. No writes.")
    parser.add_argument(
        "--write",
        action="store_true",
        help="Required with a selection flag. On a bare run, writing is already the default.",
    )
    parser.add_argument("--capped-only", action="store_true")
    parser.add_argument("--attached-only", action="store_true")
    parser.add_argument(
        "--missing-text-only",
        action="store_true",
        help="Visits in the last 36 months with a citation count and no citation text.",
    )
    parser.add_argument("--inspection-ids-file")
    parser.add_argument("--diff-file", help="CSV of column decisions that are not unchanged. Lengths only.")
    return parser.parse_args(argv)


def guard_cli(args: argparse.Namespace) -> bool:
    """Return True when this invocation should write.

    Selection flags require exactly one of --dry-run or --write. A bare call
    writes unless --dry-run is set. --write with --dry-run exits 2.
    """
    selected = [
        args.capped_only,
        args.attached_only,
        args.missing_text_only,
        bool(args.inspection_ids_file),
    ]
    if sum(bool(item) for item in selected) > 1:
        print(
            "ERROR: pass only one of --capped-only, --attached-only, --missing-text-only, "
            "--inspection-ids-file",
            file=sys.stderr,
        )
        raise SystemExit(2)
    if args.dry_run and args.write:
        print("ERROR: pass only one of --dry-run or --write", file=sys.stderr)
        raise SystemExit(2)
    if any(selected) and not args.dry_run and not args.write:
        print(
            "ERROR: --capped-only, --attached-only, --missing-text-only, and "
            "--inspection-ids-file require exactly one of --dry-run or --write",
            file=sys.stderr,
        )
        raise SystemExit(2)
    if args.dry_run:
        return False
    return True


def _select_inspections(conn: Any, args: argparse.Namespace) -> list[tuple]:
    if args.capped_only or args.attached_only or args.missing_text_only:
        if args.capped_only:
            sql = CAPPED_ONLY_SQL
        elif args.attached_only:
            sql = ATTACHED_ONLY_SQL
        else:
            sql = MISSING_TEXT_SQL
        params: list[Any] = []
        if args.facility_id:
            sql += " AND f.id = %s"
            params.append(args.facility_id)
        if args.missing_text_only:
            # Published homes first, then the newest visits.
            sql += " ORDER BY f.publishable DESC, i.inspection_date DESC"
        if args.limit:
            sql += " LIMIT %s"
            params.append(args.limit)
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return list(cur.fetchall())

    if args.inspection_ids_file:
        wanted = read_id_file(args.inspection_ids_file)
        sql = IDS_SQL
        params = [wanted]
        if args.facility_id:
            sql += " AND f.id = %s"
            params.append(args.facility_id)
        with conn.cursor() as cur:
            cur.execute(sql, tuple(params))
            rows = list(cur.fetchall())
        found = {str(row[0]) for row in rows}
        for ident in wanted:
            if ident not in found:
                print(f"SKIPPED {ident}")
        if args.limit is not None:
            rows = rows[: args.limit]
        return rows

    where = [
        "f.state_code = 'OR'",
        "i.source_agency = 'OR-ODHS'",
        "i.complaint_id IS NOT NULL",
    ]
    params = []
    if args.facility_id:
        where.append("f.id = %s")
        params.append(args.facility_id)
    elif args.smoke or args.publishable_only:
        where.append("f.publishable = true")
    order = "ORDER BY f.name, i.inspection_date DESC"
    limit_sql = ""
    if args.smoke:
        limit_sql = "LIMIT 9"
    elif args.limit:
        limit_sql = "LIMIT %s"
        params.append(args.limit)
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT i.id, i.complaint_id, i.inspection_date, i.inspection_type,
                   f.name, f.external_id
            FROM inspections i
            JOIN facilities f ON f.id = i.facility_id
            WHERE {" AND ".join(where)}
            {order}
            {limit_sql}
            """,
            params,
        )
        return list(cur.fetchall())


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    write = guard_cli(args)
    dry_run = not write
    selection = bool(args.capped_only or args.attached_only or args.inspection_ids_file)

    load_env()
    conn = get_conn()
    session = make_selection_session() if selection else make_session()

    try:
        inspections = _select_inspections(conn, args)
        print(f"Inspections to process: {len(inspections)}")
        if not inspections:
            print("Nothing to do.")
            return

        totals = NarrativeCounts()
        ok = empty = fail = 0
        consecutive_failures = 0

        def pace() -> float:
            if selection:
                return SELECTION_DELAY
            return REQUEST_DELAY + random.random() * 0.3

        for insp_id, event_id, insp_date, insp_type, fac_name, _ext_id in inspections:
            print(f"\n→ {str(fac_name)[:50]} | {event_id} | {insp_date} | {insp_type}")
            try:
                html = fetch_detail_html(
                    session, str(event_id), stop_on_throttle=selection
                )
            except ThrottleStop as exc:
                print(f"stopped: {exc}; done {ok}", file=sys.stderr)
                fail += 1
                raise SystemExit(1)
            if not html:
                fail += 1
                if selection:
                    consecutive_failures += 1
                    if consecutive_failures >= 3:
                        print(
                            f"stopped: three consecutive failures; done {ok}",
                            file=sys.stderr,
                        )
                        raise SystemExit(1)
                time.sleep(pace())
                continue
            consecutive_failures = 0

            citations = parse_citations(html)
            print(f"  Found {len(citations)} citations")
            if not citations:
                empty += 1
                time.sleep(pace())
                continue

            try:
                counts = apply_citations(conn, str(insp_id), citations, dry_run=dry_run)
                totals.add(counts)
                if write:
                    conn.commit()
                print(
                    f"  {'parsed' if dry_run else 'Stored'} "
                    f"{counts.would_insert} new, {counts.would_fill} fill, "
                    f"{counts.would_extend} extend"
                )
                ok += 1
            except Exception as exc:
                print(f"  DB error: {exc}", file=sys.stderr)
                fail += 1

            time.sleep(pace())

        print_counts(totals)
        if args.diff_file:
            write_diff_file(args.diff_file, totals.diff_lines)
        print(f"\nDone — ok: {ok}, pages without citation blocks: {empty}, failed: {fail}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
