#!/usr/bin/env python3
"""
Recompute serves_memory_care and publishable flags from tiered signal model.

Background
----------
This script runs SQL steps for the tiered signal model (Option C for directories):

1. Recompute serves_memory_care (gov/chain tier-1, or APFM ∩ Caring, or manual publish)
2. Recompute publishable from serves_memory_care + license + review status
4. Promote needs_review → auto_published when Option C tier-1 appears
3a. Mark chain-name-only matches as needs_review
3b. Mark single-directory-only (APFM XOR Caring) as needs_review

The script is idempotent and safe to re-run. It should be run after:
- ccld_rcfe_ingest.py (writes signal flags)
- mc_disclosure_ingest.py (Strategy A sets memory_care_disclosure_filed)

And before:
- summarize_inspections.py (so summaries only run for newly publishable rows)

Usage
-----
    python recompute_publishable.py --dry-run     # print what would change
    python recompute_publishable.py               # write to DB
    python recompute_publishable.py --state CA    # California (default)
    python recompute_publishable.py --all-states --dry-run
                                                  # every supported state except TX
    python recompute_publishable.py --state TX    # Texas publish gate (Alz cert + inspection freshness)
    python recompute_publishable.py --state OR    # Oregon endorsement + inspection freshness
    python recompute_publishable.py --state MN    # Minnesota dementia-care flag + freshness
    python recompute_publishable.py --state WA    # Washington dementia contract + freshness
    python recompute_publishable.py --state UT    # Utah SECURE_BEDS > 0 gate + freshness
    python recompute_publishable.py --state IL    # Illinois il_dementia_program_flag OR il_mc_name_match + freshness
    python recompute_publishable.py --state PA    # Pennsylvania mc_designation_type IS NOT NULL OR ALR-Special Care + freshness
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import traceback
from pathlib import Path
from typing import Callable, NamedTuple

import psycopg
from dotenv import load_dotenv

try:
    from scrapers.mn_elder_exception_ids import MN_ELDER_EXCEPTION_IDS
except ImportError:  # python scrapers/recompute_publishable.py
    from mn_elder_exception_ids import MN_ELDER_EXCEPTION_IDS

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE_CODE = "CA"


# ---------------------------------------------------------------------------
# Env
# ---------------------------------------------------------------------------


def load_env() -> None:
    for name in (".env.local", ".env"):
        p = REPO_ROOT / name
        if p.is_file():
            load_dotenv(p)


# ---------------------------------------------------------------------------
# Recompute logic
# ---------------------------------------------------------------------------


def get_before_counts(conn: psycopg.Connection, state_code: str) -> dict[str, int]:
    """Get before counts for reporting."""
    sql = """
        SELECT 
            COUNT(*) FILTER (WHERE serves_memory_care = true) as serves_mc_before,
            COUNT(*) FILTER (WHERE publishable = true) as publishable_before,
            COUNT(*) FILTER (WHERE mc_review_status = 'needs_review') as needs_review_before
        FROM facilities 
        WHERE state_code = %s AND license_status = 'LICENSED'
    """
    
    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        row = cur.fetchone()
        
    return {
        "serves_mc_before": row[0] if row else 0,
        "publishable_before": row[1] if row else 0, 
        "needs_review_before": row[2] if row else 0,
    }


def get_after_counts(conn: psycopg.Connection, state_code: str) -> dict[str, int]:
    """Get after counts for reporting."""
    sql = """
        SELECT 
            COUNT(*) FILTER (WHERE serves_memory_care = true) as serves_mc_after,
            COUNT(*) FILTER (WHERE publishable = true) as publishable_after,
            COUNT(*) FILTER (WHERE mc_review_status = 'needs_review') as needs_review_after
        FROM facilities 
        WHERE state_code = %s AND license_status = 'LICENSED'
    """
    
    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        row = cur.fetchone()
        
    return {
        "serves_mc_after": row[0] if row else 0,
        "publishable_after": row[1] if row else 0,
        "needs_review_after": row[2] if row else 0,
    }


# Any inspections row counts, including a row with no date. The TypeScript
# copy is ANY_INSPECTION_EXISTS_SQL in src/lib/facility/inspectionPresence.ts.
ANY_INSPECTION_EXISTS_SQL = (
    "EXISTS (SELECT 1 FROM inspections any_inspection WHERE any_inspection.facility_id = facilities.id)"
)


def has_any_inspection(inspection_count: int | None) -> bool:
    """A loaded count above zero. None is unknown, not an empty file."""
    return inspection_count is not None and inspection_count > 0


# Same expression the UPDATE writes. Dry-run previews use it too, so a
# preview does not depend on step 1 having already been committed.
SERVES_MEMORY_CARE_EXPR = """
COALESCE(
             -- One rule in every state (MEMORY.md 2026-12-15): memory care is a
             -- regulator's record or a logged human review. A name, a chain
             -- list and a directory listing are never evidence, so
             -- mc_signal_explicit_name, mc_signal_chain_curated and the
             -- APFM/Caring pair stay on the row as context and are not read here.
             COALESCE(memory_care_disclosure_filed, false)
          OR (mc_review_status = 'reviewed_publish')
          -- CA: a CDSS citation under the dementia-care rules (Title 22
          -- sections 87705/87706) is a regulator record for the label.
          OR (state_code = 'CA' AND COALESCE(memory_care_designation, '') ~ '8770[56]')
          -- State-specific Tier-1 signals
          OR (state_code = 'WA' AND COALESCE(wa_dementia_care_contract, false))
          OR (state_code = 'WA' AND COALESCE(wa_memory_care_certified, false))
          OR (state_code = 'WA' AND COALESCE(wa_earc_sdc_contracted, false))
          OR (
            state_code = 'WA'
            AND COALESCE(mc_program_confirmed, false)
            AND NULLIF(BTRIM(mc_program_source_url), '') IS NOT NULL
          )
          -- OR: only the state-issued MCE endorsement qualifies as a Tier-1 signal.
          -- unendorsed_mc_violation is a warning flag — it must NOT set serves_memory_care.
          OR (state_code = 'OR' AND COALESCE(mce_endorsed, false))
          OR (state_code = 'MN' AND COALESCE(mn_dementia_care_licensed, false))
          OR (state_code = 'TX' AND COALESCE(tx_alzheimer_certified, false))
          -- UT: SECURE_BEDS > 0 is the statutory primary signal (R432-270-16 Secure Units).
          -- Set directly by ut_arcgis_facilities_ingest.py; this is belt-and-suspenders.
          OR (state_code = 'UT' AND COALESCE(secure_beds, 0) > 0)
          -- IL: the IDPH Alzheimer's Special Care Program flag. il_mc_name_match
          -- is a name and is not read (MEMORY.md 2026-12-15).
          OR (state_code = 'IL' AND COALESCE(il_dementia_program_flag, false))
          -- PA: DHS HSD bulk export carries the memory-care designation directly.
          -- `mc_designation_type` is a 3-value string column (null / 'Secure Dementia Care Unit'
          -- / 'Special Care') — use IS NOT NULL, never `= true`. The ALR-Special Care
          -- license type is itself a memory-care designation. Both signals are also
          -- mirrored into memory_care_disclosure_filed at ingest, so this branch is
          -- belt-and-suspenders. See scrapers/pa-memory-care-data-methodology.md.
          OR (state_code = 'PA' AND mc_designation_type IS NOT NULL)
          OR (state_code = 'PA' AND license_type = 'ASSISTED LIVING - SPECIAL CARE')
          -- AZ: Directed Care license level (A.A.C. § 10, Art. 8) is the Tier-1 MC signal.
          -- az_license_level is parsed from LICENSE_SUBTYPE suffix at ingest time.
          -- az_mc_subclass (HB2764, effective 2025-07-01) covers future endorsement records.
          OR (state_code = 'AZ' AND az_license_level = 'Directed Care')
          OR (state_code = 'AZ' AND COALESCE(az_mc_subclass, false))
          -- MO: §198.510 Alzheimer's SCU Disclosure (alzheimer_s_scu) or ALF** license.
          -- Both are set by mo_dhss_directory_ingest.py into mo_alzheimer_scu and
          -- memory_care_disclosure_filed. This is belt-and-suspenders.
          OR (state_code = 'MO' AND COALESCE(mo_alzheimer_scu, false))
          OR (state_code = 'MO' AND mo_level_of_care = 'ALF**')
        , false)
"""


# Matches "StarlynnCare row {uuid}" on a closed row. It does not match
# "previous StarlynnCare row(s): {uuid}", which is the new row naming the old ones.
# TODO: a structured successor column would be better than this note.
CLOSED_SUCCESSOR_HOLD_SQL = """
upper(btrim(coalesce(license_status, ''))) = 'CLOSED'
AND license_status_detail ~* 'StarlynnCare row [0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
""".strip()

_SUCCESSOR_ROW_RE = re.compile(
    r"StarlynnCare row ([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})",
    re.IGNORECASE,
)


def successor_row_id(detail: str | None) -> str | None:
    if not detail:
        return None
    match = _SUCCESSOR_ROW_RE.search(detail)
    return match.group(1).lower() if match else None


def hold_closed_successor(license_status: str | None, detail: str | None) -> bool:
    """CLOSED rows that name a successor keep whatever publishable they have."""
    status = (license_status or "").strip().upper()
    return status == "CLOSED" and successor_row_id(detail) is not None


# Blake approved this list on Dec 3 2026. Elder-care residential and nursing
# homes are in. A state that is missing here is out for a newly added home.
# Nursing homes also match facility_type = 'Nursing Home' (PA, CO, WA).
LICENSE_TYPE_ALLOWLIST: dict[str, tuple[str, ...]] = {
    "AZ": ("ALC", "ALH", "Assisted Living Center", "Assisted Living Home"),
    "CA": ("RCFE", "RCFE-CCRC", "RESIDENTIAL CARE ELDERLY"),
    "CO": ("ALR ONLY", "ALR/ACF"),
    "IL": ("ALE",),
    "MN": ("AL", "ALDC"),
    "MO": ("RCF", "RCF*", "ALF", "ALF**"),
    "OR": ("ALF", "AFH", "RCF", "NF"),
    "PA": ("ASSISTED LIVING", "PERSONAL CARE HOMES"),
    "UT": (
        "Nursing Care Facility",
        "Assisted Living Facility - Type I",
        "Assisted Living Facility - Type II",
    ),
    "WA": ("BH", "ALF", "BH/ALF", "AFH"),
}

# DP v2.3 name rule, applied before the license list. Postgres word boundaries.
_NAME_EXCLUDE_SQL = (
    "coalesce(name,'') ~* "
    r"'(\mchild|children|\myouth\M|adolescen|juvenile|behavio|psychiatr|mental health|"
    r"\mICF\M|\mIID\M|intellectual|developmental|group home|hospital|treatment center|"
    r"crisis|substance|detox)' AND coalesce(name,'') !~* 'fountain of youth'"
)
# Outside California, a home-care name stays out, except two residential licenses:
# Arizona Assisted Living Home, and a Washington AFH (wa_facility_type). An
# Assisted Living Center, and every other type, stays out. Name exclusions
# still run first, so a group-home or behavioral name is out on these too.
_HOME_CARE_SQL = (
    "state_code <> 'CA' AND coalesce(name,'') ~* '(home health|home care|homecare)'"
    " AND NOT ("
    "(state_code = 'AZ' AND btrim(license_type) = 'Assisted Living Home')"
    " OR (state_code = 'WA' AND upper(btrim(coalesce(wa_facility_type,''))) = 'AFH')"
    ")"
)
_NURSING_SQL = (
    "facility_type = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN "
    "('NF','Nursing Care Facility')"
)


def license_type_allowed(
    state_code: str,
    license_type: str | None = None,
    allowlist: dict[str, tuple[str, ...]] | None = None,
) -> bool:
    """True when this license type is on the list passed in.

    The production list is filled. An explicit empty list still lets every
    type through, which is how the fake-list test checks the hook. The
    publish decision uses listing_bucket, not this name list alone.
    """
    lists = LICENSE_TYPE_ALLOWLIST if allowlist is None else allowlist
    allowed = lists.get((state_code or "").upper())
    if not allowed:
        return True
    return (license_type or "").strip() in allowed


_NAME_EXCLUDE_RE = re.compile(
    r"(\bchild|\badolescen|\bjuvenile|\bbehavio|\bpsychiatr|mental health|"
    r"\bintellectual|\bdevelopmental|group home|\bhospital|treatment center|"
    r"\bcrisis|\bsubstance|\bdetox|\byouth\b|\bicf\b|\biid\b)",
    re.IGNORECASE,
)
_HOME_CARE_RE = re.compile(r"home health|home care|homecare", re.IGNORECASE)


def name_excluded(name: str | None) -> bool:
    """DP v2.3 name rule. Fountain of Youth is not the youth exclusion."""
    text = name or ""
    if re.search(r"fountain of youth", text, re.IGNORECASE):
        text = re.sub(r"fountain of youth", " ", text, flags=re.IGNORECASE)
    return _NAME_EXCLUDE_RE.search(text) is not None


def listing_bucket(
    *,
    state_code: str,
    name: str | None = None,
    license_type: str | None = None,
    facility_type: str | None = None,
    or_facility_type: str | None = None,
    wa_facility_type: str | None = None,
    mo_level_of_care: str | None = None,
    facility_id: str | None = None,
) -> str:
    """elder, nursing, or out. Same order as the dry-run bucket SQL."""
    if facility_id and facility_id.lower() in {item.lower() for item in MN_ELDER_EXCEPTION_IDS}:
        return "elder"
    if name_excluded(name):
        return "out"
    state = (state_code or "").upper()
    license = (license_type or "").strip()
    wa = (wa_facility_type or "").strip().upper()
    # Home-care names outside California stay out, except an Arizona Assisted
    # Living Home and a Washington AFH. The name exclusion above still wins.
    if state != "CA" and _HOME_CARE_RE.search(name or ""):
        if not ((state == "AZ" and license == "Assisted Living Home") or (state == "WA" and wa == "AFH")):
            return "out"
    if (facility_type or "").strip() == "Nursing Home" or license in ("NF", "Nursing Care Facility"):
        return "nursing"
    or_type = (or_facility_type or "").strip().upper()
    if state == "OR" and license in ("AFH", "RCF") and or_type not in ("AFH", "RCF"):
        return "out"
    if state == "CO" and license == "ALR/BISL":
        return "out"
    level = (mo_level_of_care or "").strip()
    elder = False
    if state == "CA" and (license.upper() == "RESIDENTIAL CARE ELDERLY" or license.upper().startswith("RCFE")):
        elder = True
    elif state == "CO" and license in ("ALR ONLY", "ALR/ACF"):
        elder = True
    elif state == "MN" and license in ("AL", "ALDC"):
        elder = True
    elif state == "IL" and license == "ALE":
        elder = True
    elif state == "MO" and (
        level in ("RCF", "RCF*", "ALF", "ALF**") or license in ("RCF", "RCF*", "ALF", "ALF**")
    ):
        elder = True
    elif state == "OR" and (license == "ALF" or (license in ("AFH", "RCF") and or_type in ("AFH", "RCF"))):
        elder = True
    elif state == "PA" and (license.upper().startswith("ASSISTED LIVING") or license == "PERSONAL CARE HOMES"):
        elder = True
    elif state == "UT" and license in (
        "Assisted Living Facility - Type I",
        "Assisted Living Facility - Type II",
    ):
        elder = True
    elif state == "WA" and (license in ("BH", "ALF", "BH/ALF") or wa in ("ALF", "BH", "AFH")):
        elder = True
    elif state == "AZ" and (
        license.upper() in ("ALC", "ALH") or license in ("Assisted Living Center", "Assisted Living Home")
    ):
        elder = True
    return "elder" if elder else "out"


def _mn_id_sql() -> str:
    quoted = ", ".join("'" + item.replace("'", "") + "'" for item in sorted(MN_ELDER_EXCEPTION_IDS))
    return quoted


def new_home_rule_sql() -> str:
    """SQL AND-fragment. Live rows skip the new type and value rules.

    The ILIKE wildcards are written as ``RCFE%%`` and ``ASSISTED LIVING%%``.
    psycopg treats a single ``%`` as a placeholder. This fragment is only
    executed with parameters: the publishable UPDATE, its dry-run preview,
    and the change-count query all pass ``state_code`` as ``%s``. ``%%`` is
    the literal percent that client sends to Postgres, so the rule is still
    ``ILIKE 'RCFE%'`` and ``ILIKE 'ASSISTED LIVING%'``.

    A no-parameter execute would leave the doubled percent in the query.
    There is no such caller, so the fragment is not switched per caller.
    The patterns stay in the SQL text instead of becoming bound parameters,
    which would rewrite the statement the gate is compared against.

    File audit: these two patterns are the only literal percent signs in
    SQL that this file executes with parameters. ``%s`` placeholders stay.
    """
    value_months = """CASE state_code
      WHEN 'CA' THEN 36 WHEN 'TX' THEN 48 WHEN 'OR' THEN 36 WHEN 'MN' THEN 48
      WHEN 'WA' THEN 48 WHEN 'UT' THEN 36 WHEN 'IL' THEN 36 WHEN 'PA' THEN 36
      WHEN 'AZ' THEN 36 WHEN 'MO' THEN 36 WHEN 'CO' THEN 36 ELSE 36 END"""
    # %% is a literal % for psycopg. Postgres still sees ILIKE 'RCFE%'.
    elder = """(
      (state_code = 'CA' AND (btrim(license_type) ILIKE 'RCFE%%' OR btrim(license_type) ILIKE 'RESIDENTIAL CARE ELDERLY'))
      OR (state_code = 'CO' AND btrim(license_type) IN ('ALR ONLY','ALR/ACF'))
      OR (state_code = 'IL' AND btrim(license_type) = 'ALE')
      OR (state_code = 'MN' AND btrim(license_type) IN ('AL','ALDC'))
      OR (state_code = 'MO' AND btrim(coalesce(mo_level_of_care, license_type, '')) IN ('RCF','RCF*','ALF','ALF**'))
      OR (state_code = 'OR' AND btrim(license_type) = 'ALF')
      OR (state_code = 'OR' AND btrim(license_type) IN ('AFH','RCF') AND upper(btrim(coalesce(or_facility_type,''))) IN ('AFH','RCF'))
      OR (state_code = 'PA' AND btrim(license_type) ILIKE 'ASSISTED LIVING%%')
      OR (state_code = 'PA' AND btrim(license_type) = 'PERSONAL CARE HOMES')
      OR (state_code = 'UT' AND btrim(license_type) IN ('Assisted Living Facility - Type I','Assisted Living Facility - Type II'))
      OR (state_code = 'WA' AND (btrim(license_type) IN ('BH','ALF','BH/ALF') OR upper(btrim(coalesce(wa_facility_type,''))) IN ('ALF','BH','AFH')))
      OR (state_code = 'AZ' AND (upper(btrim(license_type)) IN ('ALC','ALH') OR btrim(license_type) IN ('Assisted Living Center','Assisted Living Home')))
    )"""
    return f"""AND (
      publishable = true
      OR (
        (
          id IN ({_mn_id_sql()})
          OR (
            NOT ({_NAME_EXCLUDE_SQL})
            AND NOT ({_HOME_CARE_SQL})
            AND (
              ({_NURSING_SQL})
              OR (
                NOT (state_code = 'OR' AND btrim(license_type) IN ('AFH','RCF') AND upper(btrim(coalesce(or_facility_type,''))) NOT IN ('AFH','RCF'))
                AND NOT (state_code = 'CO' AND btrim(license_type) = 'ALR/BISL')
                AND {elder}
              )
            )
          )
        )
        AND EXISTS (
          SELECT 1 FROM inspections i
          WHERE i.facility_id = facilities.id
            AND i.inspection_date >= (CURRENT_DATE - make_interval(months => ({value_months})))
            AND (
              inspection_has_real_narrative(i.id)
              OR EXISTS (SELECT 1 FROM deficiencies d WHERE d.inspection_id = i.id)
            )
        )
        AND nullif(btrim(coalesce(phone_override, phone, '')), '') IS NOT NULL
        AND nullif(btrim(coalesce(street, '')), '') IS NOT NULL
        AND latitude IS NOT NULL
        AND longitude IS NOT NULL
      )
    )"""


def license_type_sql(
    allowlist: dict[str, tuple[str, ...]] | None = None,
) -> str:
    """SQL fragment for the publishable predicate. Empty string means no filter."""
    lists = LICENSE_TYPE_ALLOWLIST if allowlist is None else allowlist
    clauses: list[str] = []
    states: list[str] = []
    for state, types in lists.items():
        if not types:
            continue
        code = state.upper().replace("'", "")
        states.append(code)
        quoted = ", ".join("'" + t.replace("'", "''") + "'" for t in types)
        clauses.append(f"(state_code = '{code}' AND btrim(license_type) IN ({quoted}))")
    if not clauses:
        return ""
    listed = ", ".join(f"'{code}'" for code in states)
    return "AND (state_code NOT IN (" + listed + ") OR " + " OR ".join(clauses) + ")"


def value_rule_passes(
    *,
    phone: str | None = None,
    phone_override: str | None = None,
    street: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    fresh_visit: bool = False,
    report_or_deficiency: bool = False,
) -> bool:
    """Phone, street, lat/lng, a fresh visit, and report text or a deficiency.

    Same pieces as the SQL in new_home_rule_sql. A memory-care label is not
    one of the pieces.
    """
    phone_ok = (phone_override or phone or "").strip() != ""
    street_ok = (street or "").strip() != ""
    located = latitude is not None and longitude is not None
    return phone_ok and street_ok and located and fresh_visit and report_or_deficiency


def publishable_from_signals(
    *,
    state_code: str,
    license_status: str | None,
    serves_memory_care: bool,
    publishable: bool,
    mc_review_status: str | None,
    fresh: bool,
    license_status_detail: str | None = None,
    license_type: str | None = None,
    license_type_allowlist: dict[str, tuple[str, ...]] | None = None,
    name: str | None = None,
    facility_type: str | None = None,
    or_facility_type: str | None = None,
    wa_facility_type: str | None = None,
    mo_level_of_care: str | None = None,
    facility_id: str | None = None,
    passes_value: bool = False,
    inspection_count: int | None = None,
) -> bool:
    """Mirror of the publishable UPDATE.

    A home that is already publishable keeps the previous checks only.
    A newly added home must be on the license list and pass the value
    rule, including a memory-care home. Texas stays as it is. A CLOSED
    row that names a successor keeps its flag.
    """
    if (state_code or "").upper() == "TX":
        return publishable
    if hold_closed_successor(license_status, license_status_detail):
        return publishable
    licensed = license_status in ("LICENSED", "ON PROBATION")
    kept = (state_code == "WA" and publishable) or (state_code == "AZ" and publishable)
    review_ok = mc_review_status != "reviewed_reject"
    # A live home with no inspection row is not dropped for freshness.
    # One inspection, even an old one, gets no hold. A home that is not
    # live yet is not published by this.
    never_inspected = publishable and inspection_count is not None and not has_any_inspection(inspection_count)
    if not (licensed and (True or kept) and review_ok and (fresh or never_inspected)):
        return False
    if publishable:
        return True
    if license_type_allowlist is not None:
        type_ok = license_type_allowed(state_code, license_type, license_type_allowlist)
    else:
        type_ok = listing_bucket(
            state_code=state_code,
            name=name,
            license_type=license_type,
            facility_type=facility_type,
            or_facility_type=or_facility_type,
            wa_facility_type=wa_facility_type,
            mo_level_of_care=mo_level_of_care,
            facility_id=facility_id,
        ) != "out"
    if not type_ok:
        return False
    return bool(passes_value)


def _freshness_with_never_inspected_hold(freshness_clause: str) -> str:
    """A currently published home with zero inspection rows keeps its flag.

    Freshness still drops a home that has any inspection, including one
    older than the window. A home that is not publishable yet does not
    become publishable from an empty inspection table.
    """
    inner = freshness_clause.strip()
    if not inner:
        return ""
    if inner.startswith("AND"):
        inner = inner[3:].strip()
    return f"""
          AND (
            {inner}
            OR (
              publishable = true
              AND NOT {ANY_INSPECTION_EXISTS_SQL}
            )
          )"""


def recompute_serves_memory_care(
    conn: psycopg.Connection,
    state_code: str,
    dry_run: bool = False,
) -> int:
    """
    Recompute serves_memory_care using the unified Option C tier-1 signal model.

    Core signals (all states except WA name keywords):
      - mc_signal_explicit_name: name keywords ("memory care", "Alzheimer", "dementia")
        WA excludes this. A name alone is never memory-care evidence (South Hill
        Village 2480 is "… & Memory Care" with no DSHS dementia flag).
      - memory_care_disclosure_filed: government regulatory confirmation filed
      - mc_signal_chain_curated: hand-verified chain match (APFM, SH, Benchmark, etc.)
      - mc_signal_apfm_listed AND mc_signal_caring_listed: both major directories agree
      - mc_review_status = 'reviewed_publish': manually adjudicated by admin

    Additional state-specific Tier-1 signals (override for each state):
      - WA assisted living: wa_memory_care_certified, wa_dementia_care_contract,
            wa_earc_sdc_contracted, or mc_program_confirmed with
            mc_program_source_url (the operator's page for that address).
            wa_dementia_specialty is raw DSHS staff-training data (RCW 70.128.230).
            It is not a signal. An adult family home qualifies only from that
            operator page.
      - OR: mce_endorsed — ORS 443.886 Memory Care Endorsement (set by or_signal_mce.py)
            unendorsed_mc_violation — ORS 443.886(6) "memory care name without endorsement"
            bucket; surfaces these facilities as an editorial signal even without MCE.
      - MN: mn_dementia_care_licensed — MDH ALDC license
      - TX: tx_alzheimer_certified — HHSC Alzheimer Certification
    """
    sql = f"""
        UPDATE facilities
        SET serves_memory_care = {SERVES_MEMORY_CARE_EXPR}
        WHERE state_code = %s
    """

    if dry_run:
        print("  Step 1: Would recompute serves_memory_care from unified Option C + state-specific Tier-1 signals")
        return 0

    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        return cur.rowcount


# Freshness gate per state (months). CA has no freshness gate — CDSS is comprehensive.
# UT: 36 months — public portal only exposes last 36 months; also matches the coverage
#     window (records only go back to October 2023). Facilities with no inspections in
#     this window are not yet inspectable via public data and should not be published.
_FRESHNESS_MONTHS: dict[str, int | None] = {
    "CA": None,
    "TX": 48,
    "OR": 36,
    "MN": 48,
    "WA": 48,
    "UT": 36,
    # IL: FOIA visits in the current workbook run Nov 2022 – May 2026. The gate
    # stays 36 months. A home with no visit in that window is stale.
    "IL": 36,
    # PA: DHS HSD bulk export carries the memory-care designation directly.
    "PA": 36,
    # AZ: ADHS re-licenses facilities annually; 36 months matches OR/UT freshness window.
    # Facilities without inspections in 36 months are not yet indexed in AZ Care Check
    # and should not be published until the PDF pipeline (Phase 3) populates their records.
    "AZ": 36,
    # MO: DHSS FOIA data covers 2018–2026; use 36 months to ensure active facilities
    # have recent inspection data before publishing.
    "MO": 36,
    # CO: the HFQ workbook is a point-in-time file and CMS surveys are current.
    # 36 months matches the other states whose public record is not a live portal.
    "CO": 36,
}


def sync_colorado_care_category(conn: psycopg.Connection, dry_run: bool = False) -> int:
    """Keep assisted living and nursing homes in separate peer categories.

    A memory-care signal changes the category. It does not turn a nursing
    home into an assisted living residence, and it does not publish the row.
    """
    sql = """
        UPDATE facilities
        SET care_category = CASE
              WHEN co_care_setting = 'NH' AND serves_memory_care THEN 'snf_dementia_scu'
              WHEN co_care_setting = 'NH' THEN 'snf_general'
              WHEN serves_memory_care THEN 'alf_memory_care'
              ELSE 'alf_general'
            END
        WHERE state_code = 'CO'
          AND co_care_setting IN ('ALR', 'NH')
    """
    if dry_run:
        print("  Step 1b: Would set Colorado care categories from the care setting and memory-care signal")
        return 0
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.rowcount


def sync_california_care_category(conn: psycopg.Connection, dry_run: bool = False) -> int:
    """Keep the California RCFE category in step with the memory-care label.

    The profile header and peer groups read care_category, so it follows
    serves_memory_care both ways (MEMORY.md 2026-12-15). CCRC rows keep
    their own category.
    """
    sql = """
        UPDATE facilities
        SET care_category = CASE WHEN serves_memory_care THEN 'rcfe_memory_care' ELSE 'rcfe_general' END
        WHERE state_code = 'CA'
          AND care_category IN ('rcfe_memory_care', 'rcfe_general')
          AND care_category IS DISTINCT FROM
              CASE WHEN serves_memory_care THEN 'rcfe_memory_care' ELSE 'rcfe_general' END
    """
    if dry_run:
        print("  Step 1b: Would set California RCFE categories from the memory-care label")
        return 0
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.rowcount


def count_memory_care_changes(conn: psycopg.Connection, state_code: str) -> int:
    """Rows whose serves_memory_care value would change. Does not write.

    Same expression and same WHERE as the step-1 UPDATE. Call this before
    that UPDATE. A dry-run uses it too, because the UPDATE row count is 0
    when nothing is written.
    """
    sql = f"""
        SELECT COUNT(*)
        FROM facilities
        WHERE state_code = %s
          AND serves_memory_care IS DISTINCT FROM ({SERVES_MEMORY_CARE_EXPR})
    """
    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        row = cur.fetchone()
    return int(row[0]) if row else 0


def count_publishable_transitions(
    conn: psycopg.Connection,
    state_code: str,
    predicate: str,
) -> tuple[int, int]:
    """Rows the publishable UPDATE would flip, as (to_true, to_false).

    Same predicate and same successor exclusion as the UPDATE. Does not write.
    """
    sql = f"""
        SELECT
            COUNT(*) FILTER (
                WHERE publishable IS NOT TRUE AND publishable_next IS TRUE
            ),
            COUNT(*) FILTER (
                WHERE publishable IS TRUE AND publishable_next IS NOT TRUE
            )
        FROM (
            SELECT publishable, {predicate} AS publishable_next
            FROM facilities
            WHERE state_code = %s
              AND NOT ({CLOSED_SUCCESSOR_HOLD_SQL})
        ) AS publishable_preview
    """
    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        row = cur.fetchone()
    if not row:
        return (0, 0)
    return (int(row[0]), int(row[1]))


def recompute_publishable(
    conn: psycopg.Connection,
    state_code: str,
    dry_run: bool = False,
) -> tuple[int, int, int]:
    """
    Recompute publishable from serves_memory_care + license status + review status.

    Returns (rows updated, rows flipping to publishable, rows flipping off).
    The two flip counts are counted before the write, including on a dry-run,
    where rows updated is 0.

    For non-CA states a freshness override is applied: at least one inspection must
    exist within _FRESHNESS_MONTHS months. This ensures we don't surface stale or
    data-shallow facilities while the CA-style signal model promotes them.
    """
    freshness_months = _FRESHNESS_MONTHS.get(state_code.upper())

    if state_code.upper() == "WA":
        # Adult family homes have no inspection rows until this pipeline reads
        # DSHS. The records check replaces the 48-month inspection gate for them.
        # An unapproved Tier 1 flag keeps the home unpublished.
        freshness_clause = f"""
          AND (
            (
              COALESCE(wa_facility_type, '') <> 'AFH'
              AND EXISTS (
                SELECT 1 FROM inspections i
                WHERE i.facility_id = facilities.id
                  AND i.inspection_date >= (CURRENT_DATE - INTERVAL '{freshness_months} months')
              )
            )
            OR (
              wa_facility_type = 'AFH'
              AND state_records_checked_at IS NOT NULL
              AND NOT EXISTS (
                SELECT 1 FROM facility_compliance_flags c
                WHERE c.facility_id = facilities.id
                  AND c.tier = 1
                  AND c.review_status IS DISTINCT FROM 'approved'
              )
            )
          )"""
    elif freshness_months is not None:
        freshness_clause = f"""
          AND EXISTS (
            SELECT 1 FROM inspections i
            WHERE i.facility_id = facilities.id
              AND i.inspection_date >= (CURRENT_DATE - INTERVAL '{freshness_months} months')
          )"""
    else:
        freshness_clause = ""
    freshness_clause = _freshness_with_never_inspected_hold(freshness_clause)

    # Geocode gate removed for OR: the CSV has addresses but not lat/lng.
    # Geocoding runs as a separate pass; we publish state-endorsed facilities
    # on the state's signal, not our own derived coordinates.
    geocode_clause = ""

    # Memory care is not required. The signal expression stays in this file
    # as a label. WA and AZ keep the already-published hold in this clause.
    memory_clause = f"""(
            true
            -- WA: keep a home that is already listed after DSHS shows no
            -- dementia flag. The page must not call it memory care. New
            -- inserts start publishable=false, so name-only campuses stay out.
            OR (state_code = 'WA' AND publishable = true)
            -- AZ: clearing Directed Care does not unpublish. Publishing is
            -- Blake's call. A CLOSED row still fails this check. A CLOSED
            -- row that names a successor is held by the CASE around it.
            OR (state_code = 'AZ' AND publishable = true)
          )"""
    type_clause = new_home_rule_sql()
    # A CLOSED row that names a successor keeps publishable. The CASE makes
    # the dry-run preview agree. The WHERE keeps the UPDATE from writing it.
    predicate = f"""(
          CASE
            WHEN state_code = 'TX' THEN publishable
            WHEN {CLOSED_SUCCESSOR_HOLD_SQL} THEN publishable
            ELSE (
          -- A probationary license is still a license: the page shows the
          -- status. CLOSED / REVOKED / PENDING never publish.
          license_status IN ('LICENSED', 'ON PROBATION')
          AND {memory_clause}
          AND (mc_review_status IS NULL OR mc_review_status <> 'reviewed_reject')
          {type_clause}
          {freshness_clause}{geocode_clause}
            )
          END
        )"""
    sql = f"""
        UPDATE facilities
        SET publishable = {predicate}
        WHERE state_code = %s
          AND NOT ({CLOSED_SUCCESSOR_HOLD_SQL})
    """
    to_true, to_false = count_publishable_transitions(conn, state_code, predicate)

    if dry_run:
        gate = f"+ ≥1 inspection in {freshness_months} months" if freshness_months else "(no freshness gate)"
        print(f"  Step 2: Would recompute publishable from serves_memory_care + license + review_status {gate}")
        _log_closed_successor_holds(conn, state_code)
        _print_publishable_changes(conn, state_code, predicate)
        _log_az_directed_care_kept(conn, state_code, freshness_clause)
        return 0, to_true, to_false

    _log_closed_successor_holds(conn, state_code)
    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        changed = cur.rowcount
    _log_az_directed_care_kept(conn, state_code, freshness_clause)
    return changed, to_true, to_false


def _log_closed_successor_holds(conn: psycopg.Connection, state_code: str) -> int:
    """CLOSED rows with a successor note. publishable is not changed here."""
    report = f"""
        SELECT id, name, license_number, publishable
        FROM facilities
        WHERE state_code = %s
          AND {CLOSED_SUCCESSOR_HOLD_SQL}
        ORDER BY name
    """
    with conn.cursor() as cur:
        cur.execute(report, (state_code,))
        rows = cur.fetchall()
    print(f"  CLOSED successor note: {len(rows)} row(s) left at their current publishable")
    for row in rows:
        print(
            f"    {row[0]} | {row[1]} | license={row[2]} | publishable={row[3]} | publishable left as-is"
        )
    return len(rows)


def _print_publishable_changes(
    conn: psycopg.Connection,
    state_code: str,
    predicate: str,
) -> None:
    """List rows whose publishable flag would change. Does not write."""
    preview = f"""
        SELECT id, name, license_number, publishable, {predicate} AS publishable_next
        FROM facilities
        WHERE state_code = %s
          AND publishable IS DISTINCT FROM {predicate}
        ORDER BY name
    """
    with conn.cursor() as cur:
        cur.execute(preview, (state_code,))
        rows = cur.fetchall()
    print(f"  Step 2 dry-run: {len(rows)} row(s) would change publishable")
    for row in rows:
        print(f"    {row[0]} | {row[1]} | license={row[2]} | {row[3]} -> {row[4]}")


def _log_az_directed_care_kept(
    conn: psycopg.Connection,
    state_code: str,
    freshness_clause: str,
) -> None:
    """Arizona rows that lost the memory-care signal and stay published.

    The log is the report. publishable is not changed here.
    """
    if state_code.upper() != "AZ":
        return
    report = f"""
        SELECT id, name, license_number, az_license_level
        FROM facilities
        WHERE state_code = 'AZ'
          AND publishable = true
          AND NOT ({SERVES_MEMORY_CARE_EXPR})
          AND license_status IN ('LICENSED', 'ON PROBATION')
          AND mc_review_status <> 'reviewed_reject'
          {freshness_clause}
        ORDER BY name
    """
    with conn.cursor() as cur:
        cur.execute(report)
        rows = cur.fetchall()
    print(f"  AZ directed-care loss: {len(rows)} published row(s) stay published")
    for row in rows:
        print(
            f"    {row[0]} | {row[1]} | license={row[2]} | level={row[3]} | publishable unchanged"
        )


def mark_chain_only_for_review(
    conn: psycopg.Connection, 
    state_code: str, 
    dry_run: bool = False
) -> int:
    """
    Mark chain-only matches as needing review (only if not already adjudicated).
    Returns count of rows updated.
    """
    sql = """
        UPDATE facilities
        SET mc_review_status = 'needs_review'
        WHERE state_code = %s
          AND license_status = 'LICENSED'
          AND mc_signal_chain_name = true
          AND NOT mc_signal_explicit_name
          AND NOT memory_care_disclosure_filed
          AND NOT mc_signal_chain_curated
          AND NOT (mc_signal_apfm_listed AND mc_signal_caring_listed)
          AND mc_review_status NOT IN ('reviewed_publish','reviewed_reject')
    """
    
    if dry_run:
        print("  Step 3a: Would mark chain-only matches as needs_review (preserving manual decisions)")
        return 0
    
    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        return cur.rowcount


def mark_single_directory_for_review(
    conn: psycopg.Connection,
    state_code: str,
    dry_run: bool = False,
) -> int:
    """
    Queue LICENSED facilities whose only corroboration is a single directory listing.
    Option C requires APFM ∩ Caring for auto tier-1; XOR directories need human review.
    """
    sql = """
        UPDATE facilities
        SET mc_review_status = 'needs_review'
        WHERE state_code = %s
          AND license_status = 'LICENSED'
          AND (mc_signal_apfm_listed OR mc_signal_caring_listed)
          AND NOT (mc_signal_apfm_listed AND mc_signal_caring_listed)
          AND NOT mc_signal_explicit_name
          AND NOT memory_care_disclosure_filed
          AND NOT mc_signal_chain_curated
          AND NOT mc_signal_deficiency_keyword
          AND NOT (state_code = 'IL' AND COALESCE(il_mc_name_match, false))
          AND NOT (state_code = 'IL' AND COALESCE(il_dementia_program_flag, false))
          AND NOT (state_code = 'MO' AND COALESCE(mo_alzheimer_scu, false))
          AND NOT (state_code = 'MO' AND mo_level_of_care = 'ALF**')
          AND mc_review_status NOT IN ('reviewed_publish','reviewed_reject')
    """

    if dry_run:
        print("  Step 3b: Would mark single-directory-only rows as needs_review")
        return 0

    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        return cur.rowcount


# Legacy constants — kept for reference; freshness logic now lives in _FRESHNESS_MONTHS
TX_PUBLISH_GATE_MONTHS = 48
OR_PUBLISH_GATE_MONTHS = 36
MN_PUBLISH_GATE_MONTHS = 48
WA_PUBLISH_GATE_MONTHS = 48


def recompute_has_inspection_text(
    conn: psycopg.Connection,
    state_code: str,
    dry_run: bool = False,
) -> int:
    """
    Set facilities.has_inspection_text based on whether any inspection in the
    freshness window has real parsed narrative text (not a WA placeholder).

    Uses the same SQL helper (inspection_has_real_narrative) that the audit
    script uses, keeping definitions in sync. Does NOT change publishable.

    Returns count of rows updated.
    """
    freshness_months = _FRESHNESS_MONTHS.get(state_code.upper())
    if freshness_months is not None:
        freshness_clause = f"AND i.inspection_date >= (CURRENT_DATE - INTERVAL '{freshness_months} months')"
    else:
        freshness_clause = ""

    sql = f"""
        UPDATE facilities
        SET has_inspection_text = EXISTS (
            SELECT 1
            FROM inspections i
            WHERE i.facility_id = facilities.id
              {freshness_clause}
              AND inspection_has_real_narrative(i.id)
        )
        WHERE state_code = %s
    """

    if dry_run:
        print(f"  Step 5: Would recompute has_inspection_text for {state_code} facilities")
        return 0

    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        return cur.rowcount


def promote_queue_with_tier1_signals(
    conn: psycopg.Connection,
    state_code: str,
    dry_run: bool = False,
) -> int:
    """
    Demote `needs_review` -> `auto_published` when a facility has acquired a
    Tier 1 signal (explicit name, disclosure, or chain_curated). This handles
    the case where a backfill or earlier ingest stamped `needs_review` and a
    later strong signal arrived.
    """
    sql = """
        UPDATE facilities
        SET mc_review_status = 'auto_published'
        WHERE state_code = %s
          AND license_status = 'LICENSED'
          AND mc_review_status = 'needs_review'
          AND (
                mc_signal_explicit_name
             OR memory_care_disclosure_filed
             OR mc_signal_chain_curated
             OR (mc_signal_apfm_listed AND mc_signal_caring_listed)
          )
    """

    if dry_run:
        print("  Step 4: Would promote needs_review facilities that now have Option C Tier-1 signal")
        return 0

    with conn.cursor() as cur:
        cur.execute(sql, (state_code,))
        return cur.rowcount


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


class StateSummary(NamedTuple):
    to_true: int
    to_false: int
    mc_rows: int


def supported_state_codes() -> tuple[str, ...]:
    """States this script has a freshness gate for, in source order.

    That order is the ``--all-states`` loop. It does not change when the
    process is repeated.
    """
    return tuple(_FRESHNESS_MONTHS)


def states_skipped_by_all_states() -> tuple[str, ...]:
    """Texas is left out of a blanket run.

    ``--state TX`` still runs. The publishable update keeps the current
    Texas flag (``WHEN state_code = 'TX' THEN publishable``). A no-flag
    run stays California only.
    """
    return tuple(code for code in supported_state_codes() if code == "TX")


def states_to_run(args: argparse.Namespace) -> tuple[str, ...]:
    """One state, or every supported state except Texas.

    ``--state`` is passed through unchanged, including the CA default.
    """
    if args.all_states:
        skipped = set(states_skipped_by_all_states())
        return tuple(code for code in supported_state_codes() if code not in skipped)
    return (args.state,)


def conflicting_state_flags(argv: list[str], all_states: bool) -> bool:
    """True when the command line passes both ``--all-states`` and ``--state``."""
    if not all_states:
        return False
    return any(arg == "--state" or arg.startswith("--state=") for arg in argv)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Recompute serves_memory_care and publishable flags from tiered signal model. "
            "Run after ingest + mc_disclosure_ingest, before summarize_inspections."
        )
    )
    parser.add_argument(
        "--state",
        default=DEFAULT_STATE_CODE,
        help=f"State code to recompute (default: {DEFAULT_STATE_CODE})",
    )
    parser.add_argument(
        "--all-states",
        action="store_true",
        help=(
            "Recompute every supported state except TX, in freshness-gate order. "
            "TX is skipped. Each state commits or rolls back on its own. "
            "Works with --dry-run. Do not combine with --state."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be updated; do not write to DB.",
    )
    return parser


def format_summary(state: str, summary: StateSummary) -> str:
    """One line: state, publishable flips on, publishable flips off, MC rows."""
    return (
        f"Summary {state}: publishable_to_true={summary.to_true} "
        f"publishable_to_false={summary.to_false} mc_rows={summary.mc_rows}"
    )


class StateRunFailed(Exception):
    """A state raised. Later states must not run."""

    def __init__(self, state: str, finished: tuple[str, ...]) -> None:
        self.state = state
        self.finished = finished
        super().__init__(state)


def accumulate_state_runs(
    states: tuple[str, ...],
    run_one: Callable[[str], StateSummary],
) -> StateSummary:
    """Call run_one for each state. Stop at the first exception.

    Successful states stay in the totals. The exception is re-raised as
    StateRunFailed so the caller can roll back that state and exit non-zero.
    """
    totals = StateSummary(0, 0, 0)
    finished: list[str] = []
    for state_code in states:
        try:
            summary = run_one(state_code)
        except Exception as exc:
            raise StateRunFailed(state_code, tuple(finished)) from exc
        totals = StateSummary(
            totals.to_true + summary.to_true,
            totals.to_false + summary.to_false,
            totals.mc_rows + summary.mc_rows,
        )
        finished.append(state_code)
    return totals


def run_one_state(
    conn: psycopg.Connection,
    state_code: str,
    dry_run: bool,
) -> StateSummary:
    """The per-state path. Commits, or rolls back a dry-run, before returning.

    A caller that loops states gets a separate transaction for each one.
    """
    print(f"Recomputing publishable flags for state: {state_code}")

    before = get_before_counts(conn, state_code)
    print("\nBefore counts (LICENSED facilities only):")
    print(f"  serves_memory_care = true:  {before['serves_mc_before']:>4}")
    print(f"  publishable = true:         {before['publishable_before']:>4}")
    print(f"  mc_review_status = needs_review: {before['needs_review_before']:>4}")

    if dry_run:
        print("\n--- Dry-run mode ---")

    # Count memory-care flips before step 1 writes the new flag.
    mc_rows = count_memory_care_changes(conn, state_code)

    # Unified path for all states (Option C tier model + state-specific freshness gate).
    # Step 4 (promote) runs BEFORE step 3 (queue chain-only) so promotions
    # don't get re-queued in the same run.
    step1_updated = recompute_serves_memory_care(conn, state_code, dry_run)
    if state_code.upper() == "CO":
        sync_colorado_care_category(conn, dry_run)
    if state_code.upper() == "CA":
        sync_california_care_category(conn, dry_run)
    step2_updated, to_true, to_false = recompute_publishable(conn, state_code, dry_run)
    step4_updated = promote_queue_with_tier1_signals(conn, state_code, dry_run)
    step3a_updated = mark_chain_only_for_review(conn, state_code, dry_run)
    step3b_updated = mark_single_directory_for_review(conn, state_code, dry_run)
    step5_updated = recompute_has_inspection_text(conn, state_code, dry_run)

    if not dry_run:
        # Count before commit. This transaction already sees its own writes.
        # Commit stays last so a failed count rolls this state back.
        after = get_after_counts(conn, state_code)
        print("\nAfter counts (LICENSED facilities only):")
        print(f"  serves_memory_care = true:  {after['serves_mc_after']:>4} (Δ{after['serves_mc_after'] - before['serves_mc_before']:+})")
        print(f"  publishable = true:         {after['publishable_after']:>4} (Δ{after['publishable_after'] - before['publishable_before']:+})")
        print(f"  mc_review_status = needs_review: {after['needs_review_after']:>4} (Δ{after['needs_review_after'] - before['needs_review_before']:+})")

        total_rows_touched = (
            step1_updated
            + step2_updated
            + step3a_updated
            + step3b_updated
            + step4_updated
            + step5_updated
        )
        print(
            f"\nTotal database rows touched: {total_rows_touched} "
            f"(step4 promote: {step4_updated}, step3a chain-only: {step3a_updated}, "
            f"step3b single-dir: {step3b_updated}, step5 has_inspection_text: {step5_updated})"
        )
        conn.commit()
        refresh_state_hub_citation_rates(conn)
    else:
        # End this state's read transaction. The next state starts its own.
        conn.rollback()

    return StateSummary(to_true=to_true, to_false=to_false, mc_rows=mc_rows)


def refresh_state_hub_citation_rates(conn: psycopg.Connection) -> None:
    """Refresh the statewide citation rate city hubs read (migration 0098).

    Runs after this state's commit, so a failure here never rolls back the
    recompute. It still raises: a stale rate should fail the run, not hide.
    """
    with conn.cursor() as cur:
        cur.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY public.state_hub_citation_rates")
    conn.commit()
    print("  Refreshed state_hub_citation_rates")


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    cli = sys.argv[1:] if argv is None else argv
    if conflicting_state_flags(cli, args.all_states):
        parser.error("--all-states and --state cannot be used together")

    load_env()

    if not args.dry_run and not os.environ.get("DATABASE_URL"):
        print(
            "DATABASE_URL is not set. Add your Supabase Postgres URI to .env.local.",
            file=sys.stderr,
        )
        sys.exit(1)

    states = states_to_run(args)
    if args.all_states:
        for skipped in states_skipped_by_all_states():
            print(
                f"Skipping {skipped}. --all-states does not recompute Texas. "
                "Run --state TX to do that state alone."
            )
    print(
        "Summary columns: publishable_to_true = rows flipping to publishable, "
        "publishable_to_false = rows flipping off, "
        "mc_rows = rows whose serves_memory_care flag changes."
    )

    dsn = os.environ.get("DATABASE_URL", "")

    with psycopg.connect(dsn) as conn:
        def run_one(state_code: str) -> StateSummary:
            summary = run_one_state(conn, state_code, args.dry_run)
            print(format_summary(state_code, summary))
            return summary

        try:
            totals = accumulate_state_runs(states, run_one)
        except StateRunFailed as failure:
            cause = failure.__cause__
            try:
                conn.rollback()
            except Exception as rollback_exc:
                print(
                    f"ERROR: rollback failed for {failure.state}: {rollback_exc}",
                    file=sys.stderr,
                )
            cause_name = type(cause).__name__ if cause else "Exception"
            cause_text = str(cause) if cause else ""
            print(
                f"ERROR: stopped on state {failure.state}. "
                "That state's transaction was rolled back. "
                f"{cause_name}: {cause_text}",
                file=sys.stderr,
            )
            if failure.finished and not args.dry_run:
                print(
                    "States already committed: " + ", ".join(failure.finished),
                    file=sys.stderr,
                )
            traceback.print_exc()
            sys.exit(1)
        print(format_summary("TOTAL", totals))
        if args.dry_run:
            print("\nDry-run complete. No changes made to database.")


if __name__ == "__main__":
    main()