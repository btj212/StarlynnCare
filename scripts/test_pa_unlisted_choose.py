"""Which unlisted Pennsylvania homes are ready to list."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))

from pa_unlisted_choose import hold_reason, older_share  # noqa: E402

HOME = {"name": "Maple House", "legal_entity_name": "Maple House Llc"}
OPEN = {"license_status": "LICENSED"}


def report(served, older):
    return f"License Capacity: 30        Residents Served: {served}\n Receive SSI: 0    Are 60 Years of Age or Older: {older}\n"


def test_share_of_older_residents():
    assert older_share(report(20, 15), 30) == 0.75


def test_a_scanned_one_read_as_seven_is_tried_again():
    assert older_share(report(75, 15), 27) == 1.0
    assert older_share(report(20, 77), 30) == 0.55


def test_impossible_counts_are_dropped():
    assert older_share(report(99, 15), 27) is None
    assert older_share("No counts here", 27) is None


def test_homes_held_and_ready():
    assert hold_reason(HOME, OPEN, [1.0, 0.9]) is None
    assert hold_reason(HOME, OPEN, []) is None
    assert hold_reason(HOME, None, [1.0]) == "license no longer in the state directory"
    assert hold_reason(HOME, {"license_status": "PDR-APPEAL PEND"}, [1.0]) == "license under appeal"
    assert hold_reason(HOME, OPEN, [0.1, 0.2, 0.9]) == "most residents under 60"
    assert hold_reason({**HOME, "name": "Remed Recovery Care Centers"}, OPEN, [0.9]) is not None
    assert hold_reason({**HOME, "name": "Villa at Remedy Lane"}, OPEN, [0.9]) is None
