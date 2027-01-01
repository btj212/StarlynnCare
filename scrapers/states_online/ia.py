"""Iowa: assisted living programs, with and without the state's dementia certificate.

Everything is read from the Health Facilities Database of the Department of
Inspections, Appeals, and Licensing:
  * Entity Report: every certified program with its certificate number and size.
  * Entity Details: the program's status.
  * Visits: each visit with its type, the number of state violations and the report.

A report since about 2015 is usually a Statement of Deficiencies. Under each tag it
prints the rule, then "This REQUIREMENT is not met as evidenced by:", then what the
inspector found. Earlier reports are letters or scans. Those keep the state's own
count and the rules it lists for the visit, and nothing is said about the findings.

Residential care facilities are left out: most of them serve adults with mental
illness or an intellectual disability, and the state's list doesn't tell them apart.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import tempfile
from datetime import date, datetime
from urllib.parse import quote

from bs4 import BeautifulSoup

from new_state_records import Citation, Home, Visit
from state_source import SourceError, StateSource

AGENCY = "IA-DIAL"
MIN_GAP_S = 2.5

SITE = "https://dia-hfd.iowa.gov"
# The state's number for each type of entity, and the name it prints.
TYPES = {
    "22": "Assisted Living Programs",
    "28": "Assisted Living Programs for People with Dementia",
}
MEMORY_CARE_SOURCE = (
    "Iowa Department of Inspections, Appeals, and Licensing entity list: "
    "certified as an Assisted Living Program for People with Dementia"
)
PAGE_SIZE = 100

Word = tuple[float, float, str]  # left, top, text
Line = tuple[float, float, str]  # left, top, text of the whole line


# ---------------------------------------------------------------- lists


def read_list(source: StateSource, url: str, search: dict[str, str]) -> list[dict]:
    """Every row of one of the site's tables. The site sends at most a page at a time."""
    rows: list[dict] = []
    total = None
    while total is None or len(rows) < total:
        data = {"draw": "1", "start": str(len(rows)), "length": str(PAGE_SIZE), "search[value]": "", **search}
        try:
            page = json.loads(source.text(url, method="POST", data=data))
            more, total = page["data"], page["recordsTotal"]
        except (ValueError, KeyError, TypeError) as exc:
            raise SourceError(f"{url} did not answer with a table") from exc
        if not more and total:
            raise SourceError(f"{url} says {total} rows but sent {len(rows)}")
        rows += more
    if len({row["id"] for row in rows}) != total:
        raise SourceError(f"{url} says {total} rows but sent {len(rows)}, or sent one twice")
    return rows


def day_of(value: str | None) -> date | None:
    return datetime.fromisoformat(value).date() if value else None


def phone_of(digits: str | None) -> str | None:
    digits = re.sub(r"\D", "", digits or "")
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}" if len(digits) == 10 else None


def listed_home(row: dict, kind: str) -> Home:
    if row["entType"] != TYPES[kind]:
        raise SourceError(f"the list of {TYPES[kind]} holds a {row['entType']}")
    zip_code = re.sub(r"\D", "", row["zip"] or "")
    return Home(
        external_id=str(row["id"]),
        name=" ".join(row["name"].split()),
        street=" ".join((row["address"] or "").split()) or None,
        city=" ".join(row["city"].split()),
        zip=zip_code[:5] or None,
        county=row["county"],
        phone=phone_of(row["dayPhone"]),
        beds=row["capacityCount"] or None,
        license_number=row["licenseNumber"],
        license_type=row["entType"],
        license_expiration=day_of(row["expirationDate"]),
        facility_type=row["entType"],
        license_status="LICENSED",
        source_url=f"{SITE}/Home/PublicEntityDetails?recordid={row['id']}",
        memory_care=kind == "28",
        memory_care_source=MEMORY_CARE_SOURCE if kind == "28" else None,
    )


def roster(source: StateSource) -> list[Home]:
    homes = [
        listed_home(row, kind)
        for kind in TYPES
        for row in read_list(source, f"{SITE}/Report/PublicEntityReportAjax", {"Search.EntityTypeIds": kind})
    ]
    return sorted(homes, key=lambda home: -(home.beds or 0))


def details(page: str) -> dict[str, str]:
    """The label and value pairs of an Entity Details page."""
    found = {}
    for label in BeautifulSoup(page, "html.parser").select("fieldset label"):
        value = label.find_next_sibling("text")
        if value is not None:
            found.setdefault(label.get_text(" ", strip=True).rstrip(":"), value.get_text(" ", strip=True))
    return found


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


# ---------------------------------------------------------------- one report

# Where the form prints its two PREFIX headings, and the top of that line.
PREFIX_LEFT, PREFIX_RIGHT, PREFIX_TOP = 31.0, 306.0, 156.0
# Left edge of the findings, and of the half kept for the plan of correction.
TEXT_LEFT, PLAN_COLUMN = 68.0, 293.0

_TAG = re.compile(r"^\{?([A-Z]) ?(\d{3,4})\}?(?: (.*))?$")
_RULE_NUMBER = re.compile(r"^((?:\d{3}-)?\d+[A-Z]?\.\S+|\d{3}[A-Z]?\.\S+)\s*(.*)$", re.S)
_NOT_MET = re.compile(r"This (?:Rule|Regulation|Requirement|Standard|Statute) is not met as evidenced by:?", re.I)
_NONE_CITED = re.compile(r"\bno regulatory insufficienc(?:y|ies) (?:was|were) (?:cited|found|identified|noted)\b", re.I)
_SOME_CITED = re.compile(r"\bfollowing regulatory insufficienc", re.I)

# Names. Reports call people Tenant #1 and Staff A, but a few use real names.
_TITLED = re.compile(
    r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.? (?!The\b|In\b|On\b|At\b|When\b|During\b|A\b)((?:[A-Z][\w'’-]+ ){0,1}[A-Z][\w'’-]+)"
)
REMOVED = "[name removed]"


def without_people(text: str) -> str:
    names = {match[1] for match in _TITLED.finditer(text)}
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


def form_page(words: list[Word]) -> list[Word] | None:
    """The page's words moved to the form's usual place and size. None when it isn't the form."""
    heads = [(left, top) for left, top, text in words if text == "PREFIX"]
    if len(heads) != 2 or abs(heads[0][1] - heads[1][1]) > 3 or not any(text == "DEFICIENCIES" for _, _, text in words):
        return None
    (first, top), (second, _) = sorted(heads)
    scale = (PREFIX_RIGHT - PREFIX_LEFT) / (second - first)
    return [(PREFIX_LEFT + (x - first) * scale, PREFIX_TOP + (y - top) * scale, text) for x, y, text in words]


def outcome(comments: str) -> str | None:
    """The state's sentences on what its complaint or incident investigations led to."""
    said = [one for one in re.split(r"(?<=[.:])\s+(?=[A-Z])", comments) if re.search(r"complaint|incident", one, re.I)]
    return " ".join(one for one in said if "insufficienc" in one or "substantiated" in one) or None


def parse_report(body: bytes) -> dict:
    """One report. ``kind`` is "form" when the whole Statement of Deficiencies was read.

    Otherwise nothing of it is kept: "scan" has no text, and "letter" covers the
    layouts used before the form. Scanned pages after the form are the program's
    own plan of correction.
    """
    pages = pdf_pages(body)
    forms = [form for form in map(form_page, pages) if form]
    if not forms:
        return {"kind": "scan" if min(map(len, pages), default=0) < 20 else "letter"}
    report: dict = {"kind": "form", "plan": len(pages) > len(forms)}
    sheets, sections, expected = [], [], None
    for words in forms:
        text = " ".join(word[2] for word in sorted(words, key=lambda item: (round(item[1] / 4), item[0])))
        sheet = re.search(r"([A-Z0-9]{4}\d\d) If continuation sheet (\d+) of (\d+)", text)
        if not sheet:
            raise SourceError("a page of the form has no sheet number")
        sheets.append((sheet[1], int(sheet[2]), int(sheet[3])))
        header = [word for word in words if word[1] < 105]
        ids = [word[2] for word in header if 150 < word[0] < 295 and re.fullmatch(r"S\d{4}", word[2])]
        dates = [word[2] for word in header if word[0] > 480 and word[1] > 65 and re.fullmatch(r"\d\d/\d\d/\d{4}", word[2])]
        if len(ids) != 1 or len(dates) != 1:
            raise SourceError(f"the form prints certificate {ids} and date {dates}")
        seen = (ids[0], datetime.strptime(dates[0], "%m/%d/%Y").date(), sheet[1])
        if report.setdefault("seen", seen) != seen:
            raise SourceError(f"the form is for {seen} on one page and {report['seen']} on another")
        footer = min((y for x, y, word in words if word == "DIVISION" and x < 30 and y > 500), default=None)
        if footer is None:
            raise SourceError("a page of the form has no footer")
        report["plan"] = report["plan"] or any(184 < y < footer - 2 and x > 345 for x, y, _ in words)
        for left, top, line in lines_of([w for w in words if 184 < w[1] < footer - 2 and w[0] < PLAN_COLUMN]):
            tag = _TAG.match(line) if left < 60 else None
            if tag and (tag[3] or "").startswith("Continued From"):
                # The form also prints this above a tag that it pushed whole to a new page.
                expected = tag[1] + tag[2]
                continue
            if tag:
                sections.append((tag[1] + tag[2], []))
                left, line = TEXT_LEFT, tag[3] or ""
            if not sections or (expected and sections[-1][0] != expected):
                raise SourceError(f"sheet {sheet[2]} has text that belongs to no tag")
            expected = None
            sections[-1][1].append((left, top, line))
    if [number for _, number, _ in sheets] != list(range(1, sheets[0][2] + 1)):
        raise SourceError(f"the form has sheets {[number for _, number, _ in sheets]} of {sheets[0][2]}")
    report["certificate"], report["date"], report["event"] = report.pop("seen")
    opening = [paragraphs(lines[1:]) for code, lines in sections if code.endswith("000")]
    report["comments"] = without_people("\n\n".join(opening))
    report["citations"] = [parse_citation(code, lines) for code, lines in sections if not code.endswith("000")]
    return report


def parse_citation(tag: str, lines: list[Line]) -> Citation:
    # The title may take two lines. A gap ends it.
    end = 1
    while end < len(lines) and 0 < lines[end][1] - lines[end - 1][1] < 16:
        end += 1
    title = " ".join(text for _, _, text in lines[:end])
    number = _RULE_NUMBER.match(title)
    if not number:
        raise SourceError(f"tag {tag} prints no rule number: {title[:60]}")
    text = paragraphs(lines[end:])
    found = _NOT_MET.search(text)
    rule = text[: found.start()].strip() if found else ""
    narrative = without_people(text[found.end() :].strip()) if found else None
    return Citation(
        code=number[1],
        description=f"{number[2]}\n\n{rule}".strip() or None,
        narrative=narrative or None,
    )


# ---------------------------------------------------------------- one home


def listed_rules(source: StateSource, visit_id: int) -> list[Citation]:
    """The rules the state lists for a visit whose report can't be read."""
    url = f"{SITE}/home/GetRuleCodesForVisit?visitId={visit_id}"
    try:
        rows = json.loads(source.text(url))
        rules = [(row["name"].strip(), " ".join((row["description"] or "").split())) for row in rows if row["stateOrFederal"] == "State"]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise SourceError(f"{url} did not answer with rules") from exc
    return [Citation(code=code, description=text or None) for code, text in rules]


def read_visit(source: StateSource, home: Home, row: dict) -> Visit:
    day = day_of(row["visitDate"])
    kinds = [kind.strip() for kind in (row["visitType"] or "").split(",") if kind.strip()]
    listed = row["violationsState"]
    file_name = (row["scannedReport"] or "").strip()
    visit = Visit(
        event_id=str(row["id"]),
        visit_date=day,
        visit_type=", ".join(kinds) or "Visit",
        is_complaint="Complaint" in kinds,
        source_url=f"{SITE}/Home/ViewReport?fileName={quote(file_name)}" if file_name else home.source_url,
        raw={"listed_violations": listed, "revisit": row["isRevisit"] == "Yes"},
    )
    if row["fineNumber"]:
        visit.raw["enforcement_number"] = row["fineNumber"]
    if (row["scannedCitation"] or "").strip():
        visit.raw["penalty_document"] = f"{SITE}/Home/ViewCitation?fileName={quote(row['scannedCitation'].strip())}"
    try:
        report = parse_report(source.fetch(visit.source_url)) if file_name else {"kind": "none"}
    except SourceError as exc:
        print(f"TRY {file_name} {exc}")
        report = {"kind": "error"}
    visit.raw["document"] = report["kind"]
    if report["kind"] != "form":
        if listed:
            visit.citations = listed_rules(source, row["id"])
            visit.citation_count = max(listed, len(visit.citations))
        return visit
    visit.raw.update(certificate=report["certificate"], report_date=str(report["date"]), event=report["event"])
    if report["plan"]:
        visit.raw["plan_of_correction_in_report"] = True
    comments = report["comments"]
    visit.narrative = comments or None
    visit.raw["outcome"] = outcome(comments)
    visit.citations = report["citations"]
    if visit.citations:
        visit.citation_count = len(visit.citations)
    elif _NONE_CITED.search(comments) and not _SOME_CITED.search(comments) and not listed:
        visit.citation_count = 0
    return visit


def read_home(source: StateSource, home: Home) -> Home:
    shown = details(source.text(home.source_url))
    if shown.get("License #") != home.license_number or not shown.get("Status"):
        raise SourceError(f"the details page shows certificate {shown.get('License #')}, status {shown.get('Status')}")
    if shown["Status"] != "Active" or shown.get("Close Date"):
        home.license_status = "CLOSED" if shown.get("Close Date") else shown["Status"].upper()
    rows = read_list(source, f"{SITE}/home/VisitListAjax?id={home.external_id}", {})
    home.visits = [read_visit(source, home, row) for row in rows]
    home.visits_complete = True
    return home
