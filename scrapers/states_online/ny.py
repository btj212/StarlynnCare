"""New York adult care facilities, from the Department of Health's NYS Health Profiles.

Roster:     two service lists (Adult Home, Enriched Housing Program). Every
            licensed adult care facility is one or the other.
One home:   an overview tab (address, beds by type, operator, certificate) and an
            inspections tab (every report of about the last four years).

The dates are the dates a report was issued, not the dates of the visits. The
state prints the rule cited and its text. It does not print what was found, and
it leaves out violations the operator is disputing.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import date, datetime

from bs4 import BeautifulSoup, Tag

from new_state_records import Citation, Home, Visit
from state_source import SourceError, StateSource

AGENCY = "NY-DOH"
MIN_GAP_S = 2.5

BASE = "https://profiles.health.ny.gov/acf"
ROSTERS = {"Adult Home": "Adult+Home", "Enriched Housing Program": "Enriched+Housing+Program"}
CAPACITY = "Overall Capacity"
SPECIAL_NEEDS = "Special Needs Assisted Living Residence (SNALR)"
# Certifications held on top of the base license. Respite and day care beds are not programs.
PROGRAMS = (
    "Assisted Living Program (ALP)",
    "Assisted Living Residence (ALR)",
    "Enhanced Assisted Living Residence (EALR)",
    SPECIAL_NEEDS,
)
# About one operator in twenty is a person. Only a name with a legal form in it is kept.
BUSINESS = re.compile(r"\b(LLC|LLP|LP|Inc|Incorporated|Corp|Corporation|Company|County)\b|L\.L\.C|L\.L\.P|L\.P\.", re.I)


def _words(node: Tag | str | None) -> str:
    text = node.get_text(" ") if isinstance(node, Tag) else node or ""
    return re.sub(r"\s+", " ", text).strip()


def _day(text: str) -> date:
    try:
        return datetime.strptime(text.strip(), "%B %d, %Y").date()
    except ValueError as exc:
        raise SourceError(f"date {text!r} is not one we know") from exc


def parse_roster(body: str, facility_type: str) -> list[Home]:
    page = BeautifulSoup(body, "html.parser")
    homes = []
    for row in page.select("#similar-entities tbody tr"):
        link, cells = row.select_one("a[href^='/acf/view/']"), row.find_all("td")
        if link is None or len(cells) != 3 or _words(cells[1]) != facility_type:
            raise SourceError(f"{facility_type} list has a row we cannot read")
        number = link["href"].rsplit("/", 1)[1]
        homes.append(Home(
            external_id=number,
            name=_words(link),
            city="",
            source_url=f"{BASE}/view/{number}",
            facility_type=facility_type,
            license_status="LICENSED",
            county=_words(cells[2]) or None,
        ))
    stated = re.search(r"(\d+) Adult Care Facilities Licensed", page.get_text(" "))
    if not stated or int(stated[1]) != len(homes):
        raise SourceError(f"{facility_type} list shows {len(homes)} homes and says {stated and stated[1]}")
    return homes


def roster(source: StateSource) -> list[Home]:
    return [
        home
        for facility_type, name in ROSTERS.items()
        for home in parse_roster(source.text(f"{BASE}/service/{name}"), facility_type)
    ]


def _check_page(page: BeautifulSoup, home: Home) -> None:
    """Neither tab prints the home's name, but both link to its printable page."""
    if page.select_one(f"a[href^='/acf/printview/{home.external_id}']") is None:
        raise SourceError("the page is not this home's")


def read_overview(body: str, home: Home) -> dict[str, int]:
    """Fill in the home's details. Returns its certified beds by type."""
    page = BeautifulSoup(body, "html.parser")
    _check_page(page, home)
    kind = page.select_one("a.entityTip")
    if kind is None or _words(kind) != home.facility_type:
        raise SourceError("the overview shows another facility type than the list")
    lines = [_words(text) for text in kind.parent.find_all(string=True, recursive=False) if _words(text)]
    at = next((i for i, line in enumerate(lines) if re.fullmatch(r".+, NY \d{5}(-\d{4})?", line)), None)
    if not at:
        raise SourceError("no address on the overview")
    home.street = ", ".join(lines[:at])
    home.city, home.zip = re.fullmatch(r"(.+), NY (\d{5}).*", lines[at]).groups()
    home.phone = next((line for line in lines[at + 1:] if re.fullmatch(r"\(\d{3}\) \d{3}-\d{4}", line)), None)

    beds = {}
    for row in page.select("#number-of-beds tr"):
        label, count = (_words(cell) for cell in row.find_all("td"))
        beds[label] = int(count.replace(",", ""))
    if CAPACITY not in beds:
        raise SourceError("no capacity on the overview")
    home.beds = beds[CAPACITY]
    home.license_type = "; ".join([home.facility_type, *(name for name in PROGRAMS if name in beds)])
    home.memory_care = beds.get(SPECIAL_NEEDS, 0) > 0
    home.memory_care_source = f"NYS Health Profiles, bed types: {SPECIAL_NEEDS}" if home.memory_care else None

    facts = dict(
        _words(item).split(":", 1) for item in page.select("#AdministrativeBox li") if ":" in _words(item)
    )
    facts = {key.strip(): value.strip() for key, value in facts.items()}
    home.license_number = facts.get("Operating Certificate Number")
    if not home.license_number:
        raise SourceError("no certificate number on the overview")
    operator = facts.get("Operated by", "")
    home.operator_name = operator if BUSINESS.search(operator) else None
    return beds


def _citation(row: Tag) -> Citation:
    rule, section = row.find_all("td")
    tip = rule.select_one("[data-cfr]")
    parts = [_words(section).rstrip("."), _words(tip.get("data-title")) if tip else ""]
    code = _words(rule)
    if not re.search(r"\d", code):  # one citation is printed as "DO NOT USE", with its rule text intact
        code = "Rule number not given"
    return Citation(code=code, description=": ".join(part for part in parts if part) or None)


def _visit(box: Tag, home: Home, same_day: Counter[date]) -> Visit:
    heading = box.find("h3")
    found = re.fullmatch(
        r"Report Issued: (\w+ \d+, \d{4}) (.+? Survey) Violations: (\d+) Status: ?(.*)", _words(heading)
    )
    if not found:
        raise SourceError(f"inspection heading {_words(heading)!r} is not one we know")
    issued, kind, count, status = _day(found[1]), found[2], int(found[3]), found[4]
    citations = [_citation(row) for row in box.select(".acf_citations_table tr") if row.find("td")]
    if len(citations) != count:
        raise SourceError(f"report of {issued} says {count} violations and lists {len(citations)}")
    if not count and _words(box.select_one(".acf_inspection_data")) != "No violations.":
        raise SourceError(f"report of {issued} does not say there were no violations")
    # The state gives a report no number, and it can issue several on one day.
    same_day[issued] += 1
    nth = same_day[issued]
    return Visit(
        event_id=f"{issued}" if nth == 1 else f"{issued}-{nth}",
        visit_date=issued,
        visit_type=kind,
        is_complaint="Complaint" in kind,
        source_url=f"{home.source_url}#inspections",
        citations=citations,
        citation_count=count,
        raw={"date_is": "report issued", "correction_status": status or None},
    )


def read_inspections(body: str, home: Home) -> None:
    page = BeautifulSoup(body, "html.parser")
    _check_page(page, home)
    box = page.select_one("#CitationsBox")
    orders_box = page.select_one("#EnforcementBox")
    if box is None or orders_box is None:
        raise SourceError("the inspections page has no citations or enforcement part")
    period = re.search(r"Citations from (\w+ \d+, \d{4}) through (\w+ \d+, \d{4})", _words(box))
    if not period:
        raise SourceError("the citations part gives no period")
    same_day: Counter[date] = Counter()
    home.visits = [_visit(item, home, same_day) for item in box.select(".acf_inspection")]
    clean = sum(not visit.citation_count for visit in home.visits)
    # The summary's violation total is not used: for one home it is double the sum of
    # its reports. Each report's own count was checked against its rows above.
    stated = re.search(r"resulted from (\d+) inspections? .*including (\d+) inspections? resulting in no", _words(box))
    if stated:
        if (len(home.visits), clean) != (int(stated[1]), int(stated[2])):
            raise SourceError(f"read {len(home.visits)} reports, {clean} clean; the state says {stated[1]} and {stated[2]}")
    # The state then lists clean reports, or lists none at all.
    elif "received no citations from any inspection" not in _words(box) or clean != len(home.visits):
        raise SourceError(f"citations summary is not one we know: {_words(box)[:160]!r}")
    covered = {"from": str(_day(period[1])), "through": str(_day(period[2]))}
    for visit in home.visits:
        visit.raw["period_covered"] = covered
    home.visits_complete = True


def read_orders(body: str) -> list[dict[str, str]]:
    """Stipulation and Orders by date and number. Their file links expire, so they are not kept."""
    box = BeautifulSoup(body, "html.parser").select_one("#EnforcementBox")
    orders = []
    for row in box.select("table.enforcement tr") if box else []:
        cells = row.find_all("td", recursive=False)
        if len(cells) == 2:
            # Older orders have a number and no file link.
            number = re.search(r"Stipulation & Order #: (\S+)", _words(cells[1]))
            if not number:
                raise SourceError("an order has no number")
            orders.append({"date": str(_day(_words(cells[0]))), "order_number": number[1]})
    if not orders and "no enforcement actions" not in _words(box):
        raise SourceError("the enforcement part is not one we know")
    return orders


def full_name(body: str) -> str:
    title = BeautifulSoup(body, "html.parser").title
    found = re.fullmatch(r"NYS Health Profile: (.+)", _words(title))
    if not found:
        raise SourceError("no name on the home's page")
    return found[1]


def read_home(source: StateSource, home: Home) -> Home:
    if home.name.endswith("..."):  # the list cuts long names short
        home.name = full_name(source.text(home.source_url))
    beds = read_overview(source.text(f"{BASE}/tab_overview/{home.external_id}"), home)
    body = source.text(f"{BASE}/tab_inspections/{home.external_id}")
    read_inspections(body, home)
    orders = read_orders(body)
    # These belong to the home, not to one visit. The newest visit carries them.
    if home.visits:
        newest = max(home.visits, key=lambda visit: visit.visit_date)
        newest.raw["home_certified_beds"] = beds
        newest.raw["home_enforcement_orders"] = orders
    elif orders:
        print(f"NY {home.external_id} {home.name}: no reports listed, so its orders are not stored: {orders}")
    return home
