#!/usr/bin/env python3
"""
summarize_inspections.py — Plain-English summaries of inspection records.

Code states the facts: the stored inspection date, the visit type (only when one
is on record), the citation count, and fines, all from structured fields. The
model is asked only to describe what the inspector observed. A record whose
source is only rule text (a code plus a rule sentence, no inspector narrative)
gets a code-written summary and no model call.

Every result passes the QA gate in _summary_qa_gate.py and lands in the holding
table inspection_summary_drafts (migration 0097). Nothing is written to
inspections.narrative_summary except by --promote VERSION. If the holding table
cannot be written, the drafts go to a file and the run exits non-zero.

Usage:
    python summarize_inspections.py --state WA              # drafts to inspection_summary_drafts
    python summarize_inspections.py --state WA --dry-run    # no model calls, prints the selection
    python summarize_inspections.py --state WA --out F      # drafts to the table and to file F
    python summarize_inspections.py --state WA --apply-from F       # load drafts file F into the table
    python summarize_inspections.py --state WA --promote VERSION    # write passing drafts of one batch
    python summarize_inspections.py --smoke         # first 3 records only
    python summarize_inspections.py --refetch       # also select rows that already have a summary
    python summarize_inspections.py --facility-id X # one facility only

Requires:
    ANTHROPIC_API_KEY in .env.local (draft mode only)
    DATABASE_URL in .env.local
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone

import anthropic
import psycopg
from dotenv import load_dotenv

_SCRAPERS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRAPERS_DIR not in sys.path:
    sys.path.insert(0, _SCRAPERS_DIR)

from _summary_qa_gate import (
    MAX_CHARS,
    check as qa_check,
    observation_problems,
    rule_text_only,
    strip_poc_tail,
    title_problems,
    usable_citation_text,
)
from _wa_summary_guard import strip_unfounded_dementia_contract

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env.local"))

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

MODEL = "claude-haiku-4-5-20251001"  # fast + cheap for summarization

# Bump when OBSERVE_SYSTEM_PROMPT / USER_TEMPLATE or the code templates change.
# The stamp on every draft and promoted row is "<prompt>.<template>@<git sha>/<batch>".
OBSERVE_PROMPT_VERSION = "obs-1"
TEMPLATE_VERSION = "tmpl-4"

# Nothing longer is sent to the model; the row is held as "long_input" for the
# per-finding path instead of being summarized from a part of the report.
LONG_INPUT_CHARS = 24_000
_NO_OBSERVATIONS = "NO OBSERVATIONS IN TEXT"

# ---------------------------------------------------------------------------
# Page-number strip (mirrors the UI-side fix)
# ---------------------------------------------------------------------------
PAGE_NUM_RE = re.compile(r"^(\d+\s+)+")
CONTINUES_RE = re.compile(r"^\*\*\*report continues from LIC9099\*\*\*\s*", re.IGNORECASE)
BOILERPLATE_RE = re.compile(
    r"^(Facility Type:.*?(?=\n\n|\Z)|"
    r"COMP II by CAB.*?(?=\n\n|\Z))",
    re.DOTALL | re.IGNORECASE,
)


def clean_narrative(raw: str) -> str:
    text = PAGE_NUM_RE.sub("", raw)
    text = CONTINUES_RE.sub("", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Code-written facts
# ---------------------------------------------------------------------------

# The citation noun each regulator uses (from PR #278 _summary_assemble._NOUN).
_NOUN = {
    "MN": ("correction order", "correction orders"),
    "CA": ("citation", "citations"),
    "OR": ("violation", "violations"),
    "TX": ("violation", "violations"),
    "WA": ("deficiency", "deficiencies"),
    "IL": ("violation", "violations"),
    "PA": ("violation", "violations"),
}
_DEFAULT_NOUN = ("deficiency", "deficiencies")

RULE_ONLY_CLOSING = "The record lists the rules cited and does not describe what the inspector saw."


def _flat(text: str | None) -> str:
    return " ".join((text or "").split())


def _date_words(value: object) -> str | None:
    if isinstance(value, date):
        day = value
    else:
        try:
            day = date.fromisoformat(str(value or "").strip()[:10])
        except ValueError:
            return None
    return f"{day:%B} {day.day}, {day.year}"


def _fine_words(value: object) -> str | None:
    try:
        amount = float(str(value)) if value is not None else 0.0
    except ValueError:
        return None
    if amount <= 0:
        return None
    return f"${amount:,.0f}" if amount == int(amount) else f"${amount:,.2f}"


def _noun(record: dict, count: int) -> str:
    if (record.get("source_agency") or "").upper().startswith("CMS"):
        single, plural = _DEFAULT_NOUN
    else:
        single, plural = _NOUN.get((record.get("state_code") or "").upper(), _DEFAULT_NOUN)
    return single if count == 1 else plural


def fact_sentences(record: dict) -> list[str]:
    """Date, visit type, count, and fines, from structured fields only."""
    sentences: list[str] = []
    when = _date_words(record.get("inspection_date"))
    if when:
        sentences.append(f"This inspection is dated {when}.")
    kind = _flat(record.get("inspection_type"))
    if kind:
        sentences.append(f'The visit type on record is "{kind}".')
    count = int(record.get("total_deficiency_count") or 0)
    if count > 0:
        sentences.append(f"The record shows {count} {_noun(record, count)}.")
    fine = _fine_words(record.get("penalty"))
    if fine:
        sentences.append(f"Fines on record total {fine}.")
    return sentences


def _cited_rules(record: dict) -> list[tuple[str, str]]:
    rules: list[tuple[str, str]] = []
    seen: set[str] = set()
    for row in record.get("deficiencies") or []:
        code = _flat(row.get("code"))
        if not code or code in seen:
            continue
        seen.add(code)
        rules.append((code, _flat(row.get("description"))))
    return rules


def withheld_titles(record: dict) -> list[str]:
    """Codes whose stored rule title has a banned word or a name, so only the code is printed."""
    row = gate_row(record, "template")
    return [code for code, title in _cited_rules(record) if title and title_problems(title, row)]


def rule_only_summary(record: dict) -> str:
    """Deterministic summary of a record that states only the rules cited."""
    facts = fact_sentences(record)
    rules = _cited_rules(record)
    withheld = set(withheld_titles(record))
    count = int(record.get("total_deficiency_count") or 0)
    lead = "Rules cited:" if len(rules) == count else "Rules on record include:"
    detailed = "; ".join(
        f'{code} ("{title}")' if title and code not in withheld else code for code, title in rules
    )
    text = " ".join(facts + [f"{lead} {detailed}.", RULE_ONLY_CLOSING])
    if len(text) > MAX_CHARS:
        codes = ", ".join(code for code, _ in rules)
        text = " ".join(facts + [f"{lead} {codes}.", RULE_ONLY_CLOSING])
    return text


def _deficiency_hash_key(row: dict) -> tuple:
    """Canonical order for the hashed deficiency fields only."""
    code = row.get("code")
    code_text = str(code).strip() if code else ""
    return (
        code_text == "",
        code_text,
        str(row.get("description") or ""),
        str(row.get("inspector_narrative") or ""),
    )


def deficiency_sort_key(row: dict) -> tuple:
    """Total order for citation rows: code, cited date, id, then the stored text."""
    code = row.get("code") or row.get("ftag")
    code_text = str(code).strip() if code else ""
    return (
        code_text == "",
        code_text,
        str(row.get("cited_date") or ""),
        str(row.get("id") or ""),
        str(row.get("description") or ""),
        str(row.get("inspector_narrative") or ""),
    )


def sorted_deficiencies(rows: list | None) -> list[dict]:
    return sorted(list(rows or []), key=deficiency_sort_key)


def citation_finding_text(narrative: str | None) -> str:
    """Inspector finding with any Plan-of-Correction tail removed. Never truncated."""
    return strip_poc_tail(narrative)


def ca_cited_rows(record: dict) -> list[dict]:
    if (record.get("state_code") or "").upper() != "CA":
        return []
    return sorted_deficiencies(record.get("deficiencies") or [])


def ca_has_usable_citations(record: dict) -> bool:
    return any(usable_citation_text(row.get("inspector_narrative")) for row in ca_cited_rows(record))


def ca_missing_usable_citations(record: dict) -> bool:
    """Cited California visit whose deficiency rows have no usable finding text."""
    if (record.get("state_code") or "").upper() != "CA":
        return False
    cited = int(record.get("total_deficiency_count") or 0) > 0 or bool(record.get("deficiencies"))
    return cited and not ca_has_usable_citations(record)


def _cited_code_label(row: dict) -> str:
    code = _flat(row.get("code") or row.get("ftag"))
    return f"[{code}]" if code else "[unnumbered]"


def cited_deficiencies_block(record: dict) -> str:
    lines: list[str] = []
    for row in ca_cited_rows(record):
        finding = citation_finding_text(row.get("inspector_narrative"))
        if not finding:
            finding = "(no inspector narrative on this citation)"
        lines.append(f"{_cited_code_label(row)} {finding}")
    return "\n".join(lines)


def source_text(record: dict) -> str:
    parts = [record.get("narrative") or ""]
    for row in record.get("deficiencies") or []:
        parts.append(row.get("description") or "")
        parts.append(row.get("inspector_narrative") or "")
    return "\n\n".join(part for part in parts if part.strip())


def gate_row(record: dict, written_by: str = "model") -> dict:
    return {
        "inspection_date": record.get("inspection_date"),
        "inspection_type": record.get("inspection_type"),
        "state_code": record.get("state_code"),
        "source_agency": record.get("source_agency"),
        "total_deficiency_count": int(record.get("total_deficiency_count") or 0),
        "deficiency_codes": [row.get("code") for row in record.get("deficiencies") or [] if row.get("code")],
        "source_text": source_text(record),
        "narrative": record.get("narrative") or "",
        "facility_name": record.get("facility_name"),
        "inspector_narratives": [
            row.get("inspector_narrative") or "" for row in record.get("deficiencies") or []
        ],
        "deficiency_rules": [
            (row.get("code"), row.get("description")) for row in record.get("deficiencies") or []
        ],
        "written_by": written_by,
    }


def is_rule_only(record: dict) -> bool:
    return bool(_cited_rules(record)) and rule_text_only(gate_row(record))


# ---------------------------------------------------------------------------
# Model prompt: observations only
# ---------------------------------------------------------------------------

OBSERVE_SYSTEM_PROMPT = """You describe what a state inspector observed, in plain words, for families.

Code already states the inspection date, the visit type, the number of citations, and any fine.
You add only what the inspector observed or found.

Reply with one to three sentences of plain text. No lists, headers, or markdown.
- Describe only what the inspector observed or found: what failed, did not happen, or was not done.
- Do not state any date, day, time, or year.
- Do not state how many citations, deficiencies, violations, or correction orders there were.
- Do not name a visit type: never write routine, annual, complaint, follow-up, investigation,
  licensing, or renewal.
- Do not state a fine, a penalty, or a dollar amount.
- Never restate what a rule requires. Never write must, shall, should, needs to, or is required to.
- Do not name residents, staff, or inspectors, and do not write identifiers such as "Resident #2";
  write "a resident" or "a caregiver".
- Anything a resident, family member, or staff member said must be attributed to that person
  ("a resident said"). Never state it as fact.
- Keep a partial count partial ("one of three residents").
- No evaluative words such as serious, severe, significant, alarming, concerning, excellent, safe,
  best, verified, passed, or clean.
- Use "licensee" or "facility" exactly as the narrative writes it.

Bad: "The facility must review each resident's care plan every six months."
Good: "The facility did not update a resident's care plan."

If the narrative describes no observation (only rules, forms, or boilerplate), reply exactly:
NO OBSERVATIONS IN TEXT"""

USER_TEMPLATE = """State: {state_code}
{state_note}
Narrative:
{narrative}

Describe only what the inspector observed. Do not name a visit type. Do not state a date, a count, or a fine."""

CA_CITED_USER_TEMPLATE = """State: {state_code}
{state_note}
CITED DEFICIENCIES (the only findings to describe):
{cited_block}

VISIT NARRATIVE (background context only; may include uncited observations, advisory/technical-assistance notes, and compliant tour statements — do NOT describe these as cited findings):
{narrative}

California cited-inspection rules:
- Describe ONLY the cited deficiencies listed under CITED DEFICIENCIES.
- Never present advisory notes, technical assistance (LIC 9102 / LIC 9102AN), follow-up checklists, or uncited walk-through observations as cited findings.
- Never write partial-conformity or reassurance language claiming or implying other areas were fine (no "otherwise", "all other areas", "all other", "in good repair", "in compliance", "in conformity", "appeared clean", "clean and in good repair", "found to be in order", "no other observations").
- Never adopt the facility's explanation or excuse in place of what the state inspector cited.
- Never state a cause-and-effect claim ("resulted in", "led to", "caused") unless that exact causal link is explicitly stated in the citation text.
- Describe every cited deficiency when there are a few, or the main cited deficiencies when there are many.

Describe only what the inspector observed. Do not name a visit type. Do not state a date, a count, or a fine."""


def _state_note(record: dict) -> str:
    state = (record.get("state_code") or "").upper()
    if state == "WA":
        if record.get("holds_sdc"):
            return "DSHS dementia contract: yes. Mention it only when the narrative does.\n"
        return (
            "DSHS dementia contract: no. Do not mention Specialized Dementia Care, an SDC contract, "
            "SDCP, or dementia-care contract requirements.\n"
        )
    if state == "CA":
        return "Avoid acronyms such as LPA, RCFE, or ADL.\n"
    return "Do not mention California, Title 22, or CDSS.\n"


def _model_input_chars(record: dict) -> int:
    """Length of the text the model would see. Citation findings are never truncated."""
    narrative = record.get("narrative") or ""
    if (
        (record.get("state_code") or "").upper() == "CA"
        and ca_cited_rows(record)
        and ca_has_usable_citations(record)
    ):
        return len(cited_deficiencies_block(record)) + len(narrative)
    return len(narrative)


def user_message(record: dict) -> str:
    state = (record.get("state_code") or "").upper()
    narrative = record.get("narrative") or ""
    # Cited California visits: the model must see the LIC 809-D citation text.
    # The walk-through is context only. If no citation row has usable finding
    # text, fall back to the walk-through; the QA gate still holds the draft.
    if state == "CA" and ca_cited_rows(record) and ca_has_usable_citations(record):
        return CA_CITED_USER_TEMPLATE.format(
            state_code=state,
            state_note=_state_note(record),
            cited_block=cited_deficiencies_block(record),
            narrative=narrative,
        )
    return USER_TEMPLATE.format(
        state_code=state,
        state_note=_state_note(record),
        narrative=narrative,
    )


class _Meter:
    """Counts calls and tokens for one row, so a draft can say what it cost."""

    def __init__(self, client: object) -> None:
        self._client = client
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.messages = self

    def create(self, **kwargs: object) -> object:
        resp = self._client.messages.create(**kwargs)
        self.calls += 1
        usage = getattr(resp, "usage", None)
        self.input_tokens += int(getattr(usage, "input_tokens", 0) or 0)
        self.output_tokens += int(getattr(usage, "output_tokens", 0) or 0)
        return resp

    def cost(self) -> dict:
        return {"calls": self.calls, "input_tokens": self.input_tokens, "output_tokens": self.output_tokens}


def describe_observations(client: object, record: dict) -> tuple[str | None, str | None]:
    """(model text, None) or (None, hold reason)."""
    for attempt in range(5):
        try:
            resp = client.messages.create(
                model=MODEL,
                max_tokens=400,
                system=OBSERVE_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message(record)}],
            )
        except Exception as e:
            message = str(e).lower()
            if attempt < 4 and any(token in message for token in ("429", "rate", "overloaded", "529")):
                time.sleep(min(30, 2 ** attempt))
                continue
            print(f"    Claude error: {e}")
            return None, "model_error"
        text = _flat(resp.content[0].text)
        if text.upper().startswith(_NO_OBSERVATIONS):
            return None, "no_observations"
        if re.search(
            r"\b(I don't|I do not|I cannot|I can't|I can not)\b|please provide|to write an accurate",
            text,
            re.I,
        ) or text.startswith("#"):
            return None, "model_refused"
        return text, None
    return None, "model_error"


# ---------------------------------------------------------------------------
# One draft per record
# ---------------------------------------------------------------------------


def input_sha256(record: dict) -> str:
    """Hash of every stored field the draft was made from. A changed record is a stale draft."""
    payload = {
        key: record.get(key)
        for key in (
            "raw_narrative", "inspection_type", "is_complaint", "outcome", "holds_sdc",
            "total_deficiency_count", "inspection_date", "penalty", "source_agency",
            "state_code", "facility_name",
        )
    }
    # Hash only the pre-PR content fields so an unchanged pending draft keeps
    # its stored hash. Sort by those same fields so duplicate or NULL codes
    # cannot flip the hash, while a single or non-tied row keeps the old order.
    payload["deficiencies"] = sorted(
        (
            {
                "code": row.get("code"),
                "description": row.get("description"),
                "inspector_narrative": row.get("inspector_narrative"),
            }
            for row in record.get("deficiencies") or []
        ),
        key=_deficiency_hash_key,
    )
    blob = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def draft_for(record: dict, client: object | None, *, dry_run: bool) -> dict:
    """Summary, gate result, and cost for one record. Never touches the database."""
    meter = _Meter(client) if client is not None else None
    summary: str | None = None
    path = "observations"
    reasons: list[str] = []
    model_used: str | None = None
    if not record.get("narrative"):
        path, reasons = "held", ["empty_source"]
    elif is_rule_only(record):
        path = "rule_only"
        summary = rule_only_summary(record)
    elif _model_input_chars(record) > LONG_INPUT_CHARS:
        path, reasons = "held", ["long_input"]
    elif ca_missing_usable_citations(record):
        # Cited California rows with no usable LIC 809-D text are held for
        # review. Calling the model would only spend money on a guaranteed hold.
        path, reasons = "held", ["NO_USABLE_CITATION_TEXT"]
    elif dry_run:
        pass
    elif meter is None:
        path, reasons = "held", ["model_error"]
    else:
        model_used = MODEL
        text, why = describe_observations(meter, record)
        if why:
            path, reasons = "held", [why]
        else:
            reasons += observation_problems(text)
            if (record.get("state_code") or "").upper() != "CA" and re.search(r"\b(Title 22|CDSS)\b", text):
                reasons.append("MODEL_STATE: California wording on a non-CA record")
            if (record.get("state_code") or "").upper() == "WA":
                kept = strip_unfounded_dementia_contract(text, bool(record.get("holds_sdc")))
                if kept != text:
                    reasons.append("MODEL_SDC: unfounded Specialized Dementia Care claim")
            summary = " ".join(fact_sentences(record) + [text])
    if summary is not None:
        written_by = "template" if path == "rule_only" else "model"
        reasons += qa_check(summary, gate_row(record, written_by)).reasons
    return {
        "inspection_id": record["id"],
        "facility_id": record.get("facility_id"),
        "facility": record.get("facility_name"),
        "state": (record.get("state_code") or "").upper(),
        "inspection_date": record.get("inspection_date"),
        "path": path,
        "summary": summary,
        "gate": {"passed": summary is not None and not reasons, "reasons": reasons},
        "model": model_used,
        "cost": meter.cost() if meter else {"calls": 0, "input_tokens": 0, "output_tokens": 0},
        "input_sha256": input_sha256(record),
        "titles_withheld": withheld_titles(record) if path == "rule_only" else [],
    }


# ---------------------------------------------------------------------------
# Database reads
# ---------------------------------------------------------------------------

_SELECT_COLUMNS_TAIL = """
                           i.inspection_date,
                           i.civil_money_penalty_total,
                           i.source_agency,
                           i.narrative_summary,
                           i.facility_id"""


def _defs_by_inspection(cur, inspection_ids: list) -> dict:
    if not inspection_ids:
        return {}
    cur.execute(
        """
        SELECT inspection_id, COALESCE(code, ftag), description, inspector_narrative, id, cited_date
        FROM deficiencies
        WHERE inspection_id = ANY(%s::uuid[])
        ORDER BY COALESCE(code, ftag) NULLS LAST, cited_date NULLS LAST, id
        """,
        ([str(i) for i in inspection_ids],),
    )
    grouped: dict = {}
    for insp_id, code, description, narrative, def_id, cited_date in cur.fetchall():
        grouped.setdefault(str(insp_id), []).append(
            {
                "id": str(def_id) if def_id else None,
                "code": code,
                "description": description,
                "inspector_narrative": narrative,
                "cited_date": str(cited_date) if cited_date else None,
            }
        )
    for insp_id, rows in grouped.items():
        grouped[insp_id] = sorted_deficiencies(rows)
    return grouped


def _select_records(cur, args, ids: list[str] | None = None) -> list[dict]:
    """Rows to summarize. With ids: exactly those rows, whatever their summary state."""
    params: list = []
    if args.state.upper() == "CO":
        # Colorado stores the inspector's words on the citation, not in
        # raw_data.narrative. CMS tag statements are the rule text, so
        # they are left out of this summary.
        where_parts = [
            "i.source_agency = 'CO-CDPHE'",
            """(
                EXISTS (
                    SELECT 1 FROM deficiencies d
                    WHERE d.inspection_id = i.id
                      AND length(btrim(coalesce(d.inspector_narrative, ''))) >= 80
                )
                OR (
                    length(btrim(coalesce(i.raw_data->>'inspection_comments', ''))) >= 120
                    AND i.raw_data->>'inspection_comments' NOT LIKE 'Citation coded%%'
                )
            )""",
        ]
    else:
        where_parts = ["length(btrim(coalesce(i.raw_data->>'narrative', ''))) > 0"]
    if ids is not None:
        where_parts.append("i.id = ANY(%s::uuid[])")
        params.append(list(ids))
    else:
        if not args.refetch:
            where_parts.append("i.narrative_summary IS NULL")
        if args.facility_id:
            where_parts.append("i.facility_id = %s")
            params.append(args.facility_id)
    where_parts.append("f.state_code = %s")
    params.append(args.state.upper())
    if ids is None and args.publishable:
        where_parts.append("f.publishable = true")
    only_table = getattr(args, "only_table", None) if ids is None else None
    if only_table:
        if not re.fullmatch(r"backup\.[a-z0-9_]+", only_table):
            raise SystemExit("--only-table must be backup.<lowercase_name>")
        where_parts.append(f"i.id IN (SELECT id FROM {only_table})")
    cited_since = getattr(args, "cited_since", None) if ids is None else None
    if cited_since:
        where_parts.append("i.inspection_date >= %s::date")
        params.append(cited_since)
        where_parts.append(
            "GREATEST(COALESCE(i.total_deficiency_count, 0), "
            "(SELECT count(*)::int FROM deficiencies d WHERE d.inspection_id = i.id)) > 0"
        )
    if ids is None and getattr(args, "skip_drafted", False):
        # Skip only a draft from this prompt/template pair. A tmpl-2 hold must
        # not block the citation-based current-template redraft.
        where_parts.append(
            "NOT EXISTS (SELECT 1 FROM inspection_summary_drafts sd "
            "WHERE sd.inspection_id = i.id AND sd.promoted_at IS NULL AND sd.undone_at IS NULL "
            "AND sd.generator_version LIKE %s)"
        )
        params.append(f"{OBSERVE_PROMPT_VERSION}.{TEMPLATE_VERSION}@%")
    order_by = "i.inspection_date DESC, f.name" if cited_since else "f.name, i.inspection_date DESC"
    if args.state.upper() == "CO":
        columns = f"""
                    SELECT i.id, i.inspection_type, i.is_complaint,
                           i.raw_data->>'complaint_findings',
                           concat_ws(
                             E'\\n\\n',
                             CASE
                               WHEN length(btrim(coalesce(i.raw_data->>'inspection_comments', ''))) >= 120
                                AND i.raw_data->>'inspection_comments' NOT LIKE 'Citation coded%%'
                               THEN i.raw_data->>'inspection_comments'
                             END,
                             (
                               SELECT string_agg(d.inspector_narrative, E'\\n\\n' ORDER BY d.code)
                               FROM deficiencies d
                               WHERE d.inspection_id = i.id
                                 AND length(btrim(coalesce(d.inspector_narrative, ''))) >= 80
                             )
                           ),
                           f.name, f.state_code, false,
                           GREATEST(
                             COALESCE(i.total_deficiency_count, 0),
                             (SELECT count(*)::int FROM deficiencies d WHERE d.inspection_id = i.id)
                           ) AS def_count,{_SELECT_COLUMNS_TAIL}"""
    else:
        columns = f"""
                    SELECT i.id, i.inspection_type, i.is_complaint,
                           i.raw_data->>'outcome', i.raw_data->>'narrative',
                           f.name, f.state_code,
                           (
                             COALESCE(f.wa_dementia_care_contract, false)
                             OR COALESCE(f.wa_earc_sdc_contracted, false)
                             OR EXISTS (
                               SELECT 1
                               FROM unnest(COALESCE(f.wa_contract_types, ARRAY[]::text[])) AS t(label)
                               WHERE t.label ~* 'dementia|memory care|sdc'
                             )
                           ) AS holds_sdc,
                           GREATEST(
                             COALESCE(i.total_deficiency_count, 0),
                             (SELECT count(*)::int FROM deficiencies d WHERE d.inspection_id = i.id)
                           ) AS def_count,{_SELECT_COLUMNS_TAIL}"""
    cur.execute(
        f"""{columns}
                    FROM inspections i
                    JOIN facilities f ON f.id = i.facility_id
                    WHERE {" AND ".join(where_parts)}
                    ORDER BY {order_by}
                    """,
        params,
    )
    rows = cur.fetchall()
    defs = _defs_by_inspection(cur, [row[0] for row in rows])
    records: list[dict] = []
    for (
        insp_id, insp_type, is_complaint, outcome, raw_narrative, fac_name, st_code,
        holds_sdc, def_count, insp_date, penalty, agency, current, facility_id,
    ) in rows:
        records.append({
            "id": str(insp_id),
            "facility_id": str(facility_id) if facility_id else None,
            "facility_name": fac_name,
            "state_code": st_code or "CA",
            "inspection_type": insp_type,
            "is_complaint": bool(is_complaint),
            "outcome": outcome,
            "raw_narrative": raw_narrative,
            "narrative": clean_narrative(raw_narrative or ""),
            "holds_sdc": bool(holds_sdc),
            "total_deficiency_count": int(def_count or 0),
            "inspection_date": str(insp_date) if insp_date else None,
            "penalty": str(penalty) if penalty is not None else None,
            "source_agency": agency,
            "current_summary": current,
            "deficiencies": defs.get(str(insp_id), []),
        })
    return records


# ---------------------------------------------------------------------------
# Holding table, promote, and undo (migration 0097)
# ---------------------------------------------------------------------------

INSERT_DRAFT_SQL = """
INSERT INTO inspection_summary_drafts
  (inspection_id, state_code, generator_version, input_sha256, path, summary,
   gate_passed, gate_reasons, model, cost)
VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
ON CONFLICT (inspection_id, generator_version) DO NOTHING
"""

SELECT_DRAFTS_SQL = """
SELECT id, inspection_id, state_code, generator_version, input_sha256, path, summary,
       gate_passed, gate_reasons
FROM inspection_summary_drafts
WHERE generator_version = %s AND promoted_at IS NULL AND undone_at IS NULL
ORDER BY inspection_id
"""

PROMOTE_SQL = """
UPDATE inspections
SET narrative_summary = %(summary)s, narrative_summary_version = %(version)s
WHERE id = %(id)s
"""
_ONLY_NULL = "  AND narrative_summary IS NULL\n"

MARK_PROMOTED_SQL = """
UPDATE inspection_summary_drafts
SET promoted_at = %(at)s, replaced_summary = %(replaced)s
WHERE id = %(draft_id)s
"""

# Undo a bad batch: find its live rows, clear them, mark its drafts undone.
UNDO_FIND_SQL = """
SELECT id FROM inspections
WHERE narrative_summary_version = %(version)s
ORDER BY id
"""
UNDO_LIVE_SQL = """
UPDATE inspections
SET narrative_summary = NULL, narrative_summary_version = NULL
WHERE narrative_summary_version = %(version)s
"""
UNDO_DRAFTS_SQL = """
UPDATE inspection_summary_drafts
SET undone_at = CURRENT_TIMESTAMP
WHERE generator_version = %(version)s AND promoted_at IS NOT NULL
"""

def _git_sha() -> str:
    sha = os.environ.get("GITHUB_SHA", "").strip()
    if sha:
        return sha[:7]
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short=7", "HEAD"],
            cwd=_SCRAPERS_DIR, capture_output=True, text=True, check=False,
        )
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=_SCRAPERS_DIR, capture_output=True, text=True, check=False,
        )
    except OSError:
        return "nogit"
    sha = out.stdout.strip() or "nogit"
    return f"{sha}+dirty" if dirty.stdout.strip() else sha


def generator_version(batch: str) -> str:
    return f"{OBSERVE_PROMPT_VERSION}.{TEMPLATE_VERSION}@{_git_sha()}/{batch}"


def promote(records: list[dict], args, conn) -> dict:
    """Write passing drafts whose input is unchanged, stamped with their version. One transaction.

    The only code that writes inspections.narrative_summary. records: holding-table
    drafts with draft_id, inspection_id, summary, gate {passed}, input_sha256,
    generator_version, and path.
    """
    counts = {
        "read": len(records), "passed": 0, "written": 0,
        "skipped_changed_text": 0, "failed_recheck": 0, "skipped_not_null": 0,
    }
    passing = [r for r in records if (r.get("gate") or {}).get("passed") and r.get("summary")]
    counts["passed"] = len(passing)
    now = datetime.now(timezone.utc).isoformat()
    with conn.cursor() as cur:
        current = {
            rec["id"]: rec
            for rec in _select_records(cur, args, ids=[str(r["inspection_id"]) for r in passing])
        } if passing else {}
        sql = PROMOTE_SQL
        if not args.refetch:
            sql = sql.rstrip() + "\n" + _ONLY_NULL
        for draft in passing:
            rec = current.get(str(draft["inspection_id"]))
            if rec is None or input_sha256(rec) != draft.get("input_sha256"):
                counts["skipped_changed_text"] += 1
                continue
            written_by = "template" if draft.get("path") == "rule_only" else "model"
            if not qa_check(draft["summary"], gate_row(rec, written_by)).passed:
                counts["failed_recheck"] += 1
                continue
            if not args.refetch and rec.get("current_summary") is not None:
                counts["skipped_not_null"] += 1
                continue
            cur.execute(sql, {"summary": draft["summary"], "version": draft.get("generator_version"), "id": rec["id"]})
            if cur.rowcount == 0:
                counts["skipped_not_null"] += 1
                continue
            counts["written"] += 1
            cur.execute(
                MARK_PROMOTED_SQL,
                {"at": now, "replaced": rec.get("current_summary"), "draft_id": draft["draft_id"]},
            )
    conn.commit()
    return counts


def _print_counts(counts: dict) -> None:
    print(
        "Done. read={read} passed={passed} written={written} "
        "skipped_changed_text={skipped_changed_text} failed_recheck={failed_recheck} "
        "skipped_not_null={skipped_not_null}".format(**counts)
    )


def _check_state(records: list[dict], state: str) -> None:
    other = sorted({r.get("state") or r.get("state_code") for r in records} - {state})
    if other:
        print(f"ERROR: drafts are for {', '.join(map(str, other))}; pass --state to match.")
        sys.exit(1)


def apply_from_file(path: str, args, connect) -> int:
    """Load a drafts file into the holding table. Writes no live row; promote with --promote."""
    with open(path, encoding="utf-8") as fh:
        records = [json.loads(line) for line in fh if line.strip()]
    _check_state(records, args.state.upper())
    try:
        with connect(DATABASE_URL) as conn:
            insert_drafts(records, conn)
    except Exception as e:
        print(f"ERROR: {_table_error(e)} Nothing was loaded and nothing was written to inspections.narrative_summary.")
        sys.exit(1)
    versions = sorted({str(r.get("generator_version")) for r in records})
    print(f"Loaded {len(records)} drafts from {path} into inspection_summary_drafts. Nothing was written to inspections.narrative_summary.")
    for version in versions:
        print(f"  python3 scrapers/summarize_inspections.py --state {args.state.upper()} --promote '{version}'")
    return len(records)


def promote_from_table(version: str, args, connect) -> dict:
    with connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(SELECT_DRAFTS_SQL, (version,))
            records = [
                {
                    "draft_id": str(draft_id), "inspection_id": str(insp_id), "state": state,
                    "generator_version": gen, "input_sha256": sha, "path": path,
                    "summary": summary, "gate": {"passed": bool(passed), "reasons": list(reasons or [])},
                }
                for draft_id, insp_id, state, gen, sha, path, summary, passed, reasons in cur.fetchall()
            ]
        _check_state(records, args.state.upper())
        counts = promote(records, args, conn)
    _print_counts(counts)
    return counts


def insert_drafts(drafts: list[dict], conn) -> int:
    with conn.cursor() as cur:
        for d in drafts:
            cur.execute(INSERT_DRAFT_SQL, (
                d["inspection_id"], d["state"], d["generator_version"], d["input_sha256"], d["path"],
                d["summary"], d["gate"]["passed"], d["gate"]["reasons"], d["model"], json.dumps(d["cost"]),
            ))
    conn.commit()
    return len(drafts)


def _table_error(e: Exception) -> str:
    """Plain reason the holding table could not be written. Never echoes the driver message."""
    if getattr(e, "sqlstate", None) == "42P01":
        return "the inspection_summary_drafts table is missing (migration 0097 is not applied here)."
    return f"could not write to inspection_summary_drafts ({type(e).__name__}); the database was unreachable or refused the write."


def _write_file(path: str, drafts: list[dict]) -> None:
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for draft in drafts:
            fh.write(json.dumps(draft, ensure_ascii=False, default=str) + "\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def _parse_args(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Process first 3 records only")
    parser.add_argument("--dry-run", action="store_true", help="No model calls and no writes; print the selection")
    parser.add_argument("--refetch", action="store_true", help="Re-generate existing summaries")
    parser.add_argument("--facility-id", help="Only process inspections for this facility UUID")
    parser.add_argument(
        "--state",
        default="CA",
        help="Only summarize inspections for facilities in this state (default: CA)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Parallel Claude calls. Ingest scripts stay at 1.",
    )
    parser.add_argument(
        "--publishable",
        action="store_true",
        help="Only inspections on homes that are currently published.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Max inspections to summarize this run.",
    )
    parser.add_argument(
        "--skip-drafted",
        action="store_true",
        help="Leave out visits that already have an unpromoted draft (a held draft is not paid for twice).",
    )
    parser.add_argument(
        "--only-table",
        metavar="backup.TABLE",
        help="Only visits whose id is in this backup table (column id), e.g. summaries blanked by an audit.",
    )
    parser.add_argument(
        "--cited-since",
        metavar="YYYY-MM-DD",
        help="Only visits on or after this date with at least one citation, newest first.",
    )
    parser.add_argument(
        "--out",
        help="Also write the drafts to this JSONL file. The holding table is always written; "
        "if it cannot be, drafts go to this file (default summary_drafts/<state>_<UTC>.jsonl).",
    )
    parser.add_argument("--apply-from", help="Load a drafts JSONL file into inspection_summary_drafts; then --promote")
    parser.add_argument("--promote", metavar="VERSION", help="Write passing, unchanged drafts of one batch from the holding table")
    return parser.parse_args(argv)


def main(argv=None, *, connect=None, client=None) -> None:
    args = _parse_args(argv)
    if args.apply_from and args.promote:
        print("ERROR: use --apply-from or --promote, not both.")
        sys.exit(2)
    if (args.apply_from or args.promote) and args.dry_run:
        print("ERROR: --dry-run does not load or promote drafts.")
        sys.exit(2)
    if not DATABASE_URL and connect is None:
        print("ERROR: DATABASE_URL not set in .env.local")
        sys.exit(1)
    connect = connect or psycopg.connect

    if args.apply_from:
        apply_from_file(args.apply_from, args, connect)
        return
    if args.promote:
        promote_from_table(args.promote, args, connect)
        return

    if client is None and not args.dry_run:
        if not ANTHROPIC_API_KEY:
            print("ERROR: ANTHROPIC_API_KEY not set in .env.local")
            sys.exit(1)
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    with connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            records = _select_records(cur, args)

    print(f"Records to summarize: {len(records)}")
    if not records:
        print("Nothing to do.")
        return
    if args.smoke:
        records = records[:3]
    elif args.limit is not None:
        records = records[: args.limit]
        print(f"Capped to {len(records)} (--limit {args.limit})")

    batch = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    version = generator_version(batch)
    created_at = datetime.now(timezone.utc).isoformat()
    workers = max(1, args.workers)
    drafts: list[dict] = []

    def _record(draft: dict) -> None:
        draft["generator_version"] = version
        draft["created_at"] = created_at
        drafts.append(draft)
        name = str(draft["facility"] or "")[:45]
        if args.dry_run:
            if draft["path"] == "observations":
                shown = "would ask the model to describe observations"
            elif draft["summary"]:
                verdict = "pass" if draft["gate"]["passed"] else "held: " + "; ".join(draft["gate"]["reasons"])
                withheld = draft.get("titles_withheld") or []
                note = f" [titles withheld: {', '.join(withheld)}]" if withheld else ""
                shown = f"code-written ({verdict}){note}: {draft['summary']}"
            else:
                shown = f"would hold: {', '.join(draft['gate']['reasons'])}"
            print(f"\n→ {name} {draft['inspection_id']} ({draft['inspection_date'] or 'no date'})\n  [dry-run] {draft['path']}: {shown}")
            return
        verdict = "pass" if draft["gate"]["passed"] else "held: " + "; ".join(draft["gate"]["reasons"])
        print(f"\n→ {name} {draft['inspection_id']}\n  {draft['path']} — {verdict}")

    if workers == 1:
        for record in records:
            _record(draft_for(record, client, dry_run=args.dry_run))
    else:
        print(f"Running {workers} workers.", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(draft_for, record, client, dry_run=args.dry_run) for record in records]
            for future in as_completed(futures):
                _record(future.result())

    if args.dry_run:
        written = [d for d in drafts if d["path"] == "rule_only"]
        print(
            f"\nCode-written: {len(written)}, passed the gate: {sum(d['gate']['passed'] for d in written)}, "
            f"rule titles withheld on {sum(bool(d.get('titles_withheld')) for d in written)} rows."
        )
        print(f"Dry run. {len(drafts)} selected. No model calls and nothing written.")
        return

    out = args.out or os.path.join("summary_drafts", f"{args.state.upper()}_{batch}.jsonl")
    if args.out:
        _write_file(out, drafts)
    passed = sum(1 for d in drafts if d["gate"]["passed"])
    try:
        with connect(DATABASE_URL) as conn:
            insert_drafts(drafts, conn)
    except Exception as e:
        if not args.out:
            _write_file(out, drafts)
        print(
            f"\nERROR: {_table_error(e)}\n"
            f"{len(drafts)} drafts ({passed} passed the gate) were saved to {out} instead. "
            "Nothing was written to inspections.narrative_summary.\n"
            f"When the table is reachable, load them with --apply-from {out}, then --promote '{version}'."
        )
        sys.exit(1)
    print(
        f"\nDone. {len(drafts)} drafted: {passed} passed the gate, {len(drafts) - passed} held. "
        f"Version {version}.\nDrafts: inspection_summary_drafts" + (f" and {out}" if args.out else "")
        + "\nNothing was written to inspections.narrative_summary. After review run:\n"
        f"  python3 scrapers/summarize_inspections.py --state {args.state.upper()} --promote '{version}'"
        + (" --refetch" if args.refetch else "")
    )


if __name__ == "__main__":
    main()
