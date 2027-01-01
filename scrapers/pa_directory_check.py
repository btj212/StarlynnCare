#!/usr/bin/env python3
"""Keep today's Pennsylvania provider directory in a private table.

Changes no home. Compare it with the homes on file before listing any of them:
a home counts as open only while the state still lists its license.

    python3 scrapers/pa_directory_check.py
"""

from __future__ import annotations

import json
import os

import psycopg

from pa_hsd_directory_ingest import fetch_live_xlsx, load_xlsx_rows, row_to_record

TABLE = "backup.pa_directory_20270101"


def main() -> None:
    _, rows = load_xlsx_rows(fetch_live_xlsx())
    homes = [home for home in map(row_to_record, rows) if home]
    if len(homes) < 800:
        raise SystemExit(f"FAIL: only {len(homes)} long-term living rows in the directory")
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn, conn.cursor() as cur:
        cur.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} (external_id text PRIMARY KEY, home jsonb NOT NULL, loaded_at timestamptz DEFAULT now())")
        cur.execute(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
        cur.execute(f"DELETE FROM {TABLE}")
        cur.executemany(
            f"INSERT INTO {TABLE} (external_id, home) VALUES (%s, %s) ON CONFLICT (external_id) DO NOTHING",
            [(home["external_id"], json.dumps(home, default=str)) for home in homes],
        )
    print(f"{len(homes)} homes in today's directory")


if __name__ == "__main__":
    main()
