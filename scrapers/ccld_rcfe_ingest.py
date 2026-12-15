#!/usr/bin/env python3
"""
Ingest California RCFE roster for Alameda County into StarlynnCare facilities.

Data sources
------------
1.  CDSS statewide RCFE file — roster, status, closed date, capacity, licensee
    https://www.ccld.dss.ca.gov/transparencyapi/api/DownloadStateData/ResidentialElderCareFacility
    Filter: "County Name" = --county (uppercase), or --statewide.
    (Replaces the CHHS/CKAN roster, frozen at file_date 05/25/2025; data.ca.gov
    resource 6b2f5818 is datastore-inactive/404. See scrapers/_cdss_live.py.)

2.  CDSS Transparency API — per-facility visit metrics (once per run, statewide)
    https://www.ccld.dss.ca.gov/transparencyapi/api/Facility/<any>
    Returns a ~30 MB JSON array of every CCLD facility; we filter in-memory.
    Cached to /tmp/ccld_facility_all_cache.json (TTL: 24 h) to avoid hammering
    the server on repeated runs.

Matching: existing rows are found by (state_code, license_number) and updated
    in place, so a CDSS rename or city fix never forks a second row. New
    licenses are inserted with publishable = false. On an existing row this
    script only ever turns publishable off, when CDSS newly reports CLOSED or
    REVOKED (recompute/review owns publishing), and
    license_status only moves forward in time (migration 0082 guard).

Run modes
---------
    python ccld_rcfe_ingest.py --dry-run          # CKAN only, no DB
    python ccld_rcfe_ingest.py --smoke            # first 10 records, writes DB
    python ccld_rcfe_ingest.py                    # full Alameda ingest
    python ccld_rcfe_ingest.py --force-publish    # skip memory-care gate (testing)

Memory-care identification
--------------------------
Pass 1 (name regex): flag rcfe_memory_care if the facility name or licensee
contains any of the canonical memory-care keywords.
Pass 2 (citation scan, Phase D): flag facilities cited under Title 22 §87705
  (dementia-care requirements) or §87706 (dementia-advertising requirements).
  Run mc_disclosure_ingest.py after the citation ingest to update
  memory_care_disclosure_filed based on these citations.
Pass 3 (manual): only manually-confirmed facilities get publishable = true
  UNLESS --force-publish is set.

Regulatory note — §1569.626 vs §1569.627 (common confusion)
------------------------------------------------------------
•  HSC §1569.626 — dementia TRAINING requirements for direct-care staff.
   This section sets the 12-hour dementia-care training clock. It does not
   create a disclosure obligation that we can query.

•  HSC §1569.627 — dementia DISCLOSURE requirement.
   Any RCFE that *advertises* special care, special programming, or a special
   environment for persons with dementia must disclose special features in its
   plan of operation filed with CDSS. This is the canonical "memory-care
   facility" designation signal. CDSS does not currently publish a structured
   list of these filings (as of April 2026), so we rely on the §87705/§87706
   citation scan (mc_disclosure_ingest.py) as a proxy until they do.

Capacity tiers (migration 0008)
--------------------------------
facilities.capacity_tier is a generated column derived from beds:
  'small'   beds ≤ 6   — board-and-care, single-family-home conversions
  'medium'  7–49 beds  — small/medium freestanding RCFE
  'large'   ≥ 50 beds  — community-style, purpose-built buildings
  'unknown' beds IS NULL
This column is computed by Postgres; do not write it from this script.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import psycopg
import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_CODE = "CA"
SCRAPER_NAME = "cdss_ccld_rcfe_alameda"
COUNTY_FILTER = "ALAMEDA"

# Live CDSS source (see _cdss_live.py). The CKAN roster is retired: it was
# frozen at 05/25/2025 and each re-ingest reverted newer live statuses.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _cdss_live as live  # noqa: E402

CDSS_CACHE_DIR = REPO_ROOT / "data" / ".cache" / "cdss"

TRANSPARENCY_ALL_URL = (
    "https://www.ccld.dss.ca.gov/transparencyapi/api/Facility/any"
)
TRANSPARENCY_CACHE = Path("/tmp/ccld_facility_all_cache.json")
TRANSPARENCY_CACHE_TTL_HOURS = 24

# Network hardening
HTTP_TIMEOUT_SECS = 30
HTTP_MAX_RETRIES = 6


def _get_with_retries(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = HTTP_TIMEOUT_SECS,
    max_retries: int = HTTP_MAX_RETRIES,
) -> requests.Response:
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=timeout)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"HTTP {resp.status_code}", response=resp)
            resp.raise_for_status()
            return resp
        except Exception as e:  # noqa: BLE001 - intentional broad retry boundary
            last_exc = e
            sleep = min(20.0, 0.8 * (2 ** attempt))
            if isinstance(e, requests.HTTPError) and getattr(e, "response", None) is not None:
                ra = e.response.headers.get("Retry-After")
                if ra and ra.isdigit():
                    sleep = min(60.0, float(ra))
            print(f"Retrying request ({attempt+1}/{max_retries}) after {sleep:.1f}s: {url}", file=sys.stderr)
            time.sleep(sleep)
    raise RuntimeError(f"Request failed after {max_retries} attempts: {url}") from last_exc

FACILITY_PROFILE_URL = (
    "https://www.ccld.dss.ca.gov/carefacilitysearch/?rewrite=FacDetail&facNum={}"
)

# Regex for Phase 1 memory-care identification.
# Matches facility_name or licensee (case-insensitive, word-boundary anchored).
#
# Two categories:
#   A) Explicit keywords in the facility name
#   B) Known national/regional chains whose standard product includes a
#      dedicated memory-care unit. Brand presence is sufficient evidence;
#      Phase D (SS87705/87706 citation scan) will confirm or correct.
#
# Tier 1 — strict MC terminology in facility name. Sole signal sufficient to publish.
MC_EXPLICIT_RE = re.compile(
    r"\b("
    r"memory\s*care|memory[-\s]care|memory[-\s]support"
    r"|dementia|alzheimer"
    r"|reminiscence"
    r"|cognitive\s+care|cognitive\s+memory"
    r")\b",
    re.IGNORECASE,
)

# Tier 2 — chain operators whose CA portfolio includes MC at SOME but not ALL properties.
# A hit alone routes the facility to /admin/mc-review (mc_review_status='needs_review').
MC_CHAIN_RE = re.compile(
    r"\b("
    r"silverado|aegis|belmont\s+village|brookdale|watermark\s+at|the\s+watermark"
    r"|oakmont\s+of|merrill\s+gardens|ivy\s+park|sunrise\s+(senior\s+living|of)"
    r"|atria|pacifica\s+senior\s+living|eskaton|cogir|carlton\s+senior\s+living"
    r"|pegasus\s+senior\s+living|holiday\s+by\s+atria|activcare|front\s+porch"
    r"|episcopal\s+senior\s+communities|generations|spectrum\s+senior\s+living"
    r"|elegance\s+\w+"
    r")\b",
    re.IGNORECASE,
)

# City→county lookup for sanity-check. CDSS occasionally mis-assigns facilities.
# Skip known city-county mismatches to maintain data quality per county.
# Keys = CKAN county_name normalized: spaces → underscores, uppercased.
COUNTY_CITY_EXCLUSIONS = {
    "ALAMEDA": frozenset({
        "concord", "walnut-creek", "antioch", "pittsburg", "brentwood",
        "richmond", "el-cerrito", "san-pablo", "hercules", "pinole",
        "san-jose", "santa-clara", "milpitas", "sunnyvale",
        "san-francisco", "south-san-francisco", "daly-city",
    }),
    # San Francisco County ingest must NOT exclude the city of San Francisco.
    "SAN_FRANCISCO": frozenset(),
    # Add other counties' exclusions as needed:
    # "CONTRA_COSTA": frozenset({"berkeley", "oakland", "hayward"}),
}


def _county_exclusion_key(ingest_county: str) -> str:
    return ingest_county.strip().replace(" ", "_").upper()

REQUEST_DELAY_SECS = 0.5  # polite delay between Transparency API calls

# ---------------------------------------------------------------------------
# Env
# ---------------------------------------------------------------------------


def load_env() -> None:
    for name in (".env.local", ".env"):
        p = REPO_ROOT / name
        if p.is_file():
            load_dotenv(p)


# ---------------------------------------------------------------------------
# Slug helpers
# ---------------------------------------------------------------------------


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "facility"


# Known CKAN / CDSS typos → canonical hub slug (must match `src/lib/regions.ts`).
_CITY_SLUG_ALIASES: dict[str, str] = {
    "cirtus-heights": "citrus-heights",
}


def slugify_city(raw_city: str) -> str:
    """Normalize facility_city into city_slug; aliases fix recurring data-entry typos."""
    base = slugify(raw_city)
    return _CITY_SLUG_ALIASES.get(base, base)


def titleize(text: str) -> str:
    """Uppercase-all CDSS names → Title Case."""
    if not text:
        return text
    stop = {"and", "or", "of", "in", "the", "a", "at", "by", "for", "to",
            "de", "del", "las", "los", "el", "la", "&"}
    words = text.lower().split()
    result = []
    for i, w in enumerate(words):
        result.append(w if (i > 0 and w in stop) else w.capitalize())
    return " ".join(result)


def pad_license(num: int | str) -> str:
    """CDSS facility numbers are 9 digits, sometimes stored as ints → restore leading zeros."""
    return str(int(num)).zfill(9)


def facility_slug(name: str, license_num: str) -> str:
    """Stable slug: name-slug + last-6 of license number."""
    base = slugify(name)
    suffix = license_num[-6:].lstrip("0") or license_num[-2:]
    return f"{base}-{suffix}"


# ---------------------------------------------------------------------------
# Parse helpers
# ---------------------------------------------------------------------------


def parse_date_cdss(val: str | None) -> date | None:
    """Parse M/D/YYYY dates from CDSS (license_first_date, LastVisitDate)."""
    if not val or str(val).strip() in ("", "None"):
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(val).strip(), fmt).date()
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# Source 1: CKAN roster
# ---------------------------------------------------------------------------


def bulk_row_to_roster(row: dict[str, str]) -> dict[str, Any]:
    """Map a CDSS bulk-file row onto the roster keys build_facility_row expects."""
    return {
        "facility_type": row.get("Facility Type") or "",
        "facility_number": row.get("Facility Number"),
        "facility_name": row.get("Facility Name") or "",
        "licensee": row.get("Licensee") or "",
        "facility_administrator": row.get("Facility Administrator") or "",
        "facility_telephone_number": row.get("Facility Telephone Number") or "",
        "facility_address": row.get("Facility Address") or "",
        "facility_city": row.get("Facility City") or "",
        "facility_zip": row.get("Facility Zip") or None,
        "county_name": row.get("County Name") or "",
        "facility_capacity": row.get("Facility Capacity") or None,
        "facility_status": (row.get("Facility Status") or "").upper(),
        "closed_date": row.get("Closed Date") or "",
        "license_first_date": row.get("License First Date") or "",
        "last_visit_date": row.get("Last Visit Date") or "",
    }


def fetch_county_rcfe_roster(
    county_filter: str | None,
    limit: int | None = None,
) -> tuple[list[dict[str, Any]], datetime]:
    """
    Pull RCFE records from the live CDSS statewide file.
    county_filter None means statewide. Returns (rows, fetched_at).
    """
    snapshot = live.fetch_bulk_rcfe(cache_dir=CDSS_CACHE_DIR)
    want = county_filter.replace("_", " ").strip().upper() if county_filter else None
    rows = [
        bulk_row_to_roster(r)
        for r in snapshot.rows.values()
        if want is None or (r.get("County Name") or "").strip().upper() == want
    ]
    rows.sort(key=lambda r: str(r["facility_number"]))
    if limit:
        rows = rows[:limit]
    return rows, snapshot.fetched_at


# ---------------------------------------------------------------------------
# Source 2: Transparency API — statewide facility metrics (cached)
# ---------------------------------------------------------------------------


def load_transparency_all(force_refresh: bool = False) -> dict[str, dict[str, Any]]:
    """
    Download (and cache) the 30 MB CDSS transparency facility dump.
    Returns a dict keyed by zero-padded 9-digit facility_number string.
    """
    cache_valid = (
        not force_refresh
        and TRANSPARENCY_CACHE.exists()
        and (
            datetime.now() - datetime.fromtimestamp(TRANSPARENCY_CACHE.stat().st_mtime)
            < timedelta(hours=TRANSPARENCY_CACHE_TTL_HOURS)
        )
    )

    if cache_valid:
        print(f"Using cached Transparency API data: {TRANSPARENCY_CACHE}")
        with open(TRANSPARENCY_CACHE) as f:
            raw = json.load(f)
    else:
        print(f"Downloading Transparency API data (~30 MB) from {TRANSPARENCY_ALL_URL} …")
        resp = _get_with_retries(
            TRANSPARENCY_ALL_URL,
            timeout=120,
            headers={"User-Agent": "StarlynnCare/RCFE-ingest"},
        )
        raw = resp.json()
        with open(TRANSPARENCY_CACHE, "w") as f:
            json.dump(raw, f)
        print(f"Cached to {TRANSPARENCY_CACHE}")

    # Build lookup: pad FacilityNumber to 9 chars
    lookup: dict[str, dict[str, Any]] = {}
    for item in raw:
        num_raw = str(item.get("FacilityNumber") or "").strip()
        if num_raw:
            key = num_raw.zfill(9)
            lookup[key] = item
    print(f"Transparency lookup: {len(lookup)} facilities loaded")
    return lookup


# ---------------------------------------------------------------------------
# Memory-care classification
# ---------------------------------------------------------------------------


def classify_facility(
    row: dict[str, Any],
) -> tuple[str, str | None, bool, bool]:
    """
    Returns (care_category, designation, explicit_match: bool, chain_match: bool).

    care_category options (from migration 0002):
      rcfe_memory_care | rcfe_general | ccrc | snf_* (N/A here)

    explicit_match: facility name contains strict MC terminology
    chain_match: facility name contains a chain operator pattern

    Identification is Pass 1 only (name regex). Pass 2 (citation scan §87705/§87706)
    runs in Phase D after inspection HTML is ingested.
    """
    ftype = (row.get("facility_type") or "").upper()
    is_ccrc = "CONTINUING CARE RETIREMENT COMMUNITY" in ftype

    name = row.get("facility_name") or ""
    licensee = row.get("licensee") or ""
    combined = f"{name} {licensee}"

    explicit_match = bool(MC_EXPLICIT_RE.search(combined))
    chain_match = bool(MC_CHAIN_RE.search(combined))

    if is_ccrc:
        care_category = "ccrc"
        if explicit_match:
            # CCRC with explicit MC terminology keeps CCRC designation
            designation = f"CCRC — name indicates memory-care program"
        elif chain_match:
            # CCRC with chain match gets a chain-describing designation
            chain_name = MC_CHAIN_RE.search(combined)
            designation = f"CCRC — operated by {chain_name.group() if chain_name else 'recognized chain'}"
        else:
            designation = "CCRC — memory-care capability unconfirmed"
    else:
        if explicit_match:
            # A name is not evidence of memory care (MEMORY.md 2026-12-15).
            # The category follows the label; a CDSS dementia-rule citation
            # promotes it in ccld_citations_ingest.promote_memory_care.
            care_category = "rcfe_general"
            designation = f"RCFE — name indicates dementia/memory-care program"
        elif chain_match:
            care_category = "rcfe_general"  # chain-only facilities don't auto-categorize as memory care
            chain_name = MC_CHAIN_RE.search(combined)
            designation = f"RCFE — operated by {chain_name.group() if chain_name else 'recognized chain'}"
        else:
            care_category = "rcfe_general"
            designation = None

    return care_category, designation, explicit_match, chain_match


# ---------------------------------------------------------------------------
# Build DB row
# ---------------------------------------------------------------------------


def build_facility_row(
    ckan: dict[str, Any],
    trans: dict[str, Any] | None,
    force_publish: bool = False,
    ingest_county: str = "ALAMEDA",
) -> dict[str, Any] | None:
    """
    Map one CKAN + Transparency row to a facilities INSERT dict.
    Returns None if the record should be skipped (e.g. city outside target county).
    """
    raw_num = ckan.get("facility_number")
    license_num = pad_license(raw_num) if raw_num else "000000000"

    raw_name = (ckan.get("facility_name") or "").strip()
    name = titleize(raw_name) or f"Facility {license_num}"

    raw_city = (ckan.get("facility_city") or "").strip()
    city = titleize(raw_city)
    city_slug = slugify_city(raw_city) if raw_city else "unknown-city"

    exc_key = _county_exclusion_key(ingest_county)
    excluded = COUNTY_CITY_EXCLUSIONS.get(exc_key)
    if excluded is None:
        excluded = frozenset()
    if city_slug in excluded:
        return None

    slug = facility_slug(name, license_num)

    raw_status = (ckan.get("facility_status") or "").strip().upper()

    care_category, designation, explicit_match, chain_match = classify_facility(ckan)

    # Check if we already have memory_care_disclosure_filed from a previous run
    # This requires a database lookup, but for now we'll default to False and let
    # the recompute script handle the final publishable calculation
    memory_care_disclosure_filed_existing = False  # Will be set by mc_disclosure_ingest.py

    # Seed mc_review_status based on signal strength
    if force_publish and raw_status == "LICENSED":
        # Force publish overrides normal logic for testing
        mc_review_status = 'auto_published'
    elif explicit_match or memory_care_disclosure_filed_existing:
        mc_review_status = 'auto_published'
    elif chain_match:
        mc_review_status = 'needs_review'
    else:
        mc_review_status = 'auto_published'  # Will be rejected at recompute (publishable=false)

    # For backward compatibility, keep serves_memory_care as explicit OR chain match for now
    # The recompute script will reset it correctly based on Tier 1 signals + manual approvals
    serves_mc = explicit_match or chain_match

    # publishable: LICENSED + memory-care confirmed (or force flag for testing)
    # New licenses are inserted unpublished unless --force-publish (testing).
    # recompute_publishable.py / human review decide publication.
    publishable = bool(force_publish and raw_status == "LICENSED")

    # last inspection date from Transparency API
    last_inspection: date | None = parse_date_cdss(ckan.get("last_visit_date"))
    if last_inspection is None and trans:
        last_inspection = parse_date_cdss(trans.get("LastVisitDate"))

    # license_first_date → use as a rough proxy for license_expiration? No —
    # CA RCFEs don't have an expiration date per se (annual renewal). We store
    # license_first_date in the notes but leave license_expiration null.

    raw_cap = ckan.get("facility_capacity")
    beds: int | None = None
    if raw_cap is not None:
        try:
            beds = int(float(str(raw_cap)))
        except (ValueError, TypeError):
            pass

    raw_phone = (ckan.get("facility_telephone_number") or "").strip()
    raw_zip = ckan.get("facility_zip")
    zip_str: str | None = None
    if raw_zip:
        digits = re.sub(r"[^0-9]", "", str(raw_zip))[:5]
        zip_str = digits.zfill(5) if digits and digits != "00000" else None

    source_url = FACILITY_PROFILE_URL.format(license_num)

    return {
        "state_code": STATE_CODE,
        "name": name,
        "cms_id": None,  # RCFEs are state-only; no CMS certification
        "license_number": license_num,
        "license_type": ckan.get("facility_type") or None,
        "street": titleize((ckan.get("facility_address") or "").strip()) or None,
        "city": city or None,
        "zip": zip_str,
        "city_slug": city_slug,
        "slug": slug,
        "beds": beds,
        "facility_type": "rcfe",
        "certification_type": "state",
        "operator_name": titleize((ckan.get("licensee") or "").strip()) or None,
        "management_company": titleize(
            (ckan.get("facility_administrator") or "").strip()
        ) or None,
        "ownership_type": None,  # not in CDSS data
        "phone": raw_phone or None,
        "website": None,
        "cms_star_rating": None,
        "last_inspection_date": last_inspection,
        "latitude": None,
        "longitude": None,
        "source_url": source_url,
        # 0002_alameda_beachhead.sql columns
        "care_category": care_category,
        "serves_memory_care": serves_mc,
        "memory_care_designation": designation,
        "license_status": ckan.get("facility_status") or None,
        "license_expiration": None,
        # Only used on INSERT of a brand-new license. Existing rows keep theirs.
        "publishable": publishable,
        "license_status_source": live.SOURCE_BULK,
        "license_status_checked_at": None,  # set by main() to the fetch time
        "license_closed_date": parse_date_cdss(ckan.get("closed_date")),
        # 0010_mc_signal_columns.sql — new tiered signal model
        "mc_signal_explicit_name": explicit_match,
        "mc_signal_chain_name": chain_match,
        "mc_review_status": mc_review_status,
    }


# ---------------------------------------------------------------------------
# DB upsert
# ---------------------------------------------------------------------------

INSERT_SQL = """
INSERT INTO facilities (
    state_code, name, cms_id,
    license_number, license_type,
    street, city, zip,
    city_slug, slug,
    beds, facility_type, certification_type,
    operator_name, management_company, ownership_type,
    phone, website,
    cms_star_rating, last_inspection_date,
    latitude, longitude,
    source_url,
    care_category, serves_memory_care, memory_care_designation,
    license_status, license_expiration, publishable,
    license_status_source, license_status_checked_at, license_closed_date,
    mc_signal_explicit_name, mc_signal_chain_name, mc_review_status,
    updated_at
) VALUES (
    %(state_code)s, %(name)s, %(cms_id)s,
    %(license_number)s, %(license_type)s,
    %(street)s, %(city)s, %(zip)s,
    %(city_slug)s, %(slug)s,
    %(beds)s, %(facility_type)s, %(certification_type)s,
    %(operator_name)s, %(management_company)s, %(ownership_type)s,
    %(phone)s, %(website)s,
    %(cms_star_rating)s, %(last_inspection_date)s,
    %(latitude)s, %(longitude)s,
    %(source_url)s,
    %(care_category)s, %(serves_memory_care)s, %(memory_care_designation)s,
    %(license_status)s, %(license_expiration)s, %(publishable)s,
    %(license_status_source)s, %(license_status_checked_at)s, %(license_closed_date)s,
    %(mc_signal_explicit_name)s, %(mc_signal_chain_name)s, %(mc_review_status)s,
    now()
)
ON CONFLICT (state_code, city_slug, slug) DO NOTHING
RETURNING id
"""

# Existing rows: matched by license number. Never sets publishable = true;
# sets it false only when this run's newer CDSS status is CLOSED/REVOKED. Never touches slug,
# city_slug, website, phone_override, marketing_name, or hand-set review state.
# Memory-care signals only move up (a §87705 citation promotion survives).
# license_status only changes when this run's check is newer than the stored
# one (also enforced by trg_facilities_license_status_guard, migration 0082).
UPDATE_SQL = """
UPDATE facilities SET
    name                      = %(name)s,
    license_type              = %(license_type)s,
    street                    = %(street)s,
    city                      = %(city)s,
    zip                       = %(zip)s,
    beds                      = %(beds)s,
    operator_name             = %(operator_name)s,
    management_company        = %(management_company)s,
    phone                     = COALESCE(%(phone)s, phone),
    last_inspection_date      = GREATEST(last_inspection_date, %(last_inspection_date)s),
    source_url                = %(source_url)s,
    serves_memory_care        = (COALESCE(serves_memory_care, false) OR %(serves_memory_care)s),
    care_category             = CASE
        WHEN care_category IN ('rcfe_memory_care', 'ccrc') THEN care_category
        ELSE %(care_category)s END,
    memory_care_designation   = COALESCE(memory_care_designation, %(memory_care_designation)s),
    mc_signal_explicit_name   = %(mc_signal_explicit_name)s,
    mc_signal_chain_name      = %(mc_signal_chain_name)s,
    license_status            = CASE
        WHEN license_status_checked_at IS NULL
          OR license_status_checked_at < %(license_status_checked_at)s
        THEN %(license_status)s ELSE license_status END,
    license_closed_date       = CASE
        WHEN license_status_checked_at IS NULL
          OR license_status_checked_at < %(license_status_checked_at)s
        THEN %(license_closed_date)s ELSE license_closed_date END,
    license_status_source     = CASE
        WHEN license_status_checked_at IS NULL
          OR license_status_checked_at < %(license_status_checked_at)s
        THEN %(license_status_source)s ELSE license_status_source END,
    -- A newer CDSS CLOSED/REVOKED unpublishes; nothing here ever publishes.
    publishable               = CASE
        WHEN %(license_status)s IN ('CLOSED', 'REVOKED')
         AND (license_status_checked_at IS NULL
              OR license_status_checked_at < %(license_status_checked_at)s)
        THEN false ELSE publishable END,
    license_status_checked_at = GREATEST(license_status_checked_at, %(license_status_checked_at)s),
    updated_at                = now()
WHERE id = %(id)s::uuid
"""


def upsert_facilities(
    conn: psycopg.Connection,
    rows: list[dict[str, Any]],
) -> tuple[int, int]:
    """Returns (new_count, updated_count). Matches on (CA, license_number)."""
    new_count = 0
    updated_count = 0
    with conn.cursor() as cur:
        cur.execute(
            "SELECT license_number, id::text FROM facilities WHERE state_code = %s AND license_number = ANY(%s)",
            (STATE_CODE, [r["license_number"] for r in rows]),
        )
        existing: dict[str, list[str]] = {}
        for lic, fid in cur.fetchall():
            existing.setdefault(lic, []).append(fid)
        for row in rows:
            ids = existing.get(row["license_number"])
            if ids:
                if len(ids) > 1:
                    print(f"  ! {len(ids)} rows share license {row['license_number']}; updating all", file=sys.stderr)
                for fid in ids:
                    cur.execute(UPDATE_SQL, {**row, "id": fid})
                updated_count += 1
            else:
                cur.execute(INSERT_SQL, row)
                if cur.fetchone():
                    new_count += 1
                else:
                    print(f"  ! slug collision for new license {row['license_number']} ({row['slug']}); skipped", file=sys.stderr)
    conn.commit()
    return new_count, updated_count


# ---------------------------------------------------------------------------
# Summary printout
# ---------------------------------------------------------------------------


def print_summary(rows: list[dict[str, Any]]) -> None:
    status_counts: dict[str, int] = {}
    cat_counts: dict[str, int] = {}
    tier_counts: dict[str, int] = {"small": 0, "medium": 0, "large": 0, "unknown": 0}
    mc_count = 0
    publishable_count = 0
    explicit_count = 0
    chain_count = 0
    disclosure_count = 0

    for r in rows:
        s = r.get("license_status") or "UNKNOWN"
        status_counts[s] = status_counts.get(s, 0) + 1
        c = r.get("care_category") or "unknown"
        cat_counts[c] = cat_counts.get(c, 0) + 1
        if r.get("serves_memory_care"):
            mc_count += 1
        if r.get("publishable"):
            publishable_count += 1
        if r.get("mc_signal_explicit_name"):
            explicit_count += 1
        if r.get("mc_signal_chain_name"):
            chain_count += 1
        # Note: memory_care_disclosure_filed will be populated by mc_disclosure_ingest.py
        # For now, we can't count it in the ingest summary
        
        # Compute tier from beds (mirrors the generated column logic in migration 0008)
        beds = r.get("beds")
        if beds is None:
            tier_counts["unknown"] += 1
        elif beds <= 6:
            tier_counts["small"] += 1
        elif beds <= 49:
            tier_counts["medium"] += 1
        else:
            tier_counts["large"] += 1

    print(f"\n{'='*60}")
    print(f"RCFE summary ({len(rows)} total records)")
    print(f"{'='*60}")
    print(f"\nBy license status:")
    for s, n in sorted(status_counts.items()):
        print(f"  {s:<20} {n:>4}")
    print(f"\nBy care category:")
    for c, n in sorted(cat_counts.items()):
        print(f"  {c:<28} {n:>4}")
    print(f"\nBy capacity tier (≤6 / 7–49 / 50+):")
    print(f"  small   (≤6 beds)    {tier_counts['small']:>4}")
    print(f"  medium  (7–49 beds)  {tier_counts['medium']:>4}")
    print(f"  large   (50+ beds)   {tier_counts['large']:>4}")
    print(f"  unknown (no beds)    {tier_counts['unknown']:>4}")
    print(f"\nMemory Care Signal Breakdown:")
    print(f"  Explicit MC terminology:       {explicit_count:>4}")
    print(f"  Chain name match only:         {chain_count:>4}")
    print(f"  Total flagged (explicit+chain): {mc_count:>4}")
    print(f"\nPublishable (LICENSED + memory-care): {publishable_count}")
    print(f"{'='*60}\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CDSS CCLD Alameda County RCFE ingest → StarlynnCare facilities"
    )
    parser.add_argument(
        "--county",
        default=COUNTY_FILTER,
        help='County to ingest (CKAN county_name, uppercase recommended). Examples: "ALAMEDA", "CONTRA COSTA", "LOS_ANGELES", "ORANGE", "SAN_DIEGO", "SACRAMENTO", "RIVERSIDE".',
    )
    parser.add_argument(
        "--statewide",
        action="store_true",
        help="Ingest every California RCFE in the CDSS file (ignores --county).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch CKAN data and print summary; do not write to Postgres.",
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Limit to first 10 facilities (writes DB unless --dry-run).",
    )
    parser.add_argument(
        "--force-publish",
        action="store_true",
        help="Mark all LICENSED facilities publishable regardless of memory-care flag.",
    )
    parser.add_argument(
        "--refresh-cache",
        action="store_true",
        help="Force re-download of the Transparency API statewide JSON.",
    )
    args = parser.parse_args()

    load_env()

    if not args.dry_run and not os.environ.get("DATABASE_URL"):
        print(
            "DATABASE_URL is not set. Add your Supabase Postgres URI to .env.local "
            "(Dashboard → Database → Connection string → URI).",
            file=sys.stderr,
        )
        sys.exit(1)

    # ── Step 1: CKAN roster ──────────────────────────────────────────────
    limit = 10 if args.smoke else None
    county = None if args.statewide else str(args.county or COUNTY_FILTER).strip().upper()
    label = "statewide" if county is None else f"{county.title()} County"
    print(f"Fetching {label} RCFE roster from the live CDSS file …")
    ckan_rows, fetched_at = fetch_county_rcfe_roster(county_filter=county, limit=limit)
    print(f"CDSS rows received: {len(ckan_rows)} (fetched {fetched_at.isoformat()})")

    # ── Step 2: Transparency "Facility/any" dump ─────────────────────────
    # Retired by default: verified 2026-04-26 it lists child-care facilities
    # only, so it never matched an RCFE. Last Visit Date now comes from the
    # CDSS bulk file itself. Kept behind --refresh-cache for diagnostics.
    trans_lookup: dict[str, dict[str, Any]] = {}
    if args.refresh_cache and not args.dry_run:
        try:
            trans_lookup = load_transparency_all(force_refresh=True)
        except Exception as e:
            print(f"Warning: Transparency dump unavailable ({e}).", file=sys.stderr)

    # ── Step 3: Build facility rows ──────────────────────────────────────
    facility_rows: list[dict[str, Any]] = []
    skipped_geo = 0
    for ckan in ckan_rows:
        raw_num = ckan.get("facility_number")
        padded = pad_license(raw_num) if raw_num else None
        trans = trans_lookup.get(padded) if padded else None
        row = build_facility_row(
            ckan, trans, force_publish=args.force_publish, ingest_county=county or "STATEWIDE"
        )
        if row is not None:
            row["license_status_checked_at"] = fetched_at
        if row is None:
            skipped_geo += 1
        else:
            facility_rows.append(row)
    if skipped_geo:
        print(f"Skipped {skipped_geo} records due to county/city sanity filters")

    print_summary(facility_rows)

    if args.dry_run:
        print("Dry run — database not modified.")
        if facility_rows:
            print("Sample record (first):")
            sample = facility_rows[0]
            for k, v in sample.items():
                if v is not None:
                    print(f"  {k}: {v}")
        return

    # ── Step 4: Upsert ───────────────────────────────────────────────────
    dsn = os.environ["DATABASE_URL"]
    started_at = datetime.now(timezone.utc)
    scrape_run_id: str | None = None
    error_log: str | None = None
    run_status = "failed"

    try:
        with psycopg.connect(dsn) as conn:
            # Open scrape_run
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO scrape_runs (state_code, scraper_name, status, started_at)
                    VALUES (%s, %s, 'running', %s)
                    RETURNING id::text
                    """,
                    (STATE_CODE, SCRAPER_NAME, started_at),
                )
                scrape_run_id = cur.fetchone()[0]
            conn.commit()

            print(f"Upserting {len(facility_rows)} rows …")
            new_count, updated_count = upsert_facilities(conn, facility_rows)
            completed_at = datetime.now(timezone.utc)

            # Close scrape_run
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE scrape_runs SET
                        completed_at   = %s,
                        status         = 'success',
                        records_found  = %s,
                        records_new    = %s,
                        records_updated = %s
                    WHERE id = %s::uuid
                    """,
                    (
                        completed_at,
                        len(facility_rows),
                        new_count,
                        updated_count,
                        scrape_run_id,
                    ),
                )
            conn.commit()

        run_status = "success"
        print(
            f"Done. New rows: {new_count}  Updated: {updated_count}"
            f"  scrape_run: {scrape_run_id}"
        )

    except Exception as e:
        error_log = str(e)
        print(f"ERROR: {error_log}", file=sys.stderr)
        if scrape_run_id:
            try:
                with psycopg.connect(dsn) as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE scrape_runs SET
                                completed_at = now(),
                                status = 'failed',
                                error_log = %s
                            WHERE id = %s::uuid
                            """,
                            (error_log, scrape_run_id),
                        )
                    conn.commit()
            except Exception as cleanup_err:
                print(
                    f"Could not record failure on scrape_run: {cleanup_err}",
                    file=sys.stderr,
                )
        sys.exit(1)

    # ── Step 5: Update states row ────────────────────────────────────────
    if run_status == "success":
        try:
            with psycopg.connect(dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE states SET
                            last_successful_scrape = now(),
                            scraper_name           = %s,
                            confidence             = 'high'
                        WHERE code = %s
                        """,
                        (SCRAPER_NAME, STATE_CODE),
                    )
                conn.commit()
        except Exception as e:
            print(f"Note: could not update states row: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
