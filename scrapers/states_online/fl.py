"""Florida: assisted living facilities, Agency for Health Care Administration.

The facility list is one spreadsheet. Map positions come from the state's list
page. Each home has one inspection table with every survey since January 1,
2008: date, type, track id, cited tag, class, rule title and correction date.

The table quotes the rule that was cited. It never says what the inspector
found, so ``narrative`` stays empty. The findings are only in scanned
documents, which this loader does not read. Follow-up visits that cited
nothing are in the document list and not in the table, so they are not here.
"""

from __future__ import annotations

import io
import json
import re
from collections import Counter
from dataclasses import replace
from datetime import date, datetime
from typing import Any
from urllib.parse import quote_plus

from bs4 import BeautifulSoup
from openpyxl import load_workbook

from new_state_records import Citation, Home, Visit
from state_source import SourceError, StateSource

AGENCY = "FL-AHCA"
MIN_GAP_S = 2.5

LIST_FILE = "https://quality.healthfinder.fl.gov/Facility-Provider/ExportFacilityData?countySelection=null&facilityType=11"
LIST_PAGE = "https://quality.healthfinder.fl.gov/Facility-Provider/ALF?&type=1"
INSPECTIONS = "https://apps.ahca.myflorida.com/dm_web"
FACILITY_TYPE = "Assisted Living Facility"

TABLE_HEAD = [
    "Survey Date", "Inspection Type", "Track ID", "Deficiency", "Class", "Requirement Description", "Correction Date",
]
# Section 408.813, Florida Statutes: Class I is the most serious and Class IV the least.
# Unclassified is a separate kind of violation, not a level below Class IV.
SEVERITY = {"1": 4, "2": 3, "3": 2, "4": 1, "Unclassified": None}

# The state's glossary: a renewal application has come in, is not fully processed,
# and services can be provided. Every other status keeps the state's word.
STATUS = {"IN REVIEW": "LICENSED"}

# Some licensees are people. Only a name that reads as an organization is kept.
_ORGANIZATION = re.compile(
    r"\b(L\.?\s?L\.?\s?C|P\.?L\.?L\.?C|L\.?L?\.?L?\.?P|INC|INCORPORATED|CORP|CORPORATION|LTD|COMPANY|FOUNDATION|"
    r"ASSOCIATION|PARTNERSHIP|TRUST|GROUP|CHURCH|COUNTY|AUTHORITY|SOCIETY|HOLDINGS|PROPERTIES|SERVICES|"
    r"ASSISTED LIVING|ALF|HEALTHCARE|HOUSING)\b",
    re.I,
)
_CAPITALS = {"ALF", "ACLF", "II", "III", "IV", "VI", "VII", "VIII", "USA", "NE", "SE"}
# Short words with no vowel that are not initials.
_WORDS = {
    "ST", "DR", "MT", "FT", "PT", "MR", "MRS", "JR", "SR", "LTD", "CT", "RD", "LN", "PL", "TRL", "TR", "TER", "BLVD",
    "PKWY", "HWY", "PLZ", "BLDG", "STR", "MGR", "MGT", "MNR",
}
# One city must not become two because a form was filled in short.
_CITY_WORDS = {
    "BCH": "BEACH", "GDNS": "GARDENS", "PK": "PARK", "FT": "FORT", "PT": "PORT", "PRT": "PORT", "PLM": "PALM",
    "RCH": "RANCH", "RCHY": "RICHEY", "N": "NORTH", "IS": "ISLAND", "ST": "SAINT", "ST.": "SAINT",
    "HALLANDLE": "HALLANDALE",
}
_SMALL = {"and", "or", "of", "in", "the", "a", "at", "by", "for", "to"}


def _title(text: str) -> str:
    """The state prints names in capitals. Same casing as the other states' loaders, minus "Llc" and "Ii"."""

    def word(match: re.Match[str]) -> str:
        raw = match.group(0)
        upper = raw.upper()
        if match.start() and text[match.start() - 1].isdigit():
            return raw.lower()
        if upper in _CAPITALS or (1 < len(raw) < 5 and upper not in _WORDS and not re.search("[AEIOUY']", upper)):
            return upper
        if raw.lower() in _SMALL and text[:match.start()].endswith((" ", "-", "/")) and not text[:match.start()].endswith(", "):
            return raw.lower()
        if re.match("[OD]'[A-Z]{3}", upper):
            return upper[:3] + raw[3:].lower()
        return raw.capitalize()

    text = " ".join(text.split())
    return re.sub(r"[A-Za-z][A-Za-z']*", word, text)


def _city(text: str) -> str:
    return _title(" ".join(_CITY_WORDS.get(word, word) for word in text.upper().split()))


def _date(text: str) -> date:
    for form in ("%m/%d/%Y", "%m/%d/%Y %I:%M:%S %p"):
        try:
            return datetime.strptime(text, form).date()
        except ValueError:
            continue
    raise SourceError(f"not a date: {text!r}")


# --- the facility list ------------------------------------------------------


def parse_list(body: bytes) -> list[dict[str, str]]:
    try:
        rows = list(load_workbook(io.BytesIO(body), read_only=True).active.iter_rows(values_only=True))
    except Exception as exc:
        raise SourceError(f"the facility list is not a spreadsheet: {type(exc).__name__}") from exc
    head = [str(cell or "") for cell in rows[0]] if rows else []
    needed = {
        "Name", "Facility Type", "AHCA Number (File Number)", "Licensed Beds", "License Number", "License Status",
        "License Expiration Date", "Street Address", "Street City", "Street Zip", "Street County", "Owner",
    }
    if not needed <= set(head):
        raise SourceError(f"the facility list lacks {sorted(needed - set(head))}")
    return [{key: str(cell if cell is not None else "").strip() for key, cell in zip(head, row)} for row in rows[1:]]


def parse_positions(page: str) -> dict[str, tuple[float, float]]:
    found = re.search(r"const data = (\[\[.*?\]\])\s*;", page)
    if not found:
        raise SourceError("the facility page has no list")
    return {
        row["FileNumber"]: (float(row["Latitude"]), float(row["Longitude"]))
        for row in json.loads(found[1])[0]
        if float(row["Latitude"] or 0) and float(row["Longitude"] or 0)
    }


def inspections_url(file_number: str, name: str) -> str:
    return (
        f"{INSPECTIONS}/facility_inspection_details.aspx?client_code=11&file_number={file_number}"
        f"&provider_name={quote_plus(name)}&provider_type=Assisted+Living+Facility"
    )


def listed_home(row: dict[str, str], positions: dict[str, tuple[float, float]]) -> Home:
    file_number, name = row["AHCA Number (File Number)"], row["Name"]
    latitude, longitude = positions.get(file_number, (None, None))
    status = row["License Status"].upper()
    owner = row["Owner"]
    return Home(
        external_id=file_number,
        name=_title(name),
        city=_city(row["Street City"]),
        source_url=inspections_url(file_number, name),
        facility_type=FACILITY_TYPE,
        license_status=STATUS.get(status, status),
        street=_title(f"{row['Street Address']} {row.get('Street Address 2', '')}") or None,
        zip=row["Street Zip"] or None,
        county=row["Street County"] or None,
        phone=row.get("Phone Number") or None,
        beds=int(row["Licensed Beds"]) if row["Licensed Beds"] else None,
        license_number=row["License Number"] or None,
        license_type=FACILITY_TYPE,
        license_expiration=_date(row["License Expiration Date"]) if row["License Expiration Date"] else None,
        operator_name=_title(owner) if _ORGANIZATION.search(owner) else None,
        latitude=latitude,
        longitude=longitude,
    )


def document_rows(source: StateSource, file_number: str) -> None:
    page, address = _open(source, f"{INSPECTIONS}/doc_results.aspx?file_number={file_number}&client_code=11&lic_id="
                                  "&provider_name=&provider_type=Assisted+Living+Facility")
    form = {field["name"]: field.get("value", "") for field in page.select("form input[type=hidden]")}
    form |= {"__EVENTTARGET": "lbtSpreadsheet", "__EVENTARGUMENT": ""}
    body = source.text(address, method="POST", data=form, use_cache=False)
    for line in BeautifulSoup(body, "html.parser").find_all("tr"):
        print("DOC", file_number, json.dumps([cell.get_text(strip=True) for cell in line.find_all("td")]))


def roster(source: StateSource) -> list[Home]:
    for file_number in ("11932659", "11910496", "11970708", "11969306", "11967444", "11910731", "11969341", "11968438"):
        document_rows(source, file_number)
    rows = [row for row in parse_list(source.fetch(LIST_FILE)) if row["Facility Type"] == FACILITY_TYPE]
    positions = parse_positions(source.text(LIST_PAGE))
    homes = [listed_home(row, positions) for row in rows]
    # A list cut short would leave homes out without a word.
    if len(homes) < 2000 or len(homes) < len(positions):
        raise SourceError(f"the facility list holds {len(homes)} homes, the page {len(positions)}")
    return sorted(homes, key=lambda home: (home.beds or 0) < 16)


# --- one home's inspections -------------------------------------------------


def parse_rows(table: Any) -> list[tuple[str, ...]]:
    """The seven printed columns of each row. The cited rule's long text is left out."""
    lines = table.find_all("tr", recursive=False)
    heads = [[cell.get_text(" ", strip=True) for cell in line.find_all("th", recursive=False)][:7] for line in lines]
    if TABLE_HEAD not in heads:
        raise SourceError("the inspection table has other columns than expected")
    rows = []
    for line in lines:
        cells = line.find_all("td", recursive=False)
        if len(cells) < 7:  # the heading and the page numbers
            continue
        text = [(cell.find("a", class_="moreInfo") or cell).get_text(" ", strip=True) for cell in cells[:7]]
        text = ["" if value == "None" else value for value in text]
        rows.append((_date(text[0]).isoformat(), *text[1:]))
    return rows


def visits_from(rows: list[tuple[str, ...]], url: str) -> list[Visit]:
    visits: dict[tuple[str, str, str], Visit] = {}
    clean: set[tuple[str, str, str]] = set()
    for day, kind, track, tag, level, title, corrected in rows:
        key = (day, kind, track)
        if not track:
            raise SourceError(f"a survey on {day} has no track id")
        visit = visits.setdefault(key, Visit(
            event_id="|".join(key),
            visit_date=date.fromisoformat(day),
            visit_type=kind or "Type not stated",
            is_complaint="complaint" in kind.lower(),
            source_url=url,
            raw={"track_id": track},
        ))
        if not tag:
            if level or title or corrected:
                raise SourceError(f"survey {track} on {day} has a class or rule with no tag")
            clean.add(key)
            continue
        if level and level not in SEVERITY:
            raise SourceError(f"survey {track} on {day} has class {level!r}")
        visit.citations.append(Citation(
            code=tag,
            description=title or None,
            severity_raw=f"Class {level}" if level.isdigit() else level or None,
            severity=SEVERITY.get(level),
            corrected_date=_date(corrected) if corrected else None,
        ))
    for key, visit in visits.items():
        if key in clean and visit.citations:
            raise SourceError(f"survey {visit.event_id} is listed both with and without a citation")
        visit.citation_count = len(visit.citations)
    return list(visits.values())


def _open(source: StateSource, url: str) -> tuple[BeautifulSoup, str]:
    """The page, and the address the site moved us to. Its buttons only work at that address."""
    seen: list[str] = []

    def keep(response: Any, **_: Any) -> None:
        seen.append(response.url)

    hooks = source.session.hooks["response"]
    hooks.append(keep)
    try:
        body = source.text(url, use_cache=False)
    finally:
        hooks.remove(keep)
    return BeautifulSoup(body, "html.parser"), seen[-1]


def _export(source: StateSource, page: BeautifulSoup, address: str) -> list[tuple[str, ...]]:
    """Press the page's own "Export Results", which gives every row in one file."""
    form = {field["name"]: field.get("value", "") for field in page.select("form#form1 input[type=hidden]")}
    form |= {"__EVENTTARGET": "lbtSpreadsheet", "__EVENTARGUMENT": ""}
    table = BeautifulSoup(source.text(address, method="POST", data=form, use_cache=False), "html.parser").find("table")
    if table is None:
        raise SourceError("the inspection export is empty")
    return parse_rows(table)


def read_home(source: StateSource, home: Home) -> Home:
    page, address = _open(source, home.source_url)
    form = page.find("form", id="form1")
    if form is None or f"file_number={home.external_id}&" not in form.get("action", "") or not page.find(id="facilityType"):
        raise SourceError("not this home's inspection page")
    table = page.find("table", id="gridView")
    if table is None:
        # No table means no surveys only when the state's document list is empty too.
        documents, _ = _open(source, (
            f"{INSPECTIONS}/doc_results.aspx?file_number={home.external_id}&client_code=11&lic_id="
            "&provider_name=&provider_type=Assisted+Living+Facility"
        ))
        if documents.find(id="StatementDiv") is None:
            raise SourceError("the document list did not open")
        return replace(home, visits=[], visits_complete=documents.find("table", id="dg1") is None)

    rows = parse_rows(table)
    if not rows:
        raise SourceError("the inspection table has no rows")
    if table.find("a", href=re.compile(r"Page\$")):
        every = _export(source, page, address)
        if len(every) <= len(rows) or every[: len(rows)] != rows:
            raise SourceError("the inspection export does not match the page")
        rows = every
    repeated = sum(count - 1 for count in Counter(rows).values() if count > 1)
    if repeated:
        print(f"  {home.external_id}: {repeated} rows printed twice")
    return replace(home, visits=visits_from(rows, home.source_url), visits_complete=True)
