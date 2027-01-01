#!/usr/bin/env python3
"""Inspection-gate parsers for Washington, Illinois, Utah, Colorado, and Pennsylvania.

A live page is indexed only when one inspection has a date, a source URL, and
a citation count. Zero is a real count. A file we could not read is not zero,
and a lookup page is not a survey document.
"""

from __future__ import annotations

import io
import json
import sqlite3
import sys
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest import mock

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
from scrapers.recount_wa_citation_counts import APPLY_SQL, LIST_SQL, main, update_from_clause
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

    def test_blue_orchid_counts_each_printed_heading(self) -> None:
        """Blue Orchid restates 388-76-10135 with its own finding. That second heading is its own row.

        The excerpt is three printed headings: 10135, 10475, and 10135 again.
        The stored count of 15 on the full letter is 15 headings.
        """
        report = parse_wa_report(_text("wa_blue_orchid_repeated_rule.txt"))
        self.assertEqual(report.inspection_date, date(2025, 5, 20))
        self.assertTrue(same_license("0000757030", report.license_digits))
        self.assertEqual(report.citation_count, 3)
        self.assertEqual(
            [code for code, _title in report.citations],
            ["WAC 388-76-10135", "WAC 388-76-10475", "WAC 388-76-10135"],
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
        # The complaint-number line "20031, 200769, 200685:" is not a fifth citation.
        self.assertEqual(citation_count_from_tags(tags["mixed_none_and_rules"], "00120001"), 4)
        self.assertEqual(citation_count_from_tags(tags["one_rule"], "00120001"), 1)

    def test_real_idph_cells_count_one_citation_per_named_rule(self) -> None:
        """Counts a person gets by reading each real FOIA cell (December 2026).

        The old parser counted complaint numbers, COI/FRI headers and notes as
        citations, so visits the state marked "none" showed citations on the
        site, and a line naming two rules counted once.
        """
        tags = json.loads(_text("il_tags_real.json"))
        expected = {
            "referred_not_investigated": 0,
            "fri_coi_all_none": 0,
            "ids_then_none": 0,
            "none_with_email_note": 0,
            "seven_rules_with_ca_note": 7,
            "two_rules_one_line_type_before": 2,
            "dotted_runs_and_see_above": 5,
            "see_above_repeats_once": 3,
            "bare_section_with_tier": 1,
            "ti_typo_for_t1": 1,
            "v_marks_one": 1,
            "v_marks_four": 4,
            "v_marks_repeat_across_complaints": 2,
            "dash_list_with_tiers": 5,
            "dash_single_with_tier": 1,
            "dash_pair_no_tier": 2,
            "no_deficiencies_written": 0,
            "no_tags_written": 0,
            "type_words_and_sod_change": 3,
            "section_not_ending_in_zero": 2,
            "removed_per_review": 3,
            "type_hash": 3,
            "ca_removed_keeps_violation": 4,
            "zero_no_def": 0,
            "zero_nv": 0,
            "zero_typo_voilations": 0,
            "zero_unsub_notags": 0,
            "zero_wrong_facility": 0,
            "zero_not_al": 0,
            "zero_no_findings_no_fine": 0,
            "comma_after_bare_section": 1,
            "gv_then_section_comma": 1,
            "tier_glued_to_section": 1,
            "dot_after_word": 1,
            "space_list": 4,
            "comma_list": 3,
            "three_digit_section": 1,
            "three_digit_dotted": 1,
            "technical_infraction_one": 1,
            "technical_infraction_with_others": 3,
            "bare_removed_marker": 2,
        }
        for key, count in expected.items():
            self.assertEqual(citation_count_from_tags(tags[key], "00170000"), count, key)
        # These cells name no rule and do not say none. Unknown, never clean.
        for key in (
            "unknown_bare_complaint",
            "unknown_see_above",
            "unknown_substantiated_no_fines",
            "unknown_type_without_rule",
        ):
            self.assertIsNone(citation_count_from_tags(tags[key], "00170000"), key)

    def test_a_cell_without_a_rule_or_a_none_line_is_unknown(self) -> None:
        """A note such as SEE ATTACHED must not read as a clean visit."""
        self.assertIsNone(citation_count_from_tags("SEE ATTACHED_x000D_\nCOI", "00170000"))

    def test_tier_reads_before_or_after_the_rule_and_follows_a_change(self) -> None:
        tags = json.loads(_text("il_tags_real.json"))
        by_code = {c["code"]: c for c in parse_citations(tags["two_rules_one_line_type_before"], "v")}
        self.assertEqual(by_code["295.4010"]["state_severity_raw"], "Type 2")
        self.assertEqual(by_code["295.4060"]["state_severity_raw"], "Type 2")
        changed = {c["code"]: c for c in parse_citations(tags["see_above_repeats_once"], "v")}
        # "-T1-$2000 **CA changed to T2 with $500 fine"
        self.assertEqual(changed["295.4010"]["state_severity_raw"], "Type 2")
        typed = {c["code"]: c for c in parse_citations(tags["type_before_mixed_parts"], "v")}
        self.assertEqual(typed["296.6000"]["state_severity_raw"], "Type 2")
        self.assertEqual(typed["295.6010"]["state_severity_raw"], "Type 3")
        dashed = {c["code"]: c for c in parse_citations(tags["dash_list_with_tiers"], "v")}
        self.assertEqual(dashed["295.4010"]["state_severity_raw"], "Type 2")
        self.assertEqual(dashed["295.7000"]["state_severity_raw"], "Type 3")
        words = {c["code"]: c for c in parse_citations(tags["type_words_and_sod_change"], "v")}
        # "Type One: 295.6000 ... SOD change T3": the change is the final tier.
        self.assertEqual(words["295.6000"]["state_severity_raw"], "Type 3")
        self.assertEqual(words["295.4000"]["state_severity_raw"], "Type 3")
        hashed = {c["code"]: c for c in parse_citations(tags["type_hash"], "v")}
        self.assertEqual(hashed["295.1100"]["state_severity_raw"], "Type 2")
        self.assertEqual(hashed["295.4010"]["state_severity_raw"], "Type 1")

    def _levels(self, key: str) -> dict[str, str | None]:
        tags = json.loads(_text("il_tags_real.json"))
        return {c["code"].removeprefix("295."): c["state_severity_raw"] for c in parse_citations(tags[key], "v")}

    def test_a_level_on_its_own_line_covers_the_rules_under_it(self) -> None:
        """IDPH writes "Type 1 Violations:" once and lists the rules below it.
        Read line by line, a Type 1 citation showed on the home's page with no
        level (Summit of Uptown, 2025-10-16)."""
        t1, t2, t3, gv = "Type 1", "Type 2", "Type 3", "General Violation"
        cases = {
            "heading_after_coi": {"2000": t1, "4060": t1},
            "heading_two_levels": {"4010": t1, "6000": t1, "2050": t3},
            "heading_general_word": {"4060": t1, "4020": t1, "9005": gv},
            "heading_with_first_rule": {"2000": t1, "4060": t1, "9040": t1, "9000": t2, "1100": t3},
            # A technical infraction has no level. A rule's own level wins.
            "heading_technical_then_levels": {"4000": None, "4020": t1, "4060": gv, "6000": gv, "6010": t1},
            "heading_all_t2": {"4060": t2, "4010": t2, "6000": t2, "6010": t2},
            "heading_mistyped_rule": {"4060": t2},
            "level_after_the_list": {"4010": gv, "6000": gv, "6010": gv},
        }
        for key, expected in cases.items():
            self.assertEqual(self._levels(key), expected, key)

    def test_every_spelling_of_a_level_beside_a_rule_is_read(self) -> None:
        t1, t2, t3, gv = "Type 1", "Type 2", "Type 3", "General Violation"
        cases = {
            "inline_spellings_1": {"2040": t1, "3000": t1, "4010": gv, "6010": t3, "9000": t1},
            "inline_t1v": {"2040": t1, "3000": t1, "4000": t3, "4010": t3, "4060": gv, "8000": gv},
            "inline_t1_repeat": {"2050": t1, "4010": t1, "4060": t1},
            "inline_underscore": {"3000": t1, "4010": t1, "6000": t1, "6010": t1, "9000": t1},
            "inline_t_dash_2": {"6000": t2},
            "inline_ty2": {"6000": t2},
            "inline_general": {"4060": gv, "6000": gv, "6010": gv},
            "dash_type_dotted": {"4010": t1, "6000": t2},
            "dash_type_dotted_list": {"6000": t2, "8000": t3},
        }
        for key, expected in cases.items():
            self.assertEqual(self._levels(key), expected, key)

    def test_a_level_after_the_rules_needs_one_unbroken_list(self) -> None:
        # Constructed cells, not from the FOIA file.
        def levels(cell: str) -> list[str | None]:
            return [c["state_severity_raw"] for c in parse_citations(cell.replace(" / ", "_x000D_\n"), "v")]

        self.assertEqual(levels("295.4010 / 295.6000 / gv"), ["General Violation"] * 2)
        self.assertEqual(levels("295.4010 / SEE EMAIL / 295.6000 / gv"), [None, None])
        self.assertEqual(levels("295.4010 T1 / 295.6000 / gv"), ["Type 1", None])
        self.assertEqual(levels("Type 1 / 295.9040 - SOD Removed / Type 2"), [None])

    def test_a_bare_rule_counts_with_every_spelling_of_a_level(self) -> None:
        # Constructed cells. Without "295." a rule counts only beside a level.
        for cell in ("6000T-2-$500", "6000 Typ2", "6000-T2V-$500", "6000 Ty2"):
            found = [(c["code"], c["state_severity_raw"]) for c in parse_citations(cell, "v")]
            self.assertEqual(found, [("295.6000", "Type 2")], cell)

    def test_an_unclear_level_stays_empty(self) -> None:
        """A level on a named home's page has to be one the state wrote."""
        t1, gv = "Type 1", "General Violation"
        cases = {
            # "Level Two" is not a term in the rule, and it ends the Type 1 list.
            "heading_level_two": {"4000": t1, "2000": t1, "6000": t1, "400": t1, "6010": None, "4050": None},
            "level_1_wording": {"4010": t1, "4060": None, "6000": None},
            "heading_sod_removed": {"6000": t1, "6010": t1, "9040": None},
            # A level beside the rule stays when the note follows it.
            "sod_removed_own_level": {"4010": t1, "6000": t1, "6010": t1},
            "general_then_ca_review": {"6000": t1, "6010": None},
            "plain_violation": {"4000": None, "4020": gv, "6000": gv},
        }
        for key, expected in cases.items():
            self.assertEqual(self._levels(key), expected, key)

    def test_a_withdrawn_citation_is_left_out_but_a_dropped_fine_is_not(self) -> None:
        # Constructed cells, not from the FOIA file.
        withdrawn = "Violation 295.6000 $2000.00 - Removed per PSA review_x000D_\nViolation 295.4010 $500.00"
        self.assertEqual([c["code"] for c in parse_citations(withdrawn, "v")], ["295.4010"])
        fine_dropped = ".2010 b)c)-GV-$500 **CA removed as resident still resides"
        self.assertEqual([c["code"] for c in parse_citations(fine_dropped, "v")], ["295.2010"])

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
            self.assertEqual(ccl_facility_url(ccl_id or 0), f"https://ccl.utah.gov/facility/{row['ccl_id']}")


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


def _sqlite_list_sql() -> str:
    """LIST_SQL on SQLite: drop Postgres ::text casts and use trim for btrim."""
    return LIST_SQL.replace("::text", "").replace("btrim", "trim")


_RECOUNT_SCHEMA = """
CREATE TABLE facilities (
    id TEXT, state_code TEXT, license_number TEXT, name TEXT
);
CREATE TABLE inspections (
    id TEXT, facility_id TEXT, total_deficiency_count INT, inspection_date TEXT
);
CREATE TABLE deficiencies (inspection_id TEXT, code TEXT);
"""


def _recount_db() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.executescript(_RECOUNT_SCHEMA)
    return connection


class WashingtonRecountSqlTests(unittest.TestCase):
    """The stored count is the number of citation rows, including a repeated heading."""

    def setUp(self) -> None:
        from_clause = update_from_clause(APPLY_SQL)
        self.assertNotIn("i.facility_id", from_clause)
        self.assertNotIn("i.id", from_clause)
        self.assertIn("f.id = i.facility_id", APPLY_SQL)

    def _seed_home(self, connection: sqlite3.Connection, facility_id: str, state: str) -> None:
        connection.execute(
            "INSERT INTO facilities VALUES (?, ?, ?, ?)",
            (facility_id, state, facility_id, facility_id),
        )

    def _seed_rows(
        self,
        connection: sqlite3.Connection,
        inspection_id: str,
        facility_id: str,
        stored: int,
        codes: list[str],
    ) -> None:
        connection.execute(
            "INSERT INTO inspections VALUES (?, ?, ?, ?)",
            (inspection_id, facility_id, stored, "2025-05-20"),
        )
        connection.executemany(
            "INSERT INTO deficiencies VALUES (?, ?)",
            [(inspection_id, code) for code in codes],
        )

    def test_two_legitimate_repeat_rows_are_counted_fb0d2b77_shape(self) -> None:
        """15 rows and 14 codes stay 15. The list query does not offer to change it."""
        codes = [f"WAC 388-78A-{n}" for n in range(2090, 2220, 10)]
        self.assertEqual(len(codes), 13)
        codes.append("WAC 388-78A-2305")
        codes.append("WAC 388-78A-2305")
        connection = _recount_db()
        self._seed_home(connection, "wa-home", "WA")
        self._seed_rows(connection, "fb0d", "wa-home", 15, codes)
        connection.execute(APPLY_SQL)
        stored = connection.execute(
            "SELECT total_deficiency_count FROM inspections WHERE id = 'fb0d'"
        ).fetchone()[0]
        self.assertEqual(stored, 15)
        listed = [row[0] for row in connection.execute(_sqlite_list_sql())]
        self.assertNotIn("fb0d", listed)

    def test_three_repeat_rows_are_counted_9787b3b6_shape(self) -> None:
        """11 rows, with one code printed three times, stay 11."""
        codes = [f"WAC 388-78A-{n}" for n in range(2090, 2170, 10)]
        self.assertEqual(len(codes), 8)
        codes.extend(["WAC 388-78A-2474", "WAC 388-78A-2474", "WAC 388-78A-2474"])
        connection = _recount_db()
        self._seed_home(connection, "wa-home", "WA")
        self._seed_rows(connection, "9787", "wa-home", 11, codes)
        connection.execute(APPLY_SQL)
        stored = connection.execute(
            "SELECT total_deficiency_count FROM inspections WHERE id = '9787'"
        ).fetchone()[0]
        self.assertEqual(stored, 11)

    def test_apply_raises_a_count_that_is_too_low_by_rows(self) -> None:
        """A stored 14 with 15 rows becomes 15, and a stored 16 with 15 rows becomes 15."""
        codes = ["WAC 388-78A-2305", "WAC 388-78A-2305"] + [
            f"WAC 388-78A-{n}" for n in range(2090, 2220, 10)
        ]
        self.assertEqual(len(codes), 15)
        connection = _recount_db()
        self._seed_home(connection, "wa-home", "WA")
        self._seed_rows(connection, "low", "wa-home", 14, codes)
        self._seed_rows(connection, "high", "wa-home", 16, codes)
        connection.execute(APPLY_SQL)
        stored = dict(connection.execute("SELECT id, total_deficiency_count FROM inspections"))
        self.assertEqual(stored["low"], 15)
        self.assertEqual(stored["high"], 15)

    def test_blank_codes_other_states_and_no_rows_are_untouched(self) -> None:
        """A blank code, another state, and a stored count with no rows are left alone."""
        connection = _recount_db()
        self._seed_home(connection, "wa-home", "WA")
        self._seed_home(connection, "or-home", "OR")
        self._seed_rows(connection, "blank-code", "wa-home", 4, ["", " "])
        self._seed_rows(connection, "other-state", "or-home", 9, ["WAC 411-054-0000"])
        connection.execute(
            "INSERT INTO inspections VALUES ('no-rows', 'wa-home', 7, '2025-01-01')"
        )
        connection.execute(APPLY_SQL)
        stored = dict(connection.execute("SELECT id, total_deficiency_count FROM inspections"))
        self.assertEqual(stored["blank-code"], 4)
        self.assertEqual(stored["other-state"], 9)
        self.assertEqual(stored["no-rows"], 7)

    def test_rows_snapshot_accepts_old_and_new_keys(self) -> None:
        """--rows prints a distinct_codes snapshot and a code_rows snapshot, and does not write."""
        path = ROOT / "scripts" / "fixtures" / "wa_recount_rows_snapshot.json"
        buffer = io.StringIO()
        with mock.patch.object(sys, "argv", ["recount_wa_citation_counts.py", "--rows", str(path)]), redirect_stdout(
            buffer
        ):
            main()
        text = buffer.getvalue()
        self.assertIn("No database writes", text)
        self.assertIn("license\tdate\tstored\trows\tname", text)
        self.assertIn("0000757030", text)
        self.assertIn("0000750001", text)
        self.assertIn("15\t14\t", text)
        self.assertIn("9\t11\t", text)

    def test_apply_with_rows_is_refused(self) -> None:
        path = ROOT / "scripts" / "fixtures" / "wa_recount_rows_snapshot.json"
        with mock.patch.object(
            sys, "argv", ["recount_wa_citation_counts.py", "--apply", "--rows", str(path)]
        ):
            with self.assertRaises(SystemExit) as raised:
                main()
        self.assertIn("Refusing --apply with --rows", str(raised.exception))


class PennsylvaniaMatchTests(unittest.TestCase):
    def test_f_tag_rows_are_the_count_and_the_ccn_is_the_match(self) -> None:
        """CMS survey 395045 on 2026-02-26 has three F-tags and no Pennsylvania license number."""
        survey = json.loads(_text("pa_cms_survey.json"))
        self.assertIsNone(survey["license_number"])
        self.assertEqual(pa_match_key(survey["cms_ccn"], survey["license_number"]), ("cms_ccn", "395045"))
        self.assertEqual(citation_count_for_survey(survey["codes"]), 3)


if __name__ == "__main__":
    unittest.main()
