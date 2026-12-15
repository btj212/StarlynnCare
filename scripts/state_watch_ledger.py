#!/usr/bin/env python3
"""Shared state-scan ledger and material-change fingerprinting."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import psycopg
from psycopg.rows import dict_row, tuple_row


@dataclass(frozen=True)
class StateCounts:
    facilities: int
    inspections: int
    deficiencies: int


def _json_default(value: Any) -> str:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value)


def fingerprint(payload: dict[str, Any]) -> str:
    normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=_json_default)
    return hashlib.sha256(normalized.encode()).hexdigest()


def require_tables(conn: psycopg.Connection) -> None:
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_name IN (
                'state_scan_runs',
                'state_scan_sources',
                'state_scan_facility_deltas',
                'watch_alert_deliveries',
                'area_watchers'
              )
            """
        )
        if cur.fetchone()[0] != 5:
            raise RuntimeError(
                "State Watch tables are missing. Apply "
                "supabase/migrations/0060_state_watch_automation.sql first."
            )


def state_counts(conn: psycopg.Connection, state_code: str) -> StateCounts:
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute(
            """
            SELECT
              COUNT(DISTINCT f.id),
              COUNT(DISTINCT i.id),
              COUNT(DISTINCT d.id)
            FROM facilities f
            LEFT JOIN inspections i ON i.facility_id = f.id
            LEFT JOIN deficiencies d ON d.inspection_id = i.id
            WHERE f.state_code = %s
            """,
            (state_code,),
        )
        row = cur.fetchone()
    return StateCounts(*(int(value or 0) for value in row))


_HEADER_CITATION = re.compile(r"^[A-Z]0000$")
_EXCLUDED_CITATION_CODES = frozenset({"C0010", "M9999"})
_ZERO_CITATION_PHRASE = re.compile(
    r"(\+0 citations|(?<!\d)0 citations|no citations|no new citations)",
    re.IGNORECASE,
)
_STATES_WITHOUT_CITATION_CLAUSE = frozenset({"OR", "OREGON", "TX", "TEXAS"})

# Same rule as the site helper isCountableCitation. A blank code counts,
# except in Oregon, where a missing code is an old attached row the site hides.
# Header rows (C0000 and the like) and C0010 / M9999 do not count.
COUNTABLE_CITATION_SQL = """
d.code IS NULL
OR btrim(d.code) = ''
OR (
  upper(btrim(d.code)) <> 'C0010'
  AND upper(btrim(d.code)) <> 'M9999'
  AND upper(btrim(d.code)) !~ '^[A-Z]0000$'
)
"""

# Oregon null-code rows are not citations. Mirrors isCountableCitationFor.
OREGON_COUNTABLE_CITATION_SQL = """
d.code IS NOT NULL
AND btrim(d.code) <> ''
AND upper(btrim(d.code)) <> 'C0010'
AND upper(btrim(d.code)) <> 'M9999'
AND upper(btrim(d.code)) !~ '^[A-Z]0000$'
"""


def countable_citation_sql(state_code: str | None) -> str:
    """The SQL predicate for one state's alert citation count."""
    if str(state_code or "").strip().upper() in {"OR", "OREGON"}:
        return OREGON_COUNTABLE_CITATION_SQL
    return COUNTABLE_CITATION_SQL


def is_countable_citation(code: str | None, state_code: str | None = None) -> bool:
    """True when a deficiency row belongs in a family-alert citation count."""
    if str(state_code or "").strip().upper() in {"OR", "OREGON"}:
        if code is None or str(code).strip() == "":
            return False
    if code is None:
        return True
    cleaned = str(code).strip().upper()
    if not cleaned:
        return True
    if cleaned in _EXCLUDED_CITATION_CODES or _HEADER_CITATION.match(cleaned):
        return False
    return True


def capture_facility_state(
    conn: psycopg.Connection,
    state_code: str,
) -> dict[str, dict[str, Any]]:
    """Return one stable, public-record fingerprint payload per facility."""
    with conn.cursor(row_factory=dict_row) as cur:
        citation_sql = countable_citation_sql(state_code)
        cur.execute(
            """
            WITH inspection_rollup AS (
              SELECT
                i.facility_id,
                COUNT(DISTINCT i.id)::int AS inspection_count,
                COUNT(d.id) FILTER (WHERE """ + citation_sql + """)::int AS deficiency_count,
                COUNT(d.id)::int AS deficiency_rows,
                MAX(i.inspection_date) AS latest_inspection_date,
                md5(
                  COALESCE(
                    string_agg(
                      concat_ws(
                        '|',
                        i.inspection_date,
                        i.inspection_type,
                        i.is_complaint,
                        i.source_url,
                        i.source_agency,
                        d.ftag,
                        d.code,
                        d.category,
                        d.scope,
                        d.severity,
                        d.class,
                        d.immediate_jeopardy,
                        d.is_repeat,
                        d.description,
                        d.inspector_narrative,
                        d.harm_description,
                        d.residents_affected,
                        d.corrected_date,
                        d.status
                      ),
                      E'\\n' ORDER BY
                        concat_ws(
                          '|',
                          i.inspection_date,
                          i.inspection_type,
                          i.is_complaint,
                          i.source_url,
                          i.source_agency,
                          d.ftag,
                          d.code,
                          d.category,
                          d.scope,
                          d.severity,
                          d.class,
                          d.immediate_jeopardy,
                          d.is_repeat,
                          d.description,
                          d.inspector_narrative,
                          d.harm_description,
                          d.residents_affected,
                          d.corrected_date,
                          d.status
                        ),
                        i.id,
                        d.id
                    ),
                    ''
                  )
                ) AS record_fingerprint
              FROM inspections i
              LEFT JOIN deficiencies d ON d.inspection_id = i.id
              JOIN facilities f ON f.id = i.facility_id
              WHERE f.state_code = %s
              GROUP BY i.facility_id
            )
            SELECT
              f.id::text AS facility_id,
              f.name,
              f.slug,
              f.city,
              f.city_slug,
              f.license_number,
              f.license_status,
              f.publishable,
              f.serves_memory_care,
              f.memory_care_disclosure_filed,
              COALESCE(r.inspection_count, 0) AS inspection_count,
              COALESCE(r.deficiency_count, 0) AS deficiency_count,
              COALESCE(r.deficiency_rows, 0) AS deficiency_rows,
              (
                SELECT SUM(i2.total_deficiency_count)::int
                FROM inspections i2
                WHERE i2.facility_id = f.id
              ) AS stored_cited_count,
              r.latest_inspection_date,
              COALESCE(r.record_fingerprint, md5('')) AS record_fingerprint
            FROM facilities f
            LEFT JOIN inspection_rollup r ON r.facility_id = f.id
            WHERE f.state_code = %s
            """,
            (state_code, state_code),
        )
        rows = cur.fetchall()

    snapshots: dict[str, dict[str, Any]] = {}
    for row in rows:
        payload = dict(row)
        deficiency_rows = int(payload.pop("deficiency_rows", 0) or 0)
        raw_stored = payload.get("stored_cited_count")
        if raw_stored is None:
            payload["stored_cited_count"] = None
            payload["citations_loaded"] = False
        else:
            stored_cited = int(raw_stored)
            payload["stored_cited_count"] = stored_cited
            payload["citations_loaded"] = deficiency_rows > 0 or stored_cited == 0
        payload["state_code"] = str(state_code or "").strip().upper()
        facility_id = payload.pop("facility_id")
        facility_payload = {
            key: payload[key]
            for key in (
                "name",
                "slug",
                "city",
                "city_slug",
                "license_number",
                "license_status",
                "publishable",
                "serves_memory_care",
                "memory_care_disclosure_filed",
            )
        }
        snapshots[facility_id] = {
            **payload,
            "facility_fingerprint": fingerprint(facility_payload),
        }
    return snapshots


def begin_scan(
    conn: psycopg.Connection,
    state_code: str,
    counts: StateCounts,
    metadata: dict[str, Any] | None = None,
) -> str:
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute(
            """
            INSERT INTO state_scan_runs (
              state_code,
              facilities_before,
              inspections_before,
              deficiencies_before,
              metadata
            )
            VALUES (%s, %s, %s, %s, %s::jsonb)
            RETURNING id::text
            """,
            (
                state_code,
                counts.facilities,
                counts.inspections,
                counts.deficiencies,
                json.dumps(metadata or {}),
            ),
        )
        scan_run_id = cur.fetchone()[0]
    conn.commit()
    return scan_run_id


def record_source(
    conn: psycopg.Connection,
    scan_run_id: str,
    source: str,
    *,
    status: str,
    records_before: int | None = None,
    records_after: int | None = None,
    watermark: str | None = None,
    error: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO state_scan_sources (
              scan_run_id,
              source,
              completed_at,
              status,
              records_before,
              records_after,
              watermark,
              error,
              metadata
            )
            VALUES (%s, %s, now(), %s, %s, %s, %s, %s, %s::jsonb)
            ON CONFLICT (scan_run_id, source) DO UPDATE SET
              completed_at = EXCLUDED.completed_at,
              status = EXCLUDED.status,
              records_before = EXCLUDED.records_before,
              records_after = EXCLUDED.records_after,
              watermark = EXCLUDED.watermark,
              error = EXCLUDED.error,
              metadata = EXCLUDED.metadata
            """,
            (
                scan_run_id,
                source,
                status,
                records_before,
                records_after,
                watermark,
                error[:1000] if error else None,
                json.dumps(metadata or {}),
            ),
        )
    conn.commit()


def _known_count(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _stored_count_unknown(before: dict[str, Any] | None, after: dict[str, Any]) -> bool:
    """True when a side names a stored count and that count was not measured."""
    for side in (before, after):
        if side is not None and "stored_cited_count" in side and side.get("stored_cited_count") is None:
            return True
    return False


def _citation_clause(before: dict[str, Any] | None, after: dict[str, Any]) -> str | None:
    """The citation half of a family note.

    Oregon and Texas notes never include a citation count. A count of 0, or a
    count that was not measured, is left off entirely. A positive change is
    the only citation phrase a family note may print.
    """
    state = str(after.get("state_code") or "").strip().upper()
    if state in _STATES_WITHOUT_CITATION_CLAUSE:
        return None
    if after.get("citations_loaded") is False or _stored_count_unknown(before, after):
        return None
    before_count = _known_count((before or {}).get("deficiency_count"))
    after_count = _known_count(after.get("deficiency_count"))
    if before_count is None or after_count is None:
        return None
    delta = after_count - before_count
    if delta <= 0:
        return None
    clause = f"{delta:+d} citations"
    if _ZERO_CITATION_PHRASE.search(clause):
        return None
    return clause


def _delta_summary(before: dict[str, Any] | None, after: dict[str, Any]) -> tuple[str, str]:
    if before is None:
        return "facility_added", f"New facility record: {after['name']} in {after['city']}"
    if before["record_fingerprint"] != after["record_fingerprint"]:
        inspection_delta = after["inspection_count"] - before["inspection_count"]
        bits: list[str] = []
        if inspection_delta != 0:
            bits.append(f"{inspection_delta:+d} inspections")
        clause = _citation_clause(before, after)
        if clause:
            bits.append(clause)
        detail = ", ".join(bits)
        if detail:
            text = f"{after['name']}: inspection record changed ({detail})"
        else:
            text = f"{after['name']}: inspection record changed"
        return "inspection_record_changed", text
    return "facility_updated", f"{after['name']}: license or publication record changed"


def is_family_facing_delta(
    before: dict[str, Any] | None,
    after: dict[str, Any],
) -> bool:
    return bool(after.get("publishable")) or bool(before and before.get("publishable"))


def complete_scan(
    conn: psycopg.Connection,
    scan_run_id: str,
    before: dict[str, dict[str, Any]],
    after: dict[str, dict[str, Any]],
    counts: StateCounts,
    *,
    source_failures: list[str],
    status: str | None = None,
) -> int:
    changes = 0
    with conn.cursor() as cur:
        for facility_id, after_payload in after.items():
            before_payload = before.get(facility_id)
            if not is_family_facing_delta(before_payload, after_payload):
                continue
            facility_changed = (
                before_payload is None
                or before_payload["facility_fingerprint"]
                != after_payload["facility_fingerprint"]
            )
            record_changed = (
                before_payload is None
                or before_payload["record_fingerprint"]
                != after_payload["record_fingerprint"]
            )
            if not facility_changed and not record_changed:
                continue

            change_type, summary = _delta_summary(before_payload, after_payload)
            delta_fp = fingerprint(
                {
                    "facility_id": facility_id,
                    "change_type": change_type,
                    "after": after_payload,
                }
            )
            cur.execute(
                """
                INSERT INTO state_scan_facility_deltas (
                  scan_run_id,
                  facility_id,
                  change_type,
                  summary,
                  before_payload,
                  after_payload,
                  fingerprint
                )
                VALUES (%s, %s, %s, %s, %s::jsonb, %s::jsonb, %s)
                ON CONFLICT (scan_run_id, fingerprint) DO NOTHING
                """,
                (
                    scan_run_id,
                    facility_id,
                    change_type,
                    summary,
                    json.dumps(before_payload, default=_json_default) if before_payload else None,
                    json.dumps(after_payload, default=_json_default),
                    delta_fp,
                ),
            )
            changes += cur.rowcount

        if status is None:
            status = "partial" if source_failures else "completed"
        elif status not in ("completed", "partial"):
            raise ValueError(f"complete_scan status must be completed or partial, not {status}")
        cur.execute(
            """
            UPDATE state_scan_runs
            SET completed_at = now(),
                status = %s,
                facilities_after = %s,
                inspections_after = %s,
                deficiencies_after = %s,
                changes_detected = %s,
                error = %s
            WHERE id = %s
            """,
            (
                status,
                counts.facilities,
                counts.inspections,
                counts.deficiencies,
                changes,
                "; ".join(source_failures)[:2000] if source_failures else None,
                scan_run_id,
            ),
        )
    conn.commit()
    return changes


STALE_RUNNING_SQL = """
SELECT id::text AS id, state_code, started_at, status
FROM state_scan_runs
WHERE status = 'running'
  AND started_at < now() - interval '12 hours'
ORDER BY started_at
""".strip()


def select_stale_running(conn: psycopg.Connection) -> list[dict[str, Any]]:
    """Print scan rows left running for more than 12 hours. Does not update them."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(STALE_RUNNING_SQL)
        rows = [dict(row) for row in cur.fetchall()]
    for row in rows:
        print(f"stale running\t{row['id']}\t{row['state_code']}\t{row['started_at']}")
    print(f"stale running rows: {len(rows)}")
    return rows


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="State scan ledger helpers")
    parser.add_argument(
        "--close-stale-dry-run",
        action="store_true",
        help="Print state_scan_runs still running after 12 hours. Does not update them.",
    )
    args = parser.parse_args(argv)
    if not args.close_stale_dry_run:
        parser.error("pass --close-stale-dry-run")
    from validate._lib import get_conn

    with get_conn() as conn:
        select_stale_running(conn)
    return 0


def fail_scan(conn: psycopg.Connection, scan_run_id: str, error: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE state_scan_runs
            SET completed_at = now(), status = 'failed', error = %s
            WHERE id = %s
            """,
            (error[:2000], scan_run_id),
        )
    conn.commit()


if __name__ == "__main__":
    raise SystemExit(main())
