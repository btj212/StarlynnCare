#!/usr/bin/env python3
"""The publish gate lists a licensed elder-care or nursing home.

A home that is already published keeps the previous checks. A newly added
home, including a memory-care home, must be on the approved list and pass
the value rule. Closed, rejected, and stale homes still fail. A CLOSED
row that names a successor keeps its flag.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers.mn_elder_exception_ids import MN_ELDER_EXCEPTION_IDS  # noqa: E402
from scrapers.recompute_publishable import (  # noqa: E402
    ANY_INSPECTION_EXISTS_SQL,
    LICENSE_TYPE_ALLOWLIST,
    has_any_inspection,
    license_type_allowed,
    license_type_sql,
    listing_bucket,
    new_home_rule_sql,
    publishable_from_signals,
    value_rule_passes,
)

FAKE = {"CA": ("RESIDENTIAL CARE ELDERLY",)}
SUCCESSOR = (
    "Closed. StarlynnCare row 6d3d6d03-a395-4ad4-bdf0-dc7ff28cb55f"
)


def _gate(**overrides: object) -> bool:
    base = dict(
        state_code="CA",
        license_status="LICENSED",
        serves_memory_care=False,
        publishable=False,
        mc_review_status="auto_published",
        fresh=True,
        license_type="RESIDENTIAL CARE ELDERLY",
        name="Example Home",
        passes_value=True,
    )
    base.update(overrides)
    return publishable_from_signals(**base)  # type: ignore[arg-type]


def test_non_memory_care_licensed_fresh_home_passes() -> None:
    assert _gate() is True
    assert _gate(license_status="ON PROBATION") is True
    # A missing review status is not a rejection. The SQL uses the same rule.
    assert _gate(mc_review_status=None) is True


def test_reject_closed_and_stale_still_fail() -> None:
    assert _gate(mc_review_status="reviewed_reject") is False
    assert _gate(license_status="CLOSED") is False
    assert _gate(license_status="REVOKED") is False
    assert _gate(fresh=False) is False


def test_closed_successor_keeps_the_current_flag() -> None:
    assert _gate(
        state_code="AZ",
        license_status="CLOSED",
        fresh=False,
        publishable=True,
        license_status_detail=SUCCESSOR,
    ) is True
    assert _gate(
        state_code="AZ",
        license_status="CLOSED",
        publishable=False,
        license_status_detail=SUCCESSOR,
    ) is False


def test_texas_keeps_today_and_blocks_newly_eligible() -> None:
    """109 unpublished Texas homes must not go live from this gate."""
    assert _gate(state_code="TX", publishable=False) is False
    assert _gate(state_code="TX", publishable=True, license_status="CLOSED", fresh=False) is True
    source = (ROOT / "scrapers" / "recompute_publishable.py").read_text()
    assert "WHEN state_code = 'TX' THEN publishable" in source


def test_filled_allow_list_keeps_elder_care_and_nursing() -> None:
    assert LICENSE_TYPE_ALLOWLIST != {}
    assert "RCFE" in LICENSE_TYPE_ALLOWLIST["CA"]
    assert "NF" in LICENSE_TYPE_ALLOWLIST["OR"]
    assert "Nursing Care Facility" in LICENSE_TYPE_ALLOWLIST["UT"]
    assert license_type_allowed("CA", "GENERAL ACUTE CARE HOSPITAL") is False
    assert _gate(license_type="PSYCHIATRIC HEALTH FACILITY", name="Example Home") is False


def test_exclude_reasons_mn_exception_or1_and_nursing() -> None:
    assert listing_bucket(state_code="AZ", name="Heritage Lane Behavioral East", license_type="ALH") == "out"
    assert listing_bucket(state_code="WA", name="Lake Whatcom Treatment Center", license_type="ALF") == "out"
    assert listing_bucket(state_code="OR", name="Providence Child Center", license_type="NF") == "out"
    assert listing_bucket(state_code="MN", name="St Elizabeth Hospital", license_type="AL") == "out"
    assert listing_bucket(state_code="MN", name="A Group Home", license_type="AL") == "out"
    moved = next(iter(MN_ELDER_EXCEPTION_IDS))
    assert listing_bucket(
        state_code="MN", name="Adeg Group Home Llc", license_type="AL", facility_id=moved
    ) == "elder"
    assert listing_bucket(state_code="OR", license_type="AFH", or_facility_type="") == "out"
    assert listing_bucket(state_code="OR", license_type="RCF", or_facility_type="RCF") == "elder"
    assert listing_bucket(state_code="OR", license_type="NF", facility_type="Nursing Home", name="Amber Lane") == "nursing"
    assert listing_bucket(state_code="CO", license_type="ALR/BISL", name="Plain Home") == "out"
    assert listing_bucket(state_code="CA", license_type="RCFE", name="A Grand Home Care") == "elder"
    assert _gate(passes_value=False) is False
    assert _gate(serves_memory_care=True, passes_value=False) is False
    assert _gate(publishable=True, license_type="PSYCHIATRIC HEALTH FACILITY", passes_value=False) is True
    sql = new_home_rule_sql()
    assert "inspection_has_real_narrative" in sql
    assert "publishable = true" in sql
    assert moved in sql


def test_six_license_strings_and_ts_parity() -> None:
    """These strings are the live pages that had no comparison group."""
    cases = [
        ("UT", {"license_type": "Assisted Living Facility - Type II"}),
        ("UT", {"license_type": "Assisted Living Facility - Type I"}),
        ("MO", {"mo_level_of_care": "ALF**"}),
        ("PA", {"license_type": "PERSONAL CARE HOMES"}),
        ("WA", {"wa_facility_type": "AFH"}),
        ("IL", {"license_type": "ALE"}),
    ]
    sql = new_home_rule_sql()
    migration = (ROOT / "supabase" / "migrations" / "0089_peer_cohort_by_memory_care.sql").read_text()
    for state, fields in cases:
        assert listing_bucket(state_code=state, name="Plain Home", **fields) == "elder", fields
        needle = next(iter(fields.values()))
        assert needle in sql
        assert migration.count(needle) >= 2
    assert listing_bucket(state_code="IL", name="Youth House", license_type="ALE") == "out"
    assert listing_bucket(state_code="WA", name="A Home Care", wa_facility_type="AFH") == "elder"
    ts = (ROOT / "src" / "lib" / "facility" / "productionAllowList.ts").read_text()
    body = ts.split("LICENSE_TYPE_ALLOWLIST", 1)[1]
    body = body[body.find("{") + 1 : body.find("};")]
    parts = re.split(r"\n  ([A-Z]{2}): ", "\n" + body)
    ts_lists: dict[str, tuple[str, ...]] = {}
    for index in range(1, len(parts), 2):
        ts_lists[parts[index]] = tuple(re.findall(r'"([^"]+)"', parts[index + 1]))
    assert ts_lists == LICENSE_TYPE_ALLOWLIST


def test_home_care_name_is_by_license_type() -> None:
    """A home-care name stays in for two residential licenses, and nowhere else."""
    assert listing_bucket(
        state_code="AZ", name="Advantage Home Care LLC", license_type="Assisted Living Home"
    ) == "elder"
    assert listing_bucket(
        state_code="AZ", name="Advantage Home Care LLC", license_type="Assisted Living Center"
    ) == "out"
    assert listing_bucket(state_code="WA", name="A Home Care", wa_facility_type="AFH") == "elder"
    assert listing_bucket(
        state_code="WA", name="A Home Care", license_type="ALF", wa_facility_type="ALF"
    ) == "out"
    assert listing_bucket(
        state_code="AZ", name="Mary's Group Home", license_type="Assisted Living Home"
    ) == "out"
    assert listing_bucket(
        state_code="AZ", name="Desert Ridge Behavioral Care", license_type="Assisted Living Home"
    ) == "out"
    assert listing_bucket(state_code="WA", name="A Group Home", wa_facility_type="AFH") == "out"
    needle = "(state_code = 'AZ' AND btrim(license_type) = 'Assisted Living Home')"
    assert needle in new_home_rule_sql()
    migration = (ROOT / "supabase" / "migrations" / "0089_peer_cohort_by_memory_care.sql").read_text()
    assert migration.count(needle) >= 2


def test_az_center_named_home_care_is_synthetic() -> None:
    """No database row is an Assisted Living Center with Home Care in the name."""
    assert listing_bucket(
        state_code="AZ",
        name="Synthetic Plaza Home Care",
        license_type="Assisted Living Center",
        facility_id="00000000-0000-0000-0000-000000000000",
    ) == "out"


def test_live_home_with_no_inspection_row_keeps_publishable() -> None:
    """Freshness does not unpublish a live home that has never been inspected."""
    kept = dict(
        state_code="AZ",
        license_status="LICENSED",
        publishable=True,
        fresh=False,
        serves_memory_care=True,
        license_type="Assisted Living Home",
        name="Sakina Assisted Living Care LLC",
    )
    assert has_any_inspection(None) is False
    assert has_any_inspection(0) is False
    assert has_any_inspection(1) is True
    assert "inspection_date" not in ANY_INSPECTION_EXISTS_SQL
    assert _gate(**kept, inspection_count=0) is True
    assert _gate(**kept, inspection_count=1) is False
    assert _gate(**kept) is False
    assert _gate(**{**kept, "publishable": False}, inspection_count=0) is False
    assert _gate(**{**kept, "license_status": "CLOSED"}, inspection_count=0) is False
    source = (ROOT / "scrapers" / "recompute_publishable.py").read_text()
    assert "NOT {ANY_INSPECTION_EXISTS_SQL}" in source
    migration = (ROOT / "supabase" / "migrations" / "0089_peer_cohort_by_memory_care.sql").read_text()
    assert migration.count(ANY_INSPECTION_EXISTS_SQL) >= 3


def _complete_value(**overrides: object) -> bool:
    fields = dict(
        phone="555-0100",
        phone_override=None,
        street="1 Main St",
        latitude=33.4,
        longitude=-112.0,
        fresh_visit=True,
        report_or_deficiency=True,
    )
    fields.update(overrides)
    return value_rule_passes(**fields)  # type: ignore[arg-type]


def test_unpublished_memory_care_needs_the_value_rule() -> None:
    """A memory-care label does not replace a phone, a report, or a location."""
    assert _gate(serves_memory_care=True, passes_value=_complete_value(phone=None)) is False
    assert _gate(
        serves_memory_care=True,
        passes_value=_complete_value(report_or_deficiency=False),
    ) is False
    assert _gate(serves_memory_care=True, passes_value=_complete_value(latitude=None)) is False
    assert _gate(serves_memory_care=True, passes_value=_complete_value(street="  ")) is False
    assert _gate(serves_memory_care=True, fresh=False, passes_value=_complete_value()) is False
    assert _gate(serves_memory_care=True, passes_value=_complete_value(fresh_visit=False)) is False
    assert _gate(serves_memory_care=True, passes_value=_complete_value()) is True
    assert _gate(
        serves_memory_care=True,
        publishable=True,
        passes_value=_complete_value(phone=None),
    ) is True
    sql = new_home_rule_sql()
    assert "COALESCE(serves_memory_care, false)" not in sql
    assert "inspection_has_real_narrative" in sql
    assert "deficiencies d" in sql
    assert "phone_override, phone" in sql
    assert "street" in sql
    assert "latitude IS NOT NULL" in sql
    assert "longitude IS NOT NULL" in sql
    assert "WHEN 'CA' THEN 36" in sql


def test_fake_allow_list_drops_a_non_elder_care_type() -> None:
    assert license_type_allowed("CA", "GENERAL ACUTE CARE HOSPITAL", FAKE) is False
    assert license_type_allowed("CA", "RESIDENTIAL CARE ELDERLY", FAKE) is True
    assert license_type_allowed("OR", "HOSPITAL", FAKE) is True
    assert _gate(
        license_type="GENERAL ACUTE CARE HOSPITAL",
        license_type_allowlist=FAKE,
    ) is False
    assert _gate(
        license_type="RESIDENTIAL CARE ELDERLY",
        license_type_allowlist=FAKE,
    ) is True
    sql = license_type_sql(FAKE)
    assert "RESIDENTIAL CARE ELDERLY" in sql
    assert "state_code NOT IN" in sql


if __name__ == "__main__":
    test_non_memory_care_licensed_fresh_home_passes()
    test_reject_closed_and_stale_still_fail()
    test_closed_successor_keeps_the_current_flag()
    test_filled_allow_list_keeps_elder_care_and_nursing()
    test_exclude_reasons_mn_exception_or1_and_nursing()
    test_six_license_strings_and_ts_parity()
    test_home_care_name_is_by_license_type()
    test_az_center_named_home_care_is_synthetic()
    test_live_home_with_no_inspection_row_keeps_publishable()
    test_unpublished_memory_care_needs_the_value_rule()
    test_fake_allow_list_drops_a_non_elder_care_type()
    print("test_recompute_elder_care_gate: ok")
