#!/usr/bin/env python3
"""A Pennsylvania home whose license is under appeal stays licensed and carries the appeal flag."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))

from pa_hsd_directory_ingest import normalize_license_status  # noqa: E402


def test_appeal_keeps_the_license_and_sets_the_flag() -> None:
    assert normalize_license_status("PDR-APPEAL PEND") == ("LICENSED", True)
    assert normalize_license_status(" pdr-appeal pend ") == ("LICENSED", True)


def test_other_statuses_are_kept_without_the_flag() -> None:
    assert normalize_license_status("Licensed") == ("LICENSED", False)
    assert normalize_license_status("CLOSED") == ("CLOSED", False)
    assert normalize_license_status(None) == (None, False)


if __name__ == "__main__":
    test_appeal_keeps_the_license_and_sets_the_flag()
    test_other_statuses_are_kept_without_the_flag()
    print("ok")
