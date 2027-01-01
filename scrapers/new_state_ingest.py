#!/usr/bin/env python3
"""Load one state that publishes inspections online. Homes are written unpublished.

    python3 scrapers/new_state_ingest.py --state VA --mode dry-run --limit 10
    python3 scrapers/new_state_ingest.py --state VA --mode write --max-minutes 330

A write commits home by home. A run that stops early carries on with
``--skip-checked-days``, which leaves out homes fully read in that many days.
Undo a first load with ``--mode undo --run-id <id>``: it deletes that run's
visits, and the homes added since it began that have no visits and were never
published.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import random
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from new_state_records import problems, write_home
from state_source import SourceBlocked, SourceError, StateSource


def connect() -> Any:
    import psycopg

    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        sys.exit("DATABASE_URL is not set")
    return psycopg.connect(dsn, options="-c statement_timeout=30000")


def checked_recently(conn: Any, state: str, days: int) -> set[str]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = conn.execute(
        "SELECT external_id FROM facilities WHERE state_code = %s AND state_records_checked_at >= %s",
        (state, since),
    ).fetchall()
    conn.rollback()
    return {row[0] for row in rows}


def undo(conn: Any, state: str, run_id: str) -> None:
    if not (HERE / "states_online" / f"{state.lower()}.py").is_file():
        sys.exit(f"{state} is not a state this loader owns")
    with conn.transaction():
        first = conn.execute(
            "SELECT min(i.created_at) FROM inspections i JOIN facilities f ON f.id = i.facility_id"
            " WHERE f.state_code = %s AND i.scrape_run_id = %s",
            (state, run_id),
        ).fetchone()[0]
        if first is None:
            sys.exit(f"run {run_id} stored no visits in {state}")
        visits = conn.execute(
            "DELETE FROM inspections i USING facilities f WHERE f.id = i.facility_id"
            " AND f.state_code = %s AND i.scrape_run_id = %s",
            (state, run_id),
        ).rowcount
        homes = conn.execute(
            "DELETE FROM facilities f WHERE f.state_code = %s AND f.publishable IS NOT TRUE"
            " AND f.created_at >= %s - interval '30 minutes'"
            " AND NOT EXISTS (SELECT 1 FROM inspections i WHERE i.facility_id = f.id)",
            (state, first),
        ).rowcount
    print(f"undo {state} run {run_id}: {visits} visits and {homes} homes removed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", required=True)
    parser.add_argument("--mode", choices=("roster", "dry-run", "write", "undo"), default="dry-run")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--ids", help="Comma-separated state ids to read, instead of all")
    parser.add_argument("--random", type=int, metavar="SEED", help="Read homes in a random order from this seed")
    parser.add_argument("--min-beds", type=int, default=0, help="Skip homes the roster shows as smaller")
    parser.add_argument("--max-minutes", type=float, default=330)
    parser.add_argument("--skip-checked-days", type=int, default=0)
    parser.add_argument("--run-id")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--print-records", action="store_true")
    args = parser.parse_args()
    state = args.state.upper()

    if args.mode == "undo":
        if not args.run_id:
            sys.exit("undo needs --run-id")
        with connect() as conn:
            undo(conn, state, args.run_id)
        return 0

    module = importlib.import_module(f"states_online.{state.lower()}")
    source = StateSource(cache_dir=args.cache, min_gap_s=module.MIN_GAP_S)
    started = time.monotonic()
    run_id = args.run_id or str(uuid.uuid4())
    print(f"{state} {args.mode} run {run_id}")

    homes = module.roster(source)
    ids = Counter(home.external_id for home in homes)
    twice = [key for key, count in ids.items() if count > 1]
    if twice:
        sys.exit(f"roster lists the same id twice: {twice[:5]}")
    beds = [home.beds for home in homes if home.beds is not None]
    print(f"roster: {len(homes)} homes, {len(beds)} with a bed count, {sum(b >= 16 for b in beds)} with 16 or more")
    if args.mode == "roster":
        return 0

    conn = connect() if args.mode == "write" else None
    done = checked_recently(conn, state, args.skip_checked_days) if conn and args.skip_checked_days else set()
    queue = [home for home in homes if home.external_id not in done and (home.beds is None or home.beds >= args.min_beds)]
    if args.ids:
        wanted = set(args.ids.split(","))
        queue = [home for home in queue if home.external_id in wanted]
    if args.random is not None:
        random.Random(args.random).shuffle(queue)
    if args.limit:
        queue = queue[: args.limit]
    print(f"to read: {len(queue)} homes, {len(done)} already read")

    totals: Counter[str] = Counter()
    failed: list[str] = []
    stopped = ""
    for number, listed in enumerate(queue, start=1):
        if (time.monotonic() - started) / 60 > args.max_minutes:
            stopped = "time limit"
            break
        try:
            home = module.read_home(source, listed)
            bad = problems(home)
            if bad:
                raise SourceError("; ".join(bad[:3]))
            if conn is not None:
                with conn.transaction():
                    totals.update(write_home(conn.cursor(), state, module.AGENCY, run_id, home, datetime.now(timezone.utc)))
            else:
                totals.update(homes=1, visits=len(home.visits), citations=sum(len(v.citations) for v in home.visits))
            totals["homes_with_visits"] += bool(home.visits)
            totals["homes_16_plus"] += (home.beds or 0) >= 16
            totals["homes_16_plus_with_visits"] += (home.beds or 0) >= 16 and bool(home.visits)
            totals["memory_care"] += home.memory_care
            totals["visits_list_incomplete"] += not home.visits_complete
            if args.print_records:
                print("RECORD " + json.dumps(home.to_dict(), default=str, ensure_ascii=False))
        except SourceBlocked as exc:
            stopped = f"blocked: {exc}"
            break
        except SourceError as exc:
            failed.append(f"{listed.external_id} {listed.name}: {exc}")
        if number % 25 == 0:
            print(f"  {number}/{len(queue)} {dict(totals)} failed={len(failed)} requests={source.requests_made}", flush=True)
    if conn is not None:
        conn.close()
    for line in failed[:50]:
        print("FAILED " + line)
    print(f"RESULT {json.dumps({'state': state, 'run_id': run_id, **totals, 'failed': len(failed), 'requests': source.requests_made, 'minutes': round((time.monotonic() - started) / 60, 1), 'stopped': stopped})}")
    attempted = totals["homes"] + len(failed)
    return 1 if stopped.startswith("blocked") or not totals["homes"] or len(failed) > 0.1 * attempted else 0


if __name__ == "__main__":
    raise SystemExit(main())
