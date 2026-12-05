#!/usr/bin/env python3
"""Rebuild profile pages for homes an ingest touched.

A home counts when its facility row was updated, or an inspection or
deficiency row was created, at or after --since. Snapshot JSON that
changed is posted by refresh_snapshot_cache.py. This covers a record
edit that leaves the comparison JSON the same.

An in-place rewrite that does not bump facilities.updated_at and does
not insert a new inspection or deficiency row is not in this list.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from revalidate_profiles import city_path, post_profile_revalidation, profile_paths  # noqa: E402

DSN = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")


def touched_homes(conn: psycopg.Connection, state_code: str, since: datetime) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, state_code, city_slug, slug
            FROM facilities
            WHERE publishable AND state_code = %s AND updated_at >= %s
            UNION
            SELECT f.id, f.state_code, f.city_slug, f.slug
            FROM facilities f
            JOIN inspections i ON i.facility_id = f.id
            WHERE f.publishable AND f.state_code = %s AND i.created_at >= %s
            UNION
            SELECT f.id, f.state_code, f.city_slug, f.slug
            FROM facilities f
            JOIN inspections i ON i.facility_id = f.id
            JOIN deficiencies d ON d.inspection_id = i.id
            WHERE f.publishable AND f.state_code = %s AND d.created_at >= %s
            """,
            (state_code, since, state_code, since, state_code, since),
        )
        return list(cur.fetchall())


def main() -> None:
    parser = argparse.ArgumentParser(description="Revalidate profiles an ingest touched")
    parser.add_argument("--state", required=True, help="State code, e.g. CA")
    parser.add_argument("--since", required=True, help="ISO timestamp, inclusive")
    args = parser.parse_args()
    if not DSN:
        sys.exit("Set SUPABASE_DB_URL or DATABASE_URL env var")

    since = datetime.fromisoformat(args.since.replace("Z", "+00:00"))
    state_code = args.state.upper()
    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        rows = touched_homes(conn, state_code, since)

    paths: list[str] = []
    ids: list[str] = []
    cities: set[str] = set()
    for row in rows:
        home_paths = profile_paths(row["state_code"], row["city_slug"], row["slug"])
        if not home_paths:
            continue
        paths.extend(home_paths)
        ids.append(str(row["id"]))
        hub = city_path(row["state_code"], row["city_slug"])
        if hub:
            cities.add(hub)
    paths.extend(sorted(cities))
    print(
        f"{state_code}: {len(ids)} homes touched since {args.since}, {len(cities)} cities",
        flush=True,
    )
    post_profile_revalidation(paths, ids)


if __name__ == "__main__":
    main()
