"""Deterministic QA gate for one generated inspection summary.

check() is pure: no database, no network, no model. A summary that fails any
check is held for review and is never written to inspections.narrative_summary.

row keys:
    inspection_date        ISO string or date (the stored inspection date)
    inspection_type        stored type, or None
    state_code             two-letter code
    source_agency          stored agency, e.g. "CMS"
    total_deficiency_count stored count of cited deficiencies
    deficiency_codes       list of stored deficiency codes
    source_text            the text the summary was written from
    facility_name          optional; its words are not names and its own
                           wording is not a banned word ("Best Choice")
    inspector_narratives   optional; one entry per deficiency row
    narrative              optional; the report text alone, when source_text
                           also carries the deficiency rows' text
    written_by             optional; "template" for code-written summaries,
                           anything else is treated as model text

observation_problems() is the stricter check on the model's own sentences:
code states the date, visit type, counts, and fines, so the model text may
state none of them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from _summary_guard import reject_false_clean_visit

MIN_CHARS = 40
MAX_CHARS = 1200


@dataclass(frozen=True)
class GateResult:
    passed: bool
    reasons: list[str] = field(default_factory=list)

    @property
    def codes(self) -> list[str]:
        return [reason.split(":", 1)[0] for reason in self.reasons]


def _flat(text: str | None) -> str:
    return " ".join((text or "").split())


def _bounded(phrase: str) -> str:
    """Whole-word match that also refuses a hyphen neighbour ("unsafe", "food-grade")."""
    return r"(?<![\w-])" + phrase + r"(?![\w-])"


# --- DATE -------------------------------------------------------------------

_MONTHS = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
    "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9, "october": 10,
    "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
}
_MONTH = r"(?:" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")"
_DATE_PATTERNS = (
    ("mdy", re.compile(rf"\b({_MONTH})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I)),
    ("dmy", re.compile(rf"\b(\d{{1,2}})\s+({_MONTH})\.?,?\s+(\d{{4}})\b", re.I)),
    ("numeric", re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b")),
    ("iso", re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")),
    ("my", re.compile(rf"\b({_MONTH})\.?,?\s+(\d{{4}})\b", re.I)),
)


def _as_date(value: object) -> date | None:
    if isinstance(value, date):
        return value
    text = str(value or "").strip()[:10]
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _stated_dates(summary: str) -> list[tuple[str, date | tuple[int, int] | None]]:
    """(text as written, parsed value). Month-year mentions parse to (year, month)."""
    found: list[tuple[str, date | tuple[int, int] | None]] = []
    taken: list[tuple[int, int]] = []
    for kind, pattern in _DATE_PATTERNS:
        for match in pattern.finditer(summary):
            if any(start <= match.start() < end for start, end in taken):
                continue
            taken.append(match.span())
            groups = match.groups()
            value: date | tuple[int, int] | None
            try:
                if kind == "mdy":
                    value = date(int(groups[2]), _MONTHS[groups[0].lower()], int(groups[1]))
                elif kind == "dmy":
                    value = date(int(groups[2]), _MONTHS[groups[1].lower()], int(groups[0]))
                elif kind == "numeric":
                    year = int(groups[2])
                    value = date(year + 2000 if year < 100 else year, int(groups[0]), int(groups[1]))
                elif kind == "iso":
                    value = date(int(groups[0]), int(groups[1]), int(groups[2]))
                else:
                    value = (int(groups[1]), _MONTHS[groups[0].lower()])
            except ValueError:
                value = None
            found.append((match.group(0), value))
    return found


def _date_reasons(summary: str, row: dict) -> list[str]:
    inspected = _as_date(row.get("inspection_date"))
    source = _flat(row.get("source_text")).lower()
    reasons: list[str] = []
    for written, value in _stated_dates(summary):
        if inspected is not None:
            if isinstance(value, date) and value == inspected:
                continue
            if isinstance(value, tuple) and value == (inspected.year, inspected.month):
                continue
        if _flat(written).lower() in source:
            continue
        reasons.append(f"DATE: {written!r} is not the inspection date and is not in the source")
    return reasons


# --- TYPE -------------------------------------------------------------------

# Summary word -> stem that must appear in inspection_type or the source text.
VISIT_TYPE_WORDS = {
    r"routine(?:ly)?": r"routin",
    r"annual(?:ly)?": r"annual",
    r"complaints?": r"complain",
    r"follow[- ]?ups?": r"follow[- ]?up",
    r"investigations?": r"investigat",
    r"licensing": r"licens",
    r"renewals?": r"renew",
}


def _type_reasons(summary: str, row: dict) -> list[str]:
    evidence = f"{row.get('inspection_type') or ''}\n{row.get('source_text') or ''}"
    reasons: list[str] = []
    for word, stem in VISIT_TYPE_WORDS.items():
        hit = re.search(_bounded(word), summary, re.I)
        if hit and not re.search(stem, evidence, re.I):
            reasons.append(f"TYPE: {hit.group(0)!r} is not in the inspection type or the source")
    return reasons


# --- COUNT ------------------------------------------------------------------

_NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
}
_COUNT_NOUN = r"(?:citations?|deficienc(?:y|ies)|violations?|correction\s+orders?)"
_COUNT_RE = re.compile(
    r"(?<![\w$.,-])((?!(?:19|20)\d{2}\b)\d+|" + "|".join(_NUMBER_WORDS) + r")\s+"
    r"((?:[A-Za-z][\w-]*\s+){0,2}?)" + _COUNT_NOUN + r"\b",
    re.I,
)
# A word between the number and the noun that makes it a part of the total
# ("2 Type B citations", "one of the violations"). A part is not compared.
_PARTIAL_WORDS = frozenset({
    "type", "class", "level", "tier", "of", "other", "additional", "more", "prior",
    "previous", "repeat", "uncorrected", "federal", "state", "health", "life", "safety",
})

_CODE_PATTERNS = (
    ("ftag", re.compile(r"\bF-?\s?(\d{3,4})\b")),
    ("dash", re.compile(r"\b(?:WAC\s+|OAR\s+)?(R?\d{3}-\d{2,3}[A-Z]?-\d{2,5}(?:\(\d+\))*)", re.I)),
    ("ca", re.compile(r"\b(\d{5}(?:\.\d+)?(?:\([a-z0-9]+\))+)", re.I)),
    ("section", re.compile(r"\b(?:Section|§)\s*(\d{3,6}(?:\.\d+)*)", re.I)),
    ("tag", re.compile(r"\btag\s+#?\s*([A-Z]?\d{3,5})\b", re.I)),
)


def _norm_code(code: str) -> str:
    text = re.sub(r"\s+", "", str(code or "")).upper()
    ftag = re.fullmatch(r"F-?(\d{3,4})", text)
    if ftag:
        return "F" + str(int(ftag.group(1)))
    return text.lstrip("0") or text


def _code_in_source(kind: str, written: str, value: str, source: str) -> bool:
    if kind == "ftag":
        return re.search(rf"(?<!\d)F?-?\s?0*{int(value)}(?!\d)", source, re.I) is not None
    return _flat(value).lower() in source.lower() or _flat(written).lower() in source.lower()


def _count_reasons(summary: str, row: dict) -> list[str]:
    reasons: list[str] = []
    total = int(row.get("total_deficiency_count") or 0)
    for match in _COUNT_RE.finditer(summary):
        between = {word.lower() for word in match.group(2).split()}
        if between & _PARTIAL_WORDS:
            continue
        raw = match.group(1).lower()
        stated = int(raw) if raw.isdigit() else _NUMBER_WORDS[raw]
        if stated != total:
            reasons.append(f"COUNT: {match.group(0)!r} but {total} on record")
    stored = {_norm_code(code) for code in row.get("deficiency_codes") or [] if code}
    source = row.get("source_text") or ""
    seen: set[str] = set()
    for kind, pattern in _CODE_PATTERNS:
        for match in pattern.finditer(summary):
            value = match.group(1)
            key = ("F" + str(int(value))) if kind == "ftag" else _norm_code(value)
            if key in seen:
                continue
            seen.add(key)
            if key in stored or _code_in_source(kind, match.group(0), value, source):
                continue
            reasons.append(f"COUNT: code {match.group(0).strip()!r} is not on record or in the source")
    return reasons


# --- BANNED -----------------------------------------------------------------

BANNED_PHRASES = (
    "does not offer memory care",
    "best",
    "top-rated",
    "top rated",
    "verified",
    "clean inspection",
    "clean record",
    "concerning",
    "alarming",
    "excellent",
    "safe",
    "no problems",
    "passed",
    "percentiles?",
    "rank(?:s|ed|ing)?",
    "grade[sd]?",
    "star rating",
    r"\d+-star",
)
# Texas and Oregon files do not prove a zero count.
BANNED_ZERO_CITATION_STATES = frozenset({"TX", "OR"})
_ZERO_CITATIONS = r"(?:0|zero|no)\s+citations?"
_QUOTED = re.compile(r"\"([^\"]+)\"|\u201c([^\u201d]+)\u201d")


def _without(text: str, phrase: str | None) -> str:
    if not phrase or not phrase.strip():
        return text
    return re.sub(re.escape(phrase.strip()), " ", text, flags=re.I)


def _unquote_source(summary: str, source: str) -> str:
    """Drop quoted spans that the source states word for word."""
    flat_source = _flat(source).lower()

    def _drop(match: re.Match[str]) -> str:
        inner = match.group(1) or match.group(2) or ""
        return " " if _flat(inner).lower() in flat_source else match.group(0)

    return _QUOTED.sub(_drop, summary)


def _banned_reasons(summary: str, row: dict) -> list[str]:
    text = _unquote_source(summary, row.get("source_text") or "")
    text = _without(text, row.get("facility_name"))
    phrases = list(BANNED_PHRASES)
    if (row.get("state_code") or "").upper() in BANNED_ZERO_CITATION_STATES:
        phrases.append(_ZERO_CITATIONS)
    reasons: list[str] = []
    for phrase in phrases:
        hit = re.search(_bounded(phrase), text, re.I)
        if hit:
            reasons.append(f"BANNED: {hit.group(0)!r}")
    return reasons


# --- AGENCY -----------------------------------------------------------------

_STATE_ATTRIBUTION = re.compile(
    r"\bDSHS\b|Department of Social and Health Services|Residential Care Services"
    r"|\bstate\s+(?:licensing|licensure|inspectors?|surveyors?|agency|regulators?|rules?"
    r"|regulations?|requirements?|inspection|report)\b"
    r"|Community Care Licensing|\bCDSS\b|Department of Social Services|\bHHSC\b|\bLTCR\b"
    r"|Health and Human Services Commission|\bMDH\b|Minnesota Department of Health"
    r"|\bDLBC\b|\bIDPH\b|\bCDPHE\b|Oregon (?:DHS|Department of Human Services)|\bADHS\b",
    re.I,
)
_CODE_LINE = re.compile(
    r"^\s*(?:tag\s+)?(?:F-?\s?\d{3,4}|\d{3,5}|(?:WAC\s+)?\d{3}-\d{2,3}[A-Z]?-\d{2,5})"
    r"\s*[:.\-\u2013]?\s+\S",
    re.I,
)
# Finding verbs; the second line is #278's _FINDING_ACT.
_OBSERVATION = re.compile(
    r"\bfailed to\b|\bdid not\b|\bwas not\b|\bwere not\b|\bobserv|\binterview|\brecord review"
    r"|\bbased on\b|\bevidenced by\b|\bstaff (?:said|stated|reported)\b"
    r"|\bit was determined\b|\bwere found\b|\bwas found\b",
    re.I,
)


def _is_cms(row: dict) -> bool:
    return (row.get("source_agency") or "").strip().upper().startswith("CMS")


def rule_text_only(row: dict) -> bool:
    """Every source paragraph is a code and a rule sentence, and no row has inspector words."""
    if any(_flat(text) for text in row.get("inspector_narratives") or []):
        return False
    lines = [line for line in (row.get("narrative") or row.get("source_text") or "").splitlines() if line.strip()]
    if not lines:
        return False
    return all(_CODE_LINE.match(line) and not _OBSERVATION.search(line) for line in lines)


def _agency_reasons(summary: str, row: dict) -> list[str]:
    if not _is_cms(row):
        return []
    reasons: list[str] = []
    hit = _STATE_ATTRIBUTION.search(_without(summary, row.get("facility_name")))
    if hit:
        reasons.append(f"AGENCY: CMS record attributed to {hit.group(0)!r}")
    if row.get("written_by") != "template" and rule_text_only(row):
        reasons.append("rule_text_only: the CMS source is rule statements with no inspector narrative")
    return reasons


# --- NAMES ------------------------------------------------------------------

_STATES = (
    "Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia "
    "Hawaii Idaho Illinois Indiana Iowa Kansas Kentucky Louisiana Maine Maryland Massachusetts "
    "Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada New Hampshire Jersey Mexico "
    "York North Carolina Dakota Ohio Oklahoma Oregon Pennsylvania Rhode Island South Tennessee "
    "Texas Utah Vermont Virginia Washington West Wisconsin Wyoming District Columbia"
)
_WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday"
_AGENCY_WORDS = (
    "Department Departments Health Human Services Social Senior Public Commission Division "
    "Licensing Licensure Background Checks Residential Care Community Office Ombudsman Long-Term "
    "Long Term Program Analyst Specialized Dementia Memory Assisted Living Adult Family Home Homes "
    "Center Centers Medicare Medicaid Federal State Survey Agency Services Regulatory Quality "
    "Administrative Code Regulations Title Section Type Class Level Fire Marshal Life Safety "
    "Environment Facility Facilities Nursing Board Bureau Unit Alzheimer Alzheimer's Special"
)
# Capitalised words that start a sentence or name a role, not a person.
_COMMON_WORDS = (
    "The A An It Its This That These Those There On In At During After Before Following When "
    "While Since Also And But Or Both Each Every All Some Any No None Not One Two Three Four Five "
    "Six Seven Eight Nine Ten Inspectors Inspector Surveyors Surveyor Staff Residents Resident "
    "Licensee Administrator Manager Caregiver Caregivers Nurse Nurses Records Record Fines Fine "
    "Maltreatment Complaint Complaints Investigation Annual Routine Follow-Up Plan Correction "
    "Deficiency Deficiencies Citation Citations Violation Violations Order Orders Finding Findings "
    "Inspection Inspections Visit Visits Report Reports Requirement Requirements Rule Rules "
    "Substantiated Unsubstantiated Inconclusive Unfounded Registered Licensed Practical Certified "
    "Medication Medications Water Food Kitchen Dining"
)
NAME_ALLOWED_WORDS = frozenset(
    word.lower()
    for word in " ".join(
        (_STATES, _WEEKDAYS, _AGENCY_WORDS, _COMMON_WORDS, " ".join(m.title() for m in _MONTHS))
    ).split()
)
_TITLE_WORD = r"[A-Z][a-z]+(?:['\u2019-][A-Za-z]+)*"
_NAME_PAIR = re.compile(rf"(?=\b({_TITLE_WORD})[ \t]+({_TITLE_WORD})\b)")


def _heading_words(source: str) -> set[str]:
    words: set[str] = set()
    for line in source.splitlines():
        if _CODE_LINE.match(line):
            words.update(word.lower() for word in re.findall(_TITLE_WORD, line))
    return words


# From #278 check_inspector_name: a one-word surname after the inspector's title.
_INSPECTOR_TITLE_NAME = re.compile(
    r"(?:Licensing Program Analyst \(LPA\)|LPA|Evaluator|Investigator|Surveyor|Inspector)\s+([A-Z][a-z]+)"
)


def _name_reasons(summary: str, row: dict) -> list[str]:
    facility = row.get("facility_name") or ""
    allowed = set(NAME_ALLOWED_WORDS)
    allowed.update(word.lower() for word in re.findall(r"[A-Za-z'\u2019-]+", facility))
    allowed.update(_heading_words(row.get("source_text") or ""))
    for match in _NAME_PAIR.finditer(summary):
        first, second = match.group(1), match.group(2)
        if first.lower() not in allowed and second.lower() not in allowed:
            return [f"NAMES: {first} {second!s}"]
    for match in _INSPECTOR_TITLE_NAME.finditer(row.get("source_text") or ""):
        name = match.group(1)
        if (
            len(name) > 3
            and name.lower() not in allowed
            and re.search(rf"\b{name}\b", summary)
        ):
            return [f"NAMES: inspector name {name}"]
    return []


# --- model text only ------------------------------------------------------------

# From #278 _NORMATIVE: a rule restated, not an observation.
_RULE_WORDING = re.compile(
    r"\bis required to\b|\bmust\b|\bshall\b|\bneeds to\b|\bshould\b|\bhas to ensure\b", re.I
)
_FINE_WORDING = re.compile(r"\$\s?\d|\bfines?\b|\bfined\b|\bpenalt(?:y|ies)\b|\bassessed\b", re.I)
_YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
_MARKDOWN = re.compile(r"(?m)^\s*(#|[-*\u2022]\s)|\*\*")


def observation_problems(text: str) -> list[str]:
    """Facts the model was told not to state. Any hit holds the summary."""
    reasons: list[str] = []
    dates = [written for written, _ in _stated_dates(text)] + _YEAR.findall(text)
    if dates:
        reasons.append(f"MODEL_DATE: {dates[0]!r}")
    count = _COUNT_RE.search(text)
    if count:
        reasons.append(f"MODEL_COUNT: {count.group(0)!r}")
    for word in VISIT_TYPE_WORDS:
        hit = re.search(_bounded(word), text, re.I)
        if hit:
            reasons.append(f"MODEL_TYPE: {hit.group(0)!r}")
            break
    fine = _FINE_WORDING.search(text)
    if fine:
        reasons.append(f"MODEL_FINE: {fine.group(0)!r}")
    rule = _RULE_WORDING.search(text)
    if rule:
        reasons.append(f"MODEL_RULE_WORDING: {rule.group(0)!r}")
    if _MARKDOWN.search(text):
        reasons.append("MODEL_MARKDOWN")
    return reasons


# --- entry point --------------------------------------------------------------


def check(summary: str, row: dict) -> GateResult:
    text = summary or ""
    if not text.strip():
        return GateResult(False, ["EMPTY: no summary text"])
    reasons: list[str] = []
    length = len(text.strip())
    if length < MIN_CHARS or length > MAX_CHARS:
        reasons.append(f"LENGTH: {length} characters (allowed {MIN_CHARS}-{MAX_CHARS})")
    reasons += _date_reasons(text, row)
    reasons += _type_reasons(text, row)
    reasons += _count_reasons(text, row)
    reasons += _banned_reasons(text, row)
    if reject_false_clean_visit(
        text,
        deficiency_count=int(row.get("total_deficiency_count") or 0),
        source_text=row.get("source_text"),
    ):
        reasons.append("CLEAN_CLAIM: says the visit was clean but the record or source cites a rule")
    reasons += _agency_reasons(text, row)
    reasons += _name_reasons(text, row)
    return GateResult(not reasons, reasons)
