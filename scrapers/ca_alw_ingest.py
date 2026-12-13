#!/usr/bin/env python3
"""
Load DHCS's Assisted Living Waiver (ALW) participating-facility list and
match it to California homes.

DHCS publishes the list as open data: the ArcGIS layer "ALW Assisted Living
Facilities" (also on CHHS Open Data). Each row carries a 10-digit provider
number (the operator's, shared by its homes), a name, an address and a
capacity, not a CDSS license number. The
database function match_ca_alw() (migrations 0093 to 0096) matches a row to
one California facility by street address and ZIP when the names agree, then
by name and city, and leaves ambiguous or disagreeing rows unpublished.

Modes:
    python3 scrapers/ca_alw_ingest.py --dry-run   # fetch, load, match, roll back
    python3 scrapers/ca_alw_ingest.py             # load and match; facilities untouched
    python3 scrapers/ca_alw_ingest.py --publish   # also set facilities.ca_alw_listed_as_of
                                                  # and revalidate changed profiles

A home shows the ALW badge only when facilities.ca_alw_listed_as_of is set,
so only --publish changes what families see. Re-running is safe.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import requests
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from revalidate_profiles import post_profile_revalidation, profile_paths  # noqa: E402

LAYER = (
    "https://services7.arcgis.com/7MUwsS9z05YumJRZ/arcgis/rest/services/"
    "ALW_Assisted_Living_Facilities/FeatureServer/0"
)
SOURCE_URL = (
    "https://www.dhcs.ca.gov/services/long-term-care-alternatives-home-and-community-based-service-options/"
    "assisted-living-waiver-program-participating-facilities/"
)
PAGE = 1000
# Names must agree for an address match to publish (migrations 0095, 0096):
# a home that changed operators keeps its address but not its waiver status.
PUBLISHED_METHODS = ("address_name", "address_publishable", "name_city")
# DHCS lists about 1,200 homes. Far fewer means the feed broke, not that
# homes left the waiver, so the load stops rather than clearing badges.
MIN_ROWS = 800

DSN = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")


def clean(value: object) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


def fetch_layer() -> tuple[list[dict], datetime | None]:
    meta = requests.get(LAYER, params={"f": "json"}, timeout=60)
    meta.raise_for_status()
    edited_ms = (meta.json().get("editingInfo") or {}).get("dataLastEditDate")
    edited = datetime.fromtimestamp(edited_ms / 1000, tz=timezone.utc) if edited_ms else None

    rows: list[dict] = []
    offset = 0
    while True:
        resp = requests.get(
            f"{LAYER}/query",
            params={
                "where": "1=1",
                "outFields": "*",
                "returnGeometry": "false",
                "orderByFields": "OBJECTID",
                "resultOffset": offset,
                "resultRecordCount": PAGE,
                "f": "json",
            },
            timeout=120,
        )
        resp.raise_for_status()
        body = resp.json()
        if "error" in body:
            sys.exit(f"ArcGIS error: {body['error']}")
        features = body.get("features") or []
        rows.extend(f["attributes"] for f in features)
        if len(features) < PAGE and not body.get("exceededTransferLimit"):
            break
        offset += len(features)
    return rows, edited


def to_record(attrs: dict, edited: datetime | None) -> dict | None:
    number = clean(attrs.get("Number"))
    if not number:
        return None
    capacity = attrs.get("Capacity_Per_PEU")
    address = clean(attrs.get("Address"))
    zip_code = clean(attrs.get("Zip_Code"))
    # The provider number is the operator's, shared across its homes, so a
    # row is keyed by number, address and ZIP (migration 0094).
    row_key = "|".join([number, (address or "").upper(), (zip_code or "")[:5]])
    return {
        "row_key": row_key,
        "dhcs_number": number,
        "legal_name": clean(attrs.get("Legal_Name")),
        "business_name": clean(attrs.get("Business_Name")),
        "capacity": int(capacity) if isinstance(capacity, (int, float)) else None,
        "address": address,
        "address_2": clean(attrs.get("Address_2")),
        "city": clean(attrs.get("City")),
        "county": clean(attrs.get("County")),
        "zip": zip_code,
        "phone": clean(attrs.get("Phone_Number")),
        "latitude": attrs.get("Latitude"),
        "longitude": attrs.get("Longitude"),
        "source_url": SOURCE_URL,
        "source_edited_at": edited,
    }


UPSERT = """
insert into public.ca_alw_facilities
  (row_key, dhcs_number, legal_name, business_name, capacity, address, address_2, city, county, zip,
   phone, latitude, longitude, source_url, source_edited_at, fetched_at)
values
  (%(row_key)s, %(dhcs_number)s, %(legal_name)s, %(business_name)s, %(capacity)s, %(address)s, %(address_2)s,
   %(city)s, %(county)s, %(zip)s, %(phone)s, %(latitude)s, %(longitude)s, %(source_url)s,
   %(source_edited_at)s, now())
on conflict (row_key) do update set
  dhcs_number = excluded.dhcs_number, legal_name = excluded.legal_name, business_name = excluded.business_name,
  capacity = excluded.capacity, address = excluded.address, address_2 = excluded.address_2,
  city = excluded.city, county = excluded.county, zip = excluded.zip, phone = excluded.phone,
  latitude = excluded.latitude, longitude = excluded.longitude, source_url = excluded.source_url,
  source_edited_at = excluded.source_edited_at, fetched_at = now()
"""


def publish(cur: psycopg.Cursor, as_of: datetime | None) -> list[dict]:
    """Set or clear facilities.ca_alw_listed_as_of; return the homes that changed."""
    listed_on = (as_of or datetime.now(timezone.utc)).date()
    cur.execute(
        """
        with listed as (
          select distinct facility_id from public.ca_alw_facilities
          where facility_id is not null and match_method = any(%s)
        ),
        set_rows as (
          update public.facilities f set ca_alw_listed_as_of = %s
          where f.id in (select facility_id from listed)
            and f.ca_alw_listed_as_of is distinct from %s
          returning f.id, f.state_code, f.city_slug, f.slug
        ),
        cleared as (
          update public.facilities f set ca_alw_listed_as_of = null
          where f.state_code = 'CA' and f.ca_alw_listed_as_of is not null
            and f.id not in (select facility_id from listed)
          returning f.id, f.state_code, f.city_slug, f.slug
        )
        select * from set_rows union all select * from cleared
        """,
        (list(PUBLISHED_METHODS), listed_on, listed_on),
    )
    return cur.fetchall()


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the DHCS Assisted Living Waiver list")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Load and match, then roll back")
    mode.add_argument("--publish", action="store_true", help="Also set badges and revalidate")
    args = parser.parse_args()
    if not DSN:
        sys.exit("Set SUPABASE_DB_URL or DATABASE_URL env var")

    raw, edited = fetch_layer()
    records = {r["row_key"]: r for r in (to_record(a, edited) for a in raw) if r}
    print(f"DHCS ALW list: {len(raw)} rows, {len(records)} distinct homes, edited {edited}")
    if len(records) < MIN_ROWS:
        sys.exit(f"Only {len(records)} rows; expected about 1,200. Stopping without changes.")

    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.executemany(UPSERT, list(records.values()))
            cur.execute(
                "delete from public.ca_alw_facilities where not (row_key = any(%s))",
                (list(records),),
            )
            print(f"Removed {cur.rowcount} rows no longer on the DHCS list")
            cur.execute("select * from public.match_ca_alw()")
            for row in cur.fetchall():
                print(f"  match {row['match_kind']}: {row['row_count']}")
            cur.execute(
                """
                select count(distinct a.facility_id) as homes,
                       count(distinct a.facility_id) filter (where f.publishable) as publishable
                from public.ca_alw_facilities a join public.facilities f on f.id = a.facility_id
                where a.match_method = any(%s)
                """,
                (list(PUBLISHED_METHODS),),
            )
            totals = cur.fetchone()
            print(f"Matched homes: {totals['homes']} ({totals['publishable']} publishable)")

            changed: list[dict] = []
            if args.publish:
                changed = publish(cur, edited)
                print(f"Badge changes: {len(changed)} homes")

        if args.dry_run:
            conn.rollback()
            print("Dry run: rolled back")
            return
        conn.commit()

    if changed:
        paths: list[str] = []
        for home in changed:
            paths.extend(profile_paths(home["state_code"], home["city_slug"], home["slug"]))
        post_profile_revalidation(paths, [str(home["id"]) for home in changed])


if __name__ == "__main__":
    main()
