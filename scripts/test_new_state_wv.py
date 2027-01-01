"""West Virginia's facility lookup, read from short pieces of the state's own pages."""

import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import Home, problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import wv  # noqa: E402

# The state's page prints rules added in 2026 in a broken encoding, as here.
BROKEN_RULE = "X\x7f,\x7f{{w[<{0^K<xb<<(b{I??v{b<5)^K<{IEK^0^q^<b{b[E00{K?c!0Q{1^q[{p<!E5qc<xq"
CEILING_RULE = (
    "The licensee shall provide maintenance and housekeeping to the interior and exterior of the residence "
    "that maintains a safe, sanitary, and accident-free living environment.  (Class I)"
)
CEILING_FINDING = (
    "Based on observation and staff interview the licensee failed to maintain a safe, sanitary, and accident-free "
    "living environment. Facility census 18.<br/><br/>Findings include:<br/><br/>a) Observation on 06/30/25 at "
    "approximately 11:33 a.m., revealed ceiling tile which appeared to be water stained in the corridor."
)


def window(number, heading, rule, finding, plan=None):
    parts = [(f"Regulation Text for {heading}", rule), ("Statement of Deficiency", f"<p><br/><br/>{finding}<br/></p>")]
    if plan:
        parts.append(("Facility's Plan of Correction", f"<p><br/>{plan}<br/></p>"))
    blocks = "".join(
        f'<div class="modal-header"><h4 class="modal-title">{head}</h4></div><div class="modal-body">{text}</div>'
        for head, text in parts
    )
    row = f'<tr class="link-row" data-toggle="modal" data-target="#{number}"><td><a>{heading}</a></td></tr>'
    return row, f'<div class="modal fade" id="{number}">{blocks}</div>'


def survey(event, heading, *windows):
    rows, modals = zip(*windows)
    return (
        f'<div class="panel-group"><div class="panel panel-primary"><div class="panel-heading"><a href="#{event}">'
        f'<span class="glyphicon"></span>&nbsp;<strong>{heading}</strong></a></div>'
        f'<div class="panel-collapse collapse" id="{event}"><table>{"".join(rows)}</table>{"".join(modals)}</div></div></div>'
    )


def comment(text):
    return window(1, ": Initial Comments", "", text)


NONE_ON_FILE = "According to our records THE RESIDENCE has not had a Health Survey conducted in the last three years."


def details(health=NONE_ON_FILE, lsc=NONE_ON_FILE, name="JOHN MANCHIN SR ASSISTED LIVING", alzheimers=""):
    return f"""<h2>{name} DETAILS</h2><div id="home">
      <div class="row"><div class="col-md-4"> Licensed Beds: </div><div class="col-md-2"> 120 </div>{alzheimers}</div></div>
      <div id="health">{health}</div><div id="lsc">{lsc}</div>"""


def read(**sections):
    home = Home("116013", "John Manchin Sr Assisted Living", "Farmington", wv.DETAILS + "116013",
                "Assisted Living Residence", "LICENSED")
    return wv.parse_details(details(**sections), home, {})


def only_visit(*windows, heading="Tuesday, July 9, 2024 - Re-Licensure Survey"):
    return read(health=survey("S3DO11", heading, *windows)).visits[0]


def test_a_clean_visit_is_zero_because_the_state_says_so():
    visit = only_visit(comment("Annual Survey<br/>Dates: 07/08/24 - 07/09/24<br/>Census: 14<br/>No deficiencies were cited."))
    assert (visit.visit_date, visit.event_id, visit.visit_type) == (date(2024, 7, 9), "S3DO11", "Re-Licensure Survey")
    assert (visit.citation_count, visit.is_complaint) == (0, False)
    assert visit.raw["census"] == "14"


def test_a_visit_with_no_result_is_not_shown_as_clean():
    visit = only_visit(comment("Investigation of Complaint #40918<br/>The complaint was substantiated."),
                       heading="Thursday, May 28, 2026 - Complaint Survey")
    assert visit.citation_count is None
    assert visit.is_complaint


def test_a_finding_keeps_the_rule_the_finding_and_the_plan_apart():
    """A reader must not take the rule's wording for what the inspector saw."""
    visit = only_visit(window(2, ": Physical Facilities.", CEILING_RULE, CEILING_FINDING, "E 450<br/>a) The tile was painted."))
    cite, = visit.citations
    assert visit.citation_count == 1
    assert cite.code == "Physical Facilities"
    assert cite.description.startswith("The licensee shall provide maintenance")
    assert cite.narrative.startswith("Based on observation") and "shall provide" not in cite.narrative
    assert cite.plan_of_correction.endswith("The tile was painted.")


def test_the_rules_class_is_never_turned_into_a_severity():
    """Class I is the worst a breach of the rule can be. Here it sits on a stained ceiling tile."""
    cite, = only_visit(window(2, ": Physical Facilities.", CEILING_RULE, CEILING_FINDING)).citations
    assert (cite.severity_raw, cite.severity) == ("Class I", None)


def test_a_rule_printed_in_broken_encoding_is_left_out():
    cite, = only_visit(window(2, ": Dietary Services", BROKEN_RULE, CEILING_FINDING)).citations
    assert (cite.description, cite.severity_raw) == (None, None)
    assert cite.narrative


def test_dementia_unit_rules_carry_their_number():
    cite, = only_visit(window(2, "64CSR85-6.2.: Assessments &amp; Plans of Care", "6.2. Assess each resident.", "Not done.")).citations
    assert (cite.code, cite.description) == ("64CSR85-6.2", "Assessments & Plans of Care: 6.2. Assess each resident.")


def test_a_clean_life_safety_survey_filed_as_a_rule_is_not_a_citation():
    """The state files "substantially meets the State requirements" in the list of deficiencies."""
    visit = only_visit(
        comment("Census: 29<br/>Deficiencies cited: None"),
        window(2, ": License Renewal", "The residence is found to be in substantial compliance with this rule;",
               "Based upon review of facility documentation, staff interview, observations, and performance testing, "
               "it was determined that the facility substantially meets the State requirements."),
    )
    assert (visit.citations, visit.citation_count) == ([], 0)


def test_a_summary_typed_under_a_rule_is_not_a_citation():
    visit = only_visit(window(2, ": ANNUAL SURVEY", "Annual survey.", "Annual Environmental<br/>May 27, 2025<br/>Census: 38"
                              "<br/>Deficiencies cited: N/A.<br/>Sprinkler Type: 13"))
    assert (visit.citations, visit.citation_count) == ([], 0)
    visit = only_visit(window(2, ": State Administrative Procedures", "Rule.", "Investigation of Complaint #39787<br/>"
                              "The complaint was substantiated, and a deficiency was cited."))
    assert (visit.citations, visit.citation_count) == ([], None)  # cited, the state says, but not what


def test_the_outcome_of_a_complaint_is_kept_in_the_states_words():
    """Unsubstantiated and cited are not opposites: an unrelated deficiency can be found."""
    visit = only_visit(
        comment("Investigation of Complaint #39996<br/>Census: 98<br/>The complaint was unsubstantiated, and unrelated "
                "deficiencies were cited."),
        window(2, ": Physical Facilities.", CEILING_RULE, CEILING_FINDING),
        heading="Wednesday, September 10, 2025 - Complaint Survey",
    )
    assert visit.is_complaint and visit.citation_count == 1
    assert visit.raw["outcome"] == "The complaint was unsubstantiated, and unrelated deficiencies were cited."
    assert visit.raw["complaint_numbers"] == ["39996"]


def test_a_listed_citation_outweighs_a_summary_that_says_none():
    visit = only_visit(
        comment("The complaint was substantiated, and no deficiencies were cited."),
        window(2, ": Physical Facilities.", CEILING_RULE, CEILING_FINDING),
    )
    assert visit.citation_count == 1 and visit.raw["summary_conflict"]


def test_an_empty_rule_does_not_outweigh_a_summary_that_says_none():
    visit = only_visit(comment("No citations."), window(2, ": Assessments and Plans of Care", BROKEN_RULE, ""))
    assert (visit.citations, visit.citation_count) == ([], 0)


def test_a_follow_up_is_not_a_second_complaint_and_corrected_rules_are_not_cited_again():
    visit = only_visit(
        comment("Follow-up to Complaint #41185<br/>Date: 08/24/26<br/>The deficiencies were corrected."),
        window(2, ": Dietary Services", BROKEN_RULE, ""),
        heading="Monday, August 24, 2026 - Complaint, Follow-up/Revisit Survey",
    )
    assert (visit.is_complaint, visit.citations, visit.citation_count) == (False, [], 0)


def corrected(title, day):
    return f'<tr><td> {title} </td><td class="text-center"> {day} </td></tr>', ""


def test_a_follow_up_dates_the_correction_of_the_first_citation():
    """Two findings under one title: only the one the follow-up dates is corrected."""
    first = survey("BDR611", "Thursday, September 5, 2024 - Re-Licensure Survey",
                   window(1, ": Records.", "Rule one.", "First finding."), window(2, ": Records.", "Rule two.", "Second finding."))
    second = survey("BDR612", "Monday, November 11, 2024 - Follow-up/Revisit, Re-Licensure Survey",
                    corrected("Records.", "11/11/2024"), window(3, ": Records.", "Rule two.", "Still missing."))
    third = survey("BDR613", "Monday, February 10, 2025 - Follow-up/Revisit, Re-Licensure Survey",
                   corrected("Records.", "02/10/2025"))
    last, again, start = read(health=first + second + third).visits
    assert [cite.corrected_date for cite in start.citations] == [date(2024, 11, 11), date(2025, 2, 10)]
    assert [cite.corrected_date for cite in again.citations] == [date(2025, 2, 10)]
    assert [cite.is_repeat for cite in start.citations + again.citations] == [False, False, True]
    assert (again.citation_count, last.citation_count, last.citations) == (1, 0, [])


def test_a_new_finding_at_a_follow_up_is_not_called_a_repeat():
    """The state: "1 deficiency was re-cited, and additional unrelated deficiencies were cited"."""
    first = survey("Y3IE11", "Wednesday, October 30, 2024 - Complaint Survey", window(1, ": Treatment.", "Rule.", "First finding."))
    second = survey("Y3IE12", "Monday, January 27, 2025 - Complaint, Follow-up/Revisit Survey",
                    window(2, ": Treatment.", "Rule.", "Still missing."), window(3, ": Physical Facilities.", CEILING_RULE, CEILING_FINDING))
    assert [cite.is_repeat for cite in read(health=first + second).visits[0].citations] == [True, False]


def test_a_correction_that_cannot_be_matched_is_not_dated():
    first = survey("BDR611", "Thursday, September 5, 2024 - Re-Licensure Survey",
                   window(1, ": Records.", "Rule one.", "First finding."), window(2, ": Records.", "Rule two.", "Second finding."))
    second = survey("BDR612", "Monday, November 11, 2024 - Follow-up/Revisit, Re-Licensure Survey",
                    corrected("Records.", "11/11/2024"))
    start = read(health=first + second).visits[-1]
    assert [cite.corrected_date for cite in start.citations] == [None, None]


def test_a_follow_up_does_not_take_the_first_surveys_tag_list_as_its_result():
    visit = only_visit(comment("Census: 73<br/>Deficiencies: 0441"),
                       heading="Wednesday, February 12, 2025 - Follow-up/Revisit, Life Safety Code Survey")
    assert visit.citation_count is None and "outcome" not in visit.raw


def test_memory_care_comes_from_the_states_alzheimers_beds():
    beds = '<div class="col-md-4"><a title="Alzheimer&#39;s">Alzh:</a></div><div class="col-md-2"> 38 </div>'
    assert read(alzheimers=beds).memory_care_source.endswith("38 licensed Alzheimer's beds")
    assert not read().memory_care


def test_both_survey_lists_are_read_and_an_empty_one_has_to_say_so():
    home = read(health=survey("S3DO11", "Tuesday, July 9, 2024 - Re-Licensure Survey", comment("No deficiencies were cited.")),
                lsc=survey("S3DO21", "Tuesday, July 9, 2024 - Re-Licensure, Life Safety Code Survey", comment("Tags: None")))
    assert [visit.event_id for visit in home.visits] == ["S3DO11", "S3DO21"] and problems(home) == []
    with pytest.raises(SourceError):
        read(health="")


def test_another_homes_page_is_refused():
    with pytest.raises(SourceError):
        read(name="JOHN MANCHIN II ASSISTED LIVING")


def test_names_are_taken_out_but_job_titles_stay():
    text = "The Executive Director will meet with RN Jane Example. Example will report to the Memory Care Director."
    assert wv.without_people(text) == (
        "The Executive Director will meet with RN [name removed]. [name removed] will report to the Memory Care Director."
    )


def search_row(**changes):
    row = {
        "DT_RowId": 70569, "Name": "BRALEY CARE HOMES, INC I I I (ALR/ALZ)", "LegalName": "BRALEY CARE HOMES, INC DBA BRALEY III",
        "Status": "Active", "Street": "1 MAIN STREET", "Street2": None, "City": "Hurricane", "ZIP": "255261234",
        "County": "Putnam", "PhoneNumberExport": "(304)555-0100", "LicenseType": "Annual", "Number": "507001",
        "ExpiresDate": "2099/11/12", "LicensedBedCount": 16, "FedCode": "W71",
    }
    return row | changes


def search(*rows, total=None):
    return json.dumps({"draw": 1, "recordsTotal": total or len(rows), "data": list(rows)})


def test_the_roster_reads_beds_and_drops_the_states_mark_from_the_name():
    home, = wv.parse_search(search(search_row()), "W7")
    assert (home.external_id, home.name, home.beds, home.zip) == ("70569", "Braley Care Homes, Inc III", 16, "25526")
    assert home.operator_name == "Braley Care Homes, Inc"
    assert home.license_status == "LICENSED"


def test_a_license_past_its_date_is_not_called_licensed():
    """The state keeps such homes "Active" but shows no current license for them."""
    home, = wv.parse_search(search(search_row(ExpiresDate="2024/07/19")), "W7")
    assert home.license_status == "ACTIVE"


def test_a_person_who_holds_the_license_is_not_named():
    home, = wv.parse_search(search(search_row(LegalName="JANE EXAMPLE")), "W7")
    assert home.operator_name is None


def test_a_short_or_wrong_search_answer_stops_the_run():
    for body in (search(search_row(), total=82), search(search_row(FedCode="W82")), '{"error":"Input string"}'):
        with pytest.raises(SourceError):
            wv.parse_search(body, "W7")


def test_each_visit_links_to_the_states_own_report():
    page = """<h2>THE RESIDENCE SURVEY HISTORY</h2><button data-survid="48575" data-survtype="State" data-follow=""
      data-eventID="WHI011" data-saveAs="WV507576-WHI011-State2567"></button>"""
    assert wv.report_links(page) == {
        "WHI011": "https://ohflac.wvdhhr.org/Apps/SurveyForms/Display2567?survID=48575&stype=State"
                  "&saveAsName=WV507576-WHI011-State2567"
    }
