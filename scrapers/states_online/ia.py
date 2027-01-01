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
from dataclasses import dataclass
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


@dataclass(frozen=True)
class Layout:
    """Where a version of the form prints things, in points from the top left."""

    prefix: tuple[float, float]  # left edges of the two PREFIX headings
    prefix_top: float
    text_left: float  # left edge of the findings
    plan_column: float  # left edge of the half kept for the plan of correction
    body: float  # top of the first line under the headings
    same_paragraph: float  # largest step between two lines of one paragraph
    margin: float  # only the footer starts left of this


OLD_FORM = Layout((31.0, 306.0), 156.0, 68.0, 293.0, 178.0, 16.0, 30.0)
NEW_FORM = Layout((20.0, 288.0), 170.0, 64.0, 280.0, 190.0, 13.0, 9.7)  # since December 2026

# The new form prints each tag twice.
_TAG = re.compile(r"^\{?([A-Z]) ?(\d{3,4})\}?(?: \1\2)?(?: (.*))?$")
_RULE_NUMBER = re.compile(r"^((?:\d{3}-)?\d+[A-Z]?\.\S+|\d{3}[A-Z]?\.\S+)\s*(.*)$", re.S)
_NOT_MET = re.compile(r"This (?:\w+ )?(?:Rule|Regulation|Requirement|Standard|Statute) is not met as\s+evidenced\s+by:?", re.I)
# The state often misspells the word, so only its start is matched.
_NONE_CITED = re.compile(r"\bno regulatory insuf", re.I)
_SOME_CITED = re.compile(r"\bfollowing regulatory insuf|(?<!no )\bregulatory insuf\w+ (?:was|were) (?:re)?cited\b", re.I)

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


def paragraphs(lines: list[Line], form: Layout) -> str:
    """Lines put back into paragraphs. A gap or an indented line starts a new one."""
    parts: list[str] = []
    last_top = None
    for left, top, text in lines:
        gap = last_top is None or not 0 < top - last_top < form.same_paragraph
        indented = left > form.text_left + 12
        new_page = last_top is not None and top < last_top
        if parts and not indented and (not gap or (new_page and not re.search(r"[.:]$", parts[-1]))):
            parts[-1] += " " + text
        else:
            parts.append(text)
        last_top = top
    return "\n\n".join(parts)


def form_page(words: list[Word]) -> tuple[Layout, list[Word]] | None:
    """The page's words moved to the form's usual place and size. None when it isn't the state's form.

    A program's own plan of correction can copy the form's headings, but not its sheet number.
    """
    heads = sorted((left, top) for left, top, text in words if text == "PREFIX")
    if len(heads) != 2 or abs(heads[0][1] - heads[1][1]) > 3 or not any(text == "continuation" for _, _, text in words):
        return None
    form = NEW_FORM if any(text == "CORRECTIONS" for _, _, text in words) else OLD_FORM
    (first, top), (second, _) = heads
    scale = (form.prefix[1] - form.prefix[0]) / (second - first)
    return form, [(form.prefix[0] + (x - first) * scale, form.prefix_top + (y - top) * scale, text) for x, y, text in words]


def sheet_header(words: list[Word]) -> tuple[str, date, str, int, int]:
    """The program's id, date of the survey, the survey's own id, and sheet n of m."""
    text = " ".join(line for _, _, line in lines_of(words))
    sheet = re.search(r"If continuation sheet (?:Page )?(\d+) of (\d+)", text)
    event = re.search(r"\b(?:STATE FORM (?:\d+ )?|Event ID: )([A-Z0-9]{6}) ", text)
    # The certificate, "S0259", or on some forms of 2018 to 2022 another number, "IAALPD259" or "IAALP414_HFD".
    ids = [word for x, y, word in words if 150 < x < 295 and y < 105 and re.fullmatch(r"S\d{4}|IAALPD?\d{3}(?:_HFD)?", word)]
    dates = [word for x, y, word in words if x > 440 and 60 < y < 105 and re.fullmatch(r"\d\d/\d\d/\d{4}", word)]
    if not sheet or not event or len(ids) != 1 or len(dates) != 1:
        raise SourceError(f"the form prints {len(ids)} ids, {len(dates)} dates, survey {event and event[1]}")
    return ids[0], datetime.strptime(dates[0], "%m/%d/%Y").date(), event[1], int(sheet[1]), int(sheet[2])


def outcome(comments: str) -> str | None:
    """The state's sentences on what its complaint or incident investigations led to."""
    said = [one for part in comments.split("\n\n") for one in re.split(r"(?<=\.)\s+(?=[A-Z])", part)]
    return " ".join(one for one in said if "insuf" in one and re.search(r"complaint|incident|#\d+-[A-Z]\b", one, re.I)) or None


def parse_report(body: bytes) -> dict:
    """One report. ``kind`` is "form" when the whole Statement of Deficiencies was read.

    Otherwise its findings are not kept. "scan" has no text, "partly scanned" has
    sheets without text, and "letter" covers the reports used before the form and
    the fire inspector's reports. Pages after the form are the program's own plan
    of correction.
    """
    pages = pdf_pages(body)
    forms = [form for form in map(form_page, pages) if form]
    if not forms:
        return {"kind": "scan" if min(map(len, pages), default=0) < 20 else "letter"}
    headers = [sheet_header(words) for _, words in forms]
    program, day, event, _, last = headers[0]
    if any(header[:3] != (program, day, event) for header in headers):
        raise SourceError("the document holds more than one survey")
    address = [word.upper() for x, y, word in forms[0][1] if x > 240 and 105 < y < 145]
    report: dict = {"kind": "form", "program": program, "address": address, "date": day, "event": event}
    if [header[3] for header in headers] != list(range(1, last + 1)):
        return {**report, "kind": "partly scanned"}
    report["plan"] = len(pages) > len(forms)
    form = forms[0][0]
    sections: list[tuple[str, list[Line]]] = []
    expected = None
    for number, (_, words) in enumerate(forms, start=1):
        footer = min((y for x, y, _ in words if x < form.margin and y > 640), default=None)
        if footer is None:
            raise SourceError("a page of the form has no footer")
        text = [word for word in words if form.body < word[1] < footer - 2]
        report["plan"] = report["plan"] or any(x > form.prefix[1] + 40 for x, _, _ in text)
        for left, top, line in lines_of([word for word in text if word[0] < form.plan_column]):
            tag = _TAG.match(line) if left < form.text_left - 8 else None
            if tag and (tag[3] or "").lower().startswith("continued from"):
                # The form also prints this above a tag that it pushed whole to a new page.
                expected = tag[1] + tag[2]
                continue
            if tag:
                sections.append((tag[1] + tag[2], []))
                left, line = form.text_left, tag[3] or ""
            if not sections or (expected and sections[-1][0] != expected):
                raise SourceError(f"sheet {number} has text that belongs to no tag")
            expected = None
            sections[-1][1].append((left, top, line))
    opening = [paragraphs(lines[1:], form) for code, lines in sections if int(code[1:]) == 0]
    report["comments"] = without_people("\n\n".join(opening))
    report["citations"] = [parse_citation(code, lines, form) for code, lines in sections if int(code[1:])]
    return report


def parse_citation(tag: str, lines: list[Line], form: Layout) -> Citation:
    # The title may take two lines. A gap ends it.
    end = 1
    while end < len(lines) and 0 < lines[end][1] - lines[end - 1][1] < form.same_paragraph:
        end += 1
    title = " ".join(text for _, _, text in lines[:end])
    text = paragraphs(lines[end:], form)
    number = _RULE_NUMBER.match(title)
    cfr = re.match(r"CFR\(s\): (.+?)(?:\n\n|$)", text)  # where the new form prints the rule
    if number:
        code, title = number[1], number[2]
    elif cfr:
        code, text = cfr[1], text[cfr.end() :]
    else:
        raise SourceError(f"tag {tag} prints no rule number: {title[:60]}")
    found = _NOT_MET.search(text)
    rule = text[: found.start()].strip() if found else ""
    narrative = without_people(text[found.end() :].strip()) if found else None
    return Citation(code=code, description=f"{title}\n\n{rule}".strip() or None, narrative=narrative or None)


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


def read_visit(source: StateSource, home: Home, row: dict) -> Visit | None:
    """One visit, or None when its report is for another program."""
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
        raw={"listed_date": str(day), "listed_violations": listed, "revisit": row["isRevisit"] == "Yes"},
    )
    if (row["scannedCitation"] or "").strip():
        visit.raw["penalty_document"] = f"{SITE}/Home/ViewCitation?fileName={quote(row['scannedCitation'].strip())}"
    try:
        report = parse_report(source.fetch(visit.source_url)) if file_name else {"kind": "none"}
    except SourceError as exc:
        raise SourceError(f"{file_name}: {exc}") from exc
    if not is_for(report, home):
        print(f"  left out {home.external_id} {day} {file_name}: for {report['program']} at {' '.join(report['address'])}")
        return None
    # The list has typing errors in its dates. The report carries the survey's own.
    if "date" in report and abs((report["date"] - day).days) > 45:
        report = {"kind": "other date"}
    visit.visit_date = report.get("date", day)
    visit.raw["document"] = report["kind"]
    if report["kind"] != "form":
        # A listed 0 is not enough: the list shows 0 for some reports that do cite.
        if listed:
            visit.citations = listed_rules(source, row["id"])
            visit.citation_count = max(listed, len(visit.citations))
        return visit
    comments = report["comments"]
    visit.raw.update(event=report["event"], outcome=outcome(comments))
    if report["plan"]:
        visit.raw["plan_of_correction_in_report"] = True
    visit.narrative = comments or None
    visit.citations = report["citations"]
    if visit.citations or listed:
        visit.citation_count = max(listed, len(visit.citations))
    elif _NONE_CITED.search(comments) and not _SOME_CITED.search(comments):
        visit.citation_count = 0
    return visit


def is_for(report: dict, home: Home) -> bool:
    """Whether the report is this program's. Campuses hold two certificates, and some reports are misfiled."""
    if "program" not in report:
        return True  # nothing could be read from it
    if report["program"].startswith("S"):
        return report["program"] == home.license_number
    # The other number isn't the certificate, so go by the house number.
    return bool(home.street) and home.street.split()[0].upper() in report["address"]


def same_survey(first: Visit, second: Visit) -> bool:
    """One survey can be listed twice: as a complaint and as a revisit, or as a scan and as text."""
    if first.visit_date != second.visit_date:
        return False
    if first.raw.get("event") and second.raw.get("event"):
        return first.raw["event"] == second.raw["event"]
    rules = [sorted(cite.code.removeprefix("481-") for cite in visit.citations) for visit in (first, second)]
    return bool(rules[0]) and rules[0] == rules[1]


def joined(first: Visit, second: Visit) -> Visit:
    """The copy that could be read, with the types of both."""
    kept, other = (second, first) if second.raw["document"] == "form" != first.raw["document"] else (first, second)
    kinds = [*first.visit_type.split(", "), *second.visit_type.split(", ")]
    # "Visit" stands for a row without a type.
    kept.visit_type = ", ".join(kind for kind in dict.fromkeys(kinds) if kind != "Visit") or "Visit"
    kept.is_complaint = first.is_complaint or second.is_complaint
    kept.raw["also_listed_as"] = other.event_id
    if "penalty_document" in other.raw:
        kept.raw.setdefault("penalty_document", other.raw["penalty_document"])
    return kept


def read_home(source: StateSource, home: Home) -> Home:
    shown = details(source.text(home.source_url))
    if shown.get("License #") != home.license_number or not shown.get("Status"):
        raise SourceError(f"the details page shows certificate {shown.get('License #')}, status {shown.get('Status')}")
    if shown["Status"] != "Active" or shown.get("Close Date"):
        home.license_status = "CLOSED" if shown.get("Close Date") else shown["Status"].upper()
    rows = read_list(source, f"{SITE}/home/VisitListAjax?id={home.external_id}", {})
    for row in rows:
        visit = read_visit(source, home, row)
        if visit is None:
            continue
        twin = next((number for number, one in enumerate(home.visits) if same_survey(one, visit)), None)
        if twin is None:
            home.visits.append(visit)
        else:
            home.visits[twin] = joined(home.visits[twin], visit)
    home.visits_complete = True
    return home
