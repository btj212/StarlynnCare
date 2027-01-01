"""South Dakota's list and report PDFs, as the loader reads them.

The words below are the state's own, cut down. People's names are made up.
"""

import sys
import textwrap
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

from new_state_records import problems  # noqa: E402
from state_source import SourceError  # noqa: E402
from states_online import sd  # noqa: E402

CRYSTAL, READ_SCAN = "Powered By Crystal", "Adobe Acrobat (64-bit) 26 Paper Capture Plug-in"


def center(name, survey="", complaint="", note=""):
    def links(files):
        return "".join(f'<li><a href="/media/abc12345/{file}">{day} Report</a></li>' for day, file in files)

    return (
        f"<tr><td><h5>{name}</h5>{note}</td><td><ul>{links(survey)}</ul></td><td><ul>{links(complaint)}</ul></td></tr>"
    )


def listing(*rows, heading="Complaint Survey Report"):
    """The state's page: one table for each city. Filler keeps it at a believable length."""
    head = f"<tr><th>Facility</th><th>Survey Inspection Report</th><th>{heading}</th></tr>"
    filler = "".join(center(f"Filler {number}") for number in range(100))
    return f"<section><h4>Aberdeen</h4><div><table>{head}{''.join(rows)}{filler}</table></div></section>"


def words(*rows):
    """(left, top, text) rows as the separate words a PDF holds."""
    found = []
    for left, top, text in rows:
        for word in text.split():
            found.append((float(left), float(top), word))
            left += 4.5 * len(word) + 3
    return found


def form(*body, day="10/24/2024", mark="C", city="ABERDEEN, SD 57401"):
    """One page of the state's Statement of Deficiencies."""
    return words(
        (520, 19, "10/31/2024"),
        (18, 50, "South Dakota Department of Health"),
        (531, 78, mark), (520, 90, day), (180, 90, "46859"),
        (18, 118, "ANGELHAUS"), (240, 110, "STREET ADDRESS, CITY, STATE, ZIP CODE"),
        (244, 124, "1717 E MELGAARD RD"), (244, 133, city),
        (33, 158, "PREFIX"), (304, 158, "PREFIX"), (38, 166, "TAG"), (309, 166, "TAG"), (420, 173, "DEFICIENCY)"),
        *body,
        (18, 678, "LABORATORY DIRECTOR'S OR PROVIDER/SUPPLIER REPRESENTATIVE'S SIGNATURE"),
        (21, 690, "Jane Sample"), (18, 706, "STATE FORM"),
    )


def statement(*surveys, top=216):
    rows = []
    for kind, ending in surveys:
        for line in (f"A {kind} survey for compliance with the", "Administrative Rules of South Dakota, was", *textwrap.wrap(ending, 45)):
            rows.append((66, top, line))
            top += 12
        top += 12
    return rows


TAG_000 = [(42, 194, "S 000 Compliance Statement"), (298, 194, "S 000")]
CITED = form(
    *TAG_000,
    *statement(
        ("licensure", "10/24/24. Angelhaus was found not in compliance with: S105 and S201 ."),
        ("complaint", "10/24/24. Angelhaus was found not in compliance with: S201."),
    ),
    (42, 326, "S 105 44:70:02:06 Food Service"), (298, 326, "S 105"),
    (66, 344, "The facility shall meet the safety procedures."),
    (66, 368, "This Administrative Rule of South Dakota is not"),
    (66, 380, "met as evidenced by:"),
    (66, 392, "Based on observation, the provider failed to"),
    (338, 344, "The freezer was replaced by Mr. Sample."),
)
CITED_NEXT = form(
    (40, 192, "S 105 Continued From page 1"), (298, 192, "S 105"),
    (66, 216, "keep food cold, as Ms. Example confirmed."),
    (42, 260, "S 201 44:70:03:02 General Fire Safety"), (298, 260, "S 201"),
    (66, 284, "Each facility must be safe."),
    (66, 308, "This Administrative Rule of South Dakota is not"),
    (66, 320, "met as evidenced by:"),
    (66, 332, "Based on testing, the door did not close."),
)


def report(monkeypatch, maker, *pages):
    monkeypatch.setattr(sd, "read_pdf", lambda body: (maker, list(pages)))
    return sd.parse_report(b"%PDF")


def visit(monkeypatch, maker, *pages, day=date(2024, 10, 24), file="10-24-24_aberdeen_angelhaus_r.pdf", columns=("survey",)):
    listed = {"date": day, "url": f"{sd.SITE}/media/abc12345/{file}", "columns": list(columns)}
    return sd.make_visit(listed, report(monkeypatch, maker, *pages))


def load(monkeypatch, pdfs, survey=(), complaint=()):
    """Read one home whose files hold the given (maker, pages)."""
    page = listing(center("Angelhaus", survey, complaint))

    class Source:
        def text(self, url):
            return page

        def fetch(self, url):
            return url.rsplit("/", 1)[1].encode()

    monkeypatch.setattr(sd, "read_pdf", lambda body: pdfs[body.decode()])
    home = next(home for home in sd.roster(Source()) if home.name == "Angelhaus")
    return sd.read_home(Source(), home)


# ---------------------------------------------------------------- the list


def test_a_center_the_state_marks_closed_is_not_shown_as_a_choice():
    rows = center("Angelhaus"), center("Old Manor", note="<p>Currently Closed</p>")
    names = [home.name for home, _ in sd.parse_list(listing(*rows))]
    assert "Angelhaus" in names and "Old Manor" not in names


def test_a_changed_list_stops_the_load():
    """If the columns move, a routine visit would be shown as a complaint."""
    with pytest.raises(SourceError, match="unknown layout"):
        sd.parse_list(listing(center("Angelhaus"), heading="Survey Type"))
    with pytest.raises(SourceError, match="only"):
        sd.parse_list("<html></html>")


def test_one_file_in_both_columns_is_one_report():
    file = [("2025/11/06", "11-06-25_aberdeen_angelhaus_r-c.pdf")]
    _, reports = sd.parse_list(listing(center("Angelhaus", file, file)))[0]
    assert [one["columns"] for one in reports] == [["survey", "complaint"]]


# ---------------------------------------------------------------- digital reports


def test_the_rule_is_never_shown_as_what_the_surveyor_found(monkeypatch):
    first, second = visit(monkeypatch, CRYSTAL, CITED, CITED_NEXT).citations
    assert (first.code, second.code) == ("S105", "S201")
    assert first.description == "44:70:02:06 Food Service\n\nThe facility shall meet the safety procedures."
    assert first.narrative.startswith("Based on observation, the provider failed to keep food cold")
    assert second.narrative == "Based on testing, the door did not close."


def test_the_homes_reply_and_peoples_names_stay_out(monkeypatch):
    """The right half is the home's plan, not the state's finding."""
    text = str(visit(monkeypatch, CRYSTAL, CITED, CITED_NEXT))
    assert "freezer" not in text and "Jane" not in text and "Example" not in text and "Sample" not in text


def test_a_combined_survey_keeps_each_result_apart(monkeypatch):
    """One cited rule came from the complaint, the other did not."""
    found = visit(monkeypatch, CRYSTAL, CITED, CITED_NEXT, columns=("survey", "complaint"))
    assert found.visit_type == "Licensure and complaint survey" and found.is_complaint
    assert found.citation_count == 2 and found.raw["outcome"] == "Found not in compliance"
    assert [one["cited"] for one in found.raw["surveys"]] == [["S105", "S201"], ["S201"]]


def test_a_clean_complaint_visit_counts_zero(monkeypatch):
    page = form(*TAG_000, *statement(("complaint", "10/24/24. Angelhaus was found in compliance.")))
    found = visit(monkeypatch, CRYSTAL, page, columns=("complaint",))
    assert (found.visit_type, found.is_complaint, found.citation_count) == ("Complaint survey", True, 0)
    assert found.raw["outcome"] == "Found in compliance" and "Angelhaus was found in compliance." in found.narrative


def test_no_stated_result_is_not_zero(monkeypatch):
    page = form(*TAG_000, *statement(("licensure", "10/24/24. There were no residents.")))
    assert visit(monkeypatch, CRYSTAL, page).citation_count is None


def test_a_compliant_survey_is_a_complaint_survey(monkeypatch):
    """The state's own typing error hid a complaint at one home."""
    page = form(*TAG_000, *statement(("compliant", "6/4/26. Angelhaus was found in compliance.")))
    assert visit(monkeypatch, CRYSTAL, page).is_complaint


def test_the_newer_form_prints_the_same_rule_under_a_longer_tag(monkeypatch):
    """S0173 and S173 are one rule. Shown as two, a repeat would be missed."""
    page = form(
        (10, 194, "S0000 S0000 Compliance Statement"), (284, 194, "S0000"),
        *statement(("licensure", "11/5/26. Angelhaus was found not in compliance with: S173")),
        (10, 290, "S0173 S0173 Occupant Protection"), (298, 290, "S0173"),
        (64, 310, "CFR(s): 44:70:02:17(8-9)"), (64, 330, "The facility shall store oxygen safely."),
        (64, 350, "This LICENSURE REQUIREMENT is NOT MET as"), (64, 360, "evidenced by:"),
        (64, 380, "Based on observation, four cylinders stood free."),
    )
    cite, = visit(monkeypatch, "PDFreactor 12.6.1", page).citations
    assert cite.code == "S173"
    assert cite.description == "44:70:02:17(8-9) Occupant Protection\n\nThe facility shall store oxygen safely."


# ---------------------------------------------------------------- scans


def test_a_read_scan_gives_rules_but_none_of_its_sentences(monkeypatch):
    """Its text turns 10/6/26 into 10I6126. Shown as the state's words, that would be a false record."""
    found = visit(monkeypatch, READ_SCAN, CITED, CITED_NEXT)
    assert [(cite.code, cite.description, cite.narrative) for cite in found.citations] == [
        ("S105", "44:70:02:06 Food Service", None),
        ("S201", "44:70:03:02 General Fire Safety", None),
    ]
    assert found.narrative is None and found.citation_count == 2


def test_a_read_scan_whose_two_lists_of_rules_differ_cites_none(monkeypatch):
    """A misread tag would pin a rule on a home that it did not break."""
    misread = [(left, top, {"201": "281"}.get(text, text)) for left, top, text in CITED_NEXT]
    found = visit(monkeypatch, READ_SCAN, CITED, misread)
    assert found.citations == [] and found.citation_count is None
    assert found.raw["rules_unconfirmed"] and "outcome" not in found.raw


def test_a_misread_rule_title_leaves_the_number():
    assert sd.clean_title("44:70:01 :07 Reports To The Department") == "44:70:01:07 Reports To The Department"
    assert sd.clean_title("44:70:02:17(1-2) 0ccupant Pr0tection") == "44:70:02:17(1-2)"


def test_a_scan_is_a_visit_with_an_unknown_count(monkeypatch):
    found = visit(monkeypatch, "PDFTron PDFNet, V9.10785", [], columns=("survey", "complaint"))
    assert (found.visit_type, found.is_complaint, found.citation_count) == ("Survey inspection and complaint survey", True, None)
    assert found.raw["document"] == "scan"


def test_half_a_report_is_not_read(monkeypatch):
    """With one page a picture, the citations on it would go missing without a word."""
    assert report(monkeypatch, CRYSTAL, CITED, [])["form"] == "scan"


def test_a_federal_nursing_home_form_is_left_out(monkeypatch):
    page = words((18, 20, "DEPARTMENT OF HEALTH AND HUMAN SERVICES CENTERS FOR MEDICARE & MEDICAID SERVICES")) + CITED
    assert report(monkeypatch, CRYSTAL, page)["form"] == "nursing home"


# ---------------------------------------------------------------- dates and doubles


def test_the_forms_date_beats_a_wrong_link(monkeypatch):
    """Herreid's link says September 25. The form, and the file's name, say September 15."""
    page = form(*TAG_000, *statement(("licensure", "9/15/26. Angelhaus was found in compliance.")), day="09/15/2026")
    found = visit(monkeypatch, READ_SCAN, page, day=date(2026, 9, 25), file="09-15-26_herreid_gss-herreid_r-c.pdf")
    assert found.visit_date == date(2026, 9, 15) and found.raw["listed_date"] == "2026-09-25"


def test_a_single_misread_date_does_not_move_a_visit(monkeypatch):
    page = form(*TAG_000, *statement(("licensure", "Angelhaus was found in compliance.")), day="10/24/2021")
    assert visit(monkeypatch, READ_SCAN, page).visit_date == date(2024, 10, 24)


def test_one_survey_filed_as_routine_and_as_complaint_is_one_visit(monkeypatch):
    """The state files the same form twice. Two visits would double the home's citations."""
    names = "10-24-24_aberdeen_angelhaus_r.pdf", "10-24-24_aberdeen_angelhaus_c.pdf"
    home = load(
        monkeypatch, dict.fromkeys(names, (CRYSTAL, [CITED, CITED_NEXT])),
        survey=[("2024/10/24", names[0])], complaint=[("2024/10/24", names[1])],
    )
    only, = home.visits
    assert only.citation_count == 2 and only.raw["listed_under"] == ["complaint", "survey"]
    assert (home.street, home.zip) == ("1717 E MELGAARD RD", "57401")
    assert home.visits_complete and problems(home, date(2027, 1, 1)) == []


def test_a_report_from_another_city_stops_the_home(monkeypatch):
    name = "10-24-24_aberdeen_angelhaus_r.pdf"
    page = form(*TAG_000, *statement(("licensure", "Angelhaus was found in compliance.")), city="HURON, SD 57350")
    with pytest.raises(SourceError, match="HURON"):
        load(monkeypatch, {name: (CRYSTAL, [page])}, survey=[("2024/10/24", name)])


def test_another_homes_report_is_left_out(monkeypatch):
    """The state lists Courtyard Villa's survey under Good Samaritan Society Miller."""
    miller = sd.Home("x", "Good Samaritan Society Miller ALC", "Miller", "", "", "")
    assert sd.other_home(miller, "08-12-26_miller_courtyard-villa-assisted-living-center_r-c")
    assert sd.other_home(miller, "COURTYARD VILLA ASSISTED LIVING CENTER")
    for own in ("02-20-26_miller_gss-miller-alc_r", "07132024_miller_-good-samaritan-society-miller-alc", "GOOD SAMARITAN SOCIETY - MILLER ALC"):
        assert not sd.other_home(miller, own)
    files = "10-24-24_aberdeen_old-manor_r.pdf", "10-24-24_aberdeen_angelhaus_c.pdf"
    scan = ("PDFTron PDFNet, V9.10785", [[]])
    home = load(monkeypatch, dict.fromkeys(files, scan), [("2024/10/24", files[0])], [("2024/10/24", files[1])])
    assert [visit.source_url.rsplit("/", 1)[1] for visit in home.visits] == [files[1]]


def test_a_former_name_is_the_same_home():
    """Elder Inn's forms carry Daybreak Village's state id. Left out, its complaints would vanish."""
    home = sd.Home("winner-daybreak-village-inc", "Daybreak Village, Inc", "Winner", "", "", "")
    assert not sd.other_home(home, "03282024_winner_-elder-inn_c")


@pytest.mark.parametrize("read", ["1717E MELGAARD", "1306TH"])
def test_a_read_scans_run_together_address_is_not_shown(monkeypatch, read):
    """130 6TH ST came out as 1306TH ST on every page of one report."""
    name = "10-24-24_aberdeen_angelhaus_r.pdf"
    joined = [(left, top, {"1717": read}.get(text, text)) for left, top, text in CITED if (text, top) != ("E", 124.0)]
    home = load(monkeypatch, {name: (READ_SCAN, [joined, joined])}, survey=[("2024/10/24", name)])
    assert home.street is None


def test_a_lost_not_does_not_clear_a_home():
    """A scan that reads "not" as "noi" must not turn a failed complaint survey into a clean one."""
    text = "A complaint survey for compliance with the rules was conducted. Angelhaus was found noi in compliance."
    assert sd.surveys_in(text)[0]["result"] is None
