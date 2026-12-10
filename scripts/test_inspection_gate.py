#!/usr/bin/env python3
"""Inspection-gate parsers for Washington, Illinois, Utah, Colorado, and Pennsylvania.

A live page is indexed only when one inspection has a date, a source URL, and
a citation count. Zero is a real count. A file we could not read is not zero,
and a lookup page is not a survey document.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "scrapers" / "fixtures" / "gate"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scrapers.backfill_co_inspection_gate import (
    COPY_EVENT_ID_SQL,
    DUPLICATE_EVENT_ID_SQL,
    abort_if_duplicate_event_ids,
    document_url_for_cdphe_event,
    duplicate_agency_event_ids,
    source_event_id_to_store,
)
from scrapers.recount_wa_citation_counts import APPLY_SQL, update_from_clause
from scrapers.backfill_il_inspection_gate import is_document_url
from scrapers.backfill_pa_inspection_gate import citation_count_for_survey, pa_match_key
from scrapers.il_foia_parse import citation_count_from_tags, parse_citations
from scrapers.ut_ccl_inspections_scraper import ccl_facility_url, external_id_to_ccl_id
from scrapers.wa_report_parse import (
    license_in_pdf_url,
    parse_wa_report,
    posted_month_date,
    same_license,
)


def _text(name: str) -> str:
    return (FIXTURES / name).read_text()


class WashingtonReportTests(unittest.TestCase):
    def test_statement_of_deficiencies_counts_cited_rules_and_matches_the_roster_license(self) -> None:
        """Five distinct not-met WAC rules are five citations. The roster stores the same license with leading zeros."""
        report = parse_wa_report(_text("wa_blue_haven_sod.txt"))
        self.assertEqual(report.citation_count, 5)
        self.assertEqual(report.inspection_date, date(2025, 9, 4))
        self.assertTrue(same_license("0000754592", report.license_digits))
        self.assertEqual(
            [code for code, _title in report.citations],
            [
                "WAC 388-76-10350",
                "WAC 388-76-10355",
                "WAC 388-76-10365",
                "WAC 388-76-10198",
                "WAC 388-76-10485",
            ],
        )
        url = (
            "https://www.dshs.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754592/"
            "inspections/2025/R%20Blue%20Haven.pdf"
        )
        self.assertTrue(same_license("0000754592", license_in_pdf_url(url)))

    def test_asis_counts_distinct_rules_when_one_rule_has_two_not_met_lines(self) -> None:
        """Asis repeats a not-met line inside 388-76-10165. That is still one row.

        The next heading is WAC 388-112A-0200, and it has its own not-met block,
        so it is its own requirement. A cross-reference to 388-76-10161 inside
        the 10165 block is not a second copy of that rule.
        """
        report = parse_wa_report(_text("wa_asis_repeated_line.txt"))
        self.assertEqual(report.inspection_date, date(2023, 10, 5))
        self.assertTrue(same_license("0000754652", report.license_digits))
        self.assertEqual(report.citation_count, 3)
        self.assertEqual(
            [code for code, _title in report.citations],
            ["WAC 388-76-10165", "WAC 388-112A-0200", "WAC 388-76-10161"],
        )
        self.assertEqual(len(report.citations), len({code for code, _title in report.citations}))

    def test_blue_orchid_counts_a_restated_rule_once(self) -> None:
        """Blue Orchid on 2025-05-20 stored 15 because 10135 and 10475 were each written twice. The citation rows are the 13 distinct codes. This excerpt is those two rules, and the count is 2."""
        report = parse_wa_report(_text("wa_blue_orchid_repeated_rule.txt"))
        self.assertEqual(report.inspection_date, date(2025, 5, 20))
        self.assertTrue(same_license("0000757030", report.license_digits))
        self.assertEqual(report.citation_count, 2)
        self.assertEqual(
            [code for code, _title in report.citations],
            ["WAC 388-76-10135", "WAC 388-76-10475"],
        )

    def test_consultation_that_was_not_cited_is_zero(self) -> None:
        """Anchor of Hope's letter names a WAC under Consultation and says it was not cited."""
        report = parse_wa_report(_text("wa_anchor_consultation.txt"))
        self.assertEqual(report.citation_count, 0)
        self.assertEqual(report.citations, ())
        self.assertEqual(report.inspection_date, date(2024, 9, 24))
        self.assertTrue(same_license("0000753122", report.license_digits))

    def test_unreadable_scan_is_not_stored_as_zero(self) -> None:
        """Locator boilerplate is the only text. A guessed zero would publish a clean inspection."""
        report = parse_wa_report(_text("wa_unreadable_boilerplate.txt"))
        self.assertIsNone(report.citation_count)
        self.assertIsNone(report.inspection_date)

    def test_a_different_license_in_the_pdf_folder_does_not_match(self) -> None:
        self.assertFalse(same_license("0000754592", "753122"))
        self.assertEqual(posted_month_date("2025-10"), date(2025, 10, 1))


class IllinoisTagTests(unittest.TestCase):
    def test_no_violation_cells_are_zero_and_a_blank_cell_is_unknown(self) -> None:
        """IDPH writes none, No Violations, and NONE. An empty cell does not mean a clean visit."""
        tags = json.loads(_text("il_tags.json"))
        for key in ("none", "no_violations", "none_period", "dash_no_violations"):
            self.assertEqual(citation_count_from_tags(tags[key], "00120001"), 0, key)
        self.assertIsNone(citation_count_from_tags(tags["blank"], "00120001"))

    def test_a_no_violation_line_does_not_erase_the_cited_rules(self) -> None:
        """The old parser dropped the whole cell when any line said no violations."""
        tags = json.loads(_text("il_tags.json"))
        citations = parse_citations(tags["mixed_none_and_rules"], "00120001")
        codes = [item["code"] for item in citations]
        self.assertIn("295.2050", codes)
        self.assertIn("295.4010", codes)
        self.assertIn("295.4060", codes)
        self.assertIn("295.6000", codes)
        self.assertGreaterEqual(citation_count_from_tags(tags["mixed_none_and_rules"], "00120001") or 0, 4)
        self.assertEqual(citation_count_from_tags(tags["one_rule"], "00120001"), 1)

    def test_the_lookup_shell_is_not_a_survey_document(self) -> None:
        shell = "https://llcs.dph.illinois.gov/s/?language=en_US#license=00117480"
        self.assertFalse(is_document_url(shell))
        self.assertFalse(is_document_url(""))
        self.assertTrue(
            is_document_url(
                "https://www.dshs.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754592/inspections/2025/report.pdf"
            )
        )


class UtahMatchTests(unittest.TestCase):
    def test_arcgis_id_number_is_the_public_facility_page(self) -> None:
        """license_number is empty. F23-106488 is the API idNumber, and 106488 is the CCL id."""
        rows = json.loads(_text("ut_external_ids.json"))
        for row in rows:
            self.assertIsNone(row["license_number"])
            ccl_id = external_id_to_ccl_id(row["external_id"])
            self.assertEqual(ccl_id, row["ccl_id"])
            self.assertEqual(ccl_facility_url(ccl_id or 0), f"https://provider.dlbc.utah.gov/ccl/facilities#{row['ccl_id']}")


class ColoradoEventTests(unittest.TestCase):
    def test_a_records_event_id_is_not_turned_into_a_url(self) -> None:
        """23T231|M5T211|complaint is the workbook key. The tableau search is not that event's address."""
        event = json.loads(_text("co_event.json"))
        self.assertEqual(event["total_deficiency_count"], 0)
        self.assertEqual(event["source_url"], "")
        self.assertIsNone(document_url_for_cdphe_event(event["event_id"]))
        self.assertIsNone(document_url_for_cdphe_event(event["event_key"]))

    def test_rule_sets_that_share_an_event_id_store_distinct_keys(self) -> None:
        """One visit split by rule set shares co_event_id. The unique index is (source_agency, source_event_id), so the stored value is co_event_key."""
        shared = "035H13"
        rows = [
            {"co_event_id": shared, "co_event_key": "23033N|035H13|AL18"},
            {"co_event_id": shared, "co_event_key": "23033N|035H13|OONO"},
        ]
        self.assertEqual(rows[0]["co_event_id"], rows[1]["co_event_id"])
        stored = [source_event_id_to_store(row) for row in rows]
        self.assertEqual(stored, ["23033N|035H13|AL18", "23033N|035H13|OONO"])
        self.assertEqual(len(set(stored)), len(stored))
        self.assertEqual(duplicate_agency_event_ids([("CO-CDPHE", value) for value in stored if value]), [])
        self.assertIn("raw_data->>'co_event_key'", COPY_EVENT_ID_SQL)
        self.assertIn("source_event_id IS NULL", COPY_EVENT_ID_SQL)
        self.assertNotIn("co_event_id", COPY_EVENT_ID_SQL)

    def test_a_repeated_event_key_is_reported_before_any_write(self) -> None:
        """The dry-run check refuses a (source_agency, source_event_id) that would land twice."""
        pairs = [
            ("CO-CDPHE", "23033N|035H13|AL18"),
            ("CO-CDPHE", "23033N|035H13|AL18"),
        ]
        self.assertEqual(
            duplicate_agency_event_ids(pairs),
            [("CO-CDPHE", "23033N|035H13|AL18", 2)],
        )
        self.assertIn("HAVING count(*) > 1", DUPLICATE_EVENT_ID_SQL)
        with self.assertRaises(SystemExit) as raised:
            abort_if_duplicate_event_ids(pairs)
        self.assertIn("not unique", str(raised.exception))


class WashingtonRecountSqlTests(unittest.TestCase):
    def test_apply_updates_distinct_codes_without_naming_the_target_inside_from(self) -> None:
        """Postgres rejects a FROM join on i.facility_id because the row being updated is not in scope there. The match belongs in WHERE, and a blank code does not zero a stored count."""
        from_clause = update_from_clause(APPLY_SQL)
        self.assertNotIn("i.facility_id", from_clause)
        self.assertNotIn("i.id", from_clause)
        self.assertIn("f.id = i.facility_id", APPLY_SQL)

        connection = sqlite3.connect(":memory:")
        connection.executescript(
            """
            CREATE TABLE facilities (id TEXT, state_code TEXT);
            CREATE TABLE inspections (id TEXT, facility_id TEXT, total_deficiency_count INT);
            CREATE TABLE deficiencies (inspection_id TEXT, code TEXT);
            INSERT INTO facilities VALUES ('wa-home', 'WA'), ('or-home', 'OR');
            INSERT INTO inspections VALUES
                ('repeated', 'wa-home', 15),
                ('blank-code', 'wa-home', 4),
                ('other-state', 'or-home', 9);
            INSERT INTO deficiencies VALUES
                ('repeated', 'WAC 388-76-10135'),
                ('repeated', 'WAC 388-76-10135'),
                ('repeated', 'WAC 388-76-10475'),
                ('blank-code', ''),
                ('other-state', 'WAC 411-054-0000');
            """
        )
        connection.execute(APPLY_SQL)
        stored = dict(connection.execute("SELECT id, total_deficiency_count FROM inspections"))
        self.assertEqual(stored["repeated"], 2)
        self.assertEqual(stored["blank-code"], 4)
        self.assertEqual(stored["other-state"], 9)


class PennsylvaniaMatchTests(unittest.TestCase):
    def test_f_tag_rows_are_the_count_and_the_ccn_is_the_match(self) -> None:
        """CMS survey 395045 on 2026-02-26 has three F-tags and no Pennsylvania license number."""
        survey = json.loads(_text("pa_cms_survey.json"))
        self.assertIsNone(survey["license_number"])
        self.assertEqual(pa_match_key(survey["cms_ccn"], survey["license_number"]), ("cms_ccn", "395045"))
        self.assertEqual(citation_count_for_survey(survey["codes"]), 3)


if __name__ == "__main__":
    unittest.main()
