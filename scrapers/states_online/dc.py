"""District of Columbia: assisted living residences.

Two things on the DC Health site are read:
  * Assisted Living Residences Directory: every licensed home with its bed count, as a PDF.
  * Assisted Living Residences Survey Reports: one page per home, with report PDFs by year.

Most reports before 2025 are scanned paper with no text. Those visits are kept
with their date, type and link, and no citation count. Newer reports are the
District's Statement of Deficiencies with text. Under each tag it prints the
rule, then what the surveyor found, which opens with "Based on".
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime
from urllib.parse import unquote, urljoin

from bs4 import BeautifulSoup, Tag

from new_state_records import Citation, Home, Visit, slugify
from state_source import SourceError, StateSource

AGENCY = "DC-HEALTH"
MIN_GAP_S = 2.5

SITE = "https://dchealth.dc.gov"
DIRECTORY = f"{SITE}/node/187532"
REPORTS = f"{SITE}/node/167282"

# The directory prints no license number, and the two lists spell names their own
# way, so each home is tied to its survey page here. Key: the first words of the
# directory's address. Value: the state id, and the home's name on the survey list.
# The id is the license number printed on the home's reports. Where no report with
# text shows one, it is made from the address. Never change an id once it is stored.
PRIVATE = "private"
HOMES: dict[str, tuple[str, str | None]] = {
    "1017 48th": ("ALR-0055", "Luminous Health Care Services LLC"),
    "1320 Main": ("ALR-0042", "Abrams Assisted Living"),
    "1330 Massachusetts": ("ALR-0037", "The Residences At Thomas Circle"),
    "1650 Kenilworth": ("ALR-0044", "The Residences at Kenilworth Park"),
    "1916 15th": ("ALR-0054", "Comfort Senior Care"),
    "2100 Massachusetts": ("ALR-0047", "Inspir at Embassy Row"),
    "3050 Military": ("ALR-0010", "Ingleside at Rock Creek"),
    "3341 Martin": ("ALR-0048", "Arise Assisted Living"),
    "3343 Martin": ("ALR-0049", "Arise Assisted Living"),
    "4231 Clay": ("ALR-0046", "Pleasure Luxurious Assisted Living"),
    "4237 Eads": ("ALR-0052", "Luxurious Living"),
    "4315 Minnesota": ("4315-minnesota-avenue-ne", None),
    "4501 Blaine": ("4501-blaine-street-ne", "The Residences at Benning Metro"),
    "4656 Livingston": ("ALR-0041", "Livingston Place"),
    "4865 MacArthur": ("4865-macarthur-boulevard-nw", "The Fitzgerald of Palisades"),
    "4901 Connecticut": ("ALR-0003", "Forest Hills of DC"),
    "5100 Georgia": ("ALR-0040", "Maple Heights (Paradise at Georgia Avenue, LLC D/b/a Maple Heights)"),
    "5111 Connecticut": ("ALR-0030", "Sunrise Assisted Living On Conn. Ave."),
    "5420 Connecticut": ("ALR-0039", "Chevy Chase House"),
    "5425 Western": ("ALR-0002", "Lisner Louise Dickson Hurt Home"),
    "5901 MacArthur": ("ALR-0006", "Grand Oaks Assisted Living"),
    "6200 Oregon": ("ALR-0001", "The Army Distaff Foundation, Inc."),
    # The District keeps this home's address private. Its older file names give a
    # street, so its visits link to its survey page and not to the files.
    PRIVATE: ("ALR-0027", "Joye Assisted Living Services"),
}
PRIVATE_ID = HOMES[PRIVATE][0]
# The survey list links to this home's page, but the site answers 403 there
# (read January 1, 2027). Take the name out once the page opens.
REFUSED = {"The Residences at Benning Metro"}
# On the survey list but not in the directory of licensed homes.
NOT_LICENSED = {"Forest Side Memory Care"}
# The same scanned pages are posted for Forest Hills and for Forest Side, and a
# scan can't show whose they are.
LEFT_OUT = {"Forest Hills survey 6-24-22.pdf"}

Word = tuple[float, float, str]  # left, top, text
Line = tuple[float, float, str]  # left, top, text of the whole line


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
    return words_of(done.stdout.decode("utf-8", "replace"))


def words_of(listing: str) -> list[list[Word]]:
    pages = []
    for page in re.findall(r"<page [^>]*>(.*?)</page>", listing, re.S):
        words = re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)"[^>]*>(.*?)</word>', page)
        pages.append([(float(left), float(top), html.unescape(text).replace("\u2011", "-")) for left, top, text in words])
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

# Left edges of the directory's columns: name, address, ward, administrator, phone, beds.
COLUMNS = (0, 137, 225, 260, 430, 530)


def parse_directory(body: bytes) -> list[Home]:
    """Every row of the table. A row starts level with its bed count, and can run on to the next page."""
    words = [(left, top + 792 * page, text) for page, each in enumerate(pdf_pages(body)) for left, top, text in each]
    printed = sum(text == "Washington," for _, _, text in words)
    starts = [top for left, top, text in lines_of([word for word in words if word[0] >= COLUMNS[5]]) if text.isdigit()]
    end_of_table = min((top for _, top, text in words if text == "Updated:"), default=1e6)
    homes: list[Home] = []
    for start, end in zip(starts, [*starts[1:], end_of_table]):
        row = [word for word in words if start - 4 < word[1] < end - 4]
        cells = [
            " ".join(text for _, _, text in lines_of([word for word in row if left <= word[0] < right]))
            for left, right in zip(COLUMNS, [*COLUMNS[1:], 999])
        ]
        homes.append(directory_home(cells))
    private = sum(home.street is None for home in homes)
    if not homes or len(homes) != printed + private or private > 1:
        raise SourceError(f"directory prints {printed} addresses but {len(homes)} homes were read")
    return homes


def directory_home(cells: list[str]) -> Home:
    name, address, _, _, phone, beds = cells
    place = re.match(r"(.+?),? Washington, DC (\d{5})$", address)
    private = "publicly disclosed" in address
    phone_found = re.search(r"\(\d{3}\) \d{3}-\d{4}", phone)
    if not (place or private) or not name:
        raise SourceError(f"directory row not understood: {name[:40]} / {address[:60]}")
    name = re.sub(r"\s*\[EPD Waiver\]", "", name).replace("Louise- ", "Louise-")
    operator, _, known_as = name.partition(" dba ")
    return Home(
        external_id="",
        name=known_as or name,
        operator_name=operator if known_as else None,
        street=re.sub(r"(\d) (st|nd|rd|th)\b", r"\1\2", place[1]) if place else None,
        city="Washington",
        zip=place[2] if place else None,
        phone=phone_found[0] if phone_found else None,
        beds=int(re.match(r"\d+", beds)[0]),
        facility_type="Assisted Living Residence",
        license_type="Assisted Living Residence",
        license_status="LICENSED",
        source_url=REPORTS,
    )


def known_home(home: Home) -> tuple[str, str | None] | None:
    return next((value for key, value in HOMES.items() if (home.street or PRIVATE).startswith(key)), None)


def roster(source: StateSource) -> list[Home]:
    files = pdf_links(content(source.text(DIRECTORY, use_cache=False)))
    if len(files) != 1:
        raise SourceError(f"the directory page has {len(files)} files")
    homes = parse_directory(source.fetch(urljoin(SITE, files[0]["href"]), use_cache=False))
    survey_list = content(source.text(REPORTS, use_cache=False))
    pages = {link.get_text(" ", strip=True): urljoin(SITE, link["href"]) for link in survey_list.select("li a[href]")}
    for name in pages.keys() - {value[1] for value in HOMES.values()} - NOT_LICENSED:
        print(f"  the survey list has a home that is not in the table: {name}")
    for home in homes:
        known = known_home(home)
        if known is None:
            # read_home reports it as failed, so a new home is never missed or guessed at.
            home.external_id = slugify(f"{home.name} {home.street}")
            continue
        home.external_id = known[0]
        home.license_number = known[0] if known[0].startswith("ALR-") else None
        if known[1] and known[1] not in REFUSED:
            if known[1] not in pages:
                raise SourceError(f"the survey list no longer has {known[1]}")
            home.source_url = pages[known[1]]
    return sorted(homes, key=lambda home: -(home.beds or 0))


# ---------------------------------------------------------------- survey pages


def content(page: str) -> Tag:
    found = BeautifulSoup(page, "html.parser").select_one("#region-content")
    if found is None:
        raise SourceError("the page has no content region")
    return found


def pdf_links(region: Tag) -> list[Tag]:
    return [link for link in region.select("a[href]") if "/sites/default/files/" in link["href"] and ".pdf" in link["href"].lower()]


@dataclass
class File:
    url: str
    name: str  # the file's own name
    label: str  # the words of the link, or "Licensure Inspection" on a year page


def read_files(source: StateSource, address: str) -> tuple[list[File], bool]:
    """Every report file of a home, and whether each listed year could be opened."""
    region = content(source.text(address, use_cache=False))
    files = [make_file(link, None) for link in pdf_links(region)]
    complete = True
    opened: set[str] = set()
    for link in region.select("li a[href]"):
        label = link.get_text(" ", strip=True)
        if not re.fullmatch(r"Licensure Inspections?", label):
            continue
        heading = link.find_parent(["ul", "ol"]).find_previous_sibling()
        year = re.search(r"20\d\d", heading.get_text() if heading else "")
        # One link is typed "/node4/1834271".
        url = urljoin(SITE, re.sub(r"^/node\d+/(?=\d+$)", "/node/", link["href"]))
        page = content(source.text(url, use_cache=False))
        title = page.find("h1").get_text(" ", strip=True)
        if "Licensure Inspection Report" not in title:
            raise SourceError(f"{url} is headed {title}")
        # Some years lead to another year's page. The right one isn't linked.
        complete = complete and bool(year) and year[0] in title
        if url not in opened:
            opened.add(url)
            found = [make_file(one, "Licensure inspection") for one in pdf_links(page)]
            if not found:
                raise SourceError(f"{url} has no report files")
            files += found
    return files, complete


def make_file(link: Tag, label: str | None) -> File:
    url = urljoin(SITE, link["href"])
    return File(url, unquote(url.rsplit("/", 1)[1]), label or link.get_text(" ", strip=True))


# ---------------------------------------------------------------- file names

_SPLIT_DATE = re.compile(r"(?<!\d)(\d{1,2})[-.](\d{1,2})[-.](\d{4}|\d\d)(?!\d)")
_SOLID_DATE = re.compile(r"(?<!\d)(\d\d)(\d\d)(20\d\d)(?!\d)")


def dates_in(name: str) -> list[date]:
    found = []
    for pattern in (_SPLIT_DATE, _SOLID_DATE):
        for match in pattern.finditer(name):
            year = int(match[3]) % 100 + 2000
            try:
                found.append((match.start(), date(year, int(match[1]), int(match[2]))))
            except ValueError:
                continue
    return [day for _, day in sorted(found)]


def survey_date(name: str) -> date | None:
    """The survey's date in a file name. None when the name leaves a doubt.

    "POC_Ingleside_07312019_08302019" is the survey and then the plan of
    correction. A later first date, or a date that follows "POC" alone, may be
    the plan's.
    """
    days = dates_in(name)
    if not days or any(day < days[0] for day in days[1:]) or re.search(r"(?<!survey )\bPOC \d\d?-\d\d?-\d\d", name):
        return None
    return days[0]


def scan_type(file: File) -> tuple[str, bool]:
    """The visit's type from the link and the file name, and whether it says complaint."""
    words = f"{file.label} {file.name}"
    if re.search(r"complaint|\bCPOC_", words, re.I):
        return "Complaint investigation", True
    if re.search(r"follow", words, re.I):
        return "Follow-up survey", False
    if re.search(r"monitoring", words, re.I):
        return "Monitoring survey", False
    if re.search(r"annual", words, re.I):
        return "Annual survey", False
    if re.search(r"licensure", words, re.I):
        return "Licensure inspection", False
    return "Survey", False


# ---------------------------------------------------------------- one report

# Left edge of the findings on the form.
TEXT_LEFT = 68.0
# Left edge of the half kept for the home's plan of correction, on the form used
# until October 2026 and on the one used since.
PLAN_COLUMN = {"old": 293.0, "new": 283.0}

_LABELS = ("(X1) PROVIDER/SUPPLIER/CLIA", "(X3) DATE SURVEY", "(X4) ID")
_SHEET = re.compile(r"If continuation sheet (?:Page )?(\d+) of (\d+)")
# The new form can print a tag twice: "R0383 R0383 Reporting Complaints".
_TAG = re.compile(r"^R ?(\d{3,4})(?: R\1)?(?: (.*))?$")
_CONTINUED = re.compile(r"^Continued from page \d+", re.I)
_COMMENTS = ("R000", "R0000")
_FOOTER = ("Health", "Office", "STATE", "LABORATORY")
_INITIAL = re.compile(r"^(?:0000 )?Initial Comments$")
_FOUND = re.compile(r"^Based\b")


@dataclass
class Report:
    home_id: str
    day: date
    printed: date
    comments: str
    citations: list[Citation] = field(default_factory=list)


def form_pages(pages: list[list[Word]]) -> list[list[Word]] | None:
    """The form's own sheets in order. None unless every sheet has clean text.

    Scanned forms can carry text a scanner guessed. It misreads labels and
    numbers, so a sheet counts only when the form's printed labels are exact.
    """
    sheets: dict[int, list[Word]] = {}
    totals = set()
    for words in pages:
        flat = " ".join(text for _, _, text in words)
        sheet = _SHEET.search(flat)
        if sheet is None or not all(label in flat for label in _LABELS):
            continue
        totals.add(int(sheet[2]))
        if int(sheet[1]) in sheets:
            return None
        sheets[int(sheet[1])] = words
    if len(totals) != 1 or sorted(sheets) != list(range(1, totals.pop() + 1)):
        return None
    return [sheets[number] for number in sorted(sheets)]


def parse_report(pages: list[list[Word]]) -> Report | None:
    """One Statement of Deficiencies, or None when it has no clean text."""
    sheets = form_pages(pages)
    if sheets is None:
        return None
    header = re.sub(r"ALR ?- ?", "ALR-", " ".join(text for _, top, text in sheets[0] if top < 112))
    home_id = re.search(r"\bALR-\d{4}\b", header)
    days = [text for left, top, text in sheets[0] if left > 450 and 60 < top < 112 and re.fullmatch(r"\d\d/\d\d/\d{4}", text)]
    if home_id is None or len(days) != 1:
        raise SourceError("report prints no license number or survey date")
    plan_column = PLAN_COLUMN["new" if "DC Health Regulation" in header else "old"]
    sections: list[tuple[str, list[Line]]] = []
    expected: str | None = None
    for number, words in enumerate(sheets, start=1):
        top_edge = max((top for left, top, text in words if text == "DEFICIENCY)" and top < 260), default=None)
        bottom = min((top for left, top, text in words if left < 25 and top > 600 and text in _FOOTER), default=None)
        if top_edge is None or bottom is None:
            raise SourceError(f"report sheet {number} has no form around its text")
        band = [word for word in words if top_edge + 8 < word[1] < bottom - 2 and word[0] < plan_column]
        for left, top, text in lines_of(band):
            tag = _TAG.match(text) if left < 62 else None
            code = f"R{tag[1]}" if tag else ""
            if tag and _CONTINUED.match(tag[2] or ""):
                # The form also prints this above a tag that it pushed whole to a new page.
                expected = code
                continue
            if tag:
                sections.append((code, []))
                left, text = TEXT_LEFT, tag[2] or ""
            elif _CONTINUED.match(text) and sections and len(sections[-1][1]) == 1 and not sections[-1][1][0][2]:
                expected = sections.pop()[0]
                continue
            if not sections or (expected and sections[-1][0] != expected):
                raise SourceError(f"report sheet {number} has text that belongs to no tag")
            expected = None
            if not _INITIAL.match(text):
                sections[-1][1].append((left, top, text))
    give_back_headings(sections)
    comments = [paragraphs(lines) for code, lines in sections if code in _COMMENTS]
    printed = re.search(r"PRINTED: (\d\d/\d\d/\d{4})", header)
    return Report(
        home_id=home_id[0],
        day=as_date(days[0]),
        printed=as_date(printed[1]) if printed else date.min,
        comments="\n\n".join(dict.fromkeys(comments)),
        citations=[parse_citation(code, lines) for code, lines in sections if code not in _COMMENTS],
    )


def give_back_headings(sections: list[tuple[str, list[Line]]]) -> None:
    """A rule's heading can be printed a line above its tag. Move it to that tag."""
    for (_, before), (_, lines) in zip(sections, sections[1:]):
        if _RULE_HEADING.match(lines[0][2]):
            continue
        start = next((n for n in range(len(before) - 1, 0, -1) if _RULE_HEADING.match(before[n][2])), None)
        if start is not None and not any(_FOUND.match(line[2]) for line in before[start:]):
            lines[:0] = before[start:]
            del before[start:]


def as_date(text: str) -> date:
    return datetime.strptime(text, "%m/%d/%Y").date()


def paragraphs(lines: list[Line]) -> str:
    """Lines put back into paragraphs. A gap or an indented line starts a new one."""
    parts: list[str] = []
    last_top = None
    for left, top, text in lines:
        if not text:
            continue
        gap = last_top is None or not 0 < top - last_top < 14
        if parts and not gap and left < TEXT_LEFT + 12:
            parts[-1] += " " + text
        elif parts and last_top is not None and top < last_top and left < TEXT_LEFT + 12 and not re.search(r"[.:]$", parts[-1]):
            parts[-1] += " " + text  # the sentence runs on to the next page
        else:
            parts.append(text)
        last_top = top
    return "\n\n".join(parts)


def parse_citation(code: str, lines: list[Line]) -> Citation:
    found = next((n for n, line in enumerate(lines) if n and _FOUND.match(line[2])), None)
    if found is None:
        raise SourceError(f"{code} has no line that opens the findings")
    # The title may take two lines. A gap ends it.
    end = 1
    while end < found and 0 < lines[end][1] - lines[end - 1][1] < 14:
        end += 1
    title = " ".join(text for _, _, text in lines[:end]).strip()
    rule = f"{title}\n\n{paragraphs(lines[end:found])}".strip()
    # The form's label for the rule number. These are District rules, not federal ones.
    rule = rule.replace("CFR(s): ", "")
    return Citation(
        code=code,
        # A part of a rule can be printed alone, such as "or,".
        description=rule if len(rule) > 10 else None,
        narrative=_TITLED.sub("[name removed] ", paragraphs(lines[found:])),
    )


# A few reports might use a real name. The rest call people Resident #1, the ALA or LPN #2.
_TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\. ?(?:[A-Z][\w'’-]+ ?){1,2}")
_RULE_HEADING = re.compile(r"^(?:\d{5}(?:\.\S+)?|Sec\. ?\d+\S*|Subheading|Heading) \S")


# ---------------------------------------------------------------- one visit

_KIND = re.compile(
    r"\b[Aa]n? ((?:[\w-]+,? ){1,6}?(?:survey|investigation)s?\b(?:,? (?:and|in conjunction)[^.]{0,60}?)?),?"
    r" (?:was|were) (conducted|attempted)\b"
)
_KIND_AFTER = re.compile(r"\bconducted an? ((?:[\w-]+,? ){1,6}?investigation(?: survey)?)\b")
_NONE_CITED = re.compile(r"\b[Nn]o deficiencies (?:were )?cited\b(?! (?:related|in relation))")


def visit_kind(comments: str) -> str | None:
    """The District's own words for the visit, from the report's opening."""
    found = _KIND.search(comments)
    if found:
        words, done = re.sub(r" ?\[[^\]]*\]", "", found[1]).strip(" ,"), found[2]
    elif after := _KIND_AFTER.search(comments):
        words, done = after[1], "conducted"
    else:
        return None
    return words[0].upper() + words[1:] + (" (attempted)" if done == "attempted" else "")


_INVESTIGATED = re.compile(r"\bcomplaints? ?\(?#.* investigated\b", re.I)


def outcome(comments: str) -> list[str]:
    """Sentences on what came of a complaint."""
    kept = []
    last = ""
    for said in re.split(r"(?<=\.)\s+", comments):
        about = re.search(r"substantiated|undetermined|(?:complaint|investigat).*deficienc|deficienc.*complaint", said, re.I)
        if about or (_INVESTIGATED.search(last) and "deficienc" in said.lower()):
            kept.append(" ".join(said.split()))
        last = said
    return kept


def same_part(first: Report, second: Report) -> bool:
    """A survey's report comes in parts with tags of their own. A second copy repeats them."""
    one, two = ({cite.code for cite in report.citations} for report in (first, second))
    return len(one & two) * 2 > min(len(one), len(two)) or one == two


def plain_name(name: str) -> str:
    """The file name without what marks a later copy of the same part."""
    name = re.sub(r"(?:_\d)?\.pdf$", "", name.lower())
    return " ".join(re.sub(r"_?\bpoc\b(?: pending)?|_poc(?: pending)?", " ", name).replace("_", " ").split())


def part_number(name: str) -> int:
    """1 for "survey 9-25-26.pdf", 2 for "survey 9-25-26 (2).pdf"."""
    found = re.search(r"(?:\(|_)(\d)\)?(?:_\d)?\.pdf$", name, re.I)
    return int(found[1]) if found else 1


def make_visit(home: Home, day: date, group: list[tuple[File, Report | None]]) -> Visit:
    """All files of one survey date as one visit."""
    kept: list[tuple[File, Report]] = []
    for file, report in sorted((one for one in group if one[1]), key=lambda one: one[1].printed, reverse=True):
        if not any(same_part(report, other) for _, other in kept):
            kept.append((file, report))
    kept.sort(key=lambda one: part_number(one[0].name))
    read = {plain_name(file.name) for file, report in group if report}
    scans = [file for file, report in group if report is None and plain_name(file.name) not in read]
    named = [scan_type(file) for file, _ in group]
    complaint = any(said for _, said in named)
    visit = Visit(
        event_id=f"{day:%Y%m%d}",
        visit_date=day,
        visit_type=next((kind for kind, said in named if said == complaint), "Survey"),
        is_complaint=complaint,
        source_url=(kept[0][0] if kept else scans[0]).url,
        raw={"document": "scan" if not kept else "form and scan" if scans else "form"},
    )
    if home.external_id == PRIVATE_ID:
        visit.source_url = home.source_url
    else:
        visit.raw["files"] = [file.url for file in [*(file for file, _ in kept), *scans]]
    if not kept:
        return visit
    openings = {report.comments[:60]: report.comments for _, report in kept}
    comments = "\n\n".join(openings.values())
    kind = visit_kind(comments)
    visit.visit_type = kind or visit.visit_type
    visit.is_complaint = complaint or "complaint" in (kind or "").lower() or bool(_INVESTIGATED.search(comments))
    visit.narrative = comments or None
    visit.citations = [cite for _, report in kept for cite in report.citations]
    said = list(dict.fromkeys(one for _, report in kept for one in outcome(report.comments)))
    visit.raw["outcome"] = " ".join(said) or None
    if not scans:
        none_cited = all(_NONE_CITED.search(report.comments) for _, report in kept)
        visit.citation_count = len(visit.citations) or (0 if none_cited else None)
    return visit


def read_home(source: StateSource, home: Home) -> Home:
    known = known_home(home)
    if known is None:
        raise SourceError("new in the directory: add it to HOMES with its survey page")
    home.visits_complete = True
    if home.source_url == REPORTS:
        # No survey page is listed for the home, or the page doesn't open.
        home.visits_complete = known[1] is None
        return home
    files, home.visits_complete = read_files(source, home.source_url)
    shared_page = sum(value[1] == known[1] for value in HOMES.values()) > 1
    days: dict[date, list[tuple[File, Report | None]]] = {}
    for file in {file.url: file for file in files}.values():
        report = None if file.name in LEFT_OUT else parse_report(pdf_pages(source.fetch(file.url)))
        if report and home.license_number and report.home_id != home.license_number:
            if not shared_page:
                print(f"  left out {home.external_id} {file.name}: the report is for {report.home_id}")
                home.visits_complete = False
            continue
        day = report.day if report else survey_date(file.name)
        if day is None or file.name in LEFT_OUT or (report is None and shared_page):
            print(f"  left out {home.external_id} {file.name}: its date or its home is not certain")
            home.visits_complete = False
            continue
        days.setdefault(day, []).append((file, report))
    for day in doubtful_dates(days):
        print(f"  left out {home.external_id} {days.pop(day)[0][0].name}: it may be a survey already read, under a mistyped date")
        home.visits_complete = False
    home.visits = [make_visit(home, day, group) for day, group in sorted(days.items(), reverse=True)]
    return home


def doubtful_dates(days: dict[date, list[tuple[File, Report | None]]]) -> list[date]:
    """Scans dated within a week of another survey, where the other date is the better one."""
    found = []
    for day, group in days.items():
        near = [other for other in days if other != day and abs((other - day).days) <= 7]
        if any(report for _, report in group) or not near:
            continue
        if day.weekday() > 4 or any(report for other in near for _, report in days[other]):
            found.append(day)
    return found
