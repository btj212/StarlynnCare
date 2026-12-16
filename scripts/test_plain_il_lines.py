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
