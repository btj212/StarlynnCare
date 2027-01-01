"""West Virginia: assisted living residences and residential care communities.

The Office of Health Facility Licensure and Certification (OHFLAC) runs one
facility lookup. Three of its pages are read:
  * The search, which answers with every active home and its licensed beds.
  * A home's details page: each survey completed in about the last three years,
    with the finding, the rule and the home's plan of correction as text.
  * A home's survey history, used only to link each visit to the state's report.

Health surveys and life safety surveys are both read. Each complaint is its own
survey, so one day can hold several.

The report PDFs are linked, never read. Under the visible text they hold a
leftover layer from an unrelated center's 2004 survey, and a text reader mixes
the two.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime

from bs4 import BeautifulSoup, Tag

from new_state_records import Citation, Home, Visit
from state_source import SourceError, StateSource

AGENCY = "WV-OHFLAC"
MIN_GAP_S = 2.5

SITE = "https://ohflac.wvdhhr.org/Apps"
SEARCH = f"{SITE}/Lookup/FacilitySearch"
DETAILS = f"{SITE}/Lookup/FacilityDetails/"
HISTORY = f"{SITE}/Lookup/SurveyHistory/"
REPORT = f"{SITE}/SurveyForms/Display2567?survID={{0}}&stype=State&saveAsName={{1}}"

# The state's facility type codes. Its "Alzheimer's Unit" type (W8) lists only nursing home units.
TYPES = {"W7": "Assisted Living Residence", "W3": "Residential Care Community"}

# ---------------------------------------------------------------- roster

# Some licensees are people. Only a name that reads as an organization is kept.
_ORGANIZATION = re.compile(r"\b(?:L\.?\s?L?\.?\s?C|INC|INCORPORATED|CORP|CORPORATION|L\.?P|LTD|COMPANY)\b", re.I)
_CAPITALS = {"LLC", "ALF", "LC", "RAL", "II", "III", "DBA"}
_SMALL = {"and", "of", "at", "the", "with", "from"}


def _title(text: str) -> str:
    """Most names are printed in capitals. Mixed case is left as it is."""
    text = " ".join(text.split())
    if not text.isupper():
        return re.sub(r"\bLlc\b", "LLC", text)

    def word(match: re.Match[str]) -> str:
        raw = match[0]
        if raw in _CAPITALS:
            return raw
        return raw.lower() if match.start() and raw.lower() in _SMALL else raw.capitalize()

    return re.sub(r"[A-Z][A-Z']*", word, text)


def display_name(text: str) -> str:
    """Drop the state's "(ALR/ALZ)" mark and close up "I I I" and "L C"."""
    text = re.sub(r"\s*\(ALR/ALZ\)?\s*$", "", text.strip())
    text = re.sub(r"\bI I I\b", "III", re.sub(r"\bL C\b", "LC", text))
    return _title(re.sub(r"\bI I\b", "II", text))


def search_form(code: str) -> dict[str, str]:
    """What the search page sends for every active home of one type, on one page."""
    form = {
        "draw": "1", "start": "0", "length": "-1", "order[0][column]": "0", "order[0][dir]": "asc",
        "search[value]": "", "search[regex]": "false",
        "FedCode": f"{code}*", "NameFilter": "", "CountyFilter": "All Counties", "LegalNameFilter": "",
        "StatusFilter": "active", "ContactFilter": "", "WithinDistance": "9999", "ZIPFilter": "",
        "PaymentFilter": "medicare,medicaid,ssi,private", "BedsFilter": ",", "LicenseFilter": "", "ApprovedAMAPs": "0",
    }
    column = {"data": "Name", "name": "", "searchable": "true", "orderable": "true",
              "search][value": "", "search][regex": "false"}
    return form | {f"columns[0][{key}]": value for key, value in column.items()}


def parse_search(body: str, code: str) -> list[Home]:
    try:
        answer = json.loads(body)
        rows, total = answer["data"], answer["recordsTotal"]
    except (ValueError, KeyError, TypeError) as exc:
        raise SourceError(f"the search did not answer with a list: {body[:120]}") from exc
    if not rows or len(rows) != total:
        raise SourceError(f"the search lists {total} homes of type {code} but sent {len(rows)}")
    homes = []
    for row in rows:
        if row["Status"] != "Active" or not (row["FedCode"] or "").startswith(code):
            raise SourceError(f"the search sent {row['Name']} with status {row['Status']} and type {row['FedCode']}")
        owner = re.sub(r"\bL L C\b", "LLC", row["LegalName"] or "")
        owner = display_name(re.split(r"\s+(?:DBA|TRADENAME)\b", owner, flags=re.I)[0].strip(" ,").replace(" ,", ","))
        kind = row["LicenseType"]
        expires = datetime.strptime(row["ExpiresDate"], "%Y/%m/%d").date() if row["ExpiresDate"] else None
        if "provisional" in (kind or "").lower():
            status = "PROVISIONAL"
        else:
            # Past its date the state still lists the home as active but shows no current license.
            status = "LICENSED" if expires and expires >= date.today() else "ACTIVE"
        homes.append(Home(
            external_id=str(row["DT_RowId"]),
            name=display_name(row["Name"]),
            street=_title(", ".join(dict.fromkeys(filter(None, (row["Street"], row["Street2"]))))) or None,
            city=_title(row["City"]),
            zip=(row["ZIP"] or "")[:5] or None,
            county=row["County"],
            phone=row["PhoneNumberExport"] if re.search(r"\d", row["PhoneNumberExport"] or "") else None,
            beds=row["LicensedBedCount"] or None,
            license_number=row["Number"],
            license_type=kind,
            license_status=status,
            license_expiration=expires,
            operator_name=owner if _ORGANIZATION.search(owner) else None,
            facility_type=TYPES[code],
            source_url=f"{DETAILS}{row['DT_RowId']}",
        ))
    return homes


def roster(source: StateSource) -> list[Home]:
    homes: list[Home] = []
    for code in TYPES:
        homes += parse_search(source.text(SEARCH, method="POST", data=search_form(code), use_cache=False), code)
    return sorted(homes, key=lambda home: -(home.beds or 0))


# ---------------------------------------------------------------- names of people

# Findings call people "Employee #66" and "Resident #49". A few plans use real names.
_NAME = r"[A-Z][a-z'’-]+\s{1,2}(?:[A-Z]\.?\s)?[A-Z][A-Za-z'’-]+"  # a name can run over a line
_TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\b\.? [A-Z][\w'’-]+(?: [A-Z][a-z'’-]+)?")
_BEFORE = re.compile(
    rf"\b(?i:administrator|director|owner|manager|nurse|RN|LPN|coordinator|licensee)\b[:,]?\s({_NAME})"
)
_AFTER = re.compile(
    rf"\b({_NAME}|[A-Z]{{2}} [A-Z][a-z]+)(?=,?\s(?:the )?"
    r"(?i:administrator|owner|certified|licensed|RN|LPN|APRN|FNP|MD|DO|PA-C|(?:executive |nursing )?director)\b)"
)
# Words that show a capitalised pair is a job or a heading and not a name.
_NOT_A_NAME = re.compile(
    r"\b(?:the|and|will|was|is|or|of|to|on|at|by|during|based|going|forward|assisted|living|memory|care|activit\w+"
    r"|maintenance|assistant|director|executive|licensed|practical|registered|certified|nurs\w+|health\w*"
    r"|wellness|resident\w*|staff|employee|facility|administrator|manager|owner|designee|dietary|culinary"
    r"|services?|human|resources|regional|community|documentation|interview|review|medication|medical|clinical"
    r"|program|operations|business|office|plan|correction|date|completion|fire|safety|emergency|job|description"
    r"|title|training|social|worker|square|life|lifestyle|enrichment|engagement|sales|marketing|move|approved"
    r"|assistive|interim|acting|new|former|current|personnel|hospice|home|physician|primary|findings?|orders?"
    r"|appointments?|visits?|first|aid|supervisor|kitchen|dining|food|protection|infection|control|agency|aide"
    r"|specialist|leader|lead|team|policy|policies|manual|form|contract|agreement|department|unit|coordinator"
    r"|practitioner|provider|corporate|quality|assurance|compliance|surveyor|administrative|relations|aides?|due)\b",
    re.I,
)
REMOVED = "[name removed]"


def without_people(text: str) -> str:
    names = {match[1] for pattern in (_BEFORE, _AFTER) for match in pattern.finditer(text)}
    names = {name for name in names if not _NOT_A_NAME.search(name)}
    surnames = {name.split()[-1] for name in names | set(_TITLED.findall(text)) if not _NOT_A_NAME.search(name)}
    text = _TITLED.sub(REMOVED, text)
    for name in sorted(names, key=len, reverse=True):
        text = text.replace(name, REMOVED)
    for surname in surnames:
        text = re.sub(rf"(?:\b[A-Z][A-Za-z.]* )?\b{re.escape(surname)}\b", REMOVED, text)
    return text


# ---------------------------------------------------------------- one home

_HEADING = re.compile(r"^\w+day, (\w+ \d{1,2}, \d{4}) - (.+)$")
_RULE = re.compile(r"^Regulation Text for\s*(.*?)\s*:\s*(.+)$", re.S)
_DAY = re.compile(r"^\d\d/\d\d/\d{4}$")
_CLASS = re.compile(r"\((Class I{1,3})\)")
_COMPLAINT = re.compile(r"complaints? *#? *(\d{4,6})", re.I)
_CENSUS = re.compile(r"^(?:\d+\. *)?(?:facility )?census\b\W*(.+)$", re.I | re.M)
_CITED = re.compile(r"\b(?:deficienc\w+|citations?) (?:was|were|is|are)? ?(?:re-?)?cited\b", re.I)
_MEETS = re.compile(
    r"\bfacility (?:substantially meets the state requirements|was found to be in substantial compliance)", re.I
)
# A survey's summary that was typed under a rule instead of under "Initial Comments".
_SUMMARY = re.compile(r"\b(?:deficienc\w+ (?:(?:was|were) )?cited|no deficiencies)\b", re.I)
_NONE_CITED = re.compile(
    r"\bno (?:\w+ )?(?:deficienc|citation)"
    r"|\btags?(?: cited)?: *(?:none|n/?a)\b"
    r"|\b(?:deficiencies|citations)(?: cited)?: *(?:none|no|0|n/?a)\b"
    rf"|{_MEETS.pattern}"
    r"|\bin (?:substantial )?compliance with all\b"
    r"|\b(?:deficienc\w+|citations?|tags?) (?:(?:was|were|is|are|has been|have been) )?(?:all )?(?:corrected|cleared)\b",
    re.I,
)

# The state cuts a rule's title at 45 characters. These are the ones that lose letters.
_CUT_TITLES = {
    "Accident, Illness, and Major Incident Proced": "Accident, Illness, and Major Incident Procedures",
    "Fire Safety, Disaster and Emergency Prepared": "Fire Safety, Disaster and Emergency Preparedness",
}


def is_remark(finding: str) -> bool:
    """A statement that the home complies, or a survey summary, that the state lists as if it were a deficiency."""
    if re.search(r"\bfail|\bbased on .*\bnot\b", finding, re.I):
        return False
    return bool(_MEETS.search(finding) or (len(finding) < 300 and _SUMMARY.search(finding)))


def rule_title(text: str) -> str:
    title = " ".join(text.split()).strip(" .")
    return next((full for cut, full in _CUT_TITLES.items() if title.startswith(cut)), title)


def block_text(tag: Tag) -> str:
    """A block's text with its line breaks, without runs of blank lines."""
    for line_break in tag.find_all("br"):
        line_break.replace_with("\n")
    lines = [" ".join(line.split()) for line in tag.get_text().split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def rule_text(text: str) -> str | None:
    """The rule's wording. The state's pages print the newest rules in a broken encoding, which is left out."""
    return None if not text or "\x7f" in text or text.count("{") > 3 else text


def outcome(comments: str, follow_up: bool) -> str | None:
    """The state's own sentence on the result, such as "The complaint was unsubstantiated, and ..."."""
    if complaint := re.search(r"The (?:complaint|allegation)s? (?:was|were) [^.\n]*substantiated[^.\n]*", comments):
        return complaint[0].strip() + "."
    # A follow-up often repeats the first survey's tag list, which is not its own result.
    words = r"\b(?:corrected|cleared|re-?cited?)\b" if follow_up else r"deficienc|citation|\btags?\b|compliance|meets"
    for sentence in re.split(r"\n|(?<=\.)\s", comments):
        # A comment that lost its line breaks runs the dates and the result together.
        if re.search(words, sentence, re.I) and not re.search(r"[a-z\d][A-Z][a-z]", sentence):
            return sentence.strip()
    return None


def none_cited(comments: str, follow_up: bool) -> bool:
    """True only where the state says nothing was cited, or that a follow-up found it all corrected."""
    if not _NONE_CITED.search(comments):
        return False
    return follow_up or not _CITED.search(_NONE_CITED.sub("", comments))


# One listed deficiency: the rule's title, the citation if it stands, the date if the state saw it corrected.
Listed = tuple[str, Citation | None, date | None]


def parse_panel(panel: Tag, source_url: str) -> tuple[Visit, list[Listed]]:
    heading = _HEADING.match(" ".join(panel.select_one(".panel-heading strong").get_text().split()))
    body = panel.select_one(".panel-collapse[id]")
    if not heading or body is None:
        raise SourceError("a survey heading was not understood")
    kind = heading[2]
    follow_up = "follow-up" in kind.lower()
    windows = {window.get("id"): window for window in body.select(".modal")}
    comments: list[str] = []
    listed: list[Listed] = []
    for row in body.select("table > tr, table > tbody > tr"):
        cells = [" ".join(cell.get_text().split()) for cell in row.find_all("td", recursive=False)]
        if "link-row" not in row.get("class", []):
            # A rule found corrected has no window, only its title and the date.
            if not follow_up or len(cells) != 2 or not _DAY.match(cells[1]):
                raise SourceError(f"survey {body['id']} lists a deficiency as {cells}")
            listed.append((rule_title(cells[0]), None, datetime.strptime(cells[1], "%m/%d/%Y").date()))
            continue
        window = windows.get(row.get("data-target", "").lstrip("#"))
        if window is None:
            raise SourceError(f"survey {body['id']} lists a deficiency with no text")
        heads = [" ".join(head.get_text().split()) for head in window.select("h4.modal-title")]
        texts = [block_text(part) for part in window.select(".modal-body")]
        rule = _RULE.match(heads[0]) if heads else None
        expected = ["Statement of Deficiency", "Facility's Plan of Correction"][: len(heads) - 1]
        if not rule or len(heads) != len(texts) or len(heads) < 2 or heads[1:] != expected:
            raise SourceError(f"survey {body['id']} has a deficiency window headed {heads}")
        number, title = rule[1].rstrip("."), rule_title(rule[2])
        if title.lower().startswith("initial comment"):
            comments.append(texts[1])
            continue
        if is_remark(texts[1]):
            comments.append(texts[1])
            continue
        if follow_up and not texts[1]:
            listed.append((title, None, None))  # Listed again with nothing found.
            continue
        wording = rule_text(texts[0])
        classes = set(_CLASS.findall(wording or ""))
        listed.append((title, Citation(
            code=number or title,
            description=": ".join(filter(None, (title, wording))) if number else wording,
            narrative=without_people(texts[1]) or None,
            # The class belongs to the rule: "the most serious classification that may be
            # assigned to that standard" (64 CSR 14-3.11). It doesn't rate this finding,
            # so no severity is set.
            severity_raw=classes.pop() if len(classes) == 1 else None,
            plan_of_correction=(without_people(texts[2]) or None) if len(texts) > 2 else None,
        ), None))
    remarks = "\n".join(comments)
    if not follow_up and none_cited(remarks, follow_up):
        # A rule listed with nothing under it doesn't outweigh "No citations".
        listed = [item for item in listed if item[1] and item[1].narrative]
    citations = [cite for _, cite, _ in listed if cite]
    all_corrected = bool(listed) and all(corrected for _, _, corrected in listed)
    raw: dict[str, object] = {"follow_up": follow_up, "life_safety": "life safety" in kind.lower()}
    if numbers := list(dict.fromkeys(_COMPLAINT.findall(remarks))):
        raw["complaint_numbers"] = numbers
    if result := outcome(remarks, follow_up):
        raw["outcome"] = without_people(result)
    if citations and not follow_up and none_cited(remarks, follow_up):
        raw["summary_conflict"] = True  # The summary says none were cited, yet a citation is listed.
    if census := _CENSUS.search(remarks):
        raw["census"] = census[1]
    visit = Visit(
        event_id=body["id"],
        visit_date=datetime.strptime(heading[1], "%B %d, %Y").date(),
        visit_type=kind,
        # A follow-up only checks the correction of an earlier complaint survey.
        is_complaint="complaint" in kind.lower() and not follow_up,
        source_url=source_url,
        citations=citations,
        citation_count=len(citations) or (0 if all_corrected or none_cited(remarks, follow_up) else None),
        raw=raw,
    )
    return visit, listed


def link_follow_ups(surveys: list[tuple[Visit, list[Listed]]]) -> None:
    """Date each citation a follow-up found corrected, and mark the ones it cited again.

    A follow-up has the first survey's id with the last character moved on, and
    names a corrected rule by its title alone. Where one title was cited more than
    once, the two lists are matched by their order, and only if they are as long.
    """
    still_open: dict[tuple[str, str], list[list[Citation]]] = {}
    for visit, listed in sorted(surveys, key=lambda survey: survey[0].event_id):
        for title in dict.fromkeys(title for title, _, _ in listed):
            rows = [(cite, corrected) for name, cite, corrected in listed if name == title]
            key = (visit.event_id[:-1], title)
            before = still_open.pop(key, None) or [[] for _ in rows]
            if len(before) != len(rows):
                continue
            for same, (cite, corrected) in zip(before, rows):
                if same and cite:
                    cite.is_repeat = True  # Cited before and still not corrected. Anything else here is new.
                for earlier in same if corrected else ():
                    earlier.corrected_date = corrected
            still_open[key] = [
                same + ([cite] if cite else []) for same, (cite, corrected) in zip(before, rows) if not corrected
            ]


def report_links(page: str) -> dict[str, str]:
    """Survey id to the address of the state's own report."""
    soup = BeautifulSoup(page, "html.parser")
    if "SURVEY HISTORY" not in " ".join(head.get_text() for head in soup.select("h2")):
        raise SourceError("the survey history page was not understood")
    return {
        button["data-eventid"]: REPORT.format(button["data-survid"], button["data-saveas"])
        for button in soup.select("button[data-eventid][data-survtype=State]")
        if not button.get("data-follow")
    }


def parse_details(page: str, home: Home, links: dict[str, str]) -> Home:
    soup = BeautifulSoup(page, "html.parser")
    fields = {
        " ".join(label.get_text().split()): " ".join(label.find_next_sibling("div").get_text().split())
        for label in soup.select("#home .row > div")
        if label.get_text().strip().endswith(":") and label.find_next_sibling("div")
    }
    heading = next((head.get_text() for head in soup.select("h2")), "")
    if display_name(re.sub(r"\s+DETAILS\s*$", "", heading)) != home.name:
        raise SourceError(f"the details page is for {heading.strip()!r}")
    alzheimers = fields.get("Alzh:", "0")
    if not alzheimers.isdigit():
        raise SourceError(f"Alzheimer's beds read {alzheimers!r}")
    if int(alzheimers):
        home.memory_care = True
        home.memory_care_source = f"OHFLAC facility lookup, Bed Information: {alzheimers} licensed Alzheimer's beds"
    surveys: dict[str, tuple[Visit, list[Listed]]] = {}
    for tab in ("health", "lsc"):
        section = soup.select_one(f"#{tab}")
        if section is None:
            raise SourceError(f"the details page has no {tab} section")
        panels = section.select("div.panel.panel-primary")
        if not panels and "According to our records" not in section.get_text():
            raise SourceError(f"the {tab} section lists no surveys and doesn't say so")
        for panel in panels:
            event = panel.select_one(".panel-collapse[id]")
            survey = parse_panel(panel, links.get(event["id"] if event else "", home.source_url))
            surveys.setdefault(survey[0].event_id, survey)
    link_follow_ups(list(surveys.values()))
    home.visits = sorted((visit for visit, _ in surveys.values()), key=lambda visit: visit.visit_date, reverse=True)
    home.visits_complete = True
    return home


def read_home(source: StateSource, home: Home) -> Home:
    links = report_links(source.text(f"{HISTORY}{home.external_id}"))
    return parse_details(source.text(home.source_url), home, links)
