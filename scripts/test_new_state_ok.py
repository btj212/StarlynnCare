"""Oklahoma: the facility list, cut from the state's own answer (administrator names left out)."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))
from state_source import SourceError
from states_online import ok


def row(facility_id, name, code, status, beds, sub="LTC - ALC"):
    return {
        "facilityId": facility_id, "facilityName": name, "facilityTypeCode": code, "facilitySubType": sub,
        "street": "301 SOUTH OAKWOOD ROAD", "city": "ENID", "zip": "73706", "phoneNumber": "5802376164",
        "county": "GARFIELD", "licensedBed": beds, "status": status,
    }


ROWS = [
    row("AL5579", "Serenity Living Glenwood", "43S", "Open", 0),
    row("NH2407AL", "THE COMMONS", "43S", "Open", 35, "LTC - ALC-CAL"),
    row("AL2403", "GOLDEN OAKS ASSISTED LIVING", "43S", "Closed", 69, "LTC - ALC-AC"),
    row("NH7207", "NORTH COUNTY CENTER FOR NURSING AND REHABILITATION", "021", "Open", 119),
    row("UL3901", "VETERANS RESTING PLACE", "40U", "Open", 0, "LTC - RES CARE - UL"),
]


class FakeSource:
    def __init__(self, rows):
        self.rows = rows

    def text(self, url):
        return json.dumps({"result": self.rows})


def test_roster_keeps_only_open_licensed_homes_in_scope():
    # A closed home, a nursing home or an unlicensed place must never be listed as a licensed home.
    assert [home.external_id for home in ok.roster(FakeSource(ROWS))] == ["NH2407AL", "AL5579"]


def test_zero_beds_means_not_on_file():
    # The state prints 0 for open homes whose count it has not entered.
    assert ok.roster(FakeSource(ROWS))[1].beds is None


def test_empty_list_is_a_failure():
    # An empty answer must not read as a state with no homes.
    with pytest.raises(SourceError):
        ok.roster(FakeSource([]))


def test_home_is_refused_rather_than_shown_without_its_reports():
    # The public list can't say if a visit was a complaint or what it found.
    with pytest.raises(SourceError):
        ok.read_home(FakeSource(ROWS), ok.roster(FakeSource(ROWS))[0])
