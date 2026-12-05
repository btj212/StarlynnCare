#!/usr/bin/env python3
"""Fail when the snapshot store is thin or a publishable home is stale.

Coverage under 99% fails. So does any publishable home whose
facility_snapshot_store.computed_at is missing or older than 48 hours.
computed_at moves on every successful recompute, including a snapshot
whose JSON did not change.

When the operator mail secrets are set, the failure also sends the
admin alert. The job still exits 1 either way.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRAPERS = REPO_ROOT / "scrapers"
if str(SCRAPERS) not in sys.path:
    sys.path.insert(0, str(SCRAPERS))

DSN = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")

CHECK_SQL = """
SELECT
  count(*) FILTER (WHERE f.publishable) AS publishable,
  count(*) FILTER (WHERE f.publishable AND s.facility_id IS NOT NULL) AS stored,
  count(*) FILTER (
    WHERE f.publishable
      AND (s.computed_at IS NULL OR s.computed_at < now() - interval '48 hours')
  ) AS stale
FROM facilities f
LEFT JOIN facility_snapshot_store s ON s.facility_id = f.id
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Check snapshot store coverage and age")
    parser.add_argument("--admin-url", default="https://www.starlynncare.com")
    args = parser.parse_args()
    if not DSN:
        sys.exit("Set SUPABASE_DB_URL or DATABASE_URL env var")

    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(CHECK_SQL)
            row = cur.fetchone()

    publishable = int(row["publishable"] or 0)
    stored = int(row["stored"] or 0)
    stale = int(row["stale"] or 0)
    coverage = (stored / publishable) if publishable else 0.0
    summary = (
        f"snapshot store: {stored}/{publishable} publishable "
        f"({coverage:.1%}), {stale} older than 48 hours"
    )
    print(summary, flush=True)

    thin = publishable == 0 or stored * 100 < publishable * 99
    if not thin and stale == 0:
        return

    reason = []
    if thin:
        reason.append("coverage is under 99%")
    if stale:
        reason.append(f"{stale} publishable homes have computed_at older than 48 hours")
    details = summary + ". " + "; ".join(reason) + "."
    _alert(details, args.admin_url)
    sys.exit(details)


def _alert(details: str, admin_url: str) -> None:
    """Email the operator when Loops is configured. Never print secrets."""
    if not os.environ.get("ADMIN_ALERT_EMAIL", "").strip():
        print("ADMIN_ALERT_EMAIL unset; the failed job is the alert.", flush=True)
        return
    if not os.environ.get("LOOPS_API_KEY", "").strip() or not os.environ.get(
        "LOOPS_ADMIN_ALERT_ID", ""
    ).strip():
        print("Loops admin alert is not configured; the failed job is the alert.", flush=True)
        return
    try:
        from _watch_alert import send_admin_notice

        send_admin_notice(
            summary="Snapshot store is thin or stale",
            details=details,
            admin_url=admin_url,
        )
        print("Admin alert sent.", flush=True)
    except Exception as exc:  # noqa: BLE001 — a mail failure must not hide the check
        print(f"Admin alert failed: {exc}", flush=True)


if __name__ == "__main__":
    main()
