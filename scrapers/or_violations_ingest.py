#!/usr/bin/env python3
"""Load Oregon portal violations into or_violations.

The portal does not link a violation to an inspection. This loader stores the
list row and, in detail mode, the Details page as published. It does not write
deficiencies or inspections.

Default is a dry run. A database write happens only with --write.
Live mode is GET-only and is never invoked by the tests.

Usage:
  python3 scrapers/or_violations_ingest.py --pages-dir DIR
  python3 scrapers/or_violations_ingest.py --pages-dir DIR --write
  python3 scrapers/or_violations_ingest.py --live --mode detail --write --archive-dir DIR
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Callable

import psycopg
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from scrapers._http_helpers import make_session, polite_sleep

REPO_ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://ltclicensing.oregon.gov"
UA = "StarlynnCare-Research/1.0 (blake@starlynncare.com)"
RETRY_WAIT_SEC = 10.0
MIN_SLEEP_SEC = 2.0

ARCHIVE_PATH_RE = re.compile(
    r"^(list|details)/[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*$"
)
SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
RULE_CODE_RE = re.compile(r"\d{3}-\d{3}-\d{4}(?:\([^)]*\))*")
MIN_PORTAL_DATE = date(1990, 1, 1)
# Immediate stop. 429 and 503 are the portal throttle statuses; 403 is the same.
IMMEDIATE_HTTP_STOP = (429, 403, 503)
# Live CHECK or_violations_raw_data_no_box_paths / or_regulatory_actions_raw_data_no_box_paths.
# pg_get_constraintdef uses !~* (case-insensitive). Inside that SQL literal, \\\\+
# is the regex \\+ : one or more literal backslashes, which is how jsonb::text
# renders a single backslash. Both loaders use this one pattern.
RAW_DATA_BOX_RE = re.compile(
    r"(^|[^A-Za-z0-9])(/|%2F)(workspace|users|root|home|tmp|cursor|etc|var|opt|mnt|srv|usr|private|volumes|proc|dev)([^A-Za-z0-9._-]|%2F|$)"
    r"|~"
    r"|[Ff][Ii][Ll][Ee]:/"
    r"|(^|[^A-Za-z0-9])[A-Za-z]:(\\+|%5[Cc])"
    r"|(^|[^A-Za-z0-9])[A-Za-z]:/(Users|Windows|Program|Documents)",
    re.IGNORECASE,
)

VIOLATION_RAW_KEYS = (
    "Date",
    "Provider ID",
    "Name",
    "Provider type",
    "Report number",
    "Allegation",
    "Type",
    "Level",
    "Result",
    "Rule(s) Violated",
    "Findings",
)

LIST_UPSERT_SQL = """
INSERT INTO or_violations (
    facility_id, provider_external_id, report_number, violation_date,
    violation_type, allegation, rule_codes, detail_status,
    list_source_url, source_url, raw_data, loaded_at
) VALUES (
    %(facility_id)s, %(provider_external_id)s, %(report_number)s, %(violation_date)s,
    %(violation_type)s, %(allegation)s, %(rule_codes)s, 'list_only',
    %(list_source_url)s, %(source_url)s, %(raw_data)s::jsonb, now()
)
ON CONFLICT (facility_id, report_number) DO UPDATE SET
    provider_external_id = EXCLUDED.provider_external_id,
    violation_date = EXCLUDED.violation_date,
    violation_type = EXCLUDED.violation_type,
    allegation = EXCLUDED.allegation,
    list_source_url = EXCLUDED.list_source_url,
    raw_data = EXCLUDED.raw_data,
    loaded_at = now()
WHERE or_violations.detail_status <> 'detail_loaded'
"""

DETAIL_UPDATE_SQL = """
UPDATE or_violations SET
    violation_date = %(violation_date)s,
    violation_type = %(violation_type)s,
    level = %(level)s,
    level_text = %(level_text)s,
    allegation = %(allegation)s,
    result = %(result)s,
    rules_violated = %(rules_violated)s,
    findings = %(findings)s,
    rule_codes = %(rule_codes)s,
    detail_status = 'detail_loaded',
    source_url = %(source_url)s,
    source_sha256 = %(source_sha256)s,
    source_bytes = %(source_bytes)s,
    source_archive_path = %(source_archive_path)s,
    raw_data = %(raw_data)s::jsonb,
    loaded_at = now()
WHERE facility_id = %(facility_id)s
  AND report_number = %(report_number)s
  AND detail_status = 'list_only'
"""

LIST_ONLY_SQL = """
SELECT facility_id::text, provider_external_id, report_number,
       violation_type, allegation
FROM or_violations
WHERE detail_status = 'list_only'
"""


class RunStopped(Exception):
    """The polite-fetch loop must not continue."""


@dataclass
class LiveState:
    started: bool = False
    consecutive_failures: int = 0
    logical_requests: int = 0


@dataclass
class RunSummary:
    loaded: int = 0
    skipped_provider: int = 0
    skipped_rows: list[str] = field(default_factory=list)
    parsed_per_page: list[tuple[str, int]] = field(default_factory=list)
    header_total: int | None = None
    rejected: int = 0
    blank_findings: int = 0
    dry_run: bool = True
    stopped: str | None = None
    messages: list[str] = field(default_factory=list)
    skip_reasons: dict[str, int] = field(default_factory=dict)

    def skip(self, reason: str, detail: str) -> None:
        """Count a row that was not written, by a short reason name."""
        self.skipped_rows.append(f"{reason} {detail}")
        self.skip_reasons[reason] = self.skip_reasons.get(reason, 0) + 1

    def print(self) -> None:
        parsed = sum(n for _, n in self.parsed_per_page)
        for label, count in self.parsed_per_page:
            print(f"  page {label}: parsed {count} rows")
        if self.header_total is not None:
            shortfall = self.header_total - parsed
            print(
                f"  parsed {parsed} vs header {self.header_total}; shortfall {shortfall}"
            )
        print(
            f"  loaded {self.loaded}, skipped_provider {self.skipped_provider}, "
            f"skipped_rows {len(self.skipped_rows)}, rejected {self.rejected}, "
            f"blank_findings {self.blank_findings}, dry_run {self.dry_run}"
        )
        for line in self.skipped_rows:
            print(f"    skip {line}")
        if self.skip_reasons:
            parts = ", ".join(
                f"{reason}={count}" for reason, count in sorted(self.skip_reasons.items())
            )
            print(f"  skip reasons: {parts}")
        for line in self.messages:
            print(f"    note {line}")


@dataclass
class ViolationListRow:
    violation_date: date | None
    raw_date: str | None
    provider_id: str | None
    name: str | None
    provider_type: str | None
    report_number: str | None
    allegation: str | None
    violation_type: str | None


@dataclass
class ViolationListPage:
    rows: list[ViolationListRow]
    header_total: int | None
    page_number: int | None
    page_count: int | None


@dataclass
class ViolationDetail:
    violation_date: date | None
    report_number: str | None
    violation_type: str | None
    level: int | None
    level_text: str | None
    allegation: str | None
    result: str | None
    rules_violated: str | None
    rule_codes: list[str]
    findings: str | None
    raw: dict[str, str]


@dataclass
class StoredViolation:
    facility_id: str
    provider_external_id: str
    report_number: str
    violation_type: str | None
    allegation: str | None


def load_env() -> None:
    for name in (".env.local", ".env"):
        path = REPO_ROOT / name
        if path.is_file():
            load_dotenv(path)
            return


def get_conn() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        raise RuntimeError("DATABASE_URL not set")
    return psycopg.connect(url)


def build_loader_session() -> requests.Session:
    """No urllib3 retries. A 429 or 503 must surface on the first response."""
    return make_session(retry_total=0, user_agent=UA)


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def _between_requests(seconds: float) -> None:
    polite_sleep(max(seconds, MIN_SLEEP_SEC), jitter=0.0)


def norm_text(value: str | None) -> str:
    """Decode HTML entities once and trim surrounding whitespace.

    Both sides of a comparison go through this helper, so a stored apostrophe
    and a portal entity compare equal.
    """
    if value is None:
        return ""
    text = html.unescape(str(value))
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()


def portal_texts_equal(left: str | None, right: str | None) -> bool:
    return norm_text(left) == norm_text(right)


def none_if_blank(value: str | None) -> str | None:
    text = norm_text(value)
    return text or None


def jsonb_text(payload: object) -> str:
    """JSON text in the shape Postgres checks with raw_data::text.

    Spaces after ',' and ':' match jsonb text. ensure_ascii=False keeps
    characters as themselves. A backslash in a value is doubled, which is
    what the live CHECK's \\\\+ alternative is written to see.
    """
    return json.dumps(payload, ensure_ascii=False, separators=(", ", ": "))


def raw_data_text_is_clean(text: str) -> bool:
    """True when text would pass the live raw_data box-path CHECK.

    The pattern is RAW_DATA_BOX_RE, the Python port of the !~* expression.
    A plain URL, "profile:", and "letter:/x" pass. "~" anywhere fails.
    "/dev", "/usr", "/opt", "/mnt", "/srv", "/proc", "/private", and
    "/volumes" fail, as do "file:/" and a drive path such as "C:\\Users".
    """
    return RAW_DATA_BOX_RE.search(text) is None


def raw_data_is_clean(payload: object) -> bool:
    return raw_data_text_is_clean(jsonb_text(payload))


def date_is_sane(value: date | None) -> bool:
    """None is allowed. A real date must be on or after 1990-01-01."""
    if value is None:
        return True
    return value >= MIN_PORTAL_DATE


def level_is_sane(level: int | None) -> bool:
    """None is allowed. A parsed level must be 0 through 5."""
    if level is None:
        return True
    return 0 <= level <= 5


def source_is_complete(sha: str, nbytes: int) -> bool:
    """detail_loaded requires a 64-hex sha256 and a positive byte count."""
    return re.fullmatch(r"[0-9a-f]{64}", sha) is not None and nbytes > 0


def safe_name(value: str, fallback_sha256: str) -> str:
    """A single path segment: letters, digits, dot, underscore, hyphen.

    Characters outside that set become underscores. Leading characters that
    are not a letter or digit are removed. Any ".." collapses to "_". An
    empty result uses the page sha256 hex.
    """
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", value or "")
    cleaned = re.sub(r"^[^A-Za-z0-9]+", "", cleaned)
    while ".." in cleaned:
        cleaned = cleaned.replace("..", "_")
    cleaned = re.sub(r"^[^A-Za-z0-9]+", "", cleaned)
    if not cleaned:
        cleaned = fallback_sha256
    return cleaned


def valid_archive_path(path: str) -> bool:
    if not path or ".." in path or "~" in path or "\\" in path:
        return False
    if path.startswith("/") or path.startswith("./") or path[:1].isspace():
        return False
    if re.match(r"^[A-Za-z]:", path):
        return False
    lowered = path.lower()
    if "file:" in lowered or "%2f" in lowered:
        return False
    return ARCHIVE_PATH_RE.match(path) is not None


def relative_archive_path(section: str, provider: str, label: str, sha256_hex: str) -> str:
    """details/<section>/<provider>/<name>.html relative to --archive-dir."""
    prov = safe_name(provider, sha256_hex)
    name = safe_name(label, sha256_hex)
    filename = f"{name}.html"
    while ".." in filename:
        filename = filename.replace("..", "_")
    if not SEGMENT_RE.match(filename):
        filename = f"{sha256_hex}.html"
    if not SEGMENT_RE.match(prov):
        prov = sha256_hex
    rel = f"details/{section}/{prov}/{filename}"
    if not valid_archive_path(rel):
        rel = f"details/{section}/{sha256_hex}/{sha256_hex}.html"
    return rel


def write_archive(archive_dir: Path, rel: str, content: bytes) -> None:
    if not valid_archive_path(rel):
        raise ValueError("unsafe archive path")
    root = archive_dir.resolve()
    dest = (root / rel).resolve()
    if dest != root and root not in dest.parents:
        raise ValueError("archive path escapes directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)


def _rollback_connection(conn: object) -> None:
    rollback = getattr(conn, "rollback", None)
    if not callable(rollback):
        return
    try:
        rollback()
    except Exception:
        return


def _unlink_archive(archive_dir: Path, path: Path) -> None:
    """Remove one archive file written for a row that did not commit."""
    root = archive_dir.resolve()
    try:
        target = path.resolve()
    except OSError:
        return
    if target != root and root not in target.parents:
        return
    if target.is_file():
        target.unlink()


def write_committed_row(
    conn: object,
    sql: str,
    params: dict[str, object],
    archive: tuple[Path, str, bytes] | None = None,
) -> None:
    """Write one row and commit it.

    The archive file is written only for this row. If the statement or the
    commit fails, that file is removed and earlier committed rows stay.
    """
    archive_dir: Path | None = None
    archived: Path | None = None
    committed = False
    try:
        if archive is not None:
            archive_dir, rel, content = archive
            write_archive(archive_dir, rel, content)
            archived = (archive_dir.resolve() / rel).resolve()
        with conn.cursor() as cur:  # type: ignore[attr-defined]
            cur.execute("SAVEPOINT sp_row")
            try:
                cur.execute(sql, params)
                cur.execute("RELEASE SAVEPOINT sp_row")
            except Exception:
                try:
                    cur.execute("ROLLBACK TO SAVEPOINT sp_row")
                except Exception:
                    _rollback_connection(conn)
                raise
        conn.commit()  # type: ignore[attr-defined]
        committed = True
    except Exception:
        _rollback_connection(conn)
        raise
    finally:
        if not committed and archived is not None and archive_dir is not None:
            _unlink_archive(archive_dir, archived)


def as_text(body: bytes | str) -> str:
    if isinstance(body, bytes):
        return body.decode("utf-8", "replace")
    return body


def digest(content: bytes) -> tuple[str, int]:
    return hashlib.sha256(content).hexdigest(), len(content)


def parse_mdy(raw: str | None) -> date | None:
    text = norm_text(raw)
    if not text:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def parse_records_found(text: str) -> int | None:
    match = re.search(r"([\d,]+)\s+records found", text, re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def parse_page_of(text: str) -> tuple[int | None, int | None]:
    match = re.search(r"Page\s+(\d+)\s+of\s+(\d+)", text, re.IGNORECASE)
    if not match:
        return None, None
    return int(match.group(1)), int(match.group(2))


def list_page_ok(status: int, body: bytes | str | None) -> bool:
    if status != 200 or body is None:
        return False
    text = as_text(body)
    if not text.strip():
        return False
    return "records found" in text and "<tbody" in text


def violation_details_ok(status: int, body: bytes | str | None) -> bool:
    if status != 200 or body is None:
        return False
    text = as_text(body)
    if not text.strip():
        return False
    return 'id="forAppModalBody"' in text and "<dt>Report number</dt>" in text


def incident_number(href: str | None) -> str | None:
    if not href:
        return None
    parsed = urllib.parse.urlparse(href)
    values = urllib.parse.parse_qs(parsed.query, keep_blank_values=True).get("incidentNumber") or []
    if not values:
        return None
    return none_if_blank(values[0])


def iter_table_rows(html_text: str) -> list[tuple[str | None, list[str | None]]]:
    soup = BeautifulSoup(html_text, "html.parser")
    rows: list[tuple[str | None, list[str | None]]] = []
    for tr in soup.select("tbody tr"):
        href = tr.get("data-href")
        cells: list[str | None] = []
        for td in tr.find_all("td"):
            classes = " ".join(td.get("class") or [])
            if "sr-only" in classes:
                continue
            cells.append(none_if_blank(td.get_text(" ", strip=True)))
        rows.append((href if isinstance(href, str) else None, cells))
    return rows


def findings_text(node: BeautifulSoup) -> str:
    for br in node.find_all("br"):
        br.replace_with("\n")
    text = node.get_text(separator="\n", strip=True)
    text = html.unescape(text)
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def rules_link_text(node: BeautifulSoup) -> str:
    parts: list[str] = []
    for anchor in node.find_all("a"):
        part = norm_text(anchor.get_text(" ", strip=True))
        if part:
            parts.append(part)
    if parts:
        return "; ".join(parts)
    return norm_text(node.get_text(" ", strip=True))


def definition_pairs(html_text: str) -> dict[str, str]:
    soup = BeautifulSoup(html_text, "html.parser")
    root = soup.find(id="forAppModalBody") or soup
    pairs: dict[str, str] = {}
    for dt in root.find_all("dt"):
        label = norm_text(dt.get_text(" ", strip=True))
        dd = dt.find_next("dd")
        if not label or dd is None:
            continue
        key = label.lower()
        if key.startswith("finding"):
            pairs[label] = findings_text(dd)
        elif key.startswith("rule"):
            pairs[label] = rules_link_text(dd)
        else:
            pairs[label] = norm_text(dd.get_text(" ", strip=True))
    return pairs


def rule_codes_in(text: str | None) -> list[str]:
    if not text:
        return []
    return RULE_CODE_RE.findall(text)


def parse_level(text: str | None) -> tuple[int | None, str | None]:
    if not text:
        return None, None
    match = re.match(r"^(\d+)\b", text)
    level = int(match.group(1)) if match else None
    return level, text


def allow_raw(pairs: dict[str, str], keys: tuple[str, ...]) -> dict[str, str]:
    raw: dict[str, str] = {}
    allowed = set(keys)
    for key, value in pairs.items():
        if key not in allowed:
            continue
        if value is None or value == "":
            continue
        raw[key] = value
    return raw


def parse_violation_list_page(body: bytes | str) -> ViolationListPage:
    text = as_text(body)
    rows: list[ViolationListRow] = []
    for href, cells in iter_table_rows(text):
        while len(cells) < 7:
            cells.append(None)
        raw_date, provider, name, provider_type, _cell, allegation, viol_type = cells[:7]
        rows.append(
            ViolationListRow(
                violation_date=parse_mdy(raw_date),
                raw_date=raw_date,
                provider_id=provider,
                name=name,
                provider_type=provider_type,
                report_number=incident_number(href),
                allegation=allegation,
                violation_type=viol_type,
            )
        )
    page_number, page_count = parse_page_of(text)
    return ViolationListPage(rows, parse_records_found(text), page_number, page_count)


def parse_violation_details(body: bytes | str) -> ViolationDetail:
    pairs = definition_pairs(as_text(body))
    level, level_text = parse_level(none_if_blank(pairs.get("Level")))
    rules = none_if_blank(pairs.get("Rule(s) Violated"))
    return ViolationDetail(
        violation_date=parse_mdy(pairs.get("Date")),
        report_number=none_if_blank(pairs.get("Report number")),
        violation_type=none_if_blank(pairs.get("Type")),
        level=level,
        level_text=level_text,
        allegation=none_if_blank(pairs.get("Allegation")),
        result=none_if_blank(pairs.get("Result")),
        rules_violated=rules,
        rule_codes=rule_codes_in(rules),
        findings=none_if_blank(pairs.get("Findings")),
        raw=allow_raw(pairs, VIOLATION_RAW_KEYS),
    )


def both_differ(left: str | None, right: str | None) -> bool:
    """True when both sides have text and they are not the same after decoding."""
    if not norm_text(left) or not norm_text(right):
        return False
    return not portal_texts_equal(left, right)


def _get_once(session: requests.Session, url: str) -> tuple[int | None, bytes | None, BaseException | None]:
    try:
        response = session.get(url, timeout=60)
    except (requests.ConnectionError, requests.Timeout) as exc:
        return None, None, exc
    content = response.content if isinstance(response.content, bytes) else b""
    return response.status_code, content, None


def fetch_portal(
    session: requests.Session,
    url: str,
    state: LiveState,
    *,
    sleep_s: float = MIN_SLEEP_SEC,
) -> tuple[int, bytes]:
    """GET one URL. Connection errors wait 10s and retry once. HTTP statuses do not retry.

    The first HTTP 429, 403, or 503 raises RunStopped and does not issue another request.
    """
    if state.started:
        _between_requests(sleep_s)
    state.started = True
    state.logical_requests += 1
    status, body, err = _get_once(session, url)
    if err is not None:
        _sleep(RETRY_WAIT_SEC)
        status, body, err = _get_once(session, url)
        if err is not None:
            return 0, b""
    if status in IMMEDIATE_HTTP_STOP:
        raise RunStopped(f"HTTP {status}")
    return int(status or 0), body or b""


def read_accepted(
    session: requests.Session,
    url: str,
    state: LiveState,
    accept: Callable[[bytes], bool],
    *,
    sleep_s: float = MIN_SLEEP_SEC,
) -> bytes | None:
    status, body = fetch_portal(session, url, state, sleep_s=sleep_s)
    if status == 200 and body and accept(body):
        state.consecutive_failures = 0
        return body
    state.consecutive_failures += 1
    if state.consecutive_failures >= 3:
        raise RunStopped("three consecutive failures")
    return None


def load_facilities(conn: object) -> dict[str, str]:
    sql = (
        "SELECT external_id, id::text FROM facilities "
        "WHERE state_code = 'OR' AND external_id IS NOT NULL"
    )
    with conn.cursor() as cur:  # type: ignore[attr-defined]
        cur.execute(sql)
        rows = cur.fetchall()
    # Exact string match. No padding and no case folding.
    return {str(external_id): str(facility_id) for external_id, facility_id in rows}


def list_page_url(kind: str, page_number: int) -> str:
    return f"{ORIGIN}/{kind}?PageSize=100&PageNumber={page_number}"


def detail_url(kind: str, number: str) -> str:
    query = urllib.parse.urlencode({"incidentNumber": number}, quote_via=urllib.parse.quote)
    return f"{ORIGIN}/{kind}/Details?{query}"


def read_pages_dir(directory: Path) -> list[tuple[str, bytes]]:
    files = sorted(
        path for path in directory.iterdir() if path.suffix.lower() in {".html", ".htm"}
    )
    return [(path.name, path.read_bytes()) for path in files]


def fetch_list_pages(
    session: requests.Session,
    kind: str,
    state: LiveState,
    *,
    sleep_s: float,
    limit: int | None,
) -> tuple[list[tuple[str, bytes]], str | None]:
    pages: list[tuple[str, bytes]] = []
    stopped: str | None = None
    page_number = 1
    while page_number <= 10000:
        if limit is not None and state.logical_requests >= limit:
            break
        url = list_page_url(kind, page_number)
        try:
            body = read_accepted(
                session,
                url,
                state,
                lambda content: list_page_ok(200, content),
                sleep_s=sleep_s,
            )
        except RunStopped as exc:
            stopped = str(exc)
            break
        if body is None:
            page_number += 1
            continue
        pages.append((url, body))
        text = as_text(body)
        current, total = parse_page_of(text)
        parsed = parse_violation_list_page(body) if kind == "Violations" else None
        if current is not None and total is not None and current >= total:
            break
        if parsed is not None and not parsed.rows:
            break
        if kind != "Violations" and "<tbody" in text and "clickable-row" not in text and not iter_table_rows(text):
            break
        if kind != "Violations" and not iter_table_rows(text):
            break
        page_number += 1
    return pages, stopped


def _note_reject(summary: RunSummary, message: str) -> None:
    summary.rejected += 1
    summary.messages.append(message)


def ingest_violation_list(
    conn: object,
    pages: list[tuple[str, bytes]],
    *,
    write: bool,
    providers: list[str] | None = None,
    limit: int | None = None,
) -> RunSummary:
    summary = RunSummary(dry_run=not write)
    facilities = load_facilities(conn)
    provider_filter = set(providers) if providers else None
    seen = 0
    for label, content in pages:
        if not list_page_ok(200, content):
            _note_reject(summary, f"list page rejected {label}")
            continue
        page = parse_violation_list_page(content)
        summary.parsed_per_page.append((label, len(page.rows)))
        if page.header_total is not None:
            summary.header_total = page.header_total
        page_number = page.page_number or 1
        source = list_page_url("Violations", page_number)
        for row in page.rows:
            if limit is not None and seen >= limit:
                break
            seen += 1
            if provider_filter is not None and row.provider_id not in provider_filter:
                continue
            if not row.report_number:
                summary.skipped_rows.append(f"blank report number provider={row.provider_id}")
                continue
            if row.violation_date is None:
                summary.skipped_rows.append(
                    f"unparseable date report={row.report_number} raw={row.raw_date}"
                )
                continue
            if not date_is_sane(row.violation_date):
                summary.skip("date_before_1990", f"report={row.report_number}")
                continue
            if not row.provider_id or row.provider_id not in facilities:
                summary.skipped_provider += 1
                continue
            if not row.violation_type:
                summary.skipped_rows.append(f"blank type report={row.report_number}")
                continue
            raw = allow_raw(
                {
                    "Date": row.raw_date or "",
                    "Provider ID": row.provider_id,
                    "Name": row.name or "",
                    "Provider type": row.provider_type or "",
                    "Report number": row.report_number,
                    "Allegation": row.allegation or "",
                    "Type": row.violation_type,
                },
                VIOLATION_RAW_KEYS,
            )
            if not raw_data_is_clean(raw):
                summary.skip("raw_data_rejected", f"report={row.report_number}")
                continue
            params = {
                "facility_id": facilities[row.provider_id],
                "provider_external_id": row.provider_id,
                "report_number": row.report_number,
                "violation_date": row.violation_date,
                "violation_type": row.violation_type,
                "allegation": row.allegation,
                "rule_codes": [],
                "list_source_url": source,
                "source_url": source,
                "raw_data": json.dumps(raw, ensure_ascii=False),
            }
            if not write:
                summary.loaded += 1
                continue
            try:
                write_committed_row(conn, LIST_UPSERT_SQL, params)
            except Exception as exc:
                summary.skip(
                    "database_error",
                    f"report={row.report_number} {type(exc).__name__}",
                )
                continue
            summary.loaded += 1
        if limit is not None and seen >= limit:
            break
    summary.print()
    return summary


def select_violation_list_only(conn: object) -> list[StoredViolation]:
    with conn.cursor() as cur:  # type: ignore[attr-defined]
        cur.execute(LIST_ONLY_SQL)
        rows = cur.fetchall()
    return [
        StoredViolation(
            facility_id=str(facility_id),
            provider_external_id=str(provider),
            report_number=str(report),
            violation_type=viol_type,
            allegation=allegation,
        )
        for facility_id, provider, report, viol_type, allegation in rows
    ]


def ingest_violation_details(
    conn: object,
    fetch: Callable[[str], tuple[int, bytes]],
    *,
    write: bool,
    archive_dir: Path | None,
    providers: list[str] | None = None,
    limit: int | None = None,
    rows: list[StoredViolation] | None = None,
) -> RunSummary:
    summary = RunSummary(dry_run=not write)
    stored = rows if rows is not None else select_violation_list_only(conn)
    provider_filter = set(providers) if providers else None
    issued = 0
    failures = 0
    try:
        for row in stored:
            if limit is not None and issued >= limit:
                break
            if provider_filter is not None and row.provider_external_id not in provider_filter:
                continue
            issued += 1
            url = detail_url("Violations", row.report_number)
            status, body = fetch(url)
            if not violation_details_ok(status, body):
                failures += 1
                _note_reject(summary, f"details rejected {row.report_number}")
                if failures >= 3:
                    raise RunStopped("three consecutive failures")
                continue
            failures = 0
            detail = parse_violation_details(body)
            if not portal_texts_equal(detail.report_number, row.report_number):
                _note_reject(summary, f"report number mismatch {row.report_number}")
                continue
            if both_differ(row.allegation, detail.allegation):
                _note_reject(summary, f"allegation mismatch {row.report_number}")
                continue
            if both_differ(row.violation_type, detail.violation_type):
                _note_reject(summary, f"type mismatch {row.report_number}")
                continue
            if detail.violation_date is None or not detail.violation_type:
                _note_reject(summary, f"details missing date or type {row.report_number}")
                continue
            if not date_is_sane(detail.violation_date):
                summary.skip("date_before_1990", f"report={row.report_number}")
                continue
            if not level_is_sane(detail.level):
                summary.skip(
                    "level_out_of_range",
                    f"report={row.report_number} level={detail.level}",
                )
                continue
            sha, nbytes = digest(body)
            rel = relative_archive_path(
                "violations", row.provider_external_id, row.report_number, sha
            )
            if not valid_archive_path(rel):
                _note_reject(summary, f"archive path rejected {row.report_number}")
                continue
            if not raw_data_is_clean(detail.raw):
                summary.skip("raw_data_rejected", f"report={row.report_number}")
                continue
            if not source_is_complete(sha, nbytes):
                summary.skip("source_incomplete", f"report={row.report_number}")
                continue
            if detail.findings is None:
                summary.blank_findings += 1
                summary.messages.append(
                    f"{row.report_number}: findings blank; stored as detail_loaded"
                )
            params = {
                "facility_id": row.facility_id,
                "report_number": row.report_number,
                "violation_date": detail.violation_date,
                "violation_type": detail.violation_type,
                "level": detail.level,
                "level_text": detail.level_text,
                "allegation": detail.allegation,
                "result": detail.result,
                "rules_violated": detail.rules_violated,
                "findings": detail.findings,
                "rule_codes": detail.rule_codes,
                "source_url": url,
                "source_sha256": sha,
                "source_bytes": nbytes,
                "source_archive_path": rel,
                "raw_data": jsonb_text(detail.raw),
            }
            if not write:
                summary.loaded += 1
                continue
            if archive_dir is None:
                raise RuntimeError("detail --write requires --archive-dir")
            try:
                write_committed_row(
                    conn,
                    DETAIL_UPDATE_SQL,
                    params,
                    archive=(archive_dir, rel, body),
                )
            except Exception as exc:
                summary.skip(
                    "database_error",
                    f"report={row.report_number} {type(exc).__name__}",
                )
                continue
            summary.loaded += 1
    except RunStopped as exc:
        summary.stopped = f"{exc}; done {summary.loaded}"
        summary.print()
        raise RunStopped(summary.stopped) from exc
    summary.print()
    return summary


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load Oregon portal violations into or_violations.")
    parser.add_argument("--pages-dir", help="Directory of saved list pages. No network.")
    parser.add_argument("--live", action="store_true", help="GET portal pages. Read-only HTTP.")
    parser.add_argument("--mode", choices=("list", "detail"), default="list")
    parser.add_argument("--provider", action="append", default=[], help="Provider id. Repeatable.")
    parser.add_argument("--limit", type=int, default=None, help="Max rows or requests, not characters.")
    parser.add_argument("--sleep", type=float, default=MIN_SLEEP_SEC)
    parser.add_argument("--archive-dir", help="Directory for raw Details pages.")
    parser.add_argument("--write", action="store_true", help="Write to the database. Default is dry run.")
    parser.add_argument("--dry-run", action="store_true", help="Parse only. This is the default.")
    return parser.parse_args(argv)


def guard_cli(args: argparse.Namespace) -> bool:
    """Return True when this invocation should write. Exit 2 when the flags conflict."""
    if args.write and args.dry_run:
        print("ERROR: pass only one of --dry-run or --write", file=sys.stderr)
        raise SystemExit(2)
    return bool(args.write)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    write = guard_cli(args)
    if args.live and args.pages_dir:
        print("ERROR: pass only one of --live or --pages-dir", file=sys.stderr)
        raise SystemExit(2)
    if args.mode == "list" and not args.live and not args.pages_dir:
        print("ERROR: list mode needs --pages-dir or --live", file=sys.stderr)
        raise SystemExit(2)
    if args.mode == "detail" and not args.live:
        print("ERROR: detail mode requires --live", file=sys.stderr)
        raise SystemExit(2)
    if write and args.mode == "detail" and not args.archive_dir:
        print("ERROR: detail --write requires --archive-dir", file=sys.stderr)
        raise SystemExit(2)
    load_env()
    providers = list(args.provider) or None
    archive = Path(args.archive_dir) if args.archive_dir else None
    if args.mode == "list" and args.pages_dir:
        pages = read_pages_dir(Path(args.pages_dir))
        conn = get_conn()
        try:
            ingest_violation_list(conn, pages, write=write, providers=providers, limit=args.limit)
        finally:
            conn.close()
        return
    session = build_loader_session()
    state = LiveState()
    if args.mode == "list":
        pages, stopped = fetch_list_pages(
            session, "Violations", state, sleep_s=args.sleep, limit=args.limit
        )
        if stopped and not pages:
            print(f"stopped: {stopped}", file=sys.stderr)
            raise SystemExit(1)
        conn = get_conn()
        try:
            summary = ingest_violation_list(
                conn, pages, write=write, providers=providers, limit=args.limit
            )
        finally:
            conn.close()
        if stopped:
            print(f"stopped: {stopped}", file=sys.stderr)
            summary.stopped = stopped
            raise SystemExit(1)
        return
    conn = get_conn()
    try:
        def fetch(url: str) -> tuple[int, bytes]:
            return fetch_portal(session, url, state, sleep_s=args.sleep)

        try:
            ingest_violation_details(
                conn,
                fetch,
                write=write,
                archive_dir=archive,
                providers=providers,
                limit=args.limit,
            )
        except RunStopped as exc:
            print(f"stopped: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
    finally:
        conn.close()


if __name__ == "__main__":
    main()
