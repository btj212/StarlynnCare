"""Iowa's tables and report PDFs, as the loader reads them.

The words below are the state's own, cut down. People's names are made up.
"""

import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import ia  # noqa: E402

LISTED = {
    "id": 1789, "name": "Holy Spirit ", "entType": "Assisted Living Programs for People with Dementia",
    "expirationDate": "2027-07-31T00:00:00", "licenseNumber": "S0038", "occupancyType": "Units", "capacityCount": 60,
    "address": "1701 W 25th St", "city": "Sioux City", "county": "Woodbury", "state": "Iowa", "zip": "511030000",
    "dayPhone": "7122552047", "administratorLicense": "Jane Doe / 123", "email": "jane@example.com",
}
DETAILS = """<fieldset><label>Status:</label><br /><text>{status}</text></fieldset>
<fieldset><label>Close Date:</label><br /><text>{closed}</text></fieldset>
<fieldset><label>License #:</label><br /><text>S0038</text></fieldset>"""


def words(*rows):
    """(left, top, text) rows as the separate words a PDF holds."""
    found = []
    for left, top, text in rows:
        for word in text.split():
            found.append((float(left), float(top), word))
            left += 5 * len(word) + 3
    return found


def form(*body, sheet=(1, 1), certificate="S0038", day="10/23/2024", event="QKA311"):
    """One page of the state's Statement of Deficiencies."""
    return words(
        (27, 51, "STATEMENT OF DEFICIENCIES"),
        (180, 88, certificate), (531, 77, "C"), (512, 88, day),
        (27, 126, "HOLY SPIRIT"),
        (31, 156, "PREFIX"), (306, 156, "PREFIX"), (418, 173, "DEFICIENCY)"),
        *body,
        (18, 667, "DIVISION OF HEALTH FACILITIES - STATE OF IOWA"),
        (18, 705, "STATE FORM"), (290, 705, "6899"), (338, 705, event),
        (440, 705, f"If continuation sheet {sheet[0]} of {sheet[1]}"),
    )


CITED = form(
    (40, 193, "A 000 Initial Comments"), (298, 193, "A 000"),
    (68, 217, "The following regulatory insufficiencies were cited"),
    (68, 228, "during the investigation of Complaint #121682-C."),
    (41, 369, "A 120 481-69.21(3) Occupancy Agreement"), (298, 369, "A 120"),
    (357, 374, "The Plan of Correction is attached"),
    (68, 392, "69.21(3) The occupancy agreement shall be"),
    (68, 403, "reviewed and updated as necessary."),
    sheet=(1, 2),
)
CITED_2 = form(
    (38, 191, "A 120 Continued From page 1"), (298, 191, "A 120"),
    (68, 221, "This REQUIREMENT is not met as evidenced"),
    (68, 232, "by:"),
    (68, 243, "Based on interview and record review the"),
    (68, 255, "Program failed to update an agreement."),
    (68, 278, "On 10/22/24 Dr. Smith confirmed this."),
    sheet=(2, 2),
)
CLEAN = form(
    (40, 193, "A 000 Initial Comments"),
    (68, 217, "No regulatory insufficiecies were cited during"),  # the state's spelling
    (68, 228, "the investigation of Complaints #130597-C."),
)


def report(monkeypatch, *pages):
    monkeypatch.setattr(ia, "pdf_pages", lambda body: list(pages))
    return ia.parse_report(b"%PDF")


class Site:
    """Answers each address with a fixed page, and keeps what was asked."""

    def __init__(self, **pages):
        self.pages, self.asked = pages, []

    def fetch(self, url, **kwargs):
        self.asked.append((url, kwargs.get("data")))
        return next(body for name, body in self.pages.items() if name in url)

    def text(self, url, **kwargs):
        return self.fetch(url, **kwargs)


def table(*rows, total=None):
    return json.dumps({"recordsTotal": len(rows) if total is None else total, "data": rows})


def visit_row(number=1, day="2024-10-23", kind="Complaint", violations=1, file="ScannedReport_1789_a.pdf", **more):
    return {
        "id": number, "visitDate": f"{day}T00:00:00", "visitType": kind, "violationsState": violations,
        "scannedReport": file, "scannedCitation": None, "isRevisit": "", **more,
    }


def read(monkeypatch, *rows, reports=None, codes="[]", status="Active", closed=""):
    """Read the home with these visit rows. ``reports`` gives each file's pages."""
    monkeypatch.setattr(ia, "pdf_pages", lambda body: reports[body])
    site = Site(
        PublicEntityDetails=DETAILS.format(status=status, closed=closed),
        VisitListAjax=table(*rows),
        GetRuleCodesForVisit=codes,
        **{file: file for file in reports or {}},
    )
    return ia.read_home(site, ia.listed_home(LISTED, "28"))


def test_the_roster_row_becomes_a_home_without_the_administrator():
    """Memory care comes from the state's own certificate type, and no person's name is kept."""
    home = ia.listed_home(LISTED, "28")
    assert (home.external_id, home.name, home.zip, home.beds) == ("1789", "Holy Spirit", "51103", 60)
    assert home.memory_care and "People with Dementia" in home.memory_care_source
    assert home.phone == "(712) 255-2047"
    assert "Doe" not in str(home) and "jane" not in str(home)


def test_a_home_of_another_type_stops_the_roster():
    """If the site ignores the type asked for, nursing homes would be listed as assisted living."""
    with pytest.raises(SourceError):
        ia.listed_home({**LISTED, "entType": "Free Standing NF"}, "28")


def test_a_short_table_is_an_error():
    """A list cut short must not be stored as a home's whole record."""
    site = Site(VisitListAjax=table(visit_row(), total=3))
    with pytest.raises(SourceError):
        ia.read_list(site, "https://x/VisitListAjax", {})


def test_a_cited_report_keeps_rule_and_finding_apart(monkeypatch):
    """Rule text shown as a finding would accuse a home of something nobody wrote."""
    got = report(monkeypatch, CITED, CITED_2)
    assert (got["kind"], got["program"], got["date"], got["event"]) == ("form", "S0038", date(2024, 10, 23), "QKA311")
    (cite,) = got["citations"]
    assert cite.code == "481-69.21(3)"
    assert cite.description == "Occupancy Agreement\n\n69.21(3) The occupancy agreement shall be reviewed and updated as necessary."
    assert cite.narrative == (
        "Based on interview and record review the Program failed to update an agreement.\n\n"
        "On 10/22/24 [name removed] confirmed this."
    )
    assert "Plan of Correction" not in str(cite) and got["plan"]


def test_a_form_with_scanned_sheets_is_not_a_whole_report(monkeypatch):
    """Some files have text on the first sheet only. Its findings would be half the truth."""
    assert report(monkeypatch, CITED, [])["kind"] == "partly scanned"


def test_the_programs_own_plan_is_not_a_sheet_of_the_form(monkeypatch):
    """Programs copy the form's headings on their plan of correction."""
    plan = words((31, 156, "PREFIX"), (306, 156, "PREFIX"), (68, 300, "We have retrained all staff."))
    got = report(monkeypatch, CITED, CITED_2, plan)
    assert got["kind"] == "form" and "retrained" not in str(got)


def test_the_warning_above_the_footer_is_not_part_of_a_finding(monkeypatch):
    """The 2018 to 2022 version prints a line about certification under the text."""
    page = CLEAN + words((19, 685, "If deficiencies are cited, an approved plan of correction is requisite"))
    page = [word for word in page if word[2] != "DIVISION"]
    got = report(monkeypatch, page)
    assert "requisite" not in got["comments"]


def test_the_form_used_since_december_2026(monkeypatch):
    """It prints every tag twice and puts the rule number on a line of its own."""
    got = report(monkeypatch, words(
        (20, 64, "STATEMENT OF DEFICIENCIES"), (23, 72, "AND PLAN OF CORRECTIONS"), (462, 72, "10/21/2026"), (165, 82, "S0387"),
        (20, 170, "PREFIX"), (288, 170, "PREFIX"),
        (10, 198, "A0000 A0000 Initial Comments"), (284, 198, "A0000"),
        (64, 218, "The following regulatory insufficiencies were cited"),
        (10, 372, "A0276 A0276 Tenant Document"), (284, 372, "A0276"),
        (64, 391, "CFR(s): 481-69.25(1)q"),
        (64, 439, "69.25(1) Documentation for each tenant shall be"), (64, 448, "maintained by the program."),
        (64, 562, "This LICENSURE REQUIREMENT is NOT MET as"), (64, 572, "evidenced by:"),
        (64, 590, "Based on interview the program failed."),
        (9, 716, "Office of Primary Care and Health Systems Management"),
        (8, 768, "STATE FORM"), (148, 768, "Event ID: N49411"), (300, 768, "Facility ID: IAALP387_HFD"),
        (440, 768, "If continuation sheet Page 1 of 1"),
    ))
    (cite,) = got["citations"]
    assert (got["event"], cite.code) == ("N49411", "481-69.25(1)q")
    assert cite.description == "Tenant Document\n\n69.25(1) Documentation for each tenant shall be maintained by the program."
    assert cite.narrative == "Based on interview the program failed."


def test_a_clean_complaint_visit(monkeypatch):
    """Zero needs the report's own words. A complaint with nothing cited stays a complaint."""
    home = read(monkeypatch, visit_row(violations=0), reports={"ScannedReport_1789_a.pdf": [CLEAN]})
    (visit,) = home.visits
    assert (visit.citation_count, visit.is_complaint) == (0, True)
    assert visit.raw["outcome"].startswith("No regulatory insufficiecies were cited")
    assert home.visits_complete and not problems(home, date(2027, 1, 1))


def test_a_listed_zero_is_not_proof_that_nothing_was_cited(monkeypatch):
    """The list says 0 for some reports that do cite, so a scan listed with 0 has no count."""
    home = read(
        monkeypatch,
        visit_row(1, violations=0),
        visit_row(2, day="2014-09-10", kind="Recertification", violations=0, file="scan.pdf"),
        reports={"ScannedReport_1789_a.pdf": [CITED, CITED_2], "scan.pdf": [[], []]},
    )
    assert [visit.citation_count for visit in home.visits] == [1, None]
    assert not home.visits[1].is_complaint


def test_a_scan_keeps_the_states_count_and_rules_without_a_finding(monkeypatch):
    """What the inspector wrote can't be read, and the page must not make it up."""
    codes = json.dumps([{"name": "67.2(3)", "stateOrFederal": "State", "description": "The program shall follow the policies. "}])
    home = read(monkeypatch, visit_row(violations=2, file="scan.pdf"), reports={"scan.pdf": [[]]}, codes=codes)
    (visit,) = home.visits
    assert visit.citation_count == 2  # one rule cited twice is listed once
    assert [(cite.code, cite.description, cite.narrative) for cite in visit.citations] == [
        ("67.2(3)", "The program shall follow the policies.", None)
    ]


def test_a_report_for_the_sister_certificate_is_left_out(monkeypatch):
    """A campus holds two certificates, and the state filed one's report under the other."""
    other = form((40, 193, "A 000 Initial Comments"), certificate="S0371")
    assert read(monkeypatch, visit_row(), reports={"ScannedReport_1789_a.pdf": [other]}).visits == []


@pytest.mark.parametrize(("house", "visits"), [("1701", 1), ("365", 0)])
def test_the_number_on_older_forms_is_not_the_certificate(monkeypatch, house, visits):
    """Bickford Cottage Urbandale is S0042 but its forms say IAALPD026, and S0026 is a home in another city."""
    page = form((40, 193, "A 000 Initial Comments"), (249, 120, f"{house} W 25TH ST"), certificate="IAALPD026")
    assert len(read(monkeypatch, visit_row(), reports={"ScannedReport_1789_a.pdf": [page]}).visits) == visits


def test_the_reports_date_wins_over_a_near_date_in_the_list(monkeypatch):
    """A date far off means the wrong file, and then nothing of the file is used."""
    pages = {"ScannedReport_1789_a.pdf": [CLEAN]}
    near = read(monkeypatch, visit_row(day="2024-10-08", violations=0), reports=pages).visits[0]
    assert (near.visit_date, near.raw["listed_date"]) == (date(2024, 10, 23), "2024-10-08")
    far = read(monkeypatch, visit_row(day="2023-10-08", violations=0), reports=pages).visits[0]
    assert (far.visit_date, far.citation_count, far.narrative) == (date(2023, 10, 8), None, None)


def test_one_survey_listed_twice_is_one_visit(monkeypatch):
    """The state lists a survey as a complaint (scan) and again as a revisit (text). Two would double the citations."""
    codes = json.dumps([{"name": "69.21(3)", "stateOrFederal": "State", "description": "Agreement"}])
    home = read(
        monkeypatch,
        visit_row(1, file="scan.pdf"),
        visit_row(2, kind="Complaint Revisit", isRevisit="Yes"),
        visit_row(3, kind=None, file="scan.pdf"),  # a row without a type adds no word
        reports={"scan.pdf": [[]], "ScannedReport_1789_a.pdf": [CITED, CITED_2]},
        codes=codes,
    )
    (visit,) = home.visits
    assert (visit.event_id, visit.visit_type, visit.is_complaint) == ("2", "Complaint, Complaint Revisit", True)
    assert visit.citations[0].narrative


def test_a_closed_program_is_not_licensed(monkeypatch):
    assert read(monkeypatch, status="Closed", closed="01/02/2026").license_status == "CLOSED"
