#!/usr/bin/env python3
"""Split the text of a Pennsylvania Licensing Inspection Summary into visits and findings.

Plain rules, no model. Every report DHS posts follows one layout:

    Facility Information ... Inspection Information ... Inspection Dates ...
    65a - FS Orientation 1st Day
    1. Requirements
    2600.
    65.a. <the rule>
    Description of Violation
    <what the inspector found>
    Plan of Correction  Accept ( - 05/19/2026)
    <the home's plan>
    Implemented ( - 06/08/2026)

One file can hold several visits, because an enforcement letter encloses every
summary it rests on. Anything that does not fit is returned in `problems`, so a
report we could not read in full is never stored as if we had.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

FOOTER = re.compile(r"^\W*(\d{2}/\d{2}/\d{4})\s+\d{1,3}\s*of\s*\d{1,3}\W*$", re.I)
DATE = re.compile(r"(?<!\d)(\d{2})/(\d{2})/(\d{4})(?!\d)")
ANCHOR = re.compile(r"^\W*([\dIl|]{1,3})\s*[.,]?\s*Requirements?\W*$", re.I)
DESCRIPTION = re.compile(r"^\W*Description\s+of\s+Violation\W*$", re.I)
PLAN = re.compile(r"^\W*Plan\s+of\s+Correction\b", re.I)
HEADING = re.compile(r"^\W*(\d{1,3})\s*[.]?\s*([a-z]{0,2})\s*[.]?\s*(\d{0,2})\s*([ivx]{0,4})\s*(?:[-\u2013\u2014~]|\s)\s*(\S.*?)\s*$", re.I)
CONTINUED = re.compile(r"\(\s*continued\s*\)", re.I)
RULE_LINE = re.compile(r"^\W*(\d{1,3})\s*\.\s*(?:([a-z]{1,2})\s*\.)?\s", re.I)
CHAPTER = re.compile(r"^\W*(2600|2800)\s*\.?\W*$")
CLEAN = re.compile(r"no\s+deficienc(?:y|ies)\s+found|no\s+regulatory\s+citations\s+have\s+been\s+identified", re.I)
STATUS = re.compile(r"\b(not\s+implemented|implemented|withdrawn)\b(?=[^a-z]*(?:[a-z]{0,3}[^a-z]*)?\d{2}/\d{2}/\d{4})", re.I)
# The state's own mark ends its line, after the home's answer: "Not Implemented - 5/31/24)".
# In a scan the reviewer's initials turn to noise and the date may not read.
MARK = re.compile(
    r"(?:^|\s{2,}|Implementation\s+)\W*(not\s+implemented|implemented|withdrawn)\b(?!\s*(?:on|by|as|and|with|at|in|to|for|the|a)\b)[^\n]{0,22}$",
    re.I | re.M,
)
REPEAT = re.compile(r"\brepeat(?:ed)?\s+violation|^\W*repeat(?:ed)?\W{0,4}\d{1,2}/\d{1,2}/\d{2,4}", re.I | re.M)
# "141a 1-10 Medical Evaluation Information": the 1-10 is a list of items, not part of the number.
ITEM_RANGE = re.compile(r"^(\W*\d{1,3}\s*[a-z])\s+\d{1,2}\s*-\s*\d{1,2}\b\s*[-\u2013\u2014]?", re.I)
LICENSE = re.compile(r"Licen\W?s?\W?e\s*#\s*:?\s*(\d{5})", re.I)
ADDRESS = re.compile(r"^\W*Address\s*:\s*(.+?)\s*$", re.I | re.M)
REASONS = ("Renewal", "Complaint", "Incident", "Fine", "Provisional", "Interim", "Monitoring", "Change Legal Entity", "New", "Follow-up")


def iso(text: str) -> str | None:
    found = DATE.search(text)
    if not found:
        return None
    month, day, year = (int(part) for part in found.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:  # a scan can turn 05/21 into 05/71
        return None


def tidy(lines: list[str]) -> str:
    """Join wrapped lines. A run of spaces inside a line is a blacked out name."""
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines + [""]:
        text = re.sub(r"(?<=\S) {2,}(?=\S)", " [redacted] ", line.strip())
        if text:
            current.append(text)
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    return "\n".join(paragraphs).strip()


def visit_pages(pages: list[str]) -> list[list[int]]:
    """Group page numbers by visit. Each summary starts with its Facility Information page."""
    groups: list[list[int]] = []
    for number, page in enumerate(pages):
        if re.search(r"^\W*Facility\s+Information\W*$", page, re.I | re.M):
            groups.append([])
        if groups:
            groups[-1].append(number)
    return groups


def body_lines(pages: list[str], marks: str) -> tuple[list[str], list[bool], list[str]]:
    """Drop page headers and footers. Returns (lines, came from a scan, footer dates)."""
    lines: list[str] = []
    scanned: list[bool] = []
    dates: list[str] = []
    for page, mark in zip(pages, marks.ljust(len(pages), "t")):
        rows = page.replace("\f", "").splitlines()
        first = next((i for i, row in enumerate(rows) if row.strip()), None)
        for index, row in enumerate(rows):
            footer = FOOTER.match(row)
            if footer:
                found = iso(footer.group(1))
                if found:
                    dates.append(found)
                continue
            if index == first and re.search(r"\s\d{5}\W*$", row):
                continue
            if CONTINUED.search(row):
                continue
            lines.append(row)
            scanned.append(mark == "o")
    return lines, scanned, dates


def rule_code(heading: str, rule: list[str], default_chapter: str = "2600") -> tuple[str | None, str | None, str | None]:
    """Return (code, title, problem). The heading and the rule text must agree."""
    chapter = None
    section = letter = None
    for line in rule:
        mark = CHAPTER.match(line)
        if mark:
            chapter = mark.group(1)
            continue
        found = RULE_LINE.match(line)
        if found:
            section, letter = found.group(1), (found.group(2) or "").lower()
            break
    heading = ITEM_RANGE.sub(r"\1 - ", heading)
    head = HEADING.match(heading)
    if not head and not section:
        return None, heading.strip() or None, "no rule number"
    title = re.sub(r"\s{2,}", " ", head.group(5)).strip(" -\u2013\u2014") if head else None
    parts = [chapter or default_chapter]
    problem = None
    if head:
        h_section, h_letter, h_number, h_roman = (head.group(i) or "" for i in range(1, 5))
        if h_number == "0" and not h_letter:  # a scan reads the letter o as a zero
            h_letter, h_number = "o", ""
        if section and h_section != section and not letter and int(section) < 20:
            section = h_section  # the line found is an item in the rule's own list, not its number
        if section and h_section != section:
            problem = f"heading says {h_section}, rule says {section}"
            parts += [section] + ([letter] if letter else [])
        else:
            parts += [h_section] + [part for part in (h_letter.lower(), h_number, h_roman.lower()) if part]
            if letter and h_letter and h_letter.lower() != letter:
                problem = f"heading says {h_section}{h_letter}, rule says {section}.{letter}"
    else:
        parts += [section or ""] + ([letter] if letter else [])
    return "55 Pa Code \u00a7 " + ".".join(parts), title, problem


def read_visit(pages: list[str], marks: str = "") -> dict[str, Any]:
    whole = "\n".join(pages)
    lines, scanned, footers = body_lines(pages, marks)
    problems: list[str] = []
    if any(len("".join(page.split())) < 40 for page in pages):
        problems.append("a page has no readable text")
    front = re.search(r"Inspection\s+Dates\s+and\s+Department.*?(?=Resident\s+Demographic|Inspections\s*/\s*Reviews|\Z)", whole, re.I | re.S)
    dates = sorted({found for line in (front.group(0).splitlines() if front else []) if (found := iso(line))})
    footer = max(set(footers), key=footers.count) if footers else None
    if footer and dates and footer not in dates:
        problems.append("footer date is not in the list of visit dates")
    visit_date = footer or (dates[0] if dates else None)
    if not visit_date:
        problems.append("no visit date")
    reason = re.search(r"Reason\s*:\s*(.*?)(?:\s{2,}|Exit\s+Conference|$)", whole, re.I | re.M)
    scope = re.search(r"^\W*Type\s*:\s*(Full|Partial)", whole, re.I | re.M)
    license_number = LICENSE.search(whole)

    # A home can paste the state's form into its own answer, so a number that does
    # not go up belongs to the finding before it.
    anchors: list[int] = []
    highest = 0
    for i, line in enumerate(lines):
        mark = ANCHOR.match(line)
        if not mark:
            continue
        printed_number = int(mark.group(1)) if mark.group(1).isdigit() else highest + 1
        if str(printed_number).replace("7", "1") == str(highest + 1):  # a scan reads 1 as 7
            printed_number = highest + 1
        if printed_number <= highest and printed_number < 7:
            continue
        anchors.append(i)
        highest = max(highest, min(printed_number, highest + 15))
    findings: list[dict[str, Any]] = []

    chapters = [mark.group(1) for line in lines if (mark := CHAPTER.match(line))]
    chapter = max(set(chapters), key=chapters.count) if chapters else "2600"

    def heading_at(anchor: int) -> int:
        above = anchor - 1
        while above >= 0 and not lines[above].strip():
            above -= 1
        # Two findings under one rule share the heading above the first. What stands
        # above the second is then the end of the first, with the state's mark.
        if above >= 0 and anchor != anchors[0] and (MARK.search(lines[above]) or STATUS.search(lines[above])):
            return anchor
        return above

    for position, anchor in enumerate(anchors):
        start = heading_at(anchor)
        end = heading_at(anchors[position + 1]) if position + 1 < len(anchors) else len(lines)
        block = lines[anchor + 1 : max(end, anchor + 1)]
        at = next((i for i, line in enumerate(block) if DESCRIPTION.match(line)), None)
        plan = next((i for i, line in enumerate(block) if PLAN.match(line) and (at is None or i > at)), None)
        rule = block[: at if at is not None else plan]
        code, title, problem = rule_code(lines[start] if 0 <= start < anchor else "", rule, chapter)
        if start == anchor and not title and findings and str(findings[-1]["code"]).startswith(str(code)):
            title = findings[-1]["title"]
        found = block[at + 1 : plan] if at is not None else []
        tail = block[plan + 1 :] if plan is not None else block[(at or 0) + 1 :]
        after = "\n".join(tail)
        marks = [mark for mark in MARK.findall(after)] or STATUS.findall(after)
        status = re.sub(r"\s+", " ", marks[-1]).lower() if marks else None
        text = tidy(found)
        plan_lines = [
            line for line in tail
            if not re.match(r"^\W*(?:Licensee.s\s+)?Proposed\s+(?:Overall\s+Completion|Date\s+for\s+POC)", line, re.I)
            and not STATUS.search(line) and not MARK.search(line)
        ]
        item = {
            "number": position + 1,
            "code": code,
            "title": title,
            "rule": tidy(rule),
            "text": text,
            "plan": tidy(plan_lines),
            "status": status,
            "repeat": bool(REPEAT.search("\n".join(found))),
            "scanned": any(scanned[anchor : max(end, anchor + 1)]),
        }
        if status == "withdrawn":
            continue
        if problem:
            problems.append(f"finding {position + 1}: {problem}")
        if at is None or (len(text) < 15 and re.search(r"\bhowever\b|\d\s*[ap]\.?m\b|\b(?:home|resident) did not\b", " ".join(rule), re.I)):
            problems.append(f"finding {position + 1}: no description")
        findings.append(item)
    clean = bool(CLEAN.search(whole))
    if not anchors and not clean:
        problems.append("no findings and no statement that there were none")
    if anchors and re.search(r"no\s+deficienc(?:y|ies)\s+found", whole, re.I):
        problems.append("says no deficiencies but lists findings")
    printed = [int(mark) for i in anchors if (mark := ANCHOR.match(lines[i]).group(1)).isdigit()]
    address = ADDRESS.search(whole)
    if len(chapters) > len(anchors) and (not printed or printed[-1] > len(anchors)):
        problems.append("more rules quoted than findings read")
    return {
        "address": re.sub(r"\s{2,}", " ", address.group(1)) if address else None,
        "last_number": max((n for n in printed if n <= len(anchors) + 15), default=0),
        "date": visit_date,
        "dates": dates or ([visit_date] if visit_date else []),
        "license": license_number.group(1) if license_number else None,
        "scope": scope.group(1).title() if scope else None,
        "reason": re.sub(r"\s+", " ", reason.group(1)).strip().replace("/n", "In") if reason else None,
        "findings": findings,
        "withdrawn": len(anchors) - len(findings),
        "clean": not anchors and clean,
        "problems": problems,
    }


def read_report(text: str, marks: str = "") -> dict[str, Any]:
    """Read one file. `marks` holds one letter per page: t for text, o for a scan.

    `letter` names what the state did, when it enclosed a letter.
    """
    pages = text.split("\f")
    marks = marks.ljust(len(pages), "t")
    groups = visit_pages(pages)
    visits = [read_visit([pages[i] for i in group], "".join(marks[i] for i in group)) for group in groups]
    head = "\n".join(pages[: groups[0][0]] if groups else pages)
    if not visits and CLEAN.search(text):
        found = re.search(r"inspections?\s+on\s+([\d/,\s and]+)", text)
        stamp = iso(found.group(1)) if found else None
        number = re.search(r"LICENSE/COC\s*#?\s*:?\s*(\d{5})", text, re.I)
        visits = [
            {"date": stamp, "dates": [stamp] if stamp else [], "license": number.group(1) if number else None,
             "address": None, "last_number": 0, "scope": None, "reason": None, "findings": [], "withdrawn": 0, "clean": True,
             "problems": [] if stamp else ["no visit date"]}
        ]
    actions = []
    flat = re.sub(r"\s+", " ", head)
    if re.search(r"issues\s+you\s+a\s+(?:FIRST|SECOND|THIRD|FOURTH)?\s*PROVISIONAL", flat, re.I):
        actions.append("provisional license")
    if re.search(r"hereby\s+REVOKES\s+your\s+(?:certificate|license)", flat, re.I) and not actions:
        actions.append("license revoked")
    if re.search(r"(?:REFUSES|DENIES|refus(?:al|es)\s+to\s+renew)", flat):
        actions.append("renewal refused")
    return {"visits": visits, "letter": actions, "problems": [] if visits else ["no summary found"]}
