#!/usr/bin/env python3
"""Map positions, then physical cities, for the homes of one new state.

    python3 scrapers/new_state_geocode.py --state VA            # saves nothing
    python3 scrapers/new_state_geocode.py --state VA --apply

Uses the free US Census geocoder. Step 1 sends the address of each home with no
position, in one file per 1,000 homes, and keeps exact and close matches. Step 2
is ``recompute_physical_city.py`` for the same state: states print the postal
city, and the page address uses the city the home stands in.

Run it before the homes are published. Step 2 changes page addresses, so homes
that are already public are left out of it.
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from new_state_ingest import connect
from new_state_publish import RULES

BATCH_URL = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"
BATCH_SIZE = 1000

_MISSING_SQL = """
SELECT id::text, street, city, left(zip, 5) FROM facilities
WHERE state_code = %s AND (latitude IS NULL OR longitude IS NULL)
  AND street IS NOT NULL AND (city IS NOT NULL OR zip IS NOT NULL)
ORDER BY id
"""

_SAVE_SQL = """
UPDATE facilities SET latitude = %s, longitude = %s, updated_at = now()
WHERE id = %s AND state_code = %s AND (latitude IS NULL OR longitude IS NULL)
"""

_CITY_SQL = """
SELECT id::text, name, city, city_slug, latitude, longitude FROM facilities
WHERE state_code = %s AND publishable IS NOT TRUE
  AND latitude IS NOT NULL AND longitude IS NOT NULL
ORDER BY id
"""


def batch_file(rows: list[tuple[str, str, str | None, str | None]], state: str) -> str:
    """The file the Census asks for: id, street, city, state, zip. No header."""
    out = io.StringIO()
    writer = csv.writer(out)
    for home_id, street, city, zip5 in rows:
        writer.writerow([home_id, " ".join(street.split()), city or "", state, zip5 or ""])
    return out.getvalue()


def read_matches(text: str, state: str) -> dict[str, tuple[float, float]]:
    """Home id to (latitude, longitude). A tie, a miss or another state is left out."""
    found: dict[str, tuple[float, float]] = {}
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 6 or row[2] != "Match":
            continue
        # The matched address reads "1 MAIN ST, TOWN, VA, 22801".
        parts = [part.strip() for part in row[4].split(",")]
        if len(parts) < 2 or parts[-2] != state:
            continue
        lon, lat = (float(value) for value in row[5].split(","))
        found[row[0]] = (round(lat, 6), round(lon, 6))
    return found


def send_batch(body: str) -> str:
    import requests

    for attempt in range(1, 4):
        try:
            reply = requests.post(
                BATCH_URL,
                data={"benchmark": "Public_AR_Current"},
                files={"addressFile": ("homes.csv", body, "text/csv")},
                timeout=300,
            )
            reply.raise_for_status()
            return reply.text
        except requests.RequestException as error:
            print(f"Census batch failed, try {attempt} of 3: {error}", flush=True)
            if attempt == 3:
                raise
            time.sleep(10 * attempt)
    raise AssertionError("not reached")


def find_positions(conn: Any, state: str, apply: bool) -> None:
    rows = conn.execute(_MISSING_SQL, (state,)).fetchall()
    conn.rollback()
    matched = 0
    for start in range(0, len(rows), BATCH_SIZE):
        found = read_matches(send_batch(batch_file(rows[start:start + BATCH_SIZE], state)), state)
        matched += len(found)
        if apply:
            with conn.transaction(), conn.cursor() as cur:
                cur.executemany(_SAVE_SQL, [(lat, lon, home_id, state) for home_id, (lat, lon) in found.items()])
    print(f"{state} positions: {len(rows)} homes without one, {matched} matched, {len(rows) - matched} not matched")


def find_cities(conn: Any, state: str, apply: bool) -> int:
    """Same lookup and same update as the other states use."""
    import recompute_physical_city as physical

    homes = conn.execute(_CITY_SQL, (state,)).fetchall()
    conn.rollback()
    changed = no_place = failed = 0
    for home_id, name, city, old_slug, lat, lon in homes:
        try:
            place = physical._fetch_census_place(float(lat), float(lon))
        except RuntimeError:
            failed += 1
            continue
        time.sleep(1 / physical.RATE_LIMIT_RPS)
        if place == physical.NO_PLACE:
            no_place += 1
            continue
        new_slug = physical.slugify(place)
        if new_slug == old_slug:
            continue
        changed += 1
        print(f"  {name}: {city} -> {place}", flush=True)
        physical.apply_city_update(conn, home_id, place, new_slug, old_slug, dry_run=not apply)
        if apply:
            conn.commit()
    print(f"{state} cities: {len(homes)} homes, {changed} changed, {no_place} outside any city, {failed} lookups failed")
    return failed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", required=True, choices=sorted(RULES))
    parser.add_argument("--apply", action="store_true", help="save; without it nothing is written")
    args = parser.parse_args()
    with connect() as conn:
        find_positions(conn, args.state, args.apply)
        failed = find_cities(conn, args.state, args.apply)
    if not args.apply:
        print("Dry run: nothing saved. Cities cover only homes that already have a position.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
