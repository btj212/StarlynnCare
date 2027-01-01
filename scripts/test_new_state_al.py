"""Alabama's pages and report PDFs, as the loader reads them.

The words below are the state's own, cut down. People's names are made up.
"""

import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import Home, problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import al  # noqa: E402


def words(*rows):
    """(left, top, text) rows as the separate words a PDF holds."""
    found = []
    for left, top, text in rows:
        for word in text.split():
            found.append((float(left), float(top), word))
            left += 5 * len(word) + 3
    return found


def form(*body, home_id="P0203", day="08/28/2024", mark="", event="R6O311", state="Alabama Department of Public Health"):
    """One page of the state's Statement of Deficiencies."""
    return words(
        (20, 40, state),
        (180, 90, home_id),
        (531, 78, mark),
        (512, 92, day),
        (40, 120, "BRENNITY AT DAPHNE MC, THE"),
        (48, 150, "ID"), (312, 150, "ID"),
        (420, 173, "DEFICIENCY)"),
        *body,
        (18, 668, "Health Care Facilities"),
        (18, 706, "STATE FORM"), (200, 706, "6899"), (290, 706, event),
    )


def report(monkeypatch, *pages):
    monkeypatch.setattr(al, "pdf_pages", lambda body: list(pages))
    return al.parse_report(b"%PDF")


CITED = form(
    (42, 194, "A 000 Initial Comments"), (297, 194, "A 000"),
    (68, 228, "On August 28, 2024, an unannounced licensure and"),
    (68, 239, "complaint survey was conducted for this 64 bed facility."),
    (68, 262, "LC#20240523004 was unsubstantiated. LC#20200831007 was"),
    (68, 273, "substantiated. Deficiencies were written as a"),
    (68, 284, "result of the complaint investigation."),
    (42, 320, "A 604 420-5-20-.06 (3) (a) (b) (c) (d) (e) Care of"), (297, 320, "A 604"),
    (68, 331, "Residents."),
    (86, 354, "(6) Disposal of Medications."),
    (68, 377, "Medications shall be destroyed within 30 days."),
    (68, 420, "This Rule is not met as evidenced by:"),
    (68, 431, "Based on record review, the facility failed to"),
)
CITED_NEXT = form(
    (40, 192, "A 604 Continued From page 1"), (297, 192, "A 604"),
    (68, 221, "document disposal of medications."),
    (37, 250, "A1203 420-5-20-.12 (5) Physical Environment."), (297, 250, "A1203"),
    (68, 280, "The building shall be safe."),
    (68, 310, "This Rule is not met as evidenced by:"),
    (68, 321, "THIS IS A REPEAT DEFICIENCY FROM THE"),
    (68, 332, "SURVEY OF MAY 2, 2023."),
    (68, 355, "Ms. Example told the surveyor the lock was broken."),
    (68, 400, "JANE SAMPLE, LIFE SAFETY CODE INS"),
    (68, 411, "MARY SAMPLE, REGISTERED NURSE"),
)


def test_the_rule_is_never_shown_as_what_the_surveyor_found(monkeypatch):
    first, second = report(monkeypatch, CITED, CITED_NEXT)["citations"]
    assert first.code == "A604"
    assert first.description.startswith("420-5-20-.06 (3) (a) (b) (c) (d) (e) Care of Residents.\n\n(6) Disposal")
    assert "destroyed within 30 days" in first.description and "failed to" not in first.description
    assert first.narrative == "Based on record review, the facility failed to document disposal of medications."
    assert first.severity is None and first.severity_raw is None
    assert (first.is_repeat, second.is_repeat) == (False, True)


def test_people_are_not_named(monkeypatch):
    """Surveyors sign under the last finding, and a few reports name the administrator."""
    finding = report(monkeypatch, CITED, CITED_NEXT)["citations"][1].narrative
    assert finding.endswith("[name removed] told the surveyor the lock was broken.")
    assert al.without_people("The administrator/owner, Ann Example, agreed. Ann Example left.") == (
        "The administrator/owner, [name removed], agreed. [name removed] left."
    )
    assert al.without_people("The surveyor told Sam Example, Dining Services Director.") == (
        "The surveyor told [name removed], Dining Services Director."
    )
    assert al.without_people("EI#3, Wellness Director, Registered Nurse, and RI#2 agreed.").endswith("RI#2 agreed.")
    comments = "No deficiencies were cited.\n\nPat Example was the administrator.\n\nDeborah Example, RN"
    assert al.clean_comments(comments) == "No deficiencies were cited."


CLEAN = form(
    (42, 194, "A 000 Initial Comments"),
    (68, 228, "One complaint was investigated during this survey."),
    (68, 239, "Complaint #20250210005 was substantiated. No"),
    (68, 250, "deficiencies were cited as a result of this investigation."),
    (68, 273, "The facility was found to be in substantial compliance."),
    day="02/20/2025", mark="C", event="SEIL11",
)


def test_a_clean_complaint_visit_has_zero_citations(monkeypatch):
    """A complaint can be substantiated with nothing cited. Both facts are kept."""
    read = report(monkeypatch, CLEAN)
    assert read["citations"] == [] and al.stated_count(read["comments"]) == 0
    assert al.outcome(read["comments"]) == "Complaint #20250210005 was substantiated."
    assert (read["mark"], read["date"], read["event"]) == ("C", date(2025, 2, 20), "SEIL11")


@pytest.mark.parametrize("comments", [
    # Reports up to 2012 say deficiencies were cited but leave them out of the public copy.
    "The facility's survey result is Yellow with a score of 80. The following deficiencies were cited.",
    "The complaint was unsubstantiated with no deficiencies cited. The facility's survey result is Green with a final score of 95.",
    "The facility's survey result is Green with a final score of 100.",
    "There were no current residents of the facility.",
])
def test_an_old_report_without_its_tags_is_not_called_clean(comments):
    assert al.stated_count(comments) is None


def test_old_forms_mark_follow_up_tags_with_braces(monkeypatch):
    page = form((37, 194, "{A 000} Initial Comments"), (68, 228, "No deficiencies were cited during this survey."), mark="R")
    assert al.stated_count(report(monkeypatch, page)["comments"]) == 0


def test_facility_ids_are_read_however_they_are_printed(monkeypatch):
    for printed, wanted in (("P0203", "P0203"), ("P-5903", "P5903"), ("D 4802", "D4802")):
        page = form((42, 194, "A 000 Initial Comments"), (68, 228, "No deficiencies were cited."), home_id=printed)
        assert report(monkeypatch, page)["home_id"] == wanted


def test_scans_and_other_papers_give_no_findings(monkeypatch):
    assert report(monkeypatch, CITED, words((20, 20, "ACCEPTED 10/03/2024"))) == {"kind": "scan"}
    assert report(monkeypatch, words((20, 20, "Facility Name: Autumn Cove TOTAL SCORE 85 A score of 80 to 89"))) == {
        "kind": "other layout"
    }


def test_text_outside_a_tag_stops_the_home(monkeypatch):
    with pytest.raises(SourceError):
        report(monkeypatch, form((68, 228, "Based on interview, the facility failed.")))


# ---------------------------------------------------------------- a home, page by page

HOME = Home("P0203", "The Brennity at Daphne MC", "Daphne", al.DEFICIENCIES, "Specialty Care Assisted Living Facility", "LICENSED")


def survey_page(row, *files, home_id="P0203"):
    cells = "".join(f'<td id="MainContent_{cell}">{text}</td>' for cell, text in zip(al.SURVEY_CELLS, row))
    links = "".join(
        f'<tr><td><a href="{al.SITE}/DeficienciesReports/{name}">x</a></td><td></td><td>{kind}</td></tr>' for name, kind in files
    )
    return (
        f'<table><tr><td id="MainContent_TableCellFacID">{home_id}</td>{cells}</tr></table>'
        f'<table id="MainContent_GridViewFiles"><tr><th>File Name</th></tr>{links}</table>'
    )


class Files:
    """Stands in for the site: a report's address gives its pages."""

    def __init__(self, monkeypatch, pages):
        monkeypatch.setattr(al, "pdf_pages", lambda body: pages[body])

    def fetch(self, url):
        return url.rsplit("/", 1)[1]


LISTED = ["8/28/2024", "HPS Clinical Deficiencies", "Licensure/Complaint", "R60311"]


def test_a_survey_keeps_the_states_event_date_and_link(monkeypatch):
    source = Files(monkeypatch, {"Brennity%20(SOD)%208.28.24.pdf": [CITED, CITED_NEXT]})
    page = survey_page(LISTED, ("Brennity%20(SOD)%208.28.24.pdf", "Deficiencies Report"), ("Signed%20POC.pdf", "Other Files"))
    visit = al.read_visit(source, HOME, LISTED, page)
    assert (visit.visit_date, visit.visit_type, visit.is_complaint) == (date(2024, 8, 28), "Licensure/Complaint", True)
    assert visit.citation_count == 2 and visit.raw["plan_of_correction_posted"] is True
    assert visit.source_url == f"{al.SITE}/DeficienciesReports/Brennity%20(SOD)%208.28.24.pdf"
    assert visit.event_id == "20240828-R6O311"


def test_a_mistyped_date_in_the_list_gives_way_to_the_reports_date(monkeypatch):
    """The state lists a survey of November 2025 under November 2026."""
    row = ["8/28/2025", *LISTED[1:]]
    source = Files(monkeypatch, {"a.pdf": [CITED, CITED_NEXT]})
    visit = al.read_visit(source, HOME, row, survey_page(row, ("a.pdf", "Deficiencies Report")))
    assert visit.visit_date == date(2024, 8, 28) and visit.raw["listed_date"] == "2025-08-28"


def test_another_facilitys_report_is_left_out(monkeypatch):
    """Two assisted living entries carry a neighbour's report or their campus nursing home's."""
    federal = form((42, 194, "F 000 INITIAL COMMENTS"), home_id="015175", state="CENTERS FOR MEDICARE & MEDICAID SERVICES")
    neighbour = form((42, 194, "A 000 Initial Comments"), (68, 228, "No deficiencies were cited."), home_id="D6301")
    source = Files(monkeypatch, {"f.pdf": [federal], "n.pdf": [neighbour], "own.pdf": [CITED, CITED_NEXT]})
    report_ = "Deficiencies Report"
    assert al.read_visit(source, HOME, LISTED, survey_page(LISTED, ("f.pdf", report_))) is None
    assert al.read_visit(source, HOME, LISTED, survey_page(LISTED, ("n.pdf", report_))) is None
    both = al.read_visit(source, HOME, LISTED, survey_page(LISTED, ("n.pdf", report_), ("own.pdf", report_)))
    assert both.citation_count == 2


def test_a_revised_report_replaces_the_scan_it_was_listed_with(monkeypatch):
    """The state lists one 2023 survey twice: the scan, and the revised report."""
    source = Files(monkeypatch, {"a.pdf": [[]], "Revised.pdf": [CITED, CITED_NEXT]})
    scan, revised = (
        al.read_visit(source, HOME, LISTED, survey_page(LISTED, (name, "Deficiencies Report"))) for name in ("a.pdf", "Revised.pdf")
    )
    assert al.better_copy(scan, revised) is revised and al.better_copy(revised, scan) is revised


def test_an_unread_scan_is_a_visit_with_no_count(monkeypatch):
    source = Files(monkeypatch, {"s.pdf": [[]]})
    visit = al.read_visit(source, HOME, LISTED, survey_page(LISTED, ("s.pdf", "Deficiencies Report")))
    assert visit.citation_count is None and visit.citations == [] and visit.raw["document"] == "scan"
    # Scanned fire safety reports are often the campus nursing home's, and nothing shows whose they are.
    fire = [LISTED[0], "Life Safety Code Deficiencies", *LISTED[2:]]
    assert al.read_visit(source, HOME, fire, survey_page(fire, ("s.pdf", "Deficiencies Report"))) is None


def test_a_page_for_another_home_is_refused(monkeypatch):
    """An expired session answers with a blank search page or the wrong home."""
    with pytest.raises(SourceError):
        al.read_visit(Files(monkeypatch, {}), HOME, LISTED, survey_page(LISTED, home_id="P0204"))


# ---------------------------------------------------------------- the directory

ENTRY = (
    (38, "Haven Memory Care Facility, The"), (38, "6848 Gulf Shores Parkway"), (38, "Gulf Shores, AL 36542 (251) 923-2800"),
    (38, "67 bed Congregate Specialty Care Assisted Living Facility"), (38, "Licensee Type: Corporation"),
    (38, "Administrator: Pat Example"), (38, "Fac ID: P0207 License: Regular"), (38, "Medicare: N/A"),
)
LONG_NAME = (
    (328, "Neighborhood at Priceville Specialty Care Assisted Living"), (328, "Facility, The"), (328, "200 Terrace Lane"),
    (328, "Priceville, AL 35603 (256) 355-0000"), (328, "16 bed Group Specialty Care Assisted Living Facility"),
    (328, "Licensee Type: Corporation"), (328, "Administrator: Pat Example"),
    (328, "Fac ID: P5204 License: Not renewed for 2027"), (328, "Medicare: N/A"),
)


def directory(*rows):
    return words((240, 49, "Assisted Living Facilities (Specialty Care)"), *rows)


def column(county, left, rows):
    return [(left, 93, county), *((at, 114 + 12 * n, text) for n, (at, text) in enumerate(rows))]


def test_the_directory_gives_beds_and_the_dementia_licence(monkeypatch):
    page = directory(*column("Baldwin County", 29, ENTRY), *column("Morgan County", 319, LONG_NAME))
    monkeypatch.setattr(al, "pdf_pages", lambda body: [page])
    haven, priceville = al.parse_directory(b"", "P")
    assert (haven.name, haven.city, haven.zip, haven.county, haven.beds) == (
        "The Haven Memory Care Facility", "Gulf Shores", "36542", "Baldwin", 67,
    )
    assert haven.memory_care and "Specialty Care" in haven.memory_care_source
    assert haven.license_status == "LICENSED" and problems(haven) == []
    assert priceville.name == "The Neighborhood at Priceville Specialty Care Assisted Living Facility"
    assert priceville.street == "200 Terrace Lane" and priceville.license_status == "Not renewed for 2027"
    assert "Example" not in str(haven.to_dict())


def test_a_directory_entry_that_is_lost_stops_the_run(monkeypatch):
    page = directory(*column("Baldwin County", 29, ENTRY[:-1]))
    monkeypatch.setattr(al, "pdf_pages", lambda body: [page])
    with pytest.raises(SourceError):
        al.parse_directory(b"", "P")


def test_the_form_sends_back_what_a_browser_would():
    page = (
        '<form><input type="hidden" name="__VIEWSTATE" value="abc"><input type="submit" name="Search" value="Search">'
        '<select name="kind"><option value="(All)">All</option><option selected value="P">P</option></select></form>'
    )
    assert al.form_data(page) == {"__VIEWSTATE": "abc", "kind": "P"}
