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
    deficiency_rules       optional; (code, stored description) per deficiency row
    narrative              optional; the report text alone, when source_text
                           also carries the deficiency rows' text
    written_by             optional; "template" for code-written summaries,
                           anything else is treated as model text

California cited visits also run CA_REASSURANCE, NO_USABLE_CITATION_TEXT,
and NOT_ANCHORED_TO_CITATION. Those checks read inspector_narratives after
the Plan-of-Correction tail is stripped. UNGROUNDED_CAUSAL_CLAIM holds a
cause-and-effect phrase that the citation or source text does not state.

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
MIN_CITATION_CHARS = 20

# CDSS LIC 809-D stores the finding, then often a Plan of Correction tail.
# Strip from a labelled POC header onward. Never cut finding text itself.
_POC_TAIL_RE = re.compile(
    r"(?is)(?:"
    r"(?:^|[\r\n]+|(?<=[.!?])\s+)(?:POC\s+Due\s+Date|Plans?\s+of\s+Correction)\b"
    r"|"
    r"\b(?:POC\s+Due\s+Date|Plans?\s+of\s+Correction)\s*:"
    r").*"
)


@dataclass(frozen=True)
class GateResult:
    passed: bool
    reasons: list[str] = field(default_factory=list)

    @property
    def codes(self) -> list[str]:
        return [reason.split(":", 1)[0] for reason in self.reasons]


def _flat(text: str | None) -> str:
    return " ".join((text or "").split())


def strip_poc_tail(text: str | None) -> str:
    """Finding text only. Drop a labelled Plan-of-Correction tail; keep every finding word."""
    raw = text or ""
    stripped = _POC_TAIL_RE.sub("", raw).strip()
    return stripped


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
    ("md", re.compile(rf"\b({_MONTH})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", re.I)),
    ("dm", re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTH})\b", re.I)),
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
    """(text as written, parsed value). Month-year mentions parse to (year, month).
    A month and day with no year parse to None: the year is unknown."""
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
                elif kind == "my":
                    value = (int(groups[1]), _MONTHS[groups[0].lower()])
                else:
                    value = None
            except ValueError:
                value = None
            found.append((match.group(0), value))
    return found


def _date_reasons(summary: str, row: dict) -> list[str]:
    inspected = _as_date(row.get("inspection_date"))
    reasons: list[str] = []
    for written, value in _stated_dates(summary):
        if value is None:
            reasons.append(f"DATE: {written!r} has no year or is not a real date")
            continue
        if inspected is not None:
            if isinstance(value, date) and value == inspected:
                continue
            if isinstance(value, tuple) and value == (inspected.year, inspected.month):
                continue
        reasons.append(f"DATE: {written!r} is not the stored inspection date")
    return reasons


# --- TYPE -------------------------------------------------------------------

# Summary word -> stem that must appear in the stored inspection_type. With no
# type on record, every one of these is held.
VISIT_TYPE_WORDS = {
    r"routine(?:ly)?": r"routin",
    r"annual(?:ly)?": r"annual",
    r"complaints?": r"complain",
    r"follow[- ]?ups?": r"follow[- ]?up",
    r"investigations?": r"investigat",
    r"licensing": r"licens",
    r"renewals?": r"renew",
    r"re-?certifications?": r"certif",
    r"re-?visits?": r"re-?visit",
    r"re-?inspections?": r"re-?inspect",
    r"survey type": r"survey",
}
# Words that only name a visit type next to a visit noun: "a standard survey"
# is a type, "the standard of care" and "scheduled medications" are not.
_TYPE_ADJECTIVES = (
    "regular", "standard", "scheduled", "unscheduled", "periodic", "unannounced", "announced",
    "initial", "abbreviated", "focused", "comprehensive", "full", "health", "life safety",
)
for _adjective in _TYPE_ADJECTIVES:
    VISIT_TYPE_WORDS[
        _adjective.replace(" ", r"\s+") + r"\s+(?:visits?|inspections?|surveys?|reviews?|checks?)"
    ] = _adjective.replace(" ", r"\s+")


def _type_reasons(summary: str, row: dict) -> list[str]:
    stored = row.get("inspection_type") or ""
    reasons: list[str] = []
    for word, stem in VISIT_TYPE_WORDS.items():
        hit = re.search(_bounded(word), summary, re.I)
        if hit and not re.search(stem, stored, re.I):
            reasons.append(f"TYPE: {hit.group(0)!r} is not the inspection type on record")
    return reasons


# --- COUNT ------------------------------------------------------------------

_NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
}
_COUNT_NOUN = (
    r"(?:citations?|deficienc(?:y|ies)|violations?|correction\s+orders?"
    r"|problems?|issues?|findings?|concerns?)"
)
_COUNT_RE = re.compile(
    r"(?<![\w$.,-])((?!(?:19|20)\d{2}\b)\d+|" + "|".join(_NUMBER_WORDS) + r")\s+"
    r"((?:[A-Za-z][\w-]*\s+){0,2}?)" + _COUNT_NOUN + r"\b",
    re.I,
)
# Quantity words and the stored counts they agree with (low, high; None = no limit).
_QUANTITY_WORDS = {
    "a single": (1, 1), "single": (1, 1), "a lone": (1, 1), "a couple of": (2, 2),
    "a couple": (2, 2), "a pair of": (2, 2), "a few": (2, 4), "several": (3, None),
    "multiple": (2, None), "many": (4, None), "numerous": (4, None),
}
_QUANTITY_RE = re.compile(
    r"(?<![\w-])(" + "|".join(sorted(_QUANTITY_WORDS, key=len, reverse=True)) + r")\s+"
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
    for match in _QUANTITY_RE.finditer(summary):
        if {word.lower() for word in match.group(2).split()} & _PARTIAL_WORDS:
            continue
        low, high = _QUANTITY_WORDS[" ".join(match.group(1).lower().split())]
        if total < low or (high is not None and total > high):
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
    "passed",
    "percentiles?",
    "rank(?:s|ed|ing)?",
    "grade[sd]?",
    "rated",
    "ratings?",
    "star rating",
    r"top\s+(?:\d+(?:\.\d+)?\s*%|\d+|ten|five|three|twenty|fifty|hundred)",
    r"(?:\d+(?:\.\d+)?|one|two|three|four|five)[- ]?stars?",
    r"(?:one|some) of the (?:highest|lowest|worst|best|most|least|fewest)",
    r"among the (?:highest|lowest|worst|best|most|least|fewest)",
    r"(?:above|below|better than|worse than) (?:the )?average",
    r"(?:more|fewer|less|better|worse) than (?:most|many|other|others|average|typical)",
    r"(?:compared (?:to|with)|relative to) (?:other|most|similar)",
    r"(?:highest|lowest|worst|best) in the (?:state|county|city|area|region|nation|country)",
)
# Severity is a judgment. The summarizer does not read the stored scope and
# severity, so no summary may state one.
SEVERITY_WORDS = (
    r"serious(?:ly)?", r"severe(?:ly)?", "minor", r"egregious(?:ly)?", "major", "trivial",
    r"grave(?:ly)?",
)
# Missing data must never read as reassurance. A summary is written only for a
# record with a report, and a state file with nothing published (Texas, Oregon)
# proves nothing, so none of these is ever a fact we can state.
_CITED = r"(?:cited |reported |recorded |published |documented )?"
_FINDING_NOUN = (
    r"(?:issues?|problems?|concerns?|findings?|deficienc(?:y|ies)|violations?|citations?"
    r"|correction orders?)"
)
REASSURANCE_PHRASES = (
    rf"(?:no|zero|0)\s+(?:major |significant |serious |real |other |new )?{_CITED}{_FINDING_NOUN}",
    r"nothing (?:was |were )?(?:found|cited|wrong|noted|reported|of concern|to report|concerning)",
    r"(?:found|identified|noted|cited|reported) nothing",
    r"none (?:were |was )?(?:found|cited|reported|noted|on record|on file)",
    rf"without (?:any )?{_FINDING_NOUN}",
    rf"free (?:of|from) (?:any )?{_FINDING_NOUN}",
    rf"no (?:record|history) of (?:any )?{_FINDING_NOUN}",
    r"(?:has|have|was|were) (?:not|never) been cited",
    r"(?:fully compliant|in full compliance|in good standing|all clear|spotless|flawless)",
)
_QUOTED = re.compile(r"\"([^\"]+)\"|\u201c([^\u201d]+)\u201d")


def _without(text: str, phrase: str | None) -> str:
    if not phrase or not phrase.strip():
        return text
    return re.sub(re.escape(phrase.strip()), " ", text, flags=re.I)


def _without_rule_quotes(summary: str, row: dict) -> str:
    """The template's quoted rule titles, removed for the date, type, count, and agency checks.

    Only code-written text gets this, and only for a quote that is exactly the
    stored description of one of the row's cited tags. A quote in model text,
    or any other quote, is checked like the rest of the summary.
    """
    if row.get("written_by") != "template":
        return summary
    rules = {_flat(description) for _, description in row.get("deficiency_rules") or [] if _flat(description)}

    def _drop(match: re.Match[str]) -> str:
        inner = match.group(1) or match.group(2) or ""
        return " " if _flat(inner) in rules else match.group(0)

    return _QUOTED.sub(_drop, summary)


def _banned_reasons(summary: str, row: dict) -> list[str]:
    text = _without(summary, row.get("facility_name"))
    reasons: list[str] = []
    for phrase in BANNED_PHRASES:
        hit = re.search(_bounded(phrase), text, re.I)
        if hit:
            reasons.append(f"BANNED: {hit.group(0)!r}")
    for phrase in REASSURANCE_PHRASES:
        hit = re.search(_bounded(phrase), text, re.I)
        if hit:
            reasons.append(f"REASSURANCE: {hit.group(0)!r}")
    for word in SEVERITY_WORDS:
        hit = re.search(_bounded(word), text, re.I)
        if hit:
            reasons.append(f"SEVERITY: {hit.group(0)!r} is not stated by the record")
    return reasons


# --- AGENCY -----------------------------------------------------------------

_STATE_ATTRIBUTION = re.compile(
    r"\bDSHS\b|Department of Social and Health Services|Residential Care Services"
    r"|\bstate\s+(?:licensing|licensure|inspectors?|surveyors?|agency|regulators?|rules?"
    r"|regulations?|requirements?|inspection|report|officials?|staff|team|reviewers?|surveys?)\b"
    r"|\b(?:the|a)\s+state\b|\bstate-(?:level|run|issued)\b"
    r"|Community Care Licensing|\bCDSS\b|Department of Social Services|\bHHSC\b|\bLTCR\b"
    r"|Health and Human Services Commission|\bMDH\b|Minnesota Department of Health"
    r"|\bDLBC\b|\bIDPH\b|\bCDPHE\b|Oregon (?:DHS|Department of Human Services)|\bADHS\b"
    r"|\bALTSA\b|Aging and Long-Term Support Administration|\bDOH\b|\bCDPH\b|\bDPH\b|\bAHCA\b"
    r"|\bstate (?:department|board|office|division|bureau)\b"
    r"|(?<!U\.S\. )(?<!US )(?<!Federal )(?<!federal )Department of (?:Public )?Health\b(?! and Human Services)"
    r"|Department of (?:Aging|Human Services|Licensing)",
    re.I,
)
_RULE_PARAGRAPH = re.compile(r"^\s*F?-?\s?(\d{1,4})\s*:\s*(\S.*)$", re.S | re.I)


def _is_cms(row: dict) -> bool:
    return (row.get("source_agency") or "").strip().upper().startswith("CMS")


def rule_text_only(row: dict) -> bool:
    """A CMS record whose text is nothing but the stored rule descriptions of its F-tags.

    Decided by structure, never by wording: CMS rule sentences use finding verbs
    ("Observe each nurse aide's job performance", "based on payroll"). Each
    paragraph must be a stored code, a colon, and that code's stored description
    (a cut-off last paragraph may be a prefix of it), and no deficiency row may
    carry inspector text. Other agencies' descriptions can hold findings, so
    only CMS rows qualify.
    """
    if not _is_cms(row):
        return False
    if any(_flat(text) for text in row.get("inspector_narratives") or []):
        return False
    stored: dict[int, set[str]] = {}
    for code, description in row.get("deficiency_rules") or []:
        tag = re.fullmatch(r"F?-?\s?(\d{1,4})", _flat(code), re.I)
        if tag and _flat(description):
            stored.setdefault(int(tag.group(1)), set()).add(_flat(description).lower())
    paragraphs = [p for p in re.split(r"\n\s*\n", row.get("narrative") or "") if p.strip()]
    if not stored or not paragraphs:
        return False
    for paragraph in paragraphs:
        match = _RULE_PARAGRAPH.match(paragraph)
        if not match:
            return False
        text = _flat(match.group(2)).lower()
        if not any(text == rule or rule.startswith(text) for rule in stored.get(int(match.group(1)), ())):
            return False
    return True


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
    "Medication Medications Water Food Kitchen Dining Aide Aides Assistant Assistants "
    "Practitioner Practitioners Supervisor Supervisors Director Directors Coordinator "
    "Coordinators Training General Designee He She They We I You Who Everyone Someone Nobody "
    "Several Many Most Neither Either Only However Further Additionally Families Family Visitors "
    "Employees Workers Meals Doors Rooms Bathrooms Floors Supplies Chemicals Drugs Logs Charts "
    "Assessments Policies Plans Notes Documentation Alarms Exits Lights Beds Showers"
)
NAME_ALLOWED_WORDS = frozenset(
    word.lower()
    for word in " ".join(
        (_STATES, _WEEKDAYS, _AGENCY_WORDS, _COMMON_WORDS, " ".join(m.title() for m in _MONTHS))
    ).split()
)
_TITLE_WORD = r"[A-Z][a-z]+(?:['\u2019-][A-Za-z]+)*"
_NAME_PAIR = re.compile(rf"(?=\b({_TITLE_WORD})[ \t]+({_TITLE_WORD})\b)")
# A lone capitalised word acting as a subject ("Maria did not ..."). Holds some
# sentences that open with an unlisted noun; that is accepted.
_LONE_NAME = re.compile(
    rf"\b({_TITLE_WORD})[ \t]+(?:did|does|was|were|had|has|have|is|said|says|told|stated|reported"
    r"|failed|gave|took|left|refused|fell|went|could|would|asked|called|noted|explained"
    r"|confirmed|denied|admitted|became|wanted|needed|received|lives|lived|works|worked)\b"
)


# From #278 check_inspector_name: a one-word surname after the inspector's title.
_INSPECTOR_TITLE_NAME = re.compile(
    r"(?:Licensing Program Analyst \(LPA\)|LPA|Evaluator|Investigator|Surveyor|Inspector)\s+([A-Z][a-z]+)"
)
# A title or role followed by one capitalised surname ("Nurse Smith", "Dr. Lee").
_TITLE_SURNAME = re.compile(
    r"\b(?i:dr|mr|mrs|ms|mx|miss|nurse|rn|lpn|cna|administrator|director|manager|supervisor"
    r"|surveyor|inspector|investigator|evaluator|analyst|caregiver|aide|officer|chef|cook"
    rf"|coordinator|resident)\.?[ \t]+({_TITLE_WORD})\b"
)


def _name_reasons(summary: str, row: dict) -> list[str]:
    facility = row.get("facility_name") or ""
    allowed = set(NAME_ALLOWED_WORDS)
    allowed.update(word.lower() for word in re.findall(r"[A-Za-z'\u2019-]+", facility))
    for match in _NAME_PAIR.finditer(summary):
        first, second = match.group(1), match.group(2)
        if first.lower() not in allowed and second.lower() not in allowed:
            return [f"NAMES: {first} {second!s}"]
    for match in _TITLE_SURNAME.finditer(summary):
        if match.group(1).lower() not in allowed:
            return [f"NAMES: {match.group(0)}"]
    for match in _LONE_NAME.finditer(summary):
        if match.group(1).lower() not in allowed:
            return [f"NAMES: {match.group(0)}"]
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
    count = _COUNT_RE.search(text) or _QUANTITY_RE.search(text)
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


# --- California cited visits ------------------------------------------------

# Partial-conformity / tour-reassurance wording copied from the LIC 809
# walk-through while other citations on the same visit still stand.
_CA_OTHERWISE_RE = re.compile(
    r"(?<![\w-])otherwise\s+"
    r"(?:clean|maintained|in\s+good\s+repair|compliant|properly|appropriately|met|well)\b",
    re.I,
)
_CA_ALL_OTHER_RE = re.compile(
    r"(?<![\w-])all\s+other\s+areas\b"
    r"|(?<![\w-])all\s+other(?:\s+\w+){0,2}\s+"
    r"(?:(?:were|was|are|is)\s+)?"
    r"(?:properly\s+|appropriately\s+|well\s+)?"
    r"(?:maintained|clean|compliant|in\s+good\s+repair|in\s+order|furnished)\b",
    re.I,
)
_CA_POSITIVE_PHRASES = (
    re.compile(r"(?<![\w-])in\s+compliance(?![\w-])", re.I),
    re.compile(r"(?<![\w-])in\s+conformity(?![\w-])", re.I),
    re.compile(r"(?<![\w-])in\s+good\s+repair(?![\w-])", re.I),
)
_CA_REASSURANCE_PHRASES = (
    re.compile(r"(?<![\w-])appeared\s+clean(?![\w-])", re.I),
    re.compile(r"(?<![\w-])clean\s+and\s+in\s+good\s+repair(?![\w-])", re.I),
    re.compile(r"(?<![\w-])clean\s+and\s+appropriately(?![\w-])", re.I),
    re.compile(r"(?<![\w-])found\s+to\s+be\s+in\s+order(?![\w-])", re.I),
    re.compile(r"(?<![\w-])no\s+other\s+observations?(?![\w-])", re.I),
    re.compile(r"(?<![\w-])no\s+other\s+issues?(?![\w-])", re.I),
    re.compile(r"(?<![\w-])no\s+other\s+deficienc(?:y|ies)(?![\w-])", re.I),
)
_NEGATED_BEFORE = re.compile(
    r"(?:not|never|out\s+of)(?:\s+[\w'-]+){0,4}\s+$",
    re.I,
)
_FACT_SENTENCE_RE = re.compile(
    r"(?:This inspection is dated [^.]+.\s*)"
    r"|(?:The visit type on record is \"[^\"]+\".\s*)"
    r"|(?:The record shows \d+ [^.]+.\s*)"
    r"|(?:Fines on record total \$[\d,.]+.\s*)",
    re.I,
)

_ANCHOR_STOP = frozenset(
    """
    a an the and or but if of to in on at for from by with as is was were be been being
    this that these those it its they them their there here not no nor so than then
    into over after before during about against between through under again further
    once only own same too very can will just should now also any all each few more
    most other some such than too very did does had has have because during based
    observed observation found failed noted evidence evidenced requirement met
    need needs needed while who help interview member duty reviewed review
    january february march april may june july august september october november
    december dated shows record records inspection inspections
    facility facilities resident residents inspector inspectors staff care
    citation citations deficiency deficiencies visit visits california licensee
    administrator caregiver caregivers
    """.split()
)
# A paraphrase usually shares more than one distinctive stem. One shared word
# such as "water" is not enough when the citation itself has several.
_ANCHOR_MIN_SHARED = 2


def usable_citation_text(narrative: str | None) -> bool:
    return len(strip_poc_tail(narrative)) >= MIN_CITATION_CHARS


def _cited_ca(row: dict) -> bool:
    if (row.get("state_code") or "").upper() != "CA":
        return False
    if int(row.get("total_deficiency_count") or 0) > 0:
        return True
    if any(_flat(text) for text in row.get("inspector_narratives") or []):
        return True
    if row.get("deficiency_codes") or row.get("deficiency_rules"):
        return True
    return False


def _usable_citation_texts(row: dict) -> list[str]:
    return [
        strip_poc_tail(text)
        for text in row.get("inspector_narratives") or []
        if usable_citation_text(text)
    ]


def _stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def _content_stems(text: str) -> set[str]:
    stems: set[str] = set()
    for raw in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if raw.isdigit():
            continue
        if raw in _ANCHOR_STOP or (len(raw) < 3 and not any(ch.isdigit() for ch in raw)):
            continue
        stems.add(_stem(raw))
    return stems


def _observation_text(summary: str) -> str:
    """Drop the code-written date, type, count, and fine sentences before anchoring."""
    return _FACT_SENTENCE_RE.sub(" ", summary or "")


def _negated_before(text: str, start: int) -> bool:
    window = text[max(0, start - 48) : start]
    if "." in window:
        window = window.rsplit(".", 1)[-1]
    return _NEGATED_BEFORE.search(window) is not None


def _ca_reassurance_reasons(summary: str, row: dict) -> list[str]:
    if not _cited_ca(row):
        return []
    text = _without(summary, row.get("facility_name"))
    reasons: list[str] = []
    hit = _CA_OTHERWISE_RE.search(text)
    if hit:
        reasons.append(f"CA_REASSURANCE: {hit.group(0)!r}")
    hit = _CA_ALL_OTHER_RE.search(text)
    if hit:
        reasons.append(f"CA_REASSURANCE: {hit.group(0)!r}")
    for pattern in _CA_POSITIVE_PHRASES:
        for match in pattern.finditer(text):
            if _negated_before(text, match.start()):
                continue
            reasons.append(f"CA_REASSURANCE: {match.group(0)!r}")
            break
    for pattern in _CA_REASSURANCE_PHRASES:
        hit = pattern.search(text)
        if hit:
            reasons.append(f"CA_REASSURANCE: {hit.group(0)!r}")
    # Deduplicate while keeping order; several patterns can name the same span.
    seen: set[str] = set()
    unique: list[str] = []
    for reason in reasons:
        if reason in seen:
            continue
        seen.add(reason)
        unique.append(reason)
    return unique


# Cause-and-effect wording is allowed only when the grounding text states
# that same causal phrase. Bare nouns such as "results" or "lead paint"
# do not count, and regulatory penalty boilerplate is stripped first.
_CAUSAL_FAMILIES = (
    (
        re.compile(
            r"(?<![\w-])(?:resulted\s+in|resulting\s+in)(?![\w-])",
            re.I,
        ),
        re.compile(r"(?<![\w-])result(?:s|ed|ing)?\s+in(?![\w-])", re.I),
    ),
    (
        re.compile(
            r"(?<![\w-])(?:led\s+to|leading\s+to)(?![\w-])",
            re.I,
        ),
        re.compile(r"(?<![\w-])(?:lead(?:s|ing)?|led)\s+to(?![\w-])", re.I),
    ),
    (
        re.compile(r"(?<![\w-])caus(?:ed|ing)(?![\w-])", re.I),
        re.compile(r"(?<![\w-])caus(?:e|es|ed|ing)(?![\w-])", re.I),
    ),
)
_CAUSAL_BOILERPLATE = (
    re.compile(
        r"\b(?:may|could|will|can|might|shall)\s+result\s+in\s+(?:a\s+)?"
        r"(?:civil\s+penalt(?:y|ies)|citation(?:s)?|deficienc(?:y|ies)|fine(?:s)?|"
        r"enforcement(?:\s+action)?)\b",
        re.I,
    ),
    re.compile(
        r"\bresult(?:s|ed|ing)?\s+in\s+(?:a\s+)?"
        r"(?:civil\s+penalt(?:y|ies)|citation(?:s)?|deficienc(?:y|ies)|fine(?:s)?)\b",
        re.I,
    ),
)
_NON_CAUSAL_CAUSE = re.compile(
    r"(?<![\w-])(?:for|probable|good)\s+cause(?![\w-])",
    re.I,
)


def _strip_causal_boilerplate(text: str) -> str:
    cleaned = text or ""
    for pattern in _CAUSAL_BOILERPLATE:
        cleaned = pattern.sub(" ", cleaned)
    return cleaned


def _causal_source_text(row: dict) -> str:
    # Cited California drafts are judged against the LIC 809-D findings only.
    # The walk-through often carries "may result in civil penalties".
    if _cited_ca(row):
        return _strip_causal_boilerplate("\n".join(_usable_citation_texts(row)))
    parts = [row.get("source_text") or "", row.get("narrative") or ""]
    parts.extend(row.get("inspector_narratives") or [])
    return _strip_causal_boilerplate("\n".join(part for part in parts if part))


def _causal_reasons(summary: str, row: dict) -> list[str]:
    # "for cause", "probable cause", and "good cause" are not causal findings.
    source = _NON_CAUSAL_CAUSE.sub(" ", _causal_source_text(row))
    reasons: list[str] = []
    for phrase_re, ground_re in _CAUSAL_FAMILIES:
        hit = phrase_re.search(summary or "")
        if not hit:
            continue
        if ground_re.search(source):
            continue
        reasons.append(f"UNGROUNDED_CAUSAL_CLAIM: {hit.group(0)!r}")
    return reasons


def _ca_citation_reasons(summary: str, row: dict) -> list[str]:
    if not _cited_ca(row):
        return []
    usable = _usable_citation_texts(row)
    if not usable:
        return [
            "NO_USABLE_CITATION_TEXT: cited California visit has no deficiency "
            "inspector_narrative of 20 or more characters after the Plan of Correction tail is stripped"
        ]
    draft_stems = _content_stems(_observation_text(summary))
    for citation in usable:
        cite_stems = _content_stems(citation)
        shared = draft_stems & cite_stems
        # A short citation may have only one distinctive stem; require that one.
        needed = 1 if len(cite_stems) < _ANCHOR_MIN_SHARED else _ANCHOR_MIN_SHARED
        if len(shared) >= needed:
            return []
    return [
        "NOT_ANCHORED_TO_CITATION: draft shares too few distinctive words with any "
        "cited inspector_narrative"
    ]


def check(summary: str, row: dict) -> GateResult:
    text = summary or ""
    if not text.strip():
        return GateResult(False, ["EMPTY: no summary text"])
    reasons: list[str] = []
    length = len(text.strip())
    if length < MIN_CHARS or length > MAX_CHARS:
        reasons.append(f"LENGTH: {length} characters (allowed {MIN_CHARS}-{MAX_CHARS})")
    # Names, banned words, reassurance, and severity are checked on the whole text,
    # quotes included. Only the date, type, count, and agency checks skip the
    # template's quoted stored rule titles.
    own = _without_rule_quotes(text, row)
    reasons += _date_reasons(own, row)
    reasons += _type_reasons(own, row)
    reasons += _count_reasons(own, row)
    reasons += _banned_reasons(text, row)
    reasons += _ca_reassurance_reasons(text, row)
    reasons += _ca_citation_reasons(text, row)
    reasons += _causal_reasons(text, row)
    if reject_false_clean_visit(
        text,
        deficiency_count=int(row.get("total_deficiency_count") or 0),
        source_text=row.get("source_text"),
    ):
        reasons.append("CLEAN_CLAIM: says the visit was clean but the record or source cites a rule")
    reasons += _agency_reasons(own, row)
    reasons += _name_reasons(text, row)
    return GateResult(not reasons, reasons)


def title_problems(title: str, row: dict) -> list[str]:
    """Why a stored rule title may not be quoted in a summary (banned words and names are never exempt)."""
    return _banned_reasons(title, row) + _name_reasons(title, row)
