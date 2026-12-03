#!/usr/bin/env python3
"""
Seed wa_report_reviews from the 2026-12-03 queue and agent prefill.

Dry-run is the default. Nothing is written unless --apply is passed, and
--apply still refuses to create the table. Migration 0090 stays unapplied
until someone runs it on purpose.

An existing row that is already approved or skipped keeps its decision.
The seed refreshes the queue, the loader guess, and the agent prefill.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFILL_PATH = ROOT / "data" / "wa_review_prefill_20261203.json"
QUEUE_PATH = ROOT / "data" / "wa_review_queue_20261203.json"


def load_rows() -> list[dict]:
    prefills = {row["license"]: row for row in json.loads(PREFILL_PATH.read_text())}
    queue = json.loads(QUEUE_PATH.read_text())
    if set(prefills) != {row["license"] for row in queue}:
        raise SystemExit("prefill licenses and queue licenses do not match")
    rows = []
    for item in queue:
        prefill = prefills[item["license"]]
        rows.append(
            {
                "license": item["license"],
                "source_url": item["url"],
                "posted_month": item.get("posted_month"),
                "cohort": item.get("cohort"),
                "queue_reason": item.get("reason"),
                "source_missing": bool(item["source_missing"]),
                "loader_guess": {
                    "visit_date": item.get("loader_visit_date"),
                    "inspection_type": item.get("loader_inspection_type"),
                    "sections": item.get("loader_sections") or [],
                },
                "agent_prefill_note": prefill.get("note") or "",
                "agent_prefill": prefill,
            }
        )
    return rows


def dry_run(rows: list[dict]) -> None:
    missing = [row["license"] for row in rows if row["source_missing"]]
    print(f"dry run: {len(rows)} licenses. Pass --apply to write.")
    print(f"source files missing at DSHS: {', '.join(missing)}")
    sample = next(row for row in rows if row["license"] == "0000754358")
    prefill = sample["agent_prefill"]
    print(
        "sample 0000754358 cited report:",
        prefill["cited_report_date"],
        prefill["cited_report_kind"],
        ",".join(prefill["cited_report_sections"]),
    )


def apply_rows(rows: list[dict]) -> None:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("DATABASE_URL is not set. Nothing was written.", file=sys.stderr)
        raise SystemExit(2)
    import psycopg
    from psycopg.types.json import Jsonb

    sql = """
        INSERT INTO public.wa_report_reviews (
          license, source_url, posted_month, cohort, queue_reason, source_missing,
          loader_guess, agent_prefill_note, agent_prefill
        ) VALUES (
          %(license)s, %(source_url)s, %(posted_month)s, %(cohort)s, %(queue_reason)s,
          %(source_missing)s, %(loader_guess)s, %(agent_prefill_note)s, %(agent_prefill)s
        )
        ON CONFLICT (license) DO UPDATE SET
          source_url = EXCLUDED.source_url,
          posted_month = EXCLUDED.posted_month,
          cohort = EXCLUDED.cohort,
          queue_reason = EXCLUDED.queue_reason,
          source_missing = EXCLUDED.source_missing,
          loader_guess = EXCLUDED.loader_guess,
          agent_prefill_note = EXCLUDED.agent_prefill_note,
          agent_prefill = EXCLUDED.agent_prefill,
          updated_at = now()
        WHERE public.wa_report_reviews.status = 'pending'
    """
    with psycopg.connect(database_url) as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.wa_report_reviews')")
        if cur.fetchone()[0] is None:
            print(
                "public.wa_report_reviews does not exist. Apply migration 0090 first. Nothing was written.",
                file=sys.stderr,
            )
            raise SystemExit(3)
        for row in rows:
            payload = dict(row)
            payload["loader_guess"] = Jsonb(row["loader_guess"])
            payload["agent_prefill"] = Jsonb(row["agent_prefill"])
            cur.execute(sql, payload)
    print(f"upserted {len(rows)} pending rows. Approved and skipped rows were left as decided.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the rows. Without this flag the script only prints the plan.",
    )
    args = parser.parse_args()
    rows = load_rows()
    if not args.apply:
        dry_run(rows)
        return
    apply_rows(rows)


if __name__ == "__main__":
    main()
