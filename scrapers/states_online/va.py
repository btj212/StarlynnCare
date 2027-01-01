"""Virginia assisted living facilities, from the Department of Social Services.

One search address lists every licensed facility. Each facility page has the
license and the whole inspection table, and each inspection page has the
inspector's comments, the violations and any plan of correction.

Only what the page shows is read. The one exception is the county code, which
the site keeps in a comment on the list page. Its names come from the page's own
Location menu. Without that comment the county is left empty.

Every page carries a notice with the word "unavailable", so that word proves
nothing. A page counts only when it has the facility name and its tables.
"""

from __future__ import annotations

import html
import json
import re
from datetime import date, datetime
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup, Tag

from new_state_records import Citation, Home, Visit
from state_source import SourceError, StateSource

AGENCY = "VA-VDSS"
MIN_GAP_S = 3.5  # the state is still recovering from an outage, so read it gently

SEARCH = "https://www.dss.virginia.gov/licensed-care/search-licensing-programs/assisted-living-facility-search/"
ROSTER = f"{SEARCH}?endpoint=alf&facilityName=&location=&zipCode=&page=1&perPage=0"

# Full licenses, one to three years. Provisional and conditional keep their own word.
_STATUS = {
    "1YR": "LICENSED", "2YR": "LICENSED", "3YR": "LICENSED",
    "PROV": "PROVISIONAL", "COND": "CONDITIONAL",
}
_CITY_NAMES = {"VA BEACH": "Virginia Beach", "VA. BEACH": "Virginia Beach", "MC LEAN": "McLean", "MCLEAN": "McLean"}

# What the comments say about the result. A sentence that clears the home is
# tested first, because "did not support" also contains "support".
_CLEARED = re.compile(
    r"\bno\s+(?:\w+\s+)?violations?\b|\bnot?\s+(?:\w+\s+)?non-?compliance\b|\bnot\s+support|\bnot\s+(?:deemed\s+)?valid\b"
    r"|\binvalid\b|\bwithout\s+violations?\b|violation notice issued:\s*no\b",
    re.I,
)
_CITED = re.compile(
    r"\bdetermined\s+non-?compliance|\bviolation(?:\(s\)|s)?\s+(?:was|were)\s+(?:documented|issued|cited|found|identified)"
    r"|\bevidence\b.*\bsupport(?:ed|s)\b|\bdeemed\s+(?:to be\s+)?valid\b"
    r"|\bareas? of non-?compliance (?:is|are) identified|violation notice was issued|violation notice issued:\s*yes\b",
    re.I,
)
_CONTACT = re.compile(r"@|\(?\d{3}\)?[ -]+\d{3}-\d{4}")
# People the texts name with a title. "Ms Contin" is a medicine.
_PERSON = re.compile(r"\b(?:Mr|Mrs|Ms(?! Contin))\b\.? [A-Z][\w'’-]+(?: [A-Z][\w'’-]+)?")
# "the Manager, First Last" and "First Last, LPN". Job titles look the same, so their words are left alone.
_NAME = r"[A-Z][a-z'’-]+ [A-Z][A-Za-z'’-]+"
_ROLE_THEN_NAME = re.compile(
    rf"\b(Administrator|Manager|Director|Nurse|Coordinator|Owner|Supervisor|Licensee)(, \(?)({_NAME})")
_NAME_THEN_ROLE = re.compile(
    rf"\b({_NAME})(?=, ?(?:RN|LPN|RMA|CNA|DON|ADON|MSN|NP|MD|Administrator|Executive Director|Licensing Inspector)\b)")
_JOB_WORDS = set(
    "Activities Activity Administrator Aide And Area Assistant Assisted Assurance Business Care Certified Clinical "
    "Community Completion Coordinator Corrected Culinary Daily Date Designee Dietary Dining Director Enrichment "
    "Environmental Executive Facility Food General Health Housekeeping Human Kitchen Lead Licensed Life Living "
    "Maintenance Manager Marketing Medication Memory Monthly Nurse Nurses Nursing Of Office Operations Or Personal "
    "Plant Practical President Program Quality Regional Registered Relations Resident Residents Resources Sales "
    "Secretary Service Services Staff Supervisor Support The Training Vice Was Weekly Wellness Will".split())
_TYPES = "complaint|monitoring|renewal|initial|focused|follow-up|self-report"


def _text(node: Tag) -> str:
    """Text with the page's line breaks kept and stray spacing removed."""
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip() for line in node.get_text().splitlines())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _line(node: Tag) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ")).strip()


def _without_people(text: str, names: list[str]) -> str:
    """The inspector and administrator named on the page, people with a title, and contacts."""
    for name in names:
        text = re.sub(rf"\b{re.escape(name)}\b", "[name removed]", text, flags=re.I)
    text = _PERSON.sub("[name removed]", text)
    for pattern, group in ((_ROLE_THEN_NAME, 3), (_NAME_THEN_ROLE, 1)):
        text = pattern.sub(
            lambda m, g=group: m[0] if _JOB_WORDS & set(m[g].split()) else m[0].replace(m[g], "[name removed]"), text)
    return re.sub(r"\S+@\S+\w|\(?\b\d{3}\)?[ -]+\d{3}-\d{4}\b", "[contact removed]", text)


def _dates(text: str) -> list[date]:
    """Dates on site, oldest first. The state also writes "01/22, 25/2024"."""
    parts = re.findall(r"\d+(?:/\d+)*", text)
    found: list[date] = []
    month, waiting = "", []
    for part in parts:
        bits = part.split("/")
        year = bits.pop() if len(bits[-1]) == 4 else ""
        if len(bits) == 2:
            month = bits[0]
        waiting.append((month, bits[-1]))
        if year:
            for m, d in waiting:
                try:
                    found.append(date(int(year), int(m), int(d)))
                except ValueError as exc:
                    raise SourceError(f"inspection dates {text!r}") from exc
            waiting = []
    if not found or waiting:
        raise SourceError(f"inspection dates {text!r}")
    return sorted(set(found))


def _pairs(table: Tag) -> dict[str, Tag]:
    """Label to value cell for a two-column table."""
    rows = (row.find_all(["th", "td"]) for row in table.find_all("tr"))
    return {_line(cells[0]).rstrip(":"): cells[1] for cells in rows if len(cells) == 2}


def _city(text: str) -> str:
    return _CITY_NAMES.get(text.upper(), text.title() if text.isupper() else text)


def _counties(page: str, soup: BeautifulSoup) -> dict[str, str]:
    """License id to county or independent city."""
    names = {}
    for option in soup.select('select[name="location"] option'):
        code, name = str(option.get("value") or ""), _line(option)
        if code:
            bare = re.sub(r" (?:City|County)$", "", name.replace(" Hts", " Heights"))
            if name not in ("James City", "Charles City"):
                name = bare
            # Codes from 510 up are Virginia's independent cities.
            names[code] = f"{name} {'City' if int(code) >= 510 else 'County'}"
    block = re.search(r'<pre[^>]*>(\{\s*&quot;licensedFacilities.*?)</pre>', page, re.S)
    try:
        listed = json.loads(html.unescape(block[1]))["licensedFacilities"] if block else []
        return {str(item["licenseId"]): names[item["address"]["countyFipsCode"]] for item in listed}
    except (ValueError, KeyError, TypeError):
        return {}


def parse_roster(page: str) -> list[Home]:
    soup = BeautifulSoup(page, "html.parser")
    total = re.search(r"Results\s+1\s+-\s+(\d+)\s+of\s+(\d+)", soup.get_text(" "))
    cards = soup.select("div.staff-card")
    if not total or not cards or not len(cards) == int(total[1]) == int(total[2]):
        raise SourceError(f"facility list has {len(cards)} cards, page says {total and total[0]}")
    counties = _counties(page, soup)
    homes = []
    for card in cards:
        link = card.select_one("a.card-heading")
        boxes = [_line(box) for box in card.select(".card-department")]
        license_id = parse_qs(urlparse(str(link["href"])).query).get("licenseId", [""])[0] if link else ""
        place = boxes[0].rsplit(",", 2) if boxes else []
        if not license_id or len(place) != 3:
            raise SourceError(f"facility card not understood: {_line(card)[:120]}")
        street, city, zip_code = (part.strip() for part in place)
        phone = boxes[1] if len(boxes) > 1 and re.search(r"\d{3}", boxes[1]) else None
        homes.append(Home(
            external_id=license_id,
            name=_line(link),
            city=_city(city),
            source_url=f"{SEARCH}?licenseId={license_id}&endpoint=alf",
            facility_type="Assisted Living Facility",
            license_status="LICENSED",
            street=street or None,
            zip=zip_code[:5] or None,
            county=counties.get(license_id),
            phone=phone,
        ))
    return homes


def parse_facility(page: str, home: Home) -> list[dict[str, str]]:
    """Fill in the license and return the inspection table's rows."""
    soup = BeautifulSoup(page, "html.parser")
    details, listing = {}, None
    for table in soup.find_all("table"):
        if "Inspection Date" in _line(table)[:60]:
            listing = table
        elif "Facility Type" in _line(table)[:60]:
            details = _pairs(table)
    names = {_line(head) for head in soup.find_all("h2")}
    if not details or listing is None or home.name not in names:
        raise SourceError(f"{home.source_url} is not {home.name}'s facility page")

    license_type = _line(details["License Type"]) if "License Type" in details else ""
    capacity = _line(details["Capacity"]) if "Capacity" in details else ""
    if not license_type:
        raise SourceError(f"{home.source_url} shows no license type")
    home.license_type = license_type
    home.license_status = _STATUS.get(license_type, license_type.upper())
    home.beds = int(capacity) if capacity.isdigit() and int(capacity) else None
    if "Expiration Date" in details:
        # "May. 25, 2027" and "Dec. 31, 2026"
        printed = re.sub(r"^(\w{3})\w*\.?", r"\1", _line(details["Expiration Date"]))
        try:
            home.license_expiration = datetime.strptime(printed, "%b %d, %Y").date()
        except ValueError:
            home.license_expiration = None
    # The site cuts "Special Care Unit" short.
    home.memory_care = "special care un" in _line(details["Qualification"]).lower() if "Qualification" in details else False
    home.memory_care_source = "Virginia DSS license qualification: Special Care Unit" if home.memory_care else None

    rows = []
    for row in listing.find_all("tr")[1:]:
        cells = row.find_all("td")
        link = cells[0].find("a") if len(cells) == 3 else None
        if link is None:
            raise SourceError(f"{home.source_url} has an inspection row that is not understood: {_line(row)[:80]}")
        query = parse_qs(urlparse(str(link["href"])).query)
        complaint, violations = _line(cells[1]).upper(), _line(cells[2]).upper()
        if complaint not in ("YES", "NO") or violations not in ("YES", "NO"):
            raise SourceError(f"{home.source_url} inspection row says {complaint!r} and {violations!r}")
        rows.append({
            "number": query["inspectionNumber"][0],
            "dates": _line(cells[0]),
            "complaint": complaint,
            "violations": violations,
            # Only used to take the name out of the inspection texts.
            "administrator": _line(details["Administrator"]) if "Administrator" in details else "",
        })
    return rows


def rule_code(printed: str) -> str:
    """"22VAC40-73-(6)-680-D" is cited as 22VAC40-73-680-D. The bracket is the state's part number."""
    return re.sub(r"-\([^)]*\)(?=-)", "", printed, count=1)


def _visit_type(comments: str, is_complaint: bool) -> str:
    """The state's own word. Before mid 2022 the comments are free text."""
    stated = re.search(r"Type of inspection:[ \t]*([A-Za-z][A-Za-z /&,-]{2,50})", comments)
    if stated:
        # "Complaint Date(s) of inspection" is two form lines run together.
        return re.sub(r" (?:inspection|date)$", "", stated[1].strip(" ,-/"), flags=re.I).capitalize()
    free = re.search(rf"\b({_TYPES})\s+(?:\w+\s+)?(?:inspection|investigation|visit|study)", comments[:600], re.I)
    if free:
        return free[1].capitalize()
    return "Complaint" if is_complaint else "Inspection"


def _sentences(comments: str) -> list[str]:
    """A "." ends a sentence only before a space, so an e-mail address stays whole."""
    joined = re.sub(r":\s*\n\s*", ": ", comments).replace("Additional Comments/Discussion:", "")
    return [re.sub(r"\s+", " ", s).strip() for s in re.split(r"(?<=\.)\s+|\n+", joined) if s.strip()]


def _facts(comments: str) -> dict[str, object]:
    """The parts of the comments that carry facts. Form letter text and contacts are left out."""
    facts: dict[str, object] = {}
    results = [
        s for s in _sentences(comments)
        if not _CONTACT.search(s) and (_CLEARED.search(s) or _CITED.search(s))
    ]
    if results:
        # The sentence that weighs the evidence says more than "a violation notice was issued".
        facts["outcome"] = next((s for s in results if re.search(r"evidence|deemed|determined", s, re.I)), results[0])[:600]
    present = re.search(r"residents present[^:\n]*:\s*(\d+)", comments) or re.search(
        r"\b(\d+) residents (?:were )?in care", comments)
    if present:
        facts["residents_present"] = int(present[1])
    # The subject is the rest of its line, or the next line when the form leaves the line empty.
    subject = re.search(
        r"(complaint|self-report)[\w -]* w(?:as|ere) received by .{0,90}?regarding (?:allegations? )?"
        r"(?:in the )?(?:areas?(?:\(s\))?)?(?: of)?\b[: ]*\n*[ ]*(\S[^\n]*)", comments, re.I)
    if subject and not _CONTACT.search(subject[2]) and len(subject[2]) <= 300:
        kind = "complaint_subject" if subject[1].lower() == "complaint" else "self_report_subject"
        facts[kind] = subject[2].split(". ")[0].strip(" :.")
    return facts


def _contradicts_no(comments: str) -> bool:
    """True when the comments say violations were found although the table says "No"."""
    return any(_CITED.search(s) and not _CLEARED.search(s) for s in _sentences(comments))


def _citations(soup: BeautifulSoup, parts: dict[str, str], names: list[str], url: str) -> tuple[list[Citation], list[str]]:
    citations, printed_codes = [], []
    for head in soup.find_all("h4"):
        printed = _line(head)
        if not printed.startswith("Standard:"):
            continue
        printed = printed.removeprefix("Standard:").strip()
        # Everything up to the plan heading is the finding, and the rest is the plan.
        sections: dict[str, list[str]] = {"finding": [], "plan": []}
        target = "finding"
        for node in head.find_next_siblings():
            if node.name == "h4":
                if "Plan of Correction" not in _line(node):
                    raise SourceError(f"{url} has a heading that is not understood: {_line(node)[:60]}")
                target = "plan"
            elif node.name == "p":
                sections[target].append(_text(node))
        finding = re.sub(r"^Description:\s*", "", "\n\n".join(sections["finding"]).strip())
        plan = "\n\n".join(sections["plan"]).strip()
        part = re.match(r"^.+?-\([^)]*\)", printed)
        citations.append(Citation(
            code=rule_code(printed),
            # The title of the part of the rules, only where this same page prints it.
            description=parts.get(part[0]) if part else None,
            narrative=_without_people(finding, names) or None,
            plan_of_correction=None if not plan or plan.lower().startswith("not available online")
            else _without_people(plan, names),
        ))
        printed_codes.append(printed)
    return citations, printed_codes


def parse_inspection(page: str, home: Home, row: dict[str, str]) -> Visit:
    url = f"{SEARCH}?action=inspection&licenseId={home.external_id}&inspectionNumber={row['number']}&endpoint=alf"
    soup = BeautifulSoup(page, "html.parser")
    details: dict[str, Tag] = {}
    for table in soup.find_all("table"):
        if "Inspection Dates" in _line(table)[:60]:
            details = _pairs(table)
    names = {_line(head) for head in soup.find_all("h2")}
    if "Inspection Dates" not in details or "Complaint Related" not in details or home.name not in names:
        raise SourceError(f"{url} is not an inspection page for {home.name}")
    days = _dates(_line(details["Inspection Dates"]))
    if days != _dates(row["dates"]) or _line(details["Complaint Related"]).upper() != row["complaint"]:
        raise SourceError(f"{url} does not match its row in the facility's table")

    sections = {_line(head): head.find_next_sibling() for head in soup.find_all("h3")}
    # The site prints "¿" where pasted text held a bullet or a hidden character.
    comments = _text(sections["Comments"]).replace("¿", "") if sections.get("Comments") else ""
    areas = _text(sections["Areas Reviewed"]).replace("¿", "") if sections.get("Areas Reviewed") else ""
    parts = {m[1]: re.sub(r"\s+", " ", m[2]).strip() for m in re.finditer(r"^(\S+-\([^)]*\)) (.+)$", areas, re.M)}
    signed = re.search(r"contact ([A-Z][\w.'’ -]+?)\)?, Licensing Inspector", comments)
    people = [_line(details["Inspector"]).split(":")[0] if "Inspector" in details else "", row["administrator"]]
    people = [name for name in (*people, signed[1] if signed else "") if " " in name.strip()]
    citations, printed_codes = _citations(soup, parts, people, url)

    if citations:
        count: int | None = len(citations)
    elif row["violations"] == "NO" and comments and not _contradicts_no(comments):
        count = 0
    else:
        # "No" with no comments yet, or a page that disagrees with itself, proves nothing.
        count = None
    is_complaint = row["complaint"] == "YES"
    visit_type = _visit_type(comments, is_complaint)
    if visit_type.startswith("Complaint") and not is_complaint:
        # Seen on a self-reported incident. The state's table decides what was a complaint.
        visit_type = "Inspection"
    return Visit(
        event_id=row["number"],
        visit_date=days[0],
        visit_type=visit_type,
        is_complaint=is_complaint,
        source_url=url,
        citations=citations,
        citation_count=count,
        raw={
            "dates_on_site": [day.isoformat() for day in days],
            "violations_listed": row["violations"].capitalize(),
            **{key: _without_people(value, people) if isinstance(value, str) else value
               for key, value in _facts(comments).items()},
            **({"standards_as_printed": printed_codes} if printed_codes else {}),
        },
    )


def roster(source: StateSource) -> list[Home]:
    return parse_roster(source.text(ROSTER))


def read_home(source: StateSource, home: Home) -> Home:
    rows = parse_facility(source.text(home.source_url, use_cache=False), home)
    for row in rows:
        url = f"{SEARCH}?action=inspection&licenseId={home.external_id}&inspectionNumber={row['number']}&endpoint=alf"
        home.visits.append(parse_inspection(source.text(url), home, row))
    home.visits_complete = True
    return home
