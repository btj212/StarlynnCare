"""Virginia loader: the page shapes and the traps, on trimmed copies of the state's own pages."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scrapers"))
from new_state_records import problems
from state_source import SourceError
from states_online import va

NOTICE = "<p>December 29, 2026 Update: The licensing search is temporarily unavailable.</p>"

ROSTER = NOTICE + """
<select name="location"><option value="">All</option><option value="087">Henrico</option>
<option value="059">Fairfax County</option><option value="760">Richmond City</option>
<option value="570">Colonial Hts</option><option value="095">James City</option></select>
<p>Results 1 - 2 of 2 | Sort:</p>
<div class="staff-card"><a class="card-heading" href="?licenseId=52040&amp;endpoint=alf">The Berkeley at Short Pump</a>
<div class="card-department">1800 Gaskins Road, RICHMOND, 23238</div>
<div class="card-department"><a href="tel:804-741-8880">804-741-8880</a></div></div>
<div class="staff-card"><a class="card-heading" href="?licenseId=40420&amp;endpoint=alf">8333 Lewinsville-Larmax</a>
<div class="card-department">1127 Persinger Road, S.W., MC LEAN, 22102-2336</div>
<div class="card-department">N/A</div></div>
<!-- <pre>{ &quot;licensedFacilities&quot;: [
 {&quot;licenseId&quot;: 52040, &quot;address&quot;: {&quot;countyFipsCode&quot;: &quot;087&quot;}},
 {&quot;licenseId&quot;: 40420, &quot;address&quot;: {&quot;countyFipsCode&quot;: &quot;059&quot;}}]}</pre> -->
"""


def facility_page(
    name: str = "The Berkeley at Short Pump", license_type: str = "1YR",
    qualification: str = "Assisted Living<br/>Special Care Un<br/>Non-Ambulatory", rows: str = "",
) -> str:
    return NOTICE + f"""<h2>{name}</h2><table>
<tr><th>Facility Type:</th><td>Assisted Living Facility</td></tr>
<tr><th>License Type:</th><td>{license_type}</td></tr>
<tr><th>Expiration Date:</th><td>May. 25, 2027</td></tr>
<tr><th>Qualification:</th><td>{qualification}</td></tr>
<tr><td>Administrator:</td><td>Jane Example</td></tr>
<tr><td>Capacity:</td><td>136</td></tr></table>
<table><tr><th>Inspection Date</th><th>Complaint Related</th><th>Violations</th></tr>{rows}</table>"""


LISTED = """<tr><td><a href="?action=inspection&amp;licenseId=52040&amp;inspectionNumber=38997&amp;endpoint=alf">09/23/2026</a></td>
<td><a href="?action=complaint">YES</a></td><td><a href="#Violations">Yes</a></td></tr>
<tr><td><a href="?action=inspection&amp;licenseId=52040&amp;inspectionNumber=33396&amp;endpoint=alf">01/22, 25/2024</a></td>
<td> NO </td><td> No </td></tr>"""

CITED = """<h3 id="Violations">Violations</h3>
<div><h4>Standard: 22VAC40-73-(6)-680-D</h4>
<p><strong>Description:</strong> Based on a review of resident records the facility did not ensure that medications
shall be administered in accordance with the physician&#039;s instructions.<br />
<br />
EVIDENCE:<br />
1. The July 2026 record for Resident 3 had no staff initials.<br />
2. Ms. Sample and Jane Example confirmed this.</p>
<h4>Plan of Correction:</h4><p>Not available online. Contact Inspector for more information.</p></div>
<div><h4>Standard: 22VAC40-90-(BC2)-30-B</h4>
<p><strong>Description:</strong> Based on a review of staff records the facility failed to ensure the sworn statement.</p>
<h4>Plan of Correction:</h4><p>All missing forms will be completed.</p></div>"""

COMPLAINT = """Type of inspection:   Complaint <br />
A complaint was received by VDSS Division of Licensing on 7-21-26 regarding allegations in the area(s) of:<br />
resident care and staffing on the secure unit. <br />
Number of residents present at the facility at the beginning of the inspection: 74<br />
An exit meeting was conducted to review the inspection findings.<br />
<br />
The evidence gathered during the investigation supported some, but not all of the allegation(s); area(s) of
non-compliance with standard(s) or law were: resident care and staffing<br />
A violation notice was issued.<br />
Should you have any questions, please contact Pat Inspector, Licensing Inspector at (804) 555-0100 or by email at pat@dss.virginia.gov"""

CLEAN = """Type of inspection:  Monitoring <br />
The evidence gathered during the inspection determined no violations with applicable standard(s) or law."""


def inspection_page(comments: str, dates: str = "09/23/2026", complaint: str = "YES", violations: str = "") -> str:
    return NOTICE + f"""<h2>The Berkeley at Short Pump</h2><table>
<tr><th>Inspection Dates:</th><td>{dates}</td></tr><tr><th>Complaint Related:</th><td>{complaint}</td></tr>
<tr><th>Inspector:</th><td>Pat Inspector: (804) 555-0100</td></tr></table>
<h3>Areas Reviewed</h3><ul><li>22VAC40-73-(4) STAFFING AND SUPERVISION<br />
22VAC40-73-(6) RESIDENT CARE AND RELATED  SERVICES <br /></li></ul>
<h3>Comments</h3><p>{comments}</p>{violations}"""


def home() -> va.Home:
    return va.parse_roster(ROSTER)[0]


def row(**changes: str) -> dict[str, str]:
    return {"number": "38997", "dates": "09/23/2026", "complaint": "YES", "violations": "YES",
            "administrator": "Jane Example", **changes}


def test_roster_reads_place_phone_and_county() -> None:
    """A street with a comma must not become the city, and Fairfax city and county must stay apart."""
    first, second = va.parse_roster(ROSTER)
    assert (first.external_id, first.city, first.zip, first.county) == ("52040", "Richmond", "23238", "Henrico County")
    assert (second.street, second.city, second.zip) == ("1127 Persinger Road, S.W.", "McLean", "22102")
    assert (second.phone, second.county) == (None, "Fairfax County")


def test_roster_survives_without_the_county_comment() -> None:
    """The site can drop that comment any day. The homes must still load."""
    assert [h.county for h in va.parse_roster(ROSTER.split("<!--")[0])] == [None, None]


def test_short_roster_is_refused() -> None:
    """A list cut off half way would look like hundreds of closed homes."""
    with pytest.raises(SourceError):
        va.parse_roster(ROSTER.replace("1 - 2 of 2", "1 - 2 of 577"))


def test_facility_details_and_rows() -> None:
    """Beds, the license and the memory care flag come only from this page."""
    listed = home()
    rows = va.parse_facility(facility_page(rows=LISTED), listed)
    assert (listed.beds, listed.license_type, listed.license_status) == (136, "1YR", "LICENSED")
    assert listed.license_expiration == date(2027, 5, 25)
    assert listed.memory_care and "Special Care Unit" in str(listed.memory_care_source)
    assert [(r["number"], r["complaint"], r["violations"]) for r in rows] == [
        ("38997", "YES", "YES"), ("33396", "NO", "NO")]


def test_no_special_care_unit_and_provisional_license() -> None:
    """A home without the flag is never called memory care, and a provisional license is not a full one."""
    listed = home()
    va.parse_facility(facility_page(license_type="PROV", qualification="ResidentialOnly<br/>Ambulatory Only"), listed)
    assert (listed.memory_care, listed.memory_care_source, listed.license_status) == (False, None, "PROVISIONAL")


@pytest.mark.parametrize("page", [NOTICE + "<h1>Licensed Care</h1>", facility_page(name="Another Home")])
def test_wrong_facility_page_is_an_error(page: str) -> None:
    """Dead addresses answer with an ordinary page, which must not read as a home with no inspections."""
    with pytest.raises(SourceError):
        va.parse_facility(page, home())


def test_complaint_visit_with_citations() -> None:
    """The whole finding is kept, the rule is cited the usual way, and a missing plan is not shown as a plan."""
    visit = va.parse_inspection(inspection_page(COMPLAINT, violations=CITED), home(), row())
    first, second = visit.citations
    assert (visit.visit_type, visit.is_complaint, visit.citation_count) == ("Complaint", True, 2)
    assert (first.code, second.code) == ("22VAC40-73-680-D", "22VAC40-90-30-B")
    assert (first.description, second.description) == ("RESIDENT CARE AND RELATED SERVICES", None)
    assert first.narrative.startswith("Based on a review") and "EVIDENCE:\n1. The July 2026" in first.narrative
    assert (first.plan_of_correction, second.plan_of_correction) == (None, "All missing forms will be completed.")
    assert first.severity is None and first.severity_raw is None
    assert visit.raw["standards_as_printed"][0] == "22VAC40-73-(6)-680-D"
    assert visit.raw["complaint_subject"] == "resident care and staffing on the secure unit"
    assert visit.raw["residents_present"] == 74
    assert visit.raw["outcome"].startswith("The evidence gathered during the investigation supported some")
    assert "notice was issued" not in visit.raw["outcome"]


def test_no_names_or_contacts_are_stored() -> None:
    """Staff, administrators and inspectors are not ours to publish."""
    stored = str(va.parse_inspection(inspection_page(COMPLAINT, violations=CITED), home(), row()))
    for private in ("Jane Example", "Sample", "Pat Inspector", "555-0100", "pat@"):
        assert private not in stored


@pytest.mark.parametrize(("text", "expected"), [
    ("the Manager, First Sample.", "the Manager, [name removed]."),
    ("First Sample, LPN will train staff.", "[name removed], LPN will train staff."),
    ("Executive Director, Resident Care Director, LPN", "Executive Director, Resident Care Director, LPN"),
])
def test_names_beside_a_role(text: str, expected: str) -> None:
    """Facilities name their managers in plans of correction. Job titles must survive."""
    assert va._without_people(text, []) == expected


def test_complaint_word_without_the_complaint_flag() -> None:
    """The state's table decides. One self-reported incident carries "Complaint" in its form by mistake."""
    visit = va.parse_inspection(inspection_page(COMPLAINT, complaint="NO", violations=CITED), home(), row(complaint="NO"))
    assert (visit.visit_type, visit.is_complaint) == ("Inspection", False)


def test_clean_visit_counts_zero() -> None:
    """Zero is right only when the table says "No" and the comments don't disagree."""
    clean = row(complaint="NO", violations="NO")
    visit = va.parse_inspection(inspection_page(CLEAN, complaint="NO"), home(), clean)
    assert (visit.visit_type, visit.is_complaint, visit.citation_count, visit.citations) == ("Monitoring", False, 0, [])


@pytest.mark.parametrize("comments", ["", COMPLAINT])
def test_no_is_not_zero_before_the_result_is_posted(comments: str) -> None:
    """A new inspection shows "No" until its violations are posted. That must not read as a clean visit."""
    visit = va.parse_inspection(inspection_page(comments), home(), row(violations="NO"))
    assert visit.citation_count is None


def test_listed_violations_missing_from_the_page_are_not_zero() -> None:
    visit = va.parse_inspection(inspection_page(CLEAN), home(), row())
    assert visit.citation_count is None


def test_unfounded_complaint_keeps_the_states_words() -> None:
    """A complaint visit is not a proven complaint. The outcome must travel with it."""
    text = "Type of inspection: Complaint<br />\nThe evidence gathered did not support the allegation(s) of non-compliance with standard(s) or law."
    visit = va.parse_inspection(inspection_page(text), home(), row(violations="NO"))
    assert (visit.is_complaint, visit.citation_count) == (True, 0)
    assert "did not support" in visit.raw["outcome"]


def test_free_text_comments_before_mid_2022() -> None:
    """Older inspections have no form, so the type comes from the sentence."""
    text = ("An unannounced monitoring inspection was conducted on 4/19/22. At the time of entrance, 151 residents were in care. "
            "No violations were cited.")
    visit = va.parse_inspection(inspection_page(text, complaint="NO"), home(), row(complaint="NO", violations="NO"))
    assert (visit.visit_type, visit.citation_count, visit.raw["residents_present"]) == ("Monitoring", 0, 151)


def test_stray_characters_do_not_hide_the_type() -> None:
    visit = va.parse_inspection(inspection_page("Type of inspection:  ¿Monitoring¿"), home(), row())
    assert visit.visit_type == "Monitoring"


@pytest.mark.parametrize(("text", "expected"), [
    ("03/22/2022, 03/24/2022", [date(2022, 3, 22), date(2022, 3, 24)]),
    ("06/15/2023,05/22/2023", [date(2023, 5, 22), date(2023, 6, 15)]),
    ("01/22, 25/2024", [date(2024, 1, 22), date(2024, 1, 25)]),
])
def test_dates_on_site(text: str, expected: list[date]) -> None:
    """The first day on site dates the visit, whatever order the state lists them in."""
    assert va._dates(text) == expected


def test_page_for_another_visit_is_an_error() -> None:
    """A mix-up between two visits would put one home's citations on the wrong date."""
    with pytest.raises(SourceError):
        va.parse_inspection(inspection_page(CLEAN, dates="09/24/2026"), home(), row())


def test_whole_home_is_sound() -> None:
    class Pages:
        def text(self, url: str, **_: object) -> str:
            if "action=inspection" not in url:
                return facility_page(rows=LISTED)
            if "38997" in url:
                return inspection_page(COMPLAINT, violations=CITED)
            return inspection_page(CLEAN, dates="01/22, 25/2024", complaint="NO")

    read = va.read_home(Pages(), home())
    assert read.visits_complete and len(read.visits) == 2
    assert problems(read, today=date(2027, 1, 1)) == []
