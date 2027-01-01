"""Going live: a home is listed only when everything a family reads is there,
a run can be taken back, and no other state can be touched.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

import new_state_publish as listing  # noqa: E402
from new_state_publish import RULES, sort_homes  # noqa: E402


def home(**changes):
    return {
        "id": "h1", "name": "Oak House", "street": "1 Main St", "city": "Town", "city_slug": "town",
        "slug": "oak-house-1", "zip": "22801", "beds": 20, "license_number": "L1",
        "license_status": "Licensed", "facility_type": "Assisted Living Facility",
        "publishable": False, "mc_review_status": "needs_review", "fully_read": True, "visits": 3, "unknown_zero": False,
        **changes,
    }


def test_a_complete_home_is_ready():
    ready, held = sort_homes([home()], RULES["VA"])
    assert len(ready) == 1 and not held


@pytest.mark.parametrize(
    "state, changes, reason",
    [
        ("VA", {"visits": 0}, "no state visit"),
        ("VA", {"fully_read": False}, "record not fully read"),
        ("VA", {"unknown_zero": True}, "no citation held, and the state's file leaves a visit's count out"),
        ("VA", {"beds": None}, "no bed count"),
        ("VA", {"zip": None}, "no zip"),
        ("VA", {"street": " "}, "no street"),
        ("VA", {"license_status": None}, "license status: none"),
        ("AL", {"license_status": "Not renewed for 2027"}, "license status: Not renewed for 2027"),
        ("FL", {"license_status": "IN LITIGATION"}, "license status: IN LITIGATION"),
        ("FL", {"license_status": "SUSPENDED"}, "license status: SUSPENDED"),
        ("NY", {}, "home type: Assisted Living Facility"),
        ("VA", {"mc_review_status": "reviewed_reject"}, "already decided by a person or an earlier run"),
    ],
)
def test_a_home_is_held_with_the_reason(state, changes, reason):
    ready, held = sort_homes([home(**changes)], RULES[state])
    assert ready == []
    assert held[0][1] == [reason]


def test_two_records_for_one_place_wait_for_a_person():
    pair = [home(), home(id="h2", name="OAK  HOUSE", zip="22801-1234", license_number="L2")]
    ready, held = sort_homes(pair, RULES["VA"])
    assert ready == [] and len(held) == 2
    ready, held = sort_homes(pair, RULES["VA"], frozenset({"L1", "L2"}))
    assert len(ready) == 2 and held == []


def test_a_home_already_public_is_left_alone():
    assert sort_homes([home(publishable=True)], RULES["VA"]) == ([], [])


class Conn:
    """Records what would be sent. Homes come back from the first read."""

    def __init__(self, homes):
        self.homes, self.writes = homes, []

    def cursor(self, **_):
        return self

    def transaction(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def rollback(self):
        pass

    def fetchall(self):
        return self.homes

    def execute(self, sql, params):
        if sql.lstrip().startswith("UPDATE"):
            self.writes.append((sql, params))
        self.rowcount = 1
        return self


def test_a_dry_run_writes_nothing():
    pytest.importorskip("psycopg")
    conn = Conn([home()])
    assert listing.publish(conn, "VA", False, frozenset()) == 0
    assert conn.writes == []


def test_the_undo_finds_what_the_run_listed(capsys):
    pytest.importorskip("psycopg")
    conn = Conn([home()])
    listing.publish(conn, "VA", True, frozenset())
    sql, (note, home_id, state) = conn.writes[0]
    assert (home_id, state) == ("h1", "VA") and "state_code = %s" in sql
    run_id = capsys.readouterr().out.split("--run-id ")[1].strip()
    listing.undo(conn, "VA", run_id)
    assert conn.writes[1][1] == ("VA", note)


@pytest.mark.parametrize("state", ["CA", "TX", "PA", "CO"])
def test_no_other_state_can_be_named(monkeypatch, state):
    monkeypatch.setattr(sys, "argv", ["x", "--state", state, "--apply"])
    with pytest.raises(SystemExit):
        listing.main()
