"""Alabama: assisted living and specialty care assisted living (dementia care).

Two tools of the Alabama Department of Public Health are read:
  * Health Care Facilities Directory: every licensed home with its bed count, as a PDF.
  * Health Care Facilities Deficiencies: each home's surveys, and the report PDF of each.

Both are form pages that keep the visitor's session in the address, so a form
has to be posted back to the address the site redirected to.

A report is the state's Statement of Deficiencies. Under each tag it prints the
rule, then "This Rule is not met as evidenced by:", then what the surveyor found.
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
from datetime import datetime
from urllib.parse import quote, unquote, urljoin

from bs4 import BeautifulSoup

from new_state_records import Citation, Home, Visit, slugify
from state_source import SourceError, StateSource

AGENCY = "AL-ADPH"
MIN_GAP_S = 2.5

SITE = "https://dph1.adph.state.al.us"
DIRECTORY = f"{SITE}/FacilitiesDirectory/"
DEFICIENCIES = f"{SITE}/Deficiencies/"
FIELD = "ctl00$MainContent$"

# Form value, the directory's heading, and the name of one such home.
TYPES = {
    "D": ("Assisted Living Facilities", "Assisted Living Facility"),
    "P": ("Assisted Living Facilities (Specialty Care)", "Specialty Care Assisted Living Facility"),
}
STATUSES = {"Regular": "LICENSED", "Probational": "PROBATION"}
MEMORY_CARE_SOURCE = (
    "Alabama Department of Public Health directory: licensed as a Specialty Care Assisted Living Facility"
)

Word = tuple[float, float, str]  # left, top, text
Line = tuple[float, float, str]  # left, top, text of the whole line


# ---------------------------------------------------------------- form pages


def form_data(page: str) -> dict[str, str]:
    """What a browser would send back for this page's form, buttons left out."""
    soup = BeautifulSoup(page, "html.parser")
    data: dict[str, str] = {}
    for tag in soup.select("form input[name]"):
        kind = tag.get("type", "text")
        if kind in ("submit", "button", "image") or (kind in ("radio", "checkbox") and not tag.has_attr("checked")):
            continue
        data[tag["name"]] = tag.get("value", "")
    for tag in soup.select("form select[name]"):
        option = tag.select_one("option[selected]") or tag.select_one("option")
        data[tag["name"]] = option.get("value", "") if option else ""
    return data


def open_form(source: StateSource, url: str) -> tuple[str, str]:
    """The page and the address it ended at, which carries the session."""
    seen: list[str] = []

    def note(resp, *args, **kwargs):  # noqa: ANN001, ANN002, ANN003
        seen.append(resp.url)

    source.session.hooks["response"].append(note)
    try:
        page = source.text(url, use_cache=False)
    finally:
        source.session.hooks["response"].remove(note)
    return seen[-1], page


def post_back(source: StateSource, at: str, page: str, control: str, argument: str = "", **fields: str) -> str:
    data = form_data(page)
    data.update({"__EVENTTARGET": FIELD + control, "__EVENTARGUMENT": argument})
    data.update({FIELD + name: value for name, value in fields.items()})
    return source.text(at, method="POST", data=data, use_cache=False)


# ---------------------------------------------------------------- PDF text


def pdf_pages(body: bytes) -> list[list[Word]]:
    """Words with their place on each page, in points from the top left."""
    if not body.startswith(b"%PDF"):
        raise SourceError("a document is not a PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as file:
        file.write(body)
        file.flush()
        done = subprocess.run(["pdftotext", "-bbox", file.name, "-"], capture_output=True, timeout=120, check=False)
    if done.returncode:
        raise SourceError(f"pdftotext failed: {done.stderr.decode('utf-8', 'replace')[:120]}")
    pages = []
    for page in re.findall(r"<page [^>]*>(.*?)</page>", done.stdout.decode("utf-8", "replace"), re.S):
        words = re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)"[^>]*>(.*?)</word>', page)
        pages.append([(float(left), float(top), html.unescape(text)) for left, top, text in words])
    return pages


def lines_of(words: list[Word]) -> list[Line]:
    """Words joined into lines, top to bottom."""
    rows: list[list[Word]] = []
    for word in sorted(words, key=lambda item: (item[1], item[0])):
        if rows and abs(word[1] - rows[-1][0][1]) < 4:
            rows[-1].append(word)
        else:
            rows.append([word])
    lines = []
    for row in rows:
        row.sort()
        lines.append((row[0][0], row[0][1], " ".join(text for _, _, text in row)))
    return lines


# ---------------------------------------------------------------- directory

_CITY = re.compile(r"^(.+), AL (\d{5})(?:-\d{4})?(?: (\(\d{3}\) \d{3}-\d{4}))?\b")
_BEDS = re.compile(r"^(\d+) bed (.+)$")
_LICENSE = re.compile(r"^Fac ID: (\w+) License: (.+)$")


def display_name(name: str) -> str:
    """The state files "The Brennity" as "Brennity, The"."""
    return re.sub(r"^(.+), The$", r"The \1", name)


def parse_directory(body: bytes, kind: str) -> list[Home]:
    heading, facility_type = TYPES[kind]
    pages = pdf_pages(body)
    homes: list[Home] = []
    printed = 0
    for words in pages:
        titles = [text for _, top, text in lines_of([word for word in words if word[1] < 80])]
        if heading not in titles:
            raise SourceError(f"directory page is headed {titles}, not {heading}")
        printed += sum(text == "ID:" for _, _, text in words)
        for left, right in ((0, 300), (300, 700)):
            column = [word for word in words if left <= word[0] < right and 85 < word[1] < 745]
            edge = min((word[0] for word in column), default=0)
            county, block = None, []
            for at, _, text in lines_of(column):
                if at < edge + 4 and text.endswith(" County"):
                    county, block = text.removesuffix(" County"), []
                    continue
                block.append(text)
                if text.startswith("Medicare:"):
                    homes.append(directory_home(block, county, facility_type, kind))
                    block = []
    if not homes or len(homes) != printed:
        raise SourceError(f"directory prints {printed} facility ids but {len(homes)} homes were read")
    return homes


def directory_home(block: list[str], county: str | None, facility_type: str, kind: str) -> Home:
    place = next((n for n, text in enumerate(block) if _CITY.match(text)), None)
    beds = next(filter(None, map(_BEDS.match, block)), None)
    license_ = next(filter(None, map(_LICENSE.match, block)), None)
    if place is None or place < 2 or beds is None or license_ is None or not license_[1].startswith(kind):
        raise SourceError(f"directory entry not understood: {block[:2]}")
    city = _CITY.match(block[place])
    # A long name runs on to a second line. Address lines have a number in them.
    if place > 2 and not re.search(r"\d", block[1]):
        block, place = [f"{block[0]} {block[1]}", *block[2:]], place - 1
    return Home(
        external_id=license_[1],
        name=display_name(block[0]),
        street=", ".join(block[1:place]),
        city=city[1],
        zip=city[2],
        phone=city[3],
        county=county,
        beds=int(beds[1]),
        facility_type=facility_type,
        license_type=beds[2],
        license_status=STATUSES.get(license_[2], license_[2]),
        source_url=DEFICIENCIES,
        memory_care=kind == "P",
        memory_care_source=MEMORY_CARE_SOURCE if kind == "P" else None,
    )


def roster(source: StateSource) -> list[Home]:
    homes: list[Home] = []
    for kind in TYPES:
        at, page = open_form(source, DIRECTORY)
        post_back(source, at, page, "DropDownListFacTypes", DropDownListFacTypes=kind)
        report = source.fetch(urljoin(at, "ReportView?Report=FacilitiesDirectory"), use_cache=False)
        homes += parse_directory(report, kind)
    return sorted(homes, key=lambda home: -(home.beds or 0))


# ---------------------------------------------------------------- survey lists


def grid_rows(page: str, grid: str) -> list[list[str]]:
    """Cells of the rows that have a Select link, in the order the site numbers them."""
    table = BeautifulSoup(page, "html.parser").select_one(f"#MainContent_{grid}")
    rows = []
    for row in table.select("tr") if table else []:
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        if len(cells) > 4 and cells[0] == "Select":
            rows.append(cells[1:])
    return rows


def all_pages(source: StateSource, at: str, page: str, grid: str) -> list[str]:
    """Every page of a table. The pager only names the next pages, so follow it."""
    pages = [page]
    while f"{grid}&#39;,&#39;Page${len(pages) + 1}&#39;" in pages[-1]:
        pages.append(post_back(source, at, pages[-1], grid, f"Page${len(pages) + 1}"))
    return pages


class FacilityList:
    """Where each home stands in the Deficiencies tool, and the page to open it from."""

    def __init__(self, source: StateSource) -> None:
        self.places: dict[str, tuple[str, int]] = {}
        self.at, first = open_form(source, DEFICIENCIES)
        for kind, (heading, _) in TYPES.items():
            page = post_back(source, self.at, first, "DropDownListFacTypes", DropDownListFacTypes=kind)
            for page in all_pages(source, self.at, page, "GridViewByFacility"):
                rows = grid_rows(page, "GridViewByFacility")
                if not rows or any(row[3] != heading for row in rows):
                    raise SourceError(f"the facility list does not show {heading}")
                for number, row in enumerate(rows):
                    self.places[row[1]] = (page, number)


_lists: dict[int, FacilityList] = {}


def open_home(source: StateSource, home: Home) -> tuple[str, str] | None:
    """The home's survey page, or None when the state lists no surveys for it."""
    for fresh in (False, True):
        if fresh or id(source) not in _lists:
            _lists[id(source)] = FacilityList(source)
        listed = _lists[id(source)]
        if home.external_id not in listed.places:
            return None
        page, number = listed.places[home.external_id]
        page = post_back(source, listed.at, page, "GridViewByFacility", f"Select${number}")
        if cell_text(page, "TableCellFacID") == home.external_id:
            return listed.at, page
        # The session ended, or the list moved by a row. Read the list again once.
    raise SourceError("the facility page opened for another home")


def cell_text(page: str, cell: str) -> str | None:
    tag = BeautifulSoup(page, "html.parser").select_one(f"#MainContent_{cell}")
    return tag.get_text(" ", strip=True) if tag else None


def survey_files(page: str) -> list[tuple[str, str]]:
    """(kind, address) of each document on a survey page."""
    files = []
    for link in BeautifulSoup(page, "html.parser").select("table[id^=MainContent_] a[href]"):
        if "/DeficienciesReports/" in link["href"]:
            cells = link.find_parent("tr").find_all("td", recursive=False)
            path = link["href"].split("/DeficienciesReports/", 1)[1]
            address = f"{SITE}/DeficienciesReports/{quote(unquote(path), safe='(),')}"
            files.append((cells[-1].get_text(" ", strip=True), address))
    return files


# ---------------------------------------------------------------- one report

# Left edge of the findings on the form. Indented lines start further in.
TEXT_LEFT = 68.0
# Left edge of the half kept for the home's plan of correction.
PLAN_COLUMN = 293.0

_TAG = re.compile(r"^\{?([A-Z0-9]) ?(\d{3,4})\}?(?: (.*))?$")
_NOT_MET = re.compile(r"This (?:Rule|Regulation|Requirement|Standard|Statute) is not met as evidenced by:?", re.I)
_REPEAT = re.compile(r"\bthis is a repeat deficiency\b", re.I)
_SCORE = re.compile(r"\b(?:(green|yellow|red)\b[^.]{0,20}?)?score (?:of|is) (\d{1,3})\b", re.I)
_COMPLAINT_VISIT = re.compile(
    r"\bcomplaint (?:survey|investigation)s? (?:was|were) conducted"
    r"|\bthis (?:is|was) an? (?:unannounced )?complaint (?:survey|investigation)\b",
    re.I,
)
_CREDENTIAL = re.compile(r"\b(?:RN|R\.N|LPN|L\.P\.N|BSN|MSN|SW|LBSW|LGSW|LMSW|RD|Nurse|Surveyor|Dietitian|Inspector)\b", re.I)
_VERB = re.compile(r"\b(?:is|are|was|were|has|had|be|conducted|cited|resulted|requires?|poses?|amended|\w*substantiated)\b", re.I)

# Names. Reports call people RI#1 and EI#1, but a few use real names.
_TITLED = re.compile(
    r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.? (?!The\b|In\b|On\b|At\b|When\b|During\b|A\b)((?:[A-Z][\w'’-]+ ){0,1}[A-Z][\w'’-]+)"
)
_NAMED_ROLE = re.compile(
    r"\b([A-Z][A-Za-z'’-]+ (?:[A-Z]\.? )?[A-Z][A-Za-z'’-]+)"
    r"(?=,? (?i:the |facility )*(?i:administrator|RN|LPN|CRNP|MD|registered nurse)\b)"
)
_NAMED_TITLE = re.compile(
    r"\b([A-Z][a-z'’-]+ (?:[A-Z]\.? )?[A-Z][a-z'’-]+)"
    r"(?=, (?i:the )?(?:[A-Z][\w/&]+ ){0,3}(?i:director|manager|coordinator|supervisor|owner|nurse|cook|aide|technician)\b)"
)
_ROLE_NAMED = re.compile(r"(?i:\badministrator)(?i:/owner)?, ([A-Z][a-z'’-]+ (?:[A-Z]\.? )?[A-Z][a-z'’-]+)\b")
# Words that show a capitalised pair is a job title and not a name.
_ROLE_WORD = re.compile(
    r"\b(?:the|an?|and|with|by|to|of|for|that|was|is|as|or|no|not|facility|coordinator|director|manager|nurse|nursing|unit|care"
    r"|governing|authority|assistant|corporate|acting|interim|new|current|former|licensed|registered|practical|residents?"
    r"|identifier|services|executive|supervisor|owner|staff|designee|assisted|living|department|health"
    r"|medication|technician|med|tech|activities|dietary|maintenance|human|resources|office|charge|wellness|home|hospice"
    r"|clinical|program|regional|vice|president|physician|employee|dining|food|service|safety|operations|sales|marketing|business|engagement|life|enrichment|memory|community|addition|interview|weekend|shift|agency)\b",
    re.I,
)
# A surveyor's signature under the last finding: "JANE DOE, REGISTERED NURSE".
_SIGNATURE = re.compile(r"^[A-Z][\w.'’-]+(?: [A-Z][\w.'’-]*){1,3},? .{2,40}$")
REMOVED = "[name removed]"


def without_people(text: str) -> str:
    """Take out the names of staff, residents and doctors."""
    names = {match[1] for match in _TITLED.finditer(text)}
    for pattern in (_NAMED_ROLE, _NAMED_TITLE, _ROLE_NAMED):
        names |= {match[1] for match in pattern.finditer(text) if not _ROLE_WORD.search(match[1])}
    text = _TITLED.sub(REMOVED, text)
    for name in sorted(names, key=len, reverse=True):
        text = re.sub(rf"(?:\b[A-Z][a-z]+ )?\b{re.escape(name)}\b", REMOVED, text)
    return text


def paragraphs(lines: list[Line]) -> str:
    """Lines put back into paragraphs. A gap or an indented line starts a new one."""
    parts: list[str] = []
    last_top = None
    for left, top, text in lines:
        gap = last_top is None or not 0 < top - last_top < 16
        if parts and not gap and left < TEXT_LEFT + 12:
            parts[-1] += " " + text
        elif parts and last_top is not None and top < last_top and left < TEXT_LEFT + 12 and not re.search(r"[.:]$", parts[-1]):
            parts[-1] += " " + text  # the sentence runs on to the next page
        else:
            parts.append(text)
        last_top = top
    return "\n\n".join(parts)


def is_signature(line: str) -> bool:
    return bool(_SIGNATURE.match(line) and not _VERB.search(line) and (line.isupper() or _CREDENTIAL.search(line)))


def sentences_of(text: str) -> list[str]:
    return re.split(r"(?<=[.:])\s+(?=[A-Z])", text)


def clean_comments(text: str) -> str:
    """The opening comments without the surveyors who sign them or the administrator's name."""
    kept = []
    for part in text.split("\n\n"):
        sentences = [
            one
            for one in sentences_of(part)
            if "administrator" not in one.lower()
            # A signature or a stray heading: no verb, and no full stop or a credential.
            and (_VERB.search(one) or (one.endswith((".", ":")) and not _CREDENTIAL.search(one)))
        ]
        if sentences:
            kept.append(" ".join(sentences))
    return without_people("\n\n".join(kept))


def stated_count(comments: str) -> int | None:
    """0 when a report without tags says nothing was cited. None when it doesn't say.

    Reports up to 2012 that carry a score leave the tags out of the public copy.
    There, "no deficiencies" may speak of a complaint alone, so it isn't enough.
    """
    scored = _SCORE.search(comments)
    none_cited = False
    for sentence in re.split(r"(?<=[.:])\s*(?=[A-Z])|\n+", comments):
        said = sentence.lower()
        if re.search(r"\b(?:no|not any|without|zero)\b[^.]*\bdefici", said) or re.search(
            r"(?<!not )\bin (?:substantial )?compl[ia]+nce\b", said
        ):
            about_complaint = re.search(r"complaint|allegation|unsubstantiated", said)
            none_cited = none_cited or not (scored and about_complaint)
        elif "defici" in said and "substantiated" not in said:
            return None
    return 0 if none_cited else None


def outcome(comments: str) -> str | None:
    """The state's sentences on whether a complaint was substantiated."""
    said = [one for part in comments.split("\n\n") for one in sentences_of(part) if "substantiated" in one.lower()]
    return " ".join(said) or None


def parse_report(body: bytes) -> dict:
    """One Statement of Deficiencies.

    ``kind`` is "form" when the whole report was read. Otherwise nothing of it is
    kept: "scan" has no text, "nursing home" is a federal form for another licence,
    and "other layout" covers score sheets and the letters used before 2007.
    """
    pages = pdf_pages(body)
    # A scanned page has no words, or only a stamp. Half a report is no report.
    if min(map(len, pages), default=0) < 10:
        return {"kind": "scan"}
    opening = " ".join(text for _, _, text in pages[0][:60])
    if "CENTERS FOR MEDICARE" in opening:
        return {"kind": "nursing home"}
    report: dict = {"kind": "form", "home_id": None, "date": None, "event": None, "mark": None, "comments": "", "plan": False}
    sections: list[tuple[str, list[Line]]] = []
    expected: str | None = None
    for number, words in enumerate(pages, start=1):
        header_end = max((top for left, top, text in words if text == "DEFICIENCY)" and left > 330 and top < 260), default=None)
        footer = min((top for left, top, text in words if text == "Health" and left < 25 and top > 600), default=None)
        if header_end is None or footer is None:
            return {"kind": "other layout"}
        if number == 1:
            header = [word for word in words if word[1] < header_end]
            # Printed "P0203", "P-5903" or "D 4802". A nursing home's starts with N.
            middle = " ".join(text for _, _, text in lines_of([word for word in header if 130 < word[0] < 300]))
            found = re.search(r"\b([A-Z])[ -]?(\d{4})\b", middle)
            if not found:
                raise SourceError("report prints no facility id")
            report["home_id"] = found[1] + found[2]
            right = [text for left, top, text in header if left > 480 and top > 60]
            dates = [text for text in right if re.fullmatch(r"\d\d/\d\d/\d{4}", text)]
            report["date"] = datetime.strptime(dates[0], "%m/%d/%Y").date() if dates else None
            report["mark"] = next((text for text in right if re.fullmatch(r"C|R|R-C", text)), None)
            below = [text for _, top, text in words if top > footer]
            report["event"] = next((text for text in below if re.fullmatch(r"[A-Z0-9]{4}\d\d", text)), None)
        report["plan"] = report["plan"] or any(header_end + 8 < top < footer - 2 and left > 330 for left, top, _ in words)
        band = [word for word in words if header_end + 8 < word[1] < footer - 2 and word[0] < PLAN_COLUMN]
        for left, top, text in lines_of(band):
            tag = _TAG.match(text) if left < 65 else None
            if tag and (tag[3] or "").startswith("Continued From"):
                # The form also prints this above a tag that it pushed whole to a new page.
                expected = tag[1] + tag[2]
                continue
            if tag:
                sections.append((tag[1] + tag[2], []))
                left, text = TEXT_LEFT, tag[3] or ""
            if not sections or (expected and sections[-1][0] != expected):
                raise SourceError(f"report page {number} has text that belongs to no tag")
            expected = None
            sections[-1][1].append((left, top, text))
    last = sections[-1][1] if sections else []
    while len(last) > 1 and is_signature(last[-1][2]):
        last.pop()
    comments = [paragraphs(lines[1:]) for code, lines in sections if code.endswith("000")]
    report["comments"] = clean_comments("\n\n".join(comments))
    report["citations"] = [parse_citation(code, lines) for code, lines in sections if not code.endswith("000")]
    return report


def parse_citation(code: str, lines: list[Line]) -> Citation:
    # The title may take two lines. A gap ends it.
    end = 1
    while end < len(lines) and 0 < lines[end][1] - lines[end - 1][1] < 16:
        end += 1
    title = " ".join(text for _, _, text in lines[:end])
    text = paragraphs(lines[end:])
    found = _NOT_MET.search(text)
    rule = text[: found.start()].strip() if found else ""
    narrative = without_people(text[found.end() :].strip()) if found else None
    return Citation(
        code=code,
        description=f"{title}\n\n{rule}".strip(),
        narrative=narrative or None,
        is_repeat=bool(narrative and _REPEAT.search(narrative)),
    )


# ---------------------------------------------------------------- one home

# The survey page repeats the listed row: date, category, type, event id.
SURVEY_CELLS = ("TableCellSurveyDate", "TableCellPOCCategory", "TableCellPOCSurveyType", "TableCellEventNumber")


def read_visit(source: StateSource, home: Home, row: list[str], page: str) -> Visit | None:
    """One survey, or None when its report is, or may be, another facility's.

    ``row`` is the survey as listed: date, category, type, event id.
    """
    shown = (cell_text(page, "TableCellFacID"), [cell_text(page, cell) for cell in SURVEY_CELLS])
    if shown != (home.external_id, row[:4]):
        raise SourceError(f"survey page shows {shown}, not {row[:4]}")
    day = datetime.strptime(row[0], "%m/%d/%Y").date()
    files = survey_files(page)
    reports = [(address, parse_report(source.fetch(address))) for kind, address in files if kind == "Deficiencies Report"]
    if len(reports) > 1:
        # The state files a neighbour's report here too. Keep this home's own.
        reports = [one for one in reports if one[1].get("home_id") == home.external_id]
        if len(reports) != 1:
            raise SourceError(f"survey {row[0]} has {len(reports)} reports for this home")
    address, report = reports[0] if reports else (DEFICIENCIES, {"kind": "none"})
    if report["kind"] == "nursing home" or report.get("home_id", home.external_id) != home.external_id:
        return None
    if report["kind"] == "scan" and row[1].startswith("Life Safety"):
        return None  # Often a campus nursing home's, and a scan can't show whose it is.
    raw: dict = {"category": row[1], "survey_type": row[2] or None, "listed_date": str(day), "document": report["kind"]}
    if any(re.search(r"\bPOC\b", unquote(other)) for _, other in files):
        raw["plan_of_correction_posted"] = True
    name = slugify(unquote(address.rsplit("/", 1)[1])) or "no-report"
    visit = Visit(
        event_id=f"{day:%Y%m%d}-{row[3] or name}",
        visit_date=day,
        visit_type=row[2] or "Survey",
        is_complaint="complaint" in row[2].lower(),
        source_url=address,
        raw=raw,
    )
    if report["kind"] != "form":
        return visit
    comments = report["comments"]
    # The list has typing errors in its dates. The report carries the survey's own.
    visit.visit_date = report["date"] or day
    visit.event_id = f"{visit.visit_date:%Y%m%d}-{report['event'] or row[3] or name}"
    visit.is_complaint = bool(visit.is_complaint or "C" in (report["mark"] or "") or _COMPLAINT_VISIT.search(comments))
    visit.narrative = comments or None
    visit.citations = report["citations"]
    visit.citation_count = len(visit.citations) or stated_count(comments)
    raw["form_mark"] = report["mark"]
    raw["outcome"] = outcome(comments)
    if report["plan"]:
        raw["plan_of_correction_in_report"] = True
    score = _SCORE.search(comments)
    if score:
        raw["score"], raw["score_color"] = int(score[2]), score[1].title() if score[1] else None
    return visit


def better_copy(first: Visit, second: Visit) -> Visit:
    """One survey can be listed twice: as a scan and as a form, or again after a revision."""
    for rank in (
        lambda visit: visit.raw["document"] == "form",
        lambda visit: bool(re.search(r"revised|amended", visit.source_url, re.I)),
    ):
        if rank(first) != rank(second):
            return first if rank(first) else second
    if first.citations != second.citations:
        raise SourceError(f"survey {first.event_id} is listed twice with different findings")
    return first


def read_home(source: StateSource, home: Home) -> Home:
    home.visits_complete = True
    opened = open_home(source, home)
    if opened is None:
        return home
    at, first = opened
    for page in all_pages(source, at, first, "GridViewSurveys"):
        for number, row in enumerate(grid_rows(page, "GridViewSurveys")):
            survey = post_back(source, at, page, "GridViewSurveys", f"Select${number}")
            visit = read_visit(source, home, row, survey)
            if visit is None:
                print(f"  left out {home.external_id} {row[0]}: not shown to be this home's report")
                continue
            same = next((one for one in home.visits if one.event_id == visit.event_id), None)
            if same is None:
                home.visits.append(visit)
            else:
                home.visits[home.visits.index(same)] = better_copy(same, visit)
    return home
