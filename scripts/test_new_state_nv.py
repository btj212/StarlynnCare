"""Nevada's licence list, home pages and report forms, as the loader reads them.

The words below are the state's own, cut down. Homes and people are made up.
"""

import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import Home, problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import nv  # noqa: E402

ID = "ctl00_ContentPlaceHolder1_"
NAME = "ctl00$ContentPlaceHolder1$"


# ---------------------------------------------------------------- licence list


def licence_row(n=2, name="A AND J CARE HOME LLC", number="11168", beds="7", status="Active",
                endorsed="MENTAL ILLNESS, RESIDENTIAL FACILITY FOR ELDERLY OR DISABLED PERSONS"):
    box = f"{NAME}ucLicenseeSearchResult$ResultsGrid$ctl{n:02}$"
    hidden = {"hfName": name, "hfLicenseNumber": number, "hdnEndorsement": endorsed, "hdCounty": "CLARK"}
    cells = [name, "RESIDENTIAL FACILITY FOR GROUPS", f"{number}-AGC-4", status, "12/31/2027", "N",
             "5217 W. GOWAN RD. LAS VEGAS, NV 89130", "702-555-0100", "09/12/2023", "PAT SAMPLE", "Administrator", beds]
    return (
        "<tr>"
        + "".join(f'<td><span id="{ID}ucLicenseeSearchResult_ResultsGrid_ctl{n:02}_c{i}">{cell}</span></td>' for i, cell in enumerate(cells))
        + "<td>" + "".join(f'<input type="hidden" name="{box}{key}" value="{value}"/>' for key, value in hidden.items())
        + f"""<a onclick="JavaScript:window.open(&#39;/Protected/INS/SODPublicView.aspx?LicenseeId=1{number}&amp;Program=HHF&#39;, &#39;w&#39;);">View Detail</a></td></tr>"""
    )


def licence_page(*rows, total, pager=""):
    return (
        f'<form><input name="__VIEWSTATE" value="x"/><table id="{ID}ucLicenseeSearchResult_ResultsGrid">'
        f'<tr><th>Name</th></tr>{"".join(rows)}<tr><td>{pager}</td></tr></table></form>'
        f'<span id="{ID}ucLicenseeSearchResult_FooterCount">1-10 of {total} records</span>'
    )


class Site:
    """Answers the search page, then one page after another for each form post."""

    def __init__(self, *posts, gets=()):
        self.posts, self.gets, self.sent = list(posts), list(gets), []

    def text(self, url, **_):
        return self.gets.pop(0) if self.gets else "<form></form>"

    def fetch(self, url, *, data, **_):
        self.sent.append(data)
        body = self.posts.pop(0)
        return body if isinstance(body, bytes) else body.encode()


def test_every_page_of_the_licence_list_is_read_and_checked_against_the_states_total():
    """A list that stops early would leave homes out without anyone noticing."""
    first = licence_page(licence_row(), total=2, pager=f"""<a href="javascript:__doPostBack('{NAME}ucLicenseeSearchResult$ResultsGrid','Page$2')">2</a>""")
    second = licence_page(licence_row(name="ASPEN MANOR", number="2194", beds="50", endorsed="ALZHEIMER DISEASE"), total=2)
    site = Site("<form></form>", first, second)
    homes = nv.roster(site)
    assert [(home.external_id, home.name, home.beds) for home in homes] == [("2194", "Aspen Manor", 50), ("11168", "A and J Care Home LLC", 7)]
    assert site.sent[1][nv.LICENSE_TYPE] == "AGC" and site.sent[2]["__EVENTARGUMENT"] == "Page$2"
    with pytest.raises(SourceError):
        nv.roster(Site("<form></form>", licence_page(licence_row(), total=3)))


def test_the_licence_row_gives_the_states_facts_and_no_contact_person():
    home, address = nv.listed_home(nv.grid_rows(licence_page(licence_row(), total=1), nv.HOMES_GRID)[0])
    assert (home.license_number, home.license_status, home.license_expiration) == ("11168-AGC-4", "LICENSED", date(2027, 12, 31))
    assert home.county == "Clark" and not home.memory_care
    assert address.startswith("https://nvdpbh.aithent.com/Protected/INS/SODPublicView.aspx?LicenseeId=111168&Program")
    assert "PAT SAMPLE" not in str(home).upper()


def listed(**kwargs):
    return nv.listed_home(nv.grid_rows(licence_page(licence_row(**kwargs), total=1), nv.HOMES_GRID)[0])[0]


def test_memory_care_comes_only_from_the_licence_endorsement():
    """A name like "Memory Care" is not the state's word. The endorsement is."""
    assert listed(endorsed="ALZHEIMER DISEASE").memory_care_source == nv.MEMORY_CARE_SOURCE
    assert not listed(name="SUNNY MEMORY CARE", endorsed="ASSISTED LIVING SERVICES").memory_care


def test_homes_for_mental_illness_alone_and_the_states_test_account_are_left_out():
    """The same licence covers group homes for younger adults, and the list holds a fake entry."""
    assert nv.in_scope(listed())
    assert nv.in_scope(listed(endorsed=""))  # the state says nothing, so a person should look
    assert not nv.in_scope(listed(endorsed="INDIVIDUALS WITH INTELLECTUAL DISABILITES, MENTAL ILLNESS"))
    assert not nv.in_scope(listed(name="NEVADA NURSING POOL TEST ACCOUNT", endorsed="", beds="0"))
    assert listed(beds="0").beds is None


# ---------------------------------------------------------------- report forms


def words(*rows):
    """(left, top, text) rows as the separate words a PDF holds."""
    found = []
    for left, top, text in rows:
        for word in text.split():
            found.append((float(left), float(top), word))
            left += 3.2 * len(word) + 2
    return found


def form(*body, home_id="11168", day="02/02/2026", event=""):
    return words(
        (40, 57, "STATEMENT OF DEFICIENCIES"), (193, 57, "(X1) PROVIDER/SUPPLIER/CLIA"), (470, 57, "(X3) DATE SURVEY"),
        (220, 90, home_id), (490, 90, day),
        (40, 125, "A AND J CARE HOME LLC"), (310, 125, "5217 W. GOWAN RD., LAS VEGAS, NEVADA ,89130"),
        (50, 172, "PREFIX"), (289, 164, "PREFIX"), (399, 180, "DEFICIENCY)"),
        *body,
        (38.016, 741, "LABORATORY DIRECTOR'S OR PROVIDER/SUPPLIER"), (200, 741, "Name: PAT SAMPLE"),
        (38.016, 761, f"STATE FORM Event ID: {event} Facility ID: Page 1 of 1"),
    )


def report(monkeypatch, *pages):
    monkeypatch.setattr(nv, "pdf_pages", lambda body: list(pages))
    return nv.parse_report(b"%PDF")


def row(day="02/02/2026 12:30 PM", event="N/A", grade="A"):
    return {"date": day, "number": "76595", "event": event, "grade": grade}


NEW_OPENING = (
    (60, 194, "RFG"), (43, 204, "0001-"), (43, 214, "Deficienci"), (72, 224, "es"), (299, 194, "RFG"), (281.5, 204, "0001-"),
    (96, 194, "The Statement of Deficiencies was generated as a result of a"),
    (96, 204, "state licensure survey conducted in your facility."),
    (96, 230, "Inspector Comments: This Statement of Deficiencies was"),
    (96, 240, "generated as a result of a complaint investigation, and"),
    (96, 250, "mandatory re-grading survey initiated at your facility on"),
    (96, 260, "02/02/26. The facility received a grade of A."),
    (96, 285, "Complaint#12768 could not be substantiated. No"),
    (96, 295, "regulatory deficiencies could be identified."),
)
CITED = (
    (54, 390, "Y 0890"), (57, 400, "SS= F"), (292, 390, "Y 0890"), (521, 390, "02/26/2026"),
    (96, 400, "NAC 449.2744"),
    (96, 420, "Maintenance of logs and records; an over-the-"),
    (96, 430, "counter medicine must be recorded."),
    (96, 455, "Inspector Comments: Based on record review the facility"),
    (96, 465, "failed to record a medicine for 1 of 7 residents (Resident #1)."),
    (96, 490, "Mr. Sample confirmed it. Severity: 2 Scope: 3"),
    (335, 390, "Pat Sample retrained all staff."),
)


def test_a_cited_complaint_visit_keeps_rule_finding_and_plan_apart(monkeypatch):
    """Rule text shown as what the inspector found would accuse a home of things never written."""
    visit = nv.build_visit("11168", row(), report(monkeypatch, form(*NEW_OPENING, *CITED)))
    assert (visit.visit_date, visit.is_complaint, visit.citation_count) == (date(2026, 2, 2), True, 1)
    assert visit.visit_type == "Complaint investigation, and mandatory re-grading survey"
    assert visit.narrative.startswith("This Statement of Deficiencies")  # not the standing text before it
    cite = visit.citations[0]
    assert cite.code == "Y 0890"
    assert cite.description == "NAC 449.2744\n\nMaintenance of logs and records; an over-the-counter medicine must be recorded."
    assert cite.narrative.startswith("Based on record review the facility failed")
    assert (cite.severity_raw, cite.severity) == ("Severity: 2 Scope: 3", 2)
    assert "could not be substantiated" in visit.raw["outcome"]


def test_no_person_is_named_anywhere(monkeypatch):
    """The form prints who signed it, and a home's plan often names its staff."""
    visit = nv.build_visit("11168", row(), report(monkeypatch, form(*NEW_OPENING, *CITED)))
    assert "Sample" not in str(visit) and "SAMPLE" not in str(visit)
    assert visit.raw["plan_of_correction_on_form"] and visit.citations[0].plan_of_correction is None


def opening(*lines, tag="0000"):
    return ((62, 200, tag), (301, 200, tag), *((96, 200 + 10 * n, line) for n, line in enumerate(lines)))


ANNUAL = opening(
    "Initial Comments", "Inspector Comments: This Statement of Deficiencies was",
    "generated as a result of an annual State Licensure", "survey conducted in your facility on 07/11/18.",
)


def test_a_clean_visit_counts_zero_only_when_the_state_says_so(monkeypatch):
    clean = form(*ANNUAL, (96, 250, "There were no deficiencies cited during this survey."), day="07/11/2018", event="RVKZ11")
    day = row("07/11/2018 0:00 AM", "RVKZ11", "")
    visit = nv.build_visit("11168", day, report(monkeypatch, clean))
    assert (visit.citation_count, visit.visit_type, visit.is_complaint) == (0, "Annual State Licensure survey", False)
    silent = form(*ANNUAL, (96, 250, "The census was six."), day="07/11/2018", event="RVKZ11")
    assert nv.build_visit("11168", day, report(monkeypatch, silent)).citation_count is None
    promised = form(*ANNUAL, (96, 250, "The following deficiencies were identified:"), day="07/11/2018", event="RVKZ11")
    assert nv.build_visit("11168", day, report(monkeypatch, promised)).citation_count is None


def test_a_return_visit_does_not_cite_the_tags_that_were_put_right(monkeypatch):
    """The form prints every tag of the visit before. Only those with findings still stood."""
    page = form(
        *ANNUAL,
        (62, 300, "0178"), (57, 310, "SS= D"), (96, 300, "Health & Sanitation - NAC 449.209"),
        (62, 340, "1045"), (96, 340, "Placard - Display"), (96, 360, "Inspector Comments: Based on observation the facility"),
        (96, 370, "failed to display the placard. Severity: 1 Scope: 3"),
        day="12/27/2022", event="OZR712",
    )
    visit = nv.build_visit("11168", row("12/27/2022 0:00 AM", "OZR712"), report(monkeypatch, page))
    assert [cite.code for cite in visit.citations] == ["1045"] and visit.citation_count == 1
    assert visit.raw["tags_listed_without_findings"] == ["0178"]


def test_a_tag_split_over_two_pages_stays_whole(monkeypatch):
    """The number can be the last line of a page and its level the first line of the next."""
    first = form(*ANNUAL, (62, 720, "0859"), (96, 720, "Periodic examination"), day="07/11/2018", event="WRSK11")
    second = form(
        (57, 200, "SS= E"), (96, 200, "of a resident"), (96, 220, "Inspector Comments: Based on review the facility failed."),
        day="07/11/2018", event="WRSK11",
    )
    cite = report(monkeypatch, first, second)["citations"][0]
    assert (cite.code, cite.severity_raw, cite.severity) == ("0859", "SS= E", 2)
    assert cite.description == "Periodic examination of a resident"


def test_a_report_for_another_home_or_day_is_refused(monkeypatch):
    """The site keeps each visitor's place on its side, so an answer can be the wrong document."""
    good = report(monkeypatch, form(*NEW_OPENING, *CITED))
    for home_id, given in (("2194", row()), ("11168", row("02/03/2026 1:00 PM")), ("11168", row(event="OZR711"))):
        if given["event"] != "N/A":
            good = {**good, "event": "JHU911"}
        with pytest.raises(SourceError):
            nv.build_visit(home_id, given, good)
    # The state's list and its report can differ in the visit number of one case.
    nv.build_visit("11168", row(event="JHU912"), good)


def test_a_page_that_is_not_the_form_is_refused():
    with pytest.raises(SourceError):
        nv.parse_report(b"<html>Thanks for using Online Services</html>")


# ---------------------------------------------------------------- home page

HOME_PAGE = f"""<form>Statement of Deficiency 11168-AGC-4
<span id="{ID}EducatorProfile1_lblName"> A AND J CARE HOME LLC</span>
<span id="{ID}EducatorProfile1_lblAddressLine2">5217 W. GOWAN RD. </span>
<span id="{ID}EducatorProfile1_lblState">N. LAS VEGAS, NV 89130</span>
<table id="{ID}ucSODgrid_ResultsGrid"><tr><th>Inspection</th></tr><tr>
<td><span id="{ID}ucSODgrid_ResultsGrid_ctl02_lblInspectionEndDate">02/02/2026 12:30 PM</span>
<span id="{ID}ucSODgrid_ResultsGrid_ctl02_lblInspectionNumber">76595</span>
<span id="{ID}ucSODgrid_ResultsGrid_ctl02_lblAspenEventId">N/A</span>
<span id="{ID}ucSODgrid_ResultsGrid_ctl02_lblGrade">A</span>
<a id="{ID}ucSODgrid_ResultsGrid_ctl02_lnkStatementOfDeficiency">SOD/POC</a></td></tr></table>
<span id="{ID}ucSODgrid_FooterCount">1-1 of TOTAL records</span></form>"""


def one_home():
    home = listed()
    nv._addresses[home.external_id] = nv.SEARCH
    return home


def test_a_home_is_read_again_when_the_sites_visit_had_ended(monkeypatch):
    monkeypatch.setattr(nv, "pdf_pages", lambda body: [form(*NEW_OPENING, *CITED)])
    site = Site(b"%PDF", gets=["Thanks for using Online Services", "<form></form>", HOME_PAGE.replace("TOTAL", "1")])
    home = nv.read_home(site, one_home())
    assert (home.street, home.city, home.zip) == ("5217 W. Gowan Rd.", "North Las Vegas", "89130")
    assert home.visits_complete and [visit.event_id for visit in home.visits] == ["76595"]
    assert site.sent[0]["__EVENTTARGET"] == f"{NAME}ucSODgrid$ResultsGrid$ctl02$lnkStatementOfDeficiency"
    assert problems(home) == []


def test_a_short_visit_list_is_never_passed_off_as_the_whole(monkeypatch):
    monkeypatch.setattr(nv, "pdf_pages", lambda body: [form(*NEW_OPENING, *CITED)])
    with pytest.raises(SourceError):
        nv.read_home(Site(b"%PDF", gets=[HOME_PAGE.replace("TOTAL", "11")]), one_home())
