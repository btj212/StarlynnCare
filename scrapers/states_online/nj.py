"""New Jersey: assisted living residences, comprehensive personal care homes,
residential dementia care homes and residential health care in a campus.

The Department of Health publishes:
  * All_LTC.xlsx: every licensed long-term care facility, with its bed count.
  * A routine and a complaint inspection list for each home, covering the last
    five years. One survey is often on both lists.
  * Each survey's Statement of Deficiencies as a PDF.

Under each tag the report prints the rule, then "This REQUIREMENT is not met as
evidenced by:", then what the surveyor found. The state covers parts of the
findings before it publishes them, and prints "NJ Exec Order 26.4b1" in the gap.
Some reports are scans with no text. Those keep their date and link only.
"""

from __future__ import annotations

import html
import io
import re
import subprocess
import tempfile
from datetime import date, datetime
from statistics import median
from typing import Any, NamedTuple

from bs4 import BeautifulSoup

from new_state_records import Citation, Home, Visit
from state_source import SourceError, StateSource

AGENCY = "NJ-DOH"
MIN_GAP_S = 2.5

SITE = "https://healthapps.nj.gov/facilities/"
ROSTER = f"{SITE}documents2/All_LTC.xlsx"

# The workbook's type, and the name of one such home. Assisted living programs are
# left out: they are a service inside ordinary apartment buildings and have no beds.
TYPES = {
    "ASSISTED LIVING RESIDENCE": "Assisted Living Residence",
    "COMPREHENSIVE PERSONAL CARE HOME": "Comprehensive Personal Care Home",
    "RESIDENTIAL DEMENTIA CARE HOME": "Residential Dementia Care Home",
    "RESIDENTIAL HEALTH CARE in a LONG-TERM CARE FACILITY": "Residential Health Care Facility",
}
DEMENTIA = "Residential Dementia Care Home"
MEMORY_CARE_SOURCE = "New Jersey Department of Health facility list: licensed as a Residential Dementia Care Home"

# In place of the state's label, and in place of a gap that has none.
WITHHELD = "[withheld by the state]"
BLANK = "[blank in the state's copy]"

Word = tuple[float, float, float, float, str]  # left, top, right, bottom, text
Line = tuple[float, float, str]  # left, top, text of the whole line


# ---------------------------------------------------------------- roster

_SMALL = {"at", "of", "and", "the", "in", "on", "for"}
_CAPITALS = {"LLC", "LP", "II", "III", "NJ", "N", "J", "S"}
_BUSINESS = re.compile(
    r"\b(?:LLC|L\.L\.C|INC|CORP|CORPORATION|LP|L\.P|LTD|LLP|COMPANY|TRUST|FOUNDATION|ASSOCIATES|ASSOCIATION|PARTNERS|GROUP"
    r"|HOMES?|LIVING|CARE|VILLAGE|MANOR|CENTER|RESIDENCES?|SENIOR|OPERATIONS?|COMMUNIT(?:Y|IES)|CHURCH|HOUSE|ESTATES"
    r"|GARDENS|SERVICES|MANAGEMENT|COUNTY|STATE|HEALTH\w*)\b",
    re.I,
)


def display_name(text: str) -> str:
    """"VILLAS, THE" as "The Villas". The state's own pages show names in this case too."""
    text = re.sub(r"^(.+), THE$", r"The \1", " ".join(text.split()), flags=re.I)
    words = []
    for number, word in enumerate(text.split(" ")):
        bare = word.strip(",.()").upper()
        if bare in _CAPITALS:
            words.append(word.upper())
        elif number and bare.lower() in _SMALL:
            words.append(word.lower())
        else:
            words.append(re.sub(r"[A-Za-z]+(?:['’][A-Za-z]+)?", lambda m: m[0].capitalize(), word))
    return " ".join(words)


def parse_roster(body: bytes) -> list[Home]:
    import openpyxl

    sheet = openpyxl.load_workbook(io.BytesIO(body), read_only=True).worksheets[0]
    rows = list(sheet.iter_rows(values_only=True))
    needed = {"FACILITY_TYPE", "FacID", "LIC#", "LICENSED_NAME", "ADDRESS", "FAC_CITY", "ZIP", "Lic_Expires", "Lic_Beds_Slots"}
    if not rows or not needed <= set(rows[0]):
        raise SourceError("the facility workbook has other columns")
    listed = [dict(zip(rows[0], row)) for row in rows[1:]]
    homes = [roster_home(row) for row in listed if row["FACILITY_TYPE"] in TYPES]
    if {home.facility_type for home in homes} != set(TYPES.values()):
        raise SourceError("the facility workbook lacks one of the home types")
    return sorted(homes, key=lambda home: -(home.beds or 0))


def roster_home(row: dict[str, Any]) -> Home:
    item = str(row["FacID"]).strip()
    name = str(row["LICENSED_NAME"]).strip().removesuffix(f"({item})").strip()
    kind = TYPES[row["FACILITY_TYPE"]]
    lines = list(dict.fromkeys(line.strip() for line in str(row["ADDRESS"]).split("\n")))
    owner = str(row.get("LICENSED_OWNER") or "").strip()
    expires = row["Lic_Expires"]

    def point(key: str) -> float | None:
        value = float(row.get(key) or 0)
        return value or None

    return Home(
        external_id=item,
        name=display_name(name),
        street=display_name(", ".join(lines[:-1])) or None,
        city=display_name(str(row["FAC_CITY"])),
        zip=str(row["ZIP"]).strip()[:5],
        county=display_name(str(row.get("COUNTY") or "")) or None,
        phone=str(row.get("TELEPHONE") or "").strip() or None,
        beds=int(row["Lic_Beds_Slots"] or 0) or None,
        facility_type=kind,
        license_type=kind,
        license_number=str(row["LIC#"]).strip().upper(),
        # The workbook holds licensed facilities only and has no status column.
        license_status="LICENSED",
        license_expiration=expires.date() if isinstance(expires, datetime) else None,
        operator_name=display_name(owner) if _BUSINESS.search(owner) else None,
        latitude=point("LAT"),
        longitude=point("LNG"),
        source_url=f"{SITE}fsFacilityDetails.aspx?item={item}",
        memory_care=kind == DEMENTIA,
        memory_care_source=MEMORY_CARE_SOURCE if kind == DEMENTIA else None,
    )


def roster(source: StateSource) -> list[Home]:
    return parse_roster(source.fetch(ROSTER))


# ---------------------------------------------------------------- survey lists

NO_INFORMATION = "No information available for this facility"


def parse_list(page: str, kind: str, home: Home) -> list[tuple[date, str]]:
    """(date, survey id) of each survey on a routine or a complaint list.

    The heading isn't compared with the home's name: after a home is renamed the
    site keeps the old name for a while. Every row's link carries the facility id.
    """
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#main_table")
    text = content.get_text(" ", strip=True) if content else ""
    if not text.startswith(f"{kind} Inspection Details for"):
        raise SourceError(f"the {kind.lower()} list of {home.external_id} is another page")
    surveys = []
    for link in content.select("a[href*='survey-id=']"):
        found = re.search(r"survey-id=([A-Za-z0-9]+)\.pdf&(?:amp;)?facid=(\w+)", link["href"])
        cells = [cell.get_text(" ", strip=True) for cell in link.find_parent("tr").find_all("td", recursive=False)]
        if not found or found[2] != home.external_id or not re.fullmatch(r"\d\d/\d\d/\d{4}", cells[0]):
            raise SourceError(f"survey row not understood: {cells[:2]}")
        surveys.append((datetime.strptime(cells[0], "%m/%d/%Y").date(), found[1]))
    # The state prints either line for a home it posts no survey for. It's not a clean record.
    if not surveys and "No deficiencies cited during this period" not in text and NO_INFORMATION not in text:
        raise SourceError(f"the {kind.lower()} list of {home.external_id} has no surveys and doesn't say so")
    return surveys


# ---------------------------------------------------------------- PDF text


def pdf_pages(body: bytes) -> list[list[Word]]:
    """Words with their place on each page, in points from the top left."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as file:
        file.write(body)
        file.flush()
        done = subprocess.run(["pdftotext", "-bbox", file.name, "-"], capture_output=True, timeout=120, check=False)
    if done.returncode:
        raise SourceError(f"pdftotext failed: {done.stderr.decode('utf-8', 'replace')[:120]}")
    pages = []
    for page in re.findall(r"<page [^>]*>(.*?)</page>", done.stdout.decode("utf-8", "replace"), re.S):
        found = re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', page)
        words = [(*map(float, place), html.unescape(text)) for *place, text in found]
        # The newer form repeats each tag as a mark one point high.
        pages.append([word for word in words if word[3] - word[1] > 2])
    return pages


# "NJ Exec Order 26.4b1", "NJ Ex Order 26. 4B1" and the same cut short to fit its gap.
_LABEL_WORD = re.compile(r"^(?:NJ|§|ex|exe|exec|or|ord|orde|order|26\.?|2|(?:26\.?)?[\[(]?4[\])]?[\[(]?b?[\])]?[\[(]?1?[\])]?)$", re.I)


def split_labels(words: list[Word]) -> tuple[list[Word], list[Word]]:
    """The report's own words, and one mark for each label the state put over a gap.

    A label is set in its own size, so its words share a top and a height. In a
    narrow gap it takes two rows, which are put back together here.
    """
    size = median([bottom - top for _, top, _, bottom, _ in words]) if words else 0
    kept: list[Word] = []
    pieces: list[Word] = []
    for word in words:
        other_size = abs(word[3] - word[1] - size) > 0.3
        is_label = (other_size and _LABEL_WORD.match(word[4])) or re.match(r"26\. ?4[(]?b", word[4], re.I)
        (pieces if is_label else kept).append(word)
    labels: list[Word] = []
    for left, top, right, bottom, text in sorted(pieces, key=lambda word: (word[1], word[0])):
        for number, (left0, top0, right0, bottom0, _) in enumerate(labels):
            beside = text != "NJ" and abs(bottom - bottom0) < 0.2 and -1 < left - right0 < 8
            below = text != "NJ" and abs(left - left0) < 12 and 0 < top - top0 < 1.6 * (bottom - top)
            if beside or below:
                labels[number] = (left0, top0, max(right, right0), bottom, WITHHELD)
                break
        else:
            labels.append((left, top, right, bottom, WITHHELD))
    return kept, labels


def place_label(rows: list[list[Word]], label: Word) -> None:
    """A label sits a little above or below the line whose gap it covers."""
    middle = (label[1] + label[3]) / 2

    def rank(row: list[Word]) -> tuple[bool, float]:
        covered = sum(max(0.0, min(word[2], label[2]) - max(word[0], label[0])) for word in row)
        return covered > 4, abs((row[0][1] + row[0][3]) / 2 - middle)

    near = min((row for row in rows if rank(row)[1] < 9), key=rank, default=None)
    if near is not None and (not rank(near)[0] or rank(near)[1] < 4):
        near.append(label)
    else:
        rows.append([(label[0], middle - 5.5, label[2], middle + 5.5, WITHHELD)])


def lines_of(words: list[Word]) -> list[Line]:
    """Words joined into lines, top to bottom, with every gap the state left marked."""
    kept, labels = split_labels(words)
    rows: list[list[Word]] = []
    for word in sorted(kept, key=lambda item: (item[1], item[0])):
        if rows and abs(word[1] - rows[-1][0][1]) < 4:
            rows[-1].append(word)
        else:
            rows.append([word])
    for label in labels:
        place_label(rows, label)
    lines = []
    for row in rows:
        top = row[0][1]
        text, end = "", 0.0
        for left, _, right, _, word in sorted(row):
            if text and left - end > 20 and not {word, text[-len(WITHHELD) :]} & {WITHHELD} and not _LIST_MARK.match(text):
                text += f" {BLANK}"
            text = f"{text} {word}".strip()
            end = max(end, right)
        lines.append((min(word[0] for word in row), top, text))
    return sorted(lines, key=lambda line: line[1])


_LIST_MARK = re.compile(r"^(?:[-*•]|\(?\w{1,3}[.)])$")


_LABEL_TEXT = re.compile(
    r"\b(?:NJ ex(?:ec)?\b(?: ord(?:er)?\b)?|ex(?:ec)? order\b)(?: 26\.?)?(?: ?§)?(?: ?[(]?4[)]?[(]?b[)]?[(]?1?[)]?)?"
    rf"|(?<={re.escape(WITHHELD)}) §",
    re.I,
)


def tidy(text: str) -> str:
    text = _LABEL_TEXT.sub(WITHHELD, text)  # a label set in the same size as the text
    text = re.sub(rf"{re.escape(WITHHELD)}(?: {re.escape(WITHHELD)})+", WITHHELD, text)
    return re.sub(r"(?<=[\])]) ([.,;:)])", r"\1", text)


# Left edge of the findings on the form. Indented lines start further in.
TEXT_LEFT = 68.0
_OWN_LINE = re.compile(r"^(?:TYPE OF SURVEY|SURVEY TYPE|C ?#|COMPLAINT ?(?:#|NO|NUM)|CENSUS|SAMPLE(?: SIZE)?\b|SURVEY DATE|DATES? OF SURVEY)", re.I)


def paragraphs(lines: list[Line]) -> str:
    """Lines put back into paragraphs. A gap or an indented line starts a new one."""
    parts: list[str] = []
    last_top = None
    for left, top, text in lines:
        # After a gap at the left edge, a line starts further in but still runs on.
        runs_on = left < TEXT_LEFT + 12 or bool(re.match(r"(?!\(?\w{1,3}[.)])[a-z;:,.)(\[]", text))
        if last_top is not None and top < last_top:  # a new page
            runs_on = runs_on and not re.search(r"[.:]$", parts[-1])
        elif last_top is None or top - last_top > 16:
            runs_on = False
        if runs_on and not _OWN_LINE.match(text):
            parts[-1] += " " + text
        else:
            parts.append(text)
        last_top = top
    return tidy("\n\n".join(parts))


# ---------------------------------------------------------------- people's names

REMOVED = "[name removed]"
# Reports call people Resident #1 and LPN #2. A few use real names.
_TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.? ((?:[A-Z][\w'’-]+ )?[A-Z][\w'’-]+)")
_BEFORE_ROLE = re.compile(
    r"\b([A-Z][a-z'’-]+ (?:[A-Z]\.? )?[A-Z][a-z'’-]+)"
    r"(?=,? (?:(?:the )?[Aa]dministrator|RN|LPN|CHHA|CMA|MD|DO|APN)\b(?! [A-Z]))"
)
_ROLE_WORD = re.compile(
    r"\b(?:the|an?|and|with|by|to|of|for|facility|coordinator|directors?|manager|nurse|nursing|unit|care|assistant|acting"
    r"|interim|new|current|former|licensed|registered|practical|residents?|services|executive|supervisor|owner|staff"
    r"|designee|assisted|living|department|health|medication|aide|wellness|clinical|regional|physician|employee|certified"
    r"|when|on|in|at|during|interview|order)\b",
    re.I,
)


def without_people(text: str) -> str:
    names = {match[1] for match in _TITLED.finditer(text)}
    names |= {match[1] for match in _BEFORE_ROLE.finditer(text) if not _ROLE_WORD.search(match[1])}
    text = _TITLED.sub(REMOVED, text)
    for name in sorted(names, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(name)}\b", REMOVED, text)
    return text


# ---------------------------------------------------------------- one report

_TAG = re.compile(r"^([A-Z]) ?(\d{3,4})\b ?(.*)$")
_NOT_MET = re.compile(r"This (?:licensure )?(?:requirement|rule|regulation|standard|statute) is not met as evidenced\s+by:?", re.I)
_TYPE = re.compile(r"^(?:TYPE OF SURVEY|SURVEY TYPE)\s*:?\s*(.+)$", re.I | re.M)
_DAY = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")


def as_date(text: str) -> date:
    return datetime.strptime(text, "%m/%d/%Y").date()


class Sheet(NamedTuple):
    """One page of a Statement of Deficiencies."""

    words: list[Word]
    start: float  # where the findings begin and end
    end: float
    number: int
    total: int


def form_page(words: list[Word]) -> Sheet | None:
    start = max((top for left, top, _, _, text in words if text == "DEFICIENCY)" and left > 330 and top < 260), default=None)
    # The findings can use the word "sheet" too, so look at the right of the page foot.
    at = next((top for left, top, _, _, text in words if text == "sheet" and top > 400 and left > 450), 0)
    foot = " ".join(word[4] for word in sorted(words) if abs(word[1] - at) < 4)
    sheet = re.search(r"continuation sheet (?:Page )?(\d+) of (\d+)", foot)
    ends = [top for left, top, _, _, text in words if top > 400 and left < 60 and text in ("LABORATORY", "STATE", "Office")]
    if start is None or not sheet or not ends:
        return None
    return Sheet(words, start + 8, min(ends) - 2, int(sheet[1]), int(sheet[2]))


def parse_revisit(words: list[Word]) -> dict[str, Any] | None:
    """A "State Form: Revisit Report": the tags it says were corrected, each with its date."""
    text = " ".join(word[4] for word in words)
    if "REVISIT REPORT" not in text[:400] or "previously reported that have been corrected" not in text:
        return None
    days = [word for word in words if _DAY.fullmatch(word[4])]
    followed = next((as_date(day[4]) for day in days if day[0] < 120 and day[1] > 600), None)
    visited = next((as_date(day[4]) for day in days if day[0] > 400 and day[1] < 130), None)
    corrected = {}
    for left, top, _, _, code in words:
        if re.fullmatch(r"[A-Z]\d{3,4}", code) and top > 150:
            below = [day for day in days if 8 < day[1] - top < 45 and 0 < day[0] - left < 150]
            if below:
                corrected[f"{code[0]}{code[1:].zfill(4)}"] = as_date(min(below, key=lambda day: day[0])[4])
    return {"survey_date": followed, "revisit_date": visited, "corrected": corrected}


def parse_report(body: bytes, survey: str) -> dict[str, Any]:
    """The Statement of Deficiencies for one survey.

    ``kind`` is "form" when every sheet of it was read. Otherwise nothing of its
    findings is kept: "not posted" is the state's own word, "scan" has no text, "partly scanned" lacks some sheets,
    "federal form" is for another licence, and "unreadable" has no readable form in it
    (in some files the letters are stored as the wrong characters).
    """
    if not body.startswith(b"%PDF"):
        said = BeautifulSoup(body, "html.parser").get_text(" ", strip=True)
        if f"The report for this survey ({survey}) is not currently available in electronic format" in said:
            return {"kind": "not posted"}
        raise SourceError(f"report {survey} is another page: {said[-600:-400]!r}")
    pages = pdf_pages(body)
    if not any(len(words) > 10 for words in pages):
        return {"kind": "scan"}
    if any("CENTERS FOR MEDICARE" in " ".join(word[4] for word in words[:80]) for words in pages):
        return {"kind": "federal form"}
    sheets = [sheet for words in pages if (sheet := form_page(words))]
    if not sheets:
        return {"kind": "unreadable"}
    revisits = [found for words in pages if (found := parse_revisit(words))]
    # One file can hold the form twice, or a later visit's form behind it.
    copies: list[list[Sheet]] = []
    for sheet in sheets:
        if not copies or sheet.number <= copies[-1][-1].number:
            copies.append([])
        copies[-1].append(sheet)
    reports = [one for copy in copies if survey in (one := read_form(copy))["events"]]
    if not reports:
        raise SourceError(f"report {survey} prints {sorted({event for copy in copies for event in read_events(copy[0].words)})}")
    whole = [one for one in reports if one["kind"] == "form"]
    if len({tuple(cite.code for cite in one["citations"]) for one in whole}) > 1:
        raise SourceError(f"report {survey} is filed twice with different tags")
    report = (whole or reports)[0]
    report["revisits"] = revisits
    report["attachments"] = len(pages) - len(sheets) - len(revisits)
    return report


def read_form(sheets: list[Sheet]) -> dict[str, Any]:
    first = sheets[0]
    report: dict[str, Any] = {"kind": "form", "comments": "", "citations": [], "events": read_events(first.words)}
    if first.number == 1:
        report.update(parse_header(first))
    if [sheet.number for sheet in sheets] != list(range(1, first.total + 1)):
        # A sheet that is a picture can hold a whole tag, so no count can be given.
        report.update(kind="partly scanned", sheets=f"{len(sheets)} of {first.total}")
        sheets = sheets[:1] if first.number == 1 else []
    sections = read_sections(sheets)
    comments = [paragraphs(lines[1:]) for code, lines in sections if is_comment(code)]
    report["comments"] = without_people("\n\n".join(part for part in comments if part))
    if report["kind"] == "form":
        report["citations"] = [parse_citation(code, lines) for code, lines in sections if not is_comment(code)]
    return report


def is_comment(code: str) -> bool:
    return not code[1:].strip("0")


def read_sections(sheets: list[Sheet]) -> list[tuple[str, list[Line]]]:
    """Each tag with the lines printed under it, over all sheets."""
    sections: list[tuple[str, list[Line]]] = []
    for sheet in sheets:
        band = [word for word in sheet.words if sheet.start < word[1] < sheet.end and word[0] < 282]
        codes = sorted(word for word in band if word[0] < 62)
        expected: str | None = None
        for left, top, text in lines_of([word for word in band if word[0] >= 62]):
            code = "".join(word[4] for word in codes if abs(word[1] - top) < 5).strip("{}")
            if code:
                if not re.fullmatch(r"[A-Z]\d{3,4}", code):
                    raise SourceError(f"report sheet {sheet.number} has an unknown tag {code!r}")
                # Printed "A 310" on the older form and "A0310" on the newer one and on revisit reports.
                code = f"{code[0]}{code[1:].zfill(4)}"
                if text.lower().startswith("continued from"):
                    expected = code  # also printed with nothing under it, or above a tag pushed whole to a new page
                    continue
                sections.append((code, []))
                expected = None
            if not sections or (expected and sections[-1][0] != expected):
                last = sections[-1][0] if sections else "no tag"
                raise SourceError(f"report sheet {sheet.number} goes on under {expected} after {last}: {text[:40]!r}")
            expected = None
            sections[-1][1].append((left, top, text))
    return sections


def read_events(words: list[Word]) -> list[str]:
    """The survey id is at the foot of each sheet."""
    foot = [word[4] for word in words if word[1] > 400 and word[0] > 170 and word[3] - word[1] < 10]
    return [text for text in foot if re.fullmatch(r"[A-Z0-9]{6,10}", text)]


def parse_header(sheet: Sheet) -> dict[str, Any]:
    head = [word for word in sheet.words if 60 < word[1] < sheet.start - 60]
    days = [word[4] for word in head if word[0] > 455 and _DAY.fullmatch(word[4])]
    return {
        # Printed "03A005", or in lower case on some. A few have no digit ("ZRXUPT").
        "home_ids": [
            word[4].upper()
            for word in head
            if 110 < word[0] < 290 and 75 < word[1] < 106 and re.fullmatch(r"[A-Z0-9]{5,10}", word[4], re.I)
        ],
        "date": as_date(days[0]) if days else None,
        "mark": next((word[4] for word in head if word[0] > 480 and word[4] in ("C", "R", "R-C")), None),
    }


def parse_citation(code: str, lines: list[Line]) -> Citation:
    # The title may take two lines. A gap ends it.
    end = 1
    while end < len(lines) and 0 < lines[end][1] - lines[end - 1][1] < 16:
        end += 1
    title = " ".join(text for _, _, text in lines[:end])
    text = paragraphs(lines[end:])
    # The newer form prints the New Jersey rule number on its own line, after "CFR(s):".
    number = re.match(r"CFR\(s\): (.+)(?:\n\n|$)", text)
    if number:
        title, text = f"{number[1]} {title}", text[number.end() :]
    found = _NOT_MET.search(text)
    # Gaps in the rule are only spacing. The state covers nothing there.
    rule = (text[: found.start()].strip() if found else text).replace(f" {BLANK}", "")
    narrative = without_people(text[found.end() :].strip()) if found else None
    return Citation(code=code, description=f"{title}\n\n{rule}".strip(), narrative=narrative or None)


def stated_count(comments: str) -> int | None:
    """0 when a report without tags says the home was in compliance. None when it doesn't say."""
    said = " ".join(comments.split())
    if re.search(r"\bnot\b[^.]{0,20}\bin (?:substantial )?compliance\b", said, re.I):
        return None
    if re.search(r"\bin (?:substantial )?compliance with\b", said, re.I) or re.search(r"\bno deficienc(?:y|ies)\b", said, re.I):
        return 0
    return None


def survey_type(comments: str) -> str | None:
    """The type the surveyor wrote, without unit counts and complaint numbers."""
    found = _TYPE.search(comments)
    if found:
        kind = re.split(r"\s+(?:of (?:an? )?\d|for the|(?:was )?conducted|The facility|#|[A-Z]{2} ?\d{5})|\.\s", found[1])[0].strip(" .,;:#")
        kind = re.sub(r"^an? ", "", kind, flags=re.I)
        if re.fullmatch(r"(?:NJ)? ?\d*", kind):
            return None  # only a complaint number
        if kind.upper().startswith("FIC"):
            return "Focused Infection Control"
        if len(kind) > 90:
            kind = kind[:90].rsplit(" ", 1)[0] + "..."
        return kind.capitalize() if kind.isupper() else kind or None
    if re.search(r"COVID-19 Focused Infection Control Survey", comments, re.I):
        return "COVID-19 Focused Infection Control Survey"
    return None


# ---------------------------------------------------------------- one home


def same_home(printed: list[str], home: Home) -> bool:
    """The form prints the licence number, with or without a leading zero or NJ."""

    def plain(text: str) -> str:
        return text.removeprefix("NJ").lstrip("0")

    own = {plain(home.external_id), plain(home.license_number or "")}
    return any(plain(text) in own for text in printed)


def read_visit(source: StateSource, home: Home, day: date, survey: str, lists: list[str]) -> Visit | None:
    """One survey, or None when its report is another facility's."""
    address = f"{SITE}fssurvey.aspx?survey-id={survey}.pdf&facid={home.external_id}"
    body = source.fetch(address)
    try:
        report = parse_report(body, survey)
    except SourceError as exc:
        raise SourceError(f"{survey}: {exc}") from exc
    complaint = "complaint" in lists
    raw: dict[str, Any] = {"state_lists": lists, "document": report["kind"]}
    visit = Visit(
        event_id=survey,
        visit_date=day,
        visit_type="Complaint inspection" if complaint else "Routine inspection",
        is_complaint=complaint,
        source_url=address,
        raw=raw,
    )
    if report["kind"] == "federal form":
        return None
    if "sheets" in report:
        raw["sheets_with_text"] = report["sheets"]
    if "home_ids" not in report:
        return visit
    if not report["home_ids"]:
        raise SourceError(f"report {survey} prints no facility number")
    if not same_home(report["home_ids"], home):
        print(f"  {home.external_id} {survey}: the report is for {report['home_ids']}")
        return None
    if report["date"] != day:
        raise SourceError(f"report {survey} of {day} prints {report['date']}")
    comments = report["comments"]
    kind = survey_type(comments)
    if kind and complaint and "complaint" not in kind.lower():
        visit.visit_type = f"{kind}; Complaint inspection"  # the form's type, and the list it is on
    elif kind:
        visit.visit_type = kind
    visit.is_complaint = "complaint" in visit.visit_type.lower()
    raw["form_mark"] = report["mark"]
    if report["kind"] != "form":
        return visit
    visit.narrative = comments or None
    visit.citations = report["citations"]
    visit.citation_count = len(visit.citations) or stated_count(comments)
    if any(WITHHELD in (cite.narrative or "") for cite in visit.citations):
        raw["parts_withheld_by_state"] = True
    if report["attachments"] > 0:
        raw["attached_pages"] = report["attachments"]
    add_corrections(visit, report["revisits"])
    return visit


def add_corrections(visit: Visit, revisits: list[dict[str, Any]]) -> None:
    """Correction dates from the state's revisit report filed with the survey."""
    for revisit in revisits:
        if revisit["survey_date"] != visit.visit_date:
            continue
        if revisit["revisit_date"] and revisit["revisit_date"] > visit.visit_date:
            visit.raw["revisit_date"] = str(revisit["revisit_date"])
        for cite in visit.citations:
            day = revisit["corrected"].get(cite.code)
            if day and day >= visit.visit_date:
                cite.corrected_date = day


def read_home(source: StateSource, home: Home) -> Home:
    surveys: dict[tuple[date, str], list[str]] = {}
    known = True  # the lookup has no profile yet for a few homes, and can hold only part of their record
    for kind, page in (("Routine", "fsCertDetails"), ("Complaint", "fsCompDetails")):
        text = source.text(f"{SITE}{page}.aspx?item={home.external_id}")
        known = known and NO_INFORMATION not in text
        for survey in parse_list(text, kind, home):
            lists = surveys.setdefault(survey, [])
            if kind.lower() not in lists:
                lists.append(kind.lower())
    for (day, survey), lists in sorted(surveys.items(), reverse=True):
        visit = read_visit(source, home, day, survey, lists)
        if visit is None:
            print(f"  left out {home.external_id} {survey}: not this home's state report")
        else:
            home.visits.append(visit)
    home.visits_complete = known
    return home
