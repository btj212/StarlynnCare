#!/usr/bin/env python3
"""California load-time duplicate guard.

The fixture file is a read-only export of live inspections. These tests never
open a database. A skip drops a row a family might need, so the cases that
must still insert are asserted as insert, not merely left untested.
"""

from __future__ import annotations

import inspect
import json
import unittest
from pathlib import Path
from typing import Any

from scrapers import ccld_citations_ingest as ingest
from scrapers.inspection_dedupe import ca_find_duplicate

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ca_dedupe" / "ca_dedupe_cases.json"

# The Dec 14 scrape wrote four copies. Three match the legacy identity rule.
# The fourth matches the CDSS report key. The cross-type copies are the new
# same-text rule. Asserting the rule, not only "skipped", keeps the order.
RULE_BY_CASE = {
    "ca_copy_1_run_9eb67997": "R2_legacy_identity",
    "ca_copy_2_run_9eb67997": "R2_legacy_identity",
    "ca_copy_3_run_9eb67997": "R2_legacy_identity",
    "ca_copy_4_run_9eb67997": "R1_report_key",
    "ca_crosstype_copy_1": "R3_same_day_same_text",
    "ca_crosstype_copy_2": "R3_same_day_same_text",
    "ca_crosstype_copy_3": "R3_same_day_same_text",
}


def _cases() -> list[dict[str, Any]]:
    return json.loads(FIXTURE.read_text())["cases"]


def _case(case_id: str) -> dict[str, Any]:
    for case in _cases():
        if case["case_id"] == case_id:
            return case
    raise AssertionError(f"missing fixture {case_id}")


def _parsed(
    text: str,
    *,
    inspection_date: str = "2024-06-01",
    inspection_type: str = "complaint",
    complaint_id: str | None = None,
    findings: list[tuple[str, str]] | None = None,
    report_key: str | None = None,
) -> dict[str, Any]:
    return {
        "inspection_date": inspection_date,
        "inspection_type": inspection_type,
        "complaint_id": complaint_id,
        "narrative_text": text,
        "report_index_metadata": {"report_key": report_key} if report_key else {},
        "deficiencies": [
            {"section": section, "class": klass} for section, klass in (findings or [])
        ],
    }


def _stored(
    text: str,
    *,
    inspection_date: str = "2024-06-01",
    inspection_type: str = "other",
    complaint_id: str | None = None,
    findings: list[tuple[str, str]] | None = None,
    source_event_id: str | None = None,
) -> dict[str, Any]:
    return {
        "id": "stored-1",
        "inspection_date": inspection_date,
        "inspection_type": inspection_type,
        "complaint_id": complaint_id,
        "source_event_id": source_event_id,
        "raw_data": {"narrative": text},
        "deficiencies": [
            {"code": section, "class": klass} for section, klass in (findings or [])
        ],
    }


def _flatten(existing_rows: list[dict[str, Any]]) -> list[tuple[Any, ...]]:
    """One tuple per deficiency, the way the same-day SELECT returns rows."""
    flat: list[tuple[Any, ...]] = []
    for row in existing_rows:
        base = (
            row["id"],
            row.get("inspection_date"),
            row.get("inspection_type"),
            row.get("complaint_id"),
            row.get("source_event_id"),
            row.get("raw_data") or {},
        )
        deficiencies = row.get("deficiencies") or []
        if not deficiencies:
            flat.append(base + (None, None))
            continue
        for deficiency in deficiencies:
            flat.append(base + (deficiency.get("code"), deficiency.get("class")))
    return flat


class _Cursor:
    """Returns no R1 or R2 hit, then the same-day rows supplied by the test."""

    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self.rows = rows
        self.statements: list[str] = []

    def __enter__(self) -> _Cursor:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def execute(self, sql: str, _params: object = None) -> None:
        self.statements.append(sql)

    def fetchone(self) -> None:
        return None

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self.rows


class _Conn:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self.cursor_obj = _Cursor(rows)

    def cursor(self) -> _Cursor:
        return self.cursor_obj


class CaliforniaDedupeGuardTests(unittest.TestCase):
    def test_scraper_imports_from_the_repo_root(self) -> None:
        """Weekly-job tests import the scraper as a package. That import must keep working."""
        from scrapers import ccld_citations_ingest as loaded

        self.assertTrue(callable(loaded.inspection_already_exists))

    def test_fixture_cases_match_the_expected_decision(self) -> None:
        """Each exported case is a real visit or a real copy. The label says which."""
        for case in _cases():
            found = ca_find_duplicate(case["new"], case["existing"])
            expected = case["expected"]
            if expected == "skip_by_legacy_rule_do_not_change":
                self.assertIsNotNone(found, case["case_id"])
                assert found is not None
                self.assertEqual(found[0], "R2_legacy_identity", case["case_id"])
            elif expected == "skip":
                self.assertIsNotNone(found, case["case_id"])
                rule = RULE_BY_CASE.get(case["case_id"])
                if rule is not None:
                    assert found is not None
                    self.assertEqual(found[0], rule, case["case_id"])
            else:
                self.assertIsNone(found, case["case_id"])

    def test_must_insert_cases_are_not_skipped(self) -> None:
        """Different complaint numbers, and different text, are separate visits."""
        for case_id in (
            "ca_studio_royale_second_complaint",
            "ca_family_affair_different_complaints",
            "ca_walnut_house_3_complaints",
            "ca_crosstype_different_text",
        ):
            case = _case(case_id)
            self.assertIsNone(
                ca_find_duplicate(case["new"], case["existing"]),
                case_id,
            )

    def test_text_under_200_normalized_characters_does_not_skip(self) -> None:
        """199 identical characters are not proof of a copy, even on the same day."""
        text = "a" * 199
        findings = [("87464(d)", "Type A")]
        parsed = _parsed(text, inspection_type="complaint", findings=findings)
        stored = _stored(text, inspection_type="other", findings=findings)
        self.assertIsNone(ca_find_duplicate(parsed, [stored]))

    def test_different_complaint_numbers_do_not_skip(self) -> None:
        """Two complaint numbers on one day are two visits, even with the same text."""
        text = "b" * 200
        parsed = _parsed(text, complaint_id="11-AS-SECOND", inspection_type="complaint")
        stored = _stored(text, complaint_id="11-AS-FIRST", inspection_type="complaint")
        self.assertIsNone(ca_find_duplicate(parsed, [stored]))

    def test_one_blank_complaint_number_with_the_same_text_skips(self) -> None:
        """A re-issue with no control number is a copy when the text and findings match."""
        text = "c" * 200
        findings = [("87309(a)", "Type A")]
        parsed = _parsed(
            text,
            inspection_type="complaint",
            complaint_id="27-AS-20260115114001",
            findings=findings,
        )
        stored = _stored(text, inspection_type="other", complaint_id=None, findings=findings)
        found = ca_find_duplicate(parsed, [stored])
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found[0], "R3_same_day_same_text")

    def test_different_findings_do_not_skip(self) -> None:
        """The same words with a different citation are not the same report."""
        text = "d" * 200
        parsed = _parsed(text, inspection_type="complaint", findings=[("87464(d)", "Type A")])
        stored = _stored(text, inspection_type="other", findings=[("87303(a)", "Type B")])
        self.assertIsNone(ca_find_duplicate(parsed, [stored]))

    def test_different_day_does_not_skip(self) -> None:
        """The same text on another day is a different visit."""
        text = "e" * 200
        findings = [("87464(d)", "Type A")]
        parsed = _parsed(text, inspection_date="2024-06-02", findings=findings)
        stored = _stored(text, inspection_date="2024-06-01", findings=findings)
        self.assertIsNone(ca_find_duplicate(parsed, [stored]))

    def test_second_identical_copy_in_the_same_run_is_skipped(self) -> None:
        """Once the first copy is stored, the next identical report in the run is a duplicate.

        The keys differ, which is how the Dec 14 copies were written. The
        legacy identity rule still has to catch the second one.
        """
        text = "f" * 220
        findings = [("87309(a)", "Type A")]
        parsed = _parsed(
            text,
            complaint_id="14-AS-20251209100427",
            findings=findings,
            report_key="new-key-not-stored-yet",
        )
        existing: list[dict[str, Any]] = []
        self.assertIsNone(ca_find_duplicate(parsed, existing))
        existing.append(
            _stored(
                text,
                inspection_type="complaint",
                complaint_id="14-AS-20251209100427",
                findings=findings,
                source_event_id="older-key-already-stored",
            )
        )
        found = ca_find_duplicate(parsed, existing)
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found[0], "R2_legacy_identity")

    def test_inspection_already_exists_with_a_fake_cursor(self) -> None:
        """The SQL path skips an R3 copy and still inserts a second complaint. No database."""
        skip_case = _case("ca_crosstype_copy_1")
        insert_case = _case("ca_studio_royale_second_complaint")

        insert_conn = _Conn(_flatten(insert_case["existing"]))
        self.assertFalse(
            ingest.inspection_already_exists(insert_conn, "fac", insert_case["new"])
        )
        self.assertIsNone(ingest._dedupe_skip_rule.name)

        skip_conn = _Conn(_flatten(skip_case["existing"]))
        self.assertTrue(
            ingest.inspection_already_exists(skip_conn, "fac", skip_case["new"])
        )
        self.assertEqual(ingest._dedupe_skip_rule.name, "R3_same_day_same_text")
        joined = "\n".join(skip_conn.cursor_obj.statements)
        self.assertIn("complaint_id IS NOT DISTINCT FROM %s", joined)
        self.assertIn("d.class", joined)
        self.assertEqual(sum("d.class" in sql for sql in skip_conn.cursor_obj.statements), 1)

    def test_legacy_identity_sql_is_unchanged(self) -> None:
        """R2 stays the facility, date, type, and complaint predicate that is already on main."""
        source = inspect.getsource(ingest.inspection_already_exists)
        self.assertIn(
            "AND COALESCE(inspection_type, '') = COALESCE(%s, '')",
            source,
        )
        self.assertIn("AND complaint_id IS NOT DISTINCT FROM %s", source)


if __name__ == "__main__":
    unittest.main()
