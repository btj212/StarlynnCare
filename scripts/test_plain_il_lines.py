"""Illinois code-written summaries must name the cited rule.

Why: after the 2026-12-16 recount, an Illinois citation row holds the clean
section in `code` and the raw spreadsheet piece in `description` ("5000 V",
"4010-6000-6010-2"). finding_text drops those short pieces as unusable prose,
so 700 cited visits would have been summarized as "No citation was recorded":
a clean record the state file does not support. A visit whose count the
recount could not read must not say "no citation" either.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))

import plain_visit_summaries as p  # noqa: E402


def _summary(rows, def_count=1):
    visit = {
        "state": "IL", "inspection_type": "complaint", "is_complaint": True,
        "current": None, "publishable": True, "narrative": "", "comments": "",
        "outcome": "", "def_count": def_count, "findings": rows,
    }
    action, summary = p.plan_visit(visit)
    assert action == "write"
    return summary


def test_bare_fragment_is_a_citation():
    s = _summary([{"code": "295.5000", "description": "5000 V", "inspector_narrative": None}])
    assert "295.5000" in s
    assert "No citation was recorded" not in s


def test_shared_list_names_each_row_once():
    rows = [
        {"code": c, "description": "4010-6000-6010-2", "inspector_narrative": None}
        for c in ("295.4010", "295.6000", "295.6010")
    ]
    s = _summary(rows)
    for code in ("295.4010", "295.6000", "295.6010"):
        assert s.count(code) == 1, s


def test_full_line_keeps_type_and_fine():
    s = _summary([{
        "code": "295.6000",
        "description": "295.6000a)13) - Type 1 Violation - $1000",
        "inspector_narrative": None,
    }])
    assert "Type 1" in s and "$1,000" in s


def test_level_from_a_heading_is_named():
    # Summit of Uptown, 2025-10-16: "Type 1 Violations" is a line above the
    # rules, so neither row's own text holds it.
    rows = [
        {"code": "295.2000", "description": "197812 - 295.2000a) - $1000.00", "inspector_narrative": None,
         "state_severity_raw": "Type 1"},
        {"code": "295.4060", "description": "295.4060c) - $1000.00", "inspector_narrative": None,
         "state_severity_raw": "Type 1"},
    ]
    s = _summary(rows, def_count=2)
    assert "(295.2000) as a Type 1 violation with a $1,000 fine" in s
    assert "(295.4060) as a Type 1 violation with a $1,000 fine" in s


def test_two_levels_on_one_line_stay_with_their_rules():
    # Burr Ridge Senior Living, 2025: the summary gave both rules Type 2.
    line = "295.4010-2 and 295.6000-3"
    s = _summary([
        {"code": "295.4010", "description": line, "inspector_narrative": None, "state_severity_raw": "Type 2"},
        {"code": "295.6000", "description": line, "inspector_narrative": None, "state_severity_raw": "Type 3"},
    ], def_count=2)
    assert "(295.4010) as a Type 2 violation" in s
    assert "(295.6000) as a Type 3 violation" in s


def test_the_lines_own_level_is_not_repeated():
    s = _summary([{"code": "295.4010", "description": "295.4010 T2, $500", "inspector_narrative": None,
                   "state_severity_raw": "Type 2"}])
    assert s.count("Type 2") == 1


def test_unknown_count_is_not_a_clean_claim():
    s = _summary([], def_count=None)
    assert "No citation was recorded" not in s
    assert "unclear" in s


def test_zero_count_says_no_citation():
    s = _summary([], def_count=0)
    assert "No citation was recorded" in s


def test_most_serious_citation_is_listed_first():
    # Peoria Bickford Cottage, 2026-05-05: three Type 1 findings were behind
    # two Type 2 lines, and only four of five fit in the summary.
    rows = [
        {"code": "295.4010", "description": "295.4010, repeat T2, $1,000", "inspector_narrative": None},
        {"code": "295.6010", "description": "295.6010, repeat T2, $1,000", "inspector_narrative": None},
        {"code": "295.9005", "description": "295.9005, T1, $2,000", "inspector_narrative": None},
        {"code": "295.5000", "description": "295.5000, repeat T1, $5,000", "inspector_narrative": None},
        {"code": "295.6000", "description": "295.6000, repeat T1, $5,000", "inspector_narrative": None},
    ]
    s = _summary(rows)
    assert s.index("295.5000") < s.index("295.4010")
    for code in ("295.5000", "295.6000", "295.9005"):
        assert code in s, s
