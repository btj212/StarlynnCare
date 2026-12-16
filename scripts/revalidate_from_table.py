#!/usr/bin/env python3
"""Rebuild the pages of every home listed in one backup table.

After a bulk data fix (summaries, counts), profile pages keep the old
render for up to seven days. This reads facility ids from a table in the
`backup` schema (column `facility_id`), and posts their profile,
inspections page, city hub, and snapshot tag to /api/revalidate-profiles.

  python3 scripts/revalidate_from_table.py backup.revalidate_queue_20261216
  python3 scripts/revalidate_from_table.py backup.revalidate_queue_20261216 --dry-run
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revalidate_profiles import city_path, post_profile_revalidation, profile_paths  # noqa: E402

TABLE = re.compile(r"^backup\.[a-z0-9_]{1,60}$")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("table", help="backup.<name> with a facility_id column")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not TABLE.match(args.table):
        sys.exit("table must be backup.<lowercase_name>")
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL not set")
    with psycopg.connect(url) as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT f.id::text, f.state_code, f.city_slug, f.slug
            FROM facilities f
            WHERE f.publishable
              AND f.id IN (SELECT DISTINCT facility_id FROM {args.table})
            ORDER BY f.state_code, f.city_slug, f.slug
            """
        )
        rows = cur.fetchall()
    paths: list[str] = []
    cities: set[str] = set()
    ids: list[str] = []
    for fid, state, city, slug in rows:
        ids.append(fid)
        paths.extend(profile_paths(state, city, slug))
        hub = city_path(state, city)
        if hub:
            cities.add(hub)
    paths.extend(sorted(cities))
    print(f"{len(rows)} published homes, {len(paths)} paths ({len(cities)} city hubs).", flush=True)
    if args.dry_run:
        print("Dry run. Nothing posted.")
        return
    post_profile_revalidation(paths, ids)


if __name__ == "__main__":
    main()
