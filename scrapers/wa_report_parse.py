"""Read a Washington DSHS inspection report that already has a text layer.

The forms page (AFHForms / BHForms) posts the month and the PDF address.
The citation count is the number of printed WAC headings the letter
cites, after a duplicated page is left out. A requirement is the parent
section: 388-76 or 388-78 with 5 or 6 digits (388-76-10475,
388-76-101632), 388-78A with 4 to 6 digits (388-78A-2484), 388-112A with
4 digits (388-112A-0400), or another chapter printed as its own heading
(246-215-03351). A suffix after a hyphen or a parenthesis (-2-a, (3)(a))
collapses to that parent. A six-digit section is its own parent, not a
subsection of the five-digit prefix. 388-78 without the A is the OCR form
of these chapters, kept so a duplicate page can still be matched to the
cover list.
One printed heading is one citation row. A heading printed again later,
with its own "This requirement was not met" finding, is another row. A
second not-met line under the same heading is still one row. A later copy
of the same heading whose finding is the same page (exact, or the same
opening on a fax copy) is not another row. When the letter lists the
corrected requirements, that list is a set: a different parsed set is not
a count. The day
is inside the PDF. A scanned page with no text is
left unknown. is_clean is the only count of zero the loader may store: the
letter says "found no deficiencies", and it has no not-met block, no WAC 388-
match, no "does not meet", and no "Consultation:". A consultation the letter
says was not cited is still a parser count of zero; the loader skips that
letter and does not store a visit. The older clean phrases still return zero
from this parser when nothing was cited. A guessed zero is not used for a
file we could not read.
A follow-up letter is not a visit on the follow-up day. The full inspection
date is an earlier day the statement header or two readings of the letter
agree on. A date written next to follow-up wording is the follow-up day.
"Follow up report dated" means the attached statement is itself a follow-up,
so no full inspection date is read. When the letter does not confirm a day,
none is returned.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from datetime import date, datetime


# Adult family home sections are 388-76-10475 or 388-76-101632. Assisted
# living sections are 388-78A-2484 (four digits in the published chapter).
# Training sections are 388-112A-0400. Each of those is its own requirement.
_SECTION_SRC = (
    r"(?:388-112A-\d{4}|388-78A-\d{4,6}|388-7[68]-\d{5,6}|246-\d{3}-\d{5})(?!\d)"
)
_SECTION_RE = re.compile(_SECTION_SRC, re.IGNORECASE)
_WAC_HEADER = re.compile(
    rf"^WAC\s+(?P<code>{_SECTION_SRC})\b(?P<title>.*)$",
    re.IGNORECASE,
)
_NOT_MET = re.compile(r"This requirement was not met", re.IGNORECASE)
_NOT_MET_WORDS = re.compile(r"not\s+met", re.IGNORECASE)
_DOES_NOT_MEET = re.compile(r"\bdoes\s+not\s+meet\b", re.IGNORECASE)
_CONSULTATION = re.compile(r"Consultation\s*:", re.IGNORECASE)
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
# A middle dot or similar mark may split "Licensee" ("Licen·see").
# A date that is not MM/DD/YYYY still does not parse.
_LICENSEE_DATE = re.compile(r"Licen\W{0,2}see\s*:.{0,120}?(\d{2}/\d{2}/\d{4})")
_MMDDYYYY = re.compile(r"\d{2}/\d{2}/\d{4}")
# "Compliance Determination(s) N (Completion Date D1) and M (Completion Date D2)".
# OCR may glue "CompletionDate07/21/2026". Whitespace between the words is optional.
_COMPLIANCE_PAIR = re.compile(
    r"Compliance\s*Determination\s*(?:\(s\)|s)?"
    r"\s*\d+\s*\(\s*Completion\s*Date\s*(\d{2}/\d{2}/\d{4})\s*\)"
    r"\s*and\s+"
    r"\d+\s*\(\s*Completion\s*Date\s*(\d{2}/\d{2}/\d{4})\s*\)",
    re.IGNORECASE,
)
# "388-112A-061 O" is the section 0610. The letter O is the digit zero.
_SECTION_OH = re.compile(
    r"(388-(?:112A|78A|7[68])-\d{2,5})[ \t]+O\b",
    re.IGNORECASE,
)
# A fax page prints the hyphen as a bullet and the digit 8 as B:
# "388-7BA•246B" is 388-78A-2468, "388-78A•24B4" is 388-78A-2484.
_BULLET_AS_HYPHEN = re.compile(r"[•·●]")
_WAC_CHUNK = re.compile(
    r"(388)-([0-9A-Za-z]{2,4})-([0-9A-Za-z]{3,6})(?![0-9A-Za-z])",
)
_DIGIT_FIX = str.maketrans({"B": "8", "b": "8", "O": "0", "o": "0", "I": "1", "l": "1", "S": "5", "s": "5"})
# The opening of a finding. A fax copy and the clean copy of the same page
# match here. Two different findings of the same rule diverge here.
_FINDING_WINDOW = 240
_NEAR_FINDING = 0.97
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
class CitedRow:
    """One printed heading that a not-met line closes.

    ordinal is 1 for the first time that code is printed, then 2, 3, ...
    repeat_identical_block is true on occurrence 2 or later when the
    finding text matches an earlier occurrence of the same code and is at
    least 80 characters. That row is a duplicated page. citation_count
    and the rows a writer stores leave it out.
    finding_key is the normalized opening of the finding, used to see
    that duplicate. It is empty when the row was rebuilt without one.
    """

    code: str
    title: str
    ordinal: int
    repeat_identical_block: bool = False
    finding_key: str = ""


@dataclass(frozen=True)
class WaReport:
    license_digits: str | None
    inspection_date: date | None
    citation_count: int | None
    citations: tuple[tuple[str, str], ...]
    rows: tuple[CitedRow, ...] = ()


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


def _scan_text(text: str) -> str:
    """Lowercase text with the locator boilerplate blanked out, same length."""

    def blank(match: re.Match[str]) -> str:
        return " " * len(match.group(0))

    return _BOILERPLATE.sub(blank, text or "").lower()


def _word_tokens(text: str) -> list[tuple[str, int]]:
    """Letter words and the index just past each word. Digits are not words."""
    return [(match.group(0), match.end()) for match in re.finditer(r"[a-z]+", _scan_text(text))]


def _close_word(token: str, word: str) -> bool:
    """True when token is the phrase word, allowing an OCR miss on longer words.

    Three letters or fewer must match exactly, so "the" is not "all" and
    "for" is not "far". A longer word matches at a difflib ratio of 0.80.
    """
    if len(word) <= 3 or token == word:
        return token == word
    shorter = min(len(token), len(word))
    longer = max(len(token), len(word))
    if shorter * 3 < longer * 2:
        return False
    return difflib.SequenceMatcher(None, token, word).ratio() >= 0.80


def _junk_token(token: str) -> bool:
    """A 1- or 2-letter scrap between phrase words. Punctuation is not a word."""
    return len(token) <= 2


def _fuzzy_end(text: str, phrase: str) -> int | None:
    """Index just past the first fuzzy match of phrase, or None.

    Phrase words must occur in order. One junk token may sit between two
    of them. The scan is one pass over the letter words.
    """
    words = tuple(re.findall(r"[a-z]+", phrase.lower()))
    if not words:
        return None
    tokens = _word_tokens(text)
    limit = len(tokens)
    for start in range(limit):
        if not _close_word(tokens[start][0], words[0]):
            continue
        pos = start + 1
        end = tokens[start][1]
        matched = True
        for word in words[1:]:
            if pos >= limit:
                matched = False
                break
            if _close_word(tokens[pos][0], word):
                end = tokens[pos][1]
                pos += 1
                continue
            if (
                _junk_token(tokens[pos][0])
                and pos + 1 < limit
                and _close_word(tokens[pos + 1][0], word)
            ):
                end = tokens[pos + 1][1]
                pos += 2
                continue
            matched = False
            break
        if matched:
            return end
    return _glued_end(text, phrase)


def _glued_end(text: str, phrase: str) -> int | None:
    """End index of a phrase whose words were printed with no space between them.

    "correctedtheviolations listed intheFull reportdated" still contains
    the letters of "corrected the violations listed in" and of "full report
    dated". A phrase shorter than 12 letters is not matched this way.
    """
    wanted = re.sub(r"[^a-z]", "", phrase.lower())
    if len(wanted) < 12:
        return None
    scan = _scan_text(text)
    letters: list[str] = []
    ends: list[int] = []
    for index, char in enumerate(scan):
        if "a" <= char <= "z":
            letters.append(char)
            ends.append(index + 1)
    found = "".join(letters).find(wanted)
    if found < 0:
        return None
    return ends[found + len(wanted) - 1]


def _fuzzy_has(text: str, phrase: str) -> bool:
    """True when phrase occurs, ignoring case, spacing, and light OCR noise."""
    return _fuzzy_end(text, phrase) is not None


def _has_compliance_pair(text: str) -> bool:
    """True for the two completion dates a wording-B letter prints."""
    return _COMPLIANCE_PAIR.search(text or "") is not None


def is_followup_bundle(text: str) -> bool:
    """A follow-up letter with the earlier Statement of Deficiencies attached.

    The letter says it is a follow-up, and that the deficiencies were
    corrected or names the two completion dates. The same file then has
    the statement: "This requirement was not met", or a statement header
    with a date. Words printed without a space still count. The inspection
    sentence has to be that follow-up, or the letter has to confirm the
    earlier day. A full inspection whose sentence is the statement date is
    not this letter. The generic line "May inspect the
    home to determine if you have corrected all deficiencies" is not this letter.
    """
    body = text or ""
    if not _fuzzy_has(body, "follow-up inspection"):
        return False
    corrected = (
        _fuzzy_has(body, "corrected the violations listed in")
        or _fuzzy_has(
            body,
            "deficiencies for the following licensing laws and regulations were corrected",
        )
        or _has_compliance_pair(body)
    )
    if not corrected:
        return False
    if not (
        _fuzzy_has(body, "This requirement was not met")
        or statement_header_dates(body)
    ):
        return False
    # Real follow-up letters open on the follow-up sentence, or they confirm
    # the earlier day. Glued words can match the phrases while the sentence
    # the parser reads is the full inspection on the statement header.
    if sentence_is_followup(body) or followup_full_inspection_date(body) is not None:
        return True
    sentence = inspection_sentence_date(body)
    if sentence is not None and sentence in statement_header_dates(body):
        return False
    return True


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


def sentence_is_followup(text: str) -> bool:
    """True when the inspection sentence is the follow-up day.

    "follow-up inspection" sits within 80 characters before "of your".
    That date is not the full inspection, and it is not stored.
    """
    body = text or ""
    match = _INSPECTION_SENTENCE.search(body)
    if match is None:
        return False
    of_your = re.search(r"of your", match.group(0), re.IGNORECASE)
    if of_your is None:
        return False
    start = match.start() + of_your.start()
    window = body[max(0, start - 80) : start]
    return _fuzzy_has(window, "follow-up inspection")


def citation_text_unparsed(text: str, citation_count: int | None) -> bool:
    """A not-met block or a WAC 388- code is present, and no citation was counted."""
    if citation_count is not None and citation_count > 0:
        return False
    body = text or ""
    return bool(_NOT_MET.search(body) or _WAC_388.search(body))


# OCR often reads the SOD header as "VAC". Only the follow-up path uses this.
_SOD_HEADER = re.compile(
    rf"^[WV]AC\s+(?P<code>{_SECTION_SRC})\b(?P<title>.*)$",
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


def _date_after_phrase(text: str, phrase: str) -> date | None:
    """The MM/DD/YYYY printed just after a fuzzy phrase, or None."""
    end = _fuzzy_end(text, phrase)
    if end is None:
        return None
    match = _MMDDYYYY.search((text or "")[end : end + 48])
    if match is None:
        return None
    return _parse_us_date(match.group(0))


def _other_completion_date(text: str, followup_day: date | None) -> date | None:
    """The completion date in the pair that is not the follow-up sentence.

    The letter prints two completion dates. One of them is the follow-up
    day. The other is the earlier inspection. If neither, or both, differ
    from that day, there is no single date to read.
    """
    match = _COMPLIANCE_PAIR.search(text or "")
    if match is None:
        return None
    left = _parse_us_date(match.group(1))
    right = _parse_us_date(match.group(2))
    others = [item for item in (left, right) if item is not None and item != followup_day]
    if len(others) == 1:
        return others[0]
    return None


def followup_full_inspection_date(text: str) -> date | None:
    """The full inspection day a follow-up letter confirms.

    The date in the follow-up sentence is never returned. "Follow up
    report dated" means the attached statement is itself a follow-up,
    so this file has no full inspection day. Otherwise the letter is
    read three ways: "Full report dated", the other completion date,
    and the statement header. A day is kept when the header carries it
    and the follow-up sentence is a different day, or when two of those
    readings agree. When the header date did not survive OCR, the other
    completion date is kept: it is the day the letter prints, and the
    follow-up sentence is the other completion date.
    """
    body = text or ""
    if _fuzzy_has(body, "follow up report dated"):
        return None
    followup_day = inspection_sentence_date(body)
    full = _date_after_phrase(body, "full report dated")
    pair = _other_completion_date(body, followup_day)
    headers = statement_header_dates(body)
    banned = {followup_day} if followup_day is not None else set()
    remaining = headers - banned
    header_one = next(iter(remaining)) if len(remaining) == 1 else None

    def agreed(candidate: date | None) -> bool:
        if candidate is None or candidate in banned:
            return False
        # The header confirms a day only once the follow-up sentence is known,
        # so a lone licensee line is not used as the inspection date.
        if candidate in headers and followup_day is not None:
            return True
        return (full, pair, header_one).count(candidate) >= 2

    for candidate in (full, pair, header_one):
        if agreed(candidate):
            return candidate
    if full is None and pair is not None and not headers:
        return pair
    return None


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


# Later SOD pages often OCR as "@ WAC", "(3)wac", "aD IAC", or "G)me 388-76-".
# The code has to sit at the start of the line. A mention later in a sentence
# is a cross-reference, not a heading.
_LOOSE_HEADER = re.compile(
    rf"^(?P<prefix>.{{0,16}}?)(?:[WVI]AC\s+)?(?P<code>{_SECTION_SRC})\b(?P<title>.*)$",
    re.IGNORECASE,
)
_TITLE_WORDS = re.compile(r"[A-Za-z]{3,}")
_COVER_LIST = re.compile(
    r"deficiencies for the following licensing laws and regulations were\s+"
    r"corrected\s*:\s*(.{0,1800}?)(?:The Department staff|If you have any questions|Sincerely)",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True)
class CitationCrossCheck:
    """Distinct parent sections, or the reason a count must not be stored.

    cover is None when the letter has no corrected-requirements list.
    sections is None when the parsed set must not be written.
    rows is every printed heading in order, including a repeated heading.
    A mismatched count is not stored: reason is set, and the loader does
    not write those rows. The rows stay on the result so a second read can
    keep a repeated heading's ordinal.
    """

    sections: tuple[str, ...] | None
    titles: tuple[tuple[str, str], ...]
    reason: str | None
    parsed: tuple[str, ...]
    cover: tuple[str, ...] | None
    rows: tuple[CitedRow, ...] = ()


def _canonical_section(raw: str) -> str:
    """388-112a-0400 and 388-78a-2484 use the chapter's capital letter."""

    def _upper(match: re.Match[str]) -> str:
        return match.group(1) + match.group(2).upper()

    return re.sub(r"(\d)([A-Za-z])", _upper, raw)


def _parent_of(token: str) -> str | None:
    """The parent section. A suffix splits only at a hyphen or a parenthesis.

    388-76-101632-1 is 388-76-101632. 388-76-10475-2-d and 388-76-10475(3)(a)
    are 388-76-10475. 101632 is not trimmed back to 10163.
    """
    match = _SECTION_RE.search(token or "")
    if not match:
        return None
    return _canonical_section(match.group(0))


def _section_number(code: str) -> str:
    match = re.search(r"-(\d+)$", code or "")
    return match.group(1) if match else ""


def _one_digit_apart(left: str, right: str) -> bool:
    return len(left) == len(right) and sum(a != b for a, b in zip(left, right)) == 1


def _near_duplicate(left: str, right: str) -> bool:
    """One OCR digit. A 6-digit section is not a twin of its 5-digit prefix."""
    longer = _section_number(left)
    shorter = _section_number(right)
    if len(shorter) > len(longer):
        longer, shorter = shorter, longer
    if shorter and longer != shorter and longer.startswith(shorter):
        return False
    return _one_digit_apart(left, right)


def _title_letters(title: str) -> str:
    return re.sub(r"[^a-z]", "", (title or "").lower())[:42]


def _titles_near(left: str, right: str) -> bool:
    """True when two headings are the same sentence with an OCR miss."""
    a = _title_letters(left)
    b = _title_letters(right)
    if len(a) < 18 or len(b) < 18:
        return False
    return sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b)) <= 2


def _repair_wac_chunk(match: re.Match[str]) -> str:
    """Turn a fax OCR of a 388 section back into the printed section."""
    chapter, mid, tail = match.group(1), match.group(2), match.group(3)
    if mid[-1:].upper() == "A" and len(mid) > 1:
        mid_fixed = mid[:-1].translate(_DIGIT_FIX) + "A"
    else:
        mid_fixed = mid.translate(_DIGIT_FIX)
    repaired = f"{chapter}-{mid_fixed}-{tail.translate(_DIGIT_FIX)}"
    if _SECTION_RE.fullmatch(repaired):
        return repaired
    return match.group(0)


def _repair_section_ocr(text: str) -> str:
    """Put a fax-garbled section code back into a form the heading parser accepts.

    The last 0 of a section is sometimes the letter O. A bullet stands in
    for the hyphen, and B stands in for 8, so 388-7BA•246B is 388-78A-2468.
    """
    repaired = _BULLET_AS_HYPHEN.sub("-", text or "")
    repaired = _SECTION_OH.sub(lambda match: match.group(1) + "0", repaired)
    return _WAC_CHUNK.sub(_repair_wac_chunk, repaired)


def _cover_blob(text: str) -> str | None:
    match = _COVER_LIST.search(_repair_section_ocr(text or ""))
    if match is None:
        return None
    # A slash standing in for the 7 of 388-76 ("388-/6") is read back as 7.
    # A slash inserted in front of 76 ("388-/76") is removed after that, so
    # the repair does not become 388-776.
    blob = re.sub(r"-/+", "-7", match.group(1))
    blob = blob.replace("388-776-", "388-76-")
    return re.sub(r"\s+", "", blob)


def cover_letter_sections(text: str) -> frozenset[str] | None:
    """Parent sections in "deficiencies for the following ... were corrected:".

    None when that sentence is not in the letter. The same parent rule as the
    body. A bare 5- or 6-digit number, with no chapter printed, is an adult
    family home section (388-76). 388-112A and 388-78A are printed with the
    chapter. A number that is already the tail of a full section id is not
    counted a second time.
    """
    blob = _cover_blob(text)
    if blob is None:
        return None
    found: set[str] = set()
    spans: list[tuple[int, int]] = []
    for match in _SECTION_RE.finditer(blob):
        parent = _parent_of(match.group(0))
        if parent is None:
            continue
        found.add(parent)
        spans.append((match.start(), match.end()))
    for match in re.finditer(r"(?<!\d)(\d{5,6})(?!\d)", blob):
        if any(start <= match.start() < end for start, end in spans):
            continue
        found.add(f"388-76-{match.group(1)}")
    return frozenset(found)


def _is_heading(match: re.Match[str]) -> bool:
    """A heading has a title. A bare code, or a comma-separated cover list, does not."""
    title = (match.group("title") or "").strip()
    if _SECTION_RE.search(title):
        return False
    if _TITLE_WORDS.search(title) is None:
        return False
    return True


def _heading_from_line(
    line: str,
    header: re.Pattern[str],
) -> tuple[str, str] | None:
    """The parent section and title when this line is a printed heading.

    "See WAC ..." at the start of a line is a cross-reference. A bare code,
    a comma-separated list, and a code mentioned later in a sentence are
    not headings. The line is already OCR-repaired.
    """
    if re.match(r"see\b", line, re.IGNORECASE):
        return None
    match = header.match(line)
    if match is None or not _is_heading(match):
        return None
    # A wrapped sentence ("with WAC 388-78A-2600") is not a heading. OCR
    # junk in front of a real heading is symbols and one- or two-letter
    # scraps ("@ ", "(3)", "aD ", "G)me "), not a word.
    prefix = match.groupdict().get("prefix") or ""
    if re.search(r"[A-Za-z]{4,}", prefix):
        return None
    parent = _parent_of(match.group("code"))
    if parent is None:
        return None
    return parent, match.group("title").strip()[:300]


def _headings_before_not_met(
    text: str,
    header: re.Pattern[str],
) -> list[tuple[str, str]]:
    """Every heading since the previous not-met line, when this line is one.

    Several requirements are printed, then one "This requirement was not met"
    closes the group. A cross-reference inside a sentence is not a heading,
    so it is not part of the group.
    """
    pending: list[tuple[str, str]] = []
    cited: list[tuple[str, str]] = []
    for raw in (text or "").splitlines():
        line = _repair_section_ocr(raw.strip())
        heading = _heading_from_line(line, header)
        if heading is not None:
            pending.append(heading)
            continue
        if pending and _NOT_MET.search(line):
            cited.extend(pending)
            pending = []
    return cited


def _not_met_parents(text: str) -> list[tuple[str, str]]:
    """Not-met headers as parent sections, including a short OCR prefix."""
    return _headings_before_not_met(text, _LOOSE_HEADER)


def cross_check_citations(text: str) -> CitationCrossCheck:
    """Parent sections cited as not met, checked against the cover list.

    A one-digit OCR twin is rewritten to the cover-list spelling when that
    spelling is the only one it can be. Two headings of the same sentence
    are one section. Two different sentences that the cover lists separately
    stay two sections even when their numbers differ by one digit. The count
    is not returned when the parsed set and the cover list disagree, or when
    a same-sentence one-digit pair has no cover list to choose from.
    """
    cover = cover_letter_sections(text)
    rewritten: list[tuple[str, str, str]] = []
    for code, title, finding in _cited_heading_blocks(text, _LOOSE_HEADER):
        if cover is not None and code not in cover:
            near = [other for other in cover if _near_duplicate(code, other)]
            if len(near) == 1:
                code = near[0]
        rewritten.append((code, title, finding))
    items: list[tuple[str, str, str]] = []
    for code, title, finding in rewritten:
        if cover is not None and code not in cover:
            same_sentence = any(
                _titles_near(title, other_title) and other in cover
                for other, other_title, _finding in rewritten
            )
            if same_sentence:
                continue
        items.append((code, title, finding))
    seen: set[str] = set()
    ordered: list[str] = []
    titles: dict[str, str] = {}
    for code, title, _finding in items:
        if code in seen:
            continue
        seen.add(code)
        ordered.append(code)
        titles[code] = title
    unresolved = False
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            if _near_duplicate(left, right) and _titles_near(titles[left], titles[right]):
                unresolved = True
    cover_tuple = None if cover is None else tuple(sorted(cover))
    parsed = tuple(ordered)
    paired = tuple((code, titles[code]) for code in ordered)
    built = _rows_from_blocks(items)
    if unresolved or (cover is not None and set(ordered) != cover):
        return CitationCrossCheck(None, paired, "citation_count_mismatch", parsed, cover_tuple, built)
    return CitationCrossCheck(parsed, paired, None, parsed, cover_tuple, built)


def statement_header_dates(text: str) -> frozenset[date]:
    """Dates printed on the Statement of Deficiencies licensee line.

    That line is the statement's own header date. A mark inside the word
    Licensee still counts. A spaced OCR miss ("08/1 4/2025") does not parse.
    A later clean copy of the same page can.
    """
    heading = _SOD_HEADING.search(text or "")
    if heading is None:
        return frozenset()
    found: set[date] = set()
    for match in _LICENSEE_DATE.finditer((text or "")[heading.start() :]):
        parsed = _parse_us_date(match.group(1))
        if parsed is not None:
            found.add(parsed)
    return frozenset(found)


def supplement_missing_sections(
    primary: CitationCrossCheck,
    extra_text: str,
) -> CitationCrossCheck:
    """Add a cover-list section the first read missed when a second read found it.

    Used when ocrmypdf drops a heading that the 300 dpi render still has.
    A code the cover does not list is not added. The result is stored only
    when the combined set is the cover set.
    """
    if primary.cover is None or not (set(primary.parsed) < set(primary.cover)):
        return primary
    extra = cross_check_citations(extra_text)
    titles = {code: title for code, title in primary.titles}
    ordered = list(primary.parsed)
    seen = set(ordered)
    carried = list(primary.rows)
    if not carried:
        # The first read built no rows. Those sections are ordinal 1. A
        # section the second read adds below is the first time that code
        # appears, so it is ordinal 1 too. A repeated heading keeps the
        # ordinal already on primary.rows.
        carried = [
            CitedRow(f"WAC {code}", titles.get(code, ""), 1) for code in primary.parsed
        ]
    for code, title in (*extra.titles, *((code, "") for code in extra.parsed)):
        if code not in set(primary.cover) or code in seen:
            continue
        seen.add(code)
        ordered.append(code)
        titles.setdefault(code, title)
        carried.append(CitedRow(f"WAC {code}", title, 1))
    cover = primary.cover
    paired = tuple((code, titles.get(code, "")) for code in ordered)
    unresolved = False
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            if _near_duplicate(left, right) and _titles_near(titles.get(left, ""), titles.get(right, "")):
                unresolved = True
    if unresolved or set(ordered) != set(cover):
        return CitationCrossCheck(
            None, paired, "citation_count_mismatch", tuple(ordered), cover, tuple(carried)
        )
    return CitationCrossCheck(tuple(ordered), paired, None, tuple(ordered), cover, tuple(carried))


def _normalize_finding(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def _finding_key(text: str) -> str:
    """The opening of a finding. Two copies of one page share it."""
    return _normalize_finding(text)[:_FINDING_WINDOW]


_FINDING_WORDS = re.compile(r"[a-z]{5,}")
# Boilerplate every not-met line shares. It does not show that two
# findings are the same page.
_FINDING_STOP = frozenset(
    {
        "based",
        "interview",
        "record",
        "review",
        "adult",
        "family",
        "failed",
        "ensure",
        "required",
        "requirement",
        "evidenced",
        "residents",
        "resident",
        "staff",
        "assisted",
        "living",
        "facility",
    }
)


def _finding_words(text: str) -> set[str]:
    return {word for word in _FINDING_WORDS.findall(text) if word not in _FINDING_STOP}


def _word_containment(left: str, right: str) -> float:
    """Share of the shorter finding's words that also appear in the longer one."""
    left_words = _finding_words(left)
    right_words = _finding_words(right)
    if not left_words or not right_words:
        return 0.0
    smaller, larger = (left_words, right_words) if len(left_words) <= len(right_words) else (right_words, left_words)
    return len(smaller & larger) / len(smaller)


def _garbled_title(left: str, right: str) -> bool:
    """True when one heading is a short OCR fragment of the other.

    A fax page reads "Assessi" where the clean page reads "Assessment
    Updates required." Two different findings of one rule do not do that:
    they print the same full heading.
    """
    left_letters = re.sub(r"[^a-z]", "", (left or "").lower())
    right_letters = re.sub(r"[^a-z]", "", (right or "").lower())
    if len(left_letters) > len(right_letters):
        left_letters, right_letters = right_letters, left_letters
    if len(left_letters) < 6 or len(left_letters) > len(right_letters) * 0.75:
        return False
    opening = right_letters[: len(left_letters)]
    return difflib.SequenceMatcher(None, left_letters, opening).ratio() >= 0.8


def _same_finding(left: str, right: str, left_title: str = "", right_title: str = "") -> bool:
    """True when two findings are the same page, not two different failures.

    An exact copy of at least 80 characters is the same page. A fax copy
    and the clean copy match on the opening, or the fax heading is a
    fragment of the clean heading and the two findings still share their
    words. A shorter note is not evidence of a duplicated page. Two
    findings that print the same full heading and then describe different
    failures are not the same page.
    """
    if len(left) < 80 or len(right) < 80:
        return False
    if left == right:
        return True
    # "finding 0001" and "finding 0002" are two failures. A fax copy changes
    # letters, not just the digits.
    left_letters = re.sub(r"[^a-z]", "", left)
    right_letters = re.sub(r"[^a-z]", "", right)
    if left_letters == right_letters:
        return False
    window = min(len(left), len(right), _FINDING_WINDOW)
    if window < 80:
        return False
    ratio = difflib.SequenceMatcher(None, left[:window], right[:window]).ratio()
    if ratio >= _NEAR_FINDING:
        return True
    if _garbled_title(left_title, right_title) and ratio >= 0.45:
        return True
    left_letters = re.sub(r"[^a-z]", "", (left_title or "").lower())
    right_letters = re.sub(r"[^a-z]", "", (right_title or "").lower())
    title_ratio = (
        difflib.SequenceMatcher(None, left_letters, right_letters).ratio()
        if left_letters and right_letters
        else 0.0
    )
    same_heading = (
        left_letters == right_letters
        or _titles_near(left_title, right_title)
        or title_ratio >= 0.9
    )
    return bool(same_heading and _word_containment(left, right) >= 0.72)


def _rows_from_blocks(blocks: list[tuple[str, str, str]]) -> tuple[CitedRow, ...]:
    """Number each code in print order and mark a duplicated page.

    The first occurrence is ordinal 1. Occurrence N >= 2 is
    repeat_identical_block when its finding is the same page as an earlier
    occurrence of that code. The row stays in the list so a caller can see
    the flag. rows_to_store leaves it out and renumbers what remains.
    """
    counts: dict[str, int] = {}
    seen_findings: dict[str, list[tuple[str, str]]] = {}
    rows: list[CitedRow] = []
    for code, title, finding in blocks:
        label = f"WAC {code}"
        counts[label] = counts.get(label, 0) + 1
        ordinal = counts[label]
        key = _finding_key(finding)
        earlier = seen_findings.setdefault(label, [])
        repeat = ordinal >= 2 and any(
            _same_finding(key, prev_key, title, prev_title) for prev_title, prev_key in earlier
        )
        earlier.append((title, key))
        rows.append(CitedRow(label, title, ordinal, repeat, key))
    return tuple(rows)


def rows_to_store(rows: tuple[CitedRow, ...] | list[CitedRow]) -> tuple[CitedRow, ...]:
    """The rows a writer inserts. A duplicated page is not one of them.

    Ordinals are assigned again over the rows that remain, so the second
    real finding of a code is :2 even when a fax copy sat between them.
    """
    counts: dict[str, int] = {}
    stored: list[CitedRow] = []
    for row in rows:
        if row.repeat_identical_block:
            continue
        counts[row.code] = counts.get(row.code, 0) + 1
        stored.append(CitedRow(row.code, row.title, counts[row.code], False, row.finding_key))
    return tuple(stored)


def ordinals_backed_by_headings(
    report_text: str | None,
    code_labels: list[str],
) -> list[int]:
    """Ordinal for each model code, or 0 when that copy is not a printed heading.

    The first time a code is listed, the ordinal is 1. A later copy is 2,
    3, ... only when the printed report has that many headings with their
    own findings. A duplicated page does not count. With no report text, a
    repeated code is not a second row.
    """
    allowed: dict[str, int] | None
    if report_text is None:
        allowed = None
    else:
        allowed = {}
        for row in rows_to_store(_cited_rows(report_text)):
            allowed[row.code] = allowed.get(row.code, 0) + 1
    seen: dict[str, int] = {}
    ordinals: list[int] = []
    for raw in code_labels:
        label = raw.strip()
        if label.upper().startswith("WAC "):
            label = "WAC " + label[4:].strip()
        elif label and not label.startswith("__wa_"):
            label = "WAC " + label
        seen[label] = seen.get(label, 0) + 1
        number = seen[label]
        if number == 1 or label.startswith("__wa_"):
            ordinals.append(number)
            continue
        if allowed is not None and number <= allowed.get(label, 0):
            ordinals.append(number)
        else:
            ordinals.append(0)
    return ordinals


def _cited_heading_blocks(
    text: str,
    header: re.Pattern[str],
) -> list[tuple[str, str, str]]:
    """Each cited heading and the finding that closes it.

    The finding is the lines from that heading's "This requirement was not
    met" line up to, but not including, the next heading. Several headings
    closed by one not-met line share that finding. A second not-met line
    under the same heading stays inside the finding and is not a new row.
    """
    pending: list[tuple[str, str]] = []
    closed: list[tuple[str, str]] = []
    finding_lines: list[str] = []
    results: list[tuple[str, str, str]] = []

    def flush_finding() -> None:
        nonlocal closed, finding_lines
        if not closed:
            return
        finding = "\n".join(finding_lines)
        for code, title in closed:
            results.append((code, title, finding))
        closed = []
        finding_lines = []

    for raw in (text or "").splitlines():
        line = _repair_section_ocr(raw.strip())
        heading = _heading_from_line(line, header)
        if heading is not None:
            flush_finding()
            pending.append(heading)
            continue
        if pending and _NOT_MET.search(line):
            flush_finding()
            closed = list(pending)
            pending = []
            finding_lines = [line]
            continue
        if closed:
            finding_lines.append(line)
    flush_finding()
    return results


def _cited_rows(
    text: str,
    header: re.Pattern[str] | None = None,
) -> tuple[CitedRow, ...]:
    """Every cited heading in print order, with an ordinal per code.

    repeat_identical_block is set on occurrence N >= 2 when its finding is
    the same page as an earlier occurrence of that code: the normalized
    opening matches, and it is at least 80 characters. That is a duplicate
    page, including a fax copy of a page the report also prints cleanly.
    The flagged row stays in this tuple. citation_count and rows_to_store
    leave it out.
    """
    return _rows_from_blocks(_cited_heading_blocks(text, header or _WAC_HEADER))


def _cited_wacs(
    text: str,
    header: re.Pattern[str] | None = None,
) -> tuple[tuple[str, str], ...]:
    """Every cited heading in print order. A repeated code is kept."""
    return tuple((row.code, row.title) for row in _cited_rows(text, header))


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
    """Date, license, and cited-heading count. Count is None when unread.

    citation_count leaves out a duplicated page. rows still includes that
    page, with repeat_identical_block set, so a caller can see why it was
    not counted.
    """
    rows = _cited_rows(text or "")
    citations = tuple((row.code, row.title) for row in rows)
    stored = rows_to_store(rows)
    counted = tuple((row.code, row.title) for row in stored) if rows else citations
    return WaReport(
        license_digits=_license(text or ""),
        inspection_date=_inspection_date(text or ""),
        citation_count=_count(text or "", counted),
        citations=citations,
        rows=rows,
    )


def posted_month_date(posted_month: str | None) -> date | None:
    """DSHS labels a report with a month. The stored day is the first of that month."""
    if not posted_month or not re.fullmatch(r"\d{4}-\d{2}", posted_month):
        return None
    year, month = int(posted_month[:4]), int(posted_month[5:7])
    if month < 1 or month > 12:
        return None
    return date(year, month, 1)
