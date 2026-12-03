"""Read a Washington DSHS inspection report that already has a text layer.

The forms page (AFHForms / BHForms) posts the month and the PDF address.
The citation count is the number of distinct WAC requirements the letter
cites. One requirement is one citation row, even when "This requirement was
not met" appears twice under that rule or the same rule is restated later
in the report. The day is inside the PDF. A scanned page with no text is
left unknown. is_clean is the only count of zero the loader may store: the
letter says "found no deficiencies", and it has no not-met block, no WAC 388-
match, no "does not meet", and no "Consultation:". A consultation the letter
says was not cited is still a parser count of zero; the loader skips that
letter and does not store a visit. The older clean phrases still return zero
from this parser when nothing was cited. A guessed zero is not used for a
file we could not read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime


# Adult family home codes look like 388-76-10220. Assisted-living codes
# look like 388-78A-2484. A 388-112A training header stays inside the
# previous requirement, which is how the Asis reports are already counted.
_WAC_HEADER = re.compile(
    r"^WAC\s+(\d{3}-\d{2}[A-Za-z]?-\d+)\b\s*(.*)$",
    re.IGNORECASE,
)
_NOT_MET = re.compile(r"This requirement was not met", re.IGNORECASE)
_NOT_MET_WORDS = re.compile(r"not\s+met", re.IGNORECASE)
_DOES_NOT_MEET = re.compile(r"\bdoes\s+not\s+meet\b", re.IGNORECASE)
_CONSULTATION = re.compile(r"Consultation\s*:", re.IGNORECASE)
_FOLLOWUP_INSPECTION = re.compile(r"follow[\s-]*up inspection", re.IGNORECASE)
_CORRECTED_LISTED = re.compile(r"corrected the violations listed in", re.IGNORECASE)
# "completed" is often garbled by OCR. The visit day is the date in this sentence.
_INSPECTION_SENTENCE = re.compile(
    r"inspection of your .{0,240}? on\s+(\d{2}/\d{2}/\d{4})",
    re.IGNORECASE | re.DOTALL,
)
_LICENSE_LABEL = re.compile(r"License\s*#\s*:?\s*(\d{4,10})", re.IGNORECASE)
_RE_LICENSE = re.compile(r"\bRE:.*#\s*(\d{4,10})")
_INSPECTION_ON = re.compile(
    r"completed (?:a |an )?(?:[\w/-]+ ){0,4}inspection of your .{0,120}? on (\d{2}/\d{2}/\d{4})",
    re.IGNORECASE | re.DOTALL,
)
_LICENSEE_DATE = re.compile(r"Licensee:.{0,120}?(\d{2}/\d{2}/\d{4})")
_VISIT_ON = re.compile(r"During a visit on (\d{2}/\d{2}/\d{4})", re.IGNORECASE)
_BOILERPLATE = re.compile(
    r"This\s+document\s+was\s+prepared\s+by\s+Residential\s+Care\s+Services\s+"
    r"for\s+the\s+Locator\s+website\.?",
    re.IGNORECASE,
)
_FOLDER_LICENSE = re.compile(r"/(?:AF|BH)/(\d+)/", re.IGNORECASE)
# The same spacing the letters use: "found no deficiencies", across a line break.
_FOUND_NO_DEFICIENCIES = re.compile(r"\bfound\s+no\s+deficiencies\b", re.IGNORECASE)
# Any WAC 388- citation, including one the not-met parser did not turn into a row.
_WAC_388 = re.compile(r"WAC\s*388\s*-", re.IGNORECASE)
# Below this, the text layer is a footer or a scan. It is not a clean visit.
MIN_READABLE_CHARS = 180


@dataclass(frozen=True)
class WaReport:
    license_digits: str | None
    inspection_date: date | None
    citation_count: int | None
    citations: tuple[tuple[str, str], ...]


def _parse_us_date(raw: str) -> date | None:
    try:
        return datetime.strptime(raw, "%m/%d/%Y").date()
    except ValueError:
        return None


def license_digits(value: str | None) -> str:
    return re.sub(r"\D", "", value or "").lstrip("0")


def same_license(stored: str | None, found: str | None) -> bool:
    """True when two Washington license strings are the same number.

    DSHS prints 754592 on the report and stores 0000754592 on the roster.
    """
    left = license_digits(stored)
    right = license_digits(found)
    return bool(left) and left == right


def license_in_pdf_url(url: str) -> str | None:
    match = _FOLDER_LICENSE.search(url or "")
    return match.group(1) if match else None


def _readable_body(text: str) -> str:
    body = _BOILERPLATE.sub(" ", text or "")
    return re.sub(r"\s+", " ", body).strip()


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text or "")


def is_clean(text: str) -> bool:
    """True only when the letter itself says the inspection found nothing to cite.

    Whitespace and line breaks may sit between the words. Any not-met block,
    any WAC 388- match, "does not meet", or "Consultation:" keeps it out.
    """
    flat = _flat(text)
    if _FOUND_NO_DEFICIENCIES.search(flat) is None:
        return False
    if _NOT_MET_WORDS.search(flat):
        return False
    if _WAC_388.search(text or ""):
        return False
    if _DOES_NOT_MEET.search(flat):
        return False
    if _CONSULTATION.search(text or ""):
        return False
    return True


def is_consultation_letter(text: str) -> bool:
    """A consultation lists items and is not a scored Statement of Deficiencies.

    A real statement that also mentions a consult still has a not-met block.
    That file is a citation visit, not a consultation letter.
    """
    body = text or ""
    if _NOT_MET.search(body) or _FOUND_NO_DEFICIENCIES.search(_flat(body)):
        return False
    if _CONSULTATION.search(body) is None:
        return False
    return _DOES_NOT_MEET.search(_flat(body)) is not None


def is_followup_bundle(text: str) -> bool:
    """A follow-up letter with the earlier Statement of Deficiencies attached.

    The first page says the violations were corrected. The same file then
    reprints the report that contains "This requirement was not met".
    """
    body = text or ""
    flat = _flat(body)
    return bool(
        _FOLLOWUP_INSPECTION.search(flat)
        and _CORRECTED_LISTED.search(flat)
        and _NOT_MET.search(body)
    )


def inspection_sentence_date(text: str) -> date | None:
    """The day in "inspection of your ... on MM/DD/YYYY".

    OCR may turn "completed" into "campleted" or "completec.a". The sentence
    around the date still names the visit. A licensee line or a posted month
    is not this date.
    """
    match = _INSPECTION_SENTENCE.search(text or "")
    if not match:
        return None
    return _parse_us_date(match.group(1))


def citation_text_unparsed(text: str, citation_count: int | None) -> bool:
    """A not-met block or a WAC 388- code is present, and no citation was counted."""
    if citation_count is not None and citation_count > 0:
        return False
    body = text or ""
    return bool(_NOT_MET.search(body) or _WAC_388.search(body))


# OCR often reads the SOD header as "VAC". Only the follow-up path uses this.
_SOD_HEADER = re.compile(
    r"^[WV]AC\s+(\d{3}-\d{2}[A-Za-z]?-\d+)\b\s*(.*)$",
    re.IGNORECASE,
)
_FULL_REPORT_DATED = re.compile(
    r"corrected the violations listed in the Full report dated\s+(\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)
_SOD_HEADING = re.compile(r"Statement of Deficiencies", re.IGNORECASE)


def full_report_date(text: str) -> date | None:
    """Date Y in "corrected the violations listed in the Full report dated Y".

    That is the full inspection attached to a follow-up letter. The follow-up
    day in "inspection of your ... on" is a different date and is not used.
    """
    match = _FULL_REPORT_DATED.search(_flat(text))
    if not match:
        return None
    return _parse_us_date(match.group(1))


def statement_license_digits(text: str) -> str | None:
    """The license printed on the attached Statement of Deficiencies."""
    heading = _SOD_HEADING.search(text or "")
    if heading is None:
        return None
    window = (text or "")[heading.start() : heading.start() + 600]
    labeled = _LICENSE_LABEL.search(window)
    if labeled:
        return labeled.group(1)
    named = _RE_LICENSE.search(window)
    if named:
        return named.group(1)
    return None


def followup_citations(text: str) -> tuple[tuple[str, str], ...]:
    """Cited WAC rows in a follow-up bundle, allowing an OCR "VAC" header."""
    return _cited_wacs(text, _SOD_HEADER)


def _cited_wacs(
    text: str,
    header: re.Pattern[str] | None = None,
) -> tuple[tuple[str, str], ...]:
    pattern = header or _WAC_HEADER
    lines = text.splitlines()
    headers: list[tuple[int, str, str]] = []
    for index, line in enumerate(lines):
        match = pattern.match(line.strip())
        if match:
            headers.append((index, match.group(1), match.group(2).strip()))
    cited: list[tuple[str, str]] = []
    seen: set[str] = set()
    for position, (index, code, title) in enumerate(headers):
        end = headers[position + 1][0] if position + 1 < len(headers) else len(lines)
        block = "\n".join(lines[index:end])
        label = f"WAC {code}"
        # A repeated rule is one stored citation row. Asis repeats the
        # not-met line inside one rule. Blue Orchid restates two rules.
        if _NOT_MET.search(block) and label not in seen:
            seen.add(label)
            cited.append((label, title[:300]))
    return tuple(cited)


def _inspection_date(text: str) -> date | None:
    inspected = _INSPECTION_ON.search(text)
    if inspected:
        found = _parse_us_date(inspected.group(1))
        if found:
            return found
    licensee = _LICENSEE_DATE.search(text)
    if licensee:
        found = _parse_us_date(licensee.group(1))
        if found:
            return found
    visit = _VISIT_ON.search(text)
    if visit:
        return _parse_us_date(visit.group(1))
    return None


def _license(text: str) -> str | None:
    labeled = _LICENSE_LABEL.search(text)
    if labeled:
        return labeled.group(1)
    named = _RE_LICENSE.search(text)
    if named:
        return named.group(1)
    return None


def _count(text: str, citations: tuple[tuple[str, str], ...]) -> int | None:
    if len(_readable_body(text)) < MIN_READABLE_CHARS:
        return None
    # A parsed not-met row is the count. The clean phrase does not erase it.
    if citations:
        return len(citations)
    if is_clean(text):
        return 0
    # The parser still reports zero for a consult the letter says was not
    # cited. The loader does not store that zero.
    not_cited = re.search(r"not cited", text, re.IGNORECASE)
    if _CONSULTATION.search(text or "") and not_cited and not _NOT_MET.search(text or ""):
        return 0
    # "in compliance" also matches "not in compliance". A leftover not-met
    # block or WAC 388- code is unknown, never a clean zero.
    if _NOT_MET.search(text or "") or _WAC_388.search(text or ""):
        return None
    if re.search(
        r"in compliance|no deficiencies were cited|meets the .{0,80}licensing requirements",
        text,
        re.IGNORECASE | re.DOTALL,
    ):
        return 0
    return None


def parse_wa_report(text: str) -> WaReport:
    """Date, license, and distinct cited-WAC count. Count is None when unread."""
    citations = _cited_wacs(text or "")
    return WaReport(
        license_digits=_license(text or ""),
        inspection_date=_inspection_date(text or ""),
        citation_count=_count(text or "", citations),
        citations=citations,
    )


def posted_month_date(posted_month: str | None) -> date | None:
    """DSHS labels a report with a month. The stored day is the first of that month."""
    if not posted_month or not re.fullmatch(r"\d{4}-\d{2}", posted_month):
        return None
    year, month = int(posted_month[:4]), int(posted_month[5:7])
    if month < 1 or month > 12:
        return None
    return date(year, month, 1)
