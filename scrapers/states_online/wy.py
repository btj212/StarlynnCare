"""Wyoming: assisted living facilities.

Two pages of the Wyoming Department of Health are read:
  * Healthcare Facility Directory: every licensed facility, as a workbook.
  * Newest Facility Inspection Reports: one list of links to report PDFs for all
    facility types. It starts about October 2025 and is not a home's full history,
    so ``visits_complete`` is never True here.

Reports that cite something are posted as scans of the signed form, with no text.
Those visits are kept with their date, type and link, and no citation count.
Reports that cite nothing are typed, and say so in tag S 000.
"""

from __future__ import annotations

import io
import re
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date, datetime
from urllib.parse import urljoin

import openpyxl
from bs4 import BeautifulSoup

from new_state_records import Home, Visit, slugify
from state_source import SourceError, StateSource

AGENCY = "WY-HLS"
MIN_GAP_S = 2.5

SITE = "https://health.wyo.gov/aging/hls/"
DIRECTORY = f"{SITE}healthcare-facility-directory/"
REPORTS = f"{SITE}newest-facility-inspection-reports/"

# Chapter 12 of the state's rules: a Level 2 license is for homes "that have a secure
# unit", and its section on those homes is headed "Secure Dementia Units".
MEMORY_CARE_SOURCE = "Wyoming Department of Health facility directory: licensed for Level II (secure unit) beds"

# The report list and the directory write these homes' names differently.
LISTED_AS = {
    "deer-trails-assisted-living": "deer-trail-assisted-living",
    "evergreen-plaza-assisted-living": "evergreen-plaza-assisted-living-facility",
    "platte-county-legacy-home-assisted-living": "platte-county-legacy-home-and-assisted-living",
    "summit-ridge-assisted-living": "summit-ridge-assisted-living-and-memory-care",
}


def name_key(name: str) -> str:
    key = slugify(re.sub(r"['’]", "", name))
    return LISTED_AS.get(key, key)


# ---------------------------------------------------------------- directory

_PLACE = re.compile(r"^(.+?),? WY,? (\d{5})(?:-\d{4})?$")
# The state types Level II as "II", "ll" or "2".
_LEVEL = re.compile(r"Level (II|ll|2|I|l|1)\b(?: \((\d+)\))?")


def lines_in(cell: object) -> list[str]:
    return [re.sub(r"\s+", " ", line).strip() for line in str(cell or "").splitlines() if line.strip()]


def read_beds(cell: object) -> tuple[int, str, bool]:
    """(beds, the license levels, whether any bed is Level II)."""
    text = " ".join(lines_in(cell))
    total = re.search(r"\d+", text)
    levels = [("II" if level in ("II", "ll", "2") else "I", int(beds) if beds else None) for level, beds in _LEVEL.findall(text)]
    if not total or not levels or (len(levels) > 1 and sum(beds or 0 for _, beds in levels) != int(total[0])):
        raise SourceError(f"directory bed cell not understood: {text!r}")
    label = ", ".join(f"Level {level} ({beds or total[0]} beds)" for level, beds in levels)
    return int(total[0]), label, any(level == "II" for level, _ in levels)


def parse_directory(body: bytes) -> list[Home]:
    sheet = openpyxl.load_workbook(io.BytesIO(body), read_only=True, data_only=True).active
    rows = list(sheet.iter_rows(values_only=True))
    head = next((row for row in rows if row[0] == "Type"), None)
    if head is None or not (str(head[5]).startswith("# of Licensed Beds") and str(head[9]).startswith("License")):
        raise SourceError("directory columns have changed")
    homes = []
    for row in rows:
        if str(row[0]).strip() != "ALF":
            continue
        block = lines_in(row[1])
        place = _PLACE.match(block[-1])
        trade = next((line[4:].strip() for line in block if line.startswith("dba/")), None)
        street = block[2 if trade else 1 : -1]
        if not place or not street:
            raise SourceError(f"directory entry not understood: {block}")
        beds, levels, memory_care = read_beds(row[5])
        homes.append(Home(
            external_id=str(row[9]).strip(),
            license_number=str(row[9]).strip(),
            name=trade or block[0],
            operator_name=block[0] if trade else None,
            street=", ".join(street),
            city=place[1],
            zip=place[2],
            county=lines_in(row[4])[0],
            phone=lines_in(row[3])[0],
            beds=beds,
            facility_type="Assisted Living Facility",
            license_type=levels,
            license_status="LICENSED",
            source_url=DIRECTORY,
            memory_care=memory_care,
            memory_care_source=MEMORY_CARE_SOURCE if memory_care else None,
        ))
    if not homes:
        raise SourceError("directory lists no assisted living facilities")
    return sorted(homes, key=lambda home: -(home.beds or 0))


def roster(source: StateSource) -> list[Home]:
    page = BeautifulSoup(source.text(DIRECTORY), "html.parser")
    books = [urljoin(DIRECTORY, a["href"]) for a in page.select("a[href]") if re.search(r"Facility-Directory[^/]*\.xlsx$", a["href"])]
    if not books:
        raise SourceError("the directory page links to no workbook")
    # The page still links to older copies. Uploads are filed by year and month.
    homes = parse_directory(source.fetch(max(books)))
    known = {name_key(home.name) for home in homes}
    for name in sorted({one.name for one in report_list(source)}):
        if name_key(name) not in known and re.search(r"assisted|senior living|retirement community|homes of", name, re.I):
            print(f"  left out: {name} has reports but is not in the directory")
    return homes


# ---------------------------------------------------------------- report list

# "Summit Ridge Assisted Living – 11 /13/25- LSC State"
_LISTED = re.compile(r"^(.+?)\s*[–=-]\s*(\d\d) ?[/ ](\d\d)[/ ](\d{4}|\d\d)\s*[–-]\s*(.+)$")


@dataclass
class Listed:
    name: str
    day: date | None  # None when the state left the date out
    kind: str  # the state's words
    address: str


def parse_list(page: str) -> list[Listed]:
    reports = []
    for link in BeautifulSoup(page, "html.parser").select('a[href*="/uploads/"][href$=".pdf"]'):
        text = re.sub(r"\s+", " ", link.get_text(" ", strip=True))
        found = _LISTED.match(text)
        if found:
            year = int(found[4][-2:]) + 2000
            try:
                day = date(year, int(found[2]), int(found[3]))
            except ValueError:
                day = None
            reports.append(Listed(found[1], day, found[5], urljoin(REPORTS, link["href"])))
        else:
            reports.append(Listed(re.split(r"\s+[–-]\s", text)[0], None, text, urljoin(REPORTS, link["href"])))
    if len(reports) < 50:
        raise SourceError(f"the report list shows only {len(reports)} reports")
    return reports


_lists: dict[int, list[Listed]] = {}


def report_list(source: StateSource) -> list[Listed]:
    if id(source) not in _lists:
        _lists[id(source)] = parse_list(source.text(REPORTS))
    return _lists[id(source)]


def visit_type(kind: str) -> str:
    """The state's words, with its misspelled "Complaint" put right and LSC written out."""
    return re.sub(r"\bLSC\b", "Life Safety Code", re.sub(r"\bComp(?:liant|alint)\b", "Complaint", kind))


# ---------------------------------------------------------------- one report

_TAG = re.compile(r"^\s{0,12}\{?S ?(\d{3,4})\}?(?=\s)", re.M)
_NOTHING_CITED = re.compile(r"\bno deficiencies were identified\b|\bin compliance\b", re.I)


def pdf_text(body: bytes) -> str:
    if not body.startswith(b"%PDF"):
        raise SourceError("a report is not a PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as file:
        file.write(body)
        file.flush()
        done = subprocess.run(["pdftotext", "-layout", file.name, "-"], capture_output=True, timeout=120, check=False)
    if done.returncode:
        raise SourceError(f"pdftotext failed: {done.stderr.decode('utf-8', 'replace')[:120]}")
    return done.stdout.decode("utf-8", "replace")


def parse_report(text: str) -> dict:
    """One report. ``kind`` is "form" only when the state's typed form was read in full.

    "scan" has no text. "other" is not the state's form: one home's own plan of
    correction is posted in place of the report, and it isn't the state's finding.
    """
    pages = text.split("\f")[:-1] or [text]
    if max(len(page.split()) for page in pages) < 10:
        return {"kind": "scan"}
    if "STATEMENT OF DEFICIENCIES" not in text or min(len(page.split()) for page in pages) < 10:
        return {"kind": "other"}
    # The print date comes first, above the survey date.
    day = re.search(r"DATE SURVEY.*?\b(\d\d/\d\d/\d{4})\s*$", text.split("NAME OF PROVIDER")[0], re.M | re.S)
    event = re.search(r"STATE FORM.*?\b([A-Z0-9]{4}\d\d)\b", text, re.S)
    bodies = [re.search(r"DEFICIENCY\)[^\n]*\n(.*?)Wyoming Dept of Health", page, re.S) for page in pages]
    if not day or not event or not all(bodies):
        raise SourceError("report form not understood")
    body = "\n".join(one[1] for one in bodies if one)
    tags = set(_TAG.findall(body))
    if tags != {"000"}:
        # Every cited report seen so far is a scan. Don't guess at a layout never seen.
        raise SourceError(f"typed report with tags {sorted(tags)}: no parser for findings yet")
    body = re.sub(r"\s{4,}\{?S ?000\}?\s*$", "", body, flags=re.M)  # the plan column repeats the tag
    body = re.sub(r"^\s*\{?S ?000\}?\s*(?:OPENING|General) COMMENTS", "", body, flags=re.I | re.M)
    return {
        "kind": "form",
        "names": {name_key(line.strip()) for line in text.splitlines() if line.strip()},
        "date": datetime.strptime(day[1], "%m/%d/%Y").date(),
        "event": event[1],
        "comments": " ".join(body.split()),
    }


def read_visit(source: StateSource, home: Home, listed: Listed) -> Visit:
    report = parse_report(pdf_text(source.fetch(listed.address)))
    day = report.get("date") or listed.day
    if day is None:
        raise SourceError(f"no date for {listed.address}")
    kind = visit_type(listed.kind)
    revisit = "revisit" in kind.lower()
    visit = Visit(
        event_id=f"{day:%Y%m%d}-{report.get('event') or slugify(listed.address.rsplit('/', 1)[1])}",
        visit_date=day,
        visit_type=kind,
        # A revisit checks earlier corrections. It isn't another complaint investigation.
        is_complaint="complaint" in kind.lower() and not revisit,
        source_url=listed.address,
        raw={"listed_as": listed.kind, "listed_date": str(listed.day), "document": report["kind"], "revisit": revisit},
    )
    if report["kind"] != "form":
        return visit
    if name_key(home.name) not in report["names"]:
        raise SourceError(f"{listed.address} is another facility's report")
    visit.narrative = report["comments"] or None
    if _NOTHING_CITED.search(report["comments"]):
        visit.citation_count = 0
    if visit.is_complaint:
        said = [one for one in re.split(r"(?<=\.)\s+(?=[A-Z])", report["comments"]) if "deficiencies were identified" in one]
        visit.raw["outcome"] = " ".join(said) or None
    return visit


def read_home(source: StateSource, home: Home) -> Home:
    for listed in report_list(source):
        if name_key(listed.name) == name_key(home.name):
            visit = read_visit(source, home, listed)
            # The same report can be linked twice.
            if visit.event_id not in {one.event_id for one in home.visits}:
                home.visits.append(visit)
    return home
