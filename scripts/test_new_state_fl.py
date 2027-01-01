"""Florida's loader, on trimmed copies of the state's own pages.

Families read these records to choose a home. Each test names the mistake it
keeps off a page.
"""

import io
import json
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import fl  # noqa: E402

HEAD = "".join(f'<th scope="col">{name}</th>' for name in fl.TABLE_HEAD)
SESSION = "https://apps.ahca.myflorida.com/dm_web/(S(00l200zwjdqbn1ly5qyxf2f1))/page.aspx"

COMPLAINT_CLEAN = ("08/20/2026", "Complaint", "MEZL", "None", "None", "None", "None")
COMPLAINT_CITED = ("02/02/2026", "Complaint", "5ZPR", "A0025", "2", "RESIDENT CARE - SUPERVISION", "06/08/2026")
FOLLOW_UP = ("02/02/2026", "F/U", "7JS2", "A0058", "3", "PHARMACY &amp; DIETARY; UNCORRECTED DEFICIENCIES", "06/08/2026")
STANDARD = ("10/16/2025", "Standard", "7JS2", "A0030", "3", "RESIDENT CARE - RIGHTS &amp; FACILITY PROCEDURES", "01/26/2026")
UNCLASSIFIED = ("07/23/2026", "Complaint", "7QJD", "ZZ814", "Unclassified", "BACKGROUND SCREENING CLEARINGHOUSE", "10/23/2026")
OPEN_DATE = ("12/20/2017", "Standard", "SIKZ", "A0161", "3", "RECORDS - STAFF", "&nbsp;")


def page(rows, file_number="11969105", pager=False):
    body = "".join(
        "<tr align='center'>"
        + "".join(f"<td>{cell}</td>" for cell in row[:5])
        + f'<td><a class="moreInfo">{row[5]}</a><span class="longDescription">429.26 An assisted living facility must</span></td>'
        + f"<td>{row[6]}</td></tr>"
        for row in rows
    )
    links = (
        "<tr><td colspan='7'><table><tr><td><span>1</span></td><td>"
        "<a href=\"javascript:__doPostBack('gridView','Page$2')\">2</a></td></tr></table></td></tr>" if pager else ""
    )
    table = f'<table id="gridView"><tr>{HEAD}</tr>{body}{links}</table>' if rows else ""
    return (
        f'<form id="form1" action="./facility_inspection_details.aspx?client_code=11&amp;file_number={file_number}&amp;provider_name=">'
        '<input type="hidden" name="__VIEWSTATE" value="abc" />'
        f'<span id="facilityType">Provider Type: Assisted Living Facility</span>{table}</form>'
    )


def export(rows):
    body = ""
    for row in rows:
        month, day, year = (int(part) for part in row[0].split("/"))
        cells = (f"{month}/{day}/{year} 12:00:00 AM", *row[1:], "429.26 An assisted living facility must")
        body += "<tr valign='top'>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"
    return f"<div><table><tr>{HEAD}<th scope='col'>Requirement Long Description</th></tr>{body}</table></div>"


def documents(rows=0):
    row = (
        "<td>Select</td><td>Initial Licensure</td><td>Statement of Deficiencies</td><td>11/18/2026</td><td>1</td>"
        "<td>No Deficiencies</td>" if rows else "<td>There is no document assigned at this time.</td>"
    )
    return f'<div id="StatementDiv">a complete list of inspections</div><table id="dg1"><tr>{row}</tr></table>'


class Site:
    """Answers in order, and moves every first visit to a session address as the state does."""

    def __init__(self, *bodies):
        self.bodies, self.asked = list(bodies), []
        self.session = SimpleNamespace(hooks={"response": []})

    def text(self, url, method="GET", data=None, use_cache=True):
        self.asked.append((method, url, data))
        for hook in list(self.session.hooks["response"]):
            hook(SimpleNamespace(url=url))
            hook(SimpleNamespace(url=SESSION))
        return self.bodies.pop(0)


def home(**changes):
    row = {
        "AHCA Number (File Number)": "11969105", "Name": "PALACE AT HOMESTEAD (THE)", "Facility Type": fl.FACILITY_TYPE,
        "Licensed Beds": "120", "License Number": "13000", "License Status": "LICENSED",
        "License Expiration Date": "5/1/2027 12:00:00 AM", "Street Address": "1 NW 12TH AVE", "Street Address 2": "",
        "Street City": "PORT ST LUCIE", "Street Zip": "34953", "Street County": "St. Lucie", "Owner": "EXAMPLE HOMES, LLC",
    }
    return fl.listed_home({**row, **changes}, {"11969105": (25.1, -80.2)})


def read(*bodies):
    site = Site(*bodies)
    return fl.read_home(site, home()), site


def test_a_complaint_visit_with_no_citation_is_shown_as_a_visit_with_none():
    got, _ = read(page([COMPLAINT_CLEAN]))
    visit = got.visits[0]
    assert (visit.visit_date, visit.visit_type, visit.is_complaint) == (date(2026, 8, 20), "Complaint", True)
    assert visit.citation_count == 0 and visit.citations == []
    assert got.visits_complete and not problems(got, date(2027, 1, 1))


def test_a_citation_carries_the_states_tag_class_and_dates():
    got, _ = read(page([COMPLAINT_CITED]))
    cite = got.visits[0].citations[0]
    assert (cite.code, cite.description) == ("A0025", "RESIDENT CARE - SUPERVISION")
    assert (cite.severity_raw, cite.severity) == ("Class 2", 3)
    assert cite.corrected_date == date(2026, 6, 8)


def test_the_cited_rule_is_never_passed_off_as_what_happened():
    got, _ = read(page([COMPLAINT_CITED]))
    assert got.visits[0].citations[0].narrative is None
    assert "An assisted living facility must" not in json.dumps(got.to_dict(), default=str)


def test_class_one_is_the_worst_and_unclassified_is_not_ranked():
    assert [fl.SEVERITY[level] for level in "1234"] == [4, 3, 2, 1]
    got, _ = read(page([UNCLASSIFIED]))
    cite = got.visits[0].citations[0]
    assert (cite.severity_raw, cite.severity) == ("Unclassified", None)


def test_one_track_id_over_two_dates_stays_two_visits():
    """The follow-up reuses the first survey's track id. Merging them would move citations to the wrong date."""
    got, _ = read(page([COMPLAINT_CITED, FOLLOW_UP, STANDARD]))
    assert [(str(v.visit_date), v.visit_type, v.citation_count) for v in got.visits] == [
        ("2026-02-02", "Complaint", 1), ("2026-02-02", "F/U", 1), ("2025-10-16", "Standard", 1),
    ]
    assert len({v.event_id for v in got.visits}) == 3


def test_opening_remarks_are_not_counted_as_a_citation():
    """The state marks this visit "No Deficiencies" and still prints a row for the report's opening remarks."""
    remarks = ("12/14/2020", "Monitor", "X9PW", "CZ000", "None", "INITIAL COMMENTS", "None")
    got, _ = read(page([remarks]))
    assert got.visits[0].citation_count == 0
    got, _ = read(page([COMPLAINT_CITED, (*COMPLAINT_CITED[:3], "ZZ000", "None", "INITIAL COMMENTS", "None")]))
    assert [cite.code for cite in got.visits[0].citations] == ["A0025"]


def test_a_missing_correction_date_stays_missing():
    got, _ = read(page([OPEN_DATE]))
    assert got.visits[0].citations[0].corrected_date is None


def test_all_pages_are_read_through_the_sites_own_export():
    """The page shows ten rows. Stopping there would drop older citations without a word."""
    got, site = read(page([COMPLAINT_CITED, FOLLOW_UP], pager=True), export([COMPLAINT_CITED, FOLLOW_UP, STANDARD]))
    assert len(got.visits) == 3 and got.visits_complete
    method, url, data = site.asked[1]
    assert (method, url) == ("POST", SESSION), "the button only works at the session address"
    assert data["__EVENTTARGET"] == "lbtSpreadsheet" and data["__VIEWSTATE"] == "abc"


def test_an_export_for_another_home_is_refused():
    with pytest.raises(SourceError, match="does not match"):
        read(page([COMPLAINT_CITED], pager=True), export([STANDARD, FOLLOW_UP]))


def test_an_export_that_lost_rows_is_refused():
    with pytest.raises(SourceError, match="does not match"):
        read(page([COMPLAINT_CITED], pager=True), export([COMPLAINT_CITED]))


def test_an_empty_table_counts_as_no_visits_only_when_the_state_has_no_documents():
    """A new home's first survey reaches the document list before this table."""
    got, _ = read(page([]), documents())
    assert got.visits == [] and got.visits_complete
    got, _ = read(page([]), documents(rows=1))
    assert not got.visits_complete
    with pytest.raises(SourceError, match="document list"):
        read(page([]), "<html>Please enter search criteria</html>")


def test_a_page_for_another_home_or_a_failed_page_is_refused():
    with pytest.raises(SourceError):
        read(page([COMPLAINT_CITED], file_number="11969202"))
    with pytest.raises(SourceError):
        read("<html>Runtime Error</html>")


def test_a_class_the_state_has_not_used_before_stops_the_home():
    with pytest.raises(SourceError, match="class"):
        read(page([(*COMPLAINT_CITED[:4], "5", *COMPLAINT_CITED[5:])]))


def test_a_renewal_in_review_is_a_working_license_and_other_words_stay():
    assert home(**{"License Status": "IN REVIEW"}).license_status == "LICENSED"
    for word in ("PROVISIONAL", "IN LITIGATION", "SUSPENDED", "INACTIVE"):
        assert home(**{"License Status": word}).license_status == word


def test_a_person_who_holds_the_license_is_not_named():
    assert home(Owner="JANE Q PUBLIC").operator_name is None
    assert home().operator_name == "Example Homes, LLC"


def test_one_city_has_one_page_and_names_read_normally():
    got = home()
    assert (got.city, got.name, got.street) == ("Port Saint Lucie", "Palace at Homestead (The)", "1 NW 12th Ave")
    assert home(**{"Street City": "PORT SAINT LUCIE"}).city == got.city


def test_memory_care_is_not_claimed():
    """Florida has no memory care license in force, and the service on the state's site is the home's own claim."""
    assert home().memory_care is False


def sheet(rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def test_a_short_or_changed_facility_list_stops_the_run():
    with pytest.raises(SourceError, match="lacks"):
        fl.parse_list(sheet([["Name", "City"], ["A", "B"]]))
    with pytest.raises(SourceError, match="not a spreadsheet"):
        fl.parse_list(b"<html>Error</html>")


def test_map_positions_come_from_the_page_list():
    line = 'const data = [[{"FileNumber":"1","Latitude":"25.5","Longitude":"-80.1"},{"FileNumber":"2","Latitude":"0","Longitude":"0"}]];'
    assert fl.parse_positions(line) == {"1": (25.5, -80.1)}
