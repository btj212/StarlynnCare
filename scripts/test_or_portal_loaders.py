#!/usr/bin/env python3
"""Offline tests for the Oregon portal loaders and the narrative cap fix.

No sockets and no database. Fixtures plus an in-memory cursor and a fake HTTP
session. Each numbered test is the case from the loader brief.
"""

from __future__ import annotations

import ast
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scrapers import or_inspection_narratives as narratives  # noqa: E402
from scrapers import or_pdf_backfill  # noqa: E402
from scrapers import or_regulatory_actions_ingest as retired_actions  # noqa: E402
from scrapers import or_regulatory_actions_load as actions  # noqa: E402
from scrapers import or_violations_ingest as violations  # noqa: E402
from scrapers._http_helpers import DEFAULT_UA  # noqa: E402

FIX = ROOT / "scripts" / "fixtures" / "or_portal"
FACILITY = "fac-50M300"
SHA = "ab" * 32

SLICE_RE = re.compile(r"\[:\d{3,5}\]")
# Pre-existing slice on an exception string written to or_pdf_inventory.backfill_error.
# It is not report or finding text. This change does not touch that line.
ALLOWED_SLICES = {
    "scrapers/or_pdf_backfill.py": ["(str(exc)[:500], inv_id)"],
}


def _read(name: str) -> bytes:
    return (FIX / name).read_bytes()


class _Cursor:
    def __init__(self, db: "PortalDB") -> None:
        self.db = db
        self._rows: list[tuple[Any, ...]] = []

    def __enter__(self) -> "_Cursor":
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def execute(self, sql: str, params: Any = None) -> None:
        norm = " ".join(sql.split())
        low = norm.lower()
        self.db.statements.append((norm, params))
        if low.startswith("delete") or "truncate" in low:
            raise AssertionError(norm)
        if "from facilities" in low and low.startswith("select"):
            self._rows = list(self.db.facilities.items())
            return
        if "from or_violations" in low and low.startswith("select"):
            self._rows = [
                (
                    row["facility_id"],
                    row["provider_external_id"],
                    row["report_number"],
                    row.get("violation_type"),
                    row.get("allegation"),
                )
                for row in self.db.violations.values()
                if row.get("detail_status") == "list_only"
            ]
            return
        if "from or_regulatory_actions" in low and low.startswith("select"):
            self._rows = [
                (
                    row["facility_id"],
                    row["provider_external_id"],
                    row["reference_number"],
                    row.get("sanction_number"),
                    row.get("allegation"),
                    row.get("action_type"),
                )
                for row in self.db.actions.values()
                if row.get("detail_status") == "list_only"
            ]
            return
        if low.startswith("insert into or_violations"):
            self._upsert_violation(params)
            self._rows = []
            return
        if low.startswith("update or_violations"):
            self._update_violation(params)
            self._rows = []
            return
        if low.startswith("insert into or_regulatory_actions"):
            self._upsert_action(params)
            self._rows = []
            return
        if low.startswith("update or_regulatory_actions"):
            self._update_action(params)
            self._rows = []
            return
        self._rows = []

    def _upsert_violation(self, params: dict[str, Any]) -> None:
        key = (params["facility_id"], params["report_number"])
        existing = self.db.violations.get(key)
        if existing and existing.get("detail_status") == "detail_loaded":
            return
        row = {
            "facility_id": params["facility_id"],
            "provider_external_id": params["provider_external_id"],
            "report_number": params["report_number"],
            "violation_date": params["violation_date"],
            "violation_type": params["violation_type"],
            "allegation": params["allegation"],
            "list_source_url": params["list_source_url"],
            "source_url": None if existing else params["source_url"],
            "detail_status": "list_only",
            "findings": None,
            "raw_data": params["raw_data"],
        }
        if existing:
            row["detail_status"] = existing.get("detail_status", "list_only")
            row["findings"] = existing.get("findings")
            row["source_url"] = existing.get("source_url")
        self.db.violations[key] = row
        self.db.last_params = params

    def _update_violation(self, params: dict[str, Any]) -> None:
        key = (params["facility_id"], params["report_number"])
        row = self.db.violations.get(key)
        if row is None or row.get("detail_status") != "list_only":
            return
        row.update(params)
        row["detail_status"] = "detail_loaded"
        self.db.last_params = params

    def _upsert_action(self, params: dict[str, Any]) -> None:
        key = (params["facility_id"], params["reference_number"])
        existing = self.db.actions.get(key)
        if existing and existing.get("detail_status") == "detail_loaded":
            return
        row = {
            "facility_id": params["facility_id"],
            "provider_external_id": params["provider_external_id"],
            "reference_number": params["reference_number"],
            "sanction_number": params["sanction_number"],
            "action_type": params["action_type"],
            "allegation": params["allegation"],
            "effective_date": params["effective_date"],
            "end_date": params["end_date"],
            "detail_status": "list_only",
            "raw_data": params["raw_data"],
        }
        self.db.actions[key] = row
        self.db.last_params = params

    def _update_action(self, params: dict[str, Any]) -> None:
        key = (params["facility_id"], params["reference_number"])
        row = self.db.actions.get(key)
        if row is None or row.get("detail_status") != "list_only":
            return
        row.update(params)
        row["detail_status"] = "detail_loaded"
        self.db.last_params = params

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._rows)


class PortalDB:
    def __init__(self, facilities: dict[str, str] | None = None) -> None:
        self.facilities = facilities if facilities is not None else {"50M300": FACILITY}
        self.violations: dict[tuple[str, str], dict[str, Any]] = {}
        self.actions: dict[tuple[str, str], dict[str, Any]] = {}
        self.statements: list[tuple[str, Any]] = []
        self.commits = 0
        self.last_params: dict[str, Any] | None = None

    def cursor(self) -> _Cursor:
        return _Cursor(self)

    def commit(self) -> None:
        self.commits += 1

    def close(self) -> None:
        return None


def _writes(db: PortalDB) -> list[tuple[str, Any]]:
    return [
        item
        for item in db.statements
        if item[0].lower().startswith(("insert", "update", "delete"))
    ]


def _set_clause(sql: str) -> str:
    match = re.search(r"\bSET\b(.*)\bWHERE\b", sql, re.IGNORECASE | re.DOTALL)
    if not match:
        raise AssertionError(f"no SET clause in {sql}")
    return match.group(1)


def _assert_no_protected_sets(test: unittest.TestCase, sql: str) -> None:
    clause = _set_clause(sql)
    for column in (
        "findings",
        "rules_violated",
        "level_text",
        "result",
        "detail_status",
    ):
        test.assertNotRegex(clause, rf"\b{column}\b")
    test.assertNotRegex(clause, r"(?<![A-Za-z_])level\b")
    test.assertIsNone(re.search(r"(?<![A-Za-z_])source_", clause))


def _list_page(rows: list[str], header: int | None = None) -> bytes:
    total = header if header is not None else len(rows)
    body = "\n".join(rows)
    html = (
        f'<span class="inline-block text-muted mb-1">{total} records found</span>'
        f"<div>Page 1 of 1</div><table><tbody>{body}</tbody></table>"
    )
    return html.encode()


def _viol_row(
    provider: str,
    report: str,
    allegation: str,
    when: str = "11/20/2026",
    viol_type: str = "Licensing Violation",
) -> str:
    quoted = report.replace(" ", "%20")
    return (
        '<tr class="cursor-pointer clickable-row-modal " '
        f'data-href="/Violations/Details?incidentNumber={quoted}&amp;parentController=Violations">'
        f"<td>{when}</td><td>{provider}</td><td>Example</td><td>RCF</td>"
        f"<td>{report}</td><td>{allegation}</td><td>{viol_type}</td>"
        '<td class="sr-only"><button>Details</button></td></tr>'
    )


class _Resp:
    def __init__(self, status: int, body: bytes | str) -> None:
        self.status_code = status
        raw = body.encode() if isinstance(body, str) else body
        self.content = raw
        self.text = raw.decode()


class _SeqSession:
    def __init__(self, items: list[Any]) -> None:
        self.items = list(items)
        self.calls: list[str] = []

    def get(self, url: str, **_kwargs: Any) -> _Resp:
        self.calls.append(url)
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class NarrativeDB:
    def __init__(self) -> None:
        self.statements: list[tuple[str, Any]] = []
        self.defs: list[dict[str, Any]] = []
        self.inspections: list[tuple[Any, ...]] = []
        self.raw: dict[str, Any] = {}
        self.commits = 0

    def cursor(self) -> "NarrativeCursor":
        return NarrativeCursor(self)

    def commit(self) -> None:
        self.commits += 1

    def close(self) -> None:
        return None


class NarrativeCursor:
    def __init__(self, db: NarrativeDB) -> None:
        self.db = db
        self._rows: list[tuple[Any, ...]] = []

    def __enter__(self) -> "NarrativeCursor":
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def execute(self, sql: str, params: Any = None) -> None:
        norm = " ".join(sql.split())
        low = norm.lower()
        self.db.statements.append((norm, params))
        if low.startswith("savepoint") or low.startswith("release") or low.startswith("rollback"):
            self._rows = []
            return
        if "from deficiencies" in low and "code = %s" in low:
            inspection_id, code = params
            matched = [
                row
                for row in self.db.defs
                if row["inspection_id"] == inspection_id and row["code"] == code
            ]
            if "order by created_at" in low:
                matched.sort(key=lambda row: (str(row.get("created_at") or ""), str(row["id"])))
            self._rows = [
                (
                    row["id"],
                    row["description"],
                    row["inspector_narrative"],
                    row["plan_of_correction"],
                )
                for row in matched
            ]
            return
        if low.startswith("select") and "raw_data" in low and "from inspections" in low:
            self._rows = [(self.db.raw.get(params[0]),)]
            return
        if "narrative_summary" in low and "from inspections" in low:
            inspection_ids = [str(item) for item in (params[0] if params else [])]
            self._rows = []
            for inspection_id in inspection_ids:
                narrs = [
                    row.get("inspector_narrative")
                    for row in self.db.defs
                    if str(row.get("inspection_id")) == inspection_id
                ]
                self._rows.append((inspection_id, None, narrs))
            return
        if low.startswith("select") and "from inspections" in low:
            rows = list(self.db.inspections)
            if "any(%s)" in low or "any(%s)" in norm.lower():
                wanted = {str(item) for item in params[0]}
                rows = [row for row in rows if str(row[0]) in wanted]
            self._rows = rows
            return
        if low.startswith("insert") or low.startswith("update"):
            self._rows = []
            return
        raise AssertionError(norm)

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._rows)

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._rows[0] if self._rows else None


def _citation_html(code: str, description: str, narrative: str, poc: str) -> str:
    return (
        f'<div id="tag{code}" class="collapse">'
        f"<p>{description}</p><p>{narrative}</p><p>{poc}</p></div>"
    )


def _simple_citation() -> str:
    return _citation_html("C0231", "Rule text here", "Based on interview the finding stands.", "1. Correct the finding.")


def _def_row(**overrides: Any) -> dict[str, Any]:
    row = {
        "id": "row-1",
        "inspection_id": "insp-1",
        "code": "C0231",
        "description": "stored description",
        "inspector_narrative": "stored narrative",
        "plan_of_correction": "stored plan",
    }
    row.update(overrides)
    return row


def _citation(**overrides: Any) -> dict[str, Any]:
    row = {
        "code": "C0231",
        "description": "stored description",
        "inspector_narrative": "stored narrative",
        "plan_of_correction": "stored plan",
    }
    row.update(overrides)
    return row


class PortalLoaderTests(unittest.TestCase):
    def test_01_list_parse(self) -> None:
        page = violations.parse_violation_list_page(_read("violations_list_3.html"))
        self.assertEqual(len(page.rows), 3)
        first = page.rows[0]
        self.assertEqual(first.violation_date, date(2026, 11, 20))
        self.assertIsInstance(first.violation_date, date)
        self.assertEqual(first.provider_id, "50R350")
        self.assertEqual(first.report_number, "CALMS - 00136721")
        self.assertEqual(first.allegation, "Failed to maintain a safe physical environment")
        self.assertEqual(first.violation_type, "Licensing Violation")
        self.assertEqual(page.rows[2].violation_type, "Abuse: Neglect")
        self.assertEqual(page.rows[2].violation_date, date(2026, 1, 2))

    def test_02_unknown_provider_skipped(self) -> None:
        db = PortalDB()
        page = _list_page([_viol_row("NO-SUCH", "CALMS - 00000001", "An allegation")])
        summary = violations.ingest_violation_list(db, [("p.html", page)], write=True)
        self.assertGreaterEqual(summary.skipped_provider, 1)
        self.assertEqual(_writes(db), [])
        self.assertEqual(summary.loaded, 0)

    def test_03_provider_match_is_exact(self) -> None:
        db = PortalDB({"50M300": FACILITY})
        page = _list_page(
            [
                _viol_row("50M300", "CALMS - 00000011", "Matched"),
                _viol_row("050M300", "CALMS - 00000012", "Padded"),
                _viol_row("50m300", "CALMS - 00000013", "Lower"),
            ]
        )
        summary = violations.ingest_violation_list(db, [("p.html", page)], write=True)
        self.assertEqual(summary.loaded, 1)
        self.assertEqual(summary.skipped_provider, 2)
        inserts = [params for sql, params in _writes(db) if sql.lower().startswith("insert")]
        self.assertEqual(len(inserts), 1)
        self.assertEqual(inserts[0]["provider_external_id"], "50M300")
        self.assertEqual(inserts[0]["report_number"], "CALMS - 00000011")

    def test_04_upsert_key_and_no_deficiency_writes(self) -> None:
        db = PortalDB({"50R350": "fac-r", "50M300": FACILITY, "50A083": "fac-a"})
        summary = violations.ingest_violation_list(
            db, [("violations_list_3.html", _read("violations_list_3.html"))], write=True
        )
        self.assertEqual(summary.loaded, 3)
        inserts = [sql for sql, _params in _writes(db)]
        self.assertTrue(inserts)
        for sql in inserts:
            self.assertIn("ON CONFLICT (facility_id, report_number)", sql)
        for sql, _params in db.statements:
            self.assertNotIn("deficiencies", sql.lower())
            self.assertNotIn("inspections", sql.lower())
            self.assertNotIn("delete", sql.lower())

    def test_05_list_mode_does_not_downgrade_detail(self) -> None:
        db = PortalDB()
        db.violations[(FACILITY, "CALMS - 00000011")] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": "CALMS - 00000011",
            "violation_type": "Licensing Violation",
            "allegation": "Already loaded",
            "detail_status": "detail_loaded",
            "findings": "keep this finding",
            "level": 2,
        }
        page = _list_page([_viol_row("50M300", "CALMS - 00000011", "List allegation")])
        violations.ingest_violation_list(db, [("p.html", page)], write=True)
        updates = [sql for sql, _params in _writes(db)]
        self.assertTrue(updates)
        _assert_no_protected_sets(self, updates[0])
        self.assertEqual(db.violations[(FACILITY, "CALMS - 00000011")]["findings"], "keep this finding")

    def test_06_detail_level_and_rule_codes(self) -> None:
        detail = violations.parse_violation_details(_read("violations_detail.html"))
        self.assertEqual(detail.level, 2)
        self.assertEqual(detail.level_text, "2 - Minor harm or potential for moderate harm")
        self.assertEqual(detail.rule_codes, ["411-054-0105(1)(a)"])
        self.assertEqual(detail.report_number, "CALMS - 00112065")

    def test_07_long_text_is_stored_whole(self) -> None:
        findings = "F" * 30000
        allegation = "A" * 5000
        report = "CALMS - 00112065"
        html = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Date</dt><dd>5/21/2026</dd>"
            f"<dt>Report number</dt><dd>{report}</dd>"
            "<dt>Type</dt><dd>Licensing Violation</dd>"
            "<dt>Level</dt><dd>2 - Minor harm or potential for moderate harm</dd>"
            f"<dt>Allegation</dt><dd>{allegation}</dd>"
            "<dt>Result</dt><dd>Substantiated</dd>"
            f"<dt>Findings</dt><dd>{findings}</dd>"
            "</dl></div>"
        ).encode()
        parsed = violations.parse_violation_details(html)
        self.assertEqual(len(parsed.findings or ""), 30000)
        self.assertEqual(parsed.findings, findings)
        self.assertEqual(parsed.allegation, allegation)
        self.assertEqual(len(parsed.allegation or ""), 5000)
        db = PortalDB()
        db.violations[(FACILITY, report)] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": report,
            "violation_type": "Licensing Violation",
            "allegation": allegation,
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            violations.ingest_violation_details(
                db, lambda _url: (200, html), write=True, archive_dir=Path(tmp)
            )
        params = db.last_params
        self.assertIsNotNone(params)
        assert params is not None
        self.assertEqual(params["findings"], findings)
        self.assertEqual(len(params["findings"]), 30000)
        self.assertEqual(params["allegation"], allegation)

    def test_08_error_page_rejected(self) -> None:
        report = "CALMS - 00112065"
        db = PortalDB()
        db.violations[(FACILITY, report)] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": report,
            "violation_type": "Licensing Violation",
            "allegation": "Something",
            "detail_status": "list_only",
        }
        bodies = [b"Service Unavailable", b'<html><body id="not-the-modal">200 without the marker</body></html>']
        for body in bodies:
            db.statements.clear()
            with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                summary = violations.ingest_violation_details(
                    db, lambda _url, body=body: (200, body), write=True, archive_dir=Path(tmp)
                )
                self.assertEqual(list(Path(tmp).rglob("*.html")), [])
            self.assertGreaterEqual(summary.rejected, 1)
            self.assertEqual(_writes(db), [])
            self.assertEqual(summary.loaded, 0)

    def test_09_report_number_mismatch_rejected(self) -> None:
        body = _read("violations_detail.html")
        db = PortalDB()
        db.violations[(FACILITY, "CALMS - 00999999")] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": "CALMS - 00999999",
            "violation_type": "Licensing Violation",
            "allegation": "Failed to make facility or resident records accessible",
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            summary = violations.ingest_violation_details(
                db, lambda _url: (200, body), write=True, archive_dir=Path(tmp)
            )
            self.assertEqual(list(Path(tmp).rglob("*.html")), [])
        self.assertEqual(summary.loaded, 0)
        self.assertGreaterEqual(summary.rejected, 1)
        self.assertEqual(_writes(db), [])

    def test_10_blank_findings_still_detail_loaded(self) -> None:
        body = _read("violations_detail_blank_findings.html")
        report = "CALMS - 00112065"
        db = PortalDB()
        db.violations[(FACILITY, report)] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": report,
            "violation_type": "Licensing Violation",
            "allegation": None,
            "detail_status": "list_only",
        }
        calls: list[str] = []

        def fetch(url: str) -> tuple[int, bytes]:
            calls.append(url)
            return 200, body

        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            archive = Path(tmp)
            summary = violations.ingest_violation_details(
                db, fetch, write=True, archive_dir=archive
            )
            params = db.last_params
            self.assertIsNotNone(params)
            assert params is not None
            self.assertIsNone(params["findings"])
            self.assertEqual(params["source_sha256"], hashlib.sha256(body).hexdigest())
            self.assertEqual(params["source_bytes"], len(body))
            self.assertRegex(params["source_sha256"], r"^[0-9a-f]{64}$")
            rel = params["source_archive_path"]
            self.assertTrue((archive / rel).is_file())
            raw = json.loads(params["raw_data"])
            self.assertNotIn("findings blank", json.dumps(raw).lower())
            self.assertNotIn("loader", json.dumps(raw).lower())
            self.assertEqual(db.violations[(FACILITY, report)]["detail_status"], "detail_loaded")
            second = violations.ingest_violation_details(
                db, fetch, write=True, archive_dir=archive
            )
        self.assertEqual(summary.loaded, 1)
        self.assertEqual(second.loaded, 0)
        self.assertEqual(len(calls), 1)

    def test_11_sha_bytes_and_archive_match_response(self) -> None:
        body = _read("violations_detail.html")
        report = "CALMS - 00112065"
        db = PortalDB()
        db.violations[(FACILITY, report)] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": report,
            "violation_type": "Licensing Violation",
            "allegation": "Failed to make facility or resident records accessible",
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            violations.ingest_violation_details(
                db, lambda _url: (200, body), write=True, archive_dir=Path(tmp)
            )
            params = db.last_params
            assert params is not None
            self.assertEqual(params["source_sha256"], hashlib.sha256(body).hexdigest())
            self.assertEqual(params["source_bytes"], len(body))
            archived = (Path(tmp) / params["source_archive_path"]).read_bytes()
            self.assertEqual(archived, body)

    def test_12_dry_run_is_the_default(self) -> None:
        db = PortalDB({"50R350": "fac-r", "50M300": FACILITY, "50A083": "fac-a"})
        pages = [("violations_list_3.html", _read("violations_list_3.html"))]
        dry = violations.ingest_violation_list(db, pages, write=False)
        self.assertTrue(dry.dry_run)
        self.assertEqual(_writes(db), [])
        self.assertEqual(db.commits, 0)
        written = violations.ingest_violation_list(db, pages, write=True)
        self.assertFalse(written.dry_run)
        self.assertTrue(_writes(db))
        self.assertGreaterEqual(db.commits, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "page.html"
            path.write_bytes(pages[0][1])
            fresh = PortalDB({"50R350": "fac-r", "50M300": FACILITY, "50A083": "fac-a"})
            with patch("scrapers.or_violations_ingest.get_conn", return_value=fresh):
                violations.main(["--pages-dir", tmp])
            self.assertEqual(_writes(fresh), [])
            self.assertEqual(fresh.commits, 0)
            with patch("scrapers.or_violations_ingest.get_conn", return_value=fresh):
                with self.assertRaises(SystemExit) as ctx:
                    violations.main(["--pages-dir", tmp, "--write", "--dry-run"])
            self.assertEqual(ctx.exception.code, 2)

    def test_13_short_page_is_not_an_error(self) -> None:
        rows = [
            _viol_row("50M300", f"CALMS - {index:08d}", "An allegation", when="1/2/2026")
            for index in range(1, 100)
        ]
        page = _list_page(rows, header=100)
        self.assertEqual(page.count(b"<tr"), 99)
        db = PortalDB()
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            summary = violations.ingest_violation_list(db, [("short.html", page)], write=False)
        text = buffer.getvalue()
        self.assertEqual(summary.parsed_per_page, [("short.html", 99)])
        self.assertEqual(summary.header_total, 100)
        self.assertIn("parsed 99", text)
        self.assertIn("header 100", text)

    def test_14_action_blanks_are_none(self) -> None:
        page = actions.parse_action_list_page(_read("actions_list.html"))
        blank = page.rows[0]
        self.assertIsNone(blank.allegation)
        self.assertIsNone(blank.action_type)
        self.assertIsNone(blank.end_date)
        self.assertNotEqual(blank.allegation, "")
        self.assertNotEqual(blank.action_type, "")
        self.assertNotEqual(blank.end_date, "")
        db = PortalDB({"50M300": FACILITY, "5951940044": "fac-afh"})
        actions.ingest_action_list(db, [("actions_list.html", _read("actions_list.html"))], write=True)
        params = next(
            params
            for sql, params in _writes(db)
            if params and params.get("reference_number") == "CALMS - 00066217"
        )
        self.assertIsNone(params["allegation"])
        self.assertIsNone(params["action_type"])
        self.assertIsNone(params["end_date"])

    def test_15_reference_number_from_href(self) -> None:
        page = actions.parse_action_list_page(_read("actions_list.html"))
        numbers = [row.reference_number for row in page.rows]
        self.assertIn("CALMS - 00066217", numbers)
        self.assertIn("OR0003839801", numbers)
        self.assertIn("CO18078", numbers)

    def test_16_same_sanction_is_two_keys(self) -> None:
        db = PortalDB({"50M300": FACILITY, "5951940044": "fac-afh"})
        actions.ingest_action_list(db, [("actions_list.html", _read("actions_list.html"))], write=True)
        pair = [
            params
            for _sql, params in _writes(db)
            if params and params.get("sanction_number") == "RCFCD26-00707"
        ]
        self.assertEqual(len(pair), 2)
        refs = {params["reference_number"] for params in pair}
        self.assertEqual(refs, {"CALMS - 00120074", "CALMS - 00120075"})
        self.assertEqual(
            {params["allegation"] for params in pair},
            {"Failed to staff as indicated by ABST"},
        )
        for sql, _params in _writes(db):
            match = re.search(r"ON CONFLICT \(([^)]+)\)", sql)
            self.assertIsNotNone(match)
            assert match is not None
            self.assertEqual(match.group(1).replace(" ", ""), "facility_id,reference_number")
            self.assertNotIn("sanction_number", match.group(1))

    def test_17_two_details_keep_different_rules(self) -> None:
        def page(reference: str, rule: str, description: str) -> bytes:
            html = (
                '<div id="forAppModalBody"><dl>'
                "<dt>Effective date</dt><dd>6/1/2026</dd>"
                "<dt>End date</dt><dd>7/1/2026</dd>"
                f"<dt>Reference number</dt><dd>{reference}</dd>"
                "<dt>Allegation</dt><dd>Failed to staff as indicated by ABST</dd>"
                f"<dt>Description</dt><dd>{description}</dd>"
                f"<dt>Rule(s) Violated</dt><dd><a>{rule}</a></dd>"
                "<dt>Findings</dt><dd>A finding.</dd>"
                "<dt>Sanction</dt><dd>RCFCD26-00707</dd>"
                "</dl></div>"
            )
            return html.encode()

        first = page("CALMS - 00120074", "411-054-0070(1)", "Description for rule 0070.")
        second = page("CALMS - 00120075", "411-054-0037(5)", "Description for rule 0037, stored whole.")
        db = PortalDB()
        for reference in ("CALMS - 00120074", "CALMS - 00120075"):
            db.actions[(FACILITY, reference)] = {
                "facility_id": FACILITY,
                "provider_external_id": "50M300",
                "reference_number": reference,
                "sanction_number": "RCFCD26-00707",
                "allegation": "Failed to staff as indicated by ABST",
                "action_type": "License Condition",
                "detail_status": "list_only",
            }
        bodies = {"CALMS - 00120074": first, "CALMS - 00120075": second}

        def fetch(url: str) -> tuple[int, bytes]:
            for reference, body in bodies.items():
                if reference.replace(" ", "%20") in url or reference in url:
                    return 200, body
            raise AssertionError(url)

        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            actions.ingest_action_details(db, fetch, write=True, archive_dir=Path(tmp))
        stored = {
            params["reference_number"]: params
            for sql, params in _writes(db)
            if sql.lower().startswith("update") and params
        }
        self.assertEqual(stored["CALMS - 00120074"]["rules_violated"], "411-054-0070(1)")
        self.assertEqual(stored["CALMS - 00120075"]["rules_violated"], "411-054-0037(5)")
        self.assertEqual(stored["CALMS - 00120074"]["description"], "Description for rule 0070.")
        self.assertEqual(
            stored["CALMS - 00120075"]["description"],
            "Description for rule 0037, stored whole.",
        )
        self.assertNotEqual(
            stored["CALMS - 00120074"]["description"],
            stored["CALMS - 00120075"]["description"],
        )

    def test_18_sanction_mismatch_rejected(self) -> None:
        html = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Effective date</dt><dd>6/1/2026</dd>"
            "<dt>Reference number</dt><dd>CALMS - 00120074</dd>"
            "<dt>Sanction</dt><dd>OTHER-SANCTION</dd>"
            "<dt>Description</dt><dd>Nope.</dd>"
            "</dl></div>"
        ).encode()
        db = PortalDB()
        db.actions[(FACILITY, "CALMS - 00120074")] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "reference_number": "CALMS - 00120074",
            "sanction_number": "RCFCD26-00707",
            "allegation": None,
            "action_type": None,
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            summary = actions.ingest_action_details(
                db, lambda _url: (200, html), write=True, archive_dir=Path(tmp)
            )
            self.assertEqual(list(Path(tmp).rglob("*.html")), [])
        self.assertEqual(summary.loaded, 0)
        self.assertEqual(_writes(db), [])

    def test_19_long_description_stored_whole(self) -> None:
        description = "D" * 20000
        html = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Effective date</dt><dd>6/1/2026</dd>"
            "<dt>Reference number</dt><dd>CALMS - 00120074</dd>"
            "<dt>Sanction</dt><dd>RCFCD26-00707</dd>"
            f"<dt>Description</dt><dd>{description}</dd>"
            "</dl></div>"
        ).encode()
        parsed = actions.parse_action_details(html)
        self.assertEqual(parsed.description, description)
        self.assertEqual(len(parsed.description or ""), 20000)
        db = PortalDB()
        db.actions[(FACILITY, "CALMS - 00120074")] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "reference_number": "CALMS - 00120074",
            "sanction_number": "RCFCD26-00707",
            "allegation": None,
            "action_type": "License Condition",
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            actions.ingest_action_details(
                db, lambda _url: (200, html), write=True, archive_dir=Path(tmp)
            )
        assert db.last_params is not None
        self.assertEqual(len(db.last_params["description"]), 20000)
        self.assertEqual(db.last_params["description"], description)

    def test_20_end_date_before_effective_is_stored(self) -> None:
        page = actions.parse_action_list_page(_read("actions_list.html"))
        row = next(item for item in page.rows if item.reference_number == "CO18472")
        self.assertEqual(row.effective_date, date(2026, 7, 29))
        self.assertEqual(row.end_date, date(2026, 1, 15))
        self.assertLess(row.end_date, row.effective_date)
        db = PortalDB({"50M300": FACILITY, "5951940044": "fac-afh"})
        actions.ingest_action_list(db, [("actions_list.html", _read("actions_list.html"))], write=True)
        params = next(params for _sql, params in _writes(db) if params.get("reference_number") == "CO18472")
        self.assertEqual(params["effective_date"], date(2026, 7, 29))
        self.assertEqual(params["end_date"], date(2026, 1, 15))

    def test_21_blank_detail_text_still_loads(self) -> None:
        html = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Effective date</dt><dd>6/1/2026</dd>"
            "<dt>Reference number</dt><dd>CALMS - 00120074</dd>"
            "<dt>Allegation</dt><dd></dd>"
            "<dt>Description</dt><dd></dd>"
            "<dt>Findings</dt><dd></dd>"
            "<dt>Sanction</dt><dd>RCFCD26-00707</dd>"
            "</dl></div>"
        ).encode()
        self.assertTrue(actions.action_details_ok(200, html))
        db = PortalDB()
        db.actions[(FACILITY, "CALMS - 00120074")] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "reference_number": "CALMS - 00120074",
            "sanction_number": "RCFCD26-00707",
            "allegation": "list allegation",
            "action_type": "License Condition",
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            summary = actions.ingest_action_details(
                db, lambda _url: (200, html), write=True, archive_dir=Path(tmp)
            )
        self.assertEqual(summary.loaded, 1)
        assert db.last_params is not None
        self.assertIsNone(db.last_params["allegation"])
        self.assertIsNone(db.last_params["description"])
        self.assertIsNone(db.last_params["findings"])
        self.assertEqual(db.last_params["source_sha256"], hashlib.sha256(html).hexdigest())
        self.assertEqual(db.last_params["source_bytes"], len(html))
        self.assertEqual(db.actions[(FACILITY, "CALMS - 00120074")]["detail_status"], "detail_loaded")

    def test_22_action_guards_match_violations(self) -> None:
        _assert_no_protected_sets(self, actions.LIST_UPSERT_SQL)
        self.assertNotIn("delete", actions.LIST_UPSERT_SQL.lower())
        self.assertNotIn("delete", actions.DETAIL_UPDATE_SQL.lower())
        db = PortalDB({"50M300": FACILITY, "5951940044": "fac-afh"})
        pages = [("actions_list.html", _read("actions_list.html"))]
        actions.ingest_action_list(db, pages, write=False)
        self.assertEqual(_writes(db), [])
        self.assertEqual(db.commits, 0)
        actions.ingest_action_list(db, pages, write=True)
        self.assertTrue(_writes(db))
        bad = PortalDB()
        bad.actions[(FACILITY, "CALMS - 00120074")] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "reference_number": "CALMS - 00120074",
            "sanction_number": "RCFCD26-00707",
            "allegation": None,
            "action_type": None,
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            summary = actions.ingest_action_details(
                bad,
                lambda _url: (200, b"Service Unavailable"),
                write=True,
                archive_dir=Path(tmp),
            )
            self.assertEqual(list(Path(tmp).rglob("*.html")), [])
        self.assertEqual(summary.loaded, 0)
        self.assertEqual(_writes(bad), [])
        for sql, _params in db.statements + bad.statements:
            self.assertNotIn("delete", sql.lower())
            self.assertNotIn("truncate", sql.lower())
        with self.assertRaises(SystemExit) as ctx:
            actions.main(["--pages-dir", ".", "--write", "--dry-run"])
        self.assertEqual(ctx.exception.code, 2)

    def test_23_retired_actions_stub_exits_without_a_database(self) -> None:
        with patch("psycopg.connect", side_effect=AssertionError("db")):
            buffer = io.StringIO()
            with redirect_stderr(buffer):
                with self.assertRaises(SystemExit) as ctx:
                    retired_actions.main()
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("RETIRED: use scrapers/or_regulatory_actions_load.py", buffer.getvalue())

    def test_24_parse_citations_keeps_long_text(self) -> None:
        description = "D" * 2600
        narrative = "Based on " + ("N" * (9500 - len("Based on ")))
        poc = "1. " + ("P" * (4300 - len("1. ")))
        html = _citation_html("C0231", description, narrative, poc)
        parsed = narratives.parse_citations(html)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["description"], description)
        self.assertEqual(parsed[0]["inspector_narrative"], narrative)
        self.assertEqual(parsed[0]["plan_of_correction"], poc)
        self.assertEqual(len(parsed[0]["inspector_narrative"]), 9500)
        self.assertEqual(len(parsed[0]["description"]), 2600)
        self.assertEqual(len(parsed[0]["plan_of_correction"]), 4300)

    def test_25_no_delete_across_narrative_scenarios(self) -> None:
        db = NarrativeDB()
        scenarios = [
            ([], [_citation(code="C1001", inspector_narrative="new")]),
            (
                [_def_row(code="C1002", inspector_narrative="A" * 10)],
                [_citation(code="C1002", inspector_narrative=("A" * 10) + "BBBB")],
            ),
            (
                [_def_row(code="C1003", inspector_narrative="ALPHA")],
                [_citation(code="C1003", inspector_narrative="BETA")],
            ),
            (
                [
                    _def_row(id="a", code="C1004"),
                    _def_row(id="b", code="C1004"),
                ],
                [_citation(code="C1004")],
            ),
        ]
        for existing, citations in scenarios:
            db.defs = existing
            narratives.apply_citations(db, "insp-1", citations, dry_run=True)
            narratives.apply_citations(db, "insp-1", citations, dry_run=False)
        for sql, _params in db.statements:
            self.assertNotIn("delete", sql.lower())
            self.assertNotIn("truncate", sql.lower())
            if sql.lower().startswith(("insert", "update")):
                self.assertNotIn("code is null", sql.lower())

    def test_26_column_rules(self) -> None:
        old = "N" * 8000
        extended = old + ("X" * 1200)
        db = NarrativeDB()
        db.defs = [_def_row(inspector_narrative=old, description="same", plan_of_correction="same")]
        counts = narratives.apply_citations(
            db,
            "insp-1",
            [_citation(inspector_narrative=extended, description="same", plan_of_correction="same")],
            dry_run=False,
        )
        updates = [sql for sql, _params in db.statements if sql.lower().startswith("update deficiencies")]
        self.assertEqual(len(updates), 1)
        clause = updates[0].split("SET", 1)[1].split("WHERE", 1)[0]
        self.assertIn("inspector_narrative", clause)
        self.assertNotIn("description", clause)
        self.assertNotIn("plan_of_correction", clause)
        self.assertEqual(counts.would_extend, 1)

        mismatch_db = NarrativeDB()
        mismatch_db.raw["insp-1"] = {"narrative": "already stored"}
        mismatch_db.defs = [_def_row(inspector_narrative="ALPHA")]
        buffer = io.StringIO()
        with redirect_stderr(buffer):
            mismatch_counts = narratives.apply_citations(
                mismatch_db,
                "insp-1",
                [_citation(inspector_narrative="BETA something else")],
                dry_run=False,
            )
        self.assertEqual(mismatch_counts.mismatch, 1)
        self.assertIn("MISMATCH", buffer.getvalue())
        self.assertFalse(any(sql.lower().startswith("update") for sql, _p in mismatch_db.statements))

        ambiguous = NarrativeDB()
        ambiguous.raw["insp-1"] = {"narrative": "already stored"}
        ambiguous.defs = [_def_row(id="a"), _def_row(id="b")]
        err = io.StringIO()
        with redirect_stderr(err):
            ambiguous_counts = narratives.apply_citations(
                ambiguous, "insp-1", [_citation()], dry_run=False
            )
        self.assertEqual(ambiguous_counts.ambiguous, 1)
        self.assertIn("AMBIGUOUS", err.getvalue())
        self.assertFalse(any(sql.lower().startswith(("insert", "update")) for sql, _p in ambiguous.statements))

        longer = NarrativeDB()
        longer.raw["insp-1"] = {"narrative": "already stored"}
        longer.defs = [_def_row(inspector_narrative="HELLO WORLD", description="d", plan_of_correction="p")]
        longer_counts = narratives.apply_citations(
            longer,
            "insp-1",
            [_citation(inspector_narrative="HELLO", description="d", plan_of_correction="p")],
            dry_run=False,
        )
        self.assertEqual(longer_counts.kept_longer, 1)
        self.assertFalse(any(sql.lower().startswith("update") for sql, _p in longer.statements))

        same = NarrativeDB()
        same.raw["insp-1"] = {"narrative": "already stored"}
        same.defs = [_def_row()]
        same_counts = narratives.apply_citations(same, "insp-1", [_citation()], dry_run=False)
        self.assertEqual(same_counts.unchanged, 3)
        self.assertFalse(any(sql.lower().startswith(("insert", "update")) for sql, _p in same.statements))

        blank_new = NarrativeDB()
        blank_new.raw["insp-1"] = {"narrative": "already stored"}
        blank_new.defs = [_def_row(inspector_narrative="keep me")]
        blank_counts = narratives.apply_citations(
            blank_new,
            "insp-1",
            [_citation(inspector_narrative="")],
            dry_run=False,
        )
        self.assertEqual(blank_counts.mismatch, 0)
        self.assertFalse(any(sql.lower().startswith("update") for sql, _p in blank_new.statements))

    def test_26b_null_fill(self) -> None:
        for stored in (None, ""):
            db = NarrativeDB()
            db.defs = [
                _def_row(
                    id="keep-this-id",
                    inspector_narrative=stored,
                    description="do not touch",
                    plan_of_correction="do not touch",
                )
            ]
            counts = narratives.apply_citations(
                db,
                "insp-1",
                [
                    _citation(
                        inspector_narrative="a real finding",
                        description="do not touch",
                        plan_of_correction="do not touch",
                    )
                ],
                dry_run=False,
            )
            self.assertEqual(counts.would_fill, 1)
            updates = [(sql, params) for sql, params in db.statements if sql.lower().startswith("update deficiencies")]
            self.assertEqual(len(updates), 1)
            clause = updates[0][0].split("SET", 1)[1].split("WHERE", 1)[0]
            self.assertIn("inspector_narrative", clause)
            self.assertNotIn("description", clause)
            self.assertNotIn("plan_of_correction", clause)
            self.assertIn("keep-this-id", updates[0][1])
            self.assertFalse(any(sql.lower().startswith("insert") for sql, _p in db.statements))
            self.assertFalse(any("delete" in sql.lower() for sql, _p in db.statements))

    def test_27_insert_when_missing(self) -> None:
        db = NarrativeDB()
        counts = narratives.apply_citations(
            db, "insp-1", [_citation(code="C9999", inspector_narrative="whole text")], dry_run=False
        )
        self.assertEqual(counts.would_insert, 1)
        inserts = [sql for sql, _params in db.statements if sql.lower().startswith("insert")]
        self.assertEqual(len(inserts), 1)
        self.assertIn("whole text", str(db.statements))

    def test_28_raw_narrative_only_when_empty(self) -> None:
        filled = NarrativeDB()
        filled.raw["insp-1"] = {"narrative": "already stored and longer"}
        filled.defs = []
        counts = narratives.apply_citations(
            filled, "insp-1", [_citation(inspector_narrative="Based on a new finding.")], dry_run=False
        )
        self.assertEqual(counts.would_fill_raw_narrative, 0)
        self.assertFalse(any("raw_data" in sql.lower() and sql.lower().startswith("update") for sql, _p in filled.statements))

        empty = NarrativeDB()
        empty.raw["insp-1"] = {"narrative": "  "}
        dry_counts = narratives.apply_citations(
            empty, "insp-1", [_citation(inspector_narrative="Based on a new finding.")], dry_run=True
        )
        self.assertEqual(dry_counts.would_fill_raw_narrative, 1)
        self.assertFalse(any(sql.lower().startswith("update") for sql, _p in empty.statements))
        write_counts = narratives.apply_citations(
            empty, "insp-1", [_citation(inspector_narrative="Based on a new finding.")], dry_run=False
        )
        self.assertEqual(write_counts.would_fill_raw_narrative, 1)
        self.assertTrue(
            any(sql.lower().startswith("update inspections") for sql, _p in empty.statements)
        )

    def test_29_selection_flags(self) -> None:
        db = NarrativeDB()
        db.inspections = [("insp-1", "evt-1", date(2026, 1, 1), "complaint", "Home", "50M300")]

        class _Sticky:
            def __init__(self) -> None:
                self.calls: list[str] = []

            def get(self, url: str, **_kwargs: Any) -> _Resp:
                self.calls.append(url)
                return _Resp(200, '<div class="accordion"></div>')

        session = _Sticky()

        def run(argv: list[str]) -> io.StringIO:
            db.statements.clear()
            out = io.StringIO()
            with patch("scrapers.or_inspection_narratives.get_conn", return_value=db), patch(
                "scrapers.or_inspection_narratives.make_http_session", return_value=session
            ), patch("scrapers.or_inspection_narratives.time.sleep"), redirect_stdout(out):
                narratives.main(argv)
            return out

        run(["--capped-only", "--dry-run"])
        capped = next(sql for sql, _params in db.statements if "length(d.inspector_narrative)" in sql)
        self.assertEqual(" ".join(capped.split()), " ".join(narratives.CAPPED_ONLY_SQL.split()))
        self.assertIn("i.source_agency='OR-ODHS'", capped)
        self.assertFalse(any(sql.lower().startswith(("insert", "update", "delete")) for sql, _p in db.statements))

        run(["--attached-only", "--dry-run"])
        attached = next(sql for sql, _params in db.statements if "d.code IS NULL" in sql)
        self.assertEqual(" ".join(attached.split()), " ".join(narratives.ATTACHED_ONLY_SQL.split()))
        self.assertIn("d.code IS NULL", attached)
        self.assertNotIn("length(d.inspector_narrative)", attached)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ids.txt"
            path.write_text("insp-1\n\n# insp-ignore\ninsp-hidden\n", encoding="utf-8")
            out = run(["--inspection-ids-file", str(path), "--dry-run"])
        ids_sql, ids_params = next(
            (sql, params) for sql, params in db.statements if "ANY" in sql or "any" in sql.lower()
        )
        self.assertIn("i.source_agency='OR-ODHS'", ids_sql)
        self.assertEqual(list(ids_params[0]), ["insp-1", "insp-hidden"])
        self.assertIn("SKIPPED insp-hidden", out.getvalue())
        self.assertNotIn("insp-ignore", out.getvalue())

        with self.assertRaises(SystemExit) as ctx:
            narratives.main(["--capped-only", "--attached-only"])
        self.assertEqual(ctx.exception.code, 2)

    def test_30_fetch_failures_store_nothing(self) -> None:
        cases = [
            _Resp(404, b"missing"),
            _Resp(200, b""),
            _Resp(200, b"<html><body>Service Unavailable</body></html>"),
        ]
        for response in cases:
            db = NarrativeDB()
            session = _SeqSession([response])

            def process(sess: _SeqSession, store: NarrativeDB) -> None:
                html = narratives.fetch_detail_html(sess, "evt-1")
                if not html:
                    return
                citations = narratives.parse_citations(html)
                narratives.apply_citations(store, "insp-1", citations, dry_run=False)

            process(session, db)
            self.assertEqual(db.statements, [])

    def test_31_shell_syntax(self) -> None:
        completed = subprocess.run(
            ["bash", "-n", "scripts/or_overnight_run.sh", "scripts/or_repair_run.sh"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_32_old_attach_paths_are_retired(self) -> None:
        overnight = (ROOT / "scripts" / "or_overnight_run.sh").read_text(encoding="utf-8")
        repair = (ROOT / "scripts" / "or_repair_run.sh").read_text(encoding="utf-8")
        for text in (overnight, repair):
            self.assertNotIn("or_violations_ingest.py --input", text)
            self.assertNotIn("or_regulatory_actions_ingest.py", text)
            for start, end in (("step 5", "step 6"), ("step 6", "step 7")):
                block = text[text.index(start) : text.index(end)]
                self.assertIn("retired", block.lower())
                self.assertNotIn("file not found", block)
        import inspect

        from scrapers.facility_watch_scan import reingest_or_exports

        source = inspect.getsource(reingest_or_exports)
        self.assertNotIn("or_violations_ingest.py --input", source)
        self.assertNotIn("or_regulatory_actions_ingest.py", source)

    def test_33_no_text_slices_in_loaders(self) -> None:
        files = [
            "scrapers/or_violations_ingest.py",
            "scrapers/or_regulatory_actions_load.py",
            "scrapers/or_inspection_narratives.py",
            "scrapers/or_pdf_backfill.py",
        ]
        problems: list[str] = []
        for rel in files:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for match in SLICE_RE.finditer(text):
                window = text[max(0, match.start() - 80) : match.end() + 40]
                allowed = any(snippet in window for snippet in ALLOWED_SLICES.get(rel, []))
                if not allowed:
                    problems.append(f"{rel}: {window!r}")
        self.assertEqual(problems, [])

    def test_35_blank_allegation_is_loaded_as_null(self) -> None:
        page = _list_page([_viol_row("50M300", "CALMS - 00000077", "")])
        parsed = violations.parse_violation_list_page(page)
        self.assertIsNone(parsed.rows[0].allegation)
        self.assertNotEqual(parsed.rows[0].allegation, "")
        db = PortalDB()
        summary = violations.ingest_violation_list(db, [("blank.html", page)], write=True)
        self.assertEqual(summary.loaded, 1)
        self.assertEqual(summary.skipped_rows, [])
        params = next(params for sql, params in _writes(db) if sql.lower().startswith("insert"))
        self.assertIsNone(params["allegation"])
        self.assertNotEqual(params["allegation"], "")
        report = "CALMS - 00112065"
        db = PortalDB()
        db.violations[(FACILITY, report)] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": report,
            "violation_type": "Licensing Violation",
            "allegation": "from the list",
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            violations.ingest_violation_details(
                db,
                lambda _url: (200, _read("violations_detail_blank_findings.html")),
                write=True,
                archive_dir=Path(tmp),
            )
        assert db.last_params is not None
        self.assertIsNone(db.last_params["allegation"])

    def test_36_relative_archive_path_and_raw_data(self) -> None:
        hostile = [
            "CALMS / 1",
            "..",
            "%2F",
            "CALMS - 00136721",
            ".hidden",
            "  spaced",
            "file:///x",
            "C:\\foo",
            "",
        ]
        for value in hostile:
            segment = violations.safe_name(value, SHA)
            self.assertRegex(segment, r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
            self.assertNotIn("..", segment)
            rel = violations.relative_archive_path("violations", "50M300", value, SHA)
            self.assertRegex(rel, violations.ARCHIVE_PATH_RE.pattern)
            self.assertNotIn("..", rel)
            self.assertNotIn("~", rel)
        rejected = [
            "/WORKSPACE/x",
            "/USERS/b",
            "/users",
            "/Users",
            "see /tmp",
            "(/workspace)",
            "~/x",
            "x~/y",
            "a~b",
        ]
        for sample in rejected:
            self.assertFalse(violations.raw_data_text_is_clean(sample), sample)
        for sample in (
            "details/violations/50M300/a.html",
            "x/workspace/y",
            "workspace/y",
        ):
            self.assertTrue(violations.raw_data_text_is_clean(sample), sample)
        body = _read("violations_detail.html")
        report = "CALMS - 00112065"
        db = PortalDB()
        db.violations[(FACILITY, report)] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": report,
            "violation_type": "Licensing Violation",
            "allegation": "Failed to make facility or resident records accessible",
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            archive = Path(tmp)
            violations.ingest_violation_details(
                db, lambda _url: (200, body), write=True, archive_dir=archive
            )
            assert db.last_params is not None
            rel = db.last_params["source_archive_path"]
            self.assertRegex(rel, violations.ARCHIVE_PATH_RE.pattern)
            self.assertNotIn("..", rel)
            self.assertNotIn(str(archive), rel)
            self.assertEqual((archive / rel).read_bytes(), body)
            raw_text = db.last_params["raw_data"]
            raw = json.loads(raw_text)
            self.assertTrue(set(raw).issubset(violations.VIOLATION_RAW_KEYS))
            for banned in (
                "/tmp",
                "/workspace",
                "/Users",
                "/root",
                "/home/",
                "/cursor/",
                "/etc/",
                "/var/",
                "%2F",
                "~/",
                "file:",
                "C:\\",
            ):
                self.assertNotIn(banned, raw_text)

    def test_37_html_entities_become_text(self) -> None:
        parsed = violations.parse_violation_details(_read("violations_detail_entities.html"))
        self.assertEqual(parsed.findings, "Line one\nline two & three")
        self.assertIn("\n", parsed.findings or "")
        self.assertIn("&", parsed.findings or "")
        self.assertNotIn("&#", parsed.findings or "")

    def test_38_narratives_default_writes(self) -> None:
        db = NarrativeDB()
        db.inspections = [("insp-1", "evt-1", date(2026, 1, 1), "complaint", "Home", "50M300")]
        session = _SeqSession([_Resp(200, _simple_citation())])

        def run(argv: list[str]) -> None:
            db.statements.clear()
            db.commits = 0
            session.items = [_Resp(200, _simple_citation())]
            session.calls.clear()
            with patch("scrapers.or_inspection_narratives.get_conn", return_value=db), patch(
                "scrapers.or_inspection_narratives.make_session", return_value=session
            ), patch(
                "scrapers.or_inspection_narratives.make_http_session",
                side_effect=AssertionError("selection session"),
            ), patch("scrapers.or_inspection_narratives.time.sleep"):
                narratives.main(argv)

        run([])
        self.assertTrue(any(sql.lower().startswith("insert") for sql, _p in db.statements))
        self.assertGreaterEqual(db.commits, 1)
        run(["--dry-run"])
        self.assertFalse(any(sql.lower().startswith(("insert", "update")) for sql, _p in db.statements))
        self.assertEqual(db.commits, 0)
        self.assertTrue(any("from deficiencies" in sql.lower() for sql, _p in db.statements))

    def test_38b_selection_flags_need_a_mode(self) -> None:
        def assert_blocked(argv: list[str]) -> None:
            with patch("psycopg.connect", side_effect=AssertionError("db")), patch(
                "scrapers.or_inspection_narratives.make_session",
                side_effect=AssertionError("http"),
            ), patch(
                "scrapers.or_inspection_narratives.make_http_session",
                side_effect=AssertionError("http"),
            ):
                buffer = io.StringIO()
                with redirect_stderr(buffer):
                    with self.assertRaises(SystemExit) as ctx:
                        narratives.main(argv)
            self.assertEqual(ctx.exception.code, 2)
            self.assertIn("ERROR", buffer.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ids.txt"
            path.write_text("insp-1\n", encoding="utf-8")
            for argv in (
                ["--capped-only"],
                ["--attached-only"],
                ["--inspection-ids-file", str(path)],
            ):
                assert_blocked(argv)
        assert_blocked(["--dry-run", "--write"])
        assert_blocked(["--capped-only", "--dry-run", "--write"])

        db = NarrativeDB()
        db.inspections = [("insp-1", "evt-1", date(2026, 1, 1), "complaint", "Home", "50M300")]
        session = _SeqSession([_Resp(200, _simple_citation())])
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=db), patch(
            "scrapers.or_inspection_narratives.make_http_session", return_value=session
        ), patch("scrapers.or_inspection_narratives.time.sleep"):
            narratives.main(["--capped-only", "--dry-run"])
        self.assertTrue(any(sql.lower().startswith("select") for sql, _p in db.statements))
        self.assertFalse(any(sql.lower().startswith(("insert", "update", "delete")) for sql, _p in db.statements))

        db.statements.clear()
        session.items = [_Resp(200, _simple_citation())]
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=db), patch(
            "scrapers.or_inspection_narratives.make_http_session", return_value=session
        ), patch("scrapers.or_inspection_narratives.time.sleep"):
            narratives.main(["--attached-only", "--write"])
        self.assertTrue(any(sql.lower().startswith(("insert", "update")) for sql, _p in db.statements))

    def test_38c_watch_scan_calls_the_bare_narratives_command(self) -> None:
        source = (ROOT / "scrapers" / "facility_watch_scan.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        found: list[list[str]] = []

        class Visitor(ast.NodeVisitor):
            def visit_Call(self, node: ast.Call) -> None:
                func = node.func
                name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
                if name == "run_subprocess" and node.args and isinstance(node.args[0], ast.List):
                    strings = [
                        elt.value
                        for elt in node.args[0].elts
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                    ]
                    if any("or_inspection_narratives.py" in item for item in strings):
                        found.append(strings)
                self.generic_visit(node)

        Visitor().visit(tree)
        self.assertEqual(len(found), 2)
        banned = {"--capped-only", "--attached-only", "--inspection-ids-file", "--write", "--dry-run"}
        for strings in found:
            self.assertFalse(banned.intersection(strings))

    def test_38d_decoded_comparison(self) -> None:
        # The parser decodes an entity once. Comparison does not decode again.
        self.assertEqual(violations.norm_text("&amp;"), "&amp;")
        self.assertEqual(violations.norm_text("  resident's  "), "resident's")
        self.assertTrue(
            violations.portal_texts_equal(
                "Failed to treat resident's pain",
                "Failed to treat resident's pain",
            )
        )
        self.assertFalse(
            violations.portal_texts_equal("a &amp; b", "a & b")
        )
        page = _list_page(
            [_viol_row("50M300", "CALMS - 00112065", "Failed to treat resident&#x27;s pain")]
        )
        parsed = violations.parse_violation_list_page(page)
        self.assertEqual(parsed.rows[0].allegation, "Failed to treat resident's pain")
        db = PortalDB()
        violations.ingest_violation_list(db, [("ent.html", page)], write=True)
        params = next(params for _sql, params in _writes(db))
        self.assertEqual(params["allegation"], "Failed to treat resident's pain")
        db.violations[(FACILITY, "CALMS - 00112065")]["detail_status"] = "list_only"
        db.violations[(FACILITY, "CALMS - 00112065")]["violation_type"] = "Licensing Violation"
        db.statements.clear()
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            summary = violations.ingest_violation_details(
                db,
                lambda _url: (200, _read("violations_detail_entities.html")),
                write=True,
                archive_dir=Path(tmp),
            )
        self.assertEqual(summary.loaded, 1)
        self.assertEqual(summary.rejected, 0)

    def test_39_dry_run_reads_and_writes_a_diff_without_text(self) -> None:
        db = NarrativeDB()
        db.raw["insp-1"] = {}
        token = "UNIQUE_NARRATIVE_TEXT"
        db.defs = [
            _def_row(id="c2", code="C2", inspector_narrative=None, description="kept", plan_of_correction="kept"),
            _def_row(id="c3", code="C3", inspector_narrative="N" * 10, description="a", plan_of_correction="b"),
            _def_row(id="c4", code="C4", description="d4", inspector_narrative="n4", plan_of_correction="p4"),
            _def_row(id="c5", code="C5", inspector_narrative="HELLO WORLD", description="d", plan_of_correction="p"),
            _def_row(id="c6", code="C6", inspector_narrative="ALPHA", description="d", plan_of_correction="p"),
            _def_row(id="c7a", code="C7"),
            _def_row(id="c7b", code="C7"),
            _def_row(id="c8", code="C8", inspector_narrative="keep me", description="d", plan_of_correction="p"),
        ]
        citations = [
            _citation(code="C1", description="d", inspector_narrative=token, plan_of_correction="p"),
            _citation(code="C2", description="kept", inspector_narrative="filled", plan_of_correction="kept"),
            _citation(code="C3", description="a", inspector_narrative=("N" * 10) + "XXXXX", plan_of_correction="b"),
            _citation(code="C4", description="d4", inspector_narrative="n4", plan_of_correction="p4"),
            _citation(code="C5", description="d", inspector_narrative="HELLO", plan_of_correction="p"),
            _citation(code="C6", description="d", inspector_narrative="BETA", plan_of_correction="p"),
            _citation(code="C7"),
            _citation(code="C8", description="d", inspector_narrative="", plan_of_correction="p"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            diff_path = str(Path(tmp) / "diff.csv")
            counts = narratives.apply_citations(db, "insp-1", citations, dry_run=True)
            narratives.write_diff_file(diff_path, counts.diff_lines)
            text = Path(diff_path).read_text(encoding="utf-8")
        self.assertEqual(counts.would_insert, 1)
        self.assertEqual(counts.would_fill, 1)
        self.assertEqual(counts.would_extend, 1)
        self.assertEqual(counts.kept_longer, 1)
        self.assertEqual(counts.mismatch, 1)
        self.assertEqual(counts.ambiguous, 1)
        self.assertEqual(counts.unchanged, 13)
        self.assertEqual(counts.would_fill_raw_narrative, 1)
        self.assertTrue(any("from deficiencies" in sql.lower() for sql, _p in db.statements))
        self.assertFalse(any(sql.lower().startswith(("insert", "update", "delete")) for sql, _p in db.statements))
        self.assertNotIn(token, text)
        self.assertNotIn("unchanged", text)
        lines = [line for line in text.splitlines() if line.strip()]
        self.assertEqual(len(lines), len(counts.diff_lines))
        self.assertGreaterEqual(len(lines), 1)

    def test_40_retry_and_stop(self) -> None:
        calls: list[dict[str, Any]] = []

        class StopSession:
            def __init__(self) -> None:
                self.gets: list[str] = []

            def get(self, url: str, **_kwargs: Any) -> _Resp:
                self.gets.append(url)
                return _Resp(429, b"slow down")

        sessions: list[StopSession] = []

        def fake_make_session(**kwargs: Any) -> StopSession:
            calls.append(kwargs)
            session = StopSession()
            sessions.append(session)
            return session

        for main in (violations.main, actions.main):
            calls.clear()
            sessions.clear()
            # Both loaders build the session through or_violations_ingest.make_session.
            with patch(
                "scrapers.or_violations_ingest.make_session", side_effect=fake_make_session
            ), patch("scrapers.or_violations_ingest._sleep"), patch(
                "scrapers.or_violations_ingest._between_requests"
            ), patch(
                "scrapers.or_violations_ingest.get_conn", side_effect=AssertionError("db")
            ), patch(
                "scrapers.or_regulatory_actions_load.get_conn", side_effect=AssertionError("db")
            ):
                with self.assertRaises(SystemExit) as ctx:
                    main(["--live", "--mode", "list"])
            self.assertEqual(ctx.exception.code, 1)
            self.assertEqual(calls[-1]["retry_total"], 0)
            self.assertEqual(calls[-1]["user_agent"], violations.UA)
            self.assertEqual(len(sessions[-1].gets), 1)

        state = violations.LiveState()
        session = _SeqSession([_Resp(429, b"no")])
        with self.assertRaises(violations.RunStopped):
            violations.fetch_portal(session, "https://example.test/a", state, sleep_s=2)
        self.assertEqual(len(session.calls), 1)

        state = violations.LiveState()
        session = _SeqSession([_Resp(503, b"no")])
        with self.assertRaises(violations.RunStopped):
            violations.fetch_portal(session, "https://example.test/a", state, sleep_s=2)
        self.assertEqual(len(session.calls), 1)

        import requests

        state = violations.LiveState()
        session = _SeqSession([requests.ConnectionError("down"), _Resp(200, b"records found <tbody>")])
        sleeps: list[float] = []
        with patch("scrapers.or_violations_ingest._sleep", side_effect=lambda seconds: sleeps.append(seconds)), patch(
            "scrapers.or_violations_ingest._between_requests"
        ):
            status, _body = violations.fetch_portal(session, "https://example.test/a", state, sleep_s=2)
        self.assertEqual(status, 200)
        self.assertEqual(len(session.calls), 2)
        self.assertEqual(sleeps, [10.0])

        state = violations.LiveState()
        session = _SeqSession([_Resp(500, b"err"), _Resp(200, b"should not be used")])
        status, _body = violations.fetch_portal(session, "https://example.test/a", state, sleep_s=2)
        self.assertEqual(status, 500)
        self.assertEqual(len(session.calls), 1)

        state = violations.LiveState()
        session = _SeqSession([_Resp(500, b"e") for _ in range(4)])
        with patch("scrapers.or_violations_ingest._between_requests"), patch(
            "scrapers.or_violations_ingest._sleep"
        ):
            with self.assertRaises(violations.RunStopped):
                for index in range(4):
                    violations.read_accepted(
                        session,
                        f"https://example.test/{index}",
                        state,
                        lambda body: violations.list_page_ok(200, body),
                        sleep_s=2,
                    )
        self.assertEqual(len(session.calls), 3)

    def test_41_user_agent(self) -> None:
        session = violations.build_loader_session()
        self.assertEqual(session.headers["User-Agent"], violations.UA)
        self.assertEqual(actions.UA, "StarlynnCare-Research/1.0 (blake@starlynncare.com)")
        for rel in (
            "scrapers/or_violations_ingest.py",
            "scrapers/or_regulatory_actions_load.py",
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("btj212", text)
            self.assertIn("blake@starlynncare.com", text)
        self.assertEqual(DEFAULT_UA, "StarlynnCare-Research/1.0 (btj212@gmail.com)")

    def test_42_no_refetch_flag(self) -> None:
        for parse in (violations.parse_args, actions.parse_args, narratives.parse_args):
            with self.assertRaises(SystemExit) as ctx:
                parse(["--refetch"])
            self.assertEqual(ctx.exception.code, 2)
        with patch.object(sys, "argv", ["or_pdf_backfill.py", "--refetch"]):
            with self.assertRaises(SystemExit) as ctx:
                or_pdf_backfill.main()
        self.assertEqual(ctx.exception.code, 2)

    def test_43_owner_flag_is_not_written(self) -> None:
        html = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Date</dt><dd>5/21/2026</dd>"
            "<dt>Report number</dt><dd>CALMS - 00112065</dd>"
            "<dt>Type</dt><dd>Licensing Violation</dd>"
            "<dt>Occurred under current owner</dt><dd>Yes</dd>"
            "<dt>Findings</dt><dd>A finding.</dd>"
            "</dl></div>"
        ).encode()
        db = PortalDB()
        db.violations[(FACILITY, "CALMS - 00112065")] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": "CALMS - 00112065",
            "violation_type": "Licensing Violation",
            "allegation": None,
            "detail_status": "list_only",
        }
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            violations.ingest_violation_details(
                db, lambda _url: (200, html), write=True, archive_dir=Path(tmp)
            )
        assert db.last_params is not None
        self.assertNotIn("occurred_under_current_owner", db.last_params)
        for sql, _params in _writes(db):
            self.assertNotIn("occurred_under_current_owner", sql)

    def test_44_blank_findings_are_not_fetched_again(self) -> None:
        body = _read("violations_detail_blank_findings.html")
        report = "CALMS - 00112065"
        db = PortalDB()
        db.violations[(FACILITY, report)] = {
            "facility_id": FACILITY,
            "provider_external_id": "50M300",
            "report_number": report,
            "violation_type": "Licensing Violation",
            "allegation": None,
            "detail_status": "list_only",
        }
        calls: list[str] = []

        def fetch(url: str) -> tuple[int, bytes]:
            calls.append(url)
            return 200, body

        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            violations.ingest_violation_details(db, fetch, write=True, archive_dir=Path(tmp))
            self.assertEqual(db.violations[(FACILITY, report)]["detail_status"], "detail_loaded")
            second = violations.ingest_violation_details(
                db, fetch, write=True, archive_dir=Path(tmp)
            )
        self.assertEqual(second.loaded, 0)
        self.assertEqual(len(calls), 1)
        selects = [sql for sql, _params in db.statements if sql.lower().startswith("select") and "or_violations" in sql.lower()]
        self.assertGreaterEqual(len(selects), 2)

    def test_45_selection_session_stops_on_throttle(self) -> None:
        recorded: list[dict[str, Any]] = []

        def fake_http(**kwargs: Any) -> _SeqSession:
            recorded.append(kwargs)
            return _SeqSession([_Resp(429, b"no"), _Resp(200, _simple_citation())])

        db = NarrativeDB()
        db.inspections = [
            ("insp-1", "evt-1", date(2026, 1, 1), "complaint", "Home", "50M300"),
            ("insp-2", "evt-2", date(2026, 1, 2), "complaint", "Home", "50M300"),
        ]
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=db), patch(
            "scrapers.or_inspection_narratives.make_http_session", side_effect=fake_http
        ), patch("scrapers.or_inspection_narratives.time.sleep"):
            with self.assertRaises(SystemExit) as ctx:
                narratives.main(["--attached-only", "--dry-run"])
        self.assertEqual(ctx.exception.code, 1)
        self.assertEqual(recorded[0]["retry_total"], 0)
        self.assertEqual(recorded[0]["user_agent"], narratives.RESEARCH_UA)
        session = fake_http  # kwargs already recorded; the session is inside the call
        # The session object was returned to main. Re-read calls from the closure via recorded side effect.
        # Rebuild is not available; assert through a fresh run's session stored on the function.
        self.assertEqual(recorded[0]["retry_total"], 0)

        holder: dict[str, _SeqSession] = {}

        def capturing(**kwargs: Any) -> _SeqSession:
            recorded.append(kwargs)
            sess = _SeqSession([_Resp(429, b"no"), _Resp(200, _simple_citation())])
            holder["session"] = sess
            return sess

        recorded.clear()
        db.statements.clear()
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=db), patch(
            "scrapers.or_inspection_narratives.make_http_session", side_effect=capturing
        ), patch("scrapers.or_inspection_narratives.time.sleep"):
            with self.assertRaises(SystemExit) as ctx:
                narratives.main(["--attached-only", "--write"])
        self.assertEqual(ctx.exception.code, 1)
        self.assertEqual(len(holder["session"].calls), 1)

        bare_called = {"http": 0, "default": 0}

        def count_http(**_kwargs: Any) -> _SeqSession:
            bare_called["http"] += 1
            return _SeqSession([])

        def count_default() -> _SeqSession:
            bare_called["default"] += 1
            return _SeqSession([])

        empty = NarrativeDB()
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=empty), patch(
            "scrapers.or_inspection_narratives.make_http_session", side_effect=count_http
        ), patch("scrapers.or_inspection_narratives.make_session", side_effect=count_default), patch(
            "scrapers.or_inspection_narratives.time.sleep"
        ):
            narratives.main([])
        self.assertEqual(bare_called["http"], 0)
        self.assertEqual(bare_called["default"], 1)
        built = narratives.make_session()
        self.assertEqual(built.headers["User-Agent"], "StarlynnCare-bot/1.0 (+https://starlynn.care)")
        self.assertNotIn("retry_total", narratives.make_session.__code__.co_names)

    def test_46_code_null_rows_are_not_updated(self) -> None:
        db = NarrativeDB()
        db.defs = [
            _def_row(id="null-row", code=None, inspector_narrative=None, description="old attached"),
            _def_row(id="coded-row", code="C0231", inspector_narrative=None, description="keep", plan_of_correction="keep"),
        ]
        narratives.apply_citations(
            db,
            "insp-1",
            [_citation(code="C0231", inspector_narrative="filled", description="keep", plan_of_correction="keep")],
            dry_run=False,
        )
        lookups = [
            (sql, params)
            for sql, params in db.statements
            if "from deficiencies" in sql.lower() and "code = %s" in sql.lower()
        ]
        self.assertTrue(lookups)
        for sql, params in lookups:
            self.assertIn("code = %s", sql)
            self.assertNotIn("code IS NULL", sql)
            self.assertIsNotNone(params[1])
        for sql, params in db.statements:
            if sql.lower().startswith(("insert", "update")):
                self.assertNotIn("code IS NULL", sql)
                if params:
                    self.assertNotIn("null-row", params)

    def _seed_violations(self, count: int) -> PortalDB:
        db = PortalDB()
        for index in range(count):
            report = f"CALMS - {index:08d}"
            db.violations[(FACILITY, report)] = {
                "facility_id": FACILITY,
                "provider_external_id": "50M300",
                "report_number": report,
                "violation_type": "Licensing Violation",
                "allegation": "Failed to make facility or resident records accessible",
                "detail_status": "list_only",
            }
        return db

    def _seed_actions(self, count: int) -> PortalDB:
        db = PortalDB()
        for index in range(count):
            reference = f"CALMS - {index:08d}"
            db.actions[(FACILITY, reference)] = {
                "facility_id": FACILITY,
                "provider_external_id": "50M300",
                "reference_number": reference,
                "sanction_number": "RCFCD26-00707",
                "allegation": "Failed to staff as indicated by ABST",
                "action_type": "License Condition",
                "detail_status": "list_only",
            }
        return db

    def _run_detail(
        self,
        module: str,
        main: Any,
        session: Any,
        db: PortalDB,
        extra: list[str],
    ) -> tuple[int, str]:
        err = io.StringIO()
        with patch(f"{module}.load_env"), patch(f"{module}.get_conn", return_value=db), patch(
            f"{module}.build_loader_session", return_value=session
        ), patch("scrapers.or_violations_ingest._sleep"), patch(
            "scrapers.or_violations_ingest._between_requests"
        ), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                main(["--live", "--mode", "detail", *extra])
        return int(ctx.exception.code), err.getvalue()

    def test_47_detail_mode_stops_on_fetch_failures(self) -> None:
        """F1: detail mode stops after 3 failed fetches, and on the first 429."""

        class StatusSession:
            def __init__(self, statuses: list[int], body: bytes) -> None:
                self.statuses = list(statuses)
                self.body = body
                self.calls: list[str] = []

            def get(self, url: str, timeout: int = 60) -> _Resp:
                self.calls.append(url)
                status = self.statuses.pop(0)
                if status == 200:
                    return _Resp(200, self.body)
                return _Resp(status, b"no")

        cases = (
            ("scrapers.or_violations_ingest", violations.main, _read("violations_detail.html"), self._seed_violations),
            ("scrapers.or_regulatory_actions_load", actions.main, _read("actions_detail.html"), self._seed_actions),
        )
        for module, main, body, seed in cases:
            session = StatusSession([500] * 10, body)
            code, err = self._run_detail(module, main, session, seed(20), [])
            self.assertEqual(code, 1, module)
            self.assertEqual(len(session.calls), 3, module)
            self.assertIn("three consecutive failures", err)
            self.assertIn("done 0", err)

            session = StatusSession([500, 500, 200, 500, 500, 500, 500], body)
            code, err = self._run_detail(module, main, session, seed(20), [])
            self.assertEqual(code, 1, module)
            self.assertEqual(len(session.calls), 6, module)
            self.assertIn("done 0", err)

            session = StatusSession([429, 200], body)
            code, err = self._run_detail(module, main, session, seed(5), [])
            self.assertEqual(code, 1, module)
            self.assertEqual(len(session.calls), 1, module)
            self.assertIn("HTTP 429", err)

    def test_48_commit_keeps_rows_written_before_a_stop(self) -> None:
        """F2: five good detail pages then a 429 leave five committed rows and five files."""

        class MatchingSession:
            def __init__(self, builder: Any) -> None:
                self.builder = builder
                self.calls: list[str] = []

            def get(self, url: str, timeout: int = 60) -> _Resp:
                self.calls.append(url)
                if len(self.calls) > 5:
                    return _Resp(429, b"slow")
                number = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["incidentNumber"][0]
                return _Resp(200, self.builder(number))

        def viol_page(report: str) -> bytes:
            return (
                '<div id="forAppModalBody"><dl>'
                "<dt>Date</dt><dd>5/21/2026</dd>"
                f"<dt>Report number</dt><dd>{report}</dd>"
                "<dt>Type</dt><dd>Licensing Violation</dd>"
                "<dt>Level</dt><dd>2 - Minor harm or potential for moderate harm</dd>"
                "<dt>Allegation</dt><dd>Failed to make facility or resident records accessible</dd>"
                "<dt>Findings</dt><dd>A finding.</dd>"
                "</dl></div>"
            ).encode()

        def action_page(reference: str) -> bytes:
            return (
                '<div id="forAppModalBody"><dl>'
                "<dt>Effective date</dt><dd>11/19/2024</dd>"
                "<dt>End date</dt><dd>1/7/2025</dd>"
                f"<dt>Reference number</dt><dd>{reference}</dd>"
                "<dt>Allegation</dt><dd>Failed to staff as indicated by ABST</dd>"
                "<dt>Description</dt><dd>A description.</dd>"
                "<dt>Findings</dt><dd>A finding.</dd>"
                "<dt>Sanction</dt><dd>RCFCD26-00707</dd>"
                "</dl></div>"
            ).encode()

        runs = (
            ("scrapers.or_violations_ingest", violations.main, self._seed_violations(8), viol_page, "or_violations"),
            (
                "scrapers.or_regulatory_actions_load",
                actions.main,
                self._seed_actions(8),
                action_page,
                "or_regulatory_actions",
            ),
        )
        for module, main, db, builder, table in runs:
            session = MatchingSession(builder)
            with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                code, err = self._run_detail(
                    module, main, session, db, ["--write", "--archive-dir", tmp]
                )
                files = [path for path in Path(tmp).rglob("*.html") if path.is_file()]
            self.assertEqual(code, 1, module)
            self.assertEqual(len(session.calls), 6, module)
            self.assertEqual(db.commits, 5, module)
            self.assertEqual(len(files), 5, module)
            self.assertIn("done 5", err)
            updates = [sql for sql, _params in db.statements if sql.lower().startswith(f"update {table}")]
            self.assertEqual(len(updates), 5, module)

    def test_49_raw_data_check_matches_live_constraint(self) -> None:
        """F3: the Python port follows the live !~* CHECK, including URLs it allows."""
        # Expected allow/reject is read off the live expression, not off the helper.
        samples = (
            ("https://www.oregon.gov/odhs/providers", True),
            ("profile:", True),
            ("letter:/x", True),
            ("details/violations/50M300/a.html", True),
            ("x/workspace/y", True),
            ("workspace/y", True),
            ("staff saw /dev/null", False),
            ("see /usr/bin", False),
            ("mount /opt", False),
            ("see /mnt/data", False),
            ("see /srv", False),
            ("see /proc/self", False),
            ("see /private/tmp", False),
            ("see /volumes/data", False),
            ("~", False),
            ("x~/y", False),
            ("a~b", False),
            ("C:\\Users", False),
            ("file:/x", False),
            ("FILE:/X", False),
            ("/WORKSPACE/x", False),
            ("/users", False),
            ("see /tmp", False),
            ("(/workspace)", False),
        )
        for sample, allowed in samples:
            payload = {"Findings": sample}
            rendered = violations.jsonb_text(payload)
            self.assertIs(violations.raw_data_text_is_clean(rendered), allowed, sample)
            self.assertIs(violations.raw_data_is_clean(payload), allowed, sample)
            self.assertIs(actions.raw_data_is_clean(payload), allowed, sample)
            self.assertIs(violations.RAW_DATA_BOX_RE is actions.raw_data_is_clean.__globals__["RAW_DATA_BOX_RE"], True)

        db = self._seed_violations(1)
        report = "CALMS - 00000000"
        findings = "See https://www.oregon.gov/odhs and the profile: note."
        page = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Date</dt><dd>5/21/2026</dd>"
            f"<dt>Report number</dt><dd>{report}</dd>"
            "<dt>Type</dt><dd>Licensing Violation</dd>"
            "<dt>Level</dt><dd>2 - Minor harm or potential for moderate harm</dd>"
            "<dt>Allegation</dt><dd>Failed to make facility or resident records accessible</dd>"
            f"<dt>Findings</dt><dd>{findings}</dd>"
            "</dl></div>"
        ).encode()
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            summary = violations.ingest_violation_details(
                db, lambda _url: (200, page), write=True, archive_dir=Path(tmp)
            )
        self.assertEqual(summary.loaded, 1)
        self.assertEqual(summary.skip_reasons, {})
        assert db.last_params is not None
        self.assertIn("https://www.oregon.gov/odhs", db.last_params["raw_data"])
        self.assertIn("profile:", db.last_params["raw_data"])

    def test_50_date_level_and_database_error_skip_one_row(self) -> None:
        """F3: a bad date, a bad level, or one database error does not drop the other rows."""
        db = PortalDB()
        page = _list_page(
            [_viol_row("50M300", "CALMS - 00000077", "An allegation", when="1/1/1900")]
        )
        summary = violations.ingest_violation_list(db, [("old.html", page)], write=True)
        self.assertEqual(summary.loaded, 0)
        self.assertEqual(_writes(db), [])
        self.assertEqual(summary.skip_reasons.get("date_before_1990"), 1)

        action_page = (
            '<span class="inline-block text-muted mb-1">1 records found</span>'
            "<div>Page 1 of 1</div><table><tbody>"
            '<tr class="cursor-pointer clickable-row-modal " '
            'data-href="/RegulatoryActions/Details?incidentNumber=CALMS%20-%2000000077&amp;parentController=RegulatoryActions">'
            "<td>50M300</td><td>Example</td><td>RCF</td><td>RCFCD26-00707</td>"
            "<td>An allegation</td><td>License Condition</td><td>1/1/1900</td><td></td>"
            '<td class="sr-only"><button>Details</button></td></tr>'
            "</tbody></table>"
        ).encode()
        adb = PortalDB()
        action_summary = actions.ingest_action_list(adb, [("old.html", action_page)], write=True)
        self.assertEqual(action_summary.loaded, 0)
        self.assertEqual(action_summary.skip_reasons.get("date_before_1990"), 1)
        self.assertEqual(_writes(adb), [])

        level_db = self._seed_violations(1)
        report = "CALMS - 00000000"
        level_page = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Date</dt><dd>5/21/2026</dd>"
            f"<dt>Report number</dt><dd>{report}</dd>"
            "<dt>Type</dt><dd>Licensing Violation</dd>"
            "<dt>Level</dt><dd>2 - Minor harm or potential for moderate harm</dd>"
            "<dt>Allegation</dt><dd>Failed to make facility or resident records accessible</dd>"
            "<dt>Findings</dt><dd>staff saw /dev/null</dd>"
            "</dl></div>"
        ).encode()
        # /dev is rejected in code before a write. A separate page checks level.
        with tempfile.TemporaryDirectory(dir="/tmp") as dev_dir:
            dev_summary = violations.ingest_violation_details(
                level_db,
                lambda _url: (200, level_page),
                write=True,
                archive_dir=Path(dev_dir),
            )
        self.assertEqual(dev_summary.loaded, 0)
        self.assertEqual(dev_summary.skip_reasons.get("raw_data_rejected"), 1)
        self.assertEqual(_writes(level_db), [])

        level_only = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Date</dt><dd>5/21/2026</dd>"
            f"<dt>Report number</dt><dd>{report}</dd>"
            "<dt>Type</dt><dd>Licensing Violation</dd>"
            "<dt>Level</dt><dd>10 - x</dd>"
            "<dt>Allegation</dt><dd>Failed to make facility or resident records accessible</dd>"
            "<dt>Findings</dt><dd>A finding.</dd>"
            "</dl></div>"
        ).encode()
        level_db2 = self._seed_violations(1)
        with tempfile.TemporaryDirectory(dir="/tmp") as level_dir:
            level_summary = violations.ingest_violation_details(
                level_db2,
                lambda _url: (200, level_only),
                write=True,
                archive_dir=Path(level_dir),
            )
        self.assertEqual(level_summary.loaded, 0)
        self.assertEqual(level_summary.skip_reasons.get("level_out_of_range"), 1)
        self.assertEqual(_writes(level_db2), [])

        class BoomCursor(_Cursor):
            def execute(self, sql: str, params: Any = None) -> None:
                norm = " ".join(sql.split()).lower()
                if norm.startswith("update or_violations"):
                    self.db.updates += 1
                    if self.db.updates == 2:
                        raise RuntimeError("check failed")
                super().execute(sql, params)

        class BoomDB(PortalDB):
            def __init__(self) -> None:
                super().__init__()
                self.updates = 0

            def cursor(self) -> BoomCursor:
                return BoomCursor(self)

        boom = BoomDB()
        for index in range(3):
            number = f"CALMS - {index:08d}"
            boom.violations[(FACILITY, number)] = {
                "facility_id": FACILITY,
                "provider_external_id": "50M300",
                "report_number": number,
                "violation_type": "Licensing Violation",
                "allegation": "Failed to make facility or resident records accessible",
                "detail_status": "list_only",
            }

        class PageSession:
            def __init__(self) -> None:
                self.calls: list[str] = []

            def get(self, url: str, timeout: int = 60) -> _Resp:
                self.calls.append(url)
                number = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["incidentNumber"][0]
                body = (
                    '<div id="forAppModalBody"><dl>'
                    "<dt>Date</dt><dd>5/21/2026</dd>"
                    f"<dt>Report number</dt><dd>{number}</dd>"
                    "<dt>Type</dt><dd>Licensing Violation</dd>"
                    "<dt>Level</dt><dd>2 - Minor harm or potential for moderate harm</dd>"
                    "<dt>Allegation</dt><dd>Failed to make facility or resident records accessible</dd>"
                    "<dt>Findings</dt><dd>A finding.</dd>"
                    "</dl></div>"
                ).encode()
                return _Resp(200, body)

        session = PageSession()
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            with patch("scrapers.or_violations_ingest.load_env"), patch(
                "scrapers.or_violations_ingest.get_conn", return_value=boom
            ), patch(
                "scrapers.or_violations_ingest.build_loader_session", return_value=session
            ), patch("scrapers.or_violations_ingest._sleep"), patch(
                "scrapers.or_violations_ingest._between_requests"
            ):
                violations.main(["--live", "--mode", "detail", "--write", "--archive-dir", tmp])
            names = {path.name for path in Path(tmp).rglob("*.html")}
        self.assertEqual(len(session.calls), 3)
        self.assertEqual(boom.commits, 2)
        self.assertEqual(boom.violations[(FACILITY, "CALMS - 00000000")]["detail_status"], "detail_loaded")
        self.assertEqual(boom.violations[(FACILITY, "CALMS - 00000001")]["detail_status"], "list_only")
        self.assertEqual(boom.violations[(FACILITY, "CALMS - 00000002")]["detail_status"], "detail_loaded")
        self.assertIn("CALMS_-_00000000.html", names)
        self.assertNotIn("CALMS_-_00000001.html", names)
        self.assertIn("CALMS_-_00000002.html", names)

    def test_51_selection_mode_stops_and_waits(self) -> None:
        """F4: selection modes wait 2.0s and stop after 3 failures or the first 403."""
        db = NarrativeDB()
        db.inspections = [
            (f"insp-{index}", f"evt-{index}", date(2026, 1, 1), "complaint", "Home", "50M300")
            for index in range(6)
        ]
        session = _SeqSession([_Resp(500, b"no") for _ in range(6)])
        sleeps: list[float] = []
        err = io.StringIO()
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=db), patch(
            "scrapers.or_inspection_narratives.make_http_session", return_value=session
        ), patch("scrapers.or_inspection_narratives.time.sleep", side_effect=sleeps.append), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                narratives.main(["--attached-only", "--dry-run"])
        self.assertEqual(ctx.exception.code, 1)
        self.assertEqual(len(session.calls), 3)
        self.assertEqual(sleeps, [2.0, 2.0])
        self.assertIn("three consecutive failures", err.getvalue())
        self.assertIn("done 0", err.getvalue())

        reset = NarrativeDB()
        reset.inspections = list(db.inspections)
        reset_session = _SeqSession(
            [
                _Resp(500, b"no"),
                _Resp(500, b"no"),
                _Resp(200, _simple_citation()),
                _Resp(500, b"no"),
                _Resp(500, b"no"),
                _Resp(500, b"no"),
                _Resp(200, _simple_citation()),
            ]
        )
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=reset), patch(
            "scrapers.or_inspection_narratives.make_http_session", return_value=reset_session
        ), patch("scrapers.or_inspection_narratives.time.sleep"):
            with self.assertRaises(SystemExit):
                narratives.main(["--capped-only", "--dry-run"])
        self.assertEqual(len(reset_session.calls), 6)

        denied = NarrativeDB()
        denied.inspections = list(db.inspections)
        denied_session = _SeqSession([_Resp(403, b"no"), _Resp(200, _simple_citation())])
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=denied), patch(
            "scrapers.or_inspection_narratives.make_http_session", return_value=denied_session
        ), patch("scrapers.or_inspection_narratives.time.sleep"):
            with self.assertRaises(SystemExit) as ctx:
                narratives.main(["--inspection-ids-file", self._ids(denied), "--dry-run"])
        self.assertEqual(ctx.exception.code, 1)
        self.assertEqual(len(denied_session.calls), 1)

        bare = NarrativeDB()
        bare.inspections = list(db.inspections[:4])
        bare_session = _SeqSession([_Resp(500, b"no") for _ in range(4)])
        bare_sleeps: list[float] = []
        with patch("scrapers.or_inspection_narratives.get_conn", return_value=bare), patch(
            "scrapers.or_inspection_narratives.make_session", return_value=bare_session
        ), patch("scrapers.or_inspection_narratives.random.random", return_value=0.0), patch(
            "scrapers.or_inspection_narratives.time.sleep", side_effect=bare_sleeps.append
        ):
            narratives.main([])
        self.assertEqual(len(bare_session.calls), 4)
        self.assertEqual(bare_sleeps, [1.2, 1.2, 1.2, 1.2])

    def _ids(self, db: NarrativeDB) -> str:
        handle = tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8")
        handle.write("\n".join(str(row[0]) for row in db.inspections))
        handle.write("\n")
        handle.close()
        self.addCleanup(lambda path=handle.name: Path(path).unlink(missing_ok=True))
        return handle.name

    def test_52_repeated_citation_code_keeps_each_finding(self) -> None:
        """A code that appears twice is stored as two rows, or left alone when the pairing is unsafe."""

        def block(code: str, narrative: str) -> dict[str, Any]:
            return _citation(
                code=code,
                description="D",
                inspector_narrative=narrative,
                plan_of_correction="P",
            )

        def stored(row_id: str, code: str, narrative: str | None, created: str) -> dict[str, Any]:
            return _def_row(
                id=row_id,
                code=code,
                description="D",
                inspector_narrative=narrative,
                plan_of_correction="P",
                created_at=created,
            )

        def deficiency_writes(db: NarrativeDB, kind: str) -> list[tuple[str, Any]]:
            return [
                (sql, params)
                for sql, params in db.statements
                if sql.lower().startswith(f"{kind} deficiencies") or sql.lower().startswith(f"{kind} into deficiencies")
            ]

        fresh = NarrativeDB()
        fresh.raw["insp-1"] = {"narrative": "already stored"}
        narratives.apply_citations(
            fresh,
            "insp-1",
            [block("C1", "first finding"), block("C1", "second finding"), block("C2", "other code")],
            dry_run=False,
        )
        inserts = deficiency_writes(fresh, "insert")
        self.assertEqual(len(inserts), 3)
        texts = [params[3] for _sql, params in inserts]
        self.assertEqual(texts, ["first finding", "second finding", "other code"])
        self.assertEqual([params[1] for _sql, params in inserts], ["C1", "C1", "C2"])
        self.assertFalse(any("delete" in sql.lower() or "truncate" in sql.lower() for sql, _p in fresh.statements))

        one = NarrativeDB()
        one.raw["insp-1"] = {"narrative": "already stored"}
        one.defs = [stored("only-c1", "C1", "already here", "2020-01-01")]
        long_first = ("A" * 130) + "TAIL"
        err = io.StringIO()
        with redirect_stderr(err), tempfile.TemporaryDirectory() as tmp:
            counts = narratives.apply_citations(
                one,
                "insp-1",
                [block("C1", long_first), block("C1", "second finding"), block("C2", "other code")],
                dry_run=False,
            )
            diff_path = str(Path(tmp) / "diff.csv")
            narratives.write_diff_file(diff_path, counts.diff_lines)
            diff_text = Path(diff_path).read_text(encoding="utf-8")
        self.assertEqual(counts.ambiguous, 1)
        self.assertIn("AMBIGUOUS C1 page=2 stored=1", err.getvalue())
        self.assertEqual(deficiency_writes(one, "insert"), [
            item for item in deficiency_writes(one, "insert") if item[1][1] == "C2"
        ])
        self.assertEqual(len(deficiency_writes(one, "insert")), 1)
        self.assertEqual(deficiency_writes(one, "update"), [])
        self.assertIn("only-c1", diff_text)
        self.assertIn(str(len(long_first)), diff_text)
        self.assertIn("A" * 120, diff_text)
        self.assertNotIn("TAIL", diff_text)
        self.assertIn("second finding", diff_text)

        paired = NarrativeDB()
        paired.raw["insp-1"] = {"narrative": "already stored"}
        paired.defs = [
            stored("z-created-first", "C1", None, "2020-01-01"),
            stored("a-created-second", "C1", "PRE", "2020-01-02"),
        ]
        narratives.apply_citations(
            paired,
            "insp-1",
            [block("C1", "filled first"), block("C1", "PRE and more")],
            dry_run=False,
        )
        updates = deficiency_writes(paired, "update")
        self.assertEqual(len(updates), 2)
        self.assertEqual(updates[0][1][-1], "z-created-first")
        self.assertIn("filled first", updates[0][1])
        self.assertEqual(updates[1][1][-1], "a-created-second")
        self.assertIn("PRE and more", updates[1][1])
        self.assertFalse(any(sql.lower().startswith("insert into deficiencies") for sql, _p in paired.statements))

        conflict = NarrativeDB()
        conflict.raw["insp-1"] = {"narrative": "already stored"}
        conflict.defs = [
            stored("row-a", "C1", "ALPHA", "2020-01-01"),
            stored("row-b", "C1", "BETA", "2020-01-02"),
        ]
        conflict_err = io.StringIO()
        with redirect_stderr(conflict_err):
            conflict_counts = narratives.apply_citations(
                conflict,
                "insp-1",
                [block("C1", "NOT ALPHA"), block("C1", "BETA")],
                dry_run=False,
            )
        self.assertEqual(conflict_counts.ambiguous, 1)
        self.assertIn("AMBIGUOUS C1 repeated on page", conflict_err.getvalue())
        self.assertEqual(deficiency_writes(conflict, "update"), [])
        self.assertEqual(deficiency_writes(conflict, "insert"), [])

        triple = NarrativeDB()
        triple.raw["insp-1"] = {"narrative": "already stored"}
        narratives.apply_citations(
            triple,
            "insp-1",
            [block("C9", "one"), block("C9", "two"), block("C9", "three")],
            dry_run=False,
        )
        triple_inserts = deficiency_writes(triple, "insert")
        self.assertEqual([params[3] for _sql, params in triple_inserts], ["one", "two", "three"])

    def test_53_amp_entity_decoded_once(self) -> None:
        """A page that says &amp;amp; is stored as &amp;, not as &."""
        html = (
            '<div id="forAppModalBody"><dl>'
            "<dt>Date</dt><dd>5/21/2026</dd>"
            "<dt>Report number</dt><dd>CALMS - 00000001</dd>"
            "<dt>Type</dt><dd>Licensing Violation</dd>"
            "<dt>Findings</dt><dd>a &amp;amp; b</dd>"
            "<dt>Allegation</dt><dd>see &amp;amp; note</dd>"
            "</dl></div>"
        )
        parsed = violations.parse_violation_details(html)
        self.assertEqual(parsed.findings, "a &amp; b")
        self.assertEqual(parsed.allegation, "see &amp; note")


if __name__ == "__main__":
    unittest.main()
