"""The December 2026 CDPHE layout: dates, damaged ids, and visits we already hold."""

from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scrapers.co_survey_file_ingest import excel_date, id_was_mangled, parse_rows, visits_to_add


def row(**changes):
    base = {
        "FacilityID": "23X001",
        "FacilityName": "TEST HOME",
        "FacilityTypeCode": "SA1",
        "EventId": "ABC111",
        "RegSetID": "AL20",
        "CitationCode": 664.0,
        "CitationTitle": "Personnel",
        "RegulationText": "Rule.",
        "CitationText": "The residence failed to ",
        "CitationTextOverflow1": "keep a file.",
        "Ss": "B",
        "InspectionDate": 45050.0,
        "InspectionType": "Licensure Complaint Survey",
    }
    return {**base, **changes}


def read(*rows, known=("23X001",)):
    return parse_rows(list(rows), set(known), date(2026, 12, 15))


def test_excel_day_number_is_the_visit_date():
    visits, _ = read(row())
    assert visits[0].inspection_date == date(2023, 5, 4)
    assert excel_date("NULL") is None


def test_a_finding_split_over_columns_is_joined_whole():
    visits, _ = read(row(CitationTextOverflow7=" Last part."))
    assert visits[0].deficiencies[0].inspector_narrative == "The residence failed to keep a file. Last part."


def test_the_same_rule_cited_twice_in_one_visit_counts_twice():
    visits, _ = read(row(), row(CitationText="A second finding."))
    assert len(visits[0].deficiencies) == 2


def test_an_inspector_comment_is_not_a_citation():
    visits, _ = read(row(CitationCode=0.0, CitationText="No deficiencies were cited.", CitationTextOverflow1=None))
    assert visits[0].deficiencies == []
    assert visits[0].inspection_comments == "No deficiencies were cited."


def test_an_id_excel_damaged_is_reported_and_never_matched_to_a_home():
    assert id_was_mangled(2.301e12) and id_was_mangled("8.1e+112")
    assert not id_was_mangled("2301E9") and not id_was_mangled(753611.0)
    visits, left_out = read(row(EventId="8.1e+112"))
    assert visits == [] and left_out["id damaged by Excel"] == 1


def test_a_visit_already_held_is_not_added_again():
    visits, _ = read(row())
    assert visits_to_add(visits, set(), None) == visits
    assert visits_to_add(visits, {"23X001|ABC111|AL20"}, None) == []
    # The May file holds the same event as a complaint row.
    assert visits_to_add(visits, {"23X001|ABC111|complaint"}, None) == []


def test_homes_with_a_live_page_can_be_left_alone():
    visits, _ = read(row())
    assert visits_to_add(visits, set(), {"23X999"}) == []
