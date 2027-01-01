"""South Dakota: assisted living centers.

The Department of Health lists every center by city on one page, with the PDF of
each survey in two columns: "Survey Inspection Report" and "Complaint Survey Report".

A report is the state's Statement of Deficiencies. It reaches us in three forms:
  * digital: the state's own text. Everything in it is loaded.
  * read scan: a scan whose text was added by reading the picture. It turns
    "10/6/26" into "10I6126", so no sentence of it is loaded. A rule is loaded only
    when the opening statement and the page's tag column both name it.
  * scan: a picture. Only its date, type and address are loaded.

The page gives no address, bed count or state id. The address comes from the reports.
"""

from __future__ import annotations

import difflib
import hashlib
import html
import re
import subprocess
import tempfile
from collections import Counter
from datetime import date, datetime

from bs4 import BeautifulSoup

from new_state_records import Citation, Home, Visit, slugify
from state_source import SourceError, StateSource

AGENCY = "SD-DOH"
MIN_GAP_S = 2.5

SITE = "https://doh.sd.gov"
LIST = f"{SITE}/health-data-reports/health-facility-survey-reports/assisted-living-center-reports"
HEADINGS = ["Facility", "Survey Inspection Report", "Complaint Survey Report"]
SURVEY, COMPLAINT = "survey", "complaint"
# The programs that print the state's form. Anything else with text is a read scan.
DIGITAL = ("crystal", "pdfreactor")

# The list's spelling of a city, and the one on the home's own reports.
CITY_SPELLING = {"Sommerset": "Summerset"}
# Names on a home's older reports. The state id and address on those forms are the home's own.
FORMER_NAMES = {
    "rapid-city-good-samaritan-st-martin-village-rapid-city": "Heritage Place",
    "spearfish-heartland-senior-living": "Sandstone Senior Living",
    "winner-daybreak-village-inc": "Elder Inn",
}

Word = tuple[float, float, str]  # left, top, text


# ---------------------------------------------------------------- the list


def parse_list(page: str) -> list[tuple[Home, list[dict]]]:
    """Each open center with its reports: {"date", "url", "columns"}."""
    found = []
    for title in BeautifulSoup(page, "html.parser").select("table h5"):
        table, row, section = title.find_parent("table"), title.find_parent("tr"), title.find_parent("section")
        headings = [cell.get_text(" ", strip=True) for cell in table.find_all("th")]
        city = section.find("h4") if section else None
        cells = row.find_all("td", recursive=False)
        if headings != HEADINGS or city is None or len(cells) != 3:
            raise SourceError(f"the list shows {title.get_text(strip=True)} in an unknown layout")
        name, city = " ".join(title.get_text(" ", strip=True).split()), city.get_text(" ", strip=True)
        note = " ".join(tag.get_text(" ", strip=True) for tag in cells[0].find_all("p"))
        if "closed" in note.lower():
            continue
        if note:
            raise SourceError(f"{name} has an unknown note: {note}")
        reports: dict[str, dict] = {}
        for column, cell in zip((SURVEY, COMPLAINT), cells[1:]):
            for link in cell.select("a[href]"):
                label = re.fullmatch(r"(\d{4}/\d\d/\d\d) Report", link.get_text(" ", strip=True))
                if not label or not re.fullmatch(r"/media/\w+/[^/?]+\.pdf", link["href"]):
                    raise SourceError(f"{name} has an unknown link: {link['href']}")
                # One file can stand in both columns, under two addresses.
                file = link["href"].rsplit("/", 1)[1]
                report = reports.setdefault(file, {"url": SITE + link["href"], "columns": []})
                report["date"] = datetime.strptime(label[1], "%Y/%m/%d").date()
                report["columns"].append(column)
        city = CITY_SPELLING.get(city, city)
        home = Home(
            external_id=slugify(f"{city} {name}"),
            name=name,
            city=city,
            source_url=LIST,
            facility_type="Assisted Living Center",
            license_type="Assisted Living Center",
            license_status="LICENSED",
        )
        found.append((home, list(reports.values())))
    if len(found) < 100:
        raise SourceError(f"the list shows only {len(found)} open centers")
    return found


_reports: dict[str, list[dict]] = {}


def roster(source: StateSource) -> list[Home]:
    found = parse_list(source.text(LIST))
    _reports.update({home.external_id: reports for home, reports in found})
    return [home for home, _ in found]


# Words that don't tell one home from another.
_COMMON = set("alc assisted care center centre health home inc licing living llc poc retirement senior services the updated".split())


def other_home(home: Home, title: str) -> bool:
    """Whether a file name or printed name is another home's.

    The state filed Courtyard Villa's report under Good Samaritan Society Miller.
    """
    known = slugify(f"{home.name} {home.city} {FORMER_NAMES.get(home.external_id, '')}")
    known_words = known.split("-") + (["gss"] if "good-samaritan" in known else [])
    joined = known.replace("-", "")
    # The city is in most titles, so it proves nothing.
    city = slugify(home.city).split("-")
    words = [word for word in re.findall(r"[a-z]{3,}", title.lower()) if word not in _COMMON]
    words = [word for word in words if not difflib.get_close_matches(word, city, cutoff=0.75)]
    return bool(words) and not any(word in joined or difflib.get_close_matches(word, known_words, cutoff=0.8) for word in words)


# ---------------------------------------------------------------- PDF text


def run(tool: str, *args: str) -> str:
    done = subprocess.run([tool, *args], capture_output=True, timeout=120, check=False)
    if done.returncode:
        raise SourceError(f"{tool} failed: {done.stderr.decode('utf-8', 'replace')[:120]}")
    return done.stdout.decode("utf-8", "replace")


def read_pdf(body: bytes) -> tuple[str, list[list[Word]]]:
    """The program that made the file, and each page's words with their place."""
    if not body.startswith(b"%PDF"):
        raise SourceError("a report is not a PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as file:
        file.write(body)
        file.flush()
        maker = " ".join(re.findall(r"^(?:Creator|Producer): *(.*)$", run("pdfinfo", file.name), re.M))
        text = run("pdftotext", "-bbox", file.name, "-")
    pages = []
    for page in re.findall(r"<page [^>]*>(.*?)</page>", text, re.S):
        words = re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)"[^>]*>(.*?)</word>', page)
        pages.append([(float(left), float(top), html.unescape(word)) for left, top, word in words])
    return maker, pages


def lines_of(words: list[Word]) -> list[Word]:
    """Words joined into lines, top to bottom."""
    rows: list[list[Word]] = []
    for word in sorted(words, key=lambda item: (item[1], item[0])):
        if rows and abs(word[1] - rows[-1][0][1]) < 4:
            rows[-1].append(word)
        else:
            rows.append([word])
    return [(min(row)[0], row[0][1], " ".join(text for _, _, text in sorted(row))) for row in rows]


def paragraphs(lines: list[Word]) -> list[str]:
    """Lines put back into paragraphs. An empty line starts a new one."""
    parts: list[str] = []
    last = None
    for _, top, text in lines:
        new_page = last is not None and top < last
        if parts and ((new_page and not re.search(r"[.:]$", parts[-1])) or (not new_page and top - last < 15)):
            parts[-1] += " " + text
        else:
            parts.append(text)
        last = top
    return parts


# ---------------------------------------------------------------- one report

_TAG = re.compile(r"^\{?S ?(\d{3,4})\}?(?: \{?S ?\1\}?)?(?: (.*))?$", re.I)
_RULE = r"44:\d\d:\d\d:\d\d(?:\.\d\d)?(?:\([\w, -]+\))*"
_NOT_MET = re.compile(
    r"This (?:Administrative Rule of South Dakota|LICENSURE REQUIREMENT) is not met as evidenced by:?", re.I
)
_TITLED = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.? (?:[A-Z][\w'’-]+ )?[A-Z][\w'’-]+")
_CITY = re.compile(r"^(?:(.*?) ?, )?([A-Z][A-Z .'-]+), ?(?:SD|South Dakota),? (57\d{3})\b", re.I)


KINDS = {"revisit": "revisit", "complaint": "complaint", "compliant": "complaint", "licensure": "licensure"}


def tag_code(digits: str) -> str:
    """S096, which a newer form prints as S0096."""
    return f"S{int(digits):03d}"


def surveys_in(statement: str) -> list[dict]:
    """The surveys an opening statement speaks of, with the state's result for each."""
    found = []
    for part in re.split(r"(?=\bAn? (?:[\w-]+ ){1,5}survey\b)", statement):
        named = re.match(r"An? ((?:[\w-]+ )+?)survey\b", part)
        # The state sometimes types "A compliant survey".
        kind = named and next((kind for word, kind in KINDS.items() if word in named[1].lower()), None)
        if not kind:
            continue
        cited = [tag_code(digits) for digits in re.findall(r"S ?(\d{3,4})\b", part)]
        if re.search(r"\bnot in compliance\b", part, re.I):
            result = "not in compliance"
        else:
            # A scan can lose the "not", so only the state's full phrase counts, and only with no rule named.
            result = "in compliance" if re.search(r"\b(?:found|is|was|were) in compliance\b", part) and not cited else None
        found.append({"kind": kind, "result": result, "cited": list(dict.fromkeys(cited))})
    return found


def printed_header(words: list[Word]) -> dict:
    """Survey date, state id, complaint mark, street and ZIP from the top of one page."""
    day = [text for left, top, text in words if left > 450 and 60 < top < 130 and re.fullmatch(r"\d\d/\d\d/\d{4}", text)]
    ids = [text for left, top, text in words if 150 < left < 240 and 70 < top < 125 and re.fullmatch(r"\d{5,6}", text)]
    marks = [text for left, top, text in words if left > 450 and 60 < top < 105 and text in ("C", "R", "R-C")]
    name = " ".join(text for left, top, text in sorted(words, key=lambda word: word[0]) if left < 236 and 121 < top < 152)
    header = {"id": ids[0] if ids else None, "mark": marks[0] if marks else None, "name": name, "date": None, "place": None}
    if day:
        try:
            header["date"] = datetime.strptime(day[0], "%m/%d/%Y").date()
        except ValueError:
            pass  # a misread date
    street = None
    for _, _, text in lines_of([word for word in words if 236 < word[0] < 560 and 100 < word[1] < 165]):
        city = _CITY.match(text)
        if city:
            street = city[1] or street
            header["place"] = (street, city[2].strip(), city[3]) if street else None
            break
        street = None if text.startswith("STREET") else text
    return header


def most_common(values: list) -> tuple:
    """(value, times read) for what most pages say."""
    counted = Counter(value for value in values if value)
    return counted.most_common(1)[0] if counted else (None, 0)


def parse_report(body: bytes) -> dict:
    maker, pages = read_pdf(body)
    # A scanned page has no words, or only a stamp. Half a report is no report.
    if min(map(len, pages), default=0) < 20:
        return {"form": "scan"}
    opening = " ".join(text for _, _, text in pages[0][:80])
    if "CENTERS FOR MEDICARE" in opening.upper():
        return {"form": "nursing home"}
    digital = any(name in maker.lower() for name in DIGITAL)
    headers = [printed_header(words) for words in pages]
    report = {"form": "digital" if digital else "read scan", "headers": headers}
    report.update(digital_body(pages) if digital else read_scan_body(pages))
    return report


def column_edges(words: list[Word]) -> tuple[float, float] | None:
    """Where the body starts, and where its right half does."""
    heads = [(left, top) for left, top, text in words if text == "PREFIX" and 130 < top < 200]
    ends = [top for _, top, text in words if text in ("TAG", "DEFICIENCY)") and 130 < top < 210]
    right = [left for left, _ in heads if left > 250]
    return (max(ends) + 7, right[0] - 9) if right and ends else None


def body_words(words: list[Word], edges: tuple[float, float] | None) -> tuple[list[Word], float]:
    """Words between the column headings and the foot, and where the right half starts."""
    if edges is None:
        raise SourceError("a report page has no column headings")
    foot = min(
        (top for _, top, text in lines_of(words) if top > 500 and re.match(r"LABORATORY DIR|STATE FORM|Office of Primary", text)),
        default=760,
    )
    return [word for word in words if edges[0] < word[1] < foot - 2], edges[1]


def digital_body(pages: list[list[Word]]) -> dict:
    sections: list[tuple[str, list[Word]]] = []
    plan = False
    for number, words in enumerate(pages, start=1):
        body, middle = body_words(words, column_edges(words))
        plan = plan or any(left > middle + 40 for left, _, _ in body)
        for left, top, text in lines_of([word for word in body if word[0] < middle]):
            tag = _TAG.match(text) if left < 60 else None
            if tag:
                code, text = tag_code(tag[1]), tag[2] or ""
                if re.match(r"Continued from page", text, re.I):
                    if not sections or sections[-1][0] != code:
                        sections.append((code, []))  # the form pushed the whole tag to this page
                    continue
                if not (sections and sections[-1][0] == code and not sections[-1][1]):
                    sections.append((code, []))
            if not sections:
                raise SourceError(f"report page {number} has text that belongs to no tag")
            if text:
                sections[-1][1].append((left, top, text))
    statement = [part for code, lines in sections if code == "S000" for part in paragraphs(lines)]
    statement = [part for part in statement if part != "Compliance Statement"]
    if not statement:
        raise SourceError("a report has no compliance statement")
    citations = [parse_citation(code, lines) for code, lines in sections if code != "S000"]
    surveys = surveys_in(" ".join(statement))
    count = len(citations) or stated_none(surveys)
    return {
        "surveys": surveys, "citations": citations, "count": count, "plan": plan,
        "statement": _TITLED.sub("[name removed]", "\n\n".join(statement)),
    }


def stated_none(surveys: list[dict]) -> int | None:
    """0 when every survey in the report ended in compliance. None when it doesn't say."""
    if any(one["cited"] or one["result"] == "not in compliance" for one in surveys):
        return None
    clean = {one["kind"] for one in surveys if one["result"]}
    return 0 if surveys and clean == {one["kind"] for one in surveys} else None


def parse_citation(code: str, lines: list[Word]) -> Citation:
    parts = paragraphs(lines)
    title, text = parts[0], "\n\n".join(parts[1:])
    found = _NOT_MET.search(text)
    if not found:
        raise SourceError(f"{code} has no line that parts the rule from the finding")
    rule, narrative = text[: found.start()].strip(), text[found.end() :].strip()
    number = re.match(r"CFR\(s\): (\S+)\s*", rule)  # the newer form prints the rule number here
    if number:
        title, rule = f"{number[1]} {title}", rule[number.end() :]
    return Citation(
        code=code,
        description=f"{title}\n\n{rule}".strip(),
        narrative=_TITLED.sub("[name removed]", narrative) or None,
    )


def clean_title(text: str) -> str:
    """"44:70:02:06 Food Service" from a read scan, or the number alone if a word looks misread."""
    text = re.sub(r" ?: ?(?=\d\d)", ":", text)
    number = re.match(_RULE, text)[0]
    title = text[len(number) :].strip()
    sound = all(re.fullmatch(r"[A-Z][a-z]+(?:[-/'’][A-Za-z]+)*,?|and|or|of|the|to|for|in|\.\.\.", word) for word in title.split())
    return f"{number} {title}".strip() if sound else number


def read_scan_body(pages: list[list[Word]]) -> dict:
    """Rules cited, where the opening statement and the tag columns agree. Nothing else."""
    opening: list[str] = []
    titles: dict[str, str] = {}
    printed: set[str] = set()
    plan = before_rules = True
    edges = next(filter(None, map(column_edges, pages)), None)
    if edges is None:
        return {"surveys": [], "citations": [], "count": None, "plan": False, "statement": None, "unconfirmed": True}
    for words in pages:
        # Headings are sometimes unreadable. The form is the same on every page.
        body, middle = body_words(words, column_edges(words) or edges)
        plan = plan or any(left > middle + 40 for left, _, _ in body)
        left_lines = lines_of([word for word in body if word[0] < middle])
        # "S201" can be read as "5201".
        tags = [
            (top, _TAG.match(re.sub(r"^5 ?(?=\d{3}$)", "S", text)))
            for _, top, text in lines_of([word for word in body if middle - 4 < word[0] < middle + 36])
        ]
        tags += [(top, _TAG.match(re.sub(r"^(\{?[Ss] ?\d{3,4}\}?)\b.*", r"\1", text))) for left, top, text in left_lines if left < 58]
        # Tags have three digits, or four that start with 0. "S 1651" is "S 165" and a ruled line.
        tags = [(top, tag_code(tag[1])) for top, tag in tags if tag and int(tag[1]) < 1000]
        printed |= {code for _, code in tags}
        for at, (_, top, text) in enumerate(left_lines):
            rule = re.search(r"44 ?: ?\d\d ?: ?\d\d ?: ?\d\d.*", text)
            code = next((code for place, code in tags if abs(place - top) < 6 and code != "S000"), None)
            if rule and code:
                title = rule[0]
                for (_, above, _), (_, below, more) in zip(left_lines[at:], left_lines[at + 1 :]):
                    if below - above > 14:
                        break
                    title += " " + more
                titles.setdefault(code, clean_title(title))
            if rule or _NOT_MET.search(text):
                before_rules = False
            if before_rules:
                opening.append(text)
    surveys = surveys_in(" ".join(opening).replace("suNey", "survey"))
    listed = {code for one in surveys for code in one["cited"]}
    printed -= {"S000"}
    if listed and listed == printed:
        citations = [Citation(code=code, description=titles.get(code)) for code in sorted(listed)]
        return {"surveys": surveys, "citations": citations, "count": len(citations), "plan": plan, "statement": None}
    count = stated_none(surveys) if not printed else None
    if count is None:
        surveys = [{"kind": one["kind"], "result": None, "cited": []} for one in surveys]
    return {
        "surveys": surveys, "citations": [], "count": count, "plan": plan, "statement": None,
        "unconfirmed": count is None,
    }


# ---------------------------------------------------------------- one home

LISTED_TYPES = {
    (SURVEY,): "Survey inspection",
    (COMPLAINT,): "Complaint survey",
    (COMPLAINT, SURVEY): "Survey inspection and complaint survey",
}


def make_visit(listed: dict, report: dict) -> Visit:
    day, raw = listed["date"], {"document": report["form"], "listed_under": sorted(set(listed["columns"]))}
    surveys = report.get("surveys") or []
    kinds = [kind for kind in ("licensure", "complaint", "revisit") if any(one["kind"] == kind for one in surveys)]
    if report["form"] != "scan":
        printed, times = most_common([header["date"] for header in report["headers"]])
        named = re.match(r"(\d\d)-?(\d\d)-?(?:20)?(\d\d)[_-]", listed["url"].rsplit("/", 1)[1])
        in_name = f"20{named[3]}-{named[1]}-{named[2]}" if named else None
        # The links have a few wrong dates. The form's own date wins where it reads soundly.
        if printed and (report["form"] == "digital" or times > 1 or str(printed) in (str(day), in_name)):
            day = printed
        raw["surveys"] = surveys
        if report["form"] == "digital":
            raw["state_facility_id"] = report["headers"][0]["id"]
        if report.get("unconfirmed"):
            raw["rules_unconfirmed"] = True
        if report["plan"]:
            raw["plan_of_correction_in_report"] = True
    if day != listed["date"]:
        raw["listed_date"] = str(listed["date"])
    complaint = next((one for one in surveys if one["kind"] == "complaint"), None)
    if complaint and complaint["result"]:
        raw["outcome"] = f"Found {complaint['result']}"
    visit_type = " and ".join(kinds) + " survey" if kinds else LISTED_TYPES[tuple(raw["listed_under"])]
    return Visit(
        event_id=f"{day:%Y%m%d}",
        visit_date=day,
        visit_type=visit_type[0].upper() + visit_type[1:],
        is_complaint=COMPLAINT in listed["columns"] or complaint is not None,
        source_url=listed["url"],
        citations=report.get("citations", []),
        citation_count=report.get("count"),
        narrative=report.get("statement"),
        raw=raw,
    )


def same_survey(first: tuple[dict, dict, str], second: tuple[dict, dict, str]) -> tuple[dict, dict, str]:
    """One survey filed twice. Keep the readable copy, then the one from the complaint column.

    The two files are almost always the same. Where they differ, one is a correction.
    """
    rank = {"digital": 2, "read scan": 1}
    keep, other = sorted(
        (first, second), key=lambda one: (rank.get(one[1]["form"], 0), COMPLAINT in one[0]["columns"]), reverse=True
    )
    if keep[2] != other[2] and keep[1]["form"] == other[1]["form"] == "digital" and keep[1]["citations"] != other[1]["citations"]:
        raise SourceError(f"two different reports for {keep[0]['date']}")
    return {**keep[0], "columns": [*keep[0]["columns"], *other[0]["columns"]]}, keep[1], keep[2]


def read_home(source: StateSource, home: Home) -> Home:
    surveys: dict[date, tuple[dict, dict, str]] = {}
    places: list[tuple[date, bool, tuple]] = []
    for one in _reports[home.external_id]:
        body = source.fetch(one["url"])
        report = parse_report(body)
        printed_name = report["headers"][0]["name"] if report.get("headers") else ""
        if other_home(home, one["url"].rsplit("/", 1)[1].removesuffix(".pdf")) and (not printed_name or other_home(home, printed_name)):
            print(f"  left out {home.external_id} {one['date']}: another home's report, {one['url']}")
            continue
        if report["form"] == "nursing home":
            print(f"  left out {home.external_id} {one['date']}: a federal nursing home form")
            continue
        day = make_visit(one, report).visit_date
        found = (one, report, hashlib.sha256(body).hexdigest())
        surveys[day] = same_survey(surveys[day], found) if day in surveys else found
        places += [(day, report["form"] == "digital", header["place"]) for header in report.get("headers", []) if header["place"]]
    home.visits = [make_visit(one, report) for _, (one, report, _) in sorted(surveys.items(), reverse=True)]
    # A read scan runs words together ("130 6TH ST" as "1306TH ST") on every page, so it takes two
    # pages that agree, a house number that stands alone, and no digits and letters joined.
    repeated = Counter(place for _, _, place in places)
    sound = [
        (day, digital, repeated[place], place)
        for day, digital, place in places
        if digital
        or (repeated[place] > 1 and re.match(r"\d+ ", place[0]) and not re.search(r"\d(?!(?:ST|ND|RD|TH)\b)[A-Z]|[A-Z]\d", place[0]))
    ]
    if sound:
        *_, (street, city, home.zip) = max(sound)
        if slugify(city) != slugify(home.city):
            raise SourceError(f"the reports are for a home in {city}, not {home.city}")
        home.street = " ".join(street.split())
    home.visits_complete = True
    return home
