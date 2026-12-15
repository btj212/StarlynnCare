#!/usr/bin/env python3
"""Washington inspection-gate loader: clean letters, OCR guards, and Group B.

A count of zero is a real clean visit. A footer, a scan we could not read,
and a stale .parsed.json sidecar are not. OCR text is used only when the
whole report shows the home's license and a visit date.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scrapers.backfill_wa_inspection_gate import (  # noqa: E402
    GROUP_A_SQL,
    GROUP_B_SQL,
    INVENTORY_WHERE,
    REPORTS_SQL,
)
from scrapers.wa_report_parse import (  # noqa: E402
    MIN_READABLE_CHARS,
    _readable_body,
    cover_letter_sections,
    cross_check_citations,
    inspection_sentence_date,
    is_clean,
    is_consultation_letter,
    is_followup_bundle,
    parse_wa_report,
)

import scrapers.backfill_wa_inspection_gate as gate  # noqa: E402

DSHS = "https://fortress.wa.gov/dshs/adsaapps/lookup/"
PIN_CACHE = Path("/tmp/wa-gate-pinned-pdfs")
FIXTURE_DIR = ROOT / "scripts" / "fixtures" / "wa_inspection_gate"
FIXTURE_PDF = FIXTURE_DIR / "license_only_on_first_page.pdf"
USER_AGENT = gate.USER_AGENT

BETHANY_URL = (
    DSHS
    + "RCSForms/AF/754329/inspections/2025/"
    + "R%20Bethany%20Gardens%20Adult%20Family%20Home%20LLC%2053605%20-%20AC.pdf"
)
BETHANY_SHA = "8bbeef7e22e3960c0a310fc800c650160e3405a12d1adc05a6df6e7593b3c4ab"
ASANTE_URL = (
    DSHS + "RCSForms/AF/755875/investigations/2025/R%20Asante%20Group%20LLC%2068809%20-st.pdf"
)
ASANTE_SHA = "16bfd3a7d23d5f5a676b190f7cfeace92adee0f7f6f951a8d3e9982757457332"
SKYLINE_URL = (
    DSHS
    + "RCSForms/AF/757028/inspections/2024/"
    + "R%20At%20Skyline%20Adult%20Family%20Home%20LLC%20Inspection%2009-19-2024%20-%20AC.pdf"
)
SKYLINE_SHA = "d7ab50cf96a8fd1bb57b64a1148a4c525a4ac7d4aebeee76163c99dc93cdc468"
ANDERSON_URL = (
    DSHS
    + "RCSForms/AF/138000/inspections/2023/"
    + "R%20ANDERSON%27S%20ADULT%20CARE%20Inspection%2011-03-2023%20-%20EL.pdf"
)
ANDERSON_SHA = "fdf645f0ccd3ebd4a31eaa0d7b1702481a4247743ddd82e7ade289b2032fa6bf"
ASANTE_CODES = [
    "WAC 388-76-10220",
    "WAC 388-76-10225",
    "WAC 388-76-10375",
    "WAC 388-76-10430",
    "WAC 388-76-10475",
    "WAC 388-76-10650",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _local_pdf_root() -> Path | None:
    raw = os.environ.get("WA_LOCAL_PDF_ROOT")
    if not raw:
        return None
    path = Path(raw)
    return path if path.is_dir() else None


def _find_pinned(root: Path, digest: str) -> Path | None:
    for path in root.rglob("*.pdf"):
        if not path.is_file():
            continue
        try:
            if not path.read_bytes()[:5].startswith(b"%PDF"):
                continue
        except OSError:
            continue
        if _sha256(path) == digest:
            return path
    return None


def load_pinned_pdf(url: str, digest: str) -> Path:
    """The sha-pinned PDF from --local-pdf-root, else one DSHS fetch.

    pytest.skip when the machine is offline or DSHS does not return that file.
    A different PDF is never parsed in its place.
    """
    PIN_CACHE.mkdir(parents=True, exist_ok=True)
    dest = PIN_CACHE / f"{digest}.pdf"
    if dest.is_file() and _sha256(dest) == digest and dest.read_bytes().startswith(b"%PDF"):
        return dest
    root = _local_pdf_root()
    if root is not None:
        found = _find_pinned(root, digest)
        if found is not None:
            dest.write_bytes(found.read_bytes())
            return dest
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
    except Exception as exc:
        pytest.skip(f"offline or DSHS unreachable: {exc}")
    if not data.startswith(b"%PDF"):
        pytest.skip(f"DSHS did not return a PDF for {url}")
    actual = hashlib.sha256(data).hexdigest()
    if actual != digest:
        pytest.skip(f"DSHS returned sha256 {actual}, not the pinned {digest}, for {url}")
    dest.write_bytes(data)
    return dest


def _long_letter(body: str) -> str:
    """A letter long enough to pass the readable-text minimum, with no extra claims."""
    filler = "The licensor walked the home and read the records. "
    text = body.strip() + "\n" + (filler * 8)
    if len(_readable_body(text)) < MIN_READABLE_CHARS:
        raise AssertionError("fixture is shorter than the readable minimum")
    return text


def _ocr_tools_ready() -> None:
    missing = [name for name in ("ocrmypdf", "tesseract") if shutil.which(name) is None]
    try:
        import pypdfium2  # noqa: F401
    except ImportError:
        missing.append("pypdfium2")
    if missing:
        pytest.skip("OCR tools are not installed: " + ", ".join(missing))


def _seed_cache(url: str, pdf: Path, cache: Path) -> Path:
    gate.CACHE = cache
    cache.mkdir(parents=True, exist_ok=True)
    dest = gate.cache_path(url)
    dest.write_bytes(pdf.read_bytes())
    return dest


class CleanLetterTests(unittest.TestCase):
    def test_found_no_deficiencies_is_zero_only_when_nothing_was_cited(self) -> None:
        """Families treat zero as a clean visit. The phrase earns that only on its own.

        A not-met block or any WAC 388- citation keeps the parsed count. A short
        body stays unknown so a footer cannot become a clean visit. The older
        clean phrases are still accepted when this phrase is absent.
        """
        clean = parse_wa_report(
            _long_letter(
                "The Department completed a full inspection of your Adult Family Home "
                "and found no deficiencies."
            )
        )
        self.assertEqual(clean.citation_count, 0)
        self.assertEqual(clean.citations, ())

        spaced = parse_wa_report(
            _long_letter("The Department completed the inspection and Found\nno\ndeficiencies.")
        )
        self.assertEqual(spaced.citation_count, 0)

        singular = parse_wa_report(
            _long_letter("The Department completed the inspection and found no deficiency.")
        )
        self.assertIsNone(singular.citation_count)

        cited = parse_wa_report(
            _long_letter(
                "\n".join(
                    [
                        "The Department completed the inspection and found no deficiencies.",
                        "WAC 388-76-10220 Medication service.",
                        "The adult family home must meet this requirement.",
                        "This requirement was not met.",
                        "The record was blank.",
                        "WAC 388-76-10475 Medication log.",
                        "The adult family home must meet this requirement.",
                        "This requirement was not met.",
                        "The log was blank.",
                    ]
                )
            )
        )
        self.assertEqual(cited.citation_count, 2)
        self.assertEqual(
            [code for code, _title in cited.citations],
            ["WAC 388-76-10220", "WAC 388-76-10475"],
        )

        mentioned = parse_wa_report(
            _long_letter(
                "The Department completed the inspection and found no deficiencies. "
                "The home is in compliance with the rules. "
                "WAC 388-76-10430 Medication system was discussed in the letter."
            )
        )
        self.assertIsNone(mentioned.citation_count)

        short = "The Department found no deficiencies on 01/29/2025."
        self.assertLess(len(_readable_body(short)), MIN_READABLE_CHARS)
        self.assertIsNone(parse_wa_report(short).citation_count)

        older_phrase = parse_wa_report(
            _long_letter("The letter says no deficiencies were cited after the inspection.")
        )
        self.assertEqual(older_phrase.citation_count, 0)


class GroupAndCacheTests(unittest.TestCase):
    def setUp(self) -> None:
        self._cache = gate.CACHE
        self._root = gate.local_pdf_root
        self._last_fetch = gate._last_fetch_at
        gate.skipped.clear()
        gate._last_fetch_at = None
        gate.local_pdf_root = None

    def tearDown(self) -> None:
        gate.CACHE = self._cache
        gate.local_pdf_root = self._root
        gate._last_fetch_at = self._last_fetch
        gate.skipped.clear()

    def test_group_b_includes_every_washington_type_and_only_a_newer_posted_month(self) -> None:
        """Group A is adult family homes with no visit. Group B is every Washington type, including the assisted living home, once the newest visit is older than 36 months. A PDF from that same month is not a new visit."""
        self.assertIn("facility_type = 'AFH'", GROUP_A_SQL)
        self.assertNotIn("facility_type", GROUP_B_SQL)
        self.assertIn("current_date - interval '36 months'", GROUP_B_SQL)
        self.assertNotIn("facility_type", INVENTORY_WHERE)
        self.assertIn("m.cohort = 'A'", INVENTORY_WHERE)
        self.assertIn("w.posted_month > to_char(m.newest_visit, 'YYYY-MM')", INVENTORY_WHERE)
        self.assertIn("w.local_path", REPORTS_SQL)
        self.assertIn(GROUP_B_SQL, REPORTS_SQL)
        self.assertIn(GROUP_A_SQL, REPORTS_SQL)

    def test_html_is_deleted_from_the_cache_and_not_parsed(self) -> None:
        """A forms-page error is HTML. Storing it would later be read as a visit."""
        with tempfile.TemporaryDirectory() as tmp:
            gate.CACHE = Path(tmp)
            url = "https://fortress.wa.gov/dshs/adsaapps/lookup/not-a-report.pdf"
            dest = gate.cache_path(url)
            dest.write_bytes(b"<html>cached error page</html>")

            class Response:
                def read(self) -> bytes:
                    return b"<html>still not a pdf</html>"

                def __enter__(self) -> "GroupAndCacheTests.Response":
                    return self

                def __exit__(self, *_exc: object) -> bool:
                    return False

            with mock.patch.object(gate.urllib.request, "urlopen", return_value=Response()):
                found = gate.read_report(
                    {
                        "license_number": "0000754329",
                        "source_url": url,
                        "doc_type": "inspection",
                        "posted_month": "2025-01",
                    }
                )
            self.assertIsNone(found)
            self.assertFalse(dest.exists())
            self.assertEqual(gate.skipped[-1]["reason"], "file is not a PDF")

    def test_a_local_pdf_under_the_root_is_used_and_the_network_is_not(self) -> None:
        """The Mac folder already holds the file. The loader copies that PDF and does not fetch."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "wa-pdfs"
            folder = root / "ab"
            folder.mkdir(parents=True)
            local = folder / "report.pdf"
            local.write_bytes(b"%PDF-1.4\n%local copy\n")
            gate.CACHE = Path(tmp) / "cache"
            gate.local_pdf_root = root
            foreign = "/home/runner/StarlynnCare/.firecrawl/wa-pdfs/ab/report.pdf"
            url = "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754329/report.pdf"

            def fail_open(*_args: object, **_kwargs: object) -> None:
                raise AssertionError("missing PDF was fetched")

            with mock.patch.object(gate.urllib.request, "urlopen", fail_open):
                path, reason = gate.download(url, foreign)
            self.assertIsNone(reason)
            assert path is not None
            self.assertEqual(path.read_bytes(), local.read_bytes())
            self.assertTrue(str(path).startswith(str(gate.CACHE)))

    def test_a_file_outside_the_root_is_not_read(self) -> None:
        """local_path cannot point at a PDF outside the directory the operator named."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "root"
            root.mkdir()
            secret = base / "secret.pdf"
            secret.write_bytes(b"%PDF-1.4\nsecret")
            gate.CACHE = base / "cache"
            gate.local_pdf_root = root
            url = "https://fortress.wa.gov/dshs/adsaapps/lookup/outside.pdf"

            class Response:
                def read(self) -> bytes:
                    return b"<html>no</html>"

                def __enter__(self) -> "GroupAndCacheTests.Response":
                    return self

                def __exit__(self, *_exc: object) -> bool:
                    return False

            with mock.patch.object(gate.urllib.request, "urlopen", return_value=Response()):
                path, reason = gate.download(url, str(secret))
                path_rel, reason_rel = gate.download(
                    url + "?rel=1",
                    "../secret.pdf",
                )
            self.assertIsNone(path)
            self.assertIsNone(path_rel)
            self.assertEqual(reason, "file is not a PDF")
            self.assertEqual(reason_rel, "file is not a PDF")
            self.assertEqual(secret.read_bytes(), b"%PDF-1.4\nsecret")

    def test_fetches_wait_at_least_one_second(self) -> None:
        """DSHS asked for a polite client. Two fetches do not start in the same second."""
        slept: list[float] = []

        def fake_sleep(seconds: float) -> None:
            slept.append(seconds)

        gate._last_fetch_at = 1000.0
        with (
            mock.patch.object(gate.time, "sleep", fake_sleep),
            mock.patch.object(gate.time, "monotonic", return_value=1000.2),
        ):
            gate._begin_fetch()
        self.assertEqual(len(slept), 1)
        self.assertAlmostEqual(slept[0], 0.8, places=2)

    def test_the_newest_passing_report_is_the_only_pdf_that_is_read(self) -> None:
        """History is not loaded. An older PDF's citations are not mixed into the newest visit."""
        calls: list[str] = []

        def fake(row: dict) -> tuple[dict | None, str | None]:
            calls.append(row["source_url"])
            return (
                {
                    "license_number": row["license_number"],
                    "source_url": row["source_url"],
                    "inspection_date": "2025-12-04",
                    "citation_count": 1,
                    "doc_type": "inspection",
                    "citations": [{"code": "WAC 388-76-10220", "description": "from the newer pdf"}],
                    "date_source": "report",
                    "source_text": "text",
                },
                None,
            )

        reports = [
            {"source_url": "https://example.test/newer.pdf", "posted_month": "2025-12", "doc_type": "inspection"},
            {"source_url": "https://example.test/older.pdf", "posted_month": "2024-01", "doc_type": "inspection"},
            {"source_url": "https://example.test/oldest.pdf", "posted_month": "2023-01", "doc_type": "inspection"},
        ]
        with mock.patch.object(gate, "read_report_result", side_effect=fake):
            found = gate.passing_for_license("0000755875", reports)
        self.assertEqual(calls, ["https://example.test/newer.pdf"])
        assert found is not None
        self.assertEqual(found["citations"], [{"code": "WAC 388-76-10220", "description": "from the newer pdf"}])
        self.assertNotIn("used_older_report", found)

    def test_an_older_report_is_not_used_when_the_newer_file_was_skipped(self) -> None:
        """A skipped newest file hides nothing by borrowing an older clean letter."""
        calls: list[str] = []

        def fake(row: dict) -> tuple[dict | None, str | None]:
            calls.append(row["source_url"])
            if row["source_url"].endswith("newer.pdf"):
                return None, "unreadable"
            raise AssertionError(row["source_url"])

        reports = [
            {"source_url": "https://example.test/newer.pdf", "posted_month": "2025-06"},
            {"source_url": "https://example.test/middle.pdf", "posted_month": "2024-05"},
            {"source_url": "https://example.test/older.pdf", "posted_month": "2023-01"},
            {"source_url": "https://example.test/fourth.pdf", "posted_month": "2022-01"},
        ]
        with mock.patch.object(gate, "read_report_result", side_effect=fake):
            found = gate.passing_for_license("0000754329", reports)
        self.assertEqual(calls, ["https://example.test/newer.pdf"])
        self.assertIsNone(found)
        self.assertIn(
            "newest_report_skipped:unreadable",
            [item["reason"] for item in gate.skipped],
        )

    def test_plan_output_splits_text_layer_ocr_citations_and_ocr_clean(self) -> None:
        """OCR counted as clean is its own list so a person can read those letters before any write."""
        found = [
            _visit("0000000001", "text", 2, "A"),
            _visit("0000000002", "ocr", 4, "B"),
            _visit("0000000003", "ocr", 0, "A"),
        ]
        skipped_rows = [
            {
                "license_number": "0000757028",
                "source_url": SKYLINE_URL,
                "reason": "OCR text lacks license",
            }
        ]
        from io import StringIO

        buffer = StringIO()
        with mock.patch.object(gate.sys, "stdout", buffer):
            gate.print_plan(
                found,
                failing=10,
                candidates=3,
                group_a=10,
                group_b=6,
                skipped_rows=skipped_rows,
            )
        text = buffer.getvalue()
        self.assertIn("WA Group A homes with no inspection: 10", text)
        self.assertIn("WA Group B homes whose newest visit is older than 36 months: 6", text)
        self.assertIn("WA Group A homes that would gain a visit: 2", text)
        self.assertIn("WA Group B homes that would gain a visit: 1", text)
        self.assertLess(text.index("Text-layer results"), text.index("0000000001"))
        self.assertLess(text.index("OCR results with citations"), text.index("0000000002"))
        self.assertLess(text.index("OCR results counted clean"), text.index("0000000003"))
        self.assertLess(text.index("0000000003"), text.index("Skipped"))
        self.assertIn("OCR text lacks license", text)
        self.assertIn("source_text=ocr", text)
        clean_section = text.split("OCR results counted clean", 1)[1].split("Skipped", 1)[0]
        self.assertIn("0000000003", clean_section)
        self.assertNotIn("0000000002", clean_section)


def _visit(license_number: str, source: str, count: int, cohort: str) -> dict:
    return {
        "license_number": license_number,
        "inspection_date": "2025-01-29",
        "citation_count": count,
        "source_url": f"https://example.test/{license_number}.pdf",
        "doc_type": "inspection",
        "citations": [],
        "date_source": "report",
        "source_text": source,
        "cohort": cohort,
    }


class _Stderr:
    def __init__(self) -> None:
        self._buffer = __import__("io").StringIO()

    def __enter__(self) -> "_Stderr":
        self._patch = mock.patch.object(gate.sys, "stderr", self._buffer)
        self._patch.start()
        return self

    def __exit__(self, *_exc: object) -> bool:
        self._patch.stop()
        return False

    def getvalue(self) -> str:
        return self._buffer.getvalue()


def contextlib_stderr() -> _Stderr:
    return _Stderr()


class ReportPdfTests(unittest.TestCase):
    def setUp(self) -> None:
        self._cache = gate.CACHE
        self._root = gate.local_pdf_root
        self._last_fetch = gate._last_fetch_at
        gate.skipped.clear()
        gate._last_fetch_at = None
        gate.local_pdf_root = None
        self._tmp = tempfile.TemporaryDirectory()
        gate.CACHE = Path(self._tmp.name)

    def tearDown(self) -> None:
        gate.CACHE = self._cache
        gate.local_pdf_root = self._root
        gate._last_fetch_at = self._last_fetch
        gate.skipped.clear()
        self._tmp.cleanup()

    def test_license_on_page_one_keeps_citations_from_later_pages_of_the_same_pdf(self) -> None:
        """The guard reads the whole report. Page 2 and page 3 citations still count, and a second PDF is not appended."""
        import pdfplumber

        self.assertTrue(FIXTURE_PDF.is_file())
        with pdfplumber.open(FIXTURE_PDF) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
        self.assertEqual(len(pages), 3)
        self.assertIn("755875", pages[0])
        self.assertNotIn("755875", pages[1])
        self.assertNotIn("755875", pages[2])
        self.assertIn("WAC 388-76-10650", pages[2])
        self.assertNotIn("WAC 388-76-10650", pages[0])

        url = (
            "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/"
            "inspections/2025/license-on-page-one.pdf"
        )
        _seed_cache(url, FIXTURE_PDF, gate.CACHE)
        found = gate.read_report(
            {
                "license_number": "0000755875",
                "source_url": url,
                "doc_type": "investigation",
                "posted_month": "2025-12",
            }
        )
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["source_text"], "text")
        self.assertEqual(found["citation_count"], 6)
        self.assertEqual(found["inspection_date"], "2025-12-04")
        self.assertEqual([item["code"] for item in found["citations"]], ASANTE_CODES)
        self.assertEqual(gate.skipped, [])

    def test_bethany_text_layer_found_no_deficiencies_is_a_clean_visit(self) -> None:
        """This one-page letter says it found no deficiencies. Before that phrase counted, the visit was dropped."""
        pdf = load_pinned_pdf(BETHANY_URL, BETHANY_SHA)
        _seed_cache(BETHANY_URL, pdf, gate.CACHE)
        found = gate.read_report(
            {
                "license_number": "0000754329",
                "source_url": BETHANY_URL,
                "doc_type": "inspection",
                "posted_month": "2025-01",
            }
        )
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["citation_count"], 0)
        self.assertEqual(found["inspection_date"], "2025-01-29")
        self.assertEqual(found["source_text"], "text")
        self.assertEqual(found["citations"], [])

    def test_asante_investigation_keeps_six_citations_from_that_pdf(self) -> None:
        """The pinned investigation is one PDF. Its citation count and codes come from that file."""
        pdf = load_pinned_pdf(ASANTE_URL, ASANTE_SHA)
        import pdfplumber

        with pdfplumber.open(pdf) as document:
            pages = [(page.extract_text() or "") for page in document.pages]
        self.assertGreaterEqual(len(pages), 2)
        _seed_cache(ASANTE_URL, pdf, gate.CACHE)
        found = gate.read_report(
            {
                "license_number": "0000755875",
                "source_url": ASANTE_URL,
                "doc_type": "investigation",
                "posted_month": "2025-12",
            }
        )
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["citation_count"], 6)
        self.assertEqual(found["inspection_date"], "2025-12-04")
        self.assertEqual([item["code"] for item in found["citations"]], ASANTE_CODES)
        self.assertEqual(found["source_text"], "text")

    def test_ocr_text_without_the_license_is_not_a_visit(self) -> None:
        """A scan whose OCR never prints the license is not stored. The guard is the text, not the filename."""
        self.assertEqual(
            gate.ocr_skip_reason(
                "The Department completed a full inspection on 09/19/2024 and found no deficiencies. " * 4,
                "0000757028",
            ),
            "OCR text lacks license",
        )

    def test_skyline_is_skipped_or_stored_as_the_clean_letter(self) -> None:
        """A stored Skyline visit is the clean letter. A misread license is a skip.

        The page is license 757028, dated 09/19/2024, and it says found no
        deficiencies. Tesseract 5.3.4 reads 757028 and the visit is stored.
        Tesseract 5.5.0 reads 757026, and the gate skips. Either result is
        accepted. A stored visit with another license, date, or a citation is not.
        """
        _ocr_tools_ready()
        pdf = load_pinned_pdf(SKYLINE_URL, SKYLINE_SHA)
        before = _sha256(pdf)
        dest = _seed_cache(SKYLINE_URL, pdf, gate.CACHE)
        cached_before = _sha256(dest)
        found = gate.read_report(
            {
                "license_number": "0000757028",
                "source_url": SKYLINE_URL,
                "doc_type": "inspection",
                "posted_month": "2024-09",
            }
        )
        self.assertEqual(_sha256(pdf), before)
        self.assertEqual(_sha256(dest), cached_before)
        skips = [item for item in gate.skipped if item["license_number"] == "0000757028"]
        if found is None:
            self.assertTrue(skips)
            return
        sidecar = (gate.CACHE / f"{dest.stem}.ocr.txt").read_text(encoding="utf-8")
        self.assertIn("757028", sidecar)
        self.assertIn("found no deficiencies", sidecar.lower())
        self.assertEqual(found["license_number"], "0000757028")
        self.assertEqual(found["citation_count"], 0)
        self.assertEqual(found["inspection_date"], "2024-09-19")
        self.assertEqual(found["source_text"], "ocr")
        self.assertEqual(found["citations"], [])
        self.assertEqual(skips, [])

    def test_anderson_footer_is_not_a_clean_visit_and_the_sidecar_is_not_read(self) -> None:
        """Eighty characters of footer, and a sidecar that already says zero, are not a clean visit.

        OCR may return a count only when the license and a visit date are in that same text.
        """
        import builtins

        import pdfplumber

        pdf = load_pinned_pdf(ANDERSON_URL, ANDERSON_SHA)
        with pdfplumber.open(pdf) as document:
            layer = "\n".join((page.extract_text() or "") for page in document.pages)
        self.assertIsNone(parse_wa_report(layer).citation_count)
        self.assertLess(len(_readable_body(layer)), MIN_READABLE_CHARS)

        source = (ROOT / "scrapers" / "backfill_wa_inspection_gate.py").read_text()
        self.assertNotIn("parsed.json", source)
        self.assertNotIn("wa_pdf_backfill", source)

        dest = _seed_cache(ANDERSON_URL, pdf, gate.CACHE)
        for sidecar in (dest.with_suffix(".parsed.json"), dest.with_name(dest.name + ".parsed.json")):
            sidecar.write_text(
                json.dumps(
                    {
                        "citation_count": 0,
                        "inspection_date": "1999-01-01",
                        "deficiencies": [],
                    }
                )
            )

        real_open = builtins.open

        def guard_open(file: object, *args: object, **kwargs: object) -> object:
            name = os.fspath(file) if isinstance(file, (str, Path)) else str(file)
            if name.endswith(".parsed.json"):
                raise AssertionError(f"loader read {name}")
            return real_open(file, *args, **kwargs)

        _ocr_tools_ready()
        with mock.patch.object(builtins, "open", guard_open):
            found = gate.read_report(
                {
                    "license_number": "0000138000",
                    "source_url": ANDERSON_URL,
                    "doc_type": "inspection",
                    "posted_month": "2023-11",
                }
            )
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["source_text"], "ocr")
        self.assertNotEqual(found["inspection_date"], "1999-01-01")
        self.assertEqual(found["inspection_date"], "2023-11-03")
        self.assertEqual(found["citation_count"], 0)
        sidecar_text = gate.ocr_sidecar_path(dest).read_text(encoding="utf-8")
        self.assertTrue(gate._ocr_has_license(sidecar_text, "0000138000"))
        self.assertRegex(sidecar_text, r"\d{2}/\d{2}/\d{4}")
        normalized = re.sub(r"\s+", " ", sidecar_text).lower()
        self.assertIn("found no deficiencies", normalized)
        self.assertNotRegex(sidecar_text, r"WAC\s*388\s*-")
        self.assertNotIn("this requirement was not met", normalized)


ANDINAS_PDF = FIXTURE_DIR / "753479-andinas-consultation.pdf"
BLESSED_PDF = FIXTURE_DIR / "754368-blessed-consultation.pdf"
BLESSINGS_PDF = FIXTURE_DIR / "754268-blessings-followup.pdf"
BROOK_PDF = FIXTURE_DIR / "755079-brook-clean.pdf"
ARK_PDF = FIXTURE_DIR / "756091-ark-clean.pdf"
REGENCY_PDF = FIXTURE_DIR / "1739-regency-sod.pdf"
ANDINAS_URL = (
    DSHS
    + "RCSForms/AF/753479/inspections/2026/"
    + "R%20Andinas%20Adult%20Foster%20Home%2079749-ew.pdf"
)
BLESSED_URL = (
    DSHS
    + "RCSForms/AF/754368/inspections/2024/"
    + "R%20Blessed%20Care%20AFH%20LLC%20Inspection%208-6-2024%20-NF.pdf"
)
BLESSINGS_URL = (
    DSHS
    + "RCSForms/AF/754268/inspections/2025/"
    + "R%20Blessings%20AFH%20LLC%2046399%2052777%20-%20AC.pdf"
)
BROOK_URL = (
    DSHS + "RCSForms/AF/755079/inspections/2025/R%20Brook%20AFH%20LLC%2055952%20-%20AC.pdf"
)
ARK_URL = (
    DSHS
    + "RCSForms/AF/756091/inspections/2026/"
    + "R%20Ark%20Valley%20Adult%20Family%20Home%20LLC%2085940%20-%20CS.pdf"
)
REGENCY_URL = (
    DSHS
    + "RCSForms/BH/1739/inspections/2026/"
    + "R%20REGENCY%20ON%20WHIDBEY%2079166%2082259-ew.pdf"
)


class NewestReportTests(unittest.TestCase):
    def setUp(self) -> None:
        gate.skipped.clear()

    def tearDown(self) -> None:
        gate.skipped.clear()

    def test_a_skipped_newest_report_does_not_keep_an_older_clean_visit(self) -> None:
        """These three homes were stored as clean on an older letter after the newer cited report was skipped."""
        cases = (
            ("0000753956", "2026-08", "2026-08-04", 2, "2024-12", "2024-12-17", "citations_unparsed"),
            ("0000755429", "2026-09", "2026-09-28", 1, "2025-05", "2025-05-28", "no_visit_date_in_text"),
            ("0000755464", "2026-07", "2026-07-14", 2, "2025-08", "2025-08-07", "consultation_letter"),
        )
        rows: list[dict] = []
        reasons = {}
        for license_number, new_month, _new_day, _count, old_month, old_day, reason in cases:
            reasons[license_number] = (reason, old_day)
            rows.append(
                {
                    "license_number": license_number,
                    "source_url": f"https://example.test/{license_number}-newest.pdf",
                    "posted_month": new_month,
                    "doc_type": "inspection",
                }
            )
            rows.append(
                {
                    "license_number": license_number,
                    "source_url": f"https://example.test/{license_number}-older.pdf",
                    "posted_month": old_month,
                    "doc_type": "inspection",
                }
            )

        def fake(row: dict) -> tuple[dict | None, str | None]:
            if row["source_url"].endswith("-older.pdf"):
                raise AssertionError(row["source_url"])
            reason, _old_day = reasons[row["license_number"]]
            return None, reason

        with mock.patch.object(gate, "read_report_result", side_effect=fake):
            found = gate.plan(rows, workers=1)
        self.assertEqual(found, [])
        recorded = {item["license_number"]: item["reason"] for item in gate.skipped}
        self.assertEqual(recorded["0000753956"], "newest_report_skipped:citations_unparsed")
        self.assertEqual(recorded["0000755429"], "newest_report_skipped:no_visit_date_in_text")
        self.assertEqual(recorded["0000755464"], "newest_report_skipped:consultation_letter")

    def test_an_html_error_page_uses_the_next_file_only_for_the_same_posting(self) -> None:
        """A broken download is not a reason to keep an older inspection from another month."""
        calls: list[str] = []

        def fake(row: dict) -> tuple[dict | None, str | None]:
            calls.append(row["source_url"])
            if row["source_url"].endswith("broken.pdf"):
                return None, "file is not a PDF"
            if row["source_url"].endswith("same-month.pdf"):
                return (
                    {
                        "license_number": row["license_number"],
                        "source_url": row["source_url"],
                        "inspection_date": "2026-08-04",
                        "citation_count": 2,
                        "doc_type": "inspection",
                        "citations": [],
                        "date_source": "report",
                        "source_text": "text",
                    },
                    None,
                )
            raise AssertionError(row["source_url"])

        same = [
            {"source_url": "https://example.test/broken.pdf", "posted_month": "2026-08"},
            {"source_url": "https://example.test/same-month.pdf", "posted_month": "2026-08"},
            {"source_url": "https://example.test/older-month.pdf", "posted_month": "2024-12"},
        ]
        with mock.patch.object(gate, "read_report_result", side_effect=fake):
            found = gate.passing_for_license("0000753956", same)
        self.assertEqual(
            calls,
            ["https://example.test/broken.pdf", "https://example.test/same-month.pdf"],
        )
        assert found is not None
        self.assertEqual(found["inspection_date"], "2026-08-04")
        self.assertEqual(found["citation_count"], 2)

        calls.clear()
        gate.skipped.clear()
        different = [
            {"source_url": "https://example.test/broken.pdf", "posted_month": "2026-08"},
            {"source_url": "https://example.test/older-month.pdf", "posted_month": "2024-12"},
        ]
        with mock.patch.object(gate, "read_report_result", side_effect=fake):
            missed = gate.passing_for_license("0000753956", different)
        self.assertEqual(calls, ["https://example.test/broken.pdf"])
        self.assertIsNone(missed)
        self.assertIn(
            "newest_report_skipped:file is not a PDF",
            [item["reason"] for item in gate.skipped],
        )

    def test_the_same_license_and_full_report_date_is_written_once(self) -> None:
        """A follow-up bundle and the original file for that day are one visit. The original file is the one kept."""
        bundle = {
            "license_number": "0000754268",
            "inspection_date": "2024-11-13",
            "citation_count": 2,
            "source_url": "https://example.test/bundle.pdf",
            "pdf_path": "/tmp/bundle.pdf",
            "followup_bundle": True,
            "doc_type": "inspection",
        }
        original = {
            "license_number": "0000754268",
            "inspection_date": "2024-11-13",
            "citation_count": 2,
            "source_url": "https://example.test/original.pdf",
            "pdf_path": "/tmp/original.pdf",
            "followup_bundle": False,
            "doc_type": "inspection",
        }
        kept = gate._dedupe_visits([bundle, original])
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["source_url"], "https://example.test/original.pdf")
        self.assertFalse(kept[0]["followup_bundle"])


class CleanRuleTests(unittest.TestCase):
    def test_is_clean_is_true_only_when_every_part_of_the_rule_holds(self) -> None:
        """A zero is a clean visit. One contradicting phrase is enough to refuse it."""
        phrase = "The Department found no deficiencies in the home."
        self.assertTrue(is_clean(phrase))
        self.assertTrue(is_clean("The Department found\nno\ndeficiencies in the home."))
        self.assertFalse(is_clean(phrase + " This requirement was not met."))
        self.assertFalse(is_clean(phrase + " WAC 388-76-10220 was discussed."))
        self.assertFalse(is_clean(phrase + " The home does not meet the rules."))
        self.assertFalse(is_clean(phrase + "\nConsultation:\nWAC 388-76-10201"))
        self.assertFalse(is_clean("The home does not meet the licensing requirements.\nConsultation:"))

    def test_consultation_with_a_not_met_block_is_not_a_consultation_letter(self) -> None:
        """A statement that also mentions a consult is still a citation visit."""
        letter = "does not meet the requirements.\nConsultation:\nWAC 388-76-10750"
        statement = letter + "\nThis requirement was not met as evidenced by the record."
        self.assertTrue(is_consultation_letter(letter))
        self.assertFalse(is_consultation_letter(statement))
        self.assertFalse(is_followup_bundle(letter))

    def test_garbled_completed_still_yields_the_sentence_date(self) -> None:
        """OCR breaks the word completed. The date next to 'inspection of your' is the visit."""
        brook = (
            "The Department campleted a full inspection of your Adult Family Home "
            "on 03/21/2025 and found no deficiencies."
        )
        ark = (
            "The Department, completec.a full inspection of your Adult Family Home "
            "on 11/03/2026 and found no deficiencies."
        )
        self.assertEqual(inspection_sentence_date(brook).isoformat(), "2025-03-21")
        self.assertEqual(inspection_sentence_date(ark).isoformat(), "2026-11-03")
        self.assertIsNone(inspection_sentence_date("Licensee: Example Home 06/25/2026"))


class OvercountGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._cache = gate.CACHE
        self._root = gate.local_pdf_root
        self._last_fetch = gate._last_fetch_at
        gate.skipped.clear()
        gate._last_fetch_at = None
        gate.local_pdf_root = None
        self._tmp = tempfile.TemporaryDirectory()
        gate.CACHE = Path(self._tmp.name)

    def tearDown(self) -> None:
        gate.CACHE = self._cache
        gate.local_pdf_root = self._root
        gate._last_fetch_at = self._last_fetch
        gate.skipped.clear()
        self._tmp.cleanup()

    def _reasons(self, license_number: str) -> list[str]:
        return [item["reason"] for item in gate.skipped if item["license_number"] == license_number]

    def _load_text(
        self,
        text: str,
        license_number: str,
        url: str,
        posted_month: str,
        *,
        pages: int,
    ) -> dict | None:
        dest = gate.CACHE / "synthetic.pdf"
        dest.write_bytes(b"%PDF-1.4 synthetic\n")
        read = gate.PdfRead(text, "text", None, page_count=pages, pdf_path=str(dest))
        row = {
            "license_number": license_number,
            "source_url": url,
            "doc_type": "inspection",
            "posted_month": posted_month,
        }
        with mock.patch.object(gate, "download", return_value=(dest, None)), mock.patch.object(
            gate, "pdf_text", return_value=read
        ):
            return gate.read_report(row)

    def test_older_clean_phrase_is_not_written_as_zero(self) -> None:
        """The parser still accepts the older phrase. The loader stores a zero only from is_clean."""
        text = _long_letter(
            "The Department completed a full inspection of your Adult Family Home on 01/29/2025. "
            "The letter says no deficiencies were cited after the inspection."
        )
        self.assertEqual(parse_wa_report(text).citation_count, 0)
        self.assertFalse(is_clean(text))
        found = self._load_text(text, "0000754329", BETHANY_URL, "2025-01", pages=1)
        self.assertIsNone(found)
        self.assertEqual(self._reasons("0000754329"), ["no citation count"])

    def test_unparsed_not_met_block_is_skipped_and_not_stored_as_zero(self) -> None:
        """'in compliance' used to return zero when the WAC header was not on its own line."""
        text = _long_letter(
            "The Department completed a full inspection of your Adult Family Home on 06/25/2026 and "
            "found the home must be in compliance with the licensing laws.\n"
            "Staff records refer to WAC 388-78A-2484 in this sentence.\n"
            "This requirement was not met as evidenced by the missing test.\n"
        )
        report = parse_wa_report(text)
        self.assertIsNone(report.citation_count)
        self.assertFalse(is_clean(text))
        found = self._load_text(text, "0000001739", REGENCY_URL, "2026-06", pages=11)
        self.assertIsNone(found)
        self.assertEqual(self._reasons("0000001739"), ["citations_unparsed"])
        recorded = gate.skipped[0]
        self.assertEqual(recorded["inspection_date"], "2026-06-25")
        self.assertNotEqual(recorded["inspection_date"], "2026-06-01")

    def test_plan_prints_skipped_reason_counts_with_the_text_date(self) -> None:
        """The dry-run has a fourth list: how many files were skipped, and why."""
        found = [_visit("0000755079", "ocr", 0, "A")]
        found[0]["page_count"] = 1
        found[0]["pdf_path"] = "/tmp/wa-gate-pdfs/brook.pdf"
        found[0]["inspection_date"] = "2025-03-21"
        skipped_rows = [
            {
                "license_number": "0000753479",
                "source_url": ANDINAS_URL,
                "reason": "consultation_letter",
                "inspection_date": "2026-06-29",
                "page_count": 3,
                "pdf_path": "/tmp/wa-gate-pdfs/andinas.pdf",
            }
        ]
        from io import StringIO

        buffer = StringIO()
        with mock.patch.object(gate.sys, "stdout", buffer):
            gate.print_plan(found, failing=1, candidates=1, group_a=1, group_b=0, skipped_rows=skipped_rows)
        text = buffer.getvalue()
        self.assertIn("Skipped reason counts:", text)
        self.assertIn("consultation_letter: 1", text)
        self.assertIn("followup_bundle: 0", text)
        self.assertIn("no_visit_date_in_text: 0", text)
        self.assertIn("citations_unparsed: 0", text)
        self.assertIn(
            "0000753479  2026-06-29  pages=3  /tmp/wa-gate-pdfs/andinas.pdf  consultation_letter",
            text,
        )
        self.assertIn(
            "0000755079  2025-03-21  pages=1  /tmp/wa-gate-pdfs/brook.pdf  citations=0  source_text=ocr",
            text,
        )


class RoundTwoReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self._cache = gate.CACHE
        self._root = gate.local_pdf_root
        self._last_fetch = gate._last_fetch_at
        gate.skipped.clear()
        gate._last_fetch_at = None
        gate.local_pdf_root = None
        self._tmp = tempfile.TemporaryDirectory()
        gate.CACHE = Path(self._tmp.name)

    def tearDown(self) -> None:
        gate.CACHE = self._cache
        gate.local_pdf_root = self._root
        gate._last_fetch_at = self._last_fetch
        gate.skipped.clear()
        self._tmp.cleanup()

    def _reasons(self, license_number: str) -> list[str]:
        return [item["reason"] for item in gate.skipped if item["license_number"] == license_number]

    def _read(self, url: str, pdf: Path, license_number: str, posted_month: str) -> dict | None:
        _seed_cache(url, pdf, gate.CACHE)
        return gate.read_report(
            {
                "license_number": license_number,
                "source_url": url,
                "doc_type": "inspection",
                "posted_month": posted_month,
            }
        )

    def test_andinas_consultation_is_skipped_and_not_a_clean_visit(self) -> None:
        """The letter says the home does not meet the rules and lists Consultation: WAC items."""
        _ocr_tools_ready()
        self.assertEqual(_sha256(ANDINAS_PDF), "28f3490e2e7b2ae04543b2bacb681adec4bd68fc2e28db403484e9d7a0e6e55c")
        found = self._read(ANDINAS_URL, ANDINAS_PDF, "0000753479", "2026-06")
        self.assertIsNone(found)
        self.assertEqual(self._reasons("0000753479"), ["consultation_letter"])
        recorded = gate.skipped[0]
        self.assertEqual(recorded["inspection_date"], "2026-06-29")
        self.assertEqual(recorded["page_count"], 3)
        self.assertTrue(str(recorded["pdf_path"]).endswith(".pdf"))
        sidecar = gate.ocr_sidecar_path(gate.cache_path(ANDINAS_URL)).read_text(encoding="utf-8")
        self.assertFalse(is_clean(sidecar))
        self.assertTrue(is_consultation_letter(sidecar))

    def test_blessed_care_consultation_is_skipped_and_not_a_clean_visit(self) -> None:
        """A second consultation letter. It is not stored, and it is not given a citation count."""
        _ocr_tools_ready()
        self.assertEqual(_sha256(BLESSED_PDF), "373795d528d39e763ba892be6add506de4865105ad1ef557092a68646c5127eb")
        found = self._read(BLESSED_URL, BLESSED_PDF, "0000754368", "2024-08")
        self.assertIsNone(found)
        self.assertEqual(self._reasons("0000754368"), ["consultation_letter"])
        recorded = gate.skipped[0]
        self.assertEqual(recorded["inspection_date"], "2024-08-06")
        self.assertEqual(recorded["page_count"], 3)
        self.assertTrue(str(recorded["pdf_path"]).endswith(".pdf"))

    def test_blessings_followup_bundle_stores_the_attached_inspection_only(self) -> None:
        """The follow-up day is 01/08/2025. The visit is the attached full report, 11/13/2024.

        The cited parents are 388-76-10135 and 388-112A-0400. ocrmypdf drops the
        0400 heading; the 300 dpi render of that page still has it.
        """
        _ocr_tools_ready()
        self.assertEqual(
            _sha256(BLESSINGS_PDF),
            "1003d833473e0740717332099f758fd873302582ed419e137d12ada03f9b28ae",
        )
        found = self._read(BLESSINGS_URL, BLESSINGS_PDF, "0000754268", "2025-01")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2024-11-13")
        self.assertNotEqual(found["inspection_date"], "2025-01-08")
        self.assertEqual(found["citation_count"], 2)
        self.assertEqual(
            sorted(item["code"].removeprefix("WAC ") for item in found["citations"]),
            ["388-112A-0400", "388-76-10135"],
        )
        self.assertTrue(found["followup_bundle"])
        self.assertEqual(found["page_count"], 5)
        self.assertTrue(str(found["pdf_path"]).endswith(".pdf"))
        self.assertEqual(gate.skipped, [])
        dates = [item.get("inspection_date") for item in [found]]
        self.assertNotIn("2025-01-08", dates)

    def test_brook_visit_date_is_the_date_in_the_letter(self) -> None:
        """The letter says 03/21/2025. The posted month is March, which used to become 2025-03-01."""
        _ocr_tools_ready()
        self.assertEqual(_sha256(BROOK_PDF), "0e298405846223f10a93fb89e3018d9751261cb103e5d9dcc19fdc1dfd98664c")
        found = self._read(BROOK_URL, BROOK_PDF, "0000755079", "2025-03")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2025-03-21")
        self.assertNotEqual(found["inspection_date"], "2025-03-01")
        self.assertEqual(found["citation_count"], 0)
        self.assertEqual(found["source_text"], "ocr")
        self.assertEqual(found["date_source"], "report")
        self.assertEqual(found["page_count"], 1)
        self.assertTrue(str(found["pdf_path"]).endswith(".pdf"))
        self.assertEqual(gate.skipped, [])

    def test_ark_valley_visit_date_is_the_date_in_the_letter(self) -> None:
        """The letter says 11/03/2026. The posted month is November, which used to become 2026-11-01."""
        _ocr_tools_ready()
        self.assertEqual(_sha256(ARK_PDF), "6e9d584053fed8124ed9a949b24c3081d6204e9876384a99fe9738a09019ac29")
        found = self._read(ARK_URL, ARK_PDF, "0000756091", "2026-11")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2026-11-03")
        self.assertNotEqual(found["inspection_date"], "2026-11-01")
        self.assertEqual(found["citation_count"], 0)
        self.assertEqual(found["source_text"], "ocr")
        self.assertEqual(found["page_count"], 1)
        self.assertTrue(str(found["pdf_path"]).endswith(".pdf"))
        self.assertEqual(gate.skipped, [])

    def test_regency_statement_gives_citations_and_is_never_clean(self) -> None:
        """Assisted-living codes are 388-78A. Missing that header used to store this statement as zero citations.

        The form has no "inspection of your ... on [date]" sentence, so the visit is not
        written. The licensee line and the posted month are not a substitute date.
        """
        self.assertEqual(_sha256(REGENCY_PDF), "b2898a93217a234698a4ff7b253aed5448f5055eb3a814bd67af33f59bd54204")
        read = gate.pdf_text(REGENCY_PDF)
        self.assertEqual(read.source, "text")
        self.assertEqual(read.page_count, 11)
        report = parse_wa_report(read.text)
        self.assertGreater(report.citation_count or 0, 0)
        self.assertEqual(
            [code for code, _title in report.citations],
            ["WAC 388-78A-2484", "WAC 388-78A-2474", "WAC 388-78A-2471"],
        )
        self.assertFalse(is_clean(read.text))
        self.assertIsNone(inspection_sentence_date(read.text))
        found = self._read(REGENCY_URL, REGENCY_PDF, "0000001739", "2026-06")
        self.assertIsNone(found)
        self.assertEqual(self._reasons("0000001739"), ["no_visit_date_in_text"])
        recorded = gate.skipped[0]
        self.assertIsNone(recorded["inspection_date"])
        self.assertNotEqual(recorded["inspection_date"], "2026-06-25")
        self.assertNotEqual(recorded["inspection_date"], "2026-06-01")
        self.assertEqual(recorded["page_count"], 11)
        self.assertTrue(str(recorded["pdf_path"]).endswith(".pdf"))

    def test_regency_text_is_stored_with_citations_when_the_sentence_date_is_present(self) -> None:
        """The same statement is a real visit once the inspection sentence names the day. It is never zero."""
        read = gate.pdf_text(REGENCY_PDF)
        text = (
            "The Department completed a full inspection of your Adult Family Home on 04/02/2026 "
            "and found deficiencies.\n"
            + read.text
        )
        report = parse_wa_report(text)
        self.assertGreater(report.citation_count or 0, 0)
        self.assertFalse(is_clean(text))
        dest = gate.CACHE / "regency-with-date.pdf"
        dest.write_bytes(b"%PDF-1.4 synthetic\n")
        wrapped = gate.PdfRead(text, "text", None, page_count=11, pdf_path=str(dest))
        with mock.patch.object(gate, "download", return_value=(dest, None)), mock.patch.object(
            gate, "pdf_text", return_value=wrapped
        ):
            found = gate.read_report(
                {
                    "license_number": "0000001739",
                    "source_url": REGENCY_URL,
                    "doc_type": "inspection",
                    "posted_month": "2026-06",
                }
            )
        self.assertIsNotNone(found)
        assert found is not None
        self.assertGreater(found["citation_count"], 0)
        self.assertEqual(found["citation_count"], report.citation_count)
        self.assertEqual(found["inspection_date"], "2026-04-02")
        self.assertNotEqual(found["inspection_date"], "2026-06-25")
        self.assertNotEqual(found["inspection_date"], "2026-06-01")
        self.assertEqual(found["page_count"], 11)
        self.assertEqual(gate.skipped, [])


BRIGHT_PDF = FIXTURE_DIR / "754098-bright-view.pdf"
HORIZON_PDF = FIXTURE_DIR / "754327-blue-horizon.pdf"
APPLE_PDF = FIXTURE_DIR / "755202-apple.pdf"
ASHTEN_PDF = FIXTURE_DIR / "755537-ashten.pdf"
ANGELWINGS_PDF = FIXTURE_DIR / "755665-angelwings.pdf"
BELOVED_PDF = FIXTURE_DIR / "756266-beloved.pdf"
SKIES_PDF = FIXTURE_DIR / "755587-blue-skies.pdf"
BRIGHT_URL = (
    DSHS
    + "RCSForms/AF/754098/inspections/2025/"
    + "R%20Bright%20View%20Adult%20Family%20Home%20Inc%2053540%2057075%20-NF.pdf"
)
HORIZON_URL = (
    DSHS
    + "RCSForms/AF/754327/inspections/2025/"
    + "R%20Blue%20Horizon%20Adult%20Family%20Home%20LLC%2053387%2058938%20-%20AC.pdf"
)
APPLE_URL = (
    DSHS
    + "RCSForms/AF/755202/inspections/2025/"
    + "R%20Apple%20AFH%20LLC%2059095%2059661%20-%20SW.pdf"
)
ASHTEN_URL = (
    DSHS
    + "RCSForms/AF/755537/inspections/2025/"
    + "R%20Ashten%20Adult%20Family%20Home%20LLC%2063983%2064613%20-%20SW.pdf"
)
ANGELWINGS_URL = (
    DSHS
    + "RCSForms/AF/755665/inspections/2026/"
    + "R%20Angelwings%20Senior%20Care%2073710%2076920%20-%20SW.pdf"
)
BELOVED_URL = (
    DSHS
    + "RCSForms/AF/756266/inspections/2024/"
    + "R%20Beloved%20Homecare%20Inspection%2002-15-2024%20-SW.pdf"
)
SKIES_URL = (
    DSHS
    + "RCSForms/AF/755587/inspections/2025/"
    + "R%20Blue%20Skies%20NW%20AFH%20LLC%2063121%20-%20AC.pdf"
)


def _parents(found: dict) -> list[str]:
    return sorted(item["code"].removeprefix("WAC ") for item in found["citations"])


class RoundFourCountTests(unittest.TestCase):
    """A stored count is distinct parent sections, and it matches the cover list."""

    def setUp(self) -> None:
        self._cache = gate.CACHE
        self._root = gate.local_pdf_root
        self._last_fetch = gate._last_fetch_at
        gate.skipped.clear()
        gate._last_fetch_at = None
        gate.local_pdf_root = None
        self._tmp = tempfile.TemporaryDirectory()
        gate.CACHE = Path(self._tmp.name)

    def tearDown(self) -> None:
        gate.CACHE = self._cache
        gate.local_pdf_root = self._root
        gate._last_fetch_at = self._last_fetch
        gate.skipped.clear()
        self._tmp.cleanup()

    def _reasons(self, license_number: str) -> list[str]:
        return [item["reason"] for item in gate.skipped if item["license_number"] == license_number]

    def _read(self, url: str, pdf: Path, license_number: str, posted_month: str) -> dict | None:
        _seed_cache(url, pdf, gate.CACHE)
        return gate.read_report(
            {
                "license_number": license_number,
                "source_url": url,
                "doc_type": "inspection",
                "posted_month": posted_month,
            }
        )

    def test_subsections_of_one_section_count_once_and_a_same_sentence_twin_does_not(self) -> None:
        """10475-2-a and 10475-2-b are one requirement. A second OCR of that same sentence is not another."""
        text = (
            "The Department found that deficiencies for the following licensing laws and "
            "regulations were corrected:\n"
            "WAC 388-76-10475-2-a, WAC 388-76-10475-2-b, WAC 388-76-10530-2, WAC 388-76-10532-2\n"
            "The Department staff who did the off-site verification:\n"
            "WAC 388-76-10475-2-a Medication Log.\n"
            "This requirement was not met as evidenced by the morning log.\n"
            "WAC 388-76-10475-2-b Medication Log.\n"
            "This requirement was not met as evidenced by the evening log.\n"
            "WAC 388-76-10830 Resident rights Notice of rights and services.\n"
            "This requirement was not met as evidenced by the posted notice.\n"
            "WAC 388-76-10532 Resident rights Department standardized disclosure forms.\n"
            "This requirement was not met as evidenced by the missing form.\n"
        )
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(
            list(check.sections or ()),
            ["388-76-10475", "388-76-10530", "388-76-10532"],
        )

    def test_a_same_sentence_one_digit_pair_without_a_cover_list_is_not_stored(self) -> None:
        """Two OCR spellings of one heading cannot be cross-checked, so the count is not written."""
        text = (
            "WAC 388-76-10485 Medication storage. The adult family home must lock the supply.\n"
            "This requirement was not met as evidenced by the unlocked door.\n"
            "WAC 388-76-10455 Medication storage. The adult family home must lock the supply.\n"
            "This requirement was not met as evidenced by the unlocked door.\n"
        )
        check = cross_check_citations(text)
        self.assertEqual(check.reason, "citation_count_mismatch")
        self.assertIsNone(check.sections)
        self.assertIsNone(check.cover)

    def test_plan_prints_both_sets_when_the_cover_list_disagrees(self) -> None:
        """A mismatch is not a stored visit, and the dry-run shows both sets."""
        from io import StringIO

        skipped_rows = [
            {
                "license_number": "0000755665",
                "source_url": ANGELWINGS_URL,
                "reason": "citation_count_mismatch",
                "inspection_date": "2026-03-06",
                "page_count": 20,
                "pdf_path": "/tmp/wa-gate-pdfs/angelwings.pdf",
                "parsed_sections": "388-76-10165,388-76-10380",
                "cover_sections": "388-76-10165,388-76-10285,388-76-10380",
            }
        ]
        buffer = StringIO()
        with mock.patch.object(gate.sys, "stdout", buffer):
            gate.print_plan(
                [],
                failing=1,
                candidates=1,
                group_a=1,
                group_b=0,
                skipped_rows=skipped_rows,
            )
        text = buffer.getvalue()
        self.assertIn("citation_count_mismatch: 1", text)
        self.assertIn("followup_date_mismatch: 0", text)
        self.assertIn(
            "parsed=388-76-10165,388-76-10380  cover=388-76-10165,388-76-10285,388-76-10380",
            text,
        )

    def test_bright_view_counts_seven_parent_sections(self) -> None:
        """10475 is cited under several subsections, and a duplicate page read 10161 as 10181."""
        _ocr_tools_ready()
        self.assertEqual(
            _sha256(BRIGHT_PDF),
            "1e1303e93c01596bd68fb4a4748bb4090b4f69044deae0aa72e31ff91e130580",
        )
        found = self._read(BRIGHT_URL, BRIGHT_PDF, "0000754098", "2025-01")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2025-01-29")
        self.assertEqual(found["citation_count"], 7)
        self.assertEqual(
            _parents(found),
            [
                "388-76-10161",
                "388-76-10201",
                "388-76-10350",
                "388-76-10380",
                "388-76-10475",
                "388-76-10530",
                "388-76-10532",
            ],
        )
        self.assertEqual(found["page_count"], 18)
        self.assertTrue(found["followup_bundle"])

    def test_blue_horizon_counts_the_three_cover_sections(self) -> None:
        """10900 was read as 10800, and the 10705 header was not at the start of the line."""
        _ocr_tools_ready()
        self.assertEqual(
            _sha256(HORIZON_PDF),
            "cdfd4c19699bd761f9b51a3c594f4f8b134bfdec1d9d10ba63ab81722cf36ebe",
        )
        found = self._read(HORIZON_URL, HORIZON_PDF, "0000754327", "2025-03")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2025-03-07")
        self.assertEqual(found["citation_count"], 3)
        self.assertEqual(
            _parents(found),
            ["388-76-10420", "388-76-10705", "388-76-10900"],
        )

    def test_apple_counts_one_section_when_the_page_was_read_twice(self) -> None:
        """Both not-met blocks are 388-76-10805. One OCR of that page said 388-78-10805."""
        _ocr_tools_ready()
        self.assertEqual(
            _sha256(APPLE_PDF),
            "e6a9d983f4b0b8dec7d132b91024a920486f2efc0e4080af39041e65f4e58686",
        )
        found = self._read(APPLE_URL, APPLE_PDF, "0000755202", "2025-05")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2025-05-07")
        self.assertEqual(found["citation_count"], 1)
        self.assertEqual(_parents(found), ["388-76-10805"])

    def test_ashten_counts_only_the_background_check_section(self) -> None:
        """The duplicate page read 388-76-10161 as 388-78-40164. The sentence is the same heading."""
        _ocr_tools_ready()
        self.assertEqual(
            _sha256(ASHTEN_PDF),
            "17001aecbbcf01e1f82c3b2e45e6ed99e4ddcb03476ed06532d37b97adf4284a",
        )
        found = self._read(ASHTEN_URL, ASHTEN_PDF, "0000755537", "2025-08")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2025-08-14")
        self.assertEqual(found["citation_count"], 1)
        self.assertEqual(_parents(found), ["388-76-10161"])

    def test_angelwings_parses_every_page_and_skips_when_one_section_is_missing(self) -> None:
        """Later pages prefix WAC with junk. The cover lists 10285, and no page of this file has that block."""
        _ocr_tools_ready()
        self.assertEqual(
            _sha256(ANGELWINGS_PDF),
            "29fb75e8693cc1e0c309bd513720b0c20ca633ed01cf9d24a22ef7b1ad4b39f9",
        )
        found = self._read(ANGELWINGS_URL, ANGELWINGS_PDF, "0000755665", "2026-03")
        self.assertIsNone(found)
        self.assertEqual(self._reasons("0000755665"), ["citation_count_mismatch"])
        recorded = gate.skipped[0]
        self.assertEqual(recorded["page_count"], 20)
        self.assertEqual(recorded["inspection_date"], "2026-03-06")
        self.assertEqual(
            recorded["parsed_sections"],
            "388-76-10165,388-76-10265,388-76-10350,388-76-10380,388-76-10430,"
            "388-76-10490,388-76-10522,388-76-10532,388-76-10650,388-76-10715,388-76-10750",
        )
        self.assertEqual(
            recorded["cover_sections"],
            "388-76-10165,388-76-10265,388-76-10285,388-76-10350,388-76-10380,"
            "388-76-10430,388-76-10490,388-76-10522,388-76-10532,388-76-10650,"
            "388-76-10715,388-76-10750",
        )
        self.assertNotIn("388-76-10285", recorded["parsed_sections"])

    def test_beloved_cross_check_is_nine_distinct_sections(self) -> None:
        """10485 is medication storage and 10455 is medication administration. The cover lists both."""
        _ocr_tools_ready()
        self.assertEqual(
            _sha256(BELOVED_PDF),
            "b84e0c1cc3fcd2cf5ba076f287f5289250374141974e23fb2b7f8a80403473d9",
        )
        found = self._read(BELOVED_URL, BELOVED_PDF, "0000756266", "2024-02")
        self.assertIsNotNone(found)
        assert found is not None
        self.assertEqual(found["inspection_date"], "2024-02-15")
        self.assertEqual(found["citation_count"], 9)
        self.assertEqual(
            _parents(found),
            [
                "388-76-10191",
                "388-76-10285",
                "388-76-10290",
                "388-76-10430",
                "388-76-10455",
                "388-76-10485",
                "388-76-10530",
                "388-76-10845",
                "388-76-10895",
            ],
        )
        self.assertEqual(found["page_count"], 19)
        self.assertNotEqual(found["citation_count"], 8)

    def test_blue_skies_is_skipped_or_stored_as_the_clean_letter(self) -> None:
        """A stored Blue Skies visit is the clean letter on 07/29/2025. A date clash is a skip.

        The page is license 755587 and it says found no deficiencies. Tesseract
        5.3.4 reads 07/29/2025 on both passes, so the visit is stored. Tesseract
        5.5.0 disagrees with itself, and the gate skips. Either result is
        accepted. A stored visit on another date is not. The re-read is
        tesseract. The gate does not call ghostscript.
        """
        from datetime import date
        from io import StringIO

        _ocr_tools_ready()
        self.assertEqual(
            _sha256(SKIES_PDF),
            "cd109007da869b5063db70a05cb6ce2c261cf54e660dc779378466fc0d756b6a",
        )
        called: list[str] = []
        real_run = gate.subprocess.run

        def spy(args: object, *pos: object, **kwargs: object) -> object:
            argv = list(args) if isinstance(args, (list, tuple)) else [str(args)]
            called.append(Path(str(argv[0])).name)
            return real_run(args, *pos, **kwargs)  # type: ignore[arg-type]

        with mock.patch.object(gate.subprocess, "run", side_effect=spy):
            found = self._read(SKIES_URL, SKIES_PDF, "0000755587", "2025-07")
        self.assertNotIn("gs", called)
        self.assertIn("ocrmypdf", called)
        recorded = next(
            (item for item in gate.skipped if item["license_number"] == "0000755587"),
            None,
        )
        if found is None:
            self.assertIsNotNone(recorded)
            assert recorded is not None
            if recorded["reason"] == "date_ocr_disagree":
                self.assertIsNone(recorded["inspection_date"])
                self.assertNotEqual(recorded["first_date"], recorded["reread_date"])
                self.assertIn("tesseract", called)
        else:
            self.assertEqual(found["license_number"], "0000755587")
            self.assertEqual(found["inspection_date"], "2025-07-29")
            self.assertEqual(found["citation_count"], 0)
            self.assertEqual(found["citations"], [])
            self.assertEqual(found["source_text"], "ocr")
            self.assertIsNone(recorded)
            self.assertIn("tesseract", called)
            # A re-read that names another day is still a skip, on this engine's text.
            gate.skipped.clear()
            with mock.patch.object(gate, "reread_date", return_value=date(2025, 7, 23)):
                disagreed = self._read(SKIES_URL, SKIES_PDF, "0000755587", "2025-07")
            self.assertIsNone(disagreed)
            recorded = next(item for item in gate.skipped if item["license_number"] == "0000755587")
            self.assertEqual(recorded["reason"], "date_ocr_disagree")
            self.assertEqual(recorded["first_date"], "2025-07-29")
            self.assertEqual(recorded["reread_date"], "2025-07-23")
            self.assertIsNone(recorded["inspection_date"])
        if recorded is not None and recorded["reason"] == "date_ocr_disagree":
            buffer = StringIO()
            with mock.patch.object(gate.sys, "stdout", buffer):
                gate.print_plan([], failing=1, candidates=1, group_a=1, group_b=0)
            text = buffer.getvalue()
            self.assertIn("date_ocr_disagree: 1", text)
            self.assertIn(
                f"first={recorded['first_date']}  reread={recorded['reread_date']}",
                text,
            )
            self.assertNotIn(f"{recorded['reread_date']}  citations=", text)


class RoundSixSectionTests(unittest.TestCase):
    """A parent is the whole section id. A cross-reference in the findings is not one."""

    def test_cover_subsections_collapse_and_a_six_digit_section_stays_whole(self) -> None:
        """10430's suffixes are one parent. 101632 is not a suffix of 10163."""
        text = (
            "The Department found that deficiencies for the following licensing laws and "
            "regulations were corrected: "
            "10430-2-d, 10430-2-c, 101632-1, 10163-1, 10163, 10163-2\n"
            "The Department staff who did the inspection:\n"
        )
        sections = cover_letter_sections(text)
        self.assertEqual(
            sections,
            frozenset({"388-76-10430", "388-76-101632", "388-76-10163"}),
        )

    def test_a_cross_reference_inside_a_not_met_block_is_not_a_citation(self) -> None:
        """10475 is named inside the 10430 findings. The heading above the not-met line is 10430."""
        text = (
            "The Department found that deficiencies for the following licensing laws and "
            "regulations were corrected:\n"
            "WAC 388-76-10430\n"
            "The Department staff who did the inspection:\n"
            "WAC 388-76-10430 Medication system.\n"
            "The medication log is kept current as required in WAC 388-76-10475.\n"
            "This requirement was not met as evidenced by the missing log.\n"
        )
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(list(check.sections or ()), ["388-76-10430"])
        self.assertNotIn("388-76-10475", check.parsed)

    def test_arise_keeps_the_six_digit_fingerprint_section(self) -> None:
        """101632 is National fingerprint background check. It is not trimmed to 10163.

        10475, 10161, and 10181 are named inside those blocks. They are not headings.
        """
        text = (FIXTURE_DIR / "757062-arise.txt").read_text(encoding="utf-8")
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(
            set(check.sections or ()),
            {"388-76-10163", "388-76-101632", "388-76-10430"},
        )
        self.assertEqual(len(check.sections or ()), 3)
        for absent in ("388-76-10475", "388-76-10161", "388-76-10181"):
            self.assertNotIn(absent, check.parsed)

    def test_beloved_afh_stays_one_section_when_a_duplicate_page_misreads_one_digit(self) -> None:
        """The cover lists 388-76-10380. A second copy of that page read the code as 10360."""
        text = (FIXTURE_DIR / "756436-beloved-afh.txt").read_text(encoding="utf-8")
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(list(check.sections or ()), ["388-76-10380"])

    def test_bobndi_adds_the_two_training_sections_the_old_pattern_dropped(self) -> None:
        """388-112A-0050 and 388-112A-0600 are headings above a not-met line, not cross-references."""
        text = (FIXTURE_DIR / "755584-bobndi.txt").read_text(encoding="utf-8")
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(len(check.sections or ()), 12)
        self.assertEqual(
            set(check.sections or ()),
            {
                "388-76-10130",
                "388-76-10165",
                "388-76-10198",
                "388-76-10255",
                "388-76-10320",
                "388-76-10375",
                "388-76-10522",
                "388-76-10532",
                "388-76-10650",
                "388-76-10845",
                "388-112A-0050",
                "388-112A-0600",
            },
        )

    def test_bakhita_counts_each_training_heading_in_the_not_met_group(self) -> None:
        """One not-met line closes the group of headings above it. 388-112A-0050 is only a cross-reference."""
        text = (FIXTURE_DIR / "757168-bakhita.txt").read_text(encoding="utf-8")
        check = cross_check_citations(text)
        self.assertIsNone(check.reason)
        self.assertEqual(
            set(check.sections or ()),
            {
                "388-76-10130",
                "388-76-10135",
                "388-112A-0080",
                "388-112A-0610",
                "388-112A-0710",
                "388-112A-0720",
            },
        )
        self.assertNotIn("388-112A-0050", check.parsed)
        self.assertNotIn("388-76-10750", check.parsed)


class ToolCheckTests(unittest.TestCase):
    def test_missing_tesseract_stops_before_any_report_is_read(self) -> None:
        """A missing tool exits non-zero and names the tool. No report is read."""

        def which(name: str) -> str | None:
            if name == "tesseract":
                return None
            return f"/usr/bin/{name}"

        with mock.patch.object(gate.shutil, "which", side_effect=which):
            with mock.patch.object(gate, "load_env", side_effect=AssertionError("ran")):
                with mock.patch.object(gate, "plan", side_effect=AssertionError("ran")):
                    with mock.patch.object(
                        sys, "argv", ["backfill", "--inventory", "/does/not/exist.json"]
                    ):
                        with self.assertRaises(SystemExit) as caught:
                            gate.main()
        message = str(caught.exception)
        self.assertIn("tesseract", message)
        self.assertNotIn("ocrmypdf", message)
        self.assertNotEqual(caught.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
