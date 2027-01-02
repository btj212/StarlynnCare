"""Turn DSHS letter text into a tier. No database and no network.

A letter is classified from its heading and its file name. The body of a
lift letter repeats the original order, so the body is not used to decide
the action. A later lift closes the matching action type only.

A later letter that says conditions are superseded by civil fines closes
those conditions as past. A returned-mail or re-mailing notice is not an
action and cannot supply the date of a Stop Placement order. A continuation,
amendment, or re-certification does not replace the original order date.
A later letter that newly imposes the action, such as a revocation and
Stop Placement that does not say the order is continued, does replace it.
A civil-fine rescission drops only the fine whose letter date it names.
A lift is a second sentence, so the banner does not say that DSHS was lifted.
Fine wording follows the letter: one fine, several fines, or a neutral notice
when the letter does not say which.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

DISCLAIMER = (
    "This is a state record, not a rating of care quality; "
    "families may want to ask the home about it."
)

_MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

_DATE_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+(\d{1,2}),\s+(\d{4})",
    re.IGNORECASE,
)

_SERIOUS = (
    "revocation",
    "stop_placement",
    "conditions",
    "denial",
    "suspension",
    "non_renewal",
)

_SUPERSEDED_CONDITIONS = re.compile(
    r"conditions\s+(?:are|were|have been|had been)\s+"
    r"(?:(?:officially|hereby)\s+)?superseded\s+by\s+"
    r"(?:the\s+)?(?:imposition\s+of\s+)?civil\s+fines?"
    r"|civil\s+fines?\s+superseding\s+conditions"
    r"|superseding\s+conditions",
    re.IGNORECASE,
)

_NEW_CONDITIONS = re.compile(
    r"\b(?:imposes?|is imposing|will impose)\s+(?:the\s+)?(?:following|new)\s+conditions\b"
    r"|\bfollowing\s+conditions\s+shall\s+be\s+placed\b"
    r"|\bformal notice of the imposition of (?:new |amended )?conditions\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SourceDoc:
    filename: str
    text: str
    url: str
    doc_type: str
    posted_month: str | None = None


@dataclass
class _Event:
    action: str
    kind: str
    letter_date: date | None
    url: str
    filename: str
    notice: bool = False
    fine_count: int = 0
    continuation: bool = False
    effective_date: date | None = None
    rescinded_fine_date: date | None = None
    fine_kind: str = ""


@dataclass
class FlagResult:
    tier: int
    banner_text: str | None
    docs: list[dict]
    unread_docs: list[dict] = field(default_factory=list)
    open_actions: list[str] = field(default_factory=list)


def _letter_date(text: str) -> date | None:
    match = _DATE_RE.search(text[:2000])
    if not match:
        return None
    return date(int(match.group(3)), _MONTHS[match.group(1).lower()], int(match.group(2)))


def _heading(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("dear"):
            break
        if stripped:
            lines.append(stripped)
    return " ".join(lines)


def _posted_date(posted_month: str | None) -> date | None:
    if not posted_month:
        return None
    year, month = posted_month.split("-")
    return date(int(year), int(month), 1)


def _action_types(heading: str, filename: str) -> list[str]:
    blob = f"{heading}\n{filename}"
    found: list[str] = []

    def add(name: str, pattern: str) -> None:
        if name not in found and re.search(pattern, blob, re.IGNORECASE):
            found.append(name)

    add("revocation", r"revoc|\bRev\b")
    add("stop_placement", r"stop placement|\bSP\b")
    add("conditions", r"condition|\bCond\b")
    add("denial", r"\bdenial\b|\bdenied\b")
    add("suspension", r"\bsuspension\b|\bsuspended\b")
    add("non_renewal", r"non-?renewal")
    add("civil_fine", r"civil fine|\bCF\b")
    return found


def _listed_fines(text: str) -> int | None:
    """How many fines the letter body lists. None when the fine section is missing."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if re.search(r"^\s*Civil Fines?\s*$", line, re.IGNORECASE):
            start = index + 1
            break
    if start is None:
        return None
    found = 0
    index = start
    while index < len(lines):
        line = lines[index]
        if re.search(r"NOTE:|Attestation|Appeal Rights|^Payment:", line):
            break
        starts_cite = re.match(r"\s*(?:WAC|RCW)?\s*\d{3}-[\w.-]+", line, re.IGNORECASE) or re.match(
            r"\s*(?:WAC|RCW)\b", line, re.IGNORECASE
        )
        if starts_cite:
            window = line
            if not re.search(r"\$\s?\d", line) and index + 1 < len(lines):
                window = f"{line} {lines[index + 1]}"
            if re.search(r"\$\s?\d", window):
                found += 1
        index += 1
    return found


def _fine_kind(text: str, heading: str) -> str:
    """Singular, plural, or unclear, from this letter's heading and body."""
    plural_heading = bool(re.search(r"civil fines", heading, re.IGNORECASE))
    singular_heading = bool(re.search(r"civil fine\b", heading, re.IGNORECASE)) and not plural_heading
    listed = _listed_fines(text)
    if plural_heading or (listed is not None and listed > 1):
        return "plural"
    if singular_heading and listed == 1:
        return "singular"
    return "unclear"


def _fine_count(text: str, heading: str, filename: str) -> int:
    """Existing tier count. Unique dollar amounts, including the check total.

    The banner does not print this number. Listed fines are not counted there,
    because some letters put the amount on an RCW line or on the next line.
    """
    if not re.search(r"civil fine|\bCF\b", f"{heading}\n{filename}", re.IGNORECASE):
        return 0
    amounts = re.findall(r"\$\s?\d[\d,]*\.\d{2}", text)
    return max(1, len(set(amounts)))


def _continues(action: str, heading: str, filename: str) -> bool:
    """A continuation, amendment, or re-certification keeps the original order date."""
    blob = f"{heading}\n{filename}"
    if action == "stop_placement":
        return bool(
            re.search(
                r"continued stop placement|cont(?:inued)?\s*sp|"
                r"amended.{0,48}(?:stop placement|\bsp\b)|"
                r"re-?certif",
                blob,
                re.IGNORECASE,
            )
        )
    if action == "conditions":
        return bool(
            re.search(
                r"continued.{0,24}cond|cont(?:inued)?\s+(?:and\s+)?(?:amended\s+)?cond|"
                r"amended.{0,48}cond|re-?certif",
                blob,
                re.IGNORECASE,
            )
        )
    if action == "revocation":
        return bool(re.search(r"continued revocation|cont(?:inued)?\s*rev", blob, re.IGNORECASE))
    return False


def _rescinded_fine_date(text: str) -> date | None:
    """The enforcement-notice date named by a civil-fine rescission letter."""
    match = re.search(
        r"Enforcement Notice dated\s+(January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\s+(\d{1,2}),\s+(\d{4})",
        text,
        re.IGNORECASE,
    )
    if not match:
        return None
    return date(int(match.group(3)), _MONTHS[match.group(1).lower()], int(match.group(2)))


def _lift_effective_date(text: str) -> date | None:
    match = re.search(
        r"lifted\s+effective\s+(January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\s+(\d{1,2}),\s+(\d{4})",
        text,
        re.IGNORECASE,
    )
    if not match:
        return None
    return date(int(match.group(3)), _MONTHS[match.group(1).lower()], int(match.group(2)))


def _is_notice(heading: str) -> bool:
    upper = heading.upper()
    return "NOTICE OF" in upper and "REVOCATION" not in upper and "IMPOSITION" not in upper


def _cited_report(doc: SourceDoc) -> bool:
    if doc.doc_type not in ("inspection", "investigation"):
        return False
    opening = f"{doc.filename}\n{doc.text[:600]}".lower()
    body = doc.text.lower()
    if "disclosure of services" in opening and "statement of deficiencies" not in body:
        return False
    cited = any(
        phrase in body
        for phrase in ("statement of deficiencies", "plan of correction", "deficient practice")
    )
    if not cited:
        return False
    if "not cited" in body and "deficient" not in body and "statement of deficiencies" not in body:
        return False
    return True


def _events_for(doc: SourceDoc) -> list[_Event]:
    heading = _heading(doc.text)
    blob = f"{heading} {doc.filename}"
    when = _letter_date(doc.text) or _posted_date(doc.posted_month)
    if re.search(r"returned mail", blob, re.IGNORECASE):
        return [
            _Event("returned_mail", "returned_mail", when, doc.url, doc.filename),
        ]
    # A rescission or withdrawal letter repeats the original action in its
    # heading. It is not a new imposition and cannot supply the action date.
    # A civil-fine rescission names one earlier fine. That fine is dropped later.
    if re.search(r"rescission|recission|rescind|withdrawal of", blob, re.IGNORECASE):
        if re.search(r"civil fine", blob, re.IGNORECASE):
            return [
                _Event(
                    action="civil_fine",
                    kind="rescind",
                    letter_date=when,
                    url=doc.url,
                    filename=doc.filename,
                    rescinded_fine_date=_rescinded_fine_date(doc.text),
                )
            ]
        return []
    if doc.doc_type != "enforcement_letter" and not doc.text:
        return []
    if doc.doc_type != "enforcement_letter":
        return []
    types = _action_types(heading, doc.filename)
    superseded = bool(_SUPERSEDED_CONDITIONS.search(doc.text))
    if superseded and "conditions" in types and not _NEW_CONDITIONS.search(doc.text):
        types = [action for action in types if action != "conditions"]
    if not types and not superseded:
        return []
    kind = "lift" if re.search(r"\blift\b", blob, re.IGNORECASE) else "impose"
    notice = _is_notice(heading)
    effective = _lift_effective_date(doc.text) if kind == "lift" else None
    events: list[_Event] = []
    for action in types:
        events.append(
            _Event(
                action=action,
                kind=kind,
                letter_date=when,
                url=doc.url,
                filename=doc.filename,
                notice=notice,
                fine_count=_fine_count(doc.text, heading, doc.filename) if action == "civil_fine" else 0,
                fine_kind=_fine_kind(doc.text, heading) if action == "civil_fine" else "",
                continuation=kind == "impose" and _continues(action, heading, doc.filename),
                effective_date=effective,
            )
        )
    if superseded:
        events.append(
            _Event(
                action="conditions",
                kind="supersede",
                letter_date=when,
                url=doc.url,
                filename=doc.filename,
                notice=notice,
            )
        )
    return events


def _within_three_years(when: date | None, as_of: date) -> bool:
    if when is None:
        return False
    try:
        cutoff = as_of.replace(year=as_of.year - 3)
    except ValueError:
        cutoff = as_of.replace(year=as_of.year - 3, day=28)
    return when >= cutoff


def _iso(when: date | None) -> str | None:
    return when.isoformat() if when else None


def _sentence_for_open(action: str, when: date | None) -> str:
    shown = _iso(when) or "an unknown date"
    if action == "revocation":
        return f"revoked the license on {shown}"
    if action == "stop_placement":
        return f"issued a Stop Placement order on {shown}"
    if action == "conditions":
        return f"placed conditions on the license on {shown}"
    if action == "denial":
        return f"denied the license on {shown}"
    if action == "suspension":
        return f"suspended the license on {shown}"
    if action == "non_renewal":
        return f"did not renew the license on {shown}"
    return f"took an enforcement action on {shown}"


def _lift_clause(lift: _Event, *, plural: bool) -> str:
    letter = _iso(lift.letter_date) or "an unknown date"
    verb = "were lifted" if plural else "was lifted"
    if lift.effective_date:
        return f"{verb} effective {_iso(lift.effective_date)} (letter dated {letter})"
    return f"{verb} on {letter}"


def _sentences_for_lift(action: str, imposed: date | None, lift: _Event) -> list[str]:
    start = _iso(imposed) or "an unknown date"
    if action == "stop_placement":
        return [
            f"Washington DSHS issued a Stop Placement order on {start}.",
            f"That order {_lift_clause(lift, plural=False)}.",
        ]
    if action == "conditions":
        return [
            f"Washington DSHS placed conditions on the license on {start}.",
            f"Those conditions {_lift_clause(lift, plural=True)}.",
        ]
    if action == "revocation":
        return [
            f"Washington DSHS revoked the license on {start}.",
            f"That revocation {_lift_clause(lift, plural=False)}.",
        ]
    return [
        f"Washington DSHS imposed {action.replace('_', ' ')} on {start}.",
        f"That action {_lift_clause(lift, plural=False)}.",
    ]


def _sentences_for_superseded(imposed: date | None, superseded: date | None) -> list[str]:
    start = _iso(imposed) or "an unknown date"
    end = _iso(superseded) or "an unknown date"
    return [
        f"Washington DSHS placed conditions on the license on {start}.",
        f"A later letter dated {end} superseded those conditions with civil fines.",
    ]


def _should_replace_impose(candidate: _Event, current: _Event) -> bool:
    """Keep the original order. A later continuation does not become the action date.

    A later letter that newly imposes the same action does replace it. Beacons of
    Hope 756400 is that case: the September 15, 2026 letter is a revocation and
    Stop Placement, and it does not say the May order is continued.
    """
    if candidate.continuation:
        return bool(current.notice and not candidate.notice and candidate.letter_date == current.letter_date)
    candidate_date = candidate.letter_date or date.min
    current_date = current.letter_date or date.min
    if candidate_date > current_date:
        return True
    if candidate_date < current_date:
        return False
    return current.notice and not candidate.notice


def _join_dates(dates: list[str]) -> str:
    if not dates:
        return "an unknown date"
    if len(dates) == 1:
        return dates[0]
    return ", ".join(dates[:-1]) + f" and {dates[-1]}"


def _fine_dates(fines: list[_Event]) -> list[str]:
    """Unique fine-letter dates, oldest first."""
    dates: list[str] = []
    for fine in sorted(fines, key=lambda item: item.letter_date or date.min):
        shown = _iso(fine.letter_date) or "an unknown date"
        if shown not in dates:
            dates.append(shown)
    return dates


def _fine_sentence(fines: list[_Event]) -> str:
    """Name the fine letters. Do not print a count of listed fines."""
    dates = _fine_dates(fines)
    shown = _join_dates(dates)
    if len(fines) == 1 and fines[0].fine_kind == "unclear":
        return f"Washington DSHS sent a civil-fine notice on {shown}."
    if len(fines) > 1 and all(fine.fine_kind == "unclear" for fine in fines):
        return f"Washington DSHS sent civil-fine notices on {shown}."
    if len(fines) == 1 and fines[0].fine_kind == "singular" and len(dates) == 1:
        return f"Washington DSHS imposed a civil fine on {shown}."
    return f"Washington DSHS imposed civil fines on {shown}."


def _sources(pairs: list[tuple[str, str]]) -> str:
    parts = []
    seen: set[tuple[str, str]] = set()
    for kind, url in pairs:
        if (kind, url) in seen:
            continue
        seen.add((kind, url))
        if kind == "lift":
            label = "lift"
        elif kind == "supersede":
            label = "superseding letter"
        else:
            label = "Source"
        parts.append(f"{label}: DSHS ({url})")
    return "; ".join(parts)


def classify_documents(
    documents: list[SourceDoc],
    *,
    as_of: date,
    unread_docs: list[dict] | None = None,
) -> FlagResult:
    events: list[_Event] = []
    for doc in documents:
        events.extend(_events_for(doc))

    events.sort(key=lambda event: (event.letter_date or date.min, event.notice, event.kind != "impose"))

    open_events: dict[str, _Event] = {}
    closed: list[tuple[str, _Event, _Event]] = []
    superseded: list[tuple[_Event, _Event]] = []
    fines: list[_Event] = []
    rescinded_fine_dates: set[date] = set()
    returned: list[_Event] = []

    for event in events:
        if event.kind == "returned_mail":
            returned.append(event)
            continue
        if event.kind == "rescind":
            if event.rescinded_fine_date:
                rescinded_fine_dates.add(event.rescinded_fine_date)
            continue
        if event.action == "civil_fine" and event.kind == "impose":
            fines.append(event)
            continue
        if event.kind == "lift":
            current = open_events.get(event.action)
            if current and (current.letter_date or date.min) <= (event.letter_date or date.min):
                closed.append((event.action, current, event))
                del open_events[event.action]
            continue
        if event.kind == "supersede":
            current = open_events.get("conditions")
            if current and (current.letter_date or date.min) <= (event.letter_date or date.min):
                superseded.append((current, event))
                del open_events["conditions"]
            continue
        current = open_events.get(event.action)
        if current is None or _should_replace_impose(event, current):
            open_events[event.action] = event

    serious_open = [open_events[name] for name in _SERIOUS if name in open_events]
    fines = [
        fine
        for fine in fines
        if fine.letter_date not in rescinded_fine_dates
    ]
    recent_fines = [fine for fine in fines if _within_three_years(fine.letter_date, as_of)]
    fine_total = sum(max(1, fine.fine_count) for fine in recent_fines)

    cited: list[tuple[SourceDoc, date | None]] = []
    for doc in documents:
        if not _cited_report(doc):
            continue
        when = _letter_date(doc.text) or _posted_date(doc.posted_month)
        if _within_three_years(when, as_of):
            cited.append((doc, when))

    if serious_open:
        tier = 1
    elif closed or superseded or fine_total >= 2:
        tier = 2
    elif fine_total == 1 or cited:
        tier = 3
    else:
        tier = 0

    docs: list[dict] = []
    source_pairs: list[tuple[str, str]] = []
    sentences: list[str] = []

    if tier == 1:
        for event in serious_open:
            sentences.append(f"Washington DSHS {_sentence_for_open(event.action, event.letter_date)}.")
            source_pairs.append(("impose", event.url))
            docs.append(
                {
                    "type": event.action,
                    "date": _iso(event.letter_date),
                    "url": event.url,
                    "lifted_by": None,
                }
            )
        if returned:
            latest = max(returned, key=lambda event: event.letter_date or date.min)
            if latest.letter_date:
                sentences.append(
                    f"Washington DSHS mailed that notice again on {latest.letter_date.isoformat()}."
                )
            docs.append(
                {
                    "type": "returned_mail",
                    "date": _iso(latest.letter_date),
                    "url": latest.url,
                    "lifted_by": None,
                }
            )
    elif tier == 2:
        for action, imposed, lift in closed:
            sentences.extend(_sentences_for_lift(action, imposed.letter_date, lift))
            source_pairs.append(("impose", imposed.url))
            source_pairs.append(("lift", lift.url))
            docs.append(
                {
                    "type": action,
                    "date": _iso(imposed.letter_date),
                    "url": imposed.url,
                    "lifted_by": lift.url,
                }
            )
        for imposed, closing in superseded:
            sentences.extend(_sentences_for_superseded(imposed.letter_date, closing.letter_date))
            source_pairs.append(("impose", imposed.url))
            source_pairs.append(("supersede", closing.url))
            docs.append(
                {
                    "type": "conditions",
                    "date": _iso(imposed.letter_date),
                    "url": imposed.url,
                    "lifted_by": closing.url,
                }
            )
        if recent_fines:
            sentences.append(_fine_sentence(recent_fines))
            for fine in recent_fines:
                source_pairs.append(("impose", fine.url))
                docs.append(
                    {
                        "type": "civil_fine",
                        "date": _iso(fine.letter_date),
                        "url": fine.url,
                        "lifted_by": None,
                    }
                )
    elif tier == 3:
        if recent_fines:
            sentences.append(_fine_sentence(recent_fines))
            fine = recent_fines[0]
            source_pairs.append(("impose", fine.url))
            docs.append(
                {
                    "type": "civil_fine",
                    "date": _iso(fine.letter_date),
                    "url": fine.url,
                    "lifted_by": None,
                }
            )
        elif cited:
            doc, when = cited[0]
            sentences.append(
                "Washington DSHS posted an inspection report with a Statement of Deficiencies "
                f"on {_iso(when) or 'an unknown date'}."
            )
            source_pairs.append(("impose", doc.url))
            docs.append(
                {
                    "type": "statement_of_deficiencies",
                    "date": _iso(when),
                    "url": doc.url,
                    "lifted_by": None,
                }
            )

    banner = None
    if sentences:
        body = f"{' '.join(sentences)} {_sources(source_pairs)}. As of {as_of.isoformat()}."
        banner = body if tier == 3 else f"{body} {DISCLAIMER}"

    return FlagResult(
        tier=tier,
        banner_text=banner,
        docs=docs,
        unread_docs=list(unread_docs or []),
        open_actions=[event.action for event in serious_open],
    )


def flag_signature(tier: int, docs: list[dict]) -> tuple:
    packed = tuple(
        sorted(
            (
                doc.get("type"),
                doc.get("date"),
                doc.get("url"),
                doc.get("lifted_by"),
            )
            for doc in docs
        )
    )
    return (tier, packed)


def build_diff(previous: dict[str, dict], current: dict[str, dict]) -> dict:
    """Compare two runs. A repeated run with the same letters has no changes."""
    new_flags: list[dict] = []
    lifted_flags: list[dict] = []
    tier_changes: list[dict] = []
    for facility_id in sorted(set(previous) | set(current)):
        before = previous.get(facility_id) or {"tier": 0, "docs": [], "name": ""}
        after = current.get(facility_id) or {"tier": 0, "docs": [], "name": ""}
        if flag_signature(before["tier"], before.get("docs") or []) == flag_signature(
            after["tier"], after.get("docs") or []
        ):
            continue
        name = after.get("name") or before.get("name") or ""
        if after["tier"] != before["tier"]:
            tier_changes.append(
                {
                    "facility_id": facility_id,
                    "name": name,
                    "from": before["tier"],
                    "to": after["tier"],
                }
            )
        if after["tier"] == 1 and before["tier"] != 1:
            new_flags.append(
                {
                    "facility_id": facility_id,
                    "name": name,
                    "license_number": after.get("license_number"),
                }
            )
        severity = {0: 0, 3: 1, 2: 2, 1: 3}
        if severity.get(before["tier"], 0) > severity.get(after["tier"], 0):
            lifted_flags.append(
                {
                    "facility_id": facility_id,
                    "name": name,
                    "from": before["tier"],
                    "to": after["tier"],
                }
            )
    return {
        "new_flags": new_flags,
        "lifted_flags": lifted_flags,
        "tier_changes": tier_changes,
    }
