#!/usr/bin/env python3
"""Put a folder written by pa_unlisted_collect.py into two private working tables.

Nothing the site reads is touched. The tables sit in the backup schema.

    python3 scrapers/pa_report_store.py --from out --label run-53155706565
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import date
from pathlib import Path

import psycopg

TEXT_SQL = """
    INSERT INTO backup.pa_report_text_20270101
           (url, external_id, file_date, run_label, sha256, size, method, chars, error, body)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (url) DO UPDATE SET
        external_id = excluded.external_id, file_date = excluded.file_date, run_label = excluded.run_label,
        sha256 = excluded.sha256, size = excluded.size, method = excluded.method, chars = excluded.chars,
        error = excluded.error, body = excluded.body, loaded_at = now()
     WHERE excluded.body IS NOT NULL OR pa_report_text_20270101.body IS NULL
"""
INDEX_SQL = """
    INSERT INTO backup.pa_report_index_20270101
           (external_id, name, city, license_type, beds, status, index_url, reports)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (external_id) DO UPDATE SET
        status = excluded.status, index_url = excluded.index_url, reports = excluded.reports, loaded_at = now()
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="folder", type=Path, required=True)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    bodies = {path.stem: path.read_text() for path in args.folder.rglob("text/*.txt")}
    read = {row["sha256"]: row for listing in args.folder.rglob("read-*.json") for row in json.loads(listing.read_text())}
    texts = []
    for listing in sorted(args.folder.rglob("reports-*.json")):
        for row in json.loads(listing.read_text()):
            body = bodies.get(row.get("sha256") or "")
            row = {**row, **read.get(row.get("sha256") or "", {})}
            texts.append(
                (row["url"], row["external_id"], date.fromisoformat(row["date"]), args.label, row.get("sha256"),
                 row.get("size"), row.get("method"), row.get("chars"), row.get("error"),
                 body.replace("\x00", "") if body is not None else None)
            )
    index = []
    for listing in sorted(args.folder.rglob("index-*.json")):
        for home in json.loads(listing.read_text()):
            index.append(
                (home["external_id"], home["name"], home["city"], home["license_type"], home["beds"],
                 home["status"], home["index_url"], json.dumps(home["reports"]))
            )
    if not texts and not index:
        raise SystemExit("FAIL: nothing to store in that folder")
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn, conn.cursor() as cur:
        if index:
            cur.executemany(INDEX_SQL, index)
        if texts:
            cur.executemany(TEXT_SQL, texts)
    print(f"stored {len(index)} homes and {len(texts)} reports, {sum(1 for t in texts if t[9] is None)} without text")


if __name__ == "__main__":
    main()
