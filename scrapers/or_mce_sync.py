#!/usr/bin/env python3
"""
Oregon Memory Care Endorsement sync (weekly).

Why: `or_providers_ingest.py` keeps `mce_endorsed` as first inserted
(PRESERVE_ON_UPDATE), and the weekly scan never re-read the roster. The label
froze at the May 2026 import. By December, 122 state-endorsed homes had no
label and 117 of them carried a false "Unendorsed Memory Care — ORS
443.886(6)" warning on their profile.

What: reads the Providers export that `or_csv_export.py --providers` writes.
That export is the state's Memory Care = Yes roster. Every Oregon home whose
license ID is on it gets `mce_endorsed = true` and loses
`unendorsed_mc_violation`. A home that is labeled but no longer on the roster
is reported, not changed: removing a label is a decision for a person, and a
short export must never wipe labels.

Guards (the run exits non-zero and writes nothing):
  - the file is missing, has no ID / Memory Care / Status columns, or any row
    says Memory Care is not Yes (not the filtered roster);
  - the roster has fewer rows than MIN_ROSTER_ROWS;
  - fewer than MIN_MATCH_SHARE of roster IDs match an Oregon home.

`recompute_publishable.py --state OR` then sets serves_memory_care from
mce_endorsed. Run this before it.

Usage:
  python3 scrapers/or_mce_sync.py --input .firecrawl/or-scrape/providers-YYYY-MM-DD.csv --dry-run
  python3 scrapers/or_mce_sync.py --input .firecrawl/or-scrape/providers-YYYY-MM-DD.csv
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import date
from pathlib import Path

import psycopg
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_CODE = "OR"
# The December 2026 roster had 262 rows. A file far below that is a bad export.
MIN_ROSTER_ROWS = 150
MIN_MATCH_SHARE = 0.9


def load_env() -> None:
    for name in (".env.local", ".env"):
        p = REPO_ROOT / name
        if p.is_file():
            load_dotenv(p)
            return


def read_roster(path: Path) -> list[str]:
    """License IDs on the state's Memory Care roster. Raises on any sign of a bad file."""
    if not path.is_file():
        raise ValueError(f"roster file not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError("roster file has no rows")
    missing = {"ID", "Memory Care", "Status"} - set(rows[0].keys())
    if missing:
        raise ValueError(f"roster file is missing columns: {sorted(missing)}")
    not_yes = [r.get("ID", "?") for r in rows if (r.get("Memory Care") or "").strip().lower() != "yes"]
    if not_yes:
        raise ValueError(
            f"{len(not_yes)} row(s) are not Memory Care = Yes; this is not the endorsement roster"
        )
    ids = sorted({(r.get("ID") or "").strip() for r in rows if (r.get("ID") or "").strip()})
    if len(ids) < MIN_ROSTER_ROWS:
        raise ValueError(f"roster has {len(ids)} IDs, below the {MIN_ROSTER_ROWS} floor")
    return ids


def run(roster_path: Path, dry_run: bool) -> int:
    try:
        ids = read_roster(roster_path)
    except ValueError as exc:
        print(f"OR MCE sync: {exc}. Nothing written.", file=sys.stderr)
        return 1

    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        print("OR MCE sync: DATABASE_URL / POSTGRES_URL not set", file=sys.stderr)
        return 1

    evidence = f"providers_csv {date.today().isoformat()}"
    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                  count(*) FILTER (WHERE external_id = ANY(%(ids)s)) AS matched,
                  count(*) FILTER (WHERE external_id = ANY(%(ids)s)
                                   AND (NOT COALESCE(mce_endorsed, false)
                                        OR COALESCE(unendorsed_mc_violation, false))) AS to_fix,
                  count(*) FILTER (WHERE NOT (external_id = ANY(%(ids)s))
                                   AND COALESCE(mce_endorsed, false)) AS labeled_off_roster
                FROM facilities
                WHERE state_code = %(state)s
                """,
                {"ids": ids, "state": STATE_CODE},
            )
            matched, to_fix, labeled_off_roster = cur.fetchone()
            print(
                f"OR MCE sync: roster {len(ids)} IDs, matched {matched}, "
                f"to label or clear {to_fix}, labeled but not on roster {labeled_off_roster}"
            )
            if matched < MIN_MATCH_SHARE * len(ids):
                print(
                    f"OR MCE sync: only {matched} of {len(ids)} roster IDs match an Oregon home "
                    f"(floor {MIN_MATCH_SHARE:.0%}). Nothing written.",
                    file=sys.stderr,
                )
                return 1
            if labeled_off_roster:
                cur.execute(
                    """
                    SELECT external_id, name FROM facilities
                    WHERE state_code = %(state)s AND COALESCE(mce_endorsed, false)
                      AND NOT (external_id = ANY(%(ids)s))
                    ORDER BY name LIMIT 25
                    """,
                    {"ids": ids, "state": STATE_CODE},
                )
                for ext_id, name in cur.fetchall():
                    print(f"  review: {ext_id} {name} is labeled but not on today's roster")
            if dry_run or to_fix == 0:
                if dry_run:
                    print("OR MCE sync: dry run. Nothing written.")
                return 0
            cur.execute(
                """
                UPDATE facilities
                   SET mce_endorsed = true,
                       mce_evidence = %(evidence)s,
                       unendorsed_mc_violation = false,
                       updated_at = now()
                 WHERE state_code = %(state)s
                   AND external_id = ANY(%(ids)s)
                   AND (NOT COALESCE(mce_endorsed, false) OR COALESCE(unendorsed_mc_violation, false))
                """,
                {"ids": ids, "state": STATE_CODE, "evidence": evidence},
            )
            print(f"OR MCE sync: updated {cur.rowcount} home(s)")
        conn.commit()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync Oregon Memory Care Endorsement from the state roster")
    ap.add_argument("--input", type=Path, required=True, help="Providers roster CSV from or_csv_export.py --providers")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    load_env()
    return run(args.input, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
