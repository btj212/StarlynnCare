"""The Pennsylvania report reader. All report text here is invented."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))

from pa_dhs_inspections_scraper import without_apostrophe  # noqa: E402
from pa_lis_reader import read_report  # noqa: E402
from pa_unlisted_collect import needs_scan  # noqa: E402
from pa_unlisted_load import merge_visits, same_place, summary_problem  # noqa: E402


def front(day="03/04/2026", last=3, reason="Renewal, Complaint", extra=""):
    return f"""                         Department of Human Services
 Facility Information
  Name: SAMPLE HOUSE            License #: 12345          License Expiration: 07/11/2027
 Inspection Information
  Type: Full              Notice: Unannounced         BHA Docket #:
  Reason: {reason}                 Exit Conference Date: {day}
 Inspection Dates and Department Representative
  {day} - On-Site:
 Resident Demographic Data as of Inspection Dates
  License Capacity: 50        Residents Served: 44
 Inspections / Reviews
{extra}
{day}                                                  1 of {last}
"""


def finding(number, heading, rule, text, tail):
    return f"""
 {heading}
  {number}. Requirements
  2600.
  {rule}
  Description of Violation
  {text}

  Plan of Correction                           Accept (       - 04/01/2026)
  The home fixed it on 3/5/2026.
  Licensee's Proposed Overall Completion Date: 04/15/2026
  {tail}
"""


PAGE = """SAMPLE HOUSE                                                     12345
{body}
03/04/2026                                                  {n} of 3
"""
A = finding(1, "65a - FS Orientation 1st Day", "65.a. Staff shall have an orientation.", "Staff person A had no orientation.", "Implemented (      - 05/01/2026)")
B = finding(2, "25c4 - Payment Responsibility", "25.c. At a minimum, the contract must specify the following:\n  4. The party responsible.", "The contract for resident      dated        names no payer.", "Not Implemented (    - 05/01/2026)")


def one(text, marks=""):
    return read_report(text, marks)["visits"][0]


def test_reads_every_finding_with_its_rule_and_outcome():
    visit = one("\f".join([front(), PAGE.format(body=A + B, n=2)]))
    assert visit["date"] == "2026-03-04" and visit["scope"] == "Full" and visit["reason"] == "Renewal, Complaint"
    assert [f["code"] for f in visit["findings"]] == ["55 Pa Code \u00a7 2600.65.a", "55 Pa Code \u00a7 2600.25.c.4"]
    assert [f["status"] for f in visit["findings"]] == ["implemented", "not implemented"]
    assert visit["problems"] == []


def test_a_blacked_out_name_is_marked_not_closed_up():
    """Closing the gap would print "The contract for resident dated names no payer" as the state's words."""
    visit = one("\f".join([front(), PAGE.format(body=B, n=2)]))
    assert visit["findings"][0]["text"] == "The contract for resident [redacted] dated [redacted] names no payer."


def test_a_finding_split_over_two_pages_is_one_finding():
    top, bottom = A.split("  Plan of Correction")
    pages = [front(), PAGE.format(body=top, n=2), PAGE.format(body=" 65a - FS Orientation 1st Day (continued)\n  Plan of Correction" + bottom, n=3)]
    visit = one("\f".join(pages), "tto")
    assert len(visit["findings"]) == 1
    assert "continued" not in visit["findings"][0]["text"] and visit["findings"][0]["scanned"]


def test_a_withdrawn_finding_is_left_out():
    """The state took it back, so it is not a citation."""
    withdrawn = finding(2, "42b - Abuse", "42.b. A resident may not be neglected.", "A resident was not helped.", "Withdrawn (   - 05/01/2026)")
    visit = one("\f".join([front(), PAGE.format(body=A + withdrawn, n=2)]))
    assert len(visit["findings"]) == 1 and visit["withdrawn"] == 1


def test_a_file_with_two_visits_gives_two_visits():
    first = [front(), PAGE.format(body=A, n=2)]
    second = [front("04/20/2026"), PAGE.format(body=B, n=2).replace("03/04/2026", "04/20/2026")]
    report = read_report("\f".join(["the Department hereby REVOKES your certificate and issues you a FIRST PROVISIONAL license"] + first + second))
    assert [v["date"] for v in report["visits"]] == ["2026-03-04", "2026-04-20"]
    assert report["letter"] == ["provisional license"]


def test_clean_only_when_the_state_says_so():
    clean = one(front(last=1, extra="  NO DEFICIENCIES FOUND"))
    assert clean["clean"] and not clean["problems"]
    silent = one(front(last=1))
    assert not silent["clean"] and silent["problems"]


def test_an_unreadable_page_is_reported():
    visit = one("\f".join([front(extra="  NO DEFICIENCIES FOUND"), "   "]))
    assert "a page has no readable text" in visit["problems"]


def test_a_summary_cannot_add_a_figure_or_a_charge():
    text = "At 9:30 a.m. two doors were locked in Building B."
    assert summary_problem("Two doors were locked at 9:30 a.m.", "Egress", text) is None
    assert "figure" in summary_problem("Two doors were locked at 9:45 a.m.", "Egress", text)
    assert "abuse" in summary_problem("Locked doors amounted to abuse.", "Egress", text)
    assert summary_problem("Two doors were locked at 9:30 a.m.", "Egress", text, scanned=True) == "figure taken from a scan"
    assert summary_problem("She was locked in.", "Egress", text) == "guessed a pronoun"


def test_a_visit_in_two_letters_is_counted_once():
    base = {"date": "2026-03-04", "file_date": "2026-03-04", "problems": [], "reason": "Renewal", "clean": False}
    item = {"code": "x", "text": "Staff person A had no orientation."}
    more = {"code": "y", "text": "The contract names no payer."}
    merged = merge_visits([{**base, "url": "a", "findings": [item]}, {**base, "url": "b", "findings": [item, more]}])
    assert len(merged) == 1 and len(merged[0]["findings"]) == 2 and merged[0]["other_files"] == ["a"]


def test_a_form_pasted_into_the_homes_answer_is_not_a_finding():
    pasted = A.replace("The home fixed it on 3/5/2026.", "We disagree.\n  1. Requirements\n  2600.\n  65.a. Staff shall have an orientation.")
    visit = one("\f".join([front(), PAGE.format(body=pasted + B, n=2)]))
    assert len(visit["findings"]) == 2 and not visit["problems"]


def test_a_finding_blacked_out_whole_still_counts():
    """The state cited the rule. Only its words are hidden."""
    visit = one("\f".join([front(), PAGE.format(body=finding(1, "17 - Record Confidentiality", "17. Records shall be confidential.", "", "Implemented (  - 05/01/2026)"), n=2)]))
    assert len(visit["findings"]) == 1 and visit["findings"][0]["text"] == "" and not visit["problems"]


def test_a_list_item_is_not_taken_for_the_rule_number():
    hospice = finding(1, "29 - Hospice Care", "1. The home shall keep a hospice plan.", "No hospice plan was on file.", "Implemented (  - 05/01/2026)")
    visit = one("\f".join([front(), PAGE.format(body=hospice, n=2)]))
    assert visit["findings"][0]["code"].endswith("2600.29") and not visit["problems"]


def test_a_picture_with_a_few_typed_words_is_scanned():
    """Judged as text, these pages showed 20 findings as none."""
    assert needs_scan("   Not Implemented (   - 11/18/24)\nLicensee's Proposed Date for POC Implementation\n")
    assert needs_scan("MNOPQRQMSPN TR " * 60)
    assert not needs_scan("The home shall follow the directions of the prescriber. " * 15)


def test_an_address_scanned_with_a_7_for_a_1_still_matches():
    assert same_place("4755 ROXBURY DRIVE, ERIE, PA 16506", "4155 Roxbury Drive", "16506")
    assert not same_place("12 MAIN STREET, YORK, PA 17401", "4155 Roxbury Drive", "16506")


def test_apostrophes_leave_the_address():
    """The state's site answers 403 to them, so 62 licensed homes were never read."""
    assert without_apostrophe("x?id=1&facilityName=MARY'S PLACE") == "x?id=1&facilityName=MARYS PLACE"


def outcome(tail, heading="65a - FS Orientation 1st Day", text="Staff person A had no orientation."):
    return one("\f".join([front(), PAGE.format(body=finding(1, heading, "65.a. Staff shall have an orientation.", text, tail), n=2)]))["findings"][0]


def test_the_states_mark_reads_through_scan_noise():
    assert outcome("Licensee's Proposed Date for POC Implementation      Not Implemented fj-  5/31/24)")["status"] == "not implemented"
    assert outcome("Not Implemented (GBS 06/2024)")["status"] == "not implemented"
    assert outcome("Implemented Bs 212024")["status"] == "implemented"
    assert outcome("This was done and implemented as of 05/06/2024:\n  Not Implemented 5/31/24)")["status"] == "not implemented"
    assert outcome("new steps were\n  implemented on 05/08/2024")["status"] != "not implemented"


def test_a_repeat_needs_only_the_date():
    assert outcome("", text="No orientation was held.\n  Repeat 10/22/22")["repeat"]
    assert not outcome("", text="Staff will repeat the training.")["repeat"]


def test_an_item_range_is_not_part_of_the_rule_number():
    assert outcome("", heading="141a 1-10 Medical Evaluation Information")["title"] == "Medical Evaluation Information"
    assert outcome("", heading="101o - Linens")["title"] == outcome("", heading="1010 - Linens")["title"] == "Linens"


def test_a_summary_cannot_add_time_or_talk_about_the_text():
    text = "The resident fell at 7:50 PM and was sent out."
    assert summary_problem("A resident fell and was sent out days later.", "Abuse", text)
    assert summary_problem("The text does not say what was ordered for a resident.", "Abuse", text)
    assert summary_problem("A resident's contract dated was not signed.", "Contract", text)
    assert summary_problem("A resident fell and was sent out.", "Abuse", text) is None


def test_the_rules_own_figures_may_be_used():
    rule = "Hot water may not exceed 120\u00b0F. A photograph must be no more than 2 years old."
    assert summary_problem("Hot water measured 130 degrees, above the 120-degree limit.", "Water", "Hot water measured 130 degrees.") is not None
    assert summary_problem("Hot water measured 130 degrees, above the 120-degree limit.", "Water", "Hot water measured 130 degrees.", rule=rule) is None
    assert summary_problem("Drills in 2024 used one exit.", "Drills", "Drills on 5/16/24 used one exit.") is None
    assert summary_problem("After a resident died, no refund was paid.", "Refund", "The resident ceased to breathe. No refund was paid.") is None


def test_two_findings_under_one_heading_keep_title_and_status():
    first = finding(1, "42b - Abuse", "42.b. A resident may not be abused.", "Money was missing.", "Plan of Correction\n  Training was held.\n      Implemented         - 09/05/2025)")
    second = finding(2, "", "42.b. A resident may not be abused.", "A card was used.", "Plan of Correction\n  Training was held.\n      Not Implemented (    - 09/05/2025)")
    found = one("\f".join([front(), PAGE.format(body=first + "\n" + second, n=2)]))["findings"]
    assert [(f["title"], f["status"]) for f in found] == [("Abuse", "implemented"), ("Abuse", "not implemented")]
