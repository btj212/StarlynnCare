#!/usr/bin/env python3
"""
Layer 5 — Post-ingest validation hook for StarlynnCare.

Lightweight checks to run immediately after any scraper ingest.
Chain after a scraper run:
    python3 scrapers/mn_alrc_ingest.py && python3 scripts/validate/post_ingest_check.py --state MN

    # Or without an expected previous count:
    python3 scripts/validate/post_ingest_check.py --state CA

Exit 0 = all checks passed. Exit 1 = one or more checks failed.

A quiet week is a success. These checks do not fail because facility rows
were left untouched, or because a state stores inspections on the inspection
row rather than facilities.last_inspection_date. They fail when the published
set shrinks, ranks collapse, a state that publishes bed counts loses them, or
published homes no longer have inspection rows.

Flags:
    --state STATE     State code to validate (required, e.g. CA, OR, WA, MN, TX)
    --prev-count N    Expected minimum row count before this ingest (optional).
                      If provided, asserts current count >= N. Use the output of
                      a pre-ingest SELECT COUNT(*) to catch accidental deletes.
    --allow-shrink    Allow the row count to decrease (use when intentionally removing
                      facilities, e.g. unpublishing). Suppresses the shrink check.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate._lib import check, get_conn, run_all_checks  # noqa: E402

# Same allowance as the global "beds not null/zero" invariant, applied per state.
BED_NULL_ALLOWANCE = 5
# Same bar as db_invariants: a published home should have an inspection row.
INSPECTION_COVERAGE_MIN = 0.90


def bed_counts_are_published(publishable: int, beds_null: int) -> bool:
    """True when this state stores a bed count on at least one published home.

    Illinois publishes none. A column that is null for the whole state is the
    shape of that source, not evidence that this week's scrape failed.
    """
    return publishable > 0 and beds_null < publishable


def bed_nulls_pass(beds_null: int, allowance: int = BED_NULL_ALLOWANCE) -> bool:
    """A handful of missing bed counts matches the existing global allowance."""
    return beds_null <= allowance


def inspection_coverage_passes(
    with_inspection: int,
    publishable: int,
    minimum: float = INSPECTION_COVERAGE_MIN,
) -> bool:
    """The inspection row is the record. A blank facilities.last_inspection_date is not a failed scan."""
    if publishable == 0:
        return True
    return (with_inspection / publishable) >= minimum


def _check_row_count(cur, state: str, prev_count: int | None, allow_shrink: bool) -> None:
    """Row count for the state must not have decreased."""
    print(f"\n[Row count — {state}]")
    cur.execute(
        """
        SELECT COUNT(*) AS n
        FROM facilities
        WHERE state_code = %s AND publishable = true
        """,
        (state,),
    )
    current = cur.fetchone()["n"] or 0
    print(f"  Current publishable count for {state}: {current}")

    if prev_count is not None and not allow_shrink:
        check(
            f"{state}: row count did not decrease",
            current >= prev_count,
            f"was {prev_count}, now {current} (shrunk by {prev_count - current})",
        )
    elif prev_count is None:
        check(
            f"{state}: at least 1 publishable facility",
            current >= 1,
            f"found {current}",
        )
    else:
        check(
            f"{state}: row count check skipped (--allow-shrink)",
            True,
            f"current={current}",
        )


def _check_rank_distribution(cur, state: str) -> None:
    """peer_rank_pct distribution for the state must be non-degenerate (stddev > 5)."""
    print(f"\n[Rank distribution — {state}]")

    cur.execute(
        """
        WITH raw AS (
            SELECT
                f.id,
                f.care_category,
                COALESCE(
                    SUM(
                        CASE
                            WHEN i.inspection_date >= CURRENT_DATE - INTERVAL '36 months'
                            THEN COALESCE(d.severity, 1)
                            ELSE 0
                        END
                    )::numeric / NULLIF(f.beds, 0),
                    0
                ) AS sev_raw,
                COALESCE(
                    COUNT(DISTINCT CASE
                        WHEN i.inspection_date >= CURRENT_DATE - INTERVAL '36 months'
                             AND d.is_repeat = true
                        THEN i.id END
                    )::numeric
                    / NULLIF(COUNT(DISTINCT CASE
                        WHEN i.inspection_date >= CURRENT_DATE - INTERVAL '36 months'
                        THEN i.id END
                    ), 0),
                    0
                ) AS rep_raw,
                COALESCE(
                    COUNT(DISTINCT CASE
                        WHEN i.inspection_date >= CURRENT_DATE - INTERVAL '36 months'
                        THEN i.id END
                    )::numeric / 3.0,
                    0
                ) AS freq_raw
            FROM facilities f
            LEFT JOIN inspections i ON i.facility_id = f.id
            LEFT JOIN deficiencies d ON d.inspection_id = i.id
            WHERE f.publishable = true AND f.state_code = %s
            GROUP BY f.id, f.care_category, f.beds
        ),
        ranked AS (
            SELECT
                ROUND((1 - PERCENT_RANK() OVER (
                    PARTITION BY care_category
                    ORDER BY sev_raw ASC
                )) * 100)::int AS sev_pct,
                ROUND((1 - PERCENT_RANK() OVER (
                    PARTITION BY care_category
                    ORDER BY rep_raw ASC
                )) * 100)::int AS rep_pct,
                ROUND((1 - PERCENT_RANK() OVER (
                    PARTITION BY care_category
                    ORDER BY freq_raw ASC
                )) * 100)::int AS freq_pct
            FROM raw
        )
        SELECT
            COUNT(*) AS n,
            ROUND(STDDEV(ROUND((sev_pct + rep_pct + freq_pct)::numeric / 3)), 2) AS stddev
        FROM ranked
        """,
        (state,),
    )
    row = cur.fetchone()
    n = row["n"] or 0
    stddev = float(row["stddev"] or 0)

    if n < 10:
        label = "facility" if n == 1 else "facilities"
        print(f"  Only {n} publishable {label} — rank spread is not meaningful yet")
        return

    check(
        f"{state}: peer_rank stddev > 5",
        stddev > 5,
        f"stddev={stddev:.2f}, n={n}",
    )


def _report_recent_edits(cur, state: str) -> None:
    """Say how many rows changed this week. A quiet source does not fail the scan."""
    print(f"\n[Recent edits — {state}]")

    cur.execute(
        """
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (
                WHERE updated_at >= NOW() - INTERVAL '7 days'
            ) AS recent
        FROM facilities
        WHERE publishable = true AND state_code = %s
        """,
        (state,),
    )
    row = cur.fetchone()
    total = row["total"] or 0
    recent = row["recent"] or 0
    print(
        f"  {recent}/{total} publishable facilities edited in the last 7 days. "
        "A week with no source change is a successful scan."
    )


def _check_published_beds(cur, state: str) -> None:
    """Fail only when a state that publishes bed counts loses more than the allowance."""
    print(f"\n[Bed counts — {state}]")

    cur.execute(
        """
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE beds IS NULL) AS beds_null
        FROM facilities
        WHERE state_code = %s
          AND publishable = true
        """,
        (state,),
    )
    row = cur.fetchone()
    total = row["total"] or 0
    beds_null = row["beds_null"] or 0
    if not bed_counts_are_published(total, beds_null):
        print(
            f"  {state}: this source does not publish bed counts "
            f"({beds_null}/{total} null). Not a scan failure."
        )
        return

    check(
        f"{state}: publishable facilities missing bed counts ≤ {BED_NULL_ALLOWANCE}",
        bed_nulls_pass(beds_null),
        f"{beds_null}/{total} facilities with beds=NULL",
    )


def _check_inspection_coverage(cur, state: str) -> None:
    """Published homes need an inspection row. The denormalized date column is not that test."""
    print(f"\n[Inspection coverage — {state}]")

    cur.execute(
        """
        SELECT
            COUNT(DISTINCT f.id) AS total,
            COUNT(DISTINCT f.id) FILTER (
              WHERE i.id IS NOT NULL
                 OR (
                   f.state_code = 'WA'
                   AND f.wa_facility_type = 'AFH'
                   AND f.state_records_checked_at IS NOT NULL
                 )
            ) AS with_any_inspection
        FROM facilities f
        LEFT JOIN inspections i ON i.facility_id = f.id
        WHERE f.publishable = true
          AND f.state_code = %s
        """,
        (state,),
    )
    row = cur.fetchone()
    total = row["total"] or 0
    with_inspection = row["with_any_inspection"] or 0
    pct = (with_inspection / total * 100) if total else 0
    check(
        f"{state}: ≥90% of publishable facilities have an inspection row",
        inspection_coverage_passes(with_inspection, total),
        f"{with_inspection}/{total} ({pct:.0f}%) have an inspection or a completed records check",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="StarlynnCare Layer 5 — Post-ingest validation"
    )
    parser.add_argument(
        "--state",
        required=True,
        help="State code to validate (e.g. CA, OR, WA, MN, TX)",
    )
    parser.add_argument(
        "--prev-count",
        type=int,
        default=None,
        help="Expected minimum publishable row count before this ingest",
    )
    parser.add_argument(
        "--allow-shrink",
        action="store_true",
        default=False,
        help="Allow row count to decrease (for intentional depublishing)",
    )
    args = parser.parse_args()
    state = args.state.upper()

    print("=" * 60)
    print(f"StarlynnCare — Layer 5: Post-Ingest Check ({state})")
    print("=" * 60)

    with get_conn() as conn:
        with conn.cursor() as cur:
            _check_row_count(cur, state, args.prev_count, args.allow_shrink)
            _check_rank_distribution(cur, state)
            _report_recent_edits(cur, state)
            _check_published_beds(cur, state)
            _check_inspection_coverage(cur, state)

    run_all_checks(f"Layer 5 (post-ingest {state})")


if __name__ == "__main__":
    main()
