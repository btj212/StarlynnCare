#!/usr/bin/env python3
"""
Refresh the facility snapshot cache.

Reads the full facility_snapshot() RPC for every publishable facility and
writes:
  - facilities.composite_percentile (discovery rails)
  - facility_snapshot_store.snapshot (profile pages read only this)

grade_letter is cleared: no live page prints a letter.

A changed snapshot JSON is posted to /api/revalidate-profiles (the profile
and the inspections page). An unchanged JSON still bumps computed_at, so
the 48-hour freshness check means "recomputed," and those pages are not
rebuilt.

Run after any ingest that changes inspection or deficiency data:
    python3 scrapers/refresh_snapshot_cache.py
    python3 scrapers/refresh_snapshot_cache.py --state UT
    python3 scrapers/refresh_snapshot_cache.py --dry-run

The script is safe to re-run; it upserts in batches of 200 facilities.
One timed-out RPC skips that home and continues.
"""
import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from revalidate_profiles import post_profile_revalidation, profile_paths  # noqa: E402


DSN = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")
BATCH = 200


def run(state_code: str | None, dry_run: bool) -> None:
    if not DSN:
        sys.exit("Set SUPABASE_DB_URL or DATABASE_URL env var")

    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        conn.autocommit = True

        # Fetch IDs of publishable facilities (optionally scoped to one state)
        where = "WHERE publishable = true"
        params: list = []
        if state_code:
            where += " AND state_code = %s"
            params.append(state_code.upper())

        with conn.cursor() as cur:
            # The live RPC routinely exceeds the default 8s statement timeout.
            # This job is the precompute; give each home 90 seconds.
            cur.execute("SET statement_timeout = '90s'")
            cur.execute(f"SELECT id FROM facilities {where} ORDER BY id", params)
            rows = cur.fetchall()

        ids = [r["id"] for r in rows]
        total = len(ids)
        print(f"Refreshing snapshot cache for {total} publishable facilities"
              f"{' in ' + state_code.upper() if state_code else ''}...", flush=True)

        updated = 0
        skipped = 0
        changed_ids: list[str] = []
        now = datetime.now(timezone.utc).isoformat()

        for i in range(0, total, BATCH):
            batch = ids[i : i + BATCH]
            with conn.cursor() as cur:
                for fid in batch:
                    try:
                        cur.execute(
                            "SELECT (facility_snapshot(%s)) AS snap",
                            (fid,),
                        )
                    except Exception as exc:  # noqa: BLE001 — one timeout must not abort the state
                        print(f"  skip {fid}: {exc}", flush=True)
                        skipped += 1
                        continue
                    result = cur.fetchone()
                    snap = result["snap"] if result else None

                    composite_percentile: int | None = None

                    if snap and isinstance(snap, dict):
                        g = snap.get("grade")
                        if isinstance(g, dict):
                            cp = g.get("composite_percentile")
                            if cp is not None:
                                composite_percentile = int(cp)

                    if dry_run:
                        print(f"  [dry] {fid}: pct={composite_percentile}")
                        skipped += 1
                    else:
                        cur.execute(
                            """
                            UPDATE facilities
                            SET grade_letter         = NULL,
                                composite_percentile = %s,
                                grade_refreshed_at   = %s
                            WHERE id = %s
                            """,
                            (composite_percentile, now, fid),
                        )
                        if snap is not None:
                            # RETURNING is only the rows whose JSON changed,
                            # including a first insert. An identical snapshot
                            # does not match the WHERE, so a second update
                            # moves computed_at without rebuilding the page.
                            cur.execute(
                                """
                                INSERT INTO facility_snapshot_store (facility_id, snapshot, computed_at)
                                VALUES (%s, %s, %s)
                                ON CONFLICT (facility_id) DO UPDATE
                                  SET snapshot = EXCLUDED.snapshot,
                                      computed_at = EXCLUDED.computed_at
                                  WHERE facility_snapshot_store.snapshot
                                        IS DISTINCT FROM EXCLUDED.snapshot
                                RETURNING facility_id
                                """,
                                (fid, Json(snap), now),
                            )
                            changed = cur.fetchone()
                            if changed:
                                changed_ids.append(str(changed["facility_id"]))
                            else:
                                cur.execute(
                                    """
                                    UPDATE facility_snapshot_store
                                    SET computed_at = %s
                                    WHERE facility_id = %s
                                    """,
                                    (now, fid),
                                )
                        updated += 1

            print(
                f"  {min(i + BATCH, total)}/{total} processed...",
                end="\r",
                flush=True,
            )

        print(
            f"\nDone. updated={updated} skipped={skipped} changed={len(changed_ids)}",
            flush=True,
        )
        if dry_run or not changed_ids:
            return
        paths: list[str] = []
        posted_ids: list[str] = []
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, state_code, city_slug, slug
                FROM facilities
                WHERE id = ANY(%s::uuid[])
                  AND publishable
                  AND city_slug IS NOT NULL
                  AND slug IS NOT NULL
                """,
                (changed_ids,),
            )
            for row in cur.fetchall():
                home_paths = profile_paths(row["state_code"], row["city_slug"], row["slug"])
                if not home_paths:
                    continue
                paths.extend(home_paths)
                posted_ids.append(str(row["id"]))
        post_profile_revalidation(paths, posted_ids)


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh facility snapshot cache columns")
    parser.add_argument("--state", help="Limit to a single state code (e.g. AZ)")
    parser.add_argument("--dry-run", action="store_true", help="Print results without writing")
    args = parser.parse_args()
    run(state_code=args.state, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
