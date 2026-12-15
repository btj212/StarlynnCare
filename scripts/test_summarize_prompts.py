#!/usr/bin/env python3
"""Prompt-string checks for scrapers/summarize_inspections.py (no DB, no API calls).

Every state prompt must: carry no run date ("Today is"), carry no license-type sentence,
state the record-date rule, and state the attribution rule (what a resident or staff
member said is attributed, never stated as fact).

The report text sent to the model is not truncated. A 20,000-character report is
passed in full. A report that cannot fit in one context window is split on
finding boundaries, or on paragraphs when it has none, and no character is dropped.

v7: each chunk of a long report gives verbatim items; code merges them (dedupe on tag plus
finding, non-verbatim items dropped) and ONE summary call writes the summary. Counts come from
"Cited deficiencies on file" (parsed D rows), never from adding up model output. The long-report
test uses a real 117,791-character MN report (scripts/testdata/mn_long_report_01fa1748.json).
"""

from __future__ import annotations

import json
import os
import re
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scrapers"))

# The module imports anthropic, psycopg and dotenv at top level. Stub them if this
# environment does not have them, so the test needs no extra installs.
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

import summarize_inspections as si  # noqa: E402
import _summary_assemble as asm  # noqa: E402

os.environ["MODEL_PROFILE"] = "haiku"

STATES = ("CA", "TX", "OR", "WA", "MN", "UT", "IL", "CO", "PA", "AZ", "MO")

LICENSE_TYPE = re.compile(
    r"licensed (?:as|under)|is licensed|are licensed|Assisted Living Facility\s+with\s+Dementia\s+Care"
    r"|Memory Care Endorsement|license Types|R432-270\.|ORS ch\. 443|77 Ill\. Adm\. Code"
    r"|6 CCR 1011-1|These homes are assisted living|These records cover personal care homes"
    r"|researching memory care",
    re.I,
)


def _all_prompts() -> dict[str, str]:
    prompts = {st: si.SYSTEM_PROMPTS_BY_STATE[st] for st in STATES}
    prompts["GENERIC"] = si.SYSTEM_PROMPT_GENERIC
    return prompts


def test_twelve_prompts() -> None:
    prompts = _all_prompts()
    assert set(si.SYSTEM_PROMPTS_BY_STATE) == set(STATES)
    assert len(prompts) == 12


def test_no_today_is() -> None:
    for st, p in _all_prompts().items():
        assert "Today is" not in p, st
        assert si.TODAY not in p, st


def test_no_license_type_sentence() -> None:
    for st, p in _all_prompts().items():
        m = LICENSE_TYPE.search(p)
        assert m is None, f"{st}: license-type text {m.group(0)!r}"


def test_record_date_rule() -> None:
    for st, p in _all_prompts().items():
        assert "on or before the record date given with each report are real" in p, st
        assert "2025 or 2026" not in p, st


def test_attribution_rule() -> None:
    for st, p in _all_prompts().items():
        flat = " ".join(p.split())
        assert "said, reported, or told the inspector must be attributed to that person" in flat, st
        assert "Never state it as fact." in flat, st


def test_user_message_carries_record_date() -> None:
    sent = {}

    class _Resp:
        def __init__(self) -> None:
            self.content = [
                types.SimpleNamespace(
                    text='[{"tag": null, "description": "The analyst visited."}]'
                )
            ]

    class _Messages:
        def create(self, **kw):
            sent.update(kw)
            return _Resp()

    client = types.SimpleNamespace(messages=_Messages())
    out = si.summarize(
        client, "complaint", True, None, "The analyst visited on 3/10/2025. R1 said staff were late.",
        state_code="MN", deficiency_count=1, record_date="2025-03-10",
    )
    assert out
    assert "1 correction order" in out
    assert "2025" not in out
    user = sent["messages"][0]["content"]
    assert "Record date (state database): 2025-03-10" in user
    assert "Today is" not in sent["system"]
    assert sent["system"] == si.DESCRIBE_SYSTEM_PROMPT
    sent.clear()
    si.summarize(client, "visit", False, None, "Visit made.", state_code="ZZ")
    assert "Record date (state database): unknown" in sent["messages"][0]["content"]
    assert sent["system"] == si.DESCRIBE_SYSTEM_PROMPT


def _stub_client(sent: list[dict]) -> types.SimpleNamespace:
    class _Resp:
        def __init__(self) -> None:
            self.content = [
                types.SimpleNamespace(
                    text='[{"tag": null, "description": "The resident said staff were late to the dining room."}]'
                )
            ]

    class _Messages:
        def create(self, **kw):
            sent.append(kw)
            return _Resp()

    return types.SimpleNamespace(messages=_Messages())


def test_full_report_reaches_model() -> None:
    """A long report is evidence. Cutting it would hide the end of the record."""
    tail = "END_OF_REPORT_MARKER"
    unit = "The resident said staff were late to the dining room. "
    narrative = (unit * ((20000 // len(unit)) + 2))[: 20000 - len(tail)] + tail
    assert len(narrative) == 20000
    sent: list[dict] = []
    out = si.summarize(
        _stub_client(sent),
        "visit",
        False,
        None,
        narrative,
        state_code="CA",
        deficiency_count=1,
        record_date="2025-03-10",
    )
    assert out
    assert len(sent) == 1
    user = sent[0]["messages"][0]["content"]
    assert narrative in user
    assert tail in user
    assert "Record date (state database): 2025-03-10" in user


def test_no_slice_or_cap_constant() -> None:
    """The model input must not be shortened by a character cap."""
    source = (ROOT / "scrapers" / "summarize_inspections.py").read_text()
    assert "[:6000]" not in source
    assert "6000" not in source
    assert "textwrap" not in source
    assert re.search(r"\b(?:MAX_CHARS|MAX_NARRATIVE|CHAR_LIMIT|CHAR_CAP)\b", source) is None
    # The only remaining slice of the report itself is the dry-run console
    # preview. That preview is printed instead of calling the model.
    assert re.findall(r"narrative\[:\s*\d+\s*\]", source) == ["narrative[:150]"]
    fn = source.split("def summarize(", 1)[1].split("\ndef ", 1)[0]
    assert "narrative[" not in fn
    assert "[:" not in fn


def test_split_keeps_every_character() -> None:
    """Overflow splits on findings, then paragraphs, and still sends every character."""
    finding = "Deficiency: the resident said the meal arrived late.\n"
    marked = "Opening note.\n" + finding * 40
    chunks = si._chunks_for_model(marked, 80)
    assert "".join(chunks) == marked
    assert len(chunks) > 1
    assert all(len(chunk) <= 80 for chunk in chunks)
    assert all(chunk.startswith("Deficiency:") for chunk in chunks[1:])

    paragraph = "The resident said the hallway light was out.\n\n"
    prose = paragraph * 20
    prose_chunks = si._chunks_for_model(prose, 90)
    assert "".join(prose_chunks) == prose
    assert len(prose_chunks) > 1
    assert all(len(chunk) <= 90 for chunk in prose_chunks)

    blob = "X" * 50
    hard = si._chunks_for_model(blob, 10)
    assert "".join(hard) == blob
    assert [len(piece) for piece in hard] == [10, 10, 10, 10, 10]

    sent: list[dict] = []
    original_budget = si._narrative_budget
    si._narrative_budget = lambda system, overhead: 80
    try:
        out = si.summarize(_extracting_client(sent, _copy_first_sentence), "visit", False, None, marked, state_code="CA")
    finally:
        si._narrative_budget = original_budget
    # The stub's prose summary is not a description list, so nothing is stored.
    # Every character of the report still reached the extract calls.
    assert out is None
    extract_calls = [c for c in sent if c["system"] == si.EXTRACT_SYSTEM_PROMPT]
    summary_calls = [c for c in sent if c["system"] != si.EXTRACT_SYSTEM_PROMPT]
    assert len(extract_calls) > 1
    assert len(summary_calls) == 1
    delivered = []
    for k, call in enumerate(extract_calls, 1):
        user = call["messages"][0]["content"]
        start = user.index("Text:\n") + len("Text:\n")
        end = user.index(f"\n\nEnd of part {k}.")
        delivered.append(user[start:end])
    assert "".join(delivered) == marked


# ---------------------------------------------------------------------------
# v7 extractive merge
# ---------------------------------------------------------------------------
FIXTURE = json.loads((ROOT / "scripts" / "testdata" / "mn_long_report_01fa1748.json").read_text())
_SAFE_DESCRIPTION = "The licensee failed to."
_FAIL = re.compile(r"the licensee failed to[^.]{10,400}\.", re.I)


def _describe_reply(user: str) -> str:
    """One digit-free description per tag line. No tags -> an empty list."""
    tags: list[str] = []
    for line in user.splitlines():
        if line.startswith("- tag "):
            tag = line.split(":", 1)[0][len("- tag "):]
            if tag not in tags:
                tags.append(tag)
    return json.dumps([{"tag": tag, "description": _SAFE_DESCRIPTION} for tag in tags])


def _tags_printed(flat: str) -> list[str]:
    return [t for t in FIXTURE["codes"] if re.search(r"\b" + t[0] + r"\s?" + t[1:] + r"\b", flat)]


def _fake_extract(chunk: str) -> str:
    """Stands in for the per-chunk model call. Copies each tag's 'the licensee failed to ...' sentence every
    time the tag block is printed (so tags continued across chunks give duplicates), plus a paraphrase and an
    invented count that must not survive the merge."""
    flat = " ".join(chunk.split())
    items = []
    for tag in _tags_printed(flat):
        for m in re.finditer(r"\b" + tag[0] + r"\s?" + tag[1:] + r"\b", flat):
            nm = flat.find("not met as evidenced", m.start(), m.start() + 4000)
            f = _FAIL.search(flat, nm) if nm >= 0 else None
            if f and f.start() - nm < 400:
                items.append({"tag": tag, "kind": "finding", "quote": f.group(0)})
    items.append({"tag": None, "kind": "finding", "quote": "The home had many problems with care and safety."})
    items.append({"tag": None, "kind": "finding", "quote": "There were 99 violations in total."})
    return json.dumps(items)


def _copy_first_sentence(chunk: str) -> str:
    quote = chunk.strip().splitlines()[0] if chunk.strip() else ""
    return json.dumps([{"tag": None, "kind": "finding", "quote": quote}])


def _extracting_client(sent: list[dict], extract=None) -> types.SimpleNamespace:
    extract = extract or _fake_extract

    class _Messages:
        def create(self, **kw):
            sent.append(kw)
            if kw["system"] == si.EXTRACT_SYSTEM_PROMPT:
                user = kw["messages"][0]["content"]
                chunk = user.split("Text:\n", 1)[1].rsplit("\n\nEnd of part", 1)[0]
                text = extract(chunk)
            else:
                text = _describe_reply(kw["messages"][0]["content"])
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=text)])

    return types.SimpleNamespace(messages=_Messages())


def test_long_report_fixture_is_real() -> None:
    narrative = FIXTURE["narrative"]
    assert len(narrative) > 100_000
    assert len(FIXTURE["codes"]) == FIXTURE["tdc"] == 16


def test_long_report_counts_equal_d_rows() -> None:
    """Real long MN report, forced into several chunks: the final call gets each cited tag once, the
    count comes from the parsed D rows, fabricated items are dropped, and there is ONE summary call."""
    narrative = FIXTURE["narrative"]
    d_rows = len(FIXTURE["codes"])
    sent: list[dict] = []
    original_budget = si._narrative_budget
    si._narrative_budget = lambda system, overhead: 20_000
    try:
        out = si.summarize(
            _extracting_client(sent), FIXTURE["inspection_type"], False, None, narrative,
            state_code="MN", deficiency_count=d_rows, record_date=FIXTURE["inspection_date"],
        )
    finally:
        si._narrative_budget = original_budget
    extract_calls = [c for c in sent if c["system"] == si.EXTRACT_SYSTEM_PROMPT]
    summary_calls = [c for c in sent if c["system"] != si.EXTRACT_SYSTEM_PROMPT]
    assert len(extract_calls) >= 5
    assert len(summary_calls) == 1
    assert out
    assert "16 correction orders" in out
    assert "licensing survey" not in out.lower()
    assert "$" not in out
    assert "June" not in out and "July" not in out  # form boilerplate is not the survey date
    # The stored summary is capped at about six sentences. The header keeps the true total.
    assert out.count(_SAFE_DESCRIPTION) == 3
    assert "The report lists 13 further correction orders." in out
    final_user = summary_calls[0]["messages"][0]["content"]
    assert f"Cited deficiencies on file: {d_rows}" in final_user
    tag_lines = [line for line in final_user.splitlines() if line.startswith("- tag ")]
    tags = [line.split(":", 1)[0][len("- tag "):] for line in tag_lines]
    assert len(tags) == len(set(tags)), "a tag is listed twice"
    assert sorted(tags) == sorted(FIXTURE["codes"])
    assert len(tags) == d_rows
    assert "many problems" not in final_user
    assert "99 violations" not in final_user
    source = " ".join(narrative.split()).lower()
    for quote in re.findall(r'finding: "([^"]+)"', final_user):
        assert " ".join(quote.split()).lower() in source
    listed = final_user.split("deduplicated on tag plus finding.", 1)[1]
    assert re.search(r"\b(\d+|sixteen) (correction orders|violations|deficiencies)\b", listed, re.I) is None


def test_merge_dedupes_tag_plus_finding() -> None:
    chunk_a = "0510 not met as evidenced by: the licensee failed to keep the log current."
    chunk_b = "0510 continued. the licensee failed to keep the log current. 0480 the licensee failed to post hours."
    items_a = [{"tag": "0510", "kind": "finding", "quote": "the licensee failed to keep the log current."}]
    items_b = [
        {"tag": "0 510", "kind": "finding", "quote": "The licensee  failed to keep the log current."},
        {"tag": "0480", "kind": "finding", "quote": "the licensee failed to post hours."},
        {"tag": "0480", "kind": "finding", "quote": "failed to post hours"},
    ]
    merged, stats = si.merge_items([chunk_a, chunk_b], [si.parse_items(json.dumps(items_a)), si.parse_items(json.dumps(items_b))])
    assert [(m["tag"], m["quote"]) for m in merged] == [
        ("0510", "the licensee failed to keep the log current."),
        ("0480", "the licensee failed to post hours."),
    ]
    assert stats["dropped_duplicate"] == 1 and stats["dropped_contained"] == 1
    assert si.parse_items("I cannot help with that.") == []


def test_boundary_tag_survives_once() -> None:
    """02360 starts at the end of chunk 2 and finishes in chunk 3. It must be kept once, with 02310."""
    c1 = "02310 not met as evidenced by the licensee failed to post the hours of operation for residents."
    c2 = "The complaint continued. 02360 not met as evidenced by the licensee failed to "
    c3 = "keep medications locked in the cabinet at all times."
    q10 = "the licensee failed to post the hours of operation for residents."
    q60 = "the licensee failed to keep medications locked in the cabinet at all times."
    assert q60 not in c2 and q60 not in c3
    assert q60 in (c2 + c3)
    tagged = [
        [{"tag": "02310", "kind": "finding", "quote": q10}],
        [{"tag": "02360", "kind": "finding", "quote": q60}],
        [{"tag": "02360", "kind": "finding", "quote": q60}],
    ]
    merged, _stats = si.merge_items(
        [c1, c2, c3],
        [si.parse_items(json.dumps(chunk)) for chunk in tagged],
    )
    tags = [item["tag"] for item in merged]
    assert tags.count("02310") == 1
    assert tags.count("02360") == 1
    # Same seam, but the continuation comes back without a tag. The open tag on chunk 2 claims it.
    untagged = [
        [{"tag": "02310", "kind": "finding", "quote": q10}],
        [],
        [{"tag": None, "kind": "finding", "quote": q60}],
    ]
    merged_open, _stats_open = si.merge_items(
        [c1, c2, c3],
        [si.parse_items(json.dumps(chunk)) for chunk in untagged],
    )
    open_tags = [item["tag"] for item in merged_open]
    assert open_tags.count("02310") == 1
    assert open_tags.count("02360") == 1


def test_header_copies_facts_and_omits_gaps() -> None:
    """Counts, the date, and the visit wording are copied. Unknown fields and a zero count are left out."""
    source = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "total amount you are assessed is $1,250."
    )
    header = asm.build_header(state_code="MN", source=source, finding_count=2, penalty="$1,250")
    assert header == (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "It issued 2 correction orders. Fines totaling $1,250 were assessed."
    )
    assert "licensing survey" not in header.lower()
    empty = asm.build_header(
        state_code="MN",
        source="The licensee failed to post the hours.",
        finding_count=0,
        penalty=None,
    )
    assert empty == ""
    assert "0 citations" not in empty
    assert "no deficiencies" not in empty.lower()
    assert "clean record" not in empty.lower()
    texas = asm.build_header(
        state_code="TX",
        source="The narrative says the home had a clean record and no deficiencies.",
        finding_count=0,
        penalty=None,
    )
    assert "clean record" not in texas.lower()
    assert "no deficiencies" not in texas.lower()
    assert "0 citations" not in texas
    # A surveyor's clock time is not the survey date.
    clock = "On July 17, 2023, at 11:20 a.m. the surveyor observed the dining room."
    assert asm.survey_date_as_written(clock) is None


def test_penalty_latest_letter_and_followup_label() -> None:
    """An amended letter replaces the earlier total. A later no-fine letter clears it."""
    revised = (
        "total amount you are assessed is $9,500. "
        "This amount is stricken. total amount you are assessed is $12,500."
    )
    assert asm.latest_assessed_penalty(revised) == "$12,500"
    cleared = "total amount you are assessed is $9,500. The revised letter says no fine."
    assert asm.latest_assessed_penalty(cleared) is None
    single = "total amount you are assessed is $1,250."
    assert asm.latest_assessed_penalty(single) == "$1,250"
    plan = json.loads((ROOT / "scrapers" / "followup_fine_label_plan.json").read_text())
    for row in plan["rows"][:2]:
        label = asm.followup_fine_sentence(row["printed_amount"], row["followup_letter_date_display"])
        assert label == row["proposed_label"]
        assert row["printed_amount"] in label
        assert row["followup_letter_date_display"] in label
    header = asm.build_header(
        state_code="MN",
        source="On June 1, 2023, the Minnesota Department of Health completed a survey.",
        finding_count=1,
        penalty="$9,500",
        followup_amount=plan["rows"][0]["printed_amount"],
        followup_letter_date=plan["rows"][0]["followup_letter_date_display"],
    )
    assert plan["rows"][0]["proposed_label"] in header
    assert "Fines totaling" not in header


def test_description_gate() -> None:
    """A digit, a dollar sign, report-says, an identifier, or a made-up visit label is not stored."""
    source = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "0510 not met as evidenced by the licensee failed to post the hours."
    )
    base = {
        "state_code": "MN",
        "source": source,
        "d_tags": ["0510"],
        "finding_count": 1,
        "penalty": None,
    }

    def run(
        description: str,
        tags: list[dict] | None = None,
        count: int = 1,
        d_tags: list[str] | None = None,
        notes: list[str] | None = None,
    ):
        payload = tags if tags is not None else [{"tag": "0510", "description": description}]
        text, err = asm.assemble_summary(
            state_code="MN",
            source=source,
            descriptions=payload,
            d_tags=["0510"] if d_tags is None else d_tags,
            finding_count=count,
            penalty=None,
            notes=notes,
        )
        return text, err

    good, err = run("The licensee failed to post the hours.")
    assert err is None and good
    assert "March 10, 2024" in good
    assert "full survey" in good
    assert "1 correction order" in good
    assert "licensing survey" not in good.lower()
    assert run("The licensee failed to post 3 items.")[0] is None
    assert run("A fine of $500 was listed.")[0] is None
    assert run("The report says the hallway was dark.")[0] is None
    assert run("Resident #2 missed a meal.")[0] is None
    assert "resident or staff identifier" in asm.description_problems("Resident #2 missed a meal.", source, "MN")
    assert run("This was a licensing survey.")[0] is None
    assert run("The licensee failed to post the hours.", count=2)[0] is None
    # An extra tag that matches no row is dropped. The matching sentence stores.
    extra_notes: list[str] = []
    extra, extra_err = run(
        "",
        tags=[
            {"tag": "0510", "description": "The licensee failed to post the hours."},
            {"tag": "0999", "description": "The licensee failed to keep a log."},
        ],
        count=1,
        notes=extra_notes,
    )
    assert extra_err is None and extra and "post the hours" in extra
    assert "keep a log" not in extra
    assert any("dropped extra" in note for note in extra_notes)
    missing, missing_err = run("", tags=[], count=1)
    assert missing is None and missing_err
    # A second sentence for the same row is the extra. The first one stores.
    dup_notes: list[str] = []
    dup, dup_err = run(
        "",
        tags=[
            {"tag": "0510", "description": "The licensee failed to post the hours."},
            {"tag": "0510", "description": "The licensee failed to post the hours again."},
        ],
        count=1,
        notes=dup_notes,
    )
    assert dup_err is None and dup and "post the hours." in dup
    assert "again" not in dup
    assert any("dropped extra" in note for note in dup_notes)
    del base


def _json_client(payload: str) -> types.SimpleNamespace:
    class _Messages:
        def create(self, **kw):
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=payload)])

    return types.SimpleNamespace(messages=_Messages())


def test_mocked_model_bad_description_stores_nothing() -> None:
    """A wrong count falls back to the report. An extra tag is dropped. An empty reply stores nothing."""
    source = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "0510 not met as evidenced by the licensee failed to post the hours."
    )
    kwargs = dict(
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )

    def run(payload: str):
        return si.summarize(_json_client(payload), "survey", False, None, source, **kwargs)

    good = run(json.dumps([{"tag": "0510", "description": "The licensee failed to post the hours."}]))
    assert good
    assert "full survey" in good
    assert "1 correction order" in good
    assert "March 10, 2024" in good
    assert "$" not in good
    assert "licensing survey" not in good.lower()
    digit = run(json.dumps([{"tag": "0510", "description": "The licensee failed to post 3 hours."}]))
    assert digit and "post the hours" in digit and "3 hours" not in digit
    extra = run(json.dumps([
        {"tag": "0510", "description": "The licensee failed to post the hours."},
        {"tag": "0999", "description": "The licensee failed to keep a log."},
    ]))
    assert extra and "post the hours" in extra and "keep a log" not in extra
    assert run(json.dumps([])) is None


def test_model_profile_required() -> None:
    """No profile, no call, nothing stored."""
    saved = os.environ.pop("MODEL_PROFILE", None)
    called: list[dict] = []

    class _Messages:
        def create(self, **kw):
            called.append(kw)
            return types.SimpleNamespace(content=[types.SimpleNamespace(text="[]")])

    try:
        out = si.summarize(
            types.SimpleNamespace(messages=_Messages()),
            "visit",
            False,
            None,
            "The licensee failed to post the hours.",
            state_code="CA",
            deficiency_count=0,
        )
        assert out is None
        assert called == []
        assert si.model_name() is None
    finally:
        os.environ["MODEL_PROFILE"] = saved or "haiku"


def test_no_findings_and_length_limit() -> None:
    for reply in (si._NO_FINDINGS, "x" * (si._MAX_SUMMARY_CHARS + 1)):
        class _Messages:
            def create(self, **kw):
                return types.SimpleNamespace(content=[types.SimpleNamespace(text=reply)])
        out = si.summarize(types.SimpleNamespace(messages=_Messages()), "complaint", True, None, "Form text only.", state_code="MN")
        assert out is None


def _pilot(prefix: str) -> dict:
    if not hasattr(_pilot, "rows"):
        _pilot.rows = json.loads((ROOT / "scripts" / "testdata" / "pilot_rows_v8.json").read_text())
    return next(row for row in _pilot.rows if row["id"].startswith(prefix))


def _gate(row: dict, descriptions: list[dict], **kwargs):
    count = kwargs.pop("finding_count", row["tdc"])
    return asm.assemble_summary(
        state_code=row["state"],
        source=row["narrative"],
        descriptions=descriptions,
        d_tags=kwargs.pop("d_tags", None),
        finding_count=count,
        penalty=kwargs.pop("penalty", asm.latest_assessed_penalty(row["narrative"], row.get("cmp"))),
        inspection_date=row["inspection_date"],
        inspection_type=row.get("inspection_type"),
        defs=kwargs.pop("defs", None),
        facility=row.get("facility"),
        notes=kwargs.pop("notes", None),
    )


def test_v6_check_sites_are_mapped() -> None:
    """Every v6 check site is ported, already covered, or a dropped length rule."""
    from _summary_ground import V6_CHECK_SITES, v6_site_counts

    assert len(V6_CHECK_SITES) == 59
    counts = v6_site_counts()
    assert counts == {"ported": 46, "covered": 8, "dropped": 5}
    dropped = [line for line, status, _name in V6_CHECK_SITES if status == "dropped"]
    assert dropped == [309, 314, 315, 316, 317]


def test_grounding_catches_the_pilot_errors() -> None:
    """The five stored errors are rejected, and a description copied from the same finding is kept."""
    fdd = _pilot("fdd54f3c")
    bad_fdd = [
        {"tag": None, "description": "Staff files did not contain proof of required annual training"},
        {"tag": None, "description": "Staff files did not contain proof of TB test"},
        {"tag": None, "description": "Emergency evacuation chair is located in one stairwell only"},
    ]
    text, err = _gate(fdd, bad_fdd)
    assert text is None
    # Missing punctuation only warns. The row still holds because "staff files"
    # widens "one out of six".
    assert err and "one out of six" in err
    evidence, _how = asm._evidence_for(fdd["narrative"], None, [])
    tb_problems = asm.description_problems(
        bad_fdd[1]["description"], fdd["narrative"], "CA",
        evidence=evidence, inspection_date=fdd["inspection_date"],
    )
    assert any("one out of six" in problem for problem in tb_problems)
    good_fdd = [
        {"tag": None, "description": "Six out of six staff files did not contain proof of required annual training."},
        {"tag": None, "description": "One out of six staff files did not have proof of a TB test."},
        {"tag": None, "description": "There is a emergency evacuation chair in one stairwell only."},
    ]
    kept, kept_err = _gate(fdd, good_fdd, penalty=None)
    assert kept_err is None and kept and "3 citations" in kept

    hot = _pilot("bf1bb029")
    limit = "Hot water temperature in a resident apartment unit on the second floor measured above the regulatory limit."
    late = "The licensee failed to submit required updated and current documents by the specified deadline."
    hot_evidence, _how = asm._evidence_for(hot["narrative"], None, [])
    limit_problems = asm.description_problems(
        limit, hot["narrative"], "CA", evidence=hot_evidence, inspection_date=hot["inspection_date"],
    )
    late_problems = asm.description_problems(
        late, hot["narrative"], "CA", evidence=hot_evidence, inspection_date=hot["inspection_date"],
    )
    assert _gate(hot, [{"tag": None, "description": limit}], finding_count=1)[0] is None
    assert any("regulatory" in problem for problem in limit_problems)
    assert _gate(hot, [{"tag": None, "description": late}], finding_count=1)[0] is None
    assert any("failed to submit" in problem for problem in late_problems)
    hot_ok, hot_err = _gate(hot, [{"tag": None, "description": "Hot water temperature in a resident apartment was tested."}], finding_count=1, penalty=None)
    due_ok, due_err = _gate(hot, [{"tag": None, "description": "Updated and current documents are to be submitted."}], finding_count=1, penalty=None)
    assert hot_err is None and hot_ok
    assert due_err is None and due_ok

    mn = _pilot("407d1544")
    questioned = (
        "When questioned, the staff member acknowledged not performing hand hygiene "
        "before or after resident care."
    )
    ombuds = (
        "The posting lacked contact information for the Office of Ombudsman for Long-Term Care "
        "and information for reporting suspected maltreatment."
    )
    assert _gate(mn, [{"tag": "0510", "description": questioned}], finding_count=1, d_tags=["0510"])[0] is None
    q_err = _gate(mn, [{"tag": "0510", "description": questioned}], finding_count=1, d_tags=["0510"])[1]
    assert q_err and "questioned" in q_err
    assert _gate(mn, [{"tag": "0550", "description": ombuds}], finding_count=1, d_tags=["0550"])[0] is None
    o_err = _gate(mn, [{"tag": "0550", "description": ombuds}], finding_count=1, d_tags=["0550"])[1]
    assert o_err and "ombudsman" in o_err
    fixed = [
        {"tag": "0480", "description": "The licensee failed to ensure food was prepared and served according to the Minnesota Food Code."},
        {"tag": "0510", "description": "The staff acknowledged not performing hand hygiene and stated he forgot."},
        {"tag": "0550", "description": "The licensee failed to post the required information related to the grievance procedure."},
    ]
    stored, stored_err = _gate(mn, fixed, finding_count=3, d_tags=["0480", "0510", "0550"])
    assert stored_err is None and stored
    assert "$500.00" in stored
    assert "ombudsman" not in stored.lower()

    oregon = _pilot("3e155a98")
    swapped = (
        "Residents had a financial agreement and rent responsibility form separate from the residency "
        "agreement that was not reviewed by the licensee for compliance with rules."
    )
    assert _gate(oregon, [{"tag": "V6219", "description": swapped}], finding_count=1)[0] is None
    swap_err = _gate(oregon, [{"tag": "V6219", "description": swapped}], finding_count=1)[1]
    assert swap_err and "licensee" in swap_err
    lla, lla_err = _gate(
        oregon,
        [{"tag": "V6219", "description": "This form was not reviewed by LLA."}],
        finding_count=1,
        penalty=None,
    )
    assert lla_err is None and lla and "LLA" in lla


def test_clean_pilot_drafts_still_pass() -> None:
    """Three drafts the hand check marked clean stay stored."""
    drafts = {
        "a9d6185e": "One staff member on the facility guardian roster was not associated with the facility and did not have a criminal record clearance or exemption approval on file. The staff member was hired as a minor, became eighteen years old, and has not obtained criminal record clearance. The administrator removed the staff member from the schedule until criminal record clearance is obtained.",
        "f62c9930": "Medication inventory revealed that dates of administration of medications could not be verified as no start date was documented and an accurate medication count could not be confirmed.",
        "060f49a8": "The licensee failed to ensure required annual dementia care training for a direct-care employee. The employee's training record lacked documentation of the required hours of dementia care training in the specified timeframe.",
    }
    for key, description in drafts.items():
        row = _pilot(key)
        tag = "01540" if key == "060f49a8" else None
        text, err = _gate(
            row,
            [{"tag": tag, "description": description}],
            finding_count=1,
            d_tags=[tag] if tag else None,
            penalty=None,
        )
        assert err is None and text, key


def test_extra_description_is_rejected() -> None:
    """c2add82e returned three descriptions for two deficiency rows."""
    row = _pilot("c2add82e")
    descriptions = [
        {"tag": None, "description": "The facility did not display a PUB475 poster in a visible area."},
        {"tag": None, "description": "One staff member worked at the facility without a background clearance."},
        {"tag": None, "description": "Two staff members were missing a health screening."},
    ]
    text, err = _gate(row, descriptions, finding_count=2, penalty=None)
    assert text is None
    assert err and "count" in err


def test_oregon_tags_and_minnesota_substantiation() -> None:
    """Oregon tags are accepted when no deficiency-table tags were passed. MN-SUBST is not a deficiency."""
    oregon = {
        "2ba83b45": [
            {"tag": "A1415", "description": "Some caregivers were scheduled to work together and none of them had Recordkeeping B."},
            {"tag": "A2525", "description": "The resident info sheet has DNR marked on it."},
            {"tag": "A3355", "description": "The licensor observed the backup operator complete the EPP Certification of Training."},
        ],
        "5dc192c7": [
            {"tag": "C0242", "description": "The facility failed to provide a daily program of social and recreational activities."},
            {"tag": "C0252", "description": "The facility failed to ensure the move-in evaluation contained all required elements."},
        ],
        "fe96a34c": [
            {"tag": "A3110", "description": "Operator did not have an annual furnace inspection report."},
            {"tag": "A3250", "description": "Fire extinguishers on both levels of the home were last serviced in June."},
            {"tag": "A3355", "description": "EPP notification information sheet was missing two residents name's."},
        ],
    }
    for key, descriptions in oregon.items():
        row = _pilot(key)
        text, err = _gate(row, descriptions, penalty=None)
        assert err is None and text, (key, err)
        assert "tag not in D rows" not in (err or "")
        if row.get("inspection_type") == "Re-Licensure":
            assert "re-licensure" in text.lower()
    indexed = _pilot("2ba83b45")
    by_index = [
        {"tag": "1", "description": oregon["2ba83b45"][0]["description"]},
        {"tag": "2", "description": oregon["2ba83b45"][1]["description"]},
        {"tag": "3", "description": oregon["2ba83b45"][2]["description"]},
    ]
    text, err = _gate(indexed, by_index, penalty=None)
    assert err is None and text

    one = _pilot("f9d77b5c")
    text, err = _gate(
        one,
        [{"tag": "02360", "description": "The facility failed to ensure one of one resident was free from maltreatment."}],
        defs=one["defs"],
        penalty=None,
    )
    assert err is None and text
    assert "1 correction order" in text
    assert "2 correction" not in text
    assert "Maltreatment occurred." in text
    two = _pilot("0877ce83")
    text, err = _gate(
        two,
        [
            {"tag": "02310", "description": "The licensee failed to provide care and assisted living services according to an up-to-date service plan."},
            {"tag": "02360", "description": "The facility failed to ensure one of one resident was free from maltreatment."},
        ],
        defs=two["defs"],
        penalty=None,
    )
    assert err is None and text
    assert "2 correction orders" in text
    assert "3 correction" not in text


def test_rejection_retry_then_hold() -> None:
    """A factual hold is sent back once. If the retry still fails, the report's sentence is stored."""
    import io
    from contextlib import redirect_stdout

    source = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "0510 not met as evidenced by the licensee failed to post the hours."
    )

    class _Once:
        def __init__(self) -> None:
            self.calls: list[dict] = []

        def create(self, **kw):
            self.calls.append(kw)
            if len(self.calls) == 1:
                text = '[{"tag": "0510", "description": "The licensee failed to post 3 hours."}]'
            else:
                text = '[{"tag": "0510", "description": "The licensee failed to post the hours."}]'
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=text)])

    good = _Once()
    out = si.summarize(
        types.SimpleNamespace(messages=good), "survey", False, None, source,
        state_code="MN", deficiency_count=1, d_tags=["0510"], record_date="2024-03-10",
    )
    assert out and "post the hours" in out
    assert len(good.calls) == 2
    assert "digit or dollar sign" in good.calls[1]["messages"][0]["content"]

    class _Always:
        def __init__(self) -> None:
            self.calls: list[dict] = []

        def create(self, **kw):
            self.calls.append(kw)
            text = '[{"tag": "0510", "description": "The licensee failed to post 3 hours."}]'
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=text)])

    bad = _Always()
    buf = io.StringIO()
    with redirect_stdout(buf):
        held = si.summarize(
            types.SimpleNamespace(messages=bad), "survey", False, None, source,
            state_code="MN", deficiency_count=1, d_tags=["0510"], record_date="2024-03-10",
        )
    assert held and "post the hours" in held and "3 hours" not in held
    assert len(bad.calls) == 2
    assert "fallback:" in buf.getvalue()
    assert "digit or dollar sign" in bad.calls[1]["messages"][0]["content"]


def test_forced_chunk_merge_on_long_row() -> None:
    """A long real report split into three or more chunks loses no text and keeps each tag once."""
    row = _pilot("6838c917")
    narrative = row["narrative"]
    codes = [item["code"] for item in row["defs"]]
    assert len(narrative) > 50_000
    assert len(codes) == 7
    sent: list[dict] = []

    def extract(chunk: str) -> str:
        flat = " ".join(chunk.split())
        items = []
        for tag in codes:
            if not re.search(r"\b" + tag[0] + r"\s?" + tag[1:] + r"\b", flat):
                continue
            found = _FAIL.search(flat)
            if found:
                items.append({"tag": tag, "kind": "finding", "quote": found.group(0)})
        return json.dumps(items)

    original = si._narrative_budget
    si._narrative_budget = lambda system, overhead: 8_000
    try:
        out = si.summarize(
            _extracting_client(sent, extract), row["inspection_type"], False, None, narrative,
            state_code="MN", deficiency_count=len(codes), record_date=row["inspection_date"],
        )
    finally:
        si._narrative_budget = original
    extract_calls = [call for call in sent if call["system"] == si.EXTRACT_SYSTEM_PROMPT]
    summary_calls = [call for call in sent if call["system"] != si.EXTRACT_SYSTEM_PROMPT]
    assert len(extract_calls) >= 3
    delivered = []
    for number, call in enumerate(extract_calls, 1):
        user = call["messages"][0]["content"]
        start = user.index("Text:\n") + len("Text:\n")
        end = user.index(f"\n\nEnd of part {number}.")
        delivered.append(user[start:end])
    assert "".join(delivered) == narrative
    assert out
    assert "7 correction orders" in out
    assert out.count(_SAFE_DESCRIPTION) == 3
    assert "The report lists 4 further correction orders." in out
    final_user = summary_calls[0]["messages"][0]["content"]
    tags = [line.split(":", 1)[0][len("- tag "):] for line in final_user.splitlines() if line.startswith("- tag ")]
    assert tags == list(dict.fromkeys(tags))
    assert sorted(tags) == sorted(codes)


def test_zero_citation_line_is_code_only() -> None:
    """A published visit with no deficiencies gets one fixed line. Texas and missing text get nothing."""
    called: list[dict] = []

    class _Messages:
        def create(self, **kw):
            called.append(kw)
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=si._NO_FINDINGS)])

    client = types.SimpleNamespace(messages=_Messages())
    reports = {
        "CA": "On March 10, 2024, the California Department of Social Services completed a full survey. No deficiencies were cited during this visit at the home.",
        "MN": "On March 10, 2024, the Minnesota Department of Health completed a full survey. No deficiencies were cited during this visit at the home.",
        "OR": "On March 10, 2024, the Oregon Department of Human Services completed a full survey. No deficiencies were cited during this visit at the home.",
    }
    for state, narrative in reports.items():
        out = si.summarize(
            client, "survey", False, None, narrative,
            state_code=state, deficiency_count=0, published=True, record_date="2024-03-10",
        )
        assert out and "No deficiencies were cited at this visit." in out
        assert "0 citations" not in out
        assert "clean record" not in out.lower()
    assert called == []
    before = len(called)
    tx = si.summarize(
        client, "survey", False, None, reports["CA"],
        state_code="TX", deficiency_count=0, published=True, record_date="2024-03-10",
    )
    missing = si.summarize(client, "survey", False, None, "", state_code="CA", deficiency_count=0, published=True)
    stub = si.summarize(
        client, "survey", False, None, "page not found " * 12,
        state_code="CA", deficiency_count=0, published=True,
    )
    cited = (
        "On March 10, 2024, the California Department of Social Services completed a full survey. "
        "The licensee failed to post the hours. No deficiencies were cited."
    )
    not_clear = si.summarize(
        client, "survey", False, None, cited,
        state_code="CA", deficiency_count=0, published=True, record_date="2024-03-10",
    )
    assert tx is None and missing is None and stub is None
    assert not_clear is None
    unpublished = si.summarize(
        client, "survey", False, None, reports["CA"],
        state_code="CA", deficiency_count=0, published=False, record_date="2024-03-10",
    )
    assert unpublished is None
    assert len(called) == before + 1  # unpublished, Texas, and stubs never reach the model
    assert all(
        "No deficiencies were cited at this visit." not in (item or "")
        for item in (tx, missing, stub, not_clear, unpublished)
    )


def _v9(prefix: str) -> dict:
    if not hasattr(_v9, "rows"):
        _v9.rows = json.loads((ROOT / "scripts" / "testdata" / "pilot_rows_v9.json").read_text())
    return next(row for row in _v9.rows if row["id"].startswith(prefix))


def _v9_raw(prefix: str, index: int = 0) -> str:
    if not hasattr(_v9_raw, "drafts"):
        _v9_raw.drafts = json.loads((ROOT / "scripts" / "testdata" / "pilot_drafts_v9.json").read_text())
    return _v9_raw.drafts[prefix][index]


def _gate_v9(prefix: str, index: int = 0):
    """The real draft, with the deficiency rows main() now passes in."""
    row = _v9(prefix)
    return asm.assemble_summary(
        state_code=row["state"],
        source=row["narrative"],
        descriptions=asm.parse_descriptions(_v9_raw(prefix, index)),
        d_tags=None,
        finding_count=row["tdc"],
        penalty=None,
        inspection_date=row.get("inspection_date"),
        inspection_type=row.get("inspection_type"),
        defs=row.get("defs"),
        facility=row.get("facility"),
    )


def test_v10_false_rejections_now_pass() -> None:
    """Drafts the v9 gate rejected for shape, not for a false fact, are stored.

    08a32406 restates the rule (shall, must, needs to), so that draft is held.
    81ab14f4's passing draft is the second one: "determined" and the source's
    "determination" are the same word. The first draft still says "two", and that
    count is not in the finding.
    """
    for prefix in ("83ab8c41", "68459116", "25c72326", "c3a8bb6e"):
        text, err = _gate_v9(prefix)
        assert err is None and text, (prefix, err)
    ruled, ruled_err = _gate_v9("08a32406")
    assert ruled is None and ruled_err and "rule text" in ruled_err
    text, err = _gate_v9("81ab14f4", 1)
    assert err is None and text, err
    assert "determined" in text.lower()
    early, early_err = _gate_v9("81ab14f4", 0)
    assert early is None and early_err and "two" in early_err


def test_v10_shape_rules_still_reject_a_real_miss() -> None:
    """A different number, a cite from another visit, a name, or a digit still fails."""
    wrong_number, wrong_err = asm.assemble_summary(
        state_code="MN",
        source="0800 not met as evidenced by the licensee failed to post the hours.",
        descriptions=[{"tag": "0810", "description": "The licensee failed to post the hours."}],
        d_tags=["0800"],
        finding_count=1,
        penalty=None,
    )
    assert wrong_number is None and wrong_err

    cited = _v9("68459116")
    foreign, foreign_err = asm.assemble_summary(
        state_code="CA",
        source=cited["narrative"],
        descriptions=[{"tag": "87411(a)", "description": "The licensee failed to offer a refund."}],
        d_tags=None,
        finding_count=1,
        penalty=None,
        defs=cited["defs"],
        facility=cited.get("facility"),
    )
    assert foreign is None and foreign_err and "cite" in foreign_err

    named, named_err = asm.assemble_summary(
        state_code="CA",
        source=cited["narrative"],
        descriptions=[{"tag": None, "description": "Grace Donato reviewed the admission agreement."}],
        d_tags=None,
        finding_count=1,
        penalty=None,
        defs=cited["defs"],
        facility=cited.get("facility"),
    )
    assert named is None and named_err and "Grace" in named_err

    training = _v9("08a32406")
    patio = asm.tag_span(training["narrative"], "V6313", ["V5759", "V6313"])
    course = asm.tag_span(training["narrative"], "V5759", ["V5759", "V6313"])
    assert patio and "LGBTQIA2S+" not in patio
    assert asm.digit_problem("The back patio needs LGBTQIA2S+ training.", patio)
    assert asm.digit_problem("The provider completed LGBTQIA2S+ training.", course) is None
    assert asm.digit_problem(
        "The licensee failed to care for 2 residents.",
        "The licensee failed to care for 2 residents.",
    )
    assert asm.digit_problem("A fine of $500 was listed.", course)


def test_v10_zero_line_uses_the_body_not_the_form_header() -> None:
    """1f13c4d3 is a complaint. The only 'SURVEY' is the form header, so it is not the visit.

    A complaint with nothing cited does not get the zero line.
    """
    row = _v9("1f13c4d3")
    old = "The Minnesota Department of Health completed a SURVEY. No deficiencies were cited at this visit."
    assert "survey" in old.lower()
    assert asm.visit_type_as_written("DATE SURVEY AND PLAN OF CORRECTION") is None
    assert asm.visit_type_as_written(row["narrative"], "complaint") == "complaint investigation"
    out = si.summarize(
        None,
        row["inspection_type"],
        True,
        None,
        row["narrative"],
        state_code="MN",
        deficiency_count=0,
        published=True,
        record_date=str(row["inspection_date"]),
    )
    assert out is None


def test_v10_dry_run_is_the_default_and_defs_are_passed() -> None:
    """Nothing is written unless --write is set. The gate receives the deficiency rows."""
    writes: list[str] = []
    seen: dict = {}

    class _Cursor:
        def __init__(self):
            self.sql = ""
            self.rowcount = 1

        def execute(self, sql, params=None):
            self.sql = sql
            if "UPDATE inspections" in sql:
                writes.append(sql)

        def fetchall(self):
            if "immediate_jeopardy" in self.sql:
                return [(
                    "id-1", "0800", "Type B", False, "the rule",
                    "the licensee failed to post the hours of operation.", None,
                )]
            return [(
                "id-1", "survey", False, None,
                "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
                "0800 not met as evidenced by the licensee failed to post the hours of operation.",
                "Home", "MN", False, 1, "2024-03-10", True, None,
            )]

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class _Conn:
        def cursor(self):
            return _Cursor()

        def commit(self):
            return None

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def connect(_url):
        return _Conn()

    def summarize_fn(*args, **kwargs):
        seen["defs"] = kwargs.get("defs")
        return "The licensee failed to post the hours."

    saved = si.DATABASE_URL
    si.DATABASE_URL = "postgres://example"
    try:
        for argv in ([], ["--dry-run"], ["--write", "--dry-run"]):
            writes.clear()
            si.main(argv, connect=connect, summarize_fn=summarize_fn)
            assert writes == [], argv
        writes.clear()
        seen.clear()
        si.main(["--write"], connect=connect, summarize_fn=summarize_fn)
        assert len(writes) == 1
        assert seen["defs"][0]["code"] == "0800"
        assert seen["defs"][0]["class"] == "Type B"
        assert seen["defs"][0]["ij"] is False
    finally:
        si.DATABASE_URL = saved


def test_v10_many_findings_are_one_call_each() -> None:
    """da8830a7 has 45 findings. Each call sees that finding's narrative, and no tag is dropped.

    The report wording is a complaint investigation and the row is not a complaint, so nothing
    is stored. The cutoff is 20 because a 16-finding report already survives the chunk merge.
    """
    assert si.PER_FINDING_LIMIT == 20
    row = _v9("da8830a7")
    assert len(row["defs"]) == 45
    calls: list[dict] = []

    class _Messages:
        def create(self, **kwargs):
            calls.append(kwargs)
            user = kwargs["messages"][0]["content"]
            if "the licensee failed to" in user.lower():
                sentence = "The licensee failed to."
            else:
                sentence = "The facility failed to."
            return types.SimpleNamespace(content=[types.SimpleNamespace(
                text=json.dumps([{"tag": None, "description": sentence}])
            )])

    client = types.SimpleNamespace(messages=_Messages())
    out = si.summarize(
        client,
        row["inspection_type"],
        bool(row["is_complaint"]),
        row.get("outcome"),
        row["narrative"],
        state_code=row["state"],
        deficiency_count=row["tdc"],
        record_date=str(row["inspection_date"]),
        published=bool(row["publishable"]),
        defs=row["defs"],
        facility=row.get("facility"),
    )
    # The report's own wording is a complaint investigation, and the row is not a complaint.
    assert out is None
    assert len(calls) == 45
    users = [call["messages"][0]["content"] for call in calls]
    assert not any("Report part" in user for user in users)
    for item in row["defs"]:
        narrative = item["inspector_narrative"]
        matched = [user for user in users if f"Tag: {item['code']}" in user]
        assert len(matched) == 1, item["code"]
        assert narrative in matched[0]
        assert len(narrative) > 100


def test_header_omits_a_date_that_disagrees() -> None:
    """The report date is used only when it is the inspection row's date."""
    source = "On August 7, 2024, the Minnesota Department of Health completed a standard survey."
    omitted = asm.build_header(
        state_code="MN", source=source, finding_count=1, penalty=None, inspection_date="2024-09-30",
    )
    assert "August" not in omitted
    assert "standard survey" in omitted
    kept = asm.build_header(
        state_code="MN", source=source, finding_count=1, penalty=None, inspection_date="2024-08-07",
    )
    assert "August 7, 2024" in kept


def _v10(prefix: str) -> dict:
    if not hasattr(_v10, "rows"):
        _v10.rows = json.loads((ROOT / "scripts" / "testdata" / "pilot_rows_v10.json").read_text())
    return next(row for row in _v10.rows if row["id"].startswith(prefix))


def _v10_descriptions(prefix: str, index: int = 0) -> list[dict]:
    if not hasattr(_v10_descriptions, "drafts"):
        _v10_descriptions.drafts = json.loads(
            (ROOT / "scripts" / "testdata" / "pilot_drafts_v10.json").read_text()
        )
    parsed = asm.parse_descriptions(_v10_descriptions.drafts[prefix][index])
    assert parsed, prefix
    return parsed


def test_v11_false_rejections_store_and_factual_misses_hold() -> None:
    """A spelled number, a possessive, an OAR cite, and an extra tag now store.

    A number that is not in the finding still holds. cf1559fe's second draft
    still holds because it says "One" where finding 0660 says two of two.
    Three untagged descriptions for two rows (c2add82e) still hold.
    """
    from _summary_ground import stem

    assert stem("employee's") == stem("employees") == stem("employee")

    hot = _v10("5513a2cb")
    notes: list[str] = []
    text, err = _gate(hot, _v10_descriptions("5513a2cb", 0), defs=hot["defs"], notes=notes)
    assert err is None and text and "one hundred twenty" in text and "Fahrenheit" in text
    missed, missed_err = asm.assemble_summary(
        state_code="CA",
        source="Multiple taps observed to provide water above 98F.",
        descriptions=[{"tag": None, "description": "Multiple taps observed to provide water above one hundred twenty degrees Fahrenheit."}],
        d_tags=None,
        finding_count=1,
        penalty=None,
    )
    assert missed is None and missed_err and "one hundred twenty" in missed_err

    staff = _v10("cf1559fe")
    draft0, draft0_err = _gate(staff, _v10_descriptions("cf1559fe", 0), defs=staff["defs"])
    assert draft0 is None and draft0_err
    second = _v10_descriptions("cf1559fe", 1)
    one_row = [item for item in staff["defs"] if str(item.get("code")) == "0650"]
    kept, kept_err = _gate(
        staff, [second[0]], defs=one_row, finding_count=1, d_tags=["0650"],
    )
    assert kept_err is None and kept and "employee" in kept
    whole, whole_err = _gate(staff, second, defs=staff["defs"])
    assert whole is None and whole_err and "One" in whole_err

    owner = _v10("a5623f2a")
    fired, fired_err = _gate(owner, _v10_descriptions("a5623f2a", 0), defs=owner["defs"])
    assert fired_err is None and fired and "fire drills" in fired

    home = _v10("c1a62fce")
    first, first_err = _gate(home, _v10_descriptions("c1a62fce", 0), penalty=None)
    assert first_err is None and first and "First Aid" in first
    assert "dinner at evening" not in first and "at morning" not in first
    clock, clock_err = asm.assemble_summary(
        state_code="OR",
        source="Dinner was listed as 5:00 pm and Breakfast at 8:00 am.",
        descriptions=[{"tag": None, "description": "Dinner was listed at five o'clock and breakfast at eight o'clock."}],
        d_tags=None,
        finding_count=1,
        penalty=None,
    )
    assert clock_err is None and clock and "five o'clock" in clock

    plans = _v10("e08fd13f")
    extra_notes: list[str] = []
    kept_plans, plans_err = _gate(
        plans, _v10_descriptions("e08fd13f", 0), penalty=None, notes=extra_notes,
    )
    assert plans_err is None and kept_plans
    assert "has not been rewritten" not in kept_plans
    assert any("dropped extra" in note for note in extra_notes)

    kitchen = _v10("4ffcda2c")
    visit, visit_err = _gate(kitchen, _v10_descriptions("4ffcda2c", 0), defs=kitchen["defs"])
    assert visit_err is None and visit
    assert "full survey" not in visit.lower()
    assert "at this visit" in visit

    memory = _v10("aa7d1391")
    rule, rule_err = _gate(memory, _v10_descriptions("aa7d1391", 0), penalty=None)
    assert rule is None and rule_err and "licensee" in rule_err


def test_v11_retry_falls_back_per_finding_and_warnings_are_logged() -> None:
    """One bad finding is retried once, then copied from the report. Warnings are JSONL."""
    import tempfile

    home = _v10("c1a62fce")
    garbled = _v10_descriptions("c1a62fce", 2)
    garbled[1] = {
        "tag": garbled[1]["tag"],
        "description": "Meal times were ninety hours apart, with dinner at evening and breakfast at morning.",
    }

    class _Worse:
        def __init__(self) -> None:
            self.calls = 0

        def create(self, **kw):
            self.calls += 1
            if self.calls == 1:
                text = json.dumps([{
                    "tag": "V6214",
                    "description": "Meal times were 3 hours apart.",
                }])
            else:
                text = json.dumps(garbled)
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=text)])

    client = _Worse()
    stored = si.summarize(
        types.SimpleNamespace(messages=client),
        home["inspection_type"],
        False,
        None,
        home["narrative"],
        state_code=home["state"],
        deficiency_count=home["tdc"],
        record_date=str(home["inspection_date"]),
        facility=home.get("facility"),
    )
    # The retry still fails, and the regulator sentence for this report is the
    # severity block, so the row is held instead of storing that dump.
    assert client.calls == 2
    assert stored is None

    long_row = _v10("b70b2853")
    calls: list[dict] = []

    class _Each:
        def create(self, **kw):
            calls.append(kw)
            user = kw["messages"][0]["content"]
            if "Tag: 01060" in user:
                sentence = "The reading was one forty-four G point fifty-four."
            else:
                sentence = "The observation was recorded."
            return types.SimpleNamespace(content=[types.SimpleNamespace(
                text=json.dumps([{"tag": None, "description": sentence}])
            )])

    out = si.summarize(
        types.SimpleNamespace(messages=_Each()),
        long_row["inspection_type"],
        bool(long_row["is_complaint"]),
        long_row.get("outcome"),
        long_row["narrative"],
        state_code=long_row["state"],
        deficiency_count=long_row["tdc"],
        record_date=str(long_row["inspection_date"]),
        defs=long_row["defs"],
        facility=long_row.get("facility"),
    )
    assert out and "forty-four" not in out.lower()
    assert "25 correction orders" in out
    assert len(si._sentences(out)) <= 6
    closing = re.search(r"The report lists (\d+) further correction orders\.", out)
    described = out.count("The observation was recorded.")
    assert closing and int(closing.group(1)) == 25 - described
    assert len(calls) == 26

    source = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "0510 not met as evidenced by the licensee failed to post the hours."
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        summary = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post the hours",
            }])),
            "survey",
            False,
            None,
            source,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            inspection_id="row-1",
            warning_log=path,
        )
        assert summary and "post the hours" in summary
        line = json.loads(open(path).read().strip().splitlines()[-1])
        assert line["id"] == "row-1"
        assert any("punctuation" in warning for warning in line["warnings"])


def _last_warning(path: str) -> dict:
    return json.loads(open(path).read().strip().splitlines()[-1])


def test_v12_rule_text_dumps_and_oregon_counts() -> None:
    """A rule-text fallback, a tag dump, and a mismatched Oregon count hold the row.

    An Oregon report whose only extra tag is the C0000 placeholder keeps the database count.
    """
    import tempfile

    rule = "(a) Disinfectants, cleaning solutions and poisons shall be stored in a locked compartment."
    narrative = "Licensing Program Analyst conducted the annual inspection at the home. " + rule
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        out = si.summarize(
            _json_client(json.dumps([{"tag": None, "description": rule}])),
            "inspection",
            False,
            None,
            narrative,
            state_code="CA",
            deficiency_count=1,
            defs=[{
                "code": None,
                "description": rule,
                "inspector_narrative": narrative,
            }],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="ca-rule",
        )
        assert out is None
        assert "rule text" in _last_warning(path)["warnings"][0]

        fire = "87202 FIRE CLEARANCE. All facilities shall maintain a fire clearance approved by the city."
        fire_narrative = "Licensing Program Analyst conducted the annual inspection at the home. " + fire
        out = si.summarize(
            _json_client(json.dumps([{"tag": None, "description": fire}])),
            "inspection",
            False,
            None,
            fire_narrative,
            state_code="CA",
            deficiency_count=1,
            defs=[{
                "code": None,
                "description": fire,
                "inspector_narrative": fire_narrative,
            }],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="ca-fire",
        )
        assert out is None
        assert "rule text" in _last_warning(path)["warnings"][0]

    oregon_rule = (
        "Residents have the right to refuse treatment. "
        "The facility must provide meals each day at the home."
    )
    held = si.summarize(
        _json_client(json.dumps([{"tag": None, "description": "Residents have the right to refuse treatment."}])),
        "State Licensure",
        False,
        None,
        oregon_rule,
        state_code="OR",
        deficiency_count=1,
        record_date="2024-03-10",
    )
    assert held is None

    source = (
        "Inspection type(s): State Licensure. Deficiencies cited: 3. "
        "C0000: Initial Comments. "
        "C0240: The facility failed to keep the kitchen clean. "
        "C0455: The facility failed to record the meal."
    )
    good = [
        {"tag": "C0240", "description": "The facility failed to keep the kitchen clean."},
        {"tag": "C0455", "description": "The facility failed to record the meal."},
    ]
    stored = si.summarize(
        _json_client(json.dumps(good)),
        "State Licensure",
        False,
        None,
        source,
        state_code="OR",
        deficiency_count=2,
        record_date="2024-03-10",
    )
    assert stored and "2 violations" in stored and "3 violations" not in stored

    called = {"n": 0}

    class _Boom:
        def create(self, **kw):
            called["n"] += 1
            raise AssertionError("model should not be called when the counts disagree")

    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        missed = si.summarize(
            types.SimpleNamespace(messages=_Boom()),
            "State Licensure",
            False,
            None,
            source,
            state_code="OR",
            deficiency_count=1,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="or-count",
        )
        assert missed is None and called["n"] == 0
        assert _last_warning(path)["warnings"][0] == (
            "held: source tag count 2 does not match the record count 1"
        )

        dump = "Severity Level: 3 Scope: L3 Widespread Visits: 1."
        dump_narrative = "Licensing Program Analyst conducted the annual inspection at the home. " + dump
        dumped = si.summarize(
            _json_client(json.dumps([{"tag": None, "description": dump}])),
            "inspection",
            False,
            None,
            dump_narrative,
            state_code="CA",
            deficiency_count=1,
            defs=[{
                "code": None,
                "description": dump,
                "inspector_narrative": dump_narrative,
            }],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="dump",
        )
        assert dumped is None
        assert "tag or metadata dump" in _last_warning(path)["warnings"][0]


def test_v12_visit_penalty_length_and_minnesota_fallback() -> None:
    """A contradictory visit or a fine the database does not have holds the row.

    Twelve findings stay inside about six sentences, the header still says 12, and the
    closing sentence states the exact remainder. A Minnesota 'failed to' fallback still stores.
    The zero-citation line is unchanged.
    """
    import tempfile

    complaint = (
        "On March 10, 2024, the Minnesota Department of Health completed a complaint investigation. "
        "0510 not met as evidenced by the licensee failed to post the hours."
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post the hours.",
            }])),
            "standard",
            False,
            None,
            complaint,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="visit",
        )
        assert held is None
        assert "complaint investigation" in _last_warning(path)["warnings"][0]

        fine = (
            "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
            "The total amount you are assessed is $6,000. "
            "0510 not met as evidenced by the licensee failed to post the hours."
        )
        fined = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post the hours.",
            }])),
            "survey",
            False,
            None,
            fine,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            db_penalty=None,
            warning_log=path,
            inspection_id="fine",
        )
        assert fined is None
        assert "dollar penalty" in _last_warning(path)["warnings"][0]

    codes = [f"{510 + i:04d}" for i in range(12)]
    narrative = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        + " ".join(
            f"{code} not met as evidenced by the licensee failed to post the hours."
            for code in codes
        )
    )
    described = [
        {"tag": code, "description": "The licensee failed to post the hours."}
        for code in codes
    ]
    summary = si.summarize(
        _json_client(json.dumps(described)),
        "survey",
        False,
        None,
        narrative,
        state_code="MN",
        deficiency_count=12,
        d_tags=codes,
        record_date="2024-03-10",
    )
    assert summary and "12 correction orders" in summary
    assert len(si._sentences(summary)) <= 6
    kept = summary.count("The licensee failed to post the hours.")
    match = re.search(r"The report lists (\d+) further correction orders\.", summary)
    assert match and int(match.group(1)) + kept == 12

    fallback = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The licensee failed to post 9 hours.",
        }])),
        "survey",
        False,
        None,
        (
            "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
            "0510 not met as evidenced by the licensee failed to post the hours."
        ),
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert fallback and "failed to" in fallback and "9" not in fallback
    assert "further finding" not in fallback

    zero_narrative = (
        "On March 10, 2024, the California Department of Social Services completed a full survey. "
        "No deficiencies were cited during this visit at the home."
    )
    zero = si.summarize(
        _json_client("[]"),
        "survey",
        False,
        None,
        zero_narrative,
        state_code="CA",
        deficiency_count=0,
        published=True,
        record_date="2024-03-10",
    )
    unchanged = si._zero_citation_summary(
        zero_narrative,
        state_code="CA",
        inspection_type="survey",
        inspection_date="2024-03-10",
    )
    assert zero == unchanged
    assert zero and "No deficiencies were cited at this visit." in zero
    assert "further finding" not in zero


def test_v12_1_remainder_is_findings_not_sentences() -> None:
    """The closing number counts findings left out, using the header's noun.

    One short violation gets no closing line. A three-sentence finding that does
    not fit is one omitted finding. A follow-up phrase on a standard row, and an
    appended 'must correct' that the finding does not say, each hold the row.
    """
    import tempfile

    one = si.summarize(
        _json_client(json.dumps([{
            "tag": None,
            "description": "The licensee failed to post the hours.",
        }])),
        "survey",
        False,
        None,
        (
            "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
            "The licensee failed to post the hours."
        ),
        state_code="OR",
        deficiency_count=1,
        record_date="2024-03-10",
    )
    assert one and "1 violation" in one
    assert "further" not in one
    assert "5 further" not in one

    codes = [f"{510 + i:04d}" for i in range(23)]
    narrative = " ".join(
        f"{code} not met as evidenced by the licensee failed to post the hours."
        for code in codes
    )
    described = [
        {"tag": code, "description": "The licensee failed to post the hours."}
        for code in codes
    ]
    many = si.summarize(
        _json_client(json.dumps(described)),
        "standard",
        False,
        None,
        narrative,
        state_code="MN",
        deficiency_count=23,
        d_tags=codes,
        record_date="2024-03-10",
    )
    assert many and "23 correction orders" in many
    kept = many.count("The licensee failed to post the hours.")
    match = re.search(r"The report lists (\d+) further correction orders\.", many)
    assert kept == 4 and match and int(match.group(1)) == 19

    long_desc = (
        "The licensee failed to post the hours. "
        "The licensee failed to record the temperature. "
        "The licensee failed to update the log."
    )
    quad_codes = ["0510", "0520", "0530", "0540"]
    quad_narrative = " ".join(
        f"{code} not met as evidenced by the licensee failed to post the hours."
        for code in quad_codes[:3]
    ) + (
        " 0540 not met as evidenced by the licensee failed to post the hours. "
        "The licensee failed to record the temperature. "
        "The licensee failed to update the log."
    )
    quad = [
        {"tag": code, "description": "The licensee failed to post the hours."}
        for code in quad_codes[:3]
    ] + [{"tag": "0540", "description": long_desc}]
    mixed = si.summarize(
        _json_client(json.dumps(quad)),
        "standard",
        False,
        None,
        quad_narrative,
        state_code="MN",
        deficiency_count=4,
        d_tags=quad_codes,
        record_date="2024-03-10",
    )
    assert mixed and "4 correction orders" in mixed
    assert long_desc not in mixed
    assert "record the temperature" not in mixed
    short_kept = mixed.count("The licensee failed to post the hours.")
    dropped = re.search(r"The report lists (\d+) further correction order\.", mixed)
    assert short_kept == 3 and dropped and int(dropped.group(1)) == 1

    follow = (
        "On March 10, 2024, the Minnesota Department of Health completed a follow-up survey. "
        "0510 not met as evidenced by the licensee failed to post the hours."
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post the hours.",
            }])),
            "standard",
            False,
            None,
            follow,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="follow",
        )
        assert held is None
        assert "follow-up" in _last_warning(path)["warnings"][0]

        directed = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post the hours. The facility must correct this.",
            }])),
            "survey",
            False,
            None,
            (
                "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
                "0510 not met as evidenced by the licensee failed to post the hours."
            ),
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="directive",
        )
        assert directed is None
        assert "unsourced directive" in _last_warning(path)["warnings"][0]


def test_v12_2_garbled_fallback_invented_requirement_and_long_finding() -> None:
    """Column bleed and an invented requirement hold the row. A copied requirement holds.

    One finding that runs past the cap keeps its first whole sentences and a detail line.
    """
    import tempfile

    garbled = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "0510 not met as evidenced by record Minnesota Department of Health is review, "
        "the licensee failed to ensure unlicensed documenting the State Correction Orders "
        "personnel were present."
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post 3 hours.",
            }])),
            "survey",
            False,
            None,
            garbled,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="garbled",
        )
        assert held is None
        assert "garbled column text" in _last_warning(path)["warnings"][0]

        invented = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": (
                    "The licensee failed to post the hours. "
                    "The facility is required to maintain proper water temperature."
                ),
            }])),
            "survey",
            False,
            None,
            (
                "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
                "0510 not met as evidenced by the licensee failed to post the hours."
            ),
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="water",
        )
        assert invented is None
        assert "invented requirement" in _last_warning(path)["warnings"][0]

    clean = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The licensee failed to post 3 hours.",
        }])),
        "survey",
        False,
        None,
        (
            "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
            "0510 not met as evidenced by the licensee failed to post the hours."
        ),
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert clean and "failed to" in clean and "3" not in clean
    assert "garbled" not in clean.lower()

    copied = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The facility is required to maintain proper water temperature.",
        }])),
        "survey",
        False,
        None,
        (
            "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
            "0510 not met as evidenced by the facility is required to maintain proper water temperature."
        ),
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert copied is None

    long_bits = ["The licensee failed to post the hours."] * 9
    long_out = si.summarize(
        _json_client(json.dumps([{
            "tag": None,
            "description": " ".join(long_bits),
        }])),
        "survey",
        False,
        None,
        (
            "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
            + " ".join(long_bits)
        ),
        state_code="OR",
        deficiency_count=1,
        record_date="2024-03-10",
    )
    assert long_out and "1 violation" in long_out
    sentences = si._sentences(long_out)
    detail = "The report describes this finding in more detail."
    assert sentences[-1] == detail
    assert len(sentences) - 1 <= 6
    assert long_out.count("The licensee failed to post the hours.") < 9


def test_v12_3_withdrawn_advice_instructions_and_paraphrase() -> None:
    """A removed citation, advice, an order, column bleed, a made-up duty, rule text, or a new outcome word holds the row.

    A normal 'failed to' finding and a quoted licensee policy still store. A
    requirement copied from the span holds. The report text is not rewritten.
    """
    import tempfile

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    removed = (
        survey
        + "0510 not met as evidenced by the carbon monoxide detector was not installed in the home. "
        + "Deficiency removed."
    )
    called = {"n": 0}

    class _Count:
        def create(self, **kw):
            called["n"] += 1
            return types.SimpleNamespace(content=[types.SimpleNamespace(text="[]")])

    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"

        def run(payload: str, narrative: str, **kwargs):
            return si.summarize(
                _json_client(payload),
                "survey",
                False,
                None,
                narrative,
                state_code=kwargs.pop("state_code", "MN"),
                deficiency_count=kwargs.pop("deficiency_count", 1),
                record_date="2024-03-10",
                warning_log=path,
                **kwargs,
            )

        held = si.summarize(
            types.SimpleNamespace(messages=_Count()),
            "survey",
            False,
            None,
            removed,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="removed",
        )
        assert held is None and called["n"] == 0
        assert "withdrawn finding" in _last_warning(path)["warnings"][0]
        assert "header count 0" in _last_warning(path)["warnings"][0]
        assert "record count 1" in _last_warning(path)["warnings"][0]

        advice = (
            survey
            + "0510 not met as evidenced by the licensee failed to post the hours. "
            + "Technical Assistance: The medication should have been assessed before the dose. "
            + "CSMAR advice was offered to the nurse."
        )
        advised = run(
            json.dumps([{
                "tag": "0510",
                "description": "The medication should have been assessed before the dose.",
            }]),
            advice,
            d_tags=["0510"],
            inspection_id="advice",
        )
        assert advised is None
        assert "technical assistance" in _last_warning(path)["warnings"][0]

        ordered = run(
            json.dumps([{"tag": "0510", "description": "Unlock medications."}]),
            survey + "0510 not met as evidenced by the licensee failed to lock the medications.",
            d_tags=["0510"],
            inspection_id="order",
        )
        assert ordered is None
        assert "inspector instruction" in _last_warning(path)["warnings"][0]

        bled = run(
            json.dumps([{
                "tag": "0510",
                "description": (
                    "The licensee failed to post the hours. "
                    "No Plan of Correction (PoC) required."
                ),
            }]),
            survey + "0510 not met as evidenced by the licensee failed to post the hours. "
            + "No Plan of Correction (PoC) required.",
            d_tags=["0510"],
            inspection_id="chrome",
        )
        assert bled is None
        assert "garbled column text" in _last_warning(path)["warnings"][0]

        invented = run(
            json.dumps([{
                "tag": "0510",
                "description": "The facility must ensure water temperature is maintained properly.",
            }]),
            survey + "0510 not met as evidenced by the facility did not maintain the water temperature.",
            d_tags=["0510"],
            inspection_id="must-ensure",
        )
        assert invented is None
        assert "invented requirement" in _last_warning(path)["warnings"][0]

        statute = run(
            json.dumps([{
                "tag": "0510",
                "description": "A licensee may not accept appointments as guardians.",
            }]),
            survey
            + "0510 not met as evidenced by the licensee accepted an appointment as guardian for a resident. "
            + "A licensee may not accept appointments as guardians.",
            d_tags=["0510"],
            inspection_id="guardians",
        )
        assert statute is None
        assert "rule text" in _last_warning(path)["warnings"][0]

        hospital = run(
            json.dumps([{
                "tag": "0510",
                "description": "The resident was discharged to the hospital.",
            }]),
            survey + "0510 not met as evidenced by the licensee failed to complete the transfer form.",
            d_tags=["0510"],
            inspection_id="hospital",
        )
        assert hospital is None
        assert "unsupported outcome" in _last_warning(path)["warnings"][0]

        mold = run(
            json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to clean the mold.",
            }]),
            survey + "0510 not met as evidenced by the licensee failed to clean the mole.",
            d_tags=["0510"],
            inspection_id="mold",
        )
        assert mold is None
        assert "unsupported outcome" in _last_warning(path)["warnings"][0]

        drill = run(
            json.dumps([{
                "tag": "0510",
                "description": "The last drill was over a year ago.",
            }]),
            survey + "0510 not met as evidenced by the last drill was not recorded.",
            d_tags=["0510"],
            inspection_id="drill",
        )
        assert drill is None
        assert "unsupported outcome" in _last_warning(path)["warnings"][0]

    kept = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The licensee failed to post the hours.",
        }])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by the licensee failed to post the hours.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert kept and "failed to post the hours" in kept
    assert "withdrawn" not in kept.lower()
    assert "in more detail" not in kept

    advised_ok = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The licensee failed to post the hours.",
        }])),
        "survey",
        False,
        None,
        survey
        + "0510 not met as evidenced by the licensee failed to post the hours. "
        + "Technical Assistance: The medication should have been assessed before the dose.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert advised_ok and "failed to post the hours" in advised_ok
    assert "assessed" not in advised_ok

    locked = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The licensee failed to lock the medications.",
        }])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by the licensee failed to lock the medications.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert locked and "failed to lock the medications" in locked

    policy = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The facility's policy indicated medications must be locked in the cabinet.",
        }])),
        "survey",
        False,
        None,
        survey
        + "0510 not met as evidenced by the facility's policy indicated medications must be locked in the cabinet.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert policy and "policy indicated" in policy

    copied = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The facility is required to maintain proper water temperature.",
        }])),
        "survey",
        False,
        None,
        survey
        + "0510 not met as evidenced by the facility is required to maintain proper water temperature.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert copied is None

    observed = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The licensee accepted an appointment as guardian for a resident.",
        }])),
        "survey",
        False,
        None,
        survey
        + "0510 not met as evidenced by the licensee accepted an appointment as guardian for a resident. "
        + "A licensee may not accept appointments as guardians.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert observed and "accepted an appointment" in observed
    assert "may not" not in observed

    discharged = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The resident was discharged to the hospital.",
        }])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by the resident was discharged to the hospital.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert discharged and "discharged to the hospital" in discharged

    other_state = si.summarize(
        _json_client(json.dumps([{
            "tag": None,
            "description": "Residents have the right to refuse treatment.",
        }])),
        "survey",
        False,
        None,
        "On March 10, 2024, the department completed a full survey. "
        "Residents have the right to refuse treatment.",
        state_code="IL",
        deficiency_count=1,
        record_date="2024-03-10",
    )
    assert other_state is None


def test_v12_4_interleaved_column_and_oregon_must() -> None:
    """A plan-of-correction line woven into a sentence holds, on the description and on the fallback.

    In Oregon, 'the facility must' or 'the licensee shall' holds even when the
    sentence is copied from the span. The same words inside a policy quoted from
    the span still store, and a plain 'failed to' finding still stores.
    """
    import tempfile

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    fragment = (
        "one of three No plan of correction is required for this resident(s) "
        "reviewed (R1) was free from tag."
    )
    oregon = "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
    duty = "The facility must review and update each resident's care plan every six months."
    policy = (
        "The facility's policy indicated the facility must review and update "
        "each resident's care plan every six months."
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"

        described = si.summarize(
            _json_client(json.dumps([{"tag": "0510", "description": fragment}])),
            "survey",
            False,
            None,
            survey + "0510 not met as evidenced by " + fragment,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="fragment",
        )
        assert described is None
        assert "garbled column text" in _last_warning(path)["warnings"][0]

        fallen = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post 3 hours.",
            }])),
            "survey",
            False,
            None,
            survey + "0510 not met as evidenced by " + fragment,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="fragment-fallback",
        )
        assert fallen is None
        assert "garbled column text" in _last_warning(path)["warnings"][0]

        clean = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post the hours.",
            }])),
            "survey",
            False,
            None,
            survey + "0510 not met as evidenced by the licensee failed to post the hours.",
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
        )
        assert clean and "failed to post the hours" in clean

        copied = si.summarize(
            _json_client(json.dumps([{"tag": None, "description": duty}])),
            "survey",
            False,
            None,
            oregon + " " + duty,
            state_code="OR",
            deficiency_count=1,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="or-must",
        )
        assert copied is None
        assert "rule text" in _last_warning(path)["warnings"][0]

        quoted = si.summarize(
            _json_client(json.dumps([{"tag": "0510", "description": policy}])),
            "survey",
            False,
            None,
            oregon + " 0510 not met as evidenced by " + policy,
            state_code="OR",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
        )
        assert quoted and "policy indicated" in quoted


def test_v12_5_requirement_restated_as_a_finding() -> None:
    """Oregon and Minnesota hold a restated rule whatever the subject is.

    A sentence that starts with "must", "Staff must", "is required to", or
    "needs to" holds even when the span says the same words. A policy the
    report quotes still stores. A "failed to" finding still stores. The
    interleaved plan-of-correction fragment still holds.
    """
    import tempfile

    oregon = "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    fragment = (
        "one of three No plan of correction is required for this resident(s) "
        "reviewed (R1) was free from tag."
    )

    def hold(description: str, narrative: str, state: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/warnings.jsonl"
            stored = si.summarize(
                _json_client(json.dumps([{"tag": None, "description": description}])),
                "survey",
                False,
                None,
                narrative,
                state_code=state,
                deficiency_count=1,
                record_date="2024-03-10",
                warning_log=path,
                inspection_id="duty",
            )
            assert stored is None, description
            return _last_warning(path)["warnings"][0]

    bare = "must review and update each resident's care plan every six months."
    assert "rule text" in hold(bare, oregon + bare, "OR")

    staff = "Staff must document the medication."
    assert "rule text" in hold(staff, oregon + staff, "OR")

    plan = "The care plan is required to be updated every six months."
    assert "rule text" in hold(plan, survey + plan, "MN")

    bars = "The bathroom needs to have grab bars."
    assert "rule text" in hold(bars, oregon + bars, "OR")

    regulation = "The regulation requires the facility must review the care plan every six months."
    assert "rule text" in hold(regulation, oregon + regulation, "OR")

    policy = "The facility's policy indicated staff must document the medication."
    quoted = si.summarize(
        _json_client(json.dumps([{"tag": "0510", "description": policy}])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by " + policy,
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert quoted and "policy indicated" in quoted

    according = "According to the policy, staff must document the medication."
    attributed = si.summarize(
        _json_client(json.dumps([{"tag": "0510", "description": according}])),
        "survey",
        False,
        None,
        oregon + "0510 not met as evidenced by " + according,
        state_code="OR",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert attributed and "according to the policy" in attributed.lower()

    clean = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The facility failed to update the care plan.",
        }])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by the facility failed to update the care plan.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert clean and "failed to update the care plan" in clean

    garbled = si.summarize(
        _json_client(json.dumps([{"tag": "0510", "description": fragment}])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by " + fragment,
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
        warning_log=None,
    )
    assert garbled is None

    prompt = si.DESCRIBE_SYSTEM_PROMPT
    assert "describe only what the inspector observed or found" in prompt
    assert "never restate what a rule requires" in prompt
    assert "must review and update each resident's care plan every six months" in prompt
    assert "The facility failed to update the care plan." in prompt


def test_v12_6_oregon_state_rule_header() -> None:
    """An Oregon [A-Z]9999 line is a state-rule header, not a finding.

    A stored count of 2 that is F0550 plus M9999 is not rewritten to one
    violation. The row is held as state_rule_header_counted, even when the
    model would describe only F0550. A stored count that already leaves the
    header out still stores the real finding.
    """
    import tempfile

    narrative = (
        "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
        "F0550: The facility failed to keep the medication record. "
        "M9999: STATE OF OREGON ADMINISTRATIVE RULES Severity Level: N/A."
    )
    finding = [{"tag": "F0550", "description": "The facility failed to keep the medication record."}]
    assert si.or_real_tag_count(narrative) == 1
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps(finding)),
            "State Licensure",
            False,
            None,
            narrative,
            state_code="OR",
            deficiency_count=2,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="afa8808c",
        )
        assert held is None
        assert _last_warning(path)["warnings"][0] == "held: state_rule_header_counted"
    kept = si.summarize(
        _json_client(json.dumps(finding)),
        "State Licensure",
        False,
        None,
        narrative,
        state_code="OR",
        deficiency_count=1,
        record_date="2024-03-10",
    )
    assert kept and "medication record" in kept and "1 violation" in kept
    assert "2 violations" not in kept


def test_v12_6_no_whole_report_fallback() -> None:
    """An Oregon report with no deficiency table is not one span of the whole report.

    The inspection-details banner is never the fallback sentence. Each real tag
    is its own span. A report with no real tag is held as no_per_finding_text.
    """
    import tempfile

    banner = (
        "Inspection Details: 341BEF Date of the visit. "
        "Severity Level: N/A Scope: Isolated Visits: 2. "
        "The licensee failed to post the hours."
    )
    sentence = asm.regulator_sentence(banner)
    assert "Inspection Details" not in sentence
    assert "Severity Level" not in sentence
    assert "Scope:" not in sentence
    assert "Visits:" not in sentence
    assert "failed to post the hours" in sentence
    assert asm.regulator_sentence(
        "Inspection Details: 341BEF Date of the visit. Severity Level: N/A Visits: 2."
    ) == ""

    narrative = (
        "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
        "F0550: Inspection Details: 341BEF Date of the visit. Severity Level: N/A Visits: 2. "
        "The licensee failed to post the hours."
    )
    stored = si.summarize(
        _json_client(json.dumps([{"tag": "F0550", "description": "The licensee failed to post 3 hours."}])),
        "State Licensure",
        False,
        None,
        narrative,
        state_code="OR",
        deficiency_count=1,
        record_date="2024-03-10",
    )
    assert stored and "failed to post the hours" in stored
    assert "Inspection Details" not in stored
    assert "Severity Level" not in stored
    assert "Visits:" not in stored

    only_banner = (
        "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
        "Inspection Details: 341BEF Date of the visit. Severity Level: N/A Visits: 2."
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        empty = si.summarize(
            _json_client(json.dumps([{"tag": None, "description": "The licensee failed to post 3 hours."}])),
            "State Licensure",
            False,
            None,
            only_banner,
            state_code="OR",
            deficiency_count=1,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="banner",
        )
        assert empty is None
        assert _last_warning(path)["warnings"][0] == "held: no_per_finding_text"


def test_v12_6_prompt_should_and_identifiers() -> None:
    """The describe prompt does not ask for a duty word or a numbered person.

    'Staff should have documented' holds. 'Caregiver #1' holds. 'A caregiver'
    stores. The c533c73f, 10feb6b3, and 27eeec72 holds still hold.
    """
    import tempfile

    prompt = si.DESCRIBE_SYSTEM_PROMPT
    assert "even when the inspector or staff said it" in prompt
    assert "should have" in prompt
    assert 'Caregiver #1' in prompt and "a caregiver" in prompt
    assert "since 2016" in prompt
    assert "technical assistance" in prompt
    assert "The facility failed to update the care plan." in prompt

    oregon = "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "

    def hold(description: str, narrative: str, state: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/warnings.jsonl"
            stored = si.summarize(
                _json_client(json.dumps([{"tag": None, "description": description}])),
                "survey",
                False,
                None,
                narrative,
                state_code=state,
                deficiency_count=1,
                record_date="2024-03-10",
                warning_log=path,
                inspection_id="v126",
            )
            assert stored is None, description
            return _last_warning(path)["warnings"][0]

    should = "Staff should have documented the medication."
    assert "rule text" in hold(should, oregon + should, "OR")

    bare = "must review and update each resident's care plan every six months."
    assert "rule text" in hold(bare, oregon + bare, "OR")

    shall = "The licensee shall maintain a record of the medication."
    assert "rule text" in hold(shall, oregon + shall, "OR")

    fragment = (
        "one of three No plan of correction is required for this resident(s) "
        "reviewed (R1) was free from tag."
    )
    assert hold(fragment, survey + "0510 not met as evidenced by " + fragment, "MN")

    named = "Caregiver #1 failed to lock the medications."
    span = survey + "0510 not met as evidenced by " + named
    assert hold(named, span, "MN")
    plain = si.summarize(
        _json_client(json.dumps([{"tag": "0510", "description": "A caregiver failed to lock the medications."}])),
        "survey",
        False,
        None,
        span,
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert plain and "a caregiver failed to lock the medications" in plain.lower()
    assert "#1" not in plain


def test_v12_6_year_and_contract_clause() -> None:
    """A year in the span is not a digit hold, and a quoted contract clause is not a duty hold.

    'since 2016' stores when 2016 is in the span. 'two thousand sixteen' is that
    same year. A near-copy of 'the contract stated' or 'the agreement indicated'
    stores. The same duty with no attribution still holds.
    """
    import _summary_ground as ground

    assert asm.digit_problem(
        "The resident has lived here since 2016.",
        "The resident has lived here since 2016.",
    ) is None
    assert asm.digit_problem(
        "The resident has lived here since 2016.",
        "The resident has lived here since last year.",
    )
    assert ground.check_number_words(
        "The resident has lived here since two thousand sixteen.",
        "The resident has lived here since 2016.",
    ) is None
    assert ground.check_number_words(
        "The resident has lived here since two thousand sixteen.",
        "The resident has lived here since last year.",
    )

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    year = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The resident has lived here since 2016.",
        }])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by the resident has lived here since 2016.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert year and "since 2016" in year

    words = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The resident has lived here since two thousand sixteen.",
        }])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by the resident has lived here since 2016.",
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert words and "two thousand sixteen" in words

    oregon = "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "
    clause = "The facility must provide a private room."

    def oregon_copy(lead: str) -> str | None:
        return si.summarize(
            _json_client(json.dumps([{"tag": "F0550", "description": clause}])),
            "State Licensure",
            False,
            None,
            oregon + "F0550: " + lead + clause,
            state_code="OR",
            deficiency_count=1,
            record_date="2024-03-10",
        )

    contract = oregon_copy("The contract stated ")
    assert contract and "private room" in contract
    agreement = oregon_copy("The agreement indicated ")
    assert agreement and "private room" in agreement
    bare = oregon_copy("")
    assert bare is None


def test_v12_7_ca_header_citation_count() -> None:
    """'citations at this visit' is the noun citation, so a capped header stores.

    Nine citations and a one-sentence header keep four findings. The closing
    line uses citations, and the two numbers add up to nine.
    """
    assert si._header_tally("It issued 9 citations at this visit.") == (9, "citations")
    assert si._header_tally("It issued 9 citations during this visit.") == (9, "citations")
    words = [
        "medications", "meals", "water", "linen", "doors",
        "records", "training", "menus", "exits",
    ]
    findings = [f"The facility failed to secure the {word}." for word in words]
    narrative = " ".join(findings)
    defs = [
        {"code": None, "description": "", "inspector_narrative": sentence}
        for sentence in findings
    ]
    described = [
        {"tag": str(index), "description": sentence}
        for index, sentence in enumerate(findings, start=1)
    ]
    stored = si.summarize(
        _json_client(json.dumps(described)),
        "visit",
        False,
        None,
        narrative,
        state_code="CA",
        deficiency_count=9,
        defs=defs,
        record_date="2024-03-10",
    )
    assert stored
    assert "issued 9 citations at this visit" in stored
    kept = sum(1 for sentence in findings if sentence in stored)
    match = re.search(r"The report lists (\d+) further citations\.", stored)
    assert match and kept + int(match.group(1)) == 9
    assert "citations at this visit" in stored
    assert "does not match" not in stored


def test_v12_7_ca_citation_tags() -> None:
    """A California citation's section is the tag. A blank code uses row order.

    The describe step is given one tag per citation, and both descriptions store.
    """
    sent: dict = {}

    class _Messages:
        def create(self, **kw):
            sent["user"] = kw["messages"][0]["content"]
            text = json.dumps([
                {"tag": "87465(a)", "description": "The facility failed to lock the medications."},
                {"tag": "2", "description": "The facility failed to post the hours."},
            ])
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=text)])

    narrative = (
        "The facility failed to lock the medications. "
        "The facility failed to post the hours."
    )
    stored = si.summarize(
        types.SimpleNamespace(messages=_Messages()),
        "visit",
        False,
        None,
        narrative,
        state_code="CA",
        deficiency_count=2,
        defs=[
            {
                "code": "87465(a)",
                "description": "(a) Medications shall be locked.",
                "inspector_narrative": "The facility failed to lock the medications.",
            },
            {
                "code": None,
                "description": "Section 87202. The licensee shall post the hours.",
                "inspector_narrative": "The facility failed to post the hours.",
            },
        ],
    )
    assert "87465(a)" in sent["user"]
    assert "Citation tags, one description each, in this order: 87465(a), 2." in sent["user"]
    assert stored and "2 citations" in stored
    assert "lock the medications" in stored and "post the hours" in stored


def test_v12_7_ca_fallback_uses_the_narrative() -> None:
    """A California fallback copies what was observed, not the cited regulation.

    When the citation has no observed sentence, the row is held.
    """
    import tempfile

    regulation = "(a) Disinfectants, cleaning solutions and poisons shall be stored in a locked compartment."
    observation = "The facility failed to lock the cleaning solutions away from the residents."
    stored = si.summarize(
        _json_client(json.dumps([{"tag": "87465", "description": "The facility failed to post 3 hours."}])),
        "visit",
        False,
        None,
        observation,
        state_code="CA",
        deficiency_count=1,
        defs=[{
            "code": "87465",
            "description": regulation,
            "inspector_narrative": observation,
        }],
    )
    assert stored and "failed to lock the cleaning solutions" in stored
    assert "shall" not in stored.lower()

    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps([{"tag": "87465", "description": "The facility failed to post 3 hours."}])),
            "visit",
            False,
            None,
            regulation,
            state_code="CA",
            deficiency_count=1,
            defs=[{
                "code": "87465",
                "description": regulation,
                "inspector_narrative": regulation,
            }],
            warning_log=path,
            inspection_id="ca-reg",
        )
        assert held is None
        assert _last_warning(path)["warnings"][0] == "held: no_per_finding_text"


def test_v12_7_mn_form_boilerplate() -> None:
    """A summary that copies the not-met line, corrected N/A, or a rule dump holds."""
    import tempfile

    import _summary_ground as ground

    assert ground.summary_boilerplate("corrected N/A") == "corrected N/A"
    assert ground.summary_boilerplate("Plan of correction 144G.91") == "plan of correction"
    assert ground.summary_boilerplate("144G.45 Subd. 2 4658.0520") == "rule-number dump"

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    phrase = "This Rule is not met as evidenced by the licensee failed to post the hours."
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps([{"tag": "0510", "description": phrase}])),
            "survey",
            False,
            None,
            survey + "0510 not met as evidenced by the licensee failed to post the hours.",
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="not-met",
        )
        assert held is None
        assert "not met as evidenced by" in _last_warning(path)["warnings"][0]


def test_v12_7_person_codes_scrubbed_on_fallback() -> None:
    """ULP-K and (R1) in a fallback become a staff member and a resident.

    The same codes in the model's sentence hold the row.
    """
    import tempfile

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    coded = "ULP-K left (R1) without a medication."
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "ULP-K left (R1) without a medication.",
            }])),
            "survey",
            False,
            None,
            survey + "0510 not met as evidenced by " + coded,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="codes",
        )
        assert held is None
        assert "resident or staff identifier" in _last_warning(path)["warnings"][0]

    fallback = si.summarize(
        _json_client(json.dumps([{
            "tag": "0510",
            "description": "The licensee failed to post 3 hours.",
        }])),
        "survey",
        False,
        None,
        survey + "0510 not met as evidenced by " + coded,
        state_code="MN",
        deficiency_count=1,
        d_tags=["0510"],
        record_date="2024-03-10",
    )
    assert fallback
    assert "a staff member" in fallback and "a resident" in fallback
    assert "ULP-K" not in fallback and "(R1)" not in fallback and "R1" not in fallback


def test_v12_7_repeated_boilerplate_and_prior_holds() -> None:
    """The same boilerplate sentence three times holds. A real duplicate stores.

    The c533c73f, 10feb6b3, 27eeec72, and state-rule header holds still hold.
    """
    import tempfile

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    boilerplate = "This Rule is not met as evidenced by the licensee failed to document the care."
    codes = ["0510", "0520", "0530"]
    observations = [
        "The licensee failed to lock the medications.",
        "The licensee failed to post the hours.",
        "The licensee failed to record the temperature.",
    ]
    narrative = survey + " ".join(
        f"{code} not met as evidenced by {sentence}"
        for code, sentence in zip(codes, observations)
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        held = si.summarize(
            _json_client(json.dumps([
                {"tag": code, "description": boilerplate} for code in codes
            ])),
            "survey",
            False,
            None,
            narrative,
            state_code="MN",
            deficiency_count=3,
            d_tags=codes,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="repeat",
        )
        assert held is None
        assert "repeated boilerplate" in _last_warning(path)["warnings"][0]

    same = "The licensee failed to post the hours."
    duplicate = si.summarize(
        _json_client(json.dumps([
            {"tag": "0510", "description": same},
            {"tag": "0520", "description": same},
        ])),
        "survey",
        False,
        None,
        survey + f"0510 not met as evidenced by {same} 0520 not met as evidenced by {same}",
        state_code="MN",
        deficiency_count=2,
        d_tags=["0510", "0520"],
        record_date="2024-03-10",
    )
    assert duplicate and duplicate.count(same) == 2

    oregon = "On March 10, 2024, the Oregon Department of Human Services completed a full survey. "

    def hold(description: str, text: str, state: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/warnings.jsonl"
            stored = si.summarize(
                _json_client(json.dumps([{"tag": None, "description": description}])),
                "survey",
                False,
                None,
                text,
                state_code=state,
                deficiency_count=1,
                record_date="2024-03-10",
                warning_log=path,
                inspection_id="prior",
            )
            assert stored is None
            return _last_warning(path)["warnings"][0]

    assert "rule text" in hold(
        "must review and update each resident's care plan every six months.",
        oregon + "must review and update each resident's care plan every six months.",
        "OR",
    )
    assert "rule text" in hold(
        "The licensee shall maintain a record of the medication.",
        oregon + "The licensee shall maintain a record of the medication.",
        "OR",
    )
    fragment = (
        "one of three No plan of correction is required for this resident(s) "
        "reviewed (R1) was free from tag."
    )
    assert hold(fragment, survey + "0510 not met as evidenced by " + fragment, "MN")

    header = (
        "F0550: The facility failed to record the medication. "
        "M9999: STATE OF OREGON ADMINISTRATIVE RULES Severity Level: N/A"
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        counted = si.summarize(
            _json_client(json.dumps([{"tag": "F0550", "description": "The facility failed to record the medication."}])),
            "State Licensure",
            False,
            None,
            header,
            state_code="OR",
            deficiency_count=2,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="header",
        )
        assert counted is None
        assert _last_warning(path)["warnings"][0] == "held: state_rule_header_counted"


def test_v12_8_fallback_hygiene() -> None:
    """Boilerplate, a garbled name, a person's name, and a near-copy do not store.

    A clean observation stores. The same finding under two tags still stores.
    'for one of one resident.' stores. The doubled phrase does not.
    """
    import tempfile

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "

    def held_reason(description: str, narrative: str, state: str = "MN", **kw) -> str | None:
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/warnings.jsonl"
            stored = si.summarize(
                _json_client(json.dumps([{"tag": kw.get("tag", "0510"), "description": description}])),
                "survey",
                False,
                None,
                narrative,
                state_code=state,
                deficiency_count=1,
                d_tags=None if state == "CA" else ["0510"],
                record_date="2024-03-10",
                warning_log=path,
                inspection_id="v128",
                defs=kw.get("defs"),
            )
            if stored:
                return None
            warning = _last_warning(path)
            return warning["warnings"][0] if warning else ""

    comply = "The facility did not comply with the section cited above."
    reason = held_reason(
        comply,
        survey + "0510 not met as evidenced by " + comply,
    )
    assert reason and ("boilerplate" in reason or "no_per_finding_text" in reason)

    doubled = held_reason(
        "The licensee left (a resident, a resident) without medication.",
        survey + "0510 not met as evidenced by ULP-K left (R1), (R2) without medication.",
    )
    assert doubled and "garbled" in doubled

    one_resident = held_reason(
        "for one of one resident a resident",
        survey + "0510 not met as evidenced by for one of one resident a resident.",
    )
    assert one_resident and "garbled" in one_resident

    staff_member = held_reason(
        "two of three staff a staff member",
        survey + "0510 not met as evidenced by two of three staff a staff member.",
    )
    assert staff_member and "garbled" in staff_member

    clean_count = si.summarize(
        _json_client(json.dumps([{
            "tag": "1",
            "description": "for one of one resident.",
        }])),
        "visit",
        False,
        None,
        "for one of one resident.",
        state_code="CA",
        deficiency_count=1,
        defs=[{
            "code": None,
            "description": "",
            "inspector_narrative": "for one of one resident.",
        }],
        record_date="2024-03-10",
    )
    assert clean_count and "for one of one resident." in clean_count
    assert "a resident" not in clean_count

    named = held_reason(
        "LPA Mendivil observed the unlocked medications.",
        survey + "0510 not met as evidenced by LPA Mendivil observed the unlocked medications.",
    )
    assert named and "named person" in named

    based = held_reason(
        "Based on [(observation)...] the licensee failed to lock the medications.",
        survey + "0510 not met as evidenced by Based on [(observation)...] the licensee failed to lock the medications.",
    )
    assert based and ("boilerplate" in based or "no_per_finding_text" in based)

    observed = si.summarize(
        _json_client(json.dumps([{
            "tag": "87465",
            "description": "The facility failed to lock the cleaning solutions away from the residents.",
        }])),
        "visit",
        False,
        None,
        "The facility failed to lock the cleaning solutions away from the residents.",
        state_code="CA",
        deficiency_count=1,
        defs=[{
            "code": "87465",
            "description": "(a) Cleaning solutions shall be locked.",
            "inspector_narrative": "The facility failed to lock the cleaning solutions away from the residents.",
        }],
        record_date="2024-03-10",
    )
    assert observed and "failed to lock the cleaning solutions" in observed

    sentence = "The licensee failed to post the hours and lock the cabinet."
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        duplicate = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": sentence + " " + sentence,
            }])),
            "survey",
            False,
            None,
            survey + "0510 not met as evidenced by " + sentence,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="dup",
        )
        assert duplicate is None
        assert "repeated sentence" in _last_warning(path)["warnings"][0]

    same = "The licensee failed to post the hours."
    two_tags = si.summarize(
        _json_client(json.dumps([
            {"tag": "0510", "description": same},
            {"tag": "0520", "description": same},
        ])),
        "survey",
        False,
        None,
        survey + f"0510 not met as evidenced by {same} 0520 not met as evidenced by {same}",
        state_code="MN",
        deficiency_count=2,
        d_tags=["0510", "0520"],
        record_date="2024-03-10",
    )
    assert two_tags and two_tags.count(same) == 2


def test_v12_9_garbled_noun_statute_and_placeholder() -> None:
    """A code written in front of the noun, a regulation heading, and an empty template hold.

    893a0e93 is 'for one of three a resident residents reviewed'.
    68a7ed83 is the corrected-date regulation heading.
    'for one of three residents reviewed' is that sentence with the code left out.
    """
    import tempfile

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "

    def held_reason(description: str, narrative: str, state: str = "MN") -> str | None:
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/warnings.jsonl"
            stored = si.summarize(
                _json_client(json.dumps([{"tag": "0510", "description": description}])),
                "survey",
                False,
                None,
                narrative,
                state_code=state,
                deficiency_count=1,
                d_tags=["0510"],
                record_date="2024-03-10",
                warning_log=path,
                inspection_id="v129",
            )
            if stored:
                return None
            warning = _last_warning(path)
            return warning["warnings"][0] if warning else ""

    garbled = "for one of three a resident residents reviewed"
    reason = held_reason(
        garbled,
        survey + "0510 not met as evidenced by " + garbled + ".",
    )
    assert reason and "garbled" in reason

    of_one = held_reason(
        "of one a resident",
        survey + "0510 not met as evidenced by of one a resident.",
    )
    assert of_one and "garbled" in of_one

    statute = (
        "corrected 9/22/2026): 411-051-0130(10) Medications/Supplies: "
        "Disposal (10) DISPOSAL OF MEDICATION."
    )
    statute_reason = held_reason(statute, survey + "0510 not met as evidenced by " + statute)
    assert statute_reason and "statute fragment" in statute_reason

    placeholder = held_reason(
        "No finding description provided",
        survey + "0510 not met as evidenced by No finding description provided.",
    )
    assert placeholder and "placeholder" in placeholder

    clean = si.summarize(
        _json_client(json.dumps([{
            "tag": "1",
            "description": "for one of three residents reviewed",
        }])),
        "visit",
        False,
        None,
        "for one of three residents reviewed",
        state_code="CA",
        deficiency_count=1,
        defs=[{
            "code": None,
            "description": "",
            "inspector_narrative": "for one of three residents reviewed",
        }],
        record_date="2024-03-10",
    )
    assert clean and "for one of three residents reviewed" in clean
    assert "a resident" not in clean


def _v12_10_held(description: str) -> str | None:
    """The model wrote this sentence. Return the hold reason, or None if it stored."""
    import tempfile

    survey = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        stored = si.summarize(
            _json_client(json.dumps([{"tag": "0510", "description": description}])),
            "survey",
            False,
            None,
            survey + "0510 not met as evidenced by " + description,
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="v1210",
        )
        if stored:
            return None
        warning = _last_warning(path)
        return warning["warnings"][0] if warning else ""


def _v12_10_stored(description: str) -> str | None:
    """A California row whose narrative is this sentence. Return the stored summary."""
    return si.summarize(
        _json_client(json.dumps([{"tag": "1", "description": description}])),
        "visit",
        False,
        None,
        description,
        state_code="CA",
        deficiency_count=1,
        defs=[{
            "code": None,
            "description": "",
            "inspector_narrative": description,
        }],
        record_date="2024-03-10",
    )


def test_v12_10_hold_resident_and_list() -> None:
    """'(a resident, a resident and a resident)' is a repeated role, not a finding."""
    reason = _v12_10_held("(a resident, a resident and a resident)")
    assert reason and "garbled" in reason


def test_v12_10_hold_resident_comma_list() -> None:
    """'(a resident, a resident, a resident)' is a repeated role, not a finding."""
    reason = _v12_10_held("(a resident, a resident, a resident)")
    assert reason and "garbled" in reason


def test_v12_10_hold_report_reflects_findings() -> None:
    """'This report reflects the findings of the licensing survey.' is the report's introduction."""
    reason = _v12_10_held("This report reflects the findings of the licensing survey.")
    assert reason and "boilerplate" in reason


def test_v12_10_hold_dangling_or() -> None:
    """A sentence that starts with 'or' is the tail of the previous sentence."""
    reason = _v12_10_held(
        "or It was noted that the resident's care plan was not updated."
    )
    assert reason and "dangling connector" in reason


def test_v12_10_store_resident_and_staff() -> None:
    """Two different roles in one sentence are the finding."""
    sentence = "a resident and a staff member were present"
    stored = _v12_10_stored(sentence)
    assert stored and sentence in stored


def test_v12_10_store_one_resident_two_residents() -> None:
    """A count of residents is not a repeated 'a resident'."""
    sentence = "one resident, two residents"
    stored = _v12_10_stored(sentence)
    assert stored and sentence in stored


def test_v12_10_store_three_of_three_residents() -> None:
    """'for three of three residents reviewed' names the group once."""
    sentence = "for three of three residents reviewed"
    stored = _v12_10_stored(sentence)
    assert stored and sentence in stored


def test_v12_10_store_based_on_with_finding() -> None:
    """A based-on lead-in that continues into what staff did is the finding."""
    sentence = "Based on observation, staff did not label two medication containers."
    stored = _v12_10_stored(sentence)
    assert stored and "did not label two medication containers" in stored


def test_v12_10_store_or_mid_sentence() -> None:
    """'or' in the middle of a sentence joins two observations."""
    sentence = "Staff did not update the care plan, or it was not documented."
    stored = _v12_10_stored(sentence)
    assert stored and sentence in stored


def _v12_11_per_finding(phrase: str, *, bad_tags: set[str] | None = None) -> tuple[str | None, str]:
    """Twenty-one findings. A tag in bad_tags falls back to phrase. Others are a clean sentence.

    None means every finding falls back to phrase. The model miss is a count word, so the
    copied sentence is what the summary would store.
    """
    import tempfile

    clean = "The licensee failed to post the hours."
    count = 21
    defs = []
    bits = []
    for i in range(count):
        code = f"{1000 + i:04d}"
        core = phrase if bad_tags is None or code in bad_tags else clean
        span = core if core.endswith(".") else core + "."
        if len(span) < 40:
            span = span + " The inspector wrote this finding down."
        defs.append({"code": code, "inspector_narrative": span, "description": ""})
        bits.append(f"{code} not met as evidenced by {span}")
    narrative = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        + " ".join(bits)
    )

    class _Client:
        def create(self, **kw):
            user = kw["messages"][0]["content"]
            tag = re.search(r"Tag: (\S+)", user).group(1).rstrip(".")
            sentence = "The count was ninety." if bad_tags is None or tag in bad_tags else clean
            return types.SimpleNamespace(content=[types.SimpleNamespace(
                text=json.dumps([{"tag": tag, "description": sentence}])
            )])

    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        stored = si.summarize(
            types.SimpleNamespace(messages=_Client()),
            "survey",
            False,
            None,
            narrative,
            state_code="MN",
            deficiency_count=count,
            defs=defs,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="v1211",
        )
        warning = _last_warning(path)["warnings"][-1] if stored is None else ""
        return stored, warning


def test_v12_11_per_finding_role_and_list_holds() -> None:
    """A long report whose copied sentence repeats a resident holds the row."""
    stored, warning = _v12_11_per_finding("(a resident, a resident and a resident)")
    assert stored is None and "garbled" in warning


def test_v12_11_per_finding_role_comma_list_holds() -> None:
    """A long report whose copied sentence is a comma list of the same role holds the row."""
    stored, warning = _v12_11_per_finding("(a resident, a resident, a resident)")
    assert stored is None and "garbled" in warning


def test_v12_11_per_finding_report_boilerplate_holds() -> None:
    """A long report whose copied sentence is the report's introduction holds the row."""
    stored, warning = _v12_11_per_finding(
        "This report reflects the findings of the licensing survey."
    )
    assert stored is None and "boilerplate" in warning


def test_v12_11_per_finding_dangling_or_holds() -> None:
    """A long report whose copied sentence starts mid-thought holds the row."""
    stored, warning = _v12_11_per_finding(
        "or It was noted that the resident's care plan was not updated."
    )
    assert stored is None and "dangling connector" in warning


def test_v12_11_per_finding_clean_report_stores() -> None:
    """A long report of one clean sentence still stores that sentence and the full count."""
    clean = "The licensee failed to post the hours."
    count = 21
    defs = []
    bits = []
    for i in range(count):
        code = f"{1000 + i:04d}"
        span = clean + " The inspector wrote this finding down."
        defs.append({"code": code, "inspector_narrative": span, "description": ""})
        bits.append(f"{code} not met as evidenced by {span}")
    narrative = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        + " ".join(bits)
    )
    described = [{"tag": code, "description": clean} for code in (row["code"] for row in defs)]
    stored = si.summarize(
        _json_client(json.dumps(described)),
        "survey",
        False,
        None,
        narrative,
        state_code="MN",
        deficiency_count=count,
        defs=defs,
        record_date="2024-03-10",
    )
    assert stored == (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "It issued 21 correction orders. "
        + " ".join([clean] * 3)
        + " The report lists 18 further correction orders."
    )


def test_v12_11_per_finding_drops_one_garbled_sentence() -> None:
    """One copied role list is left out. The other findings store, and the count still adds up."""
    phrase = "(a resident, a resident and a resident)"
    stored, _warning = _v12_11_per_finding(phrase, bad_tags={"1000"})
    assert stored and phrase not in stored
    assert "21 correction orders" in stored
    kept = stored.count("The licensee failed to post the hours.")
    closing = re.search(r"The report lists (\d+) further correction orders\.", stored)
    assert closing and kept + int(closing.group(1)) == 21


def _v12_12_per_finding(
    phrase: str,
    *,
    bad_tags: set[str] | None,
    count: int = 21,
) -> tuple[str | None, dict]:
    """A report of `count` findings. Tags in bad_tags fall back to phrase.

    Twenty or fewer stays one call, so a failing sentence holds the row. More
    than twenty may drop an ordinary sentence, and the JSONL records the swap.
    """
    import tempfile

    clean = "The licensee failed to post the hours."
    defs = []
    bits = []
    described = []
    for i in range(count):
        code = f"{1000 + i:04d}"
        core = phrase if bad_tags is not None and code in bad_tags else clean
        span = core if core.endswith(".") else core + "."
        if len(span) < 40:
            span = span + " The inspector wrote this finding down."
        defs.append({"code": code, "inspector_narrative": span, "description": ""})
        bits.append(f"{code} not met as evidenced by {span}")
        sentence = phrase if bad_tags is not None and code in bad_tags else clean
        described.append({"tag": code, "description": sentence if sentence.endswith(".") else sentence + "."})
    narrative = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        + " ".join(bits)
    )

    class _Client:
        def create(self, **kw):
            user = kw["messages"][0]["content"]
            found = re.search(r"Tag: (\S+)", user)
            if found:
                tag = found.group(1).rstrip(".")
                sentence = "The count was ninety." if bad_tags is not None and tag in bad_tags else clean
                payload = [{"tag": tag, "description": sentence}]
            else:
                payload = described
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=json.dumps(payload))])

    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        stored = si.summarize(
            types.SimpleNamespace(messages=_Client()),
            "survey",
            False,
            None,
            narrative,
            state_code="MN",
            deficiency_count=count,
            defs=defs,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="v1212",
        )
        return stored, _last_warning(path)


def test_v12_12_fine_finding_holds() -> None:
    """A fine on a long report is not dropped to save the other findings."""
    stored, record = _v12_12_per_finding(
        "(a resident, a resident and a resident). A fine of $500 was assessed.",
        bad_tags={"1000"},
    )
    assert stored is None
    assert "held" in record["warnings"][-1]


def test_v12_12_maltreatment_finding_holds() -> None:
    """A substantiated maltreatment finding on a long report is not dropped."""
    stored, record = _v12_12_per_finding(
        "(a resident, a resident and a resident). Maltreatment was substantiated.",
        bad_tags={"1000"},
    )
    assert stored is None
    assert "held" in record["warnings"][-1]


def test_v12_12_immediate_jeopardy_finding_holds() -> None:
    """An immediate-jeopardy finding on a long report is not dropped."""
    stored, record = _v12_12_per_finding(
        "(a resident, a resident and a resident). The deficiency was immediate jeopardy.",
        bad_tags={"1000"},
    )
    assert stored is None
    assert "held" in record["warnings"][-1]


def test_v12_12_ordinary_failing_sentence_is_dropped_and_logged() -> None:
    """An ordinary failing sentence on a long report is left out, and the swap is logged."""
    phrase = "(a resident, a resident and a resident)"
    stored, record = _v12_12_per_finding(phrase, bad_tags={"1000"})
    assert stored and phrase not in stored
    assert "21 correction orders" in stored
    kept = stored.count("The licensee failed to post the hours.")
    closing = re.search(r"The report lists (\d+) further correction orders\.", stored)
    assert closing and kept + int(closing.group(1)) == 21
    swap = record["swaps"][0]
    assert swap["dropped_tag"] == "1000"
    assert swap["dropped_reason"]
    assert swap["replacement_tag"] == "1001"


def test_v12_12_twenty_or_fewer_failing_sentence_holds() -> None:
    """Twenty findings is still one summary. A failing sentence holds the row."""
    phrase = "(a resident, a resident and a resident)"
    stored, record = _v12_12_per_finding(phrase, bad_tags={"1000"}, count=20)
    assert stored is None
    assert "held" in record["warnings"][-1]


def test_v12_12_strips_observation_interview_and_record_review() -> None:
    """The full survey lead-in is not stored. The finding that follows it is."""
    sentence = "Based on observation, interview, and record review, the licensee failed to ensure X."
    stored = _v12_10_stored(sentence)
    assert stored and "The licensee failed to ensure X." in stored
    assert "Based on observation, interview, and record review" not in stored


def test_v12_12_strips_record_review_lead_in() -> None:
    """'Based on record review,' is the method. The sentence starts at what staff did."""
    sentence = "Based on record review, staff did not label two containers."
    stored = _v12_10_stored(sentence)
    assert stored and "Staff did not label two containers." in stored
    assert "Based on record review" not in stored


def _v12_13_mn(
    descriptions: list[dict],
    narrative: str,
    *,
    count: int | None = None,
    is_complaint: bool = False,
    inspection_type: str = "survey",
) -> tuple[str | None, str]:
    """One Minnesota summary. The warning is empty when the row stores."""
    import tempfile

    tags = [str(item["tag"]) for item in descriptions]
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        stored = si.summarize(
            _json_client(json.dumps(descriptions)),
            inspection_type,
            is_complaint,
            None,
            narrative,
            state_code="MN",
            deficiency_count=count if count is not None else len(descriptions),
            d_tags=tags,
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="v1213",
        )
        warning = "" if stored else _last_warning(path)["warnings"][-1]
        return stored, warning


_V12_13_OPENING = "On March 10, 2024, the Minnesota Department of Health completed a full survey. "


def test_v12_13_official_name_stores_and_a_surname_holds() -> None:
    """An agency name is not a person. A title plus a surname still is."""
    sentence = "Staff did not follow Centers for Disease Control and Prevention guidance."
    stored, _warning = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        _V12_13_OPENING + "0510 not met as evidenced by " + sentence,
    )
    assert stored and sentence in stored
    held, reason = _v12_13_mn(
        [{"tag": "0510", "description": "Nurse Johnson did not document."}],
        _V12_13_OPENING + "0510 not met as evidenced by Nurse Johnson did not document the medication.",
    )
    assert held is None and reason and "named person" in reason


def test_v12_13_fire_doors_and_fall_below_store() -> None:
    """'fire doors' and 'fall below' name a thing. They are not outcome claims."""
    doors = "The facility did not inspect two fire doors."
    stored, _warning = _v12_13_mn(
        [{"tag": "0510", "description": doors}],
        _V12_13_OPENING + "0510 not met as evidenced by " + doors,
    )
    assert stored and doors in stored
    balance = "The resident's account was allowed to fall below the minimum balance."
    kept, _reason = _v12_13_mn(
        [{"tag": "0510", "description": balance}],
        _V12_13_OPENING + "0510 not met as evidenced by " + balance,
    )
    assert kept and balance in kept
    from _summary_ground import outcome_problem

    assert outcome_problem(doors, "The facility did not inspect two doors.") is None
    assert outcome_problem(balance, "The balance was under the minimum.") is None


def test_v12_13_outcome_word_must_be_in_the_same_finding() -> None:
    """Abuse in finding A does not license the word on finding B."""
    opening = _V12_13_OPENING
    narrative = (
        opening
        + "0510 not met as evidenced by the resident spoke of emotional abuse and a knife. "
        + "0520 not met as evidenced by the licensee failed to document the hours."
    )
    stored, _warning = _v12_13_mn(
        [
            {"tag": "0510", "description": "The resident spoke of emotional abuse and a knife."},
            {"tag": "0520", "description": "The licensee failed to document the hours."},
        ],
        narrative,
    )
    assert stored and "emotional abuse" in stored and "knife" in stored
    held, reason = _v12_13_mn(
        [
            {"tag": "0510", "description": "The resident spoke of emotional abuse and a knife."},
            {"tag": "0520", "description": "The licensee failed to document the abuse."},
        ],
        narrative,
    )
    assert held is None and reason and "unsupported outcome" in reason


def test_v12_13_clock_time_stays_one_sentence() -> None:
    """The period in a.m. is not the end of the sentence."""
    sentence = "At 7:30 a.m. staff did not administer the medication."
    assert si._sentences(sentence) == [sentence]
    stored, _warning = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        _V12_13_OPENING + "0510 not met as evidenced by " + sentence,
    )
    assert stored and sentence in stored
    assert not any(part.startswith("staff did not") for part in si._sentences(stored))


def test_v12_13_visit_lead_is_stripped_and_a_contradiction_holds() -> None:
    """A repeated visit-type lead is removed. A header that contradicts the row still holds."""
    import tempfile

    sentence = "This was a full licensing survey. Staff did not label two containers."
    stored, _warning = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        _V12_13_OPENING + "0510 not met as evidenced by staff did not label two containers.",
    )
    assert stored and "Staff did not label two containers." in stored
    assert "This was a full licensing survey" not in stored
    assert "licensing survey" not in stored.lower()
    conducted = "The survey was conducted on March 10, 2024. The licensee failed to post the hours."
    kept, _reason = _v12_13_mn(
        [{"tag": "0510", "description": conducted}],
        _V12_13_OPENING + "0510 not met as evidenced by the licensee failed to post the hours.",
    )
    assert kept and "failed to post the hours" in kept
    assert "The survey was conducted" not in kept
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        contradicted = si.summarize(
            _json_client(json.dumps([{
                "tag": "0510",
                "description": "The licensee failed to post the hours.",
            }])),
            "survey",
            False,
            None,
            "On March 10, 2024, the Minnesota Department of Health completed a complaint investigation. "
            "0510 not met as evidenced by the licensee failed to post the hours.",
            state_code="MN",
            deficiency_count=1,
            d_tags=["0510"],
            record_date="2024-03-10",
            warning_log=path,
            inspection_id="v1213-visit",
        )
        assert contradicted is None
        assert "visit type contradicts" in _last_warning(path)["warnings"][0]


def test_v12_13_discard_label_stores_and_other_must_holds() -> None:
    """A printed 'must be discarded' date mark is the label. Any other must still holds."""
    sentence = "The container was labeled must be discarded after 28 days."
    stored, _warning = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        _V12_13_OPENING + "0510 not met as evidenced by " + sentence,
    )
    assert stored and "must be discarded after 28 days" in stored
    held, reason = _v12_13_mn(
        [{"tag": "0510", "description": "The licensee must discard the medication."}],
        _V12_13_OPENING + "0510 not met as evidenced by the licensee did not discard the medication.",
    )
    assert held is None and reason and ("rule text" in reason or "invented requirement" in reason)


def test_v12_13_fire_plan_lacked_stores_and_the_rule_holds() -> None:
    """The plan lacked something is the observation. The rule's own must still holds."""
    lacked = "The facility's written fire safety and evacuation plan lacked the meeting place."
    rule = "The licensee must have a written fire safety and evacuation plan that includes the meeting place."
    narrative = (
        _V12_13_OPENING
        + "0510 not met as evidenced by "
        + rule
        + " The facility plan lacked the meeting place."
    )
    stored, _warning = _v12_13_mn(
        [{"tag": "0510", "description": lacked}],
        narrative,
    )
    assert stored and "lacked the meeting place" in stored
    held, reason = _v12_13_mn(
        [{"tag": "0510", "description": "The licensee must have a written fire safety and evacuation plan."}],
        _V12_13_OPENING + "0510 not met as evidenced by " + rule,
    )
    assert held is None and reason and "rule text" in reason


def test_v12_14_drug_program_and_agency_names_store() -> None:
    """A drug, a program, or a disclosure form is not a person."""
    sentences = (
        "Staff gave Polyethylene Glycol daily.",
        "Staff did not give the Bisacodyl Suppository.",
        "The facility participates in Providing Inclusive Care.",
        "Data was not reported to the National Healthcare Safety Network.",
        "The Uniform Disclosure was not provided.",
    )
    for sentence in sentences:
        stored, warning = _v12_13_mn(
            [{"tag": "0510", "description": sentence}],
            _V12_13_OPENING + "0510 not met as evidenced by " + sentence,
        )
        assert stored and sentence in stored, warning or sentence


def test_v12_14_a_real_name_holds() -> None:
    """A title plus a surname, and a first and last name, still hold."""
    sentences = (
        "Nurse Johnson did not document.",
        "LPA Mendivil reviewed the record.",
        "Jane Smith administered the medication.",
        "Staff said Jane Smith administered the medication.",
    )
    for sentence in sentences:
        held, reason = _v12_13_mn(
            [{"tag": "0510", "description": sentence}],
            _V12_13_OPENING + "0510 not met as evidenced by " + sentence,
        )
        assert held is None and reason and "named person" in reason, sentence


def test_v12_14_broken_code_and_cut_off_cite_hold() -> None:
    """'(ULP', a doubled parenthesis, a swapped resident, and a cut-off rule hold."""
    sentences = (
        "(ULP)-A and a staff member) .",
        "((ULP)-F)",
        "one of three residents a resident",
        "(as indicated in Minnesota Administrative Rule 4659.",
    )
    for sentence in sentences:
        held, reason = _v12_13_mn(
            [{"tag": "0510", "description": sentence}],
            _V12_13_OPENING + "0510 not met as evidenced by the licensee failed to document the medication.",
        )
        assert held is None and reason and "held:" in reason, sentence
        assert "garbled" in reason or "statute" in reason, reason


def test_v12_14_strips_a_method_list_when_a_subject_follows() -> None:
    """A based-on list is the method. One observation in front of staff stays."""
    listed = "Based on observation, interview, and record review the licensee failed to X."
    stored = _v12_10_stored(listed)
    assert stored and "The licensee failed to X." in stored
    assert "Based on observation" not in stored
    joined = "Based on observation and interview, the licensee failed to X."
    kept = _v12_10_stored(joined)
    assert kept and "The licensee failed to X." in kept
    assert "Based on observation" not in kept
    alone = "Based on observation, interview, and record review."
    unchanged, emptied = asm.strip_survey_lead(alone)
    assert not emptied and unchanged == alone
    staff = "Based on observation, staff did not label two medication containers."
    still = _v12_10_stored(staff)
    assert still and "Based on observation, staff did not label two medication containers." in still


def test_v12_14_fallback_holds_the_production_strings() -> None:
    """7724e363 and 40ba85d1 hold when the regulator's own sentence is the bad one.

    The model says a count that is not in the finding, so the copy is the
    report's sentence. That copy is checked, and it does not store.
    """
    phrases = (
        "(ULP)-A and a staff member) .",
        "((ULP)-F)",
        "one of three residents a resident",
        "(as indicated in Minnesota Administrative Rule 4659.",
    )
    for phrase in phrases:
        stored, reason = _v12_13_mn(
            [{"tag": "0510", "description": "The count was ninety."}],
            _V12_13_OPENING + "0510 not met as evidenced by " + phrase,
        )
        assert stored is None and reason and "held:" in reason, phrase
        assert "count word" not in reason, reason
        assert "garbled" in reason or "statute" in reason, reason


def test_v12_15_parenthesised_resident_code_is_dropped() -> None:
    """'(R3)' after the word residents is the same person. Drop the code.

    A bare (R1) is still 'a resident'. The swapped phrase, when the model
    wrote it, still holds. The scrubber must not be what creates that phrase.
    """
    phrase = "for one of three residents (R3) reviewed"
    stored, warning = _v12_13_mn(
        [{"tag": "0510", "description": "The count was ninety."}],
        _V12_13_OPENING + "0510 not met as evidenced by " + phrase,
    )
    assert stored and "for one of three residents reviewed" in stored, warning
    assert "(R3)" not in stored and "residents a resident" not in stored
    held, reason = _v12_13_mn(
        [{"tag": "0510", "description": "one of three residents a resident"}],
        _V12_13_OPENING + "0510 not met as evidenced by the licensee failed to document the medication.",
    )
    assert held is None and reason and "garbled" in reason


def test_v12_15_otc_names_and_a_form_store() -> None:
    """An over-the-counter product is not a person. A first and last name still is."""
    sentences = (
        "Staff did not administer Refresh Tears as ordered.",
        "The resident's Systane eye drops were not labeled.",
        "Staff applied Soothing Cream ointment.",
    )
    for sentence in sentences:
        stored, warning = _v12_13_mn(
            [{"tag": "0510", "description": sentence}],
            _V12_13_OPENING + "0510 not met as evidenced by " + sentence,
        )
        assert stored and sentence in stored, warning or sentence
    held, reason = _v12_13_mn(
        [{"tag": "0510", "description": "Jane Smith administered the medication."}],
        _V12_13_OPENING + "0510 not met as evidenced by Jane Smith administered the medication.",
    )
    assert held is None and reason and "named person" in reason


def test_v12_15_summary_with_no_finding_holds() -> None:
    """A visit line and a 'further orders' line, with nothing the home did, holds.

    The same text stores once a sentence says what the licensee failed to do.
    """
    bare = (
        "Minnesota Department of Health completed a licensing survey on 5/1/2026 "
        "and issued 3 correction orders. The report lists 2 further correction orders."
    )
    assert asm.narrative_hold(bare) == "no finding sentence"
    kept = (
        "Minnesota Department of Health completed a licensing survey on 5/1/2026 "
        "and issued 3 correction orders. The licensee failed to label two medications. "
        "The report lists 2 further correction orders."
    )
    assert asm.narrative_hold(kept) is None
    assert asm.narrative_hold(
        "Minnesota Department of Health completed a licensing survey. "
        "The report lists 2 further deficiencies."
    ) == "no finding sentence"
    assert asm.narrative_hold(
        "The department completed a survey. The report lists 4 further findings."
    ) == "no finding sentence"


def test_v12_15_complaint_called_a_survey_holds() -> None:
    """A complaint the summary calls a survey does not store.

    The same complaint called a complaint investigation stores. A survey that
    is not a complaint stores. The flag, the visit type, and the source header
    are each enough to make the row a complaint.
    """
    survey = "Minnesota Department of Health completed a survey on 3/2/2026."
    assert asm.narrative_hold(survey, is_complaint=True) == "survey on a complaint"
    complaint = (
        "Minnesota Department of Health completed a complaint investigation on 3/2/2026."
    )
    assert asm.narrative_hold(complaint, is_complaint=True) is None
    full = "Minnesota Department of Health completed a full survey on 3/2/2026."
    assert asm.narrative_hold(full, is_complaint=False) is None
    assert asm.narrative_hold(survey, inspection_type="complaint") == "survey on a complaint"
    assert asm.narrative_hold(full, inspection_type="investigation") == "survey on a complaint"
    assert asm.narrative_hold(
        survey,
        evidence="Complaint investigation conducted on site.",
    ) == "survey on a complaint"
    assert asm.narrative_hold(
        survey,
        evidence="Onsite investigation of the home.",
    ) == "survey on a complaint"
    sentence = "The licensee failed to label two medications."
    held, reason = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "0510 not met as evidenced by " + sentence,
        is_complaint=True,
    )
    assert held is None and reason and "survey on a complaint" in reason
    stored, warning = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        "On March 10, 2024, the Minnesota Department of Health completed a complaint investigation. "
        "0510 not met as evidenced by " + sentence,
        is_complaint=True,
    )
    assert stored and sentence in stored, warning
    assert "complaint investigation" in stored
    kept, clear = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "0510 not met as evidenced by " + sentence,
        is_complaint=False,
    )
    assert kept and "full survey" in kept, clear
    assert asm.narrative_hold(
        "Minnesota Department of Health completed surveys on 3/2/2026.",
        is_complaint=True,
    ) == "survey on a complaint"


def test_v12_15_surveyor_on_a_complaint_stores() -> None:
    """surveyor is the inspector's title. It is not the word survey.

    The whole words survey and surveys hold on a complaint. surveyor and
    surveyors do not, including on the finished summary.
    """
    sentence = "The facility could not produce records for the surveyor."
    assert asm.narrative_hold(sentence, is_complaint=True) is None
    assert asm.narrative_hold(
        "The facility could not produce records for the surveyors.",
        is_complaint=True,
    ) is None
    stored, warning = _v12_13_mn(
        [{"tag": "0510", "description": sentence}],
        "On March 10, 2024, the Minnesota Department of Health completed a complaint investigation. "
        "0510 not met as evidenced by " + sentence,
        is_complaint=True,
    )
    assert stored and sentence in stored, warning


def test_v12_15_complaint_gets_no_zero_line() -> None:
    """The fixed zero line is for a routine visit. A complaint gets no summary.

    The flag and the visit type each block the line, in California and in
    Minnesota. A published California visit that is not a complaint still
    gets the line, and the model is not called.
    """
    import tempfile

    called: list[dict] = []

    class _Messages:
        def create(self, **kw):
            called.append(kw)
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=si._NO_FINDINGS)])

    client = types.SimpleNamespace(messages=_Messages())
    california = (
        "On March 10, 2024, the California Department of Social Services completed a full survey. "
        "No deficiencies were cited during this visit at the home."
    )
    minnesota = (
        "On March 10, 2024, the Minnesota Department of Health completed a full survey. "
        "No deficiencies were cited during this visit at the home."
    )
    routine = si.summarize(
        client, "survey", False, None, california,
        state_code="CA", deficiency_count=0, published=True, record_date="2024-03-10",
    )
    assert routine and "No deficiencies were cited at this visit." in routine
    assert called == []
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        minnesota_complaint = si.summarize(
            client, "survey", True, None, minnesota,
            state_code="MN", deficiency_count=0, published=True, record_date="2024-03-10",
            warning_log=path, inspection_id="mn-zero",
        )
        assert minnesota_complaint is None
        assert "zero-citation" in _last_warning(path)["warnings"][-1]
        california_complaint = si.summarize(
            client, "survey", True, None, california,
            state_code="CA", deficiency_count=0, published=True, record_date="2024-03-10",
            warning_log=path, inspection_id="ca-zero",
        )
        assert california_complaint is None
        assert "zero-citation" in _last_warning(path)["warnings"][-1]
        by_type = si.summarize(
            client, "investigation", False, None, california,
            state_code="CA", deficiency_count=0, published=True, record_date="2024-03-10",
            warning_log=path, inspection_id="ca-type",
        )
        assert by_type is None
    assert called == []
    assert all(
        item is None or "No deficiencies were cited at this visit." not in item
        for item in (minnesota_complaint, california_complaint, by_type)
    )




# ---------------------------------------------------------------------------
# Round 4 (Reviewer rulings 2026-12-14): COVID-19 wording and "clean" to manual review.
# ---------------------------------------------------------------------------


def _r4_stored(description: str, narrative: str, state: str = "OR", tag: str = "C0160", inspection_type: str = "State Licensure"):
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = f"{tmp}/warnings.jsonl"
        stored = si.summarize(
            _json_client(json.dumps([{"tag": tag, "description": description}])),
            inspection_type, False, None, narrative,
            state_code=state, deficiency_count=1, record_date="2022-08-11",
            warning_log=path, inspection_id="r4",
        )
        log = Path(path).read_text() if Path(path).exists() else ""
    return stored, log


def test_r4_covid_variants_are_flagged_and_exact_form_is_not() -> None:
    from _summary_assemble import covid_variant_problem, normalize_covid
    for variant in (
        "the spread of COVID nineteen.", "the spread of COVID-nineteen.", "the spread of covid nineteen.",
        "the spread of COVID 19.", "the spread of COVID19.", "the spread of Covid-19.",
        "the spread of covid-19.", "the spread of COVID - 19.", "the spread of COVID\u201319.",
        "coronavirus disease 2019.",
    ):
        assert covid_variant_problem(variant), variant
        fixed = normalize_covid(variant)
        assert covid_variant_problem(fixed) is None, (variant, fixed)
        assert "COVID-19." in fixed, (variant, fixed)
    # A bare COVID is flagged only: it is never rewritten (round 5).
    assert covid_variant_problem("during the COVID outbreak.")
    assert normalize_covid("during the COVID outbreak.") == "during the COVID outbreak."
    for ok in ("the spread of COVID-19.", "an active COVID-19 outbreak.", "no mention here."):
        assert covid_variant_problem(ok) is None, ok
        assert normalize_covid(ok) == ok, ok
    assert normalize_covid("COVID nineteen and COVID 19") == "COVID-19 and COVID-19"


def test_r4_covid_normalised_in_prompt_and_post_process() -> None:
    assert 'always write "COVID-19"' in si.DESCRIBE_SYSTEM_PROMPT
    source = (
        "Violation C0160\nBased on observation and interview, it was determined the facility failed to "
        "exercise reasonable precautions against any condition that could threaten the health, safety, or "
        "welfare of residents. Oregon Department of Human Services infection control guidelines, which were "
        "established to protect the facility staff and residents from the spread of COVID 19, were not being "
        "followed by the facility. Two facility staff members were observed not wearing masks while providing "
        "resident care."
    )
    for written in (
        "Oregon Department of Human Services infection control guidelines established to protect facility staff and residents from the spread of COVID nineteen were not being followed by the facility.",
        "Oregon Department of Human Services infection control guidelines established to protect facility staff and residents from the spread of COVID-19 were not being followed by the facility.",
    ):
        stored, log = _r4_stored(written, source)
        assert stored, (written, log)
        assert "COVID-19" in stored and "nineteen" not in stored.lower(), stored
        assert "COVID 19 " not in stored, stored
        assert "COVID-19 variant" not in log, log


def test_r4_any_clean_goes_to_manual_review() -> None:
    from _summary_assemble import clean_manual_review
    for text in (
        "The facility failed to ensure the kitchen was clean and in good repair.",
        "The cart had clean food storage containers on it.",
        "Staff did not clean the shower chair.",
        "Staff implemented environmental cleaning and disinfection practices.",
        "The home had cleanliness problems.",
        "The floors were cleaned.",
    ):
        assert clean_manual_review(text), text
    for text in ("The facility failed to post the hours.", "A cleanup was not documented.", "unclean"):
        if text.startswith("A cleanup"):
            assert clean_manual_review(text)  # any word starting with clean
        else:
            assert clean_manual_review(text) is None, text
    # End to end: the verdict is recorded for manual review.
    source = "Violation C0240\nBased on observation, it was determined the facility failed to keep the kitchen clean. Food debris was on the floor."
    stored, log = _r4_stored("The facility failed to keep the kitchen clean.", source, tag="C0240")
    assert "manual review: clean" in log, log


# ---------------------------------------------------------------------------
# Round 5 (Reviewer fix-first list 2026-12-14): COVID rewrite meaning changes, named-person gate.
# ---------------------------------------------------------------------------


def test_r5_covid_never_consumes_a_full_stop() -> None:
    from _summary_assemble import covid_variant_problem, normalize_covid
    text = "There was an outbreak of COVID. 19 residents were infected."
    assert normalize_covid(text) == text
    assert covid_variant_problem(text)
    assert normalize_covid("They had COVID19.") == "They had COVID-19."
    assert normalize_covid("They had COVID nineteen.") == "They had COVID-19."
    assert normalize_covid("They had COVID 19. Staff wore masks.") == "They had COVID-19. Staff wore masks."


def test_r5_covid_spaced_19_before_a_plural_stays_as_written() -> None:
    from _summary_assemble import covid_variant_problem, normalize_covid
    for text in (
        "COVID 19 residents were infected", "COVID 19 staff members were out", "COVID 19 days of isolation",
        "COVID 19 doses were given", "COVID 19 tests were done", "COVID nineteen residents were sick",
        "COVID 19 cases were reported", "COVID 19 patients were moved", "COVID 19 employees were out",
        "COVID 19 caregivers were out",
    ):
        assert normalize_covid(text) == text, text
        assert covid_variant_problem(text), text  # flagged for manual review
    # Not a plural: still rewritten.
    assert normalize_covid("COVID 19 outbreak") == "COVID-19 outbreak"
    assert normalize_covid("COVID 19 was reported") == "COVID-19 was reported"
    assert normalize_covid("COVID 19-related") == "COVID-19-related"
    # Hyphenated or joined forms carry no hidden count: rewritten or already exact.
    assert normalize_covid("COVID19 residents") == "COVID-19 residents"
    assert normalize_covid("COVID-19 residents") == "COVID-19 residents"
    assert covid_variant_problem("COVID-19 residents") is None


def test_r5_bare_covid_is_flagged_only_never_rewritten() -> None:
    from _summary_assemble import covid_variant_problem, normalize_covid
    for text in (
        "The COVID Preparedness Follow up Questionnaire was not completed.",
        "during the COVID outbreak",
        "tested for covid",
    ):
        assert normalize_covid(text) == text, text
        assert covid_variant_problem(text), text
    # The digit check still allows an exact COVID-19 when the span names COVID in any form.
    from _summary_assemble import digit_problem
    assert digit_problem("The spread of COVID-19 was not prevented.", "the spread of COVID 19 was not prevented") is None


def test_r5_named_person_catches_a_name_after_a_role_word() -> None:
    from _summary_ground import named_person
    for text in (
        "Staff Maria Lopez was not wearing gloves.",
        "Resident Maria Lopez fell.",
        "On 5/1 Staff Maria Lopez did not sign.",
        "Maria Lopez did not sign.",
        "The caregiver Maria Lopez was late.",
        "The licensee, Jose Garcia, did not sign.",
        "Director Smith was told.",
        "Mary-Ann Smith was late.",
    ):
        assert named_person(text, None, names=True) == "named person", text
    # A real name that repeats (signature lines) is NOT excused for appearing twice.
    twice = "Maria Lopez signed the form. Maria Lopez was not on the schedule."
    assert named_person(twice, None, names=True) == "named person"


def test_r5_named_person_allows_program_phrases_and_drug_words() -> None:
    from _summary_ground import named_person
    for text in (
        "A substitute caregiver did not complete the Caregiver Preparatory Training Study Guide.",
        "The Training Workbook Certificates were not on file.",
        "The Six Rights of Safe Medication Administration were not followed.",
        "The Acuity-Based Staffing Tool was not used.",
        "The state and federal Exclusion Lists were not checked.",
        "Providing Inclusive services training was not documented.",
        "Meta Gummy, Zinc Oxide and Docusate Sodium were given.",
        "Medication Levothyroxine was not on the MAR.",
        "Nurse Consultant reviewed the plan.",
        "An RN Consultant stated this.",
        "The Direct Care Staff Daily Reports were not kept.",
    ):
        assert named_person(text, None, names=True) is None, text
    # The allow-list is exact: a pair that is not on it still fires.
    assert named_person("Caregiver Preparatory Maria was late.", None, names=True) == "named person"
def _tpl_release(findings, dropped, header="The Oregon Department of Human Services issued 4 violations at this visit.", log=None):
    text = header + " " + " ".join(findings)
    return si._release(
        text, is_complaint=False, inspection_type="State Licensure", db_penalty=si._MISSING,
        followup_amount=None, defs=None, warning_log=log, inspection_id="tpl",
        header=header, findings=findings, sources=[], dropped=dropped,
    )


def test_tpl_multi_sentence_finding_is_labelled_and_single_is_not() -> None:
    out = _tpl_release([
        "The facility did not keep records. The records were stored in an unlocked room. Staff had no key log.",
        "A caregiver was not trained.",
    ], 2)
    assert "One violation, described in 3 sentences: The facility did not keep records." in out
    assert out.count("One violation, described in") == 1
    assert "A caregiver was not trained." in out and "described in 1" not in out


def test_tpl_two_multi_sentence_findings_each_get_their_own_label() -> None:
    out = _tpl_release([
        "The log was missing. The plan was late.",
        "A door was blocked. A hall was dark. A sink was dry.",
    ], 2)
    assert "described in 2 sentences: The log was missing." in out
    assert "described in 3 sentences: A door was blocked." in out
    assert out.count("One violation, described in") == 2


def test_tpl_abbreviations_do_not_split_a_sentence() -> None:
    cases = [
        ("Dr. Smith did not sign the plan. The plan was missing.", 2),
        ("Mr. Lee and Mrs. Cho did not sign. The plan was missing.", 2),
        ("The resident went to St. Mary Hospital. The plan was missing.", 2),
        ("Mary J. Smith did not sign. The plan was missing.", 2),
        ("Staff did not sign, e.g. the log, on time. The plan was missing.", 2),
        ("Rule No. 5 was not followed. The plan was missing.", 2),
    ]
    for text, want in cases:
        assert len(si._label_sentences(text)) == want, (text, si._label_sentences(text))
    assert len(si._label_sentences("Dr. Smith did not sign the plan.")) == 1
    out = _tpl_release(["Dr. Smith did not sign. The plan was missing."], 3)
    assert "described in 2 sentences: Dr. Smith did not sign." in out


def test_tpl_shared_splitter_is_unchanged() -> None:
    assert si._sentences("Dr. Smith did not sign. The plan was missing.")[0] == "Dr."


def test_tpl_label_is_idempotent() -> None:
    findings = ["The log was missing. The plan was late. A door was blocked."]
    once = _tpl_release(findings, 3)
    twice = si._label_multi_sentence(once, findings)
    thrice = si._label_multi_sentence(twice, findings)
    assert once == twice == thrice
    assert once.count("One violation, described in") == 1


def test_tpl_repeated_sentence_is_still_held() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "w.jsonl")
        out = _tpl_release(
            ["The log was missing. The log was missing."], 0, log=path,
            header="The Oregon Department of Human Services issued 1 violation at this visit.",
        )
        assert out is None
        assert "held:" in _last_warning(path)["warnings"][-1]


def test_tpl_partial_finding_is_labelled_with_the_kept_count() -> None:
    f = "One. Two is here. Three is here. Four is here."
    text = "Header. One. Two is here. Three is here."
    out = si._label_multi_sentence(text, [f])
    assert "described in 3 sentences: One. Two is here. Three is here." in out
    only_first = si._label_multi_sentence("Header. One.", [f])
    assert only_first == "Header. One."


def test_tpl_unmatched_multi_sentence_finding_is_held_with_a_warning() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "w.jsonl")
        out = si._label_multi_sentence(
            "Header. Something else entirely.",
            ["The log was missing. The plan was late."],
            warning_log=path, inspection_id="tpl-miss",
        )
        assert out is None
        w = _last_warning(path)
        assert w["id"] == "tpl-miss"
        assert w["warnings"][-1] == "held: multi-sentence finding not labelled"


if __name__ == "__main__":
    for _n, _f in sorted(globals().items()):
        if _n.startswith("test_") and callable(_f):
            _f()
            print("ok", _n)
