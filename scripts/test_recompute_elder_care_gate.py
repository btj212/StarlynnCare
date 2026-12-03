#!/usr/bin/env python3
"""The publish gate lists a licensed elder-care home without a memory-care signal.

An empty license-type allow-list filters nothing. A fake list is how the
hook is tested before Blake approves real types. Closed, rejected, and
stale homes still fail. A CLOSED row that names a successor keeps its flag.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers.recompute_publishable import (  # noqa: E402
    LICENSE_TYPE_ALLOWLIST,
    license_type_allowed,
    license_type_sql,
    publishable_from_signals,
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


def test_empty_allow_list_filters_nothing() -> None:
    assert LICENSE_TYPE_ALLOWLIST == {}
    assert license_type_sql() == ""
    assert license_type_allowed("CA", "GENERAL ACUTE CARE HOSPITAL") is True
    assert _gate(license_type="PSYCHIATRIC HEALTH FACILITY") is True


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
    test_empty_allow_list_filters_nothing()
    test_fake_allow_list_drops_a_non_elder_care_type()
    print("test_recompute_elder_care_gate: ok")
