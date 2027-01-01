"""New York adult care facilities.

Snippets are the state's own markup, trimmed. Families read these records as
what the state said about a home, so each test guards one way to say more, or
less, than the state did.
"""

import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import Home, problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import ny  # noqa: E402

LIST = """<h2>{said} Adult Care Facilities Licensed for Selected Service </h2>
<table id="similar-entities"><thead><tr><th>Name</th><th>Type</th><th>County</th></tr></thead><tbody>
<tr><td>&nbsp;<i data-entity-id='1255074'></i>&nbsp;<a href='/acf/view/1255074'>Amber Court of Westbury</a></td><td>Adult Home</td><td>Nassau</td></tr>
<tr><td>&nbsp;<i data-entity-id='1255267'></i>&nbsp;<a href='/acf/view/1255267'>Amber Court of Westbury</a></td><td>Adult Home</td><td>Nassau</td></tr>
</tbody></table>"""

OVERVIEW = """<p><a href='/acf/pages/services' class='entityTip tTip' title="<p>Adult Homes provide assistance.</p>">Adult Home</a><br />3400 Brush Hollow Road<br />Westbury, NY 11590<br />(516) 334-3838<br /></p>
<table id="number-of-beds"><tbody>
<tr><td class='type'>Assisted Living Residence (ALR)</td><td>64</td></tr>
<tr><td class='type'>Special Needs Assisted Living Residence (SNALR)</td><td>32</td></tr>
<tr><td class='type'>Respite</td><td>2</td></tr>
<tr><td class='type'>Overall Capacity</td><td>64</td></tr></tbody></table>
<div id="AdministrativeBox"><ul><li>Operated by: Amber Court of Westbury II, LLC</li><li><span class='tTip'>Operating Certificate Number</span>: 400-F-331</li></ul></div>
<a href="/acf/printview/1255267" target="_blank">Printable Page</a>"""

CLEAN = """<div class='acf_inspection'><h3>Report Issued: September 9, 2024<br/>Complaint Survey<br /><span class='violations'>Violations: <strong>0</strong></span>Status: Plan/Notice of Correction Not Required
</h3><div class='acf_inspection_data'>No violations.</div></div>"""

CITED = """<div class='acf_inspection'><h3>Report Issued: April 12, 2024<br/>Relicensure, Complaint Survey<br /><span class='violations'>Violations: <strong>2</strong></span>Status: Plan/Notice of Correction Under Review
</h3><div class='acf_inspection_data'><table class='acf_citations_table'><tr><th>Regulation Cited</th><th>Regulation Section</th></tr>
<tr><td><span class='acfTip' data-title="(f) Medication management.
	(5) For residents in need of supervision, the operator shall establish a system for staff to:
		(ii) observe and record that the resident takes the medication.
" data-cfr="487.7 (f) (5)">487.7 (f) (5)</span>&nbsp;<i class='icon-info acfTip' data-title="(f) Medication management." data-cfr="487.7 (f) (5)"></i></td><td><span>Resident services</span></td></tr>
<tr><td>487.11 (a)</td><td><span>Environmental standards</span></td></tr></table></div></div>"""

ROUTINE = """<div class='acf_inspection'><h3>Report Issued: September 9, 2024<br/>Other, Follow-up Survey<br /><span class='violations'>Violations: <strong>1</strong></span>Status: </h3><div class='acf_inspection_data'><table class='acf_citations_table'>
<tr><td><span data-title="(b) Operators shall supply records." data-cfr="485.11 (b)">485.11 (b)</span></td><td><span>Records and reports</span></td></tr></table></div></div>"""

NO_ORDERS = "<p>There have been no enforcement actions against the Operator of this facility during this reporting period.</p>"
ORDERS = """<table class='table-striped compare-table enforcement'><thead><tr><th>Date</th><th>Details</th></tr></thead>
<tr><td>November 12, 2025</td><td><ul><li>Stipulation &amp; Order #: <a href="https://files.example/1254808_ACF-25-072_acf.pdf?X-Amz-Expires=900" data-pdf="1254808_ACF-25-072_acf.pdf">ACF-25-072</a></li>
<!-- <li>Fine: $</li> --></ul></td></tr>
<tr><td>September 14, 2022</td><td><ul><li>Stipulation &amp; Order #: ACF-22-050</li><!-- <li>Fine: $</li> --></ul></td></tr></table>"""


NONE_CITED = "The Operator of this facility received no citations from any inspection from July 1, 2022 through June 30, 2026."


def summary(violations, count, clean):
    return f"""A total of {violations} violations resulted from
    {count} inspections of this facility from July 1, 2022 through June 30, 2026, including {clean} inspections resulting in no violations. """


def inspections(*reports, says, orders=NO_ORDERS, number="1255267"):
    return f"""<div id="CitationsBox"><h3>Citations from July 1, 2022 through June 30, 2026</h3><p>{says}</p>
    <p>Note: Violations under dispute through the Inspection Review Process (IRP) are not displayed below.</p>{"".join(reports)}</div>
    <div id="EnforcementBox"><h3>Enforcement Actions</h3>{orders}</div><a href="/acf/printview/{number}#inspections">Printable Page</a>"""


@pytest.fixture
def home():
    return Home("1255267", "Amber Court of Westbury", "", f"{ny.BASE}/view/1255267", "Adult Home", "LICENSED")


class Pages:
    def __init__(self, tab):
        self.tab = tab

    def text(self, url):
        return OVERVIEW if "tab_overview" in url else self.tab


def test_two_licenses_with_one_name_and_address_stay_two_homes():
    """Eleven New York names appear twice. Merging them would mix two records."""
    assert [h.external_id for h in ny.parse_roster(LIST.format(said=2), "Adult Home")] == ["1255074", "1255267"]


def test_a_list_shorter_than_the_state_says_is_an_error():
    """A cut-off list would silently drop licensed homes."""
    with pytest.raises(SourceError):
        ny.parse_roster(LIST.format(said=381), "Adult Home")


def test_overview_gives_address_beds_programs_and_the_state_memory_care_flag(home):
    beds = ny.read_overview(OVERVIEW, home)
    assert (home.street, home.city, home.zip, home.phone) == ("3400 Brush Hollow Road", "Westbury", "11590", "(516) 334-3838")
    assert home.beds == 64 and beds["Special Needs Assisted Living Residence (SNALR)"] == 32
    assert home.memory_care and "SNALR" in home.memory_care_source
    assert "Respite" not in home.license_type
    assert home.operator_name == "Amber Court of Westbury II, LLC" and home.license_number == "400-F-331"


def test_no_special_needs_beds_means_no_memory_care_flag(home):
    """A home may only be called memory care where the state certifies it."""
    row = "<tr><td class='type'>Special Needs Assisted Living Residence (SNALR)</td><td>32</td></tr>"
    ny.read_overview(OVERVIEW.replace(row, ""), home)
    assert not home.memory_care and home.memory_care_source is None


def test_a_person_who_holds_the_license_is_not_named(home):
    """The state prints some owners' own names. Our pages name businesses only."""
    ny.read_overview(OVERVIEW.replace("Amber Court of Westbury II, LLC", "Pat Q. Example Sr."), home)
    assert home.operator_name is None


def test_rule_text_is_never_shown_as_what_the_inspector_found(home):
    ny.read_inspections(inspections(CITED, CLEAN, says=summary(2, 2, 1)), home)
    cited = home.visits[0]
    assert [c.code for c in cited.citations] == ["487.7 (f) (5)", "487.11 (a)"]
    assert cited.citations[0].description == (
        "Resident services: (f) Medication management. (5) For residents in need of supervision, the operator shall "
        "establish a system for staff to: (ii) observe and record that the resident takes the medication."
    )
    assert cited.citations[1].description == "Environmental standards"
    assert all(c.narrative is None and c.severity is None for c in cited.citations)


def test_a_placeholder_is_not_shown_as_a_rule_number(home):
    """The state prints one violation's rule as "DO NOT USE". The violation still counts."""
    ny.read_inspections(inspections(CITED.replace("487.11 (a)", "DO NOT USE"), CLEAN, says=summary(2, 2, 1)), home)
    assert [c.code for c in home.visits[0].citations] == ["487.7 (f) (5)", "Rule number not given"]


def test_clean_complaint_visit_is_zero_because_the_state_says_so(home):
    ny.read_inspections(inspections(CLEAN, says=NONE_CITED), home)
    visit = home.visits[0]
    assert (visit.visit_date, visit.citation_count, visit.is_complaint) == (date(2024, 9, 9), 0, True)
    assert visit.raw["date_is"] == "report issued"  # not the day the inspector came
    with pytest.raises(SourceError):  # a zero without the state's words is not a clean visit
        ny.read_inspections(inspections(CLEAN.replace("No violations.", ""), says=NONE_CITED), home)


def test_reports_issued_on_one_day_stay_apart_and_a_blank_status_stays_blank(home):
    """The state issued two complaint reports and a follow-up on one day at one home."""
    ny.read_inspections(inspections(CLEAN, CLEAN, ROUTINE, says=summary(1, 3, 2)), home)
    assert [v.event_id for v in home.visits] == ["2024-09-09", "2024-09-09-2", "2024-09-09-3"]
    assert home.visits[2].is_complaint is False and home.visits[2].raw["correction_status"] is None
    assert home.visits[2].visit_type == "Other, Follow-up Survey"


@pytest.mark.parametrize("says", [summary(2, 3, 1), summary(2, 2, 0), NONE_CITED, "Please try again later."])
def test_a_summary_that_disagrees_with_the_reports_is_an_error(home, says):
    """A lost report must fail the home, never shorten its record."""
    with pytest.raises(SourceError):
        ny.read_inspections(inspections(CITED, CLEAN, says=says), home)
    assert not home.visits_complete


def test_a_doubled_violation_total_does_not_drop_the_home(home):
    """Elderwood Village at St. Gregory Court: its reports add up to 59 and the summary says 118."""
    ny.read_inspections(inspections(CITED, CLEAN, says=summary(4, 2, 1)), home)
    assert sum(v.citation_count for v in home.visits) == 2


def test_a_report_with_fewer_rules_than_it_counts_is_an_error(home):
    with pytest.raises(SourceError):
        ny.read_inspections(inspections(CITED.replace("<strong>2<", "<strong>3<"), CLEAN, says=summary(3, 2, 1)), home)


def test_a_home_with_no_reports_listed_gets_no_invented_clean_visit(home, capsys):
    """The state can say "no citations", list no report and still show an order."""
    read = ny.read_home(Pages(inspections(says=NONE_CITED, orders=ORDERS)), home)
    assert read.visits == [] and read.visits_complete
    assert "ACF-25-072" in capsys.readouterr().out


def test_a_name_the_list_cut_short_is_read_in_full():
    """The first name stored becomes the page address for good."""
    title = "<title>NYS Health Profile: The Shores at Peconic Landing Assisted Living Residence, Inc.</title>"
    assert ny.full_name(title) == "The Shores at Peconic Landing Assisted Living Residence, Inc."
    with pytest.raises(SourceError):
        ny.full_name("<title>Error</title>")


def test_another_homes_page_is_refused(home):
    with pytest.raises(SourceError):
        ny.read_inspections(inspections(CLEAN, says=NONE_CITED, number="1255074"), home)


def test_orders_keep_date_and_number_but_not_the_expiring_link(home):
    read = ny.read_home(Pages(inspections(CLEAN, CITED, says=summary(2, 2, 1), orders=ORDERS)), home)
    newest, older = read.visits
    assert newest.raw["home_enforcement_orders"] == [
        {"date": "2025-11-12", "order_number": "ACF-25-072"},
        {"date": "2022-09-14", "order_number": "ACF-22-050"},  # older orders have no file
    ]
    assert "home_enforcement_orders" not in older.raw
    assert "amz" not in str(read.to_dict()).lower()
    assert len(read.visits) == 2  # an order is not an inspection
    assert problems(read) == []


def test_an_enforcement_part_that_says_nothing_known_is_an_error():
    with pytest.raises(SourceError):
        ny.read_orders(inspections(CLEAN, says=NONE_CITED, orders="<p>Service unavailable</p>"))
