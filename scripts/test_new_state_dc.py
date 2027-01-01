"""The District's pages and report PDFs, as the loader reads them.

The words below are the District's own, cut down. No person is named.
"""

import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import Home, problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import dc  # noqa: E402


def words(*rows):
    """(left, top, text) rows as the separate words a PDF holds."""
    found = []
    for left, top, text in rows:
        for word in text.split():
            found.append((float(left), float(top), word))
            left += 5 * len(word) + 3
    return found


def form(*body, home_id="ALR-0006", day="05/13/2026", printed="06/05/2026", sheet="1 of 1"):
    """One sheet of the form used until October 2026."""
    return words(
        (500, 17, f"PRINTED: {printed}"),
        (27, 50, "STATEMENT OF DEFICIENCIES (X1) PROVIDER/SUPPLIER/CLIA"), (500, 50, "(X3) DATE SURVEY"),
        (180, 88, home_id), (518, 88, day),
        (34, 148, "(X4) ID"), (108, 148, "SUMMARY STATEMENT OF DEFICIENCIES"),
        (420, 169, "DEFICIENCY)"),
        *body,
        (18, 667, "Health Regulation & Licensing Administration"),
        (18, 704, "STATE FORM"), (511, 704, f"If continuation sheet {sheet}"),
    )


def new_form(*body, home_id="ALR-0048", day="11/23/2026", sheet="1 of 1"):
    """One sheet of the form used since November 2026."""
    return words(
        (525, 3, "PRINTED: 12/24/2026"),
        (7, 30, "DC Health Regulation and Licensing Administration"),
        (166, 53, "(X1) PROVIDER/SUPPLIER/CLIA"), (400, 53, "(X3) DATE SURVEY COMPLETED"),
        (463, 72, day), (166, 79, home_id),
        (22, 158, "(X4) ID SUMMARY STATEMENT OF DEFICIENCIES"),
        (377, 181, "APPROPRIATE DEFICIENCY)"),
        *body,
        (9, 714, "Office of Primary Care and Health Systems Management"),
        (7, 767, "STATE FORM"), (315, 767, "Facility ID: ALR-0048"), (486, 767, f"If continuation sheet Page {sheet}"),
    )


OPENING = (
    (40, 192, "R 000 Initial Comments"), (296, 192, "R 000"),
    (68, 226, "A licensure survey, in conjunction with a"),
    (68, 237, "complaint investigation was conducted at this facility."),
    (68, 248, "There were no deficiencies identified for this complaint."),
)
STAFFING = (
    (40, 424, "R 279 10116.15d Staffing Standards"), (299, 424, "R 279"),
    (68, 446, "10116.15d A completed criminal background check;"),
    (68, 461, "Based on record reviews, the facility failed to ensure"), (346, 461, "All staff will be checked."),
)
MEDICATION = (
    (40, 424, "R 330 10122.1 On Site Medication Review"),
    (68, 446, "10122.1 The review occurs every 45 days."),
    (68, 461, "Based on interviews, the reviews were not done."),
)


def file(name, label="Licensure inspection"):
    return dc.File(f"https://dchealth.dc.gov/sites/default/files/{name}", name, label)


def home(**extra):
    return Home(
        external_id="ALR-0006", name="Example", city="Washington", source_url="https://dchealth.dc.gov/node/1",
        facility_type="Assisted Living Residence", license_status="LICENSED", street="5901 MacArthur Blvd. NW",
        license_number="ALR-0006", **extra,
    )


def test_rule_and_finding_stay_apart_and_the_homes_plan_is_left_out():
    # Families must never read the rule, or the home's own answer, as what the surveyor found.
    first = form(*OPENING, *STAFFING, sheet="1 of 2")
    second = form((40, 192, "R 279 Continued From page 1"), (68, 220, "checks for four employees."), sheet="2 of 2")
    report = dc.parse_report([first, second])
    (cite,) = report.citations
    assert cite.code == "R279"
    assert cite.description.startswith("10116.15d Staffing Standards") and "failed" not in cite.description
    assert cite.narrative == "Based on record reviews, the facility failed to ensure checks for four employees."
    assert cite.severity is None and cite.severity_raw is None


def test_parts_of_one_survey_are_one_visit_with_every_citation():
    # The District splits a survey by surveyor. Two visits would double the home's record.
    group = [
        (file("survey 5-13-26 (2).pdf"), dc.parse_report([form(*OPENING, *MEDICATION)])),
        (file("survey 5-13-26.pdf"), dc.parse_report([form(*OPENING, *STAFFING)])),
    ]
    visit = dc.make_visit(home(), date(2026, 5, 13), group)
    assert [cite.code for cite in visit.citations] == ["R279", "R330"]
    assert visit.citation_count == 2
    assert visit.visit_type == "Licensure survey, in conjunction with a complaint investigation"
    assert visit.is_complaint
    # Investigated is not substantiated: the District's own outcome has to travel with it.
    assert visit.raw["outcome"] == "There were no deficiencies identified for this complaint."
    assert visit.source_url.endswith("survey 5-13-26.pdf")


def test_a_reprinted_report_does_not_count_twice():
    # Kenilworth Park's March 2026 report was posted in April and printed again in August.
    group = [
        (file("survey 3-27-26.pdf"), dc.parse_report([form(*OPENING, *STAFFING, printed="04/27/2026")])),
        (file("survey 3-27-26_PoC pending.pdf"), dc.parse_report([form(*OPENING, *STAFFING, printed="08/17/2026")])),
    ]
    visit = dc.make_visit(home(), date(2026, 3, 27), group)
    assert visit.citation_count == 1 and visit.source_url.endswith("PoC pending.pdf")


def test_a_scan_says_nothing_about_citations():
    # Most reports before 2025 are scans. A zero there would call a home clean without having read a word.
    visit = dc.make_visit(home(), date(2022, 5, 26), [(file("Grand Oaks Assisted survey 5-26-22 PoC.pdf"), None)])
    assert visit.citation_count is None and visit.citations == [] and visit.raw["document"] == "scan"
    # One part in text and one scanned: what was read is kept, the total stays unknown.
    mixed = [
        (file("survey 5-13-26.pdf"), dc.parse_report([form(*OPENING, *STAFFING)])),
        (file("survey 5-13-26 (2).pdf"), None),
    ]
    visit = dc.make_visit(home(), date(2026, 5, 13), mixed)
    assert len(visit.citations) == 1 and visit.citation_count is None


def test_text_guessed_by_a_scanner_is_not_used():
    # It reads "CLIA" as "CUA" and "000" as "ooo", so its dates and numbers can't be trusted either.
    sheet = [(left, top, text.replace("CLIA", "CUA")) for left, top, text in form(*OPENING)]
    assert dc.parse_report([sheet]) is None
    # A report that lacks a sheet is not a whole report.
    assert dc.parse_report([form(*OPENING, sheet="1 of 2")]) is None


def test_zero_only_where_the_district_says_so():
    clean = dc.parse_report([new_form(
        (10, 198, "R0000 R0000 Initial Comments"),
        (64, 226, "A six-month initial survey was conducted at this facility."),
        (64, 246, "No deficiencies were cited during this survey."),
    )])
    visit = dc.make_visit(home(), date(2026, 12, 14), [(file("a.pdf"), clean)])
    assert visit.citation_count == 0 and not visit.is_complaint and visit.visit_type == "Six-month initial survey"
    silent = dc.parse_report([form((40, 192, "R 000 Initial Comments"), (68, 226, "An annual licensure survey was conducted."))])
    assert dc.make_visit(home(), date(2026, 5, 13), [(file("a.pdf"), silent)]).citation_count is None


def test_the_form_used_since_november_2026():
    # It repeats the opening comments, prints "Continued from page" under the tag and calls District rules "CFR".
    opening = (
        (11, 196, "R0000 Initial Comments"),
        (64, 225, "On 11/23/2026, an annual licensure survey was"),
        (64, 234, "attempted at the facility but could not be conducted."),
    )
    again = [(left, top + 60, text) for left, top, text in opening]
    first = new_form(
        *opening, *again,
        (11, 400, "R0013 Authority To Operate"), (285, 400, "R0013"),
        (64, 429, "CFR(s): 10102.5"),
        (64, 448, "10102.5 A Licensee shall be responsible."),
        (64, 467, "Based on observations, the facility failed to"),
        sheet="1 of 2",
    )
    second = new_form((11, 196, "R0013"), (285, 196, "R0013"), (64, 206, "Continued from page 1"), (64, 225, "give access."), sheet="2 of 2")
    report = dc.parse_report([first, second])
    (cite,) = report.citations
    assert cite.code == "R0013" and "CFR" not in cite.description
    assert cite.narrative == "Based on observations, the facility failed to give access."
    assert report.comments.count("could not be conducted") == 1
    assert dc.visit_kind(report.comments) == "Annual licensure survey (attempted)"


def test_a_heading_printed_above_its_tag_goes_with_its_tag():
    report = dc.parse_report([form(
        *OPENING,
        (68, 300, "10113.7a2 Individualized Service Plans (ISPs)"),
        (68, 320, "(2) Did or did not participate in the review;"),
        (40, 342, "R 162 or,"),
        (68, 357, "Based on records, the home failed."),
    )])
    assert "10113.7a2" not in report.comments
    assert report.citations[0].description.startswith("10113.7a2 Individualized Service Plans")


@pytest.mark.parametrize(("name", "day"), [
    ("Abrams Assisted Living survey 8-21-25 PoC.pdf", date(2025, 8, 21)),
    ("POC_Ingleside_07312019_08302019.pdf", date(2019, 7, 31)),  # survey, then plan of correction
    ("POC_Sunrise _08.19.2021.pdf", date(2021, 8, 19)),
    ("Annual Survey_Followup_07-19-2023-LP POC 1-14 Completed 8323.pdf", date(2023, 7, 19)),
    ("Joye Assisted Living Residence POC survey 11-20-24.pdf", date(2024, 11, 20)),
    # Doubtful: the dates run backwards, the date is the plan's, or there is none.
    ("POCredacted_08132018_07092018.pdf", None),
    ("Annual Survey_Follow_Livingston POC 09-07-23.pdf", None),
    ("ComplaintPOC_Lisner_.pdf", None),
])
def test_survey_date_from_a_file_name(name, day):
    assert dc.survey_date(name) == day


def test_complaint_scans_are_marked_from_the_districts_own_label():
    assert dc.scan_type(file("CPOC_04062016_07182016.pdf", "Complaint Investigation 2016"))[1]
    assert dc.scan_type(file("survey 5-26-22.pdf")) == ("Licensure inspection", False)
    assert dc.scan_type(file("POC_x_01302020.pdf", "2020 Report")) == ("Survey", False)


def test_a_mistyped_copy_is_not_a_second_survey():
    # Sunrise has files dated June 23 and June 25, 2017. The 25th was a Sunday.
    scan = [(file("x.pdf"), None)]
    assert dc.doubtful_dates({date(2017, 6, 23): scan, date(2017, 6, 25): scan, date(2018, 6, 20): scan}) == [date(2017, 6, 25)]


def row(top, name, address, beds):
    lines = [(150, top, address[0])] + [(145, top + 15 * n, text) for n, text in enumerate(address[1:], 1)]
    return [(57, top, name[0]), *[(57, top + 15 * n, text) for n, text in enumerate(name[1:], 1)], *lines,
            (239, top, "4"), (300, top, "Example Administrator"), (435, top, "(202) 555-0100"), (549, top, beds)]


def test_directory_rows(monkeypatch):
    # The last row of a page runs on to the next. One home's address is not public, and must stay so.
    first = words((57, 173, "Facility Name"), (536, 173, "Licensed"), (548, 187, "Bed"),
                  *row(217, ["The Army Distaff", "Foundation,", "Inc. dba", "Knollwood"], ["6200 Oregon", "Avenue NW", "Washington,", "DC 20015"], "45"),
                  *row(700, ["Luminous Health"], ["1017 48 th", "Street NE"], "6"))
    second = words((145, 72, "Washington,"), (153, 87, "DC 20019"),
                   *row(120, ["Joye Assisted", "Living Services", "[EPD Waiver]"], ["Address can", "not be publicly", "disclosed."], "8"),
                   (300, 400, "Updated: 12.09.2026"))
    monkeypatch.setattr(dc, "pdf_pages", lambda body: [first, second])
    homes = dc.parse_directory(b"%PDF")
    assert [(one.name, one.operator_name, one.street, one.zip, one.beds) for one in homes] == [
        ("Knollwood", "The Army Distaff Foundation, Inc.", "6200 Oregon Avenue NW", "20015", 45),
        ("Luminous Health", None, "1017 48th Street NE", "20019", 6),
        ("Joye Assisted Living Services", None, None, None, 8),
    ]
    assert dc.known_home(homes[2])[0] == dc.PRIVATE_ID
    assert not any("Administrator" in str(one.to_dict()) for one in homes)


def test_the_private_home_links_to_its_page_and_not_to_its_files():
    # Some of its file names carry a street name.
    private = home()
    private.external_id = dc.PRIVATE_ID
    visit = dc.make_visit(private, date(2020, 9, 4), [(file("SOD_Street_09042020.pdf"), None)])
    assert visit.source_url == private.source_url and "Street" not in str(visit)


class Pages:
    """Stands in for the site."""

    def __init__(self, pages):
        self.pages = pages

    def text(self, url, **_):
        return f'<div id="region-content">{self.pages[url.removeprefix(dc.SITE)]}</div>'

    def fetch(self, url, **_):
        return url


YEAR_PAGE = '<h1>Example - Licensure Inspection Reports {year}</h1><a href="/sites/default/files/{name}.pdf">x</a>'


def test_year_pages_are_followed_and_a_wrong_year_is_noticed():
    # Knollwood's 2025 link has a typing error, and its 2021 link opens the 2020 page.
    listing = "".join(
        f'<p>Year {year}</p><ul><li><a href="{link}">Licensure Inspection</a></li></ul>'
        for year, link in ((2025, "/node4/11"), (2021, "/node/12"), (2020, "/node/12"))
    )
    pages = {"/node/1": listing, "/node/11": YEAR_PAGE.format(year=2025, name="survey%203-14-25"),
             "/node/12": YEAR_PAGE.format(year=2020, name="survey%201-24-20")}
    files, complete = dc.read_files(Pages(pages), f"{dc.SITE}/node/1")
    assert [one.name for one in files] == ["survey 3-14-25.pdf", "survey 1-24-20.pdf"]
    assert not complete  # the 2021 report was never seen


def test_a_report_for_another_license_is_left_out(monkeypatch):
    # Two homes share one survey page. Each must get its own report only.
    monkeypatch.setattr(dc, "pdf_pages", lambda url: [form(*OPENING, *STAFFING, home_id="ALR-0006" if "own" in url else "ALR-0003")])
    page = '<a href="/sites/default/files/own.pdf">a</a><a href="/sites/default/files/other.pdf">b</a>'
    read = dc.read_home(Pages({"/node/1": page}), home())
    assert [visit.source_url.rsplit("/", 1)[1] for visit in read.visits] == ["own.pdf"]
    assert problems(read, date(2027, 1, 1)) == []


def test_a_new_home_is_reported_and_not_guessed_at():
    new = home()
    new.street = "1 New Street NW"
    with pytest.raises(SourceError):
        dc.read_home(Pages({}), new)
