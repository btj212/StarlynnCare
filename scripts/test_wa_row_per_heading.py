#!/usr/bin/env python3
"""One Washington deficiency row per printed WAC heading.

A heading printed again with its own finding is another row. A second
not-met line under the same heading is not. The cover list stays a set.
"""

from __future__ import annotations

import io
import os
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "scrapers" / "fixtures" / "gate"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scrapers.backfill_wa_inspection_gate as gate  # noqa: E402
from scrapers._wa_row_keys import plan_inserts, row_id, row_key_name  # noqa: E402
from scrapers.wa_inspections_ingest import plan_bundle_deficiencies  # noqa: E402
from scrapers.wa_pdf_backfill import planned_deficiency_rows  # noqa: E402
from scrapers.wa_report_parse import (  # noqa: E402
    cross_check_citations,
    ordinals_backed_by_headings,
    parse_wa_report,
    rows_to_store,
    supplement_missing_sections,
)

IID = "00000000-0000-4000-8000-000000000001"
LONG = (
    "Based on record review the home failed to keep the record current. "
    "This failure placed residents at risk."
)
HEAD = (
    "Statement of Deficiencies                License #: 754999      Compliance Determination # 1\n"
    "Plan of Correction                Synthetic Home                  Completion Date\n"
    "Licensee: SYNTHETIC HOME LLC               01/06/2025\n\n"
    "The department completed an inspection of your adult family home on 05/20/2025.\n\n"
)


def block(
    code: str,
    title: str,
    finding: str = LONG,
) -> str:
    return (
        f"WAC {code} {title}. The home must comply.\n(1) Requirement text.\n\n"
        f"This requirement was not met as evidenced by:\n\n{finding}\n\n"
    )


def _finding(number: int) -> str:
    return (
        f"Based on record review finding {number:04d} the home failed to keep the record current. "
        "This failure placed residents at risk of harm."
    )


def _cover(sections: list[str]) -> str:
    listed = " ".join(f"WAC {code}" for code in sections)
    return (
        "The Department found that deficiencies for the following licensing laws and regulations were\n"
        f"corrected:\n{listed}\n\n"
        "The Department staff who did the inspection:\n"
        "Synthetic Surveyor\n"
    )


_FB_CODES = [
    "388-78A-2090",
    "388-78A-2100",
    "388-78A-2110",
    "388-78A-2120",
    "388-78A-2130",
    "388-78A-2140",
    "388-78A-2150",
    "388-78A-2160",
    "388-78A-2170",
    "388-78A-2180",
    "388-78A-2190",
    "388-78A-2200",
    "388-78A-2210",
    "388-78A-2305",
]


_FB_TITLES = [
    "Admission records",
    "Assessment schedule",
    "Negotiated care plan",
    "Resident medications",
    "Food and nutrition",
    "Infection control",
    "Staff orientation",
    "Background checks",
    "Fire safety drill",
    "Resident rights notice",
    "Quality assurance",
    "Tuberculosis screening",
    "Water temperature",
    "Service agreement",
]


def _fb_text() -> str:
    parts = [HEAD]
    for index, code in enumerate(_FB_CODES):
        parts.append(block(code, _FB_TITLES[index], _finding(index + 1)))
    parts.append(block("388-78A-2305", "Service agreement followup", _finding(99)))
    return "".join(parts)


class RowPerHeadingTests(unittest.TestCase):
    def test_blue_orchid_fixture_now_has_three_rows(self) -> None:
        """The restated 10135 heading is a second row. The two findings differ."""
        report = parse_wa_report((FIXTURES / "wa_blue_orchid_repeated_rule.txt").read_text())
        self.assertEqual(report.citation_count, 3)
        self.assertEqual(
            [code for code, _title in report.citations],
            ["WAC 388-76-10135", "WAC 388-76-10475", "WAC 388-76-10135"],
        )
        self.assertEqual(
            [(row.code, row.ordinal) for row in report.rows],
            [
                ("WAC 388-76-10135", 1),
                ("WAC 388-76-10475", 1),
                ("WAC 388-76-10135", 2),
            ],
        )
        self.assertTrue(all(not row.repeat_identical_block for row in report.rows))

    def test_asis_fixture_is_unchanged(self) -> None:
        """A repeated not-met line under one heading is not a new row."""
        report = parse_wa_report((FIXTURES / "wa_asis_repeated_line.txt").read_text())
        self.assertEqual(report.citation_count, 3)
        self.assertEqual(
            [row.ordinal for row in report.rows],
            [1, 1, 1],
        )
        self.assertEqual(
            [row.code for row in report.rows],
            ["WAC 388-76-10165", "WAC 388-112A-0200", "WAC 388-76-10161"],
        )

    def test_fb0d2b77_shape(self) -> None:
        """14 sections, with 2305 printed twice, are 15 rows. The cover list names each section once."""
        text = _fb_text()
        report = parse_wa_report(text)
        self.assertEqual(len(report.rows), 15)
        self.assertEqual(report.citation_count, 15)
        ordinals = {row.code: [] for row in report.rows}
        for row in report.rows:
            ordinals[row.code].append(row.ordinal)
        self.assertEqual(ordinals["WAC 388-78A-2305"], [1, 2])
        for code, values in ordinals.items():
            if code != "WAC 388-78A-2305":
                self.assertEqual(values, [1], code)
        check = cross_check_citations(text + _cover(_FB_CODES))
        self.assertIsNone(check.reason)
        self.assertEqual(len(check.sections or ()), 14)
        self.assertEqual(len(check.rows), 15)

    def test_9787b3b6_shape(self) -> None:
        """2474 printed three times is three rows. Ordinal 3 uses the reference id."""
        others = [
            "388-78A-2090",
            "388-78A-2100",
            "388-78A-2110",
            "388-78A-2120",
            "388-78A-2130",
            "388-78A-2140",
            "388-78A-2150",
            "388-78A-2160",
        ]
        parts = [HEAD, block("388-78A-2474", "Resident care rule", _finding(1))]
        for index, code in enumerate(others):
            parts.append(block(code, "Resident care rule", _finding(index + 2)))
        parts.append(block("388-78A-2474", "Resident care rule", _finding(20)))
        parts.append(block("388-78A-2474", "Resident care rule", _finding(21)))
        report = parse_wa_report("".join(parts))
        self.assertEqual(len(report.rows), 11)
        self.assertEqual(report.citation_count, 11)
        self.assertEqual(
            [row.ordinal for row in report.rows if row.code == "WAC 388-78A-2474"],
            [1, 2, 3],
        )
        self.assertEqual(
            row_id(IID, "WAC 388-78A-2474", 3),
            "5ba29905-dc45-51d9-8a42-7a3237ef952f",
        )

    def test_grouped_headings_then_one_not_met(self) -> None:
        """One not-met line closes every heading since the previous one."""
        grouped = (
            "WAC 388-76-10135 Qualifications Caregiver. The home must comply.\n"
            "WAC 388-76-10475 Medication Log. The home must comply.\n"
            "This requirement was not met as evidenced by:\n"
            "Based on record review the shared finding closed both headings.\n\n"
            "WAC 388-76-10135 Qualifications Caregiver. The home must comply.\n"
            "This requirement was not met as evidenced by:\n"
            "Based on interview the later finding is a different sentence about the record.\n"
        )
        report = parse_wa_report(grouped)
        self.assertEqual(
            [(row.code, row.ordinal) for row in report.rows],
            [
                ("WAC 388-76-10135", 1),
                ("WAC 388-76-10475", 1),
                ("WAC 388-76-10135", 2),
            ],
        )
        closed_together = (
            "WAC 388-76-10135 Qualifications Caregiver. The home must comply.\n"
            "WAC 388-76-10475 Medication Log. The home must comply.\n"
            "This requirement was not met as evidenced by:\n"
            "Based on record review both headings were closed by this one finding.\n"
        )
        pair = parse_wa_report(closed_together)
        self.assertEqual(len(pair.rows), 2)
        self.assertEqual([row.ordinal for row in pair.rows], [1, 1])

    def test_cross_references_and_bare_codes_are_not_headings(self) -> None:
        """A line that starts See WAC, or a code mid-sentence, adds no row."""
        text = (
            "WAC 388-76-10475 Medication Log. The home must keep the log.\n"
            "This requirement was not met as evidenced by the log.\n"
            "See WAC 388-76-10161 for who needs a background check.\n"
            "This requirement was not met as evidenced by the cross reference.\n"
            "The record cites WAC 388-76-10161 in the middle of this sentence.\n"
        )
        report = parse_wa_report(text)
        self.assertEqual([row.code for row in report.rows], ["WAC 388-76-10475"])
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(check.sections, ("388-76-10475",))
        self.assertNotIn("388-76-10161", check.sections or ())

    def test_identical_repeated_block_is_flagged(self) -> None:
        """An exact finding of at least 80 characters flags the later row. A short copy does not."""
        same = block("388-76-10135", "Qualifications Caregiver", LONG) * 2
        report = parse_wa_report(same)
        self.assertEqual(len(report.rows), 2)
        self.assertFalse(report.rows[0].repeat_identical_block)
        self.assertTrue(report.rows[1].repeat_identical_block)
        different = block("388-76-10135", "Qualifications Caregiver", LONG) + block(
            "388-76-10135",
            "Qualifications Caregiver",
            "Based on interview the second finding describes a different missed training record.",
        )
        again = parse_wa_report(different)
        self.assertTrue(all(not row.repeat_identical_block for row in again.rows))
        short = block("388-76-10135", "Qualifications Caregiver", "Note.") * 2
        brief = parse_wa_report(short)
        self.assertEqual(len(brief.rows), 2)
        self.assertTrue(all(not row.repeat_identical_block for row in brief.rows))

    def test_cover_list_is_still_a_set(self) -> None:
        """The cover names each section once. A repeated heading does not make the sets disagree."""
        body = (
            block("388-76-10135", "Qualifications Caregiver", _finding(1))
            + block("388-76-10475", "Medication Log", _finding(2))
            + block("388-76-10135", "Qualifications Caregiver", _finding(3))
        )
        matched = cross_check_citations(body + _cover(["388-76-10135", "388-76-10475"]))
        self.assertIsNone(matched.reason)
        self.assertEqual(matched.sections, ("388-76-10135", "388-76-10475"))
        self.assertEqual(len(matched.rows), 3)
        mismatched = cross_check_citations(
            body + _cover(["388-76-10135", "388-76-10475", "388-76-10161"])
        )
        self.assertEqual(mismatched.reason, "citation_count_mismatch")
        # The mismatch is not stored. The rows stay so a second read can
        # keep the repeated heading's ordinal instead of rebuilding it as 1.
        repeated = [row.ordinal for row in mismatched.rows if row.code == "WAC 388-76-10135"]
        self.assertEqual(repeated, [1, 2])

    def test_row_keys(self) -> None:
        self.assertEqual(
            row_id(IID, "WAC 388-78A-2305", 1),
            "63707977-ebb7-51c9-a1cc-2d5276a9da5e",
        )
        self.assertEqual(
            row_id(IID, "WAC 388-78A-2305", 2),
            "3d6dd4bf-90e3-5cda-8839-c69038db0f4d",
        )
        self.assertEqual(
            row_id(IID, "WAC 388-78A-2474", 3),
            "5ba29905-dc45-51d9-8a42-7a3237ef952f",
        )
        with self.assertRaises(ValueError):
            row_key_name(IID, "WAC 388-78A-2305", 0)
        first = row_key_name(IID, "WAC 388-78A-2305", 1)
        self.assertEqual(first, f"wa332:{IID}:WAC 388-78A-2305")
        self.assertFalse(first.endswith(":1"))
        self.assertTrue(row_key_name(IID, "WAC 388-78A-2305", 2).endswith(":2"))

    def test_plan_inserts_is_idempotent(self) -> None:
        """Only the ordinal that is not stored yet is inserted. A second plan is empty."""
        report = parse_wa_report(_fb_text())
        rows = [(row.code, row.title, row.ordinal) for row in report.rows]
        self.assertEqual(len(rows), 15)
        existing = {row.code: 1 for row in report.rows}
        planned = plan_inserts(IID, rows, existing)
        self.assertEqual(len(planned), 1)
        self.assertEqual(planned[0]["ordinal"], 2)
        self.assertEqual(planned[0]["code"], "WAC 388-78A-2305")
        self.assertEqual(planned[0]["id"], row_id(IID, "WAC 388-78A-2305", 2))
        existing["WAC 388-78A-2305"] = 2
        self.assertEqual(plan_inserts(IID, rows, existing), [])
        fresh = plan_inserts(IID, rows, {})
        self.assertEqual(len(fresh), 15)
        self.assertEqual(len({item["id"] for item in fresh}), 15)
        stored: dict[str, int] = {}
        for item in fresh:
            code = str(item["code"])
            stored[code] = stored.get(code, 0) + 1
        self.assertEqual(plan_inserts(IID, rows, stored), [])

    def test_apply_plan_never_deletes_and_is_idempotent(self) -> None:
        """Inserts use an explicit id and ON CONFLICT. A second run inserts nothing."""
        report = parse_wa_report(_fb_text())
        state = {row.code: 1 for row in report.rows}
        calls: list[tuple[str, object]] = []

        class _Cur:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def execute(self, sql, params=None):
                calls.append((sql, params))
                compact = " ".join(sql.split()).upper()
                self._row = None
                if "FROM FACILITIES" in compact:
                    self._row = ("fac-1",)
                elif compact.startswith("SELECT") and "FROM INSPECTIONS" in compact:
                    self._row = (IID,)
                elif "COUNT(*)" in compact and "DEFICIENCIES" in compact:
                    code = params[1]
                    self._row = (state.get(code, 0),)
                elif "INSERT INTO DEFICIENCIES" in compact:
                    state[params[2]] = state.get(params[2], 0) + 1

            def fetchone(self):
                return self._row

        class _Conn:
            def cursor(self):
                return _Cur()

            def commit(self):
                return None

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        fake = types.ModuleType("psycopg")
        fake.connect = lambda *args, **kwargs: _Conn()  # type: ignore[attr-defined]
        item = {
            "license_number": "754999",
            "inspection_date": "2025-05-20",
            "citation_count": 15,
            "source_url": "https://example.test/report.pdf",
            "doc_type": "inspection",
            "date_source": "report",
            "citations": [
                {"code": row.code, "description": row.title, "ordinal": row.ordinal}
                for row in report.rows
            ],
        }
        previous = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = "offline"
        real = sys.modules.get("psycopg")
        sys.modules["psycopg"] = fake
        try:
            with redirect_stdout(io.StringIO()):
                gate.apply_plan([item])
            self._assert_inserts(calls, 1)
            calls.clear()
            with redirect_stdout(io.StringIO()):
                gate.apply_plan([item])
            self._assert_inserts(calls, 0)
        finally:
            if real is None:
                sys.modules.pop("psycopg", None)
            else:
                sys.modules["psycopg"] = real
            if previous is None:
                os.environ.pop("DATABASE_URL", None)
            else:
                os.environ["DATABASE_URL"] = previous

    def _assert_inserts(self, calls: list[tuple[str, object]], expected: int) -> None:
        inserts = []
        for sql, params in calls:
            compact = " ".join(sql.split()).lower()
            self.assertNotIn("delete", compact)
            self.assertNotIn("truncate", compact)
            if "insert into deficiencies" in compact:
                inserts.append((compact, params))
                self.assertIn("on conflict (id) do nothing", compact)
                self.assertNotIn("gen_random_uuid", compact)
                self.assertIsInstance(params, tuple)
                self.assertEqual(params[0], row_id(IID, "WAC 388-78A-2305", 2))
        self.assertEqual(len(inserts), expected)

    def test_backfill_omits_identical_block(self) -> None:
        """A duplicated page is left out of the stored rows. The visit is kept.

        Bright View's scan repeats a page. Skipping the whole report dropped
        a real seven-citation visit. The duplicate row is the part left out.
        """
        text = HEAD + block("388-76-10135", "Qualifications Caregiver", LONG) * 2
        gate.skipped.clear()
        dest = Path(tempfile.mkdtemp()) / "letter.pdf"
        dest.write_bytes(b"%PDF-1.4 synthetic\n")
        wrapped = gate.PdfRead(text, "text", None, page_count=2, pdf_path=str(dest))
        url = "https://example.test/RCSForms/AF/754999/inspections/2025/letter.pdf"
        with mock.patch.object(gate, "download", return_value=(dest, None)), mock.patch.object(
            gate, "pdf_text", return_value=wrapped
        ):
            found, reason = gate.read_report_result(
                {
                    "license_number": "754999",
                    "source_url": url,
                    "doc_type": "inspection",
                    "posted_month": "2025-05",
                }
            )
        self.assertIsNone(reason)
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["citation_count"], 1)
        self.assertEqual([item["code"] for item in found["citations"]], ["WAC 388-76-10135"])
        self.assertEqual(found["citations"][0]["ordinal"], 1)


class SupplementOrdinalTests(unittest.TestCase):
    """A second OCR read must not rebuild a repeated heading as ordinal 1."""

    def test_supplement_keeps_a_repeated_heading_ordinal(self) -> None:
        body = (
            block("388-76-10135", "Qualifications Caregiver", _finding(1))
            + block("388-76-10475", "Medication Log", _finding(2))
            + block("388-76-10135", "Qualifications Caregiver", _finding(3))
        )
        primary = cross_check_citations(
            body + _cover(["388-76-10135", "388-76-10475", "388-76-10161"])
        )
        self.assertEqual(primary.reason, "citation_count_mismatch")
        extra = block("388-76-10161", "Background checks Who is required to have", _finding(4))
        combined = supplement_missing_sections(primary, extra)
        self.assertIsNone(combined.reason)
        repeated = [row.ordinal for row in combined.rows if row.code == "WAC 388-76-10135"]
        self.assertEqual(repeated, [1, 2])
        added = [row for row in combined.rows if row.code == "WAC 388-76-10161"]
        self.assertEqual([row.ordinal for row in added], [1])


class Fix3CountTests(unittest.TestCase):
    """Parser counts on the text of four public DSHS reports, checked 2026-12-15.

    The files are the pdfplumber text of the PDFs posted for these
    inspections. The network is not used. A duplicated fax page is not a
    row. WAC 246-215 is a heading even though it is not a 388 section.
    """

    FIXTURES = ROOT / "scripts" / "fixtures" / "wa_row_counts"

    def _stored(self, name: str) -> list[str]:
        text = (self.FIXTURES / name).read_text(encoding="utf-8")
        report = parse_wa_report(text)
        self.assertIsNotNone(report.citation_count)
        return [row.code for row in rows_to_store(report.rows)]

    def test_68d6fbb3_is_five_and_matches_the_live_codes(self) -> None:
        codes = self._stored("68d6fbb3.txt")
        self.assertEqual(
            sorted(codes),
            [
                "WAC 388-112A-0080",
                "WAC 388-112A-0105",
                "WAC 388-78A-2468",
                "WAC 388-78A-2474",
                "WAC 388-78A-2484",
            ],
        )

    def test_9787b3b6_is_eleven_with_2474_three_times(self) -> None:
        codes = self._stored("9787b3b6.txt")
        self.assertEqual(len(codes), 11)
        self.assertEqual(sum(code.endswith("2474") for code in codes), 3)

    def test_b676c5ed_is_six_including_the_food_code(self) -> None:
        codes = self._stored("b676c5ed.txt")
        self.assertEqual(len(codes), 6)
        self.assertIn("WAC 246-215-03351", codes)
        self.assertIn("WAC 246-215-06505", codes)
        self.assertEqual(sum(code.endswith("2305") for code in codes), 2)

    def test_both_builders_match_the_live_counts(self) -> None:
        """citation_check stores the same codes as parse_wa_report on these four.

        A scan and a cover-list letter are stored from citation_check. On La
        Conner that walk used to count "with WAC 388-78A-2600" as a heading
        and return 7. The live count is 6. The two builders have to agree, or
        the loader skips and writes neither count.
        """
        expected = {
            "68d6fbb3.txt": 5,
            "9787b3b6.txt": 11,
            "b676c5ed.txt": 6,
            "c4c4d239.txt": 9,
        }
        for name, count in expected.items():
            text = (self.FIXTURES / name).read_text(encoding="utf-8")
            parsed = [row.code for row in rows_to_store(parse_wa_report(text).rows)]
            check = gate.citation_check(text, source="text", path=None)
            checked = [row.code for row in rows_to_store(check.rows)]
            self.assertIsNone(check.reason, name)
            self.assertEqual(len(parsed), count, name)
            self.assertEqual(len(checked), count, name)
            self.assertEqual(sorted(parsed), sorted(checked), name)

    def test_c4c4d239_is_nine(self) -> None:
        codes = self._stored("c4c4d239.txt")
        self.assertEqual(len(codes), 9)
        self.assertEqual(
            sorted(codes),
            [
                "WAC 388-112A-0080",
                "WAC 388-112A-0105",
                "WAC 388-78A-2300",
                "WAC 388-78A-2462",
                "WAC 388-78A-2466",
                "WAC 388-78A-24701",
                "WAC 388-78A-2474",
                "WAC 388-78A-2484",
                "WAC 388-78A-2610",
            ],
        )


class WriterHeadingTests(unittest.TestCase):
    """A model that lists one code twice does not create two rows on its own."""

    def test_pdf_backfill_keeps_one_row_when_the_report_prints_one_heading(self) -> None:
        report = HEAD + block("388-78A-2474", "Training and home care aide certification", _finding(1))
        model = [
            {"code": "WAC 388-78A-2474", "description": "First listing of the same heading."},
            {"code": "WAC 388-78A-2474", "description": "The model repeated that heading."},
        ]
        planned = planned_deficiency_rows("00000000-0000-4000-8000-000000000001", model, report)
        self.assertEqual([item["ordinal"] for item in planned], [1])

    def test_pdf_backfill_keeps_two_rows_when_the_report_prints_two_headings(self) -> None:
        report = HEAD + block(
            "388-78A-2474", "Training and home care aide certification", _finding(1)
        ) + block("388-78A-2474", "Training and home care aide certification", _finding(2))
        model = [
            {"code": "WAC 388-78A-2474", "description": "First finding."},
            {"code": "WAC 388-78A-2474", "description": "Second finding, its own heading."},
        ]
        planned = planned_deficiency_rows("00000000-0000-4000-8000-000000000001", model, report)
        self.assertEqual([item["ordinal"] for item in planned], [1, 2])

    def test_bundle_ingest_does_not_invent_a_second_row_without_report_text(self) -> None:
        defs = [
            {"code": "WAC 388-78A-2474", "description": "Training requirement."},
            {"code": "WAC 388-78A-2474", "description": "The same code listed again."},
        ]
        planned = plan_bundle_deficiencies(defs, None, "00000000-0000-4000-8000-000000000001")
        self.assertEqual([item[3] for item in planned], [1])
        backed = ordinals_backed_by_headings(None, ["WAC 388-78A-2474", "WAC 388-78A-2474"])
        self.assertEqual(backed, [1, 0])


class CrossCheckFindingTests(unittest.TestCase):
    def test_cover_path_rows_carry_the_finding_and_flag_a_duplicate_page(self) -> None:
        text = (
            block("388-76-10135", "Qualifications Caregiver", LONG)
            + block("388-76-10135", "Qualifications Caregiver", LONG)
            + _cover(["388-76-10135"])
        )
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(len(check.rows), 2)
        self.assertTrue(check.rows[1].repeat_identical_block)
        self.assertGreaterEqual(len(check.rows[1].finding_key), 80)
        stored = rows_to_store(check.rows)
        self.assertEqual([(row.code, row.ordinal) for row in stored], [("WAC 388-76-10135", 1)])


if __name__ == "__main__":
    unittest.main()
