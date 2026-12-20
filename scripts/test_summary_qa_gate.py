#!/usr/bin/env python3
"""Summary QA gate, code-written facts, drafts, promote, and undo (no DB, no network, no model).

Why these matter: families read narrative_summary as the state's own record. The Dec 13 2026
Washington run stored the runner's date as the visit date and called every NULL-type visit
"routine". CMS rule text was summarized as if it were findings. These tests pin that the gate
refuses those patterns, that code (not the model) writes dates, counts, visit types, and
rule-only summaries, and that nothing reaches the live column except a passing, unchanged,
version-stamped draft that can be undone by version.

Run: python3 -m pytest -q scripts/test_summary_qa_gate.py
"""

from __future__ import annotations

import copy
import json
import re
import sqlite3
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scrapers"))

# Same stubs as PR #278's test_summarize_prompts.py: the module imports these at top level.
for _name in ("anthropic", "psycopg"):
    if _name not in sys.modules:
        try:
            __import__(_name)
        except ImportError:
            sys.modules[_name] = types.ModuleType(_name)
try:
    import dotenv  # noqa: F401
except ImportError:
    _d = types.ModuleType("dotenv")
    _d.load_dotenv = lambda *a, **k: None
    sys.modules["dotenv"] = _d
if not hasattr(sys.modules["anthropic"], "Anthropic"):
    sys.modules["anthropic"].Anthropic = object

import _summary_qa_gate as gate  # noqa: E402
import summarize_inspections as si  # noqa: E402

FIXTURES = ROOT / "scrapers" / "fixtures" / "summary_gate"
WA_ROWS = json.loads((FIXTURES / "wa_dec13_pattern.json").read_text())["rows"]
F600 = json.loads((FIXTURES / "rule_only_f600.json").read_text())
VERBS = json.loads((FIXTURES / "rule_only_verbs.json").read_text())


def _record(raw: dict) -> dict:
    rec = copy.deepcopy(raw)
    rec["narrative"] = si.clean_narrative(rec["raw_narrative"])
    return rec


def _row(**over) -> dict:
    base = {
        "inspection_date": "2026-09-04",
        "inspection_type": None,
        "state_code": "WA",
        "source_agency": "WA-DSHS",
        "total_deficiency_count": 2,
        "deficiency_codes": [],
        "source_text": "Based on observation, the facility failed to label two medications.",
        "facility_name": "Fixture Home",
    }
    base.update(over)
    return base


# --- fake model ---------------------------------------------------------------


class FakeClient:
    """Counts model calls. Returns a fixed observation text."""

    def __init__(self, text: str = "The facility did not label two medications.") -> None:
        self.text = text
        self.calls: list[dict] = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return types.SimpleNamespace(
            content=[types.SimpleNamespace(text=self.text)],
            usage=types.SimpleNamespace(input_tokens=100, output_tokens=20),
        )


# --- fake database ------------------------------------------------------------


class _UndefinedTable(Exception):
    sqlstate = "42P01"


class FakeDB:
    """Answers the summarizer's SELECTs from fixture records and logs every write.

    table="missing" raises like Postgres on a missing inspection_summary_drafts;
    table="down" lets the first connection (the read) succeed and refuses the rest.
    """

    def __init__(self, records: list[dict], *, drafts: list[tuple] | None = None, table: str = "ok"):
        self.records = {r["id"]: r for r in records}
        self.drafts = drafts or []
        self.table = table
        self.connections = 0
        self.statements: list[tuple[str, object]] = []
        self.commits = 0

    def writes(self, prefix: str) -> list[tuple[str, object]]:
        return [(sql, p) for sql, p in self.statements if sql.lstrip().upper().startswith(prefix)]

    def live_writes(self) -> list[tuple[str, object]]:
        return [(sql, p) for sql, p in self.statements if re.match(r"\s*UPDATE\s+inspections\s", sql, re.I)]

    def connect(self, _url):
        self.connections += 1
        if self.table == "down" and self.connections > 1:
            raise ConnectionError("database unreachable")
        return _Conn(self)


class _Conn:
    def __init__(self, db: FakeDB) -> None:
        self.db = db

    def cursor(self):
        return _Cursor(self.db)

    def commit(self):
        self.db.commits += 1

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _Cursor:
    def __init__(self, db: FakeDB) -> None:
        self.db = db
        self.result: list = []
        self.rowcount = 0

    def execute(self, sql, params=None):
        self.db.statements.append((sql, params))
        flat = " ".join(sql.split())
        self.rowcount = 0
        if flat.startswith("UPDATE inspections "):
            rec = self.db.records.get(str(params["id"]))
            if rec is not None and ("narrative_summary IS NULL" not in flat or rec["current_summary"] is None):
                rec["current_summary"] = params["summary"]
                self.rowcount = 1
            return
        if flat.startswith(("UPDATE inspection_summary_drafts", "INSERT INTO inspection_summary_drafts")):
            if self.db.table == "missing":
                raise _UndefinedTable('relation "inspection_summary_drafts" does not exist')
            self.rowcount = 1
            return
        if "FROM inspection_summary_drafts" in flat:
            self.result = [d for d in self.db.drafts if d[3] == params[0]]
        elif flat.startswith("SELECT inspection_id, COALESCE(code, ftag)"):
            wanted = {str(i) for i in params[0]}
            self.result = [
                (
                    rid, d["code"], d["description"], d["inspector_narrative"],
                    d.get("id"), d.get("cited_date"),
                )
                for rid, rec in self.db.records.items() if rid in wanted
                for d in rec["deficiencies"]
            ]
        elif "FROM inspections i" in flat:
            rows = list(self.db.records.values())
            if "i.id = ANY" in flat:
                wanted = {str(i) for i in params[0]}
                rows = [r for r in rows if r["id"] in wanted]
            elif "narrative_summary IS NULL" in flat:
                rows = [r for r in rows if r["current_summary"] is None]
            self.result = [
                (
                    r["id"], r["inspection_type"], r["is_complaint"], r["outcome"], r["raw_narrative"],
                    r["facility_name"], r["state_code"], r["holds_sdc"], r["total_deficiency_count"],
                    r["inspection_date"], r["penalty"], r["source_agency"], r["current_summary"],
                    r["facility_id"],
                )
                for r in rows
            ]
        else:
            raise AssertionError(f"unexpected SQL: {flat[:80]}")

    def fetchall(self):
        return self.result

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _wa_records() -> list[dict]:
    return [copy.deepcopy(row["record"]) for row in WA_ROWS]


# --- gate: the brief's concrete cases -------------------------------------------


def test_date_must_be_the_stored_inspection_date() -> None:
    text = "The inspection on December 14, 2026 found the facility did not label two medications."
    assert "DATE" in gate.check(text, _row(inspection_date="2026-09-04")).codes
    assert "DATE" not in gate.check(text, _row(inspection_date="2026-12-14")).codes


def test_visit_type_word_needs_the_record() -> None:
    text = "During a routine inspection the facility did not label two medications."
    assert "TYPE" in gate.check(text, _row(inspection_type=None)).codes
    assert "TYPE" in gate.check(text, _row(inspection_type="Annual")).codes
    assert "TYPE" not in gate.check(text, _row(inspection_type="Routine survey")).codes


def test_count_and_codes_must_match_the_record() -> None:
    text = "Inspectors cited 3 deficiencies about how medications were labeled."
    assert "COUNT" in gate.check(text, _row(total_deficiency_count=2)).codes
    assert "COUNT" not in gate.check(text, _row(total_deficiency_count=3)).codes
    dated = "The visit on September 4, 2026 found violations in how medications were labeled."
    assert "COUNT" not in gate.check(dated, _row(total_deficiency_count=2)).codes
    tagged = "The record lists F0689 for how medications were labeled at the home."
    assert "COUNT" in gate.check(tagged, _row(deficiency_codes=["F0880"])).codes
    assert "COUNT" not in gate.check(tagged, _row(deficiency_codes=["F689"])).codes


def test_clean_record_is_banned_and_a_clean_claim() -> None:
    codes = gate.check("This home has a clean record.", _row(total_deficiency_count=1)).codes
    assert "BANNED" in codes and "CLEAN_CLAIM" in codes


def _quoting(quote: str, **over) -> tuple[str, dict]:
    """A summary that quotes the source word for word, and a row whose source says it."""
    source = f"{quote} The facility failed to label two medications."
    text = f'The report says "{quote}" The facility did not label two medications.'
    return text, _row(source_text=source, **over)


def test_quoting_the_source_does_not_excuse_model_text() -> None:
    """A quote is still our sentence on the page. Only the template's stored rule titles are exempt."""
    probes = (
        ("Maria Lopez, the caregiver, left the cart open.", {}, "NAMES"),
        ("Resident Carter said the cart was open.", {}, "NAMES"),
        ("Nothing of concern was noted.", {"total_deficiency_count": 2}, "REASSURANCE"),
        ("This is the best kitchen.", {}, "BANNED"),
        ("The home is rated 5 stars.", {}, "BANNED"),
        ("The state requires training.", {"source_agency": "CMS"}, "AGENCY"),
        ("On August 1, 2026 staff checked the cart.", {}, "DATE"),
        ("A routine visit was made.", {}, "TYPE"),
        ("Inspectors found 3 deficiencies.", {}, "COUNT"),
    )
    for quote, over, code in probes:
        text, row = _quoting(quote, **over)
        assert code in gate.check(text, row).codes, quote
        assert code in gate.check(text, {**row, "written_by": "model"}).codes, quote


def test_template_exemption_is_only_for_stored_rule_titles() -> None:
    rule = "Timely report suspected abuse, neglect, or theft and report the results of the investigation to proper authorities."
    row = _row(source_agency="CMS", total_deficiency_count=1, deficiency_codes=["F0609"],
               deficiency_rules=[("F0609", rule)], source_text="0609: " + rule, written_by="template")
    titled = f'This inspection is dated September 4, 2026. The record shows 1 cited deficiency. Rules cited: F0609 ("{rule}").'
    assert gate.check(titled, row).passed, gate.check(titled, row).reasons
    other = titled.replace(rule, "A routine visit by the state found the results of the investigation.")
    codes = gate.check(other, {**row, "source_text": row["source_text"] + " A routine visit by the state found the results of the investigation."}).codes
    assert "TYPE" in codes and "AGENCY" in codes
    assert "TYPE" in gate.check(titled, {**row, "written_by": "model"}).codes


def test_names_and_banned_words_are_never_exempt_in_the_template() -> None:
    for rule, code in (
        ("Honor the resident's right to a safe, clean, comfortable and homelike environment.", "BANNED"),
        ("Develop and implement Discharge Planning Process requirements.", "NAMES"),
    ):
        row = _row(source_agency="CMS", total_deficiency_count=1, deficiency_rules=[("F0584", rule)],
                   source_text="0584: " + rule, written_by="template")
        text = f'This inspection is dated September 4, 2026. The record shows 1 cited deficiency. Rules cited: F0584 ("{rule}").'
        assert code in gate.check(text, row).codes, rule


def test_a_title_with_a_banned_word_is_printed_as_its_code_only() -> None:
    rule = "Honor the resident's right to a safe, clean, comfortable and homelike environment."
    rec = _record(F600["record"])
    rec["raw_narrative"] = rec["narrative"] = "0584: " + rule
    rec["deficiencies"] = [{"code": "F0584", "description": rule, "inspector_narrative": None}]
    client = FakeClient()
    draft = si.draft_for(rec, client, dry_run=False)
    assert client.calls == [] and draft["path"] == "rule_only"
    assert draft["titles_withheld"] == ["F0584"]
    assert "Rules cited: F0584." in draft["summary"] and "safe" not in draft["summary"]
    assert draft["gate"]["passed"], draft["gate"]["reasons"]


def test_home_name_is_not_a_banned_word() -> None:
    """MEMORY.md 2026-12-03: "Best Choice" is a home's name, not the banned word."""
    text = "Best Choice Home did not label two medications during the visit."
    assert "BANNED" not in gate.check(text, _row(facility_name="Best Choice Home")).codes


def test_cms_record_is_not_a_state_report() -> None:
    text = "The full inspection report from Washington DSHS describes medication labels."
    assert "AGENCY" in gate.check(text, _row(source_agency="CMS")).codes
    assert "AGENCY" not in gate.check(text, _row(source_agency="WA-DSHS")).codes


def test_person_names_are_held() -> None:
    text = "Maria Lopez did not label two medications for a resident."
    assert "NAMES" in gate.check(text, _row()).codes
    surname = _row(source_text="Surveyor Alvarez observed the medication cart unlocked.")
    assert "NAMES" in gate.check("Alvarez observed that the medication cart was unlocked.", surname).codes


def test_empty_and_length() -> None:
    assert gate.check("", _row()).codes == ["EMPTY"]
    assert "LENGTH" in gate.check("Short text.", _row()).codes
    assert "LENGTH" in gate.check("The facility did not label medications. " * 40, _row()).codes


def test_date_without_a_year_or_off_the_record_is_held() -> None:
    """A bare "September 4" has no year a family can trust; any other date is not this visit."""
    row = _row(inspection_date="2026-09-04")
    for text in (
        "On September 4 the facility did not label two medications.",
        "On the 4th of September the facility did not label two medications.",
        "On September 5, 2026 the facility did not label two medications.",
        "In October 2026 the facility did not label two medications.",
        "On 9/5/2026 the facility did not label two medications.",
    ):
        assert "DATE" in gate.check(text, row).codes, text
    stored = "This inspection is dated September 4, 2026. The facility did not label two medications."
    assert "DATE" not in gate.check(stored, row).codes
    in_source = _row(source_text="On August 1, 2026 a resident fell in the dining room.")
    assert "DATE" in gate.check("On August 1, 2026 a resident fell in the dining room.", in_source).codes


def test_visit_type_synonyms_are_held_when_no_type_is_on_record() -> None:
    """With inspection_type NULL, no word may name a kind of visit, even one the narrative uses."""
    row = _row(inspection_type=None, source_text="A complaint was received about a follow-up survey.")
    for phrase in (
        "a regular visit", "a standard survey", "an annual inspection", "a scheduled inspection",
        "a follow-up visit", "a complaint visit", "a recertification survey",
        "an unannounced inspection", "a revisit", "an abbreviated survey", "a survey type",
    ):
        text = f"During {phrase} the facility did not label two medications."
        assert "TYPE" in gate.check(text, row).codes, phrase
    plain = "The facility did not follow the standard of care for scheduled medications or a regular diet."
    assert "TYPE" not in gate.check(plain, row).codes


def test_counts_in_words_must_match_the_record() -> None:
    for text, total in (
        ("The inspector found two problems with how medications were labeled.", 1),
        ("The record shows three deficiencies in how medications were labeled.", 2),
        ("Inspectors noted four issues in how medications were labeled.", 1),
    ):
        assert "COUNT" in gate.check(text, _row(total_deficiency_count=total)).codes, text
    match = "The inspector found two problems with how medications were labeled."
    assert "COUNT" not in gate.check(match, _row(total_deficiency_count=2)).codes


def test_quantity_words_must_agree_with_the_count() -> None:
    for text, total in (
        ("The record shows a single deficiency in how medications were labeled.", 2),
        ("The record shows one deficiency in how medications were labeled.", 2),
        ("Inspectors found a couple of problems with how medications were labeled.", 1),
        ("Inspectors found several deficiencies in how medications were labeled.", 2),
        ("Inspectors found multiple violations in how medications were labeled.", 1),
    ):
        assert "COUNT" in gate.check(text, _row(total_deficiency_count=total)).codes, text
    for text, total in (
        ("The record shows a single deficiency in how medications were labeled.", 1),
        ("Inspectors found several deficiencies in how medications were labeled.", 4),
        ("Inspectors found multiple violations in how medications were labeled.", 2),
    ):
        assert "COUNT" not in gate.check(text, _row(total_deficiency_count=total)).codes, text
    assert any(r.startswith("MODEL_COUNT") for r in gate.observation_problems(
        "The facility had several problems with how medications were labeled."))


def test_comparisons_and_ranks_are_banned() -> None:
    for text in (
        "This home has one of the highest citation counts among homes nearby.",
        "This home had one of the worst inspections for medication care.",
        "The home is above average for how it labels medications.",
        "The home is below average for how it labels medications.",
        "The home had more than most homes for medication labeling.",
    ):
        assert "BANNED" in gate.check(text, _row()).codes, text


def test_a_lone_first_name_is_a_name() -> None:
    assert "NAMES" in gate.check("Maria did not label two medications for a resident.", _row()).codes
    assert "NAMES" in gate.check("A resident said Jose was not given his medications.", _row()).codes
    for text in (
        "Staff did not label two medications for a resident.",
        "She said the facility did not label two medications.",
    ):
        assert "NAMES" not in gate.check(text, _row()).codes, text


def test_any_state_agency_name_on_a_cms_row_is_held() -> None:
    for text in (
        "The Washington State Department of Health found medications were not labeled.",
        "DSHS found that the facility did not label two medications.",
        "The Department of Social and Health Services found medications were not labeled.",
        "ALTSA found that the facility did not label two medications.",
    ):
        assert "AGENCY" in gate.check(text, _row(source_agency="CMS")).codes, text
    federal = "The U.S. Department of Health and Human Services oversees medication labels."
    assert "AGENCY" not in gate.check(federal, _row(source_agency="CMS")).codes


def test_severity_words_are_held() -> None:
    """The summarizer does not read the stored scope and severity, so no summary may judge it."""
    for word in ("serious", "severe", "minor", "egregious"):
        text = f"The inspector found a {word} lapse in how two medications were labeled."
        assert "SEVERITY" in gate.check(text, _row()).codes, word


def test_title_and_surname_is_a_name() -> None:
    for text in (
        "Nurse Smith did not label two medications for a resident.",
        "Dr. Lee did not review a resident's medications after a fall.",
        "Administrator Jones did not post the weekly menu for residents.",
        "A resident said nurse Garcia did not chart the resident's fall.",
    ):
        assert "NAMES" in gate.check(text, _row()).codes, text
    for text in (
        "A nurse aide did not label two medications for a resident.",
        "The Director of Nursing did not review a resident's medications.",
    ):
        assert "NAMES" not in gate.check(text, _row()).codes, text


def test_missing_data_never_reads_as_reassurance() -> None:
    """Texas and Oregon files with nothing published prove nothing; no state may say 'no issues'."""
    for state in ("TX", "OR", "WA", "CA"):
        row = _row(state_code=state, total_deficiency_count=0, source_text="")
        for text in (
            "The inspection found no issues with medication storage at the home.",
            "There were no problems noted during this inspection of the home.",
            "Nothing was found during this inspection of the home's kitchen.",
            "Inspectors found nothing wrong with the care at the home.",
            "No citations were published for this home during the visit.",
            "The record shows 0 cited violations for this inspection.",
            "The home was free of deficiencies during this inspection.",
        ):
            assert "REASSURANCE" in gate.check(text, row).codes, (state, text)


def test_ranks_and_ratings_are_banned() -> None:
    for text in (
        "This home is in the top 10% of homes in the county for care.",
        "This home is one of the top 5 homes in the county for care.",
        "This home has 4 stars from families who reviewed its care.",
        "The home has a five-star record for medication care.",
        "The home is in the 90th percentile for medication care.",
        "The home earned a grade of B for medication care.",
        "The home is rated highly by residents for its meals.",
        "The home is ranked first in the county for its care.",
    ):
        assert "BANNED" in gate.check(text, _row()).codes, text


def test_cms_record_is_not_the_state() -> None:
    for text in (
        "The state found that the facility did not label two medications.",
        "State inspectors found the facility did not label two medications.",
        "The state agency found the facility did not label two medications.",
    ):
        assert "AGENCY" in gate.check(text, _row(source_agency="CMS")).codes, text
        assert "AGENCY" not in gate.check(text, _row(source_agency="WA-DSHS")).codes, text


def test_wa_dec13_pattern_fails_with_expected_reasons() -> None:
    for row in WA_ROWS:
        rec = _record(row["record"])
        result = gate.check(row["bad_summary"], si.gate_row(rec))
        assert not result.passed, rec["id"]
        assert set(row["expected_reasons"]) <= set(result.codes), (rec["id"], result.reasons)


# --- code-written facts and the model's part ----------------------------------------


def test_no_run_date_in_any_prompt() -> None:
    assert not hasattr(si, "TODAY")
    assert "Today is" not in si.OBSERVE_SYSTEM_PROMPT
    for row in WA_ROWS:
        msg = si.user_message(_record(row["record"]))
        assert "Today is" not in msg
        assert "Do not name a visit type." in msg


def test_null_visit_type_never_yields_routine() -> None:
    rec = _record(WA_ROWS[0]["record"])
    assert rec["inspection_type"] is None
    assert not any("visit type" in s for s in si.fact_sentences(rec))
    clean = si.draft_for(rec, FakeClient(WA_ROWS[0]["model_text"]), dry_run=False)
    assert clean["gate"]["passed"], clean["gate"]["reasons"]
    assert "routine" not in clean["summary"].lower()
    said = si.draft_for(rec, FakeClient("During a routine visit the facility did not lock the cart."), dry_run=False)
    assert not said["gate"]["passed"]
    assert any(r.startswith("MODEL_TYPE") for r in said["gate"]["reasons"])


def test_model_text_may_not_state_facts() -> None:
    """Code prints the date, count, and fine. The model's own date or count is held."""
    rec = _record(WA_ROWS[2]["record"])
    for text, code in (
        ("On August 27, 2026 the facility did not follow a resident's care plan.", "MODEL_DATE"),
        ("The facility had 1 deficiency for not following a resident's care plan.", "MODEL_COUNT"),
        ("The facility was fined for not following a resident's care plan.", "MODEL_FINE"),
        ("The facility must follow each resident's care plan at every meal.", "MODEL_RULE_WORDING"),
    ):
        draft = si.draft_for(rec, FakeClient(text), dry_run=False)
        assert not draft["gate"]["passed"]
        assert any(r.startswith(code) for r in draft["gate"]["reasons"]), (text, draft["gate"])


def test_facts_come_from_structured_fields() -> None:
    rec = _record(WA_ROWS[0]["record"])
    rec.update(inspection_type="Annual", penalty="1500.00")
    assert si.fact_sentences(rec) == [
        "This inspection is dated August 12, 2026.",
        'The visit type on record is "Annual".',
        "The record shows 2 deficiencies.",
        "Fines on record total $1,500.",
    ]


def test_long_input_is_held_without_a_model_call() -> None:
    rec = _record(WA_ROWS[0]["record"])
    rec["narrative"] = ("The facility failed to label a medication. " * 800)[:30000]
    client = FakeClient()
    draft = si.draft_for(rec, client, dry_run=False)
    assert draft["path"] == "held" and draft["gate"]["reasons"] == ["long_input"]
    assert client.calls == []


def test_ten_thousand_chars_reach_the_model_whole() -> None:
    rec = _record(WA_ROWS[0]["record"])
    tail = "END_OF_REPORT_MARKER"
    rec["narrative"] = ("The facility failed to label a medication. " * 300)[: 10000 - len(tail)] + tail
    assert len(rec["narrative"]) == 10000
    client = FakeClient()
    si.draft_for(rec, client, dry_run=False)
    assert len(client.calls) == 1
    assert rec["narrative"] in client.calls[0]["messages"][0]["content"]


# --- rule-only records: code writes the summary --------------------------------------


def test_rule_only_abuse_rule_is_a_deterministic_line() -> None:
    rec = _record(F600["record"])
    client = FakeClient()
    draft = si.draft_for(rec, client, dry_run=False)
    assert client.calls == []
    assert draft["path"] == "rule_only" and draft["model"] is None
    assert draft["summary"] == F600["expected_summary"]
    assert draft["gate"]["passed"], draft["gate"]["reasons"]
    assert "F0600" in draft["summary"] and "abuse" in draft["summary"]
    assert not re.search(r"no deficienc|nothing was found|no citations", draft["summary"], re.I)
    assert "routine" not in draft["summary"].lower()
    assert si.draft_for(rec, FakeClient(), dry_run=False)["summary"] == draft["summary"]


def test_rule_sentences_with_finding_verbs_are_still_rule_only() -> None:
    """CMS rule text says "Observe ..." and "based on ...". Structure decides, not wording."""
    for key, codes in (("cms_f0730", ["F0730"]), ("cms_f0851_f0609", ["F0609", "F0851"])):
        rec = _record(VERBS[key])
        client = FakeClient()
        draft = si.draft_for(rec, client, dry_run=False)
        assert client.calls == [], key
        assert draft["path"] == "rule_only", key
        assert draft["gate"]["passed"], (key, draft["gate"]["reasons"])
        assert all(code in draft["summary"] for code in codes), draft["summary"]
        assert draft["summary"].endswith(si.RULE_ONLY_CLOSING)


def test_cms_text_beyond_the_stored_rule_is_not_rule_only() -> None:
    extra = _record(VERBS["cms_f0730"])
    extra["narrative"] += " Two aides were not observed at any time during the year."
    assert not si.is_rule_only(extra)
    noted = _record(VERBS["cms_f0730"])
    noted["deficiencies"][0]["inspector_narrative"] = "An aide was not observed for twelve months."
    assert not si.is_rule_only(noted)
    cut = _record(VERBS["cms_f0730"])
    cut["narrative"] = cut["narrative"][:40]
    assert si.is_rule_only(cut)


def test_dshs_row_with_findings_never_gets_the_rule_only_template() -> None:
    """A DSHS description can be a finding; 'does not describe what the inspector saw' would be false."""
    rec = _record(VERBS["dshs_with_findings"])
    client = FakeClient("The facility did not store medications in a locked cart for one of three residents.")
    draft = si.draft_for(rec, client, dry_run=False)
    assert draft["path"] == "observations" and len(client.calls) == 1
    assert si.RULE_ONLY_CLOSING not in (draft["summary"] or "")
    assert si.is_rule_only({**rec, "source_agency": "CMS"})


def test_rule_only_rows_get_zero_model_calls_in_main(tmp_path) -> None:
    cms = [copy.deepcopy(WA_ROWS[4]["record"]), copy.deepcopy(F600["record"])]
    cms += [copy.deepcopy(VERBS["cms_f0730"]), copy.deepcopy(VERBS["cms_f0851_f0609"])]
    db, client = FakeDB(cms), FakeClient()
    out = tmp_path / "drafts.jsonl"
    si.main(["--state", "WA", "--out", str(out)], connect=db.connect, client=client)
    assert client.calls == []
    lines = [json.loads(line) for line in out.read_text().splitlines()]
    assert {d["path"] for d in lines} == {"rule_only"}
    assert all(d["gate"]["passed"] for d in lines)


def test_observation_row_with_rule_heading_still_goes_to_the_model() -> None:
    rec = _record(WA_ROWS[0]["record"])
    assert not si.is_rule_only(rec)


# --- drafts, apply, promote, undo -----------------------------------------------------


def test_default_run_writes_the_holding_table_and_no_live_row(tmp_path, monkeypatch) -> None:
    """Blake 2026-12-14: drafts go to inspection_summary_drafts by default, never to the live column."""
    monkeypatch.chdir(tmp_path)
    db = FakeDB(_wa_records())
    si.main(["--state", "WA"], connect=db.connect, client=FakeClient())
    inserts = db.writes("INSERT INTO INSPECTION_SUMMARY_DRAFTS")
    assert len(inserts) == len(WA_ROWS) and db.commits == 1
    assert {p[0] for _, p in inserts} == {r["record"]["id"] for r in WA_ROWS}
    assert all(re.fullmatch(r"obs-1\.tmpl-4@[^/]+/\d{8}T\d{6}Z", p[2]) for _, p in inserts)
    assert db.live_writes() == []
    assert list(tmp_path.iterdir()) == []


def test_out_also_writes_a_drafts_file(tmp_path) -> None:
    db = FakeDB(_wa_records())
    out = tmp_path / "wa.jsonl"
    si.main(["--state", "WA", "--out", str(out)], connect=db.connect, client=FakeClient())
    assert len(db.writes("INSERT INTO INSPECTION_SUMMARY_DRAFTS")) == len(WA_ROWS)
    assert db.live_writes() == []
    lines = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(lines) == len(WA_ROWS)
    for d in lines:
        assert set(d) >= {"inspection_id", "summary", "gate", "model", "cost", "generator_version", "input_sha256"}


def test_unwritable_table_falls_back_to_a_file_and_exits_non_zero(tmp_path, monkeypatch, capsys) -> None:
    """Fail closed: a run that cannot reach the holding table keeps its drafts and says so."""
    monkeypatch.chdir(tmp_path)
    for table, said in (("missing", "migration 0097"), ("down", "unreachable")):
        db = FakeDB(_wa_records(), table=table)
        with pytest.raises(SystemExit) as stop:
            si.main(["--state", "WA"], connect=db.connect, client=FakeClient())
        assert stop.value.code == 1
        printed = capsys.readouterr().out
        assert said in printed and "Nothing was written to inspections.narrative_summary" in printed
        assert db.live_writes() == []
        files = list((tmp_path / "summary_drafts").glob("WA_*.jsonl"))
        assert len(files) == 1
        assert len(files[0].read_text().splitlines()) == len(WA_ROWS)
        files[0].unlink()


def test_dry_run_selects_and_writes_nothing(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    db, client = FakeDB(_wa_records()), FakeClient()
    si.main(["--state", "WA", "--dry-run"], connect=db.connect, client=client)
    assert client.calls == []
    assert db.writes("UPDATE") == [] and db.writes("INSERT") == []
    assert list(tmp_path.iterdir()) == []
    printed = capsys.readouterr().out
    assert "Records to summarize: 5" in printed
    assert "would ask the model" in printed and "code-written" in printed


def _drafts_file(tmp_path, records: list[dict]) -> Path:
    db = FakeDB(copy.deepcopy(records))
    out = tmp_path / "drafts.jsonl"
    si.main(["--state", "WA", "--out", str(out)], connect=db.connect, client=FakeClient(WA_ROWS[0]["model_text"]))
    return out


def test_apply_from_loads_the_table_and_writes_no_live_row(tmp_path, capsys) -> None:
    out = _drafts_file(tmp_path, [copy.deepcopy(WA_ROWS[0]["record"])])
    db = FakeDB([copy.deepcopy(WA_ROWS[0]["record"])])
    si.main(["--state", "WA", "--apply-from", str(out)], connect=db.connect)
    assert len(db.writes("INSERT INTO INSPECTION_SUMMARY_DRAFTS")) == 1
    assert db.live_writes() == []
    assert "--promote 'obs-1.tmpl-4@" in capsys.readouterr().out


def _table_drafts(records: list[dict], version: str, *, failing: tuple[int, ...] = ()) -> list[tuple]:
    rows = []
    for n, raw in enumerate(records):
        d = si.draft_for(_record(raw), FakeClient(WA_ROWS[0]["model_text"]), dry_run=False)
        passed = n not in failing
        rows.append((
            f"10000000-0000-4000-8000-00000000000{n}", raw["id"], "WA", version, d["input_sha256"],
            d["path"], d["summary"], passed, [] if passed else ["DATE: test"],
        ))
    return rows


def test_promote_writes_only_passing_unchanged_rows(capsys) -> None:
    records = [copy.deepcopy(WA_ROWS[i]["record"]) for i in (0, 1, 4)]
    version = "obs-1.tmpl-4@abc1234/20261215T040000Z"
    drafts = _table_drafts(records, version, failing=(1,))
    live = copy.deepcopy(records)
    live[2]["raw_narrative"] += "\n\n0880: Provide and implement an infection prevention and control program."
    db = FakeDB(live, drafts=drafts)
    si.main(["--state", "WA", "--promote", version], connect=db.connect)
    updates = db.live_writes()
    assert len(updates) == 1 and updates[0][1]["id"] == records[0]["id"]
    assert "narrative_summary IS NULL" in updates[0][0]
    assert db.commits == 1
    assert "read=3 passed=2 written=1 skipped_changed_text=1" in capsys.readouterr().out


def test_promote_skips_rows_that_already_have_a_summary() -> None:
    records = [copy.deepcopy(WA_ROWS[0]["record"])]
    version = "obs-1.tmpl-4@abc1234/20261215T040000Z"
    live = copy.deepcopy(records)
    live[0]["current_summary"] = "An older summary that a person already reviewed."
    db = FakeDB(live, drafts=_table_drafts(records, version))
    counts = si.promote_from_table(version, si._parse_args(["--state", "WA"]), db.connect)
    assert counts["skipped_not_null"] == 1 and counts["written"] == 0
    db = FakeDB(copy.deepcopy(live), drafts=_table_drafts(records, version))
    counts = si.promote_from_table(version, si._parse_args(["--state", "WA", "--refetch"]), db.connect)
    assert counts["written"] == 1


def test_no_path_writes_narrative_summary_except_promote(tmp_path, monkeypatch) -> None:
    """Only --promote may touch the live column; every other mode, including failures, leaves it alone."""
    monkeypatch.chdir(tmp_path)
    out = _drafts_file(tmp_path, _wa_records())
    runs = (
        (["--state", "WA"], "ok"),
        (["--state", "WA", "--out", str(tmp_path / "x.jsonl")], "ok"),
        (["--state", "WA", "--refetch"], "ok"),
        (["--state", "WA", "--dry-run"], "ok"),
        (["--state", "WA", "--apply-from", str(out)], "ok"),
        (["--state", "WA"], "missing"),
        (["--state", "WA", "--apply-from", str(out)], "missing"),
    )
    for argv, table in runs:
        db = FakeDB(_wa_records(), table=table)
        try:
            si.main(argv, connect=db.connect, client=FakeClient(WA_ROWS[0]["model_text"]))
        except SystemExit:
            pass
        assert db.live_writes() == [], argv
    source = (ROOT / "scrapers" / "summarize_inspections.py").read_text()
    assert len(re.findall(r"UPDATE inspections\b", source)) == 2
    assert source.count("PROMOTE_SQL") == 2 and source.count("UNDO_LIVE_SQL") == 1
    promote_body = source[source.index("def promote("):source.index("def _print_counts")]
    assert "PROMOTE_SQL" in promote_body


def test_promote_moves_only_passing_rows_and_stamps_the_version() -> None:
    records = [copy.deepcopy(WA_ROWS[i]["record"]) for i in (0, 1, 4)]
    version = "obs-1.tmpl-1@abc1234/20261215T040000Z"
    drafts = []
    for n, raw in enumerate(records):
        d = si.draft_for(_record(raw), FakeClient(WA_ROWS[0]["model_text"]), dry_run=False)
        passed = n != 1
        drafts.append((
            f"10000000-0000-4000-8000-00000000000{n}", raw["id"], "WA", version, d["input_sha256"],
            d["path"], d["summary"], passed, [] if passed else ["DATE: test"],
        ))
    other = list(drafts[0])
    other[0], other[3] = "10000000-0000-4000-8000-000000000009", "obs-1.tmpl-1@abc1234/20261216T040000Z"
    db = FakeDB(copy.deepcopy(records), drafts=drafts + [tuple(other)])
    counts = si.promote_from_table(version, si._parse_args(["--state", "WA"]), db.connect)
    updates = db.writes("UPDATE INSPECTIONS")
    assert {p["id"] for _, p in updates} == {records[0]["id"], records[2]["id"]}
    assert all(p["version"] == version and "narrative_summary_version" in sql for sql, p in updates)
    marked = db.writes("UPDATE INSPECTION_SUMMARY_DRAFTS")
    assert {p["draft_id"] for _, p in marked} == {drafts[0][0], drafts[2][0]}
    assert counts == {
        "read": 3, "passed": 2, "written": 2, "skipped_changed_text": 0,
        "failed_recheck": 0, "skipped_not_null": 0,
    }


def _sqlite(sql: str) -> str:
    return re.sub(r"%\((\w+)\)s", r":\1", sql)


def test_undo_by_version_returns_exactly_one_batch() -> None:
    """The exact PROMOTE and UNDO statements from summarize_inspections.py, on in-memory SQLite."""
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE inspections (id TEXT PRIMARY KEY, narrative_summary TEXT, narrative_summary_version TEXT)")
    con.execute(
        "CREATE TABLE inspection_summary_drafts (id TEXT PRIMARY KEY, inspection_id TEXT, "
        "generator_version TEXT, promoted_at TEXT, undone_at TEXT)"
    )
    batch_a = "obs-1.tmpl-1@abc1234/20261215T040000Z"
    batch_b = "obs-1.tmpl-1@abc1234/20261216T040000Z"
    plan = {"i1": batch_a, "i2": batch_a, "i3": batch_b, "i4": None}
    for insp_id, version in plan.items():
        con.execute("INSERT INTO inspections VALUES (?, NULL, NULL)", (insp_id,))
        if version:
            con.execute(_sqlite(si.PROMOTE_SQL), {"summary": f"summary {insp_id}", "version": version, "id": insp_id})
            con.execute(
                "INSERT INTO inspection_summary_drafts VALUES (?, ?, ?, '2026-12-15', NULL)",
                (f"d-{insp_id}", insp_id, version),
            )
    con.execute("UPDATE inspections SET narrative_summary = 'older summary' WHERE id = 'i4'")

    found = [r[0] for r in con.execute(_sqlite(si.UNDO_FIND_SQL), {"version": batch_a})]
    assert found == ["i1", "i2"]
    con.execute(_sqlite(si.UNDO_LIVE_SQL), {"version": batch_a})
    con.execute(_sqlite(si.UNDO_DRAFTS_SQL), {"version": batch_a})
    live = dict(con.execute("SELECT id, narrative_summary FROM inspections"))
    assert live == {"i1": None, "i2": None, "i3": "summary i3", "i4": "older summary"}
    undone = [r[0] for r in con.execute("SELECT inspection_id FROM inspection_summary_drafts WHERE undone_at IS NOT NULL")]
    assert sorted(undone) == ["i1", "i2"]


def test_input_hash_changes_with_the_record() -> None:
    rec = _record(WA_ROWS[0]["record"])
    before = si.input_sha256(rec)
    assert si.input_sha256(copy.deepcopy(rec)) == before
    rec["total_deficiency_count"] = 3
    assert si.input_sha256(rec) != before
    rec["total_deficiency_count"] = 2
    rec["current_summary"] = "promotion does not make the draft stale"
    assert si.input_sha256(rec) == before


def _ca_causal_row(citation: str, walkthrough: str) -> dict:
    return {
        "inspection_date": "2026-09-04",
        "inspection_type": None,
        "state_code": "CA",
        "source_agency": "CA-CDSS",
        "total_deficiency_count": 1,
        "deficiency_codes": ["87411(c)(3)(B)"],
        "source_text": f"{walkthrough}\n\n{citation}",
        "narrative": walkthrough,
        "facility_name": "Fixture Care Home",
        "inspector_narratives": [citation],
        "deficiency_rules": [("87411(c)(3)(B)", "rule")],
    }


def test_tb_results_and_lead_paint_do_not_ground_causal_claims() -> None:
    citation = (
        "Based on record review, TB test results were missing for two caregivers, "
        "and lead paint was present on a resident windowsill."
    )
    walkthrough = "Failure to correct the deficiency may result in civil penalties."
    row = _ca_causal_row(citation, walkthrough)
    resulted = (
        "This inspection is dated September 4, 2026. The record shows 1 citation. "
        "Missing TB tests resulted in the caregivers working without clearance."
    )
    led = (
        "This inspection is dated September 4, 2026. The record shows 1 citation. "
        "The windowsill paint led to a resident being exposed."
    )
    assert "UNGROUNDED_CAUSAL_CLAIM" in gate.check(resulted, row).codes
    assert "UNGROUNDED_CAUSAL_CLAIM" in gate.check(led, row).codes


@pytest.mark.parametrize(
    "citation, observation",
    [
        (
            "Based on observation, the wet floor resulted in a fall.",
            "The wet floor resulted in a fall.",
        ),
        (
            "Based on record review, the missed dose led to a medication error.",
            "The missed dose led to a medication error.",
        ),
        (
            "Based on observation, the uncovered heater caused a burn.",
            "The uncovered heater caused a burn.",
        ),
    ],
)
def test_genuine_causal_statement_in_the_citation_passes(citation: str, observation: str) -> None:
    row = _ca_causal_row(citation, "The inspector toured the home.")
    text = (
        "This inspection is dated September 4, 2026. The record shows 1 citation. "
        f"{observation}"
    )
    result = gate.check(text, row)
    assert "UNGROUNDED_CAUSAL_CLAIM" not in result.codes, result.reasons


def test_for_cause_wording_does_not_ground_caused() -> None:
    citation = "Based on record review, the employee was terminated for cause after the inquiry."
    row = _ca_causal_row(citation, "The inspector reviewed the personnel file.")
    text = (
        "This inspection is dated September 4, 2026. The record shows 1 citation. "
        "The inquiry caused the employee to be terminated."
    )
    assert "UNGROUNDED_CAUSAL_CLAIM" in gate.check(text, row).codes


def test_source_has_no_run_date_or_narrative_slice() -> None:
    source = (ROOT / "scrapers" / "summarize_inspections.py").read_text()
    assert "TODAY" not in source and "Today is" not in source
    assert re.search(r"narrative\[:\s*\d*\s*\]", source) is None
    assert "[:6000]" not in source
