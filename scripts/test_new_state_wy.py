"""Wyoming's directory, report list and report forms, as the loader reads them.

The words below are the state's own, cut down. No person's name is kept.
"""

import io
import sys
from datetime import date
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import wy  # noqa: E402

COLUMNS = (
    "Type", "Name\nPhysical Address", "Mailing Address", "Phone\nFax", "County\nFiscal Year End",
    "# of Licensed Beds", "Email", "Administrator/Director", "Director of Nursing", "License #",
)
MOUNTAIN = (
    "ALF", "EP-MPAL LLC\ndba/Mountain Plaza Assisted Living\n4154 Talon Dr.\nCasper WY 82604\n", None,
    "307-232-0100\n307-472-1017", "Natrona\n12/31", "62 Total\nLevel I (48)\nLevel II (14)", "x", "A Person", "B Person", 15009,
)
COTTONWOOD = (
    "ALF", "Cottonwood Creek of Cheyenne\n6800 Faith Drive\nCheyenne WY 82009\n", None,
    "307-514-1472\n307-514-1485", "Laramie \n12/31", "16\nLevel II (16)", "x", "A Person", "B Person", 15359,
)
SUMMIT = (
    "ALF", "An Owner LLC\ndba/Summit Ridge Assisted Living and Memory Care\n1110 Birch Street\nDouglas WY 82633\n", None,
    "307-358-1897", "Converse\n12/31", "Total 36\nLevel l (24)\nLevel ll (12) ", "x", "A Person", "B Person", 15460,
)
NURSING_HOME = ("NH", "Big Horn Rehabilitation\n1 A St\nSheridan WY 82801", None, "307", "Sheridan", "100", "x", "", "", 1)


def workbook(*rows):
    book = openpyxl.Workbook()
    for row in (("HLS HEALTHCARE FACILITY DIRECTORY",), COLUMNS, *rows):
        book.active.append(row)
    body = io.BytesIO()
    book.save(body)
    return body.getvalue()


def home(row=COTTONWOOD):
    return wy.parse_directory(workbook(row))[0]


def form(*body, mark="", day="07/01/2026", facility="COTTONWOOD CREEK OF CHEYENNE", event="I94O12", tag="{S 000}"):
    """The state's typed form as pdftotext lays it out."""
    lines = "\n".join(f"             {line}" for line in body)
    return f"""                                                             PRINTED: 07/27/2026
  Healthcare Licensing and Surveys
  STATEMENT OF DEFICIENCIES      (X1) PROVIDER/SUPPLIER/CLIA      (X3) DATE SURVEY
  AND PLAN OF CORRECTION           IDENTIFICATION NUMBER:            COMPLETED
                                                                       {mark}
                                 WY9044                              {day}
  NAME OF PROVIDER OR SUPPLIER            STREET ADDRESS, CITY, STATE, ZIP CODE
                                          6800 FAITH DRIVE
  {facility}
   TAG       REGULATORY OR LSC IDENTIFYING INFORMATION)       TAG      DATE
                                                               DEFICIENCY)

    {tag} OPENING COMMENTS                                     {tag}

{lines}

Wyoming Dept of Health, Aging Division, Healthcare Licensing and Surveys
STATE FORM                                            6899        {event}       If continuation sheet 1 of 1
\f"""


CORRECTED = form(
    "A revisit survey was conducted from 6/29/26",
    "through 7/1/26 for all previous deficiencies cited",
    "on 4/22/26. All deficiencies have been corrected,",
    "and no new noncompliance was found. The",
    "facility is in compliance with all regulations",
    "surveyed.",
    mark="R",
)
NO_FINDINGS = form(
    "A complaint survey was conducted by Healthcare",
    "Licensing and Surveys on 3/5/26. The survey was",
    "prompted by complaint intakes LIC-25-054 and",
    "LIC-25-045. It was determined by the survey team, that no",
    "deficiencies were identified pertaining to the",
    "complaint investigation.",
    day="03/05/2026", event="69NJ11", tag="S 000",
)
SCAN = "\f\f\f"


class Source:
    """Serves one list and one report."""

    def fetch(self, url):
        return b"%PDF"


def visit(monkeypatch, text, kind, day=date(2026, 7, 1), row=COTTONWOOD):
    monkeypatch.setattr(wy, "pdf_text", lambda body: text)
    return wy.read_visit(Source(), home(row), wy.Listed("x", day, kind, "https://health.wyo.gov/wp-content/uploads/2026/07/A-4-22-26.pdf"))


def test_directory_keeps_only_assisted_living_and_no_people():
    homes = wy.parse_directory(workbook(NURSING_HOME, COTTONWOOD, MOUNTAIN))
    assert [one.name for one in homes] == ["Mountain Plaza Assisted Living", "Cottonwood Creek of Cheyenne"]
    first = homes[0]
    assert (first.external_id, first.operator_name, first.street, first.city, first.zip) == (
        "15009", "EP-MPAL LLC", "4154 Talon Dr.", "Casper", "82604")
    assert (first.beds, first.county, first.phone) == (62, "Natrona", "307-232-0100")
    # Administrators are in the workbook and must never reach a record.
    assert "Person" not in str(first.to_dict()) and not problems(first)


def test_memory_care_comes_from_level_two_beds_however_it_is_typed():
    # "Level ll" typed with small Ls is the same license. Level I must not count.
    assert home(SUMMIT).memory_care and home(SUMMIT).memory_care_source
    level_one = (*COTTONWOOD[:5], "50\nLevel 1", *COTTONWOOD[6:])
    assert not home(level_one).memory_care and home(level_one).memory_care_source is None


def test_bed_levels_that_do_not_add_up_stop_the_load():
    with pytest.raises(SourceError):
        wy.read_beds("62 Total\nLevel I (48)\nLevel II (41)")


def report_page(*texts):
    filler = ["Casper Mountain Rehab and Care Center – 10/30/25- Complaint"] * 50
    links = (f'<a href="https://health.wyo.gov/wp-content/uploads/2026/01/{n}.pdf">{text}</a>' for n, text in enumerate([*texts, *filler]))
    return "<p>" + "<br>".join(links) + "</p>"


def test_list_reads_the_ways_the_state_types_a_line():
    listed = wy.parse_list(report_page(
        "Summit Ridge Assisted Living – 11 /13/25- LSC State",
        "Veterans’ Home of Wyoming – 11/26/25 – Revisit",
        "Wyoming Veterans’ Skilled Nursing Facility – State Revisit",
    ))
    assert (listed[0].name, listed[0].day, listed[0].kind) == ("Summit Ridge Assisted Living", date(2025, 11, 13), "LSC State")
    # The directory's straight apostrophe and the list's curly one are one home.
    assert wy.name_key(listed[1].name) == wy.name_key("Veterans' Home of Wyoming")
    # A line without a date keeps its own name, so it can't land on the Veterans' Home.
    assert listed[2].day is None and listed[2].name == "Wyoming Veterans’ Skilled Nursing Facility"


def test_list_names_join_the_right_home_and_not_the_campus_nursing_home():
    licensed = wy.name_key("Platte County Legacy Home and Assisted Living")
    assert wy.name_key("Platte County Legacy Home Assisted Living") == licensed
    assert wy.name_key("Platte County Legacy Home NH") != licensed
    assert wy.name_key("Summit Ridge Skilled Nursing & Rehabilitation") != wy.name_key("Summit Ridge Assisted Living and Memory Care")


def test_short_list_is_an_error():
    # An empty list would otherwise read as "no home was ever visited".
    with pytest.raises(SourceError):
        wy.parse_list("<p>Page moved</p>")


def test_revisit_with_everything_corrected_is_zero_and_not_a_complaint(monkeypatch):
    found = visit(monkeypatch, CORRECTED, "Complaint Revisit")
    assert found.citation_count == 0 and not found.is_complaint and found.raw["revisit"]
    # The print date stands above the survey date and must not be taken for it.
    assert found.visit_date == date(2026, 7, 1) and found.event_id == "20260701-I94O12"
    assert found.narrative.startswith("A revisit survey was conducted") and found.narrative.endswith("surveyed.")


def test_complaint_visit_without_findings(monkeypatch):
    # The state's list misspells this one "Compliant", which would read as praise.
    found = visit(monkeypatch, NO_FINDINGS, "Compliant")
    assert found.visit_type == "Complaint" and found.is_complaint and found.citation_count == 0
    assert found.raw["outcome"].endswith("no deficiencies were identified pertaining to the complaint investigation.")


def test_scan_has_an_unknown_count_never_zero(monkeypatch):
    # Every Wyoming report that cites something is a scan. Zero would hide the findings.
    found = visit(monkeypatch, SCAN, "State and Complaint", date(2026, 4, 22))
    assert found.citation_count is None and found.is_complaint and found.narrative is None
    assert (found.visit_date, found.raw["document"]) == (date(2026, 4, 22), "scan")


def test_a_homes_own_letter_is_not_the_states_report(monkeypatch):
    letter = "Plan of Correction - Assisted Living Facility\nDeficiency:\nFive of the 23 fire dampers failed inspection.\n\f"
    found = visit(monkeypatch, letter, "LSC State", date(2025, 10, 8))
    assert found.raw["document"] == "other" and found.narrative is None and found.citation_count is None


def test_typed_report_with_findings_stops_instead_of_guessing():
    with pytest.raises(SourceError):
        wy.parse_report(CORRECTED.replace("    {S 000} OPENING", "    S5023 Medication\n    {S 000} OPENING", 1))


def test_report_of_another_facility_is_refused(monkeypatch):
    with pytest.raises(SourceError):
        visit(monkeypatch, form("The facility is in compliance.", facility="WYOMING RETIREMENT CENTER"), "State")


def test_home_is_never_marked_fully_read(monkeypatch):
    # The list holds only the newest reports, so a page must not claim a full history.
    monkeypatch.setattr(wy, "pdf_text", lambda body: CORRECTED)
    monkeypatch.setattr(wy, "report_list", lambda source: [
        wy.Listed("Cottonwood Creek of Cheyenne", date(2026, 7, 1), "State Revisit", "https://health.wyo.gov/a.pdf"),
        wy.Listed("Cottonwood Creek of Cheyenne", date(2026, 7, 1), "Revisit", "https://health.wyo.gov/b.pdf"),
    ])
    read = wy.read_home(Source(), home())
    assert len(read.visits) == 1  # one report linked twice is one visit
    assert read.visits_complete is False and not problems(read)
