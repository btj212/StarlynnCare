#!/usr/bin/env python3
"""Follow-up letters keep the full inspection date, not the follow-up day.

OCR may split or misspell the phrases. The letter is still a follow-up.
A date is kept only when the statement header or two readings agree.
A follow-up of a follow-up names no full inspection day, so nothing is stored.
The slices are verbatim. "[...]" is only a cut mark, replaced with a newline.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scrapers.backfill_wa_inspection_gate as gate  # noqa: E402
from scrapers.wa_report_parse import (  # noqa: E402
    _fuzzy_has,
    cross_check_citations,
    followup_full_inspection_date,
    inspection_sentence_date,
    is_clean,
    is_followup_bundle,
    sentence_is_followup,
)

FIXTURES = ROOT / "scripts" / "fixtures" / "wa_followup_ocr"

# The slices are the bytes from the fixed PDFs. A changed fixture is a different letter.
FIXTURE_MD5 = {
    "C01_clean_full_inspection_756549.txt": "e03ee24df499aa21a79eb3b16f3d5c20",
    "C02_full_report_bundle_0000757390.txt": "faec7dcf879d527a89c9b3f8bf517e48",
    "C03_full_letter_with_attached_sod_756792.txt": "3be75c012a449537bd6e72d25720f67e",
    "C04_full_letter_752924.txt": "269247c15bc3cf0d3903e486ef3ba1dc",
    "P01_wording_B_text_143400.txt": "06c5a768434644cc0957b7e4c78ac41c",
    "P02_wording_B_ocr_332402.txt": "448ad941f0ba0bb10dfe6371d8bc848a",
    "P03_wording_B_text_752869.txt": "4d1ab88e2f1dfac69f44cdd3181f7144",
    "P04_wording_B_ocr_752777.txt": "0be37d2d6c220217b61fb882dc928eab",
    "P05_wording_B_ocr_605800.txt": "4ce5e28717654178ff8f7054a9a08135",
    "P06_noisy_fisted_750886.txt": "5c400a238e7a78a1c19d3efd07540893",
    "P07_noisy_tt_at_753622.txt": "1955fc887476c6b564e3bdbe8fe45bc1",
    "P08_noisy_period_754985.txt": "41c5bdcb039c3667e8bbd2abc6004475",
    "P09_noisy_vialations_756412.txt": "bb061e9513d78de08779da1bad83c1aa",
    "P10_noisy_departmen_444400.txt": "9cd4667d62feb919a2d2a4af794332cb",
    "P11_followup_of_followup_752924.txt": "3572b7c6f633f4f2659a81270fc98f0a",
    "P12_glued_bestadultcare_753704.txt": "40c9519bfecb4ba1dd3fb7dd98b36582",
    "P13_756416_angelcare.txt": "89e5eeb6ef996734b192b34304c14904",
}

# name, is a follow-up bundle, sentence day, full inspection day.
# The sentence day is the follow-up day on a positive, and the day a control must keep.
# The full day is None when the file does not confirm a full inspection.
CASES: tuple[tuple[str, bool, date, date | None], ...] = (
    ("P01_wording_B_text_143400.txt", True, date(2025, 5, 9), date(2025, 3, 13)),
    ("P02_wording_B_ocr_332402.txt", True, date(2025, 3, 11), date(2024, 12, 18)),
    ("P03_wording_B_text_752869.txt", True, date(2024, 11, 21), date(2024, 10, 18)),
    ("P04_wording_B_ocr_752777.txt", True, date(2024, 2, 13), date(2023, 11, 21)),
    ("P05_wording_B_ocr_605800.txt", True, date(2024, 10, 22), date(2024, 8, 22)),
    ("P06_noisy_fisted_750886.txt", True, date(2024, 2, 29), date(2024, 2, 12)),
    ("P07_noisy_tt_at_753622.txt", True, date(2025, 1, 15), date(2024, 11, 8)),
    ("P08_noisy_period_754985.txt", True, date(2024, 7, 16), date(2024, 4, 29)),
    ("P09_noisy_vialations_756412.txt", True, date(2025, 9, 30), date(2025, 5, 21)),
    ("P10_noisy_departmen_444400.txt", True, date(2025, 5, 30), date(2025, 3, 25)),
    ("P11_followup_of_followup_752924.txt", True, date(2024, 2, 15), None),
    ("P12_glued_bestadultcare_753704.txt", True, date(2026, 7, 21), date(2026, 6, 17)),
    ("C01_clean_full_inspection_756549.txt", False, date(2025, 11, 4), None),
    ("C02_full_report_bundle_0000757390.txt", True, date(2026, 7, 21), date(2026, 6, 23)),
    ("C03_full_letter_with_attached_sod_756792.txt", False, date(2026, 2, 5), None),
    ("C04_full_letter_752924.txt", False, date(2023, 8, 3), None),
)


def _letter(name: str) -> str:
    raw = (FIXTURES / name).read_text(encoding="utf-8")
    return raw.replace("[...]", "\n")


class FollowupOcrTests(unittest.TestCase):
    def test_slices_are_the_verbatim_pdf_text(self) -> None:
        """A cleaned fixture would hide the OCR miss the matcher has to survive."""
        for name, digest in FIXTURE_MD5.items():
            found = hashlib.md5((FIXTURES / name).read_bytes()).hexdigest()
            self.assertEqual(found, digest, name)

    def test_followup_day_is_not_the_stored_inspection(self) -> None:
        """Wording B and noisy wording A keep the earlier day. Controls keep the sentence day."""
        for name, bundle, sentence, full in CASES:
            with self.subTest(name=name):
                text = _letter(name)
                self.assertEqual(is_followup_bundle(text), bundle)
                self.assertEqual(inspection_sentence_date(text), sentence)
                self.assertEqual(followup_full_inspection_date(text), full)
                if full is not None:
                    self.assertNotEqual(full, sentence)
                if bundle:
                    self.assertTrue(sentence_is_followup(text))
                    self.assertNotEqual(followup_full_inspection_date(text), sentence)

    def test_clean_full_inspection_stays_clean(self) -> None:
        """A letter that found nothing is not turned into a follow-up by the looser phrases."""
        text = _letter("C01_clean_full_inspection_756549.txt")
        self.assertTrue(is_clean(text))
        self.assertFalse(is_followup_bundle(text))
        self.assertEqual(inspection_sentence_date(text), date(2025, 11, 4))

    def test_generic_corrected_deficiencies_warning_is_not_the_phrase(self) -> None:
        """The enforcement warning is not "corrected the violations listed in"."""
        line = "May inspect the home to determine if you have corrected all deficiencies"
        self.assertFalse(_fuzzy_has(line, "corrected the violations listed in"))
        self.assertFalse(
            _fuzzy_has(
                line,
                "deficiencies for the following licensing laws and regulations were corrected",
            )
        )
        self.assertFalse(_fuzzy_has(line, "found no deficiencies"))
        self.assertFalse(_fuzzy_has(line, "follow-up inspection"))
        self.assertTrue(
            _fuzzy_has("The Department found no deficiencies in the home.", "found no deficiencies")
        )

    def test_followup_only_in_a_later_sentence_is_not_a_bundle(self) -> None:
        """A full inspection that mentions a later follow-up is still that inspection."""
        letter = (
            "The Department completed a full inspection of your Adult Family Home "
            "on 04/02/2026 and found that your home does not meet the requirements.\n"
            "May inspect the home to determine if you have corrected all deficiencies.\n"
            "WAC 388-76-10475 Medication Log.\n"
            "This requirement was not met as evidenced by the morning log.\n"
            "The Department may conduct a follow-up inspection after the plan is returned.\n"
        )
        self.assertFalse(is_followup_bundle(letter))
        self.assertFalse(sentence_is_followup(letter))
        self.assertEqual(inspection_sentence_date(letter), date(2026, 4, 2))
        self.assertIsNone(followup_full_inspection_date(letter))

    def test_a_long_letter_is_scanned_quickly(self) -> None:
        """A report can be about 200 KB. The phrase check has to finish with the file."""
        filler = "The licensor walked the home and read the medication record. "
        body = (filler * ((200 * 1024 // len(filler)) + 2))[: 200 * 1024]
        body += " The Department completed a follow-up inspection of the home."
        started = time.perf_counter()
        found = _fuzzy_has(body, "follow-up inspection")
        elapsed = time.perf_counter() - started
        self.assertTrue(found)
        self.assertGreaterEqual(len(body), 200 * 1024)
        self.assertLess(elapsed, 2.0)

    def test_followup_of_a_followup_is_skipped_and_not_stored(self) -> None:
        """The attached statement is itself a follow-up. Neither printed day is stored."""
        text = _letter("P11_followup_of_followup_752924.txt")
        self.assertIsNone(followup_full_inspection_date(text))
        self.assertNotEqual(inspection_sentence_date(text), date(2024, 1, 4))
        gate.skipped.clear()
        dest = Path(tempfile.mkdtemp()) / "p11.pdf"
        dest.write_bytes(b"%PDF-1.4 synthetic\n")
        wrapped = gate.PdfRead(text, "text", None, page_count=6, pdf_path=str(dest))
        url = "https://example.test/RCSForms/AF/752924/inspections/2024/letter.pdf"
        try:
            with mock.patch.object(gate, "download", return_value=(dest, None)), mock.patch.object(
                gate, "pdf_text", return_value=wrapped
            ):
                found, reason = gate.read_report_result(
                    {
                        "license_number": "752924",
                        "source_url": url,
                        "doc_type": "inspection",
                        "posted_month": "2024-02",
                    }
                )
        finally:
            gate.skipped.clear()
        self.assertIsNone(found)
        self.assertEqual(reason, "followup_date_unresolved")

    def test_scanned_wording_b_stores_the_statement_day(self) -> None:
        """A scanned wording-B bundle has no "Full report dated". The re-read still keeps the statement day."""
        text = _letter("P01_wording_B_text_143400.txt")
        self.assertIsNone(gate.reread_full_report_date(text))
        self.assertEqual(gate.reread_bundle_date(text), date(2025, 3, 13))
        found, reason = _load(text, "143400", "2025-05", source="ocr")
        self.assertIsNone(reason)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2025-03-13")
        self.assertNotEqual(found["inspection_date"], "2025-05-09")
        self.assertTrue(found["followup_bundle"])

    def test_glued_followup_never_stores_the_letter_day(self) -> None:
        """Words printed without spaces are still a follow-up. The letter day is not the visit."""
        text = _letter("P12_glued_bestadultcare_753704.txt")
        self.assertEqual(followup_full_inspection_date(text), date(2026, 6, 17))
        self.assertNotEqual(followup_full_inspection_date(text), date(2026, 7, 21))
        for source in ("text", "ocr"):
            with self.subTest(source=source):
                found, reason = _load(text, "753704", "2026-07", source=source)
                self.assertIsNone(reason)
                assert found is not None
                self.assertEqual(found["inspection_date"], "2026-06-17")
                self.assertNotEqual(found["inspection_date"], "2026-07-21")

    def test_followup_sentence_outside_a_bundle_never_stores_the_letter_day(self) -> None:
        """A follow-up sentence with no correction phrase still cannot be stored on the letter day."""
        text = (
            "The Department completed a follow-up inspection of your Adult Family Home on 07/21/2026 "
            "and found problems in the home.\n"
            "WAC 388-76-10475 Medication Log.\n"
            "This requirement was not met as evidenced by the morning log.\n"
            "Statement of Deficiencies License #: 753704\n"
            "Licensee: Best Adult Care LLC 06/17/2026\n"
        )
        self.assertFalse(is_followup_bundle(text))
        self.assertTrue(sentence_is_followup(text))
        found, reason = _load(text, "753704", "2026-07")
        self.assertIsNone(reason)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2026-06-17")
        self.assertNotEqual(found["inspection_date"], "2026-07-21")

    def test_see_wac_at_line_start_is_not_a_cited_section(self) -> None:
        """A cross-reference that starts a line is not a deficiency heading."""
        text = (
            "WAC 388-76-10475 Medication Log.\n"
            "This requirement was not met as evidenced by the log.\n"
            "See WAC 388-112A-0050 for definitions.\n"
            "This requirement was not met as evidenced by the cross reference.\n"
        )
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(check.sections, ("388-76-10475",))
        self.assertNotIn("388-112A-0050", check.sections)

    def test_section_code_letter_o_is_the_digit_zero(self) -> None:
        """OCR reads the last zero of 0610 as the letter O. The section is still 0610."""
        text = (
            "WAC 388-112A-061 O Who in an adult family home is required to complete training.\n"
            "This requirement was not met as evidenced by the record.\n"
        )
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(check.sections, ("388-112A-0610",))

    def test_full_inspection_that_mentions_a_followup_keeps_the_statement_day(self) -> None:
        """Angel Care is the 04/20/2026 inspection. The 04/27 follow-up day is not stored."""
        text = _letter("P13_756416_angelcare.txt")
        self.assertFalse(is_followup_bundle(text))
        self.assertFalse(sentence_is_followup(text))
        self.assertEqual(inspection_sentence_date(text), date(2026, 4, 20))
        self.assertIsNone(followup_full_inspection_date(text))
        found, reason = _load(text, "756416", "2026-04")
        self.assertIsNone(reason)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2026-04-20")
        self.assertNotEqual(found["inspection_date"], "2026-04-27")
        self.assertEqual(found["citation_count"], 1)
        self.assertEqual(len(found["citations"]), 1)
        self.assertEqual(found["date_source"], "report")


def _load(
    text: str,
    license_number: str,
    posted_month: str,
    source: str = "text",
) -> tuple[dict[str, object] | None, str | None]:
    """Run the loader on letter text. A scan re-read uses that same text."""
    gate.skipped.clear()
    dest = Path(tempfile.mkdtemp()) / "letter.pdf"
    dest.write_bytes(b"%PDF-1.4 synthetic\n")
    wrapped = gate.PdfRead(text, source, None, page_count=8, pdf_path=str(dest))
    url = f"https://example.test/RCSForms/AF/{license_number}/inspections/{posted_month}/letter.pdf"

    def same_text(_path: Path, extract: object) -> object:
        return extract(text)  # type: ignore[operator]

    try:
        with mock.patch.object(gate, "download", return_value=(dest, None)), mock.patch.object(
            gate, "pdf_text", return_value=wrapped
        ), mock.patch.object(gate, "reread_date", side_effect=same_text):
            found, reason = gate.read_report_result(
                {
                    "license_number": license_number,
                    "source_url": url,
                    "doc_type": "inspection",
                    "posted_month": posted_month,
                }
            )
    finally:
        gate.skipped.clear()
    return found, reason


if __name__ == "__main__":
    unittest.main()
