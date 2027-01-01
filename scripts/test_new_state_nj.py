"""Tests for the New Jersey loader. Snippets come from the state's own pages and
reports, trimmed, with names of people left out."""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))

from new_state_records import Home, problems
from state_source import SourceError
from states_online import nj


def home(item="NJ03A005", licence="03A005"):
    return Home(
        external_id=item, name="Oakbridge Terrace Assisted Living at Evergreens", city="Moorestown", source_url="x",
        facility_type="Assisted Living Residence", license_status="LICENSED", license_number=licence,
    )


# ---------------------------------------------------------------- survey lists

LIST = """<div id="main_table"><div>{kind} Inspection Details for<br />
<span id="middleContent_Label1">OAKBRIDGE TERRACE ASSISTED LIVING AT EVERGREENS</span></div>{body}</div>"""
ROW = """<tr><td>{day}</td><td><a href="fssurvey.aspx?survey-id={survey}.pdf&facid=NJ03A005" target="_blank">
 {survey}</a></td></tr>"""
NONE = "No deficiencies cited during this period."


def list_page(kind, *rows):
    body = "<table>" + "".join(ROW.format(day=day, survey=survey) for day, survey in rows) + "</table>" if rows else NONE
    return LIST.format(kind=kind, body=body)


def test_list_gives_each_survey_with_its_date():
    page = list_page("Routine", ("10/21/2022", "XLPU11"), ("12/10/2021", "4BTD11"))
    assert nj.parse_list(page, "Routine", home()) == [(date(2022, 10, 21), "XLPU11"), (date(2021, 12, 10), "4BTD11")]


def test_empty_list_must_say_so():
    """A page that failed half way must not read as a home without surveys."""
    assert nj.parse_list(list_page("Complaint"), "Complaint", home()) == []
    with pytest.raises(SourceError):
        nj.parse_list(list_page("Complaint").replace(NONE, ""), "Complaint", home())
    with pytest.raises(SourceError):
        nj.parse_list(list_page("Routine"), "Complaint", home())


def test_list_of_another_home_is_refused():
    with pytest.raises(SourceError):
        nj.parse_list(list_page("Routine", ("10/21/2022", "XLPU11")), "Routine", home(item="NJ03A006"))


# ---------------------------------------------------------------- reports


def words(left, top, text, size=11.1, step=5.0):
    """One printed line as pdftotext -bbox gives it: each word with its place."""
    found = []
    for word in text.split(" "):
        right = left + step * len(word)
        found.append((left, top, right, top + size, word))
        left = right + 2.8
    return found


def sheet(body, number=1, total=1, licence="03A005", day="10/21/2022", mark="C", survey="XLPU11", extra=()):
    """A page of the older form. ``body`` is (tag or "", text) per line; None leaves a gap."""
    page = words(180, 89, licence) + words(517, 89, day) + words(531, 77, mark) if mark else words(180, 89, licence) + words(517, 89, day)
    page += words(417, 172, "DEFICIENCY)", 8) + words(18, 678, "STATE FORM", 9) + words(339, 679, survey, 9)
    page += words(470, 679, f"If continuation sheet {number} of {total}", 7.7, step=3)
    top = 191.4
    for line in body:
        if line:
            tag, text = line
            page += words(37.6, top, tag, 10) if tag else []
            page += words(68.3, top, text)
        top += 11.4
    return page + list(extra)


REVISIT = (
    words(200, 20, "STATE FORM: REVISIT REPORT", step=3)
    + words(20, 120, "This report is completed by a State surveyor to show those deficiencies previously reported that have been corrected", step=3)
    + words(520, 90, "3/27/2022")
    + words(30, 200, "ID Prefix")
    + words(80, 200, "A1243")
    + words(85, 224, "12/21/2021")
    + words(20, 650, "12/10/2021")
)

COMPLIANT = [
    ("A 000", "Initial Comments"), None,
    ("", "Initial Comments:"),
    ("", "TYPE OF SURVEY: Complaint"), None,
    ("", "COMPLAINT #: NJ 00154905"), None,
    ("", "The facility was in substantial compliance with"),
    ("", "New Jersey Administrative Code, Chapter 8:36."),
]  # fmt: skip
CITED_1 = [
    ("A 000", "Initial Comments"), None,
    ("", "TYPE OF SURVEY: Standard Survey of 66"),
    ("", "residential units"), None,
    ("", "The facility is not in substantial compliance with"),
    ("", "all of the standards."), None,
    ("A1243", "8:36-17.6(b)"),
    ("", "Housekeeping-Sanitation-Safety-Maintenance"), None,
    ("", "(b) The temperature of the hot water used for"),
    ("", "bathing shall be at least 105 degrees."), None,
    ("", "This REQUIREMENT is not met as evidenced"),
    ("", "by:"),
    ("", "Based on observation, interview, document"),
    ("", "review, it was"),
]  # fmt: skip
CITED_2 = [
    ("A1243", "Continued From page 1"), None,
    ("", "determined that the facility failed to prevent the"),
    ("", "water temperature from rising above 120 degrees."), None,
    ("", "The water temperature was taken in Apartment"),
    ("", "was 127 degrees F."),
]  # fmt: skip


@pytest.fixture
def report(monkeypatch):
    def read(pages, survey="XLPU11"):
        monkeypatch.setattr(nj, "pdf_pages", lambda body: pages)
        return nj.parse_report(b"%PDF", survey)

    return read


class Source:
    """Answers the two lists and every report."""

    def __init__(self, routine, complaint, body=b"%PDF"):
        self.lists = {"fsCertDetails": list_page("Routine", *routine), "fsCompDetails": list_page("Complaint", *complaint)}
        self.body = body
        self.asked = []

    def text(self, url):
        return next(page for name, page in self.lists.items() if name in url)

    def fetch(self, url):
        self.asked.append(url)
        return self.body


def read_home(monkeypatch, pages, routine=(), complaint=(), **other):
    monkeypatch.setattr(nj, "pdf_pages", lambda body: pages)
    source = Source(routine, complaint, **other)
    found = nj.read_home(source, home())
    assert problems(found) == []
    return found, source


def test_clean_complaint_visit_on_both_lists_is_one_visit(monkeypatch):
    """The state files most complaint surveys under routine too. Twice would double the record."""
    row = ("10/21/2022", "XLPU11")
    found, source = read_home(monkeypatch, [sheet(COMPLIANT)], [row], [row])
    (visit,) = found.visits
    assert (visit.visit_type, visit.is_complaint, visit.citation_count) == ("Complaint", True, 0)
    assert visit.raw["state_lists"] == ["routine", "complaint"]
    assert len(source.asked) == 1 and found.visits_complete


def test_routine_visit_with_a_citation(monkeypatch):
    """Rule text and the surveyor's finding must not mix, and a finding runs over the page break."""
    options = {"total": 2, "day": "12/10/2021", "mark": None, "survey": "4BTD11"}
    pages = [sheet(CITED_1, 1, **options), sheet(CITED_2, 2, **options), REVISIT]
    found, _ = read_home(monkeypatch, pages, [("12/10/2021", "4BTD11")])
    (visit,) = found.visits
    assert (visit.visit_type, visit.is_complaint, visit.citation_count) == ("Standard Survey", False, 1)
    (cite,) = visit.citations
    assert cite.code == "A1243"
    assert cite.description == (
        "8:36-17.6(b) Housekeeping-Sanitation-Safety-Maintenance\n\n"
        "(b) The temperature of the hot water used for bathing shall be at least 105 degrees."
    )
    assert cite.narrative.startswith("Based on observation, interview, document review, it was determined that the facility")
    assert "REQUIREMENT" not in cite.narrative
    # The state's revisit report, filed behind the form, says when the tag was corrected.
    assert cite.corrected_date == date(2021, 12, 21)
    assert visit.raw["revisit_date"] == "2022-03-27"


def test_type_from_the_form_and_from_the_complaint_list_are_both_kept(monkeypatch):
    page = sheet([(tag, text.replace("Complaint", "Standard Survey")) if line else None for line in COMPLIANT for tag, text in [line or ("", "")]])
    found, _ = read_home(monkeypatch, [page], complaint=[("10/21/2022", "XLPU11")])
    assert found.visits[0].visit_type == "Standard Survey; Complaint inspection"
    assert found.visits[0].is_complaint


def test_what_the_state_covered_is_marked(report):
    """Joining the words around a gap would change what the surveyor wrote."""
    label = words(196, 245, "NJ Exec Order 26.4b1", 3.7, step=2)
    gap = words(68.3, 260, "On") + words(140, 260, "the surveyor")
    body = [("A 310", "8:36-3.4(a)(1) Administration"), None, ("", "This REQUIREMENT is not met as evidenced by:"), None]
    body += [("", "Resident #1 moved in on")]
    page = sheet(body, extra=label + gap)
    text = report([page])["citations"][0].narrative
    assert "Exec Order" not in text and "26.4b1" not in text
    assert f"moved in on {nj.WITHHELD}" in text
    assert f"On {nj.BLANK} the surveyor" in text


def test_label_over_two_rows_is_one_mark():
    rows = words(100, 200, "NJ Exec Order", 3.7, step=2) + words(100, 204, "26.4b1", 3.7, step=2)
    kept, labels = nj.split_labels(words(68, 198, "one two three") * 3 + rows)
    assert len(labels) == 1 and all(word[4] in ("one", "two", "three") for word in kept)


def test_label_in_the_size_of_the_text():
    assert nj.tidy("received three EX Order 26 § 4b1 for three months") == f"received three {nj.WITHHELD} for three months"
    assert nj.tidy("The Executive Director gave an order") == "The Executive Director gave an order"


@pytest.mark.parametrize("pages", [[[]], [sheet(CITED_1, 1, 3), [], sheet(CITED_2, 3, 3)], [words(10, 10, "#$ %#&'#( #)*&+,#-+ " * 3)]])
def test_report_not_read_in_full_gives_no_count(monkeypatch, pages):
    """A scanned sheet can hold a whole citation, so neither 0 nor a part of the list is true."""
    found, _ = read_home(monkeypatch, pages, [("10/21/2022", "XLPU11")])
    (visit,) = found.visits
    assert visit.citation_count is None and visit.citations == []


def test_report_the_state_has_not_posted(monkeypatch):
    said = b"<p>The report for this survey (XLPU11) is not currently available in electronic format.</p>"
    found, _ = read_home(monkeypatch, [], [("10/21/2022", "XLPU11")], body=said)
    assert found.visits[0].citation_count is None and found.visits[0].raw["document"] == "not posted"
    with pytest.raises(SourceError):
        read_home(monkeypatch, [], [("10/21/2022", "XLPU11")], body=b"<p>Server error</p>")


def test_the_word_sheet_in_the_findings_is_not_the_page_number():
    page = sheet([("A 310", "8:36-3.4(a)(1) Administration"), *[None] * 22, ("", "reviewed the medication sheet")])
    assert nj.form_page(page).number == 1


def test_later_revisit_form_in_the_same_file_is_not_counted(report):
    """The form of a follow-up visit repeats the tags in braces and has its own survey id."""
    again = [(f"{{{tag}}}" if tag else "", text) for tag, text in (line or ("", "") for line in CITED_1) if text]
    options = {"survey": "4BTD12", "day": "12/10/2021"}
    found = report([sheet(CITED_1, survey="4BTD11"), sheet(again, **options)], "4BTD11")
    assert [cite.code for cite in found["citations"]] == ["A1243"]


def test_report_for_another_home_or_date_is_not_used(monkeypatch):
    """A campus can have two licences. Lower case and a missing NJ are the same number."""
    row = [("10/21/2022", "XLPU11")]
    assert read_home(monkeypatch, [sheet(COMPLIANT, licence="03a005")], row)[0].visits
    assert read_home(monkeypatch, [sheet(COMPLIANT, licence="03C005")], row)[0].visits == []
    with pytest.raises(SourceError):
        read_home(monkeypatch, [sheet(COMPLIANT, day="10/22/2022")], row)


def test_newer_form_puts_the_rule_number_first():
    lines = [(64, 300, "Administrator's Responsibilities"), (64, 319, "CFR(s): 8:36-3.4(a)(1)"), (64, 338, "(a) The administrator shall"),
             (64, 347, "be responsible."), (64, 366, "This LICENSURE REQUIREMENT is NOT MET as"), (64, 375, "evidenced by:"),
             (64, 394, "Based on interview, it failed.")]  # fmt: skip
    cite = nj.parse_citation("A0310", lines)
    assert cite.description.startswith("8:36-3.4(a)(1) Administrator's Responsibilities\n\n(a) The administrator shall be")
    assert cite.narrative == "Based on interview, it failed."


@pytest.mark.parametrize("said, count", [
    ("The facility was in substantial compliance with New Jersey Administrative Code", 0),
    ("THE FACILITY IS IN COMPLIANCE WITH THE STANDARDS FOR LICENSURE", 0),
    ("The facility was found not to be in compliance with the New Jersey Administrative Code", None),
    ("The facility is not in substantial compliance with all of the standards", None),
    ("No Information", None),
])  # fmt: skip
def test_zero_only_where_the_report_says_compliance(said, count):
    assert nj.stated_count(said) == count


def test_survey_type_in_the_states_words():
    assert nj.survey_type("TYPE OF SURVEY: Standard/Complaint") == "Standard/Complaint"
    assert nj.survey_type("SURVEY TYPE: COMPLAINT") == "Complaint"
    assert nj.survey_type("TYPE OF SURVEY: Initial Inspection of 22 Residential units") == "Initial Inspection"
    assert nj.survey_type("SURVEY TYPE: Complaint # NJ00166733") == "Complaint"
    assert nj.survey_type("The facility is in compliance") is None
    assert nj.survey_type("TYPE OF SURVEY: NJ00161543") is None


def test_ids_without_digits_or_without_letters(report):
    """"ZRXUPT" is a licence number and "038711" a survey id."""
    found = report([sheet(COMPLIANT, licence="ZRXUPT", survey="038711")], "038711")
    assert nj.same_home(found["home_ids"], home("ZRXUPT", "ZRXUPT"))


def test_home_the_lookup_does_not_know_yet(monkeypatch):
    """The site has no profile yet for a few homes. Their lists aren't a finished read."""
    source = Source([], [])
    source.lists["fsCompDetails"] = list_page("Complaint").replace(NONE, "No information available for this facility.")
    assert not nj.read_home(source, home()).visits_complete
    assert nj.read_home(Source([], []), home()).visits_complete


def test_continued_heading_with_nothing_under_it(report):
    """The page repeats the last tag although its text had ended, then starts the next one."""
    options = {"total": 2, "day": "12/10/2021", "survey": "4BTD11"}
    after = [("A1243", "Continued From page 1"), None, ("A1249", "8:36-17.7"), None, ("", "This REQUIREMENT is not met as evidenced by:"), None, ("", "The door stuck.")]
    found = report([sheet(CITED_1, 1, **options), sheet(after, 2, **options)], "4BTD11")
    assert [cite.code for cite in found["citations"]] == ["A1243", "A1249"]


# ---------------------------------------------------------------- roster


def test_roster_row():
    row = {
        "FACILITY_TYPE": "RESIDENTIAL DEMENTIA CARE HOME", "FacID": "NJD35000", "LIC#": "d35000",
        "LICENSED_NAME": "VILLAS AT TOMS RIVER, THE (NJD35000)", "ADDRESS": "1126 ROUTE 166 \nTOMS RIVER, NJ 08755",
        "FAC_CITY": "TOMS RIVER", "ZIP": "08755", "COUNTY": "OCEAN", "TELEPHONE": "(732) 555-0100", "Lic_Expires": None,
        "Lic_Beds_Slots": 19, "LICENSED_OWNER": "Alcoeur Gardens At Toms River Llc", "LAT": "0", "LNG": "0",
    }  # fmt: skip
    found = nj.roster_home(row)
    assert (found.name, found.street, found.city, found.beds) == ("The Villas at Toms River", "1126 Route 166", "Toms River", 19)
    assert found.operator_name == "Alcoeur Gardens at Toms River LLC" and found.license_number == "D35000"
    assert found.memory_care and "Residential Dementia Care Home" in found.memory_care_source
    assert found.latitude is None
    # An owner who is a person is left out.
    assert nj.roster_home({**row, "LICENSED_OWNER": "Jane Example"}).operator_name is None


def test_names_of_people_are_taken_out():
    text = "Mrs. Jane Example stated that LPN #2 and the Executive Director were told. Mary Sample, RN, agreed."
    assert nj.without_people(text) == (
        "[name removed] stated that LPN #2 and the Executive Director were told. [name removed], RN, agreed."
    )
