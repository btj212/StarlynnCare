#!/usr/bin/env python3
"""Arizona keeps publishable when Directed Care is cleared.

A licensed, fresh, not-rejected home is eligible without a memory-care
signal. That includes Arizona homes that were not already published.
A closed license, a stale inspection, and reviewed_reject still unpublish.
The WA and AZ keep-published SQL stays in the predicate.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers.recompute_publishable import (  # noqa: E402
    SERVES_MEMORY_CARE_EXPR,
    publishable_from_signals,
)

SOURCE = (ROOT / "scrapers" / "recompute_publishable.py").read_text()


def test_arizona_loss_does_not_unpublish() -> None:
    assert publishable_from_signals(
        state_code="AZ",
        license_status="LICENSED",
        serves_memory_care=False,
        publishable=True,
        mc_review_status="auto_published",
        fresh=True,
    ) is True


def test_arizona_closed_still_unpublishes() -> None:
    assert publishable_from_signals(
        state_code="AZ",
        license_status="CLOSED",
        serves_memory_care=False,
        publishable=True,
        mc_review_status="auto_published",
        fresh=True,
    ) is False


def test_arizona_stale_or_rejected_still_unpublishes() -> None:
    assert publishable_from_signals(
        state_code="AZ",
        license_status="LICENSED",
        serves_memory_care=False,
        publishable=True,
        mc_review_status="auto_published",
        fresh=False,
    ) is False
    assert publishable_from_signals(
        state_code="AZ",
        license_status="LICENSED",
        serves_memory_care=True,
        publishable=True,
        mc_review_status="reviewed_reject",
        fresh=True,
    ) is False


def test_arizona_licensed_fresh_home_is_eligible_without_memory_care() -> None:
    assert publishable_from_signals(
        state_code="AZ",
        license_status="LICENSED",
        serves_memory_care=False,
        publishable=False,
        mc_review_status="auto_published",
        fresh=True,
        license_type="Assisted Living Home",
        name="Example Home",
        passes_value=True,
    ) is True
    assert publishable_from_signals(
        state_code="AZ",
        license_status="LICENSED",
        serves_memory_care=False,
        publishable=False,
        mc_review_status="auto_published",
        fresh=True,
        license_type="Assisted Living Home",
        name="Example Home",
        passes_value=False,
    ) is False


def test_other_states_publish_a_licensed_fresh_home_without_memory_care() -> None:
    # Texas is held: unpublished Texas homes stay unpublished.
    # Illinois is not on the approved list, so a new Illinois home stays off.
    types = {
        "CA": "RESIDENTIAL CARE ELDERLY",
        "OR": "ALF",
        "CO": "ALR ONLY",
        "PA": "ASSISTED LIVING",
        "MN": "AL",
        "MO": "ALF",
        "UT": "Nursing Care Facility",
    }
    for state, license_type in types.items():
        assert publishable_from_signals(
            state_code=state,
            license_status="LICENSED",
            serves_memory_care=False,
            publishable=False,
            mc_review_status="auto_published",
            fresh=True,
            license_type=license_type,
            name="Example Home",
            passes_value=True,
            mo_level_of_care="ALF" if state == "MO" else None,
            facility_type="Nursing Home" if state == "UT" else None,
        ) is True, state
        assert publishable_from_signals(
            state_code=state,
            license_status="LICENSED",
            serves_memory_care=True,
            publishable=True,
            mc_review_status="auto_published",
            fresh=True,
        ) is True, state
    assert publishable_from_signals(
        state_code="IL",
        license_status="LICENSED",
        serves_memory_care=False,
        publishable=False,
        mc_review_status="auto_published",
        fresh=True,
        passes_value=True,
    ) is False


def test_washington_keep_is_unchanged() -> None:
    assert publishable_from_signals(
        state_code="WA",
        license_status="LICENSED",
        serves_memory_care=False,
        publishable=True,
        mc_review_status="auto_published",
        fresh=True,
    ) is True


def test_sql_keeps_only_wa_and_az() -> None:
    assert "OR (state_code = 'AZ' AND publishable = true)" in SOURCE
    assert "OR (state_code = 'WA' AND publishable = true)" in SOURCE
    for state in ("CA", "OR", "TX", "CO", "PA", "IL", "MN", "MO", "UT"):
        assert f"state_code = '{state}' AND publishable = true" not in SOURCE
    assert "publishable IS DISTINCT FROM" in SOURCE
    assert "publishable unchanged" in SOURCE
    assert "az_license_level = 'Directed Care'" in SERVES_MEMORY_CARE_EXPR


if __name__ == "__main__":
    test_arizona_loss_does_not_unpublish()
    test_arizona_closed_still_unpublishes()
    test_arizona_stale_or_rejected_still_unpublishes()
    test_arizona_licensed_fresh_home_is_eligible_without_memory_care()
    test_other_states_publish_a_licensed_fresh_home_without_memory_care()
    test_washington_keep_is_unchanged()
    test_sql_keeps_only_wa_and_az()
    print("test_recompute_az_publishable: ok")
