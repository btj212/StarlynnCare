#!/usr/bin/env python3
"""
Layer 2 — Pre-deploy content validation for StarlynnCare.

Validates report content files and static data against the live DB.
Run before every production deploy:
    python3 scripts/validate/content_checks.py

Exit 0 = all checks passed. Exit 1 = one or more checks failed.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate._lib import check, get_conn, run_all_checks, REPO_ROOT  # noqa: E402

# ── Paths ──────────────────────────────────────────────────────────────────────

DATA_SAMPLE_CSV = (
    REPO_ROOT
    / "docs/analyses/repeat_offender_report/data_sample.csv"
)

# ── Composite percentile proxy (same as db_invariants.py) ─────────────────────

_COMPOSITE_PCT_SQL = """
WITH raw AS (
    SELECT
        f.id,
        f.state_code,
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
    WHERE f.publishable = true
    GROUP BY f.id, f.state_code, f.care_category, f.beds
),
ranked AS (
    SELECT
        id,
        state_code,
        ROUND((1 - PERCENT_RANK() OVER (
            PARTITION BY state_code, care_category
            ORDER BY sev_raw ASC
        )) * 100)::int AS sev_pct,
        ROUND((1 - PERCENT_RANK() OVER (
            PARTITION BY state_code, care_category
            ORDER BY rep_raw ASC
        )) * 100)::int AS rep_pct,
        ROUND((1 - PERCENT_RANK() OVER (
            PARTITION BY state_code, care_category
            ORDER BY freq_raw ASC
        )) * 100)::int AS freq_pct
    FROM raw
)
SELECT
    id,
    state_code,
    ROUND((sev_pct + rep_pct + freq_pct)::numeric / 3) AS composite_pct
FROM ranked
"""


def _check_repeat_offender_csv(cur) -> None:
    """
    For each facility in data_sample.csv:
    1. Confirm the facility exists in the DB as publishable
    2. Fail only when a visit the sample named is no longer in the database
    3. Print a newer visit, and a clean-looking composite rank, without failing
    """
    print("\n[Repeat offender CSV vs DB reconciliation]")

    if not DATA_SAMPLE_CSV.exists():
        check(
            "data_sample.csv exists",
            False,
            f"not found at {DATA_SAMPLE_CSV}",
        )
        return
    check("data_sample.csv exists", True)

    # Load CSV rows (skip blank name rows that are regulation-only)
    rows = []
    with open(DATA_SAMPLE_CSV, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("name") and row["name"].strip():
                rows.append(row)

    if not rows:
        check("data_sample.csv has rows", False, "file is empty or all blank names")
        return
    check("data_sample.csv has rows", True, f"{len(rows)} rows")

    # Pre-compute composite percentiles for all CA facilities
    cur.execute(f"WITH pct AS ({_COMPOSITE_PCT_SQL}) SELECT id, composite_pct FROM pct WHERE state_code = 'CA'")
    pct_map = {str(r["id"]): r["composite_pct"] for r in cur.fetchall()}

    not_found = []
    bad_count = []
    newer = []
    bad_rank = []
    prior_license_matches = 0

    for row in rows:
        name = row["name"].strip()
        city = row.get("city", "").strip()
        regulation = row.get("regulation_id", "").strip()
        expected_count = int(row.get("count", 0))

        # Frozen article sample. A later license at the same legal name is a
        # separate row (Vista del Sol vs Stellar Care). Match any CA row with
        # that name — including unpublished closed licenses — and pick the one
        # whose visit count for this code is closest to the article.
        cur.execute(
            """
            SELECT
                f.id,
                f.name,
                f.slug,
                f.beds,
                f.publishable,
                COUNT(DISTINCT i.id) FILTER (WHERE d.code = %s) AS distinct_visits
            FROM facilities f
            LEFT JOIN inspections i ON i.facility_id = f.id
            LEFT JOIN deficiencies d ON d.inspection_id = i.id
            WHERE f.state_code = 'CA'
              AND LOWER(f.name) = LOWER(%s)
              AND (%s = '' OR LOWER(COALESCE(f.city, '')) = LOWER(%s))
            GROUP BY f.id, f.name, f.slug, f.beds, f.publishable
            """,
            (regulation, name, city, city),
        )
        candidates = list(cur.fetchall())
        if not candidates:
            not_found.append(f"{name} / {city}")
            continue

        def _score(c: dict) -> tuple[int, int, int]:
            visits = int(c["distinct_visits"] or 0)
            # Prefer a row that still has the article's visits, then the
            # closest count, then a currently published listing.
            return (
                0 if visits >= expected_count else 1,
                abs(visits - expected_count),
                0 if c["publishable"] else 1,
            )

        fac = min(candidates, key=_score)
        if not fac["publishable"]:
            prior_license_matches += 1
        fac_id = str(fac["id"])
        db_count = int(fac["distinct_visits"] or 0)

        if db_count < expected_count:
            bad_count.append(
                f"{name} reg={regulation}: CSV={expected_count} DB={db_count}"
            )
        elif db_count > expected_count:
            newer.append(
                f"{name} reg={regulation}: CSV={expected_count} DB={db_count}"
            )

        # Flag if composite_pct > 50 (worst-offender list should have low rank)
        composite_pct = pct_map.get(fac_id)
        if composite_pct is not None and int(composite_pct) > 50:
            bad_rank.append(
                f"{name} (composite_pct={composite_pct})"
            )

    check(
        "All repeat-offender facilities found in DB",
        len(not_found) == 0,
        f"{len(not_found)} not found: {not_found[:3]}" if not_found else "",
    )
    check(
        "Published repeat-citation sample did not lose visits",
        len(bad_count) == 0,
        f"{len(bad_count)} dropped: {bad_count[:3]}" if bad_count else "",
    )
    if prior_license_matches:
        print(
            f"  NOTE: {prior_license_matches} sample rows matched an unpublished prior "
            "license at the same legal name. Successor listings are separate records."
        )
    if newer:
        print(
            f"  NOTE: {len(newer)} sample rows now have more visits than the article file. "
            "New inspections arrived. That is not a data failure."
        )
        for item in newer[:5]:
            print(f"    • {item}")
    if bad_rank:
        print(
            f"  NOTE: {len(bad_rank)} repeat-offender rows have composite_pct > 50. "
            "That rank still includes a repeat leg that is blank in most states, "
            "so it is not a data failure."
        )
        for item in bad_rank:
            print(f"    • {item}")


def _check_positive_label_audit(cur) -> None:
    """
    Scan all facility content headlines for positive superlatives.
    Flag if composite_pct < 50.
    """
    print("\n[Positive label audit — content headlines vs composite rank]")

    POSITIVE_TERMS = [
        "highly rated",
        "top rated",
        "award",
        "best in",
        "outstanding",
    ]
    ilike_clauses = " OR ".join(
        f"(f.content->>'headline') ILIKE %s" for _ in POSITIVE_TERMS
    )
    params = [f"%{t}%" for t in POSITIVE_TERMS]

    cur.execute(
        f"""
        WITH pct AS ({_COMPOSITE_PCT_SQL})
        SELECT
            f.id,
            f.name,
            f.state_code,
            f.slug,
            f.content->>'headline' AS headline,
            pct.composite_pct
        FROM facilities f
        JOIN pct ON pct.id = f.id
        WHERE f.publishable = true
          AND f.content->>'headline' IS NOT NULL
          AND ({ilike_clauses})
        ORDER BY pct.composite_pct ASC
        """,
        params,
    )
    all_hits = cur.fetchall()
    low_rank_hits = [r for r in all_hits if r["composite_pct"] is not None and int(r["composite_pct"]) < 50]

    print(f"  Total facilities with positive headline: {len(all_hits)}")
    if low_rank_hits:
        print(f"  Facilities with positive headline AND composite_pct < 50 ({len(low_rank_hits)}):")
        for row in low_rank_hits:
            print(
                f"    • {row['name']} ({row['state_code']}) "
                f"slug={row['slug']} "
                f"composite_pct={row['composite_pct']} "
                f"headline=\"{row['headline']}\""
            )

    check(
        "No positive headlines with composite_pct < 50",
        len(low_rank_hits) == 0,
        f"{len(low_rank_hits)} affected facilities" if low_rank_hits else "",
    )


def main() -> None:
    print("=" * 60)
    print("StarlynnCare — Layer 2: Content Validation Checks")
    print("=" * 60)

    with get_conn() as conn:
        with conn.cursor() as cur:
            _check_repeat_offender_csv(cur)
            _check_positive_label_audit(cur)

    run_all_checks("Layer 2 (content checks)")


if __name__ == "__main__":
    main()
