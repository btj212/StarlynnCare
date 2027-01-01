"""Nevada: residential facilities for groups, the state's licence for assisted living.

One public tool is read, the state's Licensee Search. A search lists every active
licence. "View Detail" opens a home's page with its inspections since mid-2016, and
"SOD/POC" on each row answers with that inspection's Statement of Deficiencies as a PDF.

The home page only opens in a visit that began at the search page, as in a browser.
The site's answer to any other request is a short goodbye page, so a visit that
ended is started again once.

On the form, the left column holds the rule and, after "Inspector Comments:", what
the inspector found. The right column is the home's own plan of correction.
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
from datetime import date, datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from new_state_records import Citation, Home, Visit
from state_source import SourceError, StateSource

AGENCY = "NV-HCQC"
MIN_GAP_S = 2.5

SEARCH = (
    "https://nvdpbh.aithent.com/Protected/LIC/LicenseeSearch.aspx"
    "?Program=HHF&PubliSearch=Y&returnURL=%7E%2FLogin.aspx%3FTI%3D0"
)
FIELD = "ctl00$ContentPlaceHolder1$"
LICENSE_TYPE = f"{FIELD}ucLicenseeSearchPublic$cmbLicenseType"
GROUPS = "AGC"  # the form's value for "RESIDENTIAL FACILITY FOR GROUPS"
HOMES_GRID = "ucLicenseeSearchResult$ResultsGrid"
VISITS_GRID = "ucSODgrid$ResultsGrid"

FACILITY_TYPE = "Residential Facility for Groups"
STATUSES = {"Active": "LICENSED"}
# A licence with none of these is for mental illness or intellectual disability alone.
ELDER_ENDORSEMENTS = ("ELDERLY", "ALZHEIMER", "ASSISTED LIVING")
MEMORY_CARE_SOURCE = "Nevada licensee search: Alzheimer's disease endorsement on the license"

# The scope and severity letter after "SS=". Nevada's own text gives the same level as "Severity: 2".
LEVELS = {letter: 1 + n // 3 for n, letter in enumerate("ABCDEFGHIJKL")}

Word = tuple[float, float, str]  # left, top, text
Line = tuple[float, str]  # top, text of the whole line


# ---------------------------------------------------------------- form pages


def form_data(page: str) -> dict[str, str]:
    """What a browser would send back for this page's form, buttons left out."""
    soup = BeautifulSoup(page, "html.parser")
    data: dict[str, str] = {}
    for tag in soup.select("form input[name]"):
        kind = tag.get("type", "text")
        if tag.has_attr("disabled") or kind in ("submit", "button", "image"):
            continue
        if kind not in ("radio", "checkbox") or tag.has_attr("checked"):
            data[tag["name"]] = tag.get("value", "")
    for tag in soup.select("form select[name]"):
        option = tag.select_one("option[selected]") or tag.select_one("option")
        if not tag.has_attr("disabled"):
            data[tag["name"]] = option.get("value", "") if option else ""
    return data


def post_back(source: StateSource, at: str, page: str, control: str, argument: str = "", **fields: str) -> bytes:
    data = {**form_data(page), **fields, "__EVENTTARGET": FIELD + control, "__EVENTARGUMENT": argument}
    return source.fetch(at, method="POST", data=data, use_cache=False)


def readable(body: bytes) -> str:
    return body.decode("utf-8", "replace")


def grid_rows(page: str, grid: str) -> list:
    """The data rows of one table, without its heading and pager."""
    table = BeautifulSoup(page, "html.parser").select_one("#" + (FIELD + grid).replace("$", "_"))
    return [row for row in table.select("tr") if row.select_one("span[id*=_ResultsGrid_ctl]")] if table else []


def record_count(page: str, grid: str) -> int:
    """The total the site prints under a table ("1-10 of 448 records")."""
    label = (FIELD + grid.replace("ResultsGrid", "FooterCount")).replace("$", "_")
    tag = BeautifulSoup(page, "html.parser").select_one(f"#{label}")
    found = re.search(r"of (\d+) records", tag.get_text()) if tag else None
    return int(found[1]) if found else 0


def next_page(source: StateSource, at: str, page: str, grid: str, number: int) -> str:
    if f"'{FIELD}{grid}','Page${number}'" not in html.unescape(page):
        raise SourceError(f"a list ends before page {number}")
    return readable(post_back(source, at, page, grid, f"Page${number}"))


# ---------------------------------------------------------------- licence list

_SMALL = {"and", "or", "of", "in", "the", "a", "at", "by", "for", "to", "on"}
_CAPITALS = {"II", "III", "IV", "VI", "VII", "VIII", "IX", "NE", "SE"}
# Short words with no vowel that are not initials.
_SHORT = {"ST", "DR", "RD", "LN", "CT", "CRT", "PL", "MT", "FT", "STR", "TRL", "TR", "HWY", "BLVD", "PKWY", "BLDG", "MR", "MRS", "JR", "SR"}


def title_case(text: str) -> str:
    """The state prints names and addresses in capitals."""

    def word(match: re.Match[str]) -> str:
        raw = match[0]
        initials = 1 < len(raw) < 5 and raw.upper() not in _SHORT and not re.search("[AEIOUY']", raw, re.I)
        if raw.upper() in _CAPITALS or initials:
            return raw.upper()
        if match.start() and text[match.start() - 1].isdigit():
            return raw.lower()
        if raw.lower() in _SMALL and match.start() and text[match.start() - 1] == " ":
            return raw.lower()
        if re.match("[OD]'[A-Z]{3}", raw):
            return raw[:3] + raw[3:].lower()
        return raw.capitalize()

    text = " ".join(text.split())
    return re.sub(r"[A-Za-z][A-Za-z']*", word, text)


def to_date(text: str) -> date:
    try:
        return datetime.strptime(text.split()[0], "%m/%d/%Y").date()
    except (ValueError, IndexError) as exc:
        raise SourceError(f"not a date: {text[:40]!r}") from exc


def listed_home(row) -> tuple[Home, str]:  # noqa: ANN001
    """One row of the licence list, and the address of the home's page."""
    hidden = {tag["name"].rsplit("$", 1)[-1]: tag.get("value", "").strip() for tag in row.select("input[name]")}
    cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
    opened = re.search(r"window\.open\('(/Protected/INS/SODPublicView\.aspx\?[^']+)'", html.unescape(str(row)))
    number = hidden.get("hfLicenseNumber", "")
    if not opened or len(cells) < 13 or not number.isdigit() or not cells[2].startswith(f"{number}-AGC"):
        raise SourceError(f"licence row not understood: {cells[:3]}")
    endorsements = [part.strip() for part in hidden["hdnEndorsement"].split(",") if part.strip()]
    beds = int(cells[11]) if cells[11].isdigit() else 0
    home = Home(
        external_id=number,
        name=title_case(hidden["hfName"]),
        city="",  # the list runs street and city together; the home's page has them apart
        county=title_case(hidden["hdCounty"]) or None,
        phone=cells[7] or None,
        beds=beds or None,
        source_url=SEARCH,
        facility_type=FACILITY_TYPE,
        license_number=cells[2],
        license_type="; ".join(part.capitalize() for part in endorsements) or None,
        license_status=STATUSES.get(cells[3], cells[3].upper()),
        license_expiration=to_date(cells[4]),
    )
    home.memory_care = "ALZHEIMER" in hidden["hdnEndorsement"]
    home.memory_care_source = MEMORY_CARE_SOURCE if home.memory_care else None
    return home, urljoin(SEARCH, opened[1])


def in_scope(home: Home) -> bool:
    """Homes for older adults. The state's list also holds a made-up test account."""
    endorsed = (home.license_type or "").upper()
    return "TEST ACCOUNT" not in home.name.upper() and (not endorsed or any(k in endorsed for k in ELDER_ENDORSEMENTS))


_addresses: dict[str, str] = {}


def roster(source: StateSource) -> list[Home]:
    first = source.text(SEARCH, use_cache=False)
    page = readable(post_back(source, SEARCH, first, "ucLicenseeSearchPublic$cmbLicenseType", **{LICENSE_TYPE: GROUPS}))
    page = readable(post_back(source, SEARCH, page, "CommonLinkButton1", **{LICENSE_TYPE: GROUPS}))
    total = record_count(page, HOMES_GRID)
    homes: list[Home] = []
    number = 1
    while True:
        rows = grid_rows(page, HOMES_GRID)
        for home, address in map(listed_home, rows):
            homes.append(home)
            _addresses[home.external_id] = address
        if not rows or len(homes) >= total:
            break
        number += 1
        page = next_page(source, SEARCH, page, HOMES_GRID, number)
    if not total or len(homes) != total:
        raise SourceError(f"the state lists {total} licences but {len(homes)} were read")
    return sorted(filter(in_scope, homes), key=lambda home: -(home.beds or 0))


# ---------------------------------------------------------------- PDF text

# Left edges of the form's columns, in points: tag, findings, tag again, plan, date.
TEXT_LEFT, SECOND_TAG_LEFT, PLAN_LEFT, DATE_LEFT = 92.0, 280.0, 332.0, 517.0


def pdf_pages(body: bytes) -> list[list[Word]]:
    """Words with their place on each page, in points from the top left."""
    if not body.startswith(b"%PDF"):
        raise SourceError("an inspection report is not a PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as file:
        file.write(body)
        file.flush()
        done = subprocess.run(["pdftotext", "-bbox", file.name, "-"], capture_output=True, timeout=120, check=False)
    if done.returncode:
        raise SourceError(f"pdftotext failed: {done.stderr.decode('utf-8', 'replace')[:120]}")
    pages = []
    for page in re.findall(r"<page [^>]*>(.*?)</page>", readable(done.stdout), re.S):
        words = re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)"[^>]*>(.*?)</word>', page)
        pages.append([(float(left), float(top), html.unescape(text)) for left, top, text in words])
    return pages


def lines_of(words: list[Word]) -> list[Line]:
    """Words joined into lines, top to bottom."""
    rows: list[list[Word]] = []
    for word in sorted(words, key=lambda item: (item[1], item[0])):
        if rows and word[1] - rows[-1][0][1] < 4:
            rows[-1].append(word)
        else:
            rows.append([word])
    return [(row[0][1], " ".join(text for _, _, text in sorted(row))) for row in rows]


def paragraphs(pages: list[list[Line]]) -> str:
    """Lines put back into paragraphs. An empty line on the form starts a new one."""
    text, last = "", None
    for lines in pages:
        for n, (top, line) in enumerate(lines):
            if not text:
                text = line
            elif n and top - last > 15:
                text += "\n\n" + line
            else:
                text += ("" if re.search(r"\w-$", text) else " ") + line
            last = top
    return text.strip()


# ---------------------------------------------------------------- one report

_TAG_START = re.compile(r"^(?:RFG|(?:[A-Z]{1,2} ?)?\d{4}\b)")
_TAG = re.compile(r"^((?:[A-Z]{1,3} ?)?\d{4})-? ?(.*?) ?(?:SS= ?([A-L])?)?$")
_COMMENTS = re.compile(r"\s*Inspector Comments:?\s*", re.I)
_LEVEL = re.compile(r"\bSeverity:? ?(?:Level )?([1-4])\b[;,.]? ?(?:Scope:? ?(?:Level )?([1-3])\b)?", re.I)
_REPEAT = re.compile(r"\b(?:this (?:is|was) a|is a|was a) repeat(?:ed)? (?:deficiency|citation)", re.I)
_NONE_CITED = re.compile(
    r"\bno (?:regulatory |new |other |further )?deficienc(?:y|ies) (?:was|were|are)(?: \w+)?(?: cited| identified| noted| found| issued)?"
    r"|\bthere (?:was|were) no (?:regulatory )?deficienc(?:y|ies)",
    re.I,
)
_SOME_CITED = re.compile(r"\bthe following (?:are |is |regulatory |is a |are the )*(?:regulatory )?deficienc(?:y|ies)", re.I)
_RESULT_OF = re.compile(
    r"generated as (?:a|the) result of\s*(?:(?:an|a|the)\b ?)?(.{3,160}?)"
    r",? (?:conducted|completed|initiated|performed|concluded|that was|which was|was |at your|in your|at the|on \d)",
    re.I,
)
_COMPLAINTS_SEEN = re.compile(
    r"\bcomplaints? (?:was|were) investigated|\bcomplaints? investigated\b|\binvestigat\w+ of (?:the )?complaint|\bcomplaint investigation\b"
    r"|\bcomplaint ?(?:intake )?#? ?(?:NV)?\d{4,}",
    re.I,
)
_NO_COMPLAINTS = re.compile(r"\b(?:no|zero) complaints? (?:was |were )?investigated", re.I)

# People. Inspectors write "Resident #1"; the home's plan may use real names.
_TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.? (?!Clean\b)(?:[A-Z][\w'’-]+|[A-Z]\.)(?: [A-Z][\w'’-]+)?")
REMOVED = "[name removed]"


def without_people(text: str) -> str:
    return _TITLED.sub(REMOVED, text)


def read_sections(pages: list[list[Word]]) -> list[dict]:
    """The form's body, one entry per tag: {"tag", "text", "plan"}, pages kept apart."""
    sections: list[dict] = []
    for number, words in enumerate(pages, start=1):
        head = max((top for left, top, text in words if text == "DEFICIENCY)" and left > PLAN_LEFT and top < 230), default=None)
        foot = min((top for left, top, _ in words if left < 38.5 and top > 600), default=None)
        if head is None or foot is None:
            raise SourceError(f"report page {number} is not the state's form")
        body = [word for word in words if head + 8 < word[1] < foot - 2]
        starts: list[tuple[float, dict]] = []
        for top, text in lines_of([word for word in body if word[0] < TEXT_LEFT]):
            if _TAG_START.match(text) and not (starts and starts[-1][1]["tag"] == "RFG"):
                starts.append((top, {"tag": text, "text": [], "plan": []}))
            elif starts:
                starts[-1][1]["tag"] += " " + text
            elif sections and re.fullmatch(r"SS= ?[A-L]", text):
                # The tag is the last line of one page and its level the first line of the next.
                sections[-1]["tag"] += " " + text
            else:
                raise SourceError(f"report page {number} has a tag column that starts with {text[:20]!r}")
        open_section = sections[-1] if sections else None
        sections += [section for _, section in starts]
        for key, left, right in (("text", TEXT_LEFT, SECOND_TAG_LEFT), ("plan", PLAN_LEFT, DATE_LEFT)):
            column = lines_of([word for word in body if left <= word[0] < right])
            bounds = [(float("-inf"), open_section), *starts, (float("inf"), None)]
            for (begin, section), (end, _) in zip(bounds, bounds[1:]):
                lines = [line for line in column if begin - 3 <= line[0] < end - 3]
                if lines and section is None:
                    raise SourceError(f"report page {number} has text that belongs to no tag")
                if lines:
                    section[key].append(lines)
    return sections


def parse_citation(tag: re.Match[str], text: str) -> Citation:
    found = _COMMENTS.search(text)
    rule = text[: found.start()] if found else text
    narrative = without_people(text[found.end():]) if found else ""
    level = _LEVEL.search(narrative)
    return Citation(
        code=tag[1],
        description=rule.strip() or None,
        narrative=narrative.strip() or None,
        # The inspector's own words first: on a few forms the letter says another level.
        severity_raw=level[0].strip(" ;,.") if level else f"SS= {tag[3]}" if tag[3] else None,
        severity=int(level[1]) if level else LEVELS[tag[3]] if tag[3] else None,
        is_repeat=bool(_REPEAT.search(narrative)),
    )


def parse_report(body: bytes) -> dict:
    """One Statement of Deficiencies: who and when it is for, the opening comments and the tags."""
    pages = pdf_pages(body)
    if min(map(len, pages), default=0) < 30:
        raise SourceError("a report page has no text")
    head = [word for word in pages[0] if word[1] < 150]
    days = [text for left, top, text in head if left > 440 and top > 60 and re.fullmatch(r"\d\d?/\d\d?/\d{4}", text)]
    numbers = [text for left, top, text in head if 180 < left < 330 and 70 < top < 110 and re.fullmatch(r"\d{2,6}", text)]
    event = re.search(r"Event ID: ?([A-Z0-9]{6})\b", " ".join(text for _, _, text in pages[0]))
    report = {
        "date": to_date(days[0]) if days else None,
        "home_id": numbers[0] if numbers else None,
        "event": event[1] if event else None,
        "comments": "",
        "citations": [],
        "says_none": False,
        "plans": 0,
    }
    opening = []
    for section in read_sections(pages):
        tag = _TAG.match(re.sub(r"^RFG (?=\d)", "RFG ", section["tag"]))
        if not tag:
            raise SourceError(f"tag not understood: {section['tag'][:40]!r}")
        text = paragraphs(section["text"])
        if int(tag[1][-4:]) <= 1:
            opening.append(text)
            report["says_none"] = report["says_none"] or "No Defici" in tag[2]
        else:
            report["citations"].append(parse_citation(tag, text))
            # The home writes its plan and often names its staff, so only its presence is kept.
            report["plans"] += bool(section["plan"])
    # The newer form puts a page of standing text before the inspector's comments.
    comments = "\n\n".join(opening)
    found = _COMMENTS.search(comments)
    report["says_none"] = report["says_none"] or bool(found and _NONE_CITED.search(comments[: found.start()]))
    comments = comments[found.end():] if found else re.sub(r"^Initial Comments ?-?\s*", "", comments)
    report["comments"] = without_people(comments)
    return report


def visit_type(comments: str) -> str:
    """What the state says the visit was: "generated as a result of <this> conducted on"."""
    found = _RESULT_OF.search(" ".join(comments.split()))
    words = re.sub(r",? complete$", "", found[1].strip(" ,.")) if found else ""
    return words[:1].upper() + words[1:] if words else "Inspection"


def outcome(comments: str) -> str | None:
    """The state's sentences on whether a complaint was substantiated."""
    sentences = re.split(r"(?<=[.:])\s+(?=[A-Z0-9])", " ".join(comments.split()))
    return " ".join(one for one in sentences if re.search(r"\bun?sub\w*ted\b|\bsub\w*tiated\b", one, re.I)) or None


def build_visit(home_id: str, row: dict[str, str], report: dict) -> Visit:
    day = to_date(row["date"])
    event = row["event"] if row["event"] != "N/A" else None
    # The list can say 9CPU12 where the report says 9CPU11: one case, so the last two digits may differ.
    same_event = not (event and report["event"]) or event[:4] == report["event"][:4]
    if report["date"] != day or report["home_id"] not in (home_id, None) or not same_event:
        raise SourceError(
            f"inspection {row['number']} is listed as {day} {event}, but its report says "
            f"{report['date']} {report['event']} for home {report['home_id']}"
        )
    comments, kind = report["comments"], visit_type(report["comments"])
    found = [cite for cite in report["citations"] if cite.narrative]
    bare = [cite for cite in report["citations"] if not cite.narrative]
    raw: dict = {"inspection_number": row["number"]}
    if event:
        raw["event_id"] = event
    # The visit list leaves the grade out now and then, though the report gives it.
    given = re.search(r"\breceived an? (?:re-?survey )?(?:letter )?grade (?:of )?[\"“]?([A-D])\b", " ".join(comments.split()))
    if row["grade"] or given:
        raw["grade"] = row["grade"] or given[1]
    # A return visit (event ids ending in 12, 13 ...) prints every tag of the visit before.
    # Tags still not met carry findings. Tags that were put right carry the rule alone.
    follow_up = bool(event and re.search(r"(?!11)\d\d$", event)) or bool(
        re.search(r"re-?visit|re-?survey|re-?grad|follow[- ]?up", kind, re.I)
    )
    if bare and follow_up:
        raw["tags_listed_without_findings"] = [cite.code for cite in bare]
        citations = found
    else:
        citations = report["citations"]
    if report["plans"]:
        raw["plan_of_correction_on_form"] = True
    count: int | None = len(citations)
    if not citations:
        none_cited = report["says_none"] or (_NONE_CITED.search(comments) and not _SOME_CITED.search(comments))
        count = 0 if none_cited else None
    said = outcome(comments)
    if said:
        raw["outcome"] = said
    return Visit(
        event_id=row["number"],
        visit_date=day,
        visit_type=kind,
        is_complaint="complaint" in kind.lower()
        or bool(_COMPLAINTS_SEEN.search(comments) and not _NO_COMPLAINTS.search(comments)),
        source_url=SEARCH,
        citations=citations,
        citation_count=count,
        narrative=comments or None,
        raw=raw,
    )


# ---------------------------------------------------------------- one home


def span(page: str, name: str) -> str:
    tag = BeautifulSoup(page, "html.parser").select_one(f"#ctl00_ContentPlaceHolder1_EducatorProfile1_{name}")
    return tag.get_text(" ", strip=True) if tag else ""


def open_home(source: StateSource, home: Home) -> tuple[str, str]:
    at = _addresses[home.external_id]
    for _ in range(2):
        page = source.text(at, use_cache=False)
        if home.license_number and home.license_number in page:
            return at, page
        # The visit ended. Begin again at the search page, as a browser would.
        source.text(SEARCH, use_cache=False)
    raise SourceError("the home's page did not open")


def visit_rows(page: str) -> list[dict[str, str]]:
    rows = []
    for row in grid_rows(page, VISITS_GRID):
        cells = {tag["id"].rsplit("_", 1)[-1]: tag.get_text(" ", strip=True) for tag in row.select("span[id]")}
        link = row.select_one("a[id$=lnkStatementOfDeficiency]")
        if not link or not cells.get("lblInspectionNumber", "").isdigit():
            raise SourceError("an inspection row is not understood")
        rows.append({
            "date": cells["lblInspectionEndDate"],
            "number": cells["lblInspectionNumber"],
            "event": cells["lblAspenEventId"] or "N/A",
            "grade": cells["lblGrade"],
            "control": link["id"].removeprefix("ctl00_ContentPlaceHolder1_").replace("_", "$"),
        })
    return rows


def read_home(source: StateSource, home: Home) -> Home:
    at, page = open_home(source, home)
    place = re.match(r"(.+), NV (\d{5})", span(page, "lblState"))
    if not place or title_case(span(page, "lblName")) != home.name:
        raise SourceError("the home's page shows another name or no address")
    home.street = title_case(span(page, "lblAddressLine2")) or None
    home.city, home.zip = title_case(re.sub(r"^N\.? LAS", "NORTH LAS", place[1].strip())), place[2]

    home.visits = []
    total = record_count(page, VISITS_GRID)
    number = 1
    while len(home.visits) < total:
        rows = visit_rows(page)
        for row in rows:
            report = parse_report(post_back(source, at, page, row["control"]))
            home.visits.append(build_visit(home.external_id, row, report))
        if not rows:
            break
        if len(home.visits) < total:
            number += 1
            page = next_page(source, at, page, VISITS_GRID, number)
    if len(home.visits) != total or (not total and "Statement of Deficiency" not in page):
        raise SourceError(f"the state lists {total} inspections but {len(home.visits)} were read")
    home.visits_complete = True
    return home
