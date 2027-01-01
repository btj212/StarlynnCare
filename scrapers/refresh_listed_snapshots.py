#!/usr/bin/env python3
"""
Build the stored snapshot for newly listed homes that have none yet, or whose record changed since.

refresh_snapshot_cache.py walks a whole state, which takes hours in California.
This runs the same steps for the homes in backup.ready_plan that are marked published.

    python3 scrapers/refresh_listed_snapshots.py 0/3
"""
import sys
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

from refresh_snapshot_cache import DSN, post_profile_revalidation, profile_paths


def main() -> None:
    shard, shards = (int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "0/1").split("/"))
    if not DSN:
        sys.exit("Set SUPABASE_DB_URL or DATABASE_URL env var")
    done: list[dict] = []
    failed = 0
    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SET statement_timeout = '90s'")
            cur.execute(
                """
                SELECT f.id, f.state_code, f.city_slug, f.slug,
                       EXISTS (SELECT 1 FROM facility_snapshot_store s WHERE s.facility_id = f.id
                                 AND s.computed_at >= f.updated_at) AS stored
                  FROM backup.ready_plan l
                  JOIN facilities f ON f.id = l.facility_id AND f.publishable
                 WHERE l.published_at IS NOT NULL
                 ORDER BY f.id
                """
            )
            # Split first, then drop the finished ones, so the shards never overlap or leave gaps.
            homes = [h for h in cur.fetchall()[shard::shards] if not h["stored"]]
            print(f"{len(homes)} homes", flush=True)
            for home in homes:
                try:
                    cur.execute("SELECT facility_snapshot(%s) AS snap", (home["id"],))
                    snap = cur.fetchone()["snap"]
                except Exception as exc:  # noqa: BLE001 - one timeout must not stop the rest
                    print(f"  skip {home['id']}: {exc}", flush=True)
                    failed += 1
                    continue
                if snap is None:
                    failed += 1
                    continue
                grade = snap.get("grade") if isinstance(snap, dict) else None
                percentile = grade.get("composite_percentile") if isinstance(grade, dict) else None
                now = datetime.now(timezone.utc)
                cur.execute(
                    "UPDATE facilities SET grade_letter = NULL, composite_percentile = %s, "
                    "grade_refreshed_at = %s WHERE id = %s",
                    (None if percentile is None else int(percentile), now, home["id"]),
                )
                cur.execute(
                    "INSERT INTO facility_snapshot_store (facility_id, snapshot, computed_at) "
                    "VALUES (%s, %s, %s) ON CONFLICT (facility_id) DO UPDATE "
                    "SET snapshot = EXCLUDED.snapshot, computed_at = EXCLUDED.computed_at",
                    (home["id"], Json(snap), now),
                )
                done.append(home)
    print(f"stored={len(done)} failed={failed}", flush=True)
    paths = [p for h in done for p in (profile_paths(h["state_code"], h["city_slug"], h["slug"]) or [])]
    if paths:
        post_profile_revalidation(paths, [str(h["id"]) for h in done])


if __name__ == "__main__":
    main()
