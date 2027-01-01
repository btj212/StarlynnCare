"""Pure parsing for the Illinois IDPH FOIA visit workbook.

Column "Name" is the visit id for that row. It is not the facility's license
number. Two rows can name the same building and the same day. They stay two
visits. A facility is matched later by its physical name, and only to a
building already in the directory.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

REASON_MISSING_VISIT = "missing_visit_id"
REASON_MISSING_NAME = "missing_facility_name"
REASON_UNDATED = "undated"
REASON_UNMATCHED = "unmatched_facility"
REASON_AMBIGUOUS = "ambiguous_facility_name"

_TYPE_PRIORITY: dict[str, int] = {
    "FRI": 1,
    "desk_audit": 2,
    "initial": 3,
    "follow-up": 4,
    "focused": 5,
    "special": 6,
    "COI": 7,
}

_TYPE_MAP: dict[str, tuple[str, bool]] = {
    "COI": ("complaint", True),
    "FRI": ("facility_reported_incident", False),
    "L/IN": ("initial", False),
    "L/P1": ("initial", False),
    "L/SP": ("special", False),
    "L/desk": ("desk_audit", False),
    "FIC": ("focused", False),
    "C/F1": ("follow-up", False),
    "M/F1": ("follow-up", False),
    "24HR": ("complaint", True),
    "30D": ("complaint", True),
    "7D": ("complaint", True),
}

_SUBTYPE_KEY_RE = re.compile(
    r"(?:24HR|30D|7D)?\s*(COI|FRI|L/IN|L/P1|L/SP|L/desk|FIC|C/F1|M/F1)",
    re.IGNORECASE,
)

_FINE_RE = re.compile(r"^[\$,\s]*(?P<num>\d[\d,]*)(?P<k>[kK])?$")
# Citations are read rule by rule (MEMORY.md 2026-12-15). A line that names no
# rule section, such as a complaint number, "COI", or "SEE EMAIL", is not a
# citation. One citation per distinct section per visit: IDPH cites a rule once
# on the statement of deficiencies even when several complaints found it.
#
# Section forms seen in the FOIA cells:
#   295.4010 a) 1)      296.6000        .4010a)d)       .40604)6)  (= 4060 4)6))
#   .600013)  (= 6000 13))              5000 T2 Meds    TI:6010a)2).
#   4060 V              6000-2          4010-4060-6000-6010-2   (tier last)
#   2050 4010 5000 7000 2000, 4010, 7000   3000, type 3   4010gv-   295.400
# Without the "295." prefix a section must end in 0, which keeps a six-digit
# complaint number such as .201433 from reading as a rule. With the prefix any
# three or four digits count (295.9005 and 295.400 are real sections).
_SECTION_RE = re.compile(
    r"(?:(?P<part>29[56])\s*\.\s*(?P<sec1>[1-9]\d{2,3})"
    r"|(?<![\d$])\.\s*(?P<sec2>[1-9]\d{2}0)(?P<run2>\d*)"
    r"|(?<![\d$])\.\s*(?P<sec4>[1-9]00)(?=[a-z]\))"
    r"|(?<![\w.$,/-])(?P<sec3>[1-9]\d{2}0)(?![\d./]))",
    re.IGNORECASE,
)
_TIER = r"T\s?[123]|TI|GV|Type\s*#?\s*(?:[123]|One|Two|Three)"
# The same levels as IDPH also types them next to a rule: "T1V", "T1REPEAT",
# "T1_$2000", "6000T-2", "Ty2", "Typ1", "General Violation", "General, $500".
_LEVEL = (
    r"T\s?-?\s?[123](?=V\b|REPEAT|_|\b)|TI\b|GV\b"
    r"|Ty(?:pe?)?\s*#?\s*(?:[123]|One|Two|Three)\b|General\b(?:\s+Violations?\b)?"
)
_LEVEL_RE = re.compile(rf"(?<![A-Za-z])({_LEVEL})", re.IGNORECASE)
# ".4010-2", ".8000-.9005-3", "295.4010-2 and 295.6000-3": the digit after the
# rule is its type, as in the undotted lists that _DASH_LIST_RE reads.
_DASH_TYPE_RE = re.compile(r"^[\s.\d-]*-\s*([123])(?=\s*(?:$|,|and\b))", re.IGNORECASE)
# A bare section number counts on a line that marks it as a violation,
# including a level glued to the number ("4010gv", "6000T-2").
_VIOLATION_MARK_RE = re.compile(
    rf"\b(V|Violations?)\b|(?<![A-Za-z])(?:{_LEVEL})",
    re.IGNORECASE,
)
_SEVERITY_BEFORE_RE = re.compile(
    rf"(?<![A-Za-z])({_LEVEL})(?:\s+violations?)?[\s:,-]*$",
    re.IGNORECASE,
)
_CHANGED_TO_RE = re.compile(
    rf"(?:changed|change)\s+(?:to\s+)?({_TIER})\b",
    re.IGNORECASE,
)
# A level on a line of its own covers the rules listed under it, until another
# level, a line with no rule, or a technical infraction: "Type 1 Violations:",
# "VIOLATION Type 2", "General", "All T2", "General Violations cited at:".
_HEADING_RE = re.compile(
    rf"^(?:(?:COI|FRI|All|Violations?)\s+)?({_LEVEL})(?:\s+Violations?)?(?:\s+cited\s+at)?"
    r"\s*:?\s*(?:-\s*\$[\d,.]+)?\s*$",
    re.IGNORECASE,
)
# The first rule can share the heading's line: "Type One:  295.2000 $1000.00".
_HEADING_WITH_RULE_RE = re.compile(
    r"^((?:Type\s*#?\s*(?:[123]|One|Two|Three)|General)\b)(?:\s+Violations?)?\s*:",
    re.IGNORECASE,
)
# A mistyped rule ("Section 294.4010") is not counted, but it does not end the
# heading above it.
_RULE_LIKE_RE = re.compile(r"\b\d{3}\s*\.\s*\d{3,4}\b")
# Notes that leave the level open: "295.9040 $1000.00 - SOD Removed" takes no
# level from its heading, and "General $5000.00 - CA review Ty1" gets none.
_SOD_REMOVED_RE = re.compile(r"\bSOD\s+removed\b", re.IGNORECASE)
_GENERAL_THEN_CHANGED_RE = re.compile(
    r"\bGeneral\b.*\bCA\b.*\b(?:Ty\w*\s*[123]|Violation)\b", re.IGNORECASE
)
# A line that is only section numbers: "6000-2", "4010-4060-6000-6010-2",
# "3000-6010", "2050 4010 5000 7000", "2000, 4010, 7000".
_DASH_LIST_RE = re.compile(
    r"^\s*(?P<secs>[1-9]\d{2}0(?:\s*[-,\s]\s*[1-9]\d{2}0)*)\s*(?:-\s*(?P<tier>[123]))?\s*$"
)
_FINE_ANY_RE = re.compile(r"\$\s*(\d[\d,]*(?:\.\d{2})?)\s*([kK])?")
_FINE_K_RE = re.compile(r"\b(\d+)\s*[kK]\s+fine\b")
_SEVERITY_MAP: dict[str, tuple[int, str]] = {
    "T1": (3, "Type 1"),
    "T2": (2, "Type 2"),
    "T3": (1, "Type 3"),
    "GV": (1, "General Violation"),
}
_NO_VIOLATION_PATTERNS = re.compile(
    r"\bno\s+v\w*ations?\b|\bnone\b|\bnot\s+investigated\b"
    r"|\bno\s+(?:def\w*|tags?|findings?|citations?|investigation)\b|\bnot\s+cited\b|\bnotags\b"
    r"|\bunsub\w*|\bNV\b|\bwithout\s+violations?\b"
    r"|\bwrong\s+(?:facility|establishment)\b"
    r"|\bnot\s+AL\b|\bnever\s+received\s+AL\b",
    re.IGNORECASE,
)
# A citation the state withdrew. "CA removed" or "CA deleted" is the fine
# (conditional assessment) being dropped, not the violation, so it stays.
_REMOVED_SOD_RE = re.compile(
    r"(?<!CA )\bremoved\s+(?:per|through|by)\b|\*\*\s*removed\b",
    re.IGNORECASE,
)
# "Technical Infraction 295.1040 cited for violation of 295.2000a) and
# 295.4060": one citation (295.1040); the other sections are its context.
_TECHNICAL_INFRACTION_RE = re.compile(r"technical\s+infraction", re.IGNORECASE)


def normalize_facility_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def visit_id_from_cell(value: Any) -> str | None:
    """The workbook's Name cell. Eight digits, zero padded. Not a license."""
    if value is None:
        return None
    digits = re.sub(r"\D", "", str(value).strip())
    if not digits:
        return None
    return digits.zfill(8)


def parse_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _severity_key(token: str) -> str | None:
    t = re.sub(r"[\s#-]+", "", token or "").upper()
    if t == "TI":
        return "T1"
    if t == "GV" or t.startswith("GENERAL"):
        return "GV"
    t = re.sub(r"^TY(?:PE?)?", "T", t)
    if t in {"T1", "TONE"}:
        return "T1"
    if t in {"T2", "TTWO"}:
        return "T2"
    if t in {"T3", "TTHREE"}:
        return "T3"
    return None


def _parse_fine(raw: str) -> float | None:
    if not raw:
        return None
    match = _FINE_RE.match(raw.strip())
    if not match:
        return None
    amount = float(match.group("num").replace(",", ""))
    if match.group("k"):
        amount *= 1000
    return amount


def _split_citation_lines(raw: str) -> list[str]:
    if not raw:
        return []
    text = str(raw).replace("_x000D_", "\n").replace("\r", "\n")
    return [line.strip() for line in text.splitlines() if line.strip()]


def _sections_in_line(line: str) -> list[tuple[str, int, int]]:
    """(code, start, end) for each rule section the line names, in order."""
    found: list[tuple[str, int, int]] = []
    dash = _DASH_LIST_RE.match(line)
    if dash:
        for sec in re.finditer(r"[1-9]\d{2}0", dash.group("secs")):
            found.append((f"295.{sec.group(0)}", sec.start(), sec.end()))
        return found
    line_has_severity = bool(_VIOLATION_MARK_RE.search(line))
    for match in _SECTION_RE.finditer(line):
        if match.group("sec1"):
            code = f"{match.group('part')}.{match.group('sec1')}"
        elif match.group("sec2"):
            run = match.group("run2") or ""
            digits = match.group("sec2") + run
            # A bare six-digit run starting 19 or 20 is a complaint number.
            if len(digits) == 6 and digits[:2] in {"19", "20"} and not line[match.end():].lstrip().startswith(")"):
                continue
            code = f"295.{match.group('sec2')}"
        elif match.group("sec4"):
            code = f"295.{match.group('sec4')}"
        else:
            # A bare number only counts on a line that also gives a tier.
            if not line_has_severity:
                continue
            code = f"295.{match.group('sec3')}"
        found.append((code, match.start(), match.end()))
    return found


def _heading_level(line: str) -> str | None:
    match = _HEADING_RE.match(line) or _HEADING_WITH_RULE_RE.match(line)
    return _severity_key(match.group(1)) if match else None


def _citation_from_segment(
    code: str, before: str, after: str, line: str, heading: str | None = None
) -> dict[str, Any]:
    severity_token = None
    dash = _DASH_LIST_RE.match(line)
    if dash and dash.group("tier"):
        severity_token = f"T{dash.group('tier')}"
    changed = _CHANGED_TO_RE.search(after)
    if changed and severity_token is None:
        severity_token = _severity_key(changed.group(1))
    if severity_token is None:
        prior = _SEVERITY_BEFORE_RE.search(before)
        if prior:
            severity_token = _severity_key(prior.group(1))
    if severity_token is None:
        later = _DASH_TYPE_RE.match(after)
        if later:
            severity_token = f"T{later.group(1)}"
    if severity_token is None:
        later = _LEVEL_RE.search(after)
        if later:
            severity_token = _severity_key(later.group(1))
    if severity_token is None:
        tokens = {_severity_key(m.group(1)) for m in _LEVEL_RE.finditer(line)}
        tokens.discard(None)
        if len(tokens) == 1:
            severity_token = tokens.pop()
    if severity_token is None and not _SOD_REMOVED_RE.search(line):
        severity_token = heading
    if _GENERAL_THEN_CHANGED_RE.search(line):
        severity_token = None
    severity, severity_raw = _SEVERITY_MAP.get(severity_token or "", (None, None))
    fine = None
    fine_match = _FINE_ANY_RE.search(after) or _FINE_ANY_RE.search(before)
    if fine_match:
        fine = _parse_fine(fine_match.group(1).split(".")[0] + (fine_match.group(2) or ""))
    is_repeat = bool(re.search(r"\brepeat\b", before[-20:] + " " + after, re.IGNORECASE))
    return {
        "code": code,
        "state_severity_raw": severity_raw,
        "severity": severity,
        "is_repeat": is_repeat,
        "civil_money_penalty": fine,
        "status": "open",
        "raw_line": line,
    }


def parse_citations(raw: str, visit_id: str) -> list[dict[str, Any]]:
    """Citations on the visit: one per distinct rule section the cell names.

    A line that names no section is not a citation. A citation removed per the
    statement of deficiencies is left out. An empty list is a count of zero only
    when citation_count_from_tags also finds a no-violation line (see there).
    """
    del visit_id  # codes are the rule sections themselves
    parsed: list[dict[str, Any]] = []
    seen: set[str] = set()
    heading: str | None = None
    # True while every cited rule so far is one unbroken list under no heading.
    one_list = True
    for line in _split_citation_lines(raw):
        if _REMOVED_SOD_RE.search(line):
            continue
        sections = _sections_in_line(line)
        technical = bool(_TECHNICAL_INFRACTION_RE.search(line))
        if sections and technical:
            sections = sections[:1]
        level = _heading_level(line)
        if heading or technical or (parsed and not sections and not level):
            one_list = False
        if level or technical or not (sections or _RULE_LIKE_RE.search(line)):
            heading = level
        for index, (code, start, end) in enumerate(sections):
            prev_end = sections[index - 1][2] if index else 0
            next_start = sections[index + 1][1] if index + 1 < len(sections) else len(line)
            if code in seen:
                continue
            seen.add(code)
            parsed.append(
                _citation_from_segment(code, line[prev_end:start], line[end:next_start], line, heading)
            )
    # "4010-6000-6010 / gv": the cell's only level, right after its one list.
    if heading and one_list and parsed and not sections and all(c["severity"] is None for c in parsed):
        severity, severity_raw = _SEVERITY_MAP[heading]
        for citation in parsed:
            citation.update(severity=severity, state_severity_raw=severity_raw)
    return parsed


def citation_count_from_tags(raw: str, visit_id: str = "visit") -> int | None:
    """How many citations the FOIA cell records.

    A blank cell is unknown, not zero. A cell that names no rule section is
    zero only when it also says none or no violation; otherwise it is unknown,
    so a note like "SEE ATTACHED" never reads as a clean visit.
    """
    if not str(raw or "").strip():
        return None
    citations = parse_citations(raw, visit_id)
    if citations:
        return len(citations)
    if any(_NO_VIOLATION_PATTERNS.search(line) for line in _split_citation_lines(raw)):
        return 0
    return None


def _subtype_token(token: str) -> str | None:
    for key in _TYPE_MAP:
        if key.lower() in token.lower():
            return key
    match = _SUBTYPE_KEY_RE.search(token)
    return match.group(1).upper() if match else None


def parse_survey_subtype(raw: str) -> tuple[str, bool, str]:
    tokens = [token.strip() for token in raw.split(";") if token.strip()]
    if not tokens:
        return "inspection", False, "UNK"
    best_key: str | None = None
    best_priority = -1
    is_complaint = False
    for token in tokens:
        key = _subtype_token(token)
        if key is None:
            continue
        _inspection_type, complaint = _TYPE_MAP.get(key, ("inspection", False))
        is_complaint = is_complaint or complaint
        priority = _TYPE_PRIORITY.get(key, 0)
        if priority > best_priority:
            best_priority = priority
            best_key = key
    if best_key is None:
        return "inspection", is_complaint, "UNK"
    inspection_type, complaint = _TYPE_MAP.get(best_key, ("inspection", False))
    return inspection_type, is_complaint or complaint, best_key


def parse_visit_row(row: tuple[Any, ...], row_number: int) -> dict[str, Any]:
    facility_name = str(row[0]).strip() if row[0] is not None else ""
    visit_id = visit_id_from_cell(row[1] if len(row) > 1 else None)
    subtype = str(row[2]).strip() if len(row) > 2 and row[2] is not None else ""
    inspection_date = parse_date(row[3] if len(row) > 3 else None)
    tags = str(row[4]).strip() if len(row) > 4 and row[4] is not None else ""
    fine_cell = row[5] if len(row) > 5 else None
    reason = None
    if not visit_id:
        reason = REASON_MISSING_VISIT
    elif not facility_name:
        reason = REASON_MISSING_NAME
    elif inspection_date is None:
        reason = REASON_UNDATED
    inspection_type, is_complaint, _key = parse_survey_subtype(subtype)
    citations = parse_citations(tags, visit_id or f"row-{row_number}")
    fine_total = None
    if fine_cell is not None:
        try:
            fine_total = float(fine_cell)
        except (TypeError, ValueError):
            fine_total = None
    return {
        "source_key": f"row-{row_number}",
        "row_number": row_number,
        "facility_name": facility_name,
        "normalized_name": normalize_facility_name(facility_name) if facility_name else "",
        "source_event_id": visit_id,
        "license_number": None,
        "survey_subtype": subtype,
        "inspection_date": inspection_date,
        "inspection_type": inspection_type,
        "is_complaint": is_complaint,
        "citations": citations,
        "civil_penalty_total": fine_total,
        "disposition": "quarantined" if reason else "normalized",
        "reason": reason,
        "raw": {
            "facility_name": facility_name,
            "visit_id": visit_id,
            "survey_subtype": subtype,
            "survey_exit_date": inspection_date.isoformat() if inspection_date else None,
            "tags": tags,
            "fine_amount": fine_cell if isinstance(fine_cell, (int, float, str, type(None))) else str(fine_cell),
        },
    }


def pair_visits(
    visits: list[dict[str, Any]],
    stored: list[dict[str, Any]],
) -> tuple[list[tuple[str, str]], list[dict[str, Any]]]:
    """Attach at most one workbook visit to a stored row that has no event id.

    The stored row is one of the same-day visits, not a merged record. The
    lowest visit id keeps it so a second run makes the same choice. Every
    other visit is inserted on its own event id.
    """
    stored_ids = {row["source_event_id"] for row in stored if row.get("source_event_id")}
    pending = [visit for visit in visits if visit["source_event_id"] not in stored_ids]
    open_rows = [row for row in stored if not row.get("source_event_id")]
    claims: list[tuple[str, str]] = []
    claimed_visits: set[str] = set()
    used_rows: set[str] = set()

    for row in open_rows:
        matches = [
            visit for visit in pending
            if visit["inspection_date"] == row["inspection_date"]
            and visit["inspection_type"] == row["inspection_type"]
            and (
                not row.get("survey_subtype")
                or row["survey_subtype"] == visit["survey_subtype"]
            )
        ]
        if not matches:
            continue
        winner = min(matches, key=lambda visit: visit["source_event_id"])
        claims.append((row["id"], winner["source_event_id"]))
        claimed_visits.add(winner["source_event_id"])
        used_rows.add(row["id"])

    inserts = [
        visit for visit in pending
        if visit["source_event_id"] not in claimed_visits
    ]
    return claims, inserts
