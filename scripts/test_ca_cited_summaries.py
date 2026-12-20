#!/usr/bin/env python3
"""California cited-inspection prompt, QA gate, and input hash.

Why these matter: families read narrative_summary as the state's finding. A
Dec 2026 QC audit found CA drafts describing LIC 809 walk-through advisories
instead of the LIC 809-D citation, copying tour reassurance while other
citations stood, and flipping input_sha256 when deficiency rows came back in
a different order. These tests pin the citation block, the holds, and a
stable hash. Fixtures are modeled on the held audit ids; they are not live
database rows.

Run: python3 -m pytest -q scripts/test_ca_cited_summaries.py scripts/test_summary_qa_gate.py
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scrapers"))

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

CITED_HEADER = "CITED DEFICIENCIES (the only findings to describe):"
VISIT_HEADER = (
    "VISIT NARRATIVE (background context only; may include uncited observations, "
    "advisory/technical-assistance notes, and compliant tour statements — do NOT "
    "describe these as cited findings):"
)

# Distinctive finding tails prove the prompt never applies a character cap.
LONG_FINDING = (
    "Based on observation and interview, the licensee left a medication cart "
    "unlocked in the dining room during the noon meal while residents were "
    "present, and the cart drawers were open with labelled bottles visible. "
    "A caregiver walked past the cart twice and did not close or lock it. "
    "END_OF_FINDING_MARKER_NO_TRUNCATION"
)


def _ca_record(**over) -> dict:
    rec = {
        "id": "675e44a8-0000-4000-8000-000000000001",
        "facility_id": "fac-ca-1",
        "facility_name": "Fixture Care Home",
        "state_code": "CA",
        "inspection_type": None,
        "is_complaint": False,
        "outcome": None,
        "raw_narrative": "Walk-through notes.",
        "narrative": "Walk-through notes.",
        "holds_sdc": False,
        "total_deficiency_count": 1,
        "inspection_date": "2026-09-04",
        "penalty": None,
        "source_agency": "CA-CDSS",
        "current_summary": None,
        "deficiencies": [],
    }
    rec.update(over)
    return rec


def _gate_row(rec: dict) -> dict:
    return si.gate_row(rec)


def _summary(observation: str, count: int = 1) -> str:
    noun = "citation" if count == 1 else "citations"
    return (
        f"This inspection is dated September 4, 2026. The record shows {count} {noun}. "
        f"{observation}"
    )


# Modeled on the nine held CA audit ids plus 65aa5fd4. Citation text is
# representative of the failure mode named in the audit, not a live extract.
HELD_CA = [
    {
        "id": "675e44a8",
        "code": "87303(e)(2)",
        "finding": (
            "Based on observation, the kitchen floor had a sticky residue and "
            "uncovered food sat on the prep counter. END_675e44a8"
        ),
        "poc": " POC Due Date: 10/01/2026 Plan of Correction: The licensee will clean the kitchen daily.",
        "walkthrough": (
            "The inspector toured the home. Technical assistance was given on "
            "posting the license. LIC 9102 advisory: update the emergency plan binder."
        ),
    },
    {
        "id": "71725129",
        "code": "87468.2(a)",
        "finding": (
            "Based on interview, two of three sampled residents did not have a "
            "current appraisal on file. END_71725129"
        ),
        "poc": "\nPlan of Correction: File the missing appraisals within ten days.",
        "walkthrough": "Follow-up checklist items were reviewed. The lobby appeared orderly.",
    },
    {
        "id": "7ba023fc",
        "code": "87411(a)",
        "finding": (
            "Based on record review, a caregiver had no criminal-record clearance "
            "before working alone with residents. END_7ba023fc"
        ),
        "poc": "",
        "walkthrough": "The administrator said the hire was not yet processed. Advisory note on filing.",
    },
    {
        "id": "8fdf6713",
        "code": None,
        "finding": (
            "Based on observation, a resident call light in room 6 did not sound "
            "at the staff station. END_8fdf6713"
        ),
        "poc": " Plan of Correction: Repair the call-light panel.",
        "walkthrough": "The inspector walked the halls. LIC 9102AN technical assistance on drills.",
    },
    {
        "id": "c6560411",
        "code": "87307(c)",
        "finding": (
            "Based on observation, window blinds in two resident rooms were broken "
            "and missing slats. END_c6560411"
        ),
        "poc": " POC Due Date: 09/20/2026",
        "walkthrough": (
            "The inspector noted a smoke detector chirp and knives stored in a "
            "drawer. Those items were discussed as advisories, not citations."
        ),
    },
    {
        "id": "d835ae36",
        "code": "87608(a)",
        "finding": (
            "Based on observation, a resident was given the wrong dose of a "
            "prescribed blood-pressure medicine. END_d835ae36"
        ),
        "poc": "",
        "walkthrough": "Medication pass was observed. Other tour comments were recorded.",
    },
    {
        "id": "db9f53a9",
        "code": "87211",
        "finding": (
            "Based on observation, the exterior ramp handrail was loose and pulled "
            "away from the wall. END_db9f53a9"
        ),
        "poc": "\nPOC Due Date: 11/02/2026\nPlan of Correction: Secure the handrail.",
        "walkthrough": "Grounds were walked. Advisory: trim shrubs near the ramp.",
    },
    {
        "id": "db0ed17d",
        "code": "87465(a)",
        "finding": (
            "Based on interview, staff had no training on catheter care for a "
            "resident who needed that help, and a live-in staff member slept "
            "through the night while on duty. END_db0ed17d"
        ),
        "poc": "",
        "walkthrough": (
            "The water heater was discussed and resident files were opened. "
            "Those checklist items were not the cited findings."
        ),
        "extra": {
            "code": "87415(c)",
            "finding": (
                "Based on interview, the live-in staff member slept through the "
                "night and did not respond when a resident called. END_db0ed17d_b"
            ),
        },
    },
    {
        "id": "704aadbd",
        "code": "87468.1(a)(6)",
        "finding": (
            "Based on observation, residents in the memory care unit were locked "
            "inside their rooms and could not exit. END_704aadbd"
        ),
        "poc": "",
        "walkthrough": "The memory care unit was toured. Door hardware was discussed.",
    },
    {
        "id": "65aa5fd4",
        "code": "87303(a)",
        "finding": (
            "Based on observation, a hand shovel was left outside by the canopy "
            "where residents walk. END_65aa5fd4"
        ),
        "poc": " Plan of Correction: Store tools in a locked shed.",
        "walkthrough": (
            "The inspector discussed N95 masks and disposable gowns as infection-"
            "control advisories. Those notes were not citations."
        ),
    },
]


def _record_from_held(item: dict) -> dict:
    deficiencies = [
        {
            "id": f"{item['id']}-d1",
            "code": item["code"],
            "description": "Stored rule text.",
            "inspector_narrative": item["finding"] + item["poc"],
            "cited_date": "2026-09-04",
        }
    ]
    extra = item.get("extra")
    if extra:
        deficiencies.append(
            {
                "id": f"{item['id']}-d2",
                "code": extra["code"],
                "description": "Stored rule text.",
                "inspector_narrative": extra["finding"],
                "cited_date": "2026-09-04",
            }
        )
    return _ca_record(
        id=f"{item['id']}-0000-4000-8000-000000000001",
        narrative=item["walkthrough"],
        raw_narrative=item["walkthrough"],
        total_deficiency_count=len(deficiencies),
        deficiencies=deficiencies,
    )


# --- prompt construction -------------------------------------------------------


@pytest.mark.parametrize("item", HELD_CA, ids=[row["id"] for row in HELD_CA])
def test_ca_cited_prompt_lists_stripped_findings_and_labels_walkthrough(item: dict) -> None:
    rec = _record_from_held(item)
    msg = si.user_message(rec)
    assert CITED_HEADER in msg
    assert VISIT_HEADER in msg
    cited_at = msg.index(CITED_HEADER)
    visit_at = msg.index(VISIT_HEADER)
    assert cited_at < visit_at
    cited_block = msg[cited_at:visit_at]
    finding = si.citation_finding_text(item["finding"] + item["poc"])
    assert finding == item["finding"]
    assert finding in cited_block
    if item["poc"]:
        assert "Plan of Correction" not in cited_block
        assert "POC Due Date" not in cited_block
    label = f"[{item['code']}]" if item["code"] else "[unnumbered]"
    assert label in cited_block
    extra = item.get("extra")
    if extra:
        assert extra["finding"] in cited_block
        assert f"[{extra['code']}]" in cited_block
    assert item["walkthrough"] in msg[visit_at:]
    assert "Describe ONLY the cited deficiencies listed under CITED DEFICIENCIES." in msg
    assert "Never state a cause-and-effect claim" in msg
    assert "LIC 9102" in msg


def test_long_citation_finding_is_not_truncated() -> None:
    rec = _ca_record(
        deficiencies=[{
            "id": "long-1",
            "code": "87411(a)",
            "description": "rule",
            "inspector_narrative": LONG_FINDING + " POC Due Date: 12/01/2026 Plan of Correction: lock the cart.",
        }]
    )
    msg = si.user_message(rec)
    assert LONG_FINDING in msg
    assert "END_OF_FINDING_MARKER_NO_TRUNCATION" in msg
    assert "lock the cart" not in msg.split(VISIT_HEADER)[0]


def test_ca_cited_row_with_short_narrative_falls_back_and_holds() -> None:
    rec = _ca_record(
        narrative="The inspector toured the home and left advisory notes.",
        raw_narrative="The inspector toured the home and left advisory notes.",
        deficiencies=[{
            "id": "short-1",
            "code": "87303(e)(2)",
            "description": "rule",
            "inspector_narrative": "Too short. POC Due Date: 10/01/2026",
        }],
    )
    msg = si.user_message(rec)
    assert CITED_HEADER not in msg
    assert "Narrative:" in msg
    assert rec["narrative"] in msg
    draft = si.draft_for(
        rec,
        types.SimpleNamespace(
            messages=types.SimpleNamespace(
                create=lambda **kwargs: types.SimpleNamespace(
                    content=[types.SimpleNamespace(text="The inspector left advisory notes about the tour.")],
                    usage=types.SimpleNamespace(input_tokens=10, output_tokens=8),
                )
            )
        ),
        dry_run=False,
    )
    assert not draft["gate"]["passed"]
    assert any(reason.startswith("NO_USABLE_CITATION_TEXT") for reason in draft["gate"]["reasons"])


def test_empty_citation_narrative_holds_no_usable_text() -> None:
    rec = _ca_record(
        deficiencies=[{
            "id": "empty-1",
            "code": "87303(e)(2)",
            "description": "rule",
            "inspector_narrative": "",
        }]
    )
    result = gate.check(
        _summary("The inspector toured the home and left notes about the visit."),
        _gate_row(rec),
    )
    assert "NO_USABLE_CITATION_TEXT" in result.codes


def test_colorado_prompt_path_is_unchanged() -> None:
    rec = _ca_record(
        state_code="CO",
        source_agency="CO-CDPHE",
        narrative="The inspector found a blocked exit and an unlabeled oxygen tank.",
        raw_narrative="The inspector found a blocked exit and an unlabeled oxygen tank.",
        deficiencies=[{
            "id": "co-1",
            "code": "7.12",
            "description": "rule",
            "inspector_narrative": "A blocked exit was observed in the west wing during the visit.",
        }],
    )
    msg = si.user_message(rec)
    assert CITED_HEADER not in msg
    assert VISIT_HEADER not in msg
    assert "Narrative:" in msg
    assert rec["narrative"] in msg
    assert "Do not mention California, Title 22, or CDSS." in msg


def test_uncited_california_prompt_keeps_the_walkthrough_template() -> None:
    rec = _ca_record(total_deficiency_count=0, deficiencies=[], narrative="No citations were written.")
    msg = si.user_message(rec)
    assert CITED_HEADER not in msg
    assert "Narrative:" in msg


# --- CA_REASSURANCE ------------------------------------------------------------


def _ca_cited_gate_row() -> dict:
    rec = _record_from_held(HELD_CA[0])
    return _gate_row(rec)


@pytest.mark.parametrize(
    "phrase",
    [
        "otherwise clean and in good repair",
        "otherwise maintained",
        "all other areas were properly maintained",
        "found to be in compliance",
        "in conformity",
        "facility is in good repair",
        "clean and appropriately furnished",
    ],
)
def test_ca_reassurance_holds_partial_conformity_wording(phrase: str) -> None:
    text = _summary(
        "The kitchen floor had a sticky residue and uncovered food sat on the counter. "
        f"The rest of the home was {phrase}."
    )
    result = gate.check(text, _ca_cited_gate_row())
    assert "CA_REASSURANCE" in result.codes, (phrase, result.reasons)


@pytest.mark.parametrize(
    "phrase",
    [
        "not in compliance",
        "out of compliance",
        "not in good repair",
        "locked or otherwise secured",
        "not found to be in compliance",
        "never considered in conformity",
    ],
)
def test_ca_reassurance_does_not_false_positive_on_negated_or_secured_wording(phrase: str) -> None:
    text = _summary(
        "The kitchen floor had a sticky residue and uncovered food sat on the counter, "
        f"and the storage area was {phrase}."
    )
    result = gate.check(text, _ca_cited_gate_row())
    assert "CA_REASSURANCE" not in result.codes, (phrase, result.reasons)


def test_uncited_california_summary_is_not_held_for_ca_reassurance() -> None:
    rec = _ca_record(
        total_deficiency_count=0,
        deficiencies=[],
        narrative="The inspector wrote that the kitchen was in good repair.",
    )
    text = _summary("The inspector wrote that the kitchen was in good repair.", count=0)
    # count=0 uses "0 citations" via _summary's noun helper; rebuild a legal uncited line.
    text = (
        "This inspection is dated September 4, 2026. "
        "The inspector wrote that the kitchen was in good repair."
    )
    result = gate.check(text, _gate_row(rec))
    assert "CA_REASSURANCE" not in result.codes, result.reasons


# --- NOT_ANCHORED_TO_CITATION --------------------------------------------------


def test_n95_draft_is_not_anchored_to_hand_shovel_citation() -> None:
    rec = _record_from_held(next(row for row in HELD_CA if row["id"] == "65aa5fd4"))
    text = _summary("The inspector discussed N95 masks and disposable gowns with staff.")
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" in result.codes, result.reasons


def test_smoke_detector_draft_is_not_anchored_to_broken_blinds() -> None:
    rec = _record_from_held(next(row for row in HELD_CA if row["id"] == "c6560411"))
    text = _summary("The inspector noted a smoke detector and knives stored in a drawer.")
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" in result.codes, result.reasons


def test_water_heater_draft_is_not_anchored_to_catheter_and_sleeping_staff() -> None:
    rec = _record_from_held(next(row for row in HELD_CA if row["id"] == "db0ed17d"))
    text = _summary("The water heater needed repair and resident files were reviewed.", count=2)
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" in result.codes, result.reasons


def test_locked_rooms_paraphrase_is_anchored_to_87468() -> None:
    rec = _record_from_held(next(row for row in HELD_CA if row["id"] == "704aadbd"))
    text = _summary("Residents were locked inside rooms in the memory care unit.")
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" not in result.codes, result.reasons
    assert "NO_USABLE_CITATION_TEXT" not in result.codes


@pytest.mark.parametrize(
    "item_id, observation",
    [
        ("65aa5fd4", "A hand shovel was left outside by the canopy."),
        ("c6560411", "Window blinds in resident rooms were broken and missing slats."),
        (
            "db0ed17d",
            "Staff lacked catheter-care training and a live-in worker slept through the night.",
        ),
    ],
)
def test_valid_paraphrase_of_the_real_citation_passes_anchor(item_id: str, observation: str) -> None:
    rec = _record_from_held(next(row for row in HELD_CA if row["id"] == item_id))
    text = _summary(observation, count=rec["total_deficiency_count"])
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" not in result.codes, result.reasons


def test_hot_water_and_tb_paraphrase_is_anchored() -> None:
    rec = _ca_record(
        total_deficiency_count=2,
        deficiencies=[
            {
                "id": "hw-1",
                "code": "87303(f)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on measurement, hot water at a resident sink reached 138.3F."
                ),
            },
            {
                "id": "tb-1",
                "code": "87411(d)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on record review, two caregivers had no current TB tests on file."
                ),
            },
        ],
    )
    text = _summary(
        "Hot water at a resident sink was 138.3F and two caregivers had no TB tests on file.",
        count=2,
    )
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" not in result.codes, result.reasons


def test_water_heater_draft_is_not_anchored_by_the_word_water_alone() -> None:
    rec = _ca_record(
        total_deficiency_count=2,
        deficiencies=[
            {
                "id": "hw-1",
                "code": "87303(f)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on measurement, hot water at a resident sink reached 138.3F."
                ),
            },
            {
                "id": "tb-1",
                "code": "87411(d)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on record review, two caregivers had no current TB tests on file."
                ),
            },
        ],
    )
    text = _summary("The water heater needed repair during the tour.", count=2)
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" in result.codes, result.reasons


def test_numeric_fact_sentences_do_not_anchor_an_unrelated_draft() -> None:
    rec = _ca_record(
        inspection_date="2026-09-04",
        deficiencies=[{
            "id": "date-1",
            "code": "87303(a)",
            "description": "rule",
            "inspector_narrative": (
                "On September 4, 2026 the inspector found a hand shovel left outside by the canopy."
            ),
        }],
    )
    text = _summary("The inspector discussed N95 masks and disposable gowns with staff.")
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" in result.codes, result.reasons


def test_co_detector_draft_is_not_anchored_to_hot_water_and_tb() -> None:
    rec = _ca_record(
        total_deficiency_count=2,
        deficiencies=[
            {
                "id": "hw-1",
                "code": "87303(f)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on measurement, hot water at a resident sink reached 138.3F."
                ),
            },
            {
                "id": "tb-1",
                "code": "87411(d)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on record review, two caregivers had no current TB tests on file."
                ),
            },
        ],
    )
    text = _summary("A carbon monoxide detector chirped during the tour.", count=2)
    result = gate.check(text, _gate_row(rec))
    assert "NOT_ANCHORED_TO_CITATION" in result.codes, result.reasons


# --- deterministic order and input_sha256 --------------------------------------


def test_shuffled_duplicate_or_null_codes_keep_the_same_input_hash() -> None:
    rows = [
        {
            "id": "b",
            "code": "87303(e)(2)",
            "description": "rule a",
            "inspector_narrative": "Finding A about the kitchen floor residue.",
            "cited_date": "2026-09-04",
        },
        {
            "id": "a",
            "code": "87303(e)(2)",
            "description": "rule b",
            "inspector_narrative": "Finding B about uncovered food on the counter.",
            "cited_date": "2026-09-04",
        },
        {
            "id": "c",
            "code": None,
            "description": "rule c",
            "inspector_narrative": "Finding C about a call light that did not sound.",
            "cited_date": None,
        },
    ]
    rec = _ca_record(total_deficiency_count=3, deficiencies=rows)
    first = si.input_sha256(rec)
    shuffled = copy.deepcopy(rec)
    shuffled["deficiencies"] = [rows[2], rows[0], rows[1]]
    assert si.input_sha256(shuffled) == first
    reshuffled = copy.deepcopy(rec)
    reshuffled["deficiencies"] = [rows[1], rows[2], rows[0]]
    assert si.input_sha256(reshuffled) == first


def test_defs_query_orders_by_unique_id_tiebreaker() -> None:
    captured: dict = {}

    class _Cur:
        def execute(self, sql, params=None):
            captured["sql"] = sql
            captured["params"] = params

        def fetchall(self):
            return []

    si._defs_by_inspection(_Cur(), ["675e44a8-0000-4000-8000-000000000001"])
    flat = " ".join(captured["sql"].split())
    assert "ORDER BY COALESCE(code, ftag) NULLS LAST, cited_date NULLS LAST, id" in flat
    assert "id" in flat


def test_template_version_is_tmpl_4() -> None:
    assert si.TEMPLATE_VERSION == "tmpl-4"
    assert si.OBSERVE_PROMPT_VERSION == "obs-1"


def test_hash_ignores_loaded_id_and_cited_date() -> None:
    base = {
        "code": "87303(e)(2)",
        "description": "rule",
        "inspector_narrative": "The kitchen floor had a sticky residue.",
    }
    rec = _ca_record(deficiencies=[base])
    with_ids = _ca_record(deficiencies=[{**base, "id": "abc", "cited_date": "2026-09-04"}])
    assert si.input_sha256(rec) == si.input_sha256(with_ids)


def test_cited_block_counts_toward_the_long_input_hold() -> None:
    rec = _ca_record(
        narrative="Short walk-through.",
        raw_narrative="Short walk-through.",
        deficiencies=[{
            "id": "long-cite",
            "code": "87303(e)(2)",
            "description": "rule",
            "inspector_narrative": ("The kitchen floor had a sticky residue. " * 900),
        }],
    )
    assert len(rec["narrative"]) < si.LONG_INPUT_CHARS
    assert si._model_input_chars(rec) > si.LONG_INPUT_CHARS
    client_calls: list = []
    draft = si.draft_for(
        rec,
        types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **kwargs: client_calls.append(kwargs))),
        dry_run=False,
    )
    assert draft["path"] == "held" and draft["gate"]["reasons"] == ["long_input"]
    assert client_calls == []


def test_skip_drafted_only_skips_the_current_template_version() -> None:
    captured: dict = {}

    class _Cur:
        def execute(self, sql, params=None):
            captured.setdefault("statements", []).append((" ".join(sql.split()), params))

        def fetchall(self):
            return []

    args = si._parse_args(["--state", "CA", "--skip-drafted"])
    si._select_records(_Cur(), args)
    select_sql, params = captured["statements"][0]
    assert "sd.generator_version LIKE %s" in select_sql
    assert "obs-1.tmpl-4@%" in params


def _pre_pr_input_sha256(record: dict) -> str:
    """The hash formula on main before this branch: deficiencies hashed as loaded."""
    payload = {
        key: record.get(key)
        for key in (
            "raw_narrative", "inspection_type", "is_complaint", "outcome", "holds_sdc",
            "total_deficiency_count", "inspection_date", "penalty", "source_agency",
            "state_code", "facility_name", "deficiencies",
        )
    }
    blob = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def test_non_tied_input_hash_matches_the_pre_pr_formula() -> None:
    # Unique codes, already in code order, hashed with only the three pre-PR fields.
    rows = [
        {
            "code": "87303(e)(2)",
            "description": "rule a",
            "inspector_narrative": "Finding A about the kitchen floor residue.",
        },
        {
            "code": "87411(a)",
            "description": "rule b",
            "inspector_narrative": "Finding B about a missing clearance.",
        },
    ]
    rec = _ca_record(total_deficiency_count=2, deficiencies=rows)
    loaded = _ca_record(
        total_deficiency_count=2,
        deficiencies=[
            {**rows[0], "id": "id-a", "cited_date": "2026-09-04"},
            {**rows[1], "id": "id-b", "cited_date": "2026-09-04"},
        ],
    )
    assert si.input_sha256(rec) == _pre_pr_input_sha256(rec)
    assert si.input_sha256(loaded) == _pre_pr_input_sha256(rec)


def test_tied_duplicate_codes_keep_one_hash_after_shuffle() -> None:
    rows = [
        {
            "id": "b",
            "code": "87303(e)(2)",
            "description": "rule b",
            "inspector_narrative": "Finding B about uncovered food on the counter.",
            "cited_date": "2026-09-04",
        },
        {
            "id": "a",
            "code": "87303(e)(2)",
            "description": "rule a",
            "inspector_narrative": "Finding A about the kitchen floor residue.",
            "cited_date": "2026-09-05",
        },
    ]
    rec = _ca_record(total_deficiency_count=2, deficiencies=rows)
    shuffled = copy.deepcopy(rec)
    shuffled["deficiencies"] = [rows[1], rows[0]]
    assert si.input_sha256(shuffled) == si.input_sha256(rec)


def test_ungrounded_causal_claim_holds_pressure_injury_draft() -> None:
    rec = _ca_record(
        id="582ba17c-0000-4000-8000-000000000001",
        narrative="The inspector reviewed wound care during the visit.",
        raw_narrative="The inspector reviewed wound care during the visit.",
        deficiencies=[{
            "id": "582ba17c-d1",
            "code": "87465(a)",
            "description": "rule",
            "inspector_narrative": (
                "Based on record review, the resident's wound was not progressing "
                "due to continuing urine contamination."
            ),
        }],
    )
    text = _summary(
        "Staff did not keep the wound clean, which resulted in the resident "
        "developing pressure injuries."
    )
    result = gate.check(text, _gate_row(rec))
    assert "UNGROUNDED_CAUSAL_CLAIM" in result.codes, result.reasons


def test_causal_claim_passes_when_the_citation_states_the_link() -> None:
    rec = _ca_record(
        deficiencies=[{
            "id": "cause-1",
            "code": "87465(a)",
            "description": "rule",
            "inspector_narrative": (
                "Based on record review, the failure to reposition the resident "
                "resulted in pressure injuries, and delayed care caused the wound to worsen."
            ),
        }],
    )
    text = _summary(
        "Staff did not reposition the resident, which resulted in pressure injuries, "
        "and delayed care caused the wound to worsen."
    )
    result = gate.check(text, _gate_row(rec))
    assert "UNGROUNDED_CAUSAL_CLAIM" not in result.codes, result.reasons


def test_no_usable_citation_text_skips_the_model() -> None:
    rec = _ca_record(
        narrative="The inspector toured the home and left advisory notes.",
        raw_narrative="The inspector toured the home and left advisory notes.",
        deficiencies=[{
            "id": "short-2",
            "code": "87303(e)(2)",
            "description": "rule",
            "inspector_narrative": "Too short.",
        }],
    )
    client_calls: list = []
    draft = si.draft_for(
        rec,
        types.SimpleNamespace(
            messages=types.SimpleNamespace(create=lambda **kwargs: client_calls.append(kwargs))
        ),
        dry_run=False,
    )
    assert client_calls == []
    assert draft["path"] == "held"
    assert draft["gate"]["passed"] is False
    assert draft["gate"]["reasons"] == ["NO_USABLE_CITATION_TEXT"]
    assert draft["cost"]["calls"] == 0


def test_in_compliance_is_held_on_a_cited_visit_and_allowed_when_uncited() -> None:
    cited = _ca_record(
        deficiencies=[{
            "id": "cited-1",
            "code": "87303(e)(2)",
            "description": "rule",
            "inspector_narrative": (
                "Based on observation, the kitchen floor had a sticky residue "
                "and uncovered food sat on the prep counter."
            ),
        }],
    )
    cited_text = _summary(
        "The kitchen floor had a sticky residue and uncovered food sat on the counter. "
        "The rest of the home was found to be in compliance."
    )
    cited_result = gate.check(cited_text, _gate_row(cited))
    assert "CA_REASSURANCE" in cited_result.codes, cited_result.reasons

    uncited = _ca_record(
        total_deficiency_count=0,
        deficiencies=[],
        narrative="The inspector wrote that the kitchen was in compliance.",
    )
    uncited_text = (
        "This inspection is dated September 4, 2026. "
        "The inspector wrote that the kitchen was in compliance."
    )
    uncited_result = gate.check(uncited_text, _gate_row(uncited))
    assert "CA_REASSURANCE" not in uncited_result.codes, uncited_result.reasons


def test_582ba17c_causal_draft_is_held_despite_walkthrough_boilerplate() -> None:
    walkthrough = (
        "TB test results were reviewed during the tour. "
        "Failure to correct the deficiency may result in civil penalties."
    )
    rec = _ca_record(
        id="582ba17c-0072-48fe-abaa-ef4e3ded0751",
        narrative=walkthrough,
        raw_narrative=walkthrough,
        total_deficiency_count=3,
        deficiencies=[
            {
                "id": "582ba17c-d1",
                "code": "87411(c)(3)(B)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on observation, staff did not reposition a resident in bed "
                    "as directed. This posed a potential health & safety risk to "
                    "resident in care."
                ),
            },
            {
                "id": "582ba17c-d2",
                "code": "87464(f)(4)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on record review, a resident had pressure injuries while "
                    "in care. This posed a potential health & safety risk to "
                    "resident in care."
                ),
            },
            {
                "id": "582ba17c-d3",
                "code": "87468.2(a)(4)",
                "description": "rule",
                "inspector_narrative": (
                    "Based on record review, the care plan did not address the "
                    "resident's skin care. This posed a potential health & safety "
                    "risk to resident in care."
                ),
            },
        ],
    )
    text = _summary(
        "Staff failed to reposition a resident in bed as directed, which resulted "
        "in the resident sustaining pressure injuries while in care.",
        count=3,
    )
    row = _gate_row(rec)
    assert "may result in civil penalties" in (row.get("source_text") or "")
    assert "TB test results" in (row.get("narrative") or "")
    result = gate.check(text, row)
    assert "UNGROUNDED_CAUSAL_CLAIM" in result.codes, result.reasons


@pytest.mark.parametrize(
    "item_id, observation",
    [
        (
            "675e44a8",
            "The kitchen floor had a sticky residue and uncovered food sat on the prep counter.",
        ),
        (
            "c6560411",
            "Window blinds in two resident rooms were broken and missing slats.",
        ),
        (
            "d835ae36",
            "A resident was given the wrong dose of a prescribed blood-pressure medicine.",
        ),
        (
            "65aa5fd4",
            "A hand shovel was left outside by the canopy where residents walk.",
        ),
    ],
)
def test_recheck_drafts_still_pass_the_gate(item_id: str, observation: str) -> None:
    rec = _record_from_held(next(row for row in HELD_CA if row["id"] == item_id))
    result = gate.check(_summary(observation), _gate_row(rec))
    assert result.passed, (item_id, result.reasons)
