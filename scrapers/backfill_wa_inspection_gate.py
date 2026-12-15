#!/usr/bin/env python3
"""Fill Washington inspection rows from DSHS reports.

A live page fails the inspection gate when it has no row with a date, a
source URL, and a citation count. DSHS posts those reports on the forms
page. This script reads the PDF, keeps the row only when the license on
the report matches the roster, and stores one citation row per printed
WAC heading. A heading printed again with its own finding is another row.
The citation count is that number of rows.

A text layer shorter than the parser's readable minimum is sent through
OCRmyPDF. OCR text is kept only when the whole report contains the home's
license and a visit date. A file that still cannot be read is skipped.
It is not stored as zero.

A visit is stored with zero citations only when is_clean is true. A
consultation letter, a report with no inspection date in the text, and a
report whose citations could not be parsed are skipped. The visit day is
the date in "inspection of your ... on [date]". On a scan, that date is
read twice: once from the ocrmypdf text, and again from a 300 dpi
pypdfium2 render of the page run through tesseract. The two dates must
be the same. If they differ, the file is skipped and both dates are
printed. Ghostscript is not used. The letterhead, the received stamp,
and the posted month are not the visit day. A cited parent is 388-76 or
388-78 (5 or 6 digits), 388-78A (4 to 6 digits), or 388-112A (4 digits).
388-76-101632 is its own parent. Only a heading above "This requirement
was not met" counts. When a letter lists the corrected WAC sections, the
parsed parent sections must be that same set. A different set is skipped
and not stored. If ocrmypdf dropped a heading the cover lists, the 300 dpi
render can add that heading and no other.

Each home is decided from its newest posted report only. A skipped newest
report does not fall through to an older clean letter. The one exception
is an HTML error page, and only when the next file is the same posting.
A follow-up bundle is not a visit on the follow-up day. It is the attached
full inspection: the date in "Full report dated ...", checked again on
the 300 dpi render, and only when that date is also the statement's own
header date, with that statement's citations. The 36-month gate then sees
that earlier date, not the follow-up. The script stops at startup when
ocrmypdf, tesseract, or pypdfium2 is missing. It does not skip the file
and continue.

Group A is a publishable Washington adult family home with no inspection.
Group B is any publishable Washington home whose newest visit is older
than 36 months. Dry-run is the default. It does not write the database.

    python3 scrapers/backfill_wa_inspection_gate.py \\
        --local-pdf-root /Users/blakejones/Developer/starlynncare-scans/.firecrawl/wa-pdfs

--apply is the write. Blake runs that after reading the dry-run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRAPERS = Path(__file__).resolve().parent
if str(SCRAPERS) not in sys.path:
    sys.path.insert(0, str(SCRAPERS))

from _wa_row_keys import plan_inserts  # noqa: E402
from wa_report_parse import (  # noqa: E402
    MIN_READABLE_CHARS,
    CitationCrossCheck,
    _readable_body,
    citation_text_unparsed,
    cover_letter_sections,
    cross_check_citations,
    followup_full_inspection_date,
    inspection_sentence_date,
    is_clean,
    is_consultation_letter,
    is_followup_bundle,
    license_in_pdf_url,
    parse_wa_report,
    same_license,
    sentence_is_followup,
    statement_header_dates,
    statement_license_digits,
    supplement_missing_sections,
)

CACHE = Path("/tmp/wa-gate-pdfs")
AGENCY = "WA DSHS ADSA"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
_US_DATE = re.compile(r"\b\d{2}/\d{2}/\d{4}\b")
_FETCH_LOCK = threading.Lock()
_SKIP_LOCK = threading.Lock()
_last_fetch_at: float | None = None
local_pdf_root: Path | None = None
skipped: list[dict[str, Any]] = []

# Group A keeps the adult-family-home limit. Group B does not: one stale
# home is an assisted-living facility.
GROUP_A_SQL = """
SELECT f.id, f.license_number, 'A'::text AS cohort, NULL::date AS newest_visit
FROM facilities f
WHERE f.publishable
  AND f.state_code = 'WA'
  AND f.facility_type = 'AFH'
  AND NOT EXISTS (
      SELECT 1 FROM inspections i WHERE i.facility_id = f.id
  )
"""

GROUP_B_SQL = """
SELECT
    f.id,
    f.license_number,
    'B'::text AS cohort,
    (
        SELECT max(i.inspection_date)
        FROM inspections i
        WHERE i.facility_id = f.id
    ) AS newest_visit
FROM facilities f
WHERE f.publishable
  AND f.state_code = 'WA'
  AND (
      SELECT max(i.inspection_date)
      FROM inspections i
      WHERE i.facility_id = f.id
  ) < current_date - interval '36 months'
"""

# posted_month is YYYY-MM. A report from the same month as the newest visit
# is not a newer visit. Group A has no visit, so every posted PDF qualifies.
INVENTORY_WHERE = """
w.doc_type IN ('inspection', 'investigation')
  AND w.posted_month ~ '^[0-9]{4}-[0-9]{2}$'
  AND w.source_url ILIKE '%.pdf'
  AND (
      m.cohort = 'A'
      OR w.posted_month > to_char(m.newest_visit, 'YYYY-MM')
  )
"""

COUNTS_SQL = f"""
SELECT
    (SELECT count(*) FROM ({GROUP_A_SQL}) AS group_a) AS group_a,
    (SELECT count(*) FROM ({GROUP_B_SQL}) AS group_b) AS group_b
"""

REPORTS_SQL = f"""
WITH missing AS (
    {GROUP_A_SQL}
    UNION ALL
    {GROUP_B_SQL}
)
SELECT
    m.license_number,
    m.cohort,
    w.source_url,
    w.posted_month,
    w.doc_type,
    w.local_path
FROM wa_pdf_inventory w
JOIN missing m ON m.id = w.facility_id
WHERE {INVENTORY_WHERE}
ORDER BY m.license_number, w.posted_month DESC
"""


@dataclass(frozen=True)
class PdfRead:
    text: str
    source: str
    skip_reason: str | None = None
    page_count: int | None = None
    pdf_path: str | None = None


def load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for name in (".env.local", ".env"):
        path = REPO_ROOT / name
        if path.is_file():
            load_dotenv(path)
            return


def database_url() -> str | None:
    return os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")


def clear_skipped() -> None:
    with _SKIP_LOCK:
        skipped.clear()


def note_skip(
    license_number: str,
    url: str,
    reason: str,
    *,
    visit_date: str | None = None,
    page_count: int | None = None,
    pdf_path: str | None = None,
    parsed_sections: str | None = None,
    cover_sections: str | None = None,
    first_date: str | None = None,
    reread_date: str | None = None,
) -> None:
    print(f"  skip {license_number} {reason}: {url}", file=sys.stderr)
    row: dict[str, Any] = {
        "license_number": license_number,
        "source_url": url,
        "reason": reason,
        "inspection_date": visit_date,
        "page_count": page_count,
        "pdf_path": pdf_path,
    }
    if parsed_sections is not None:
        row["parsed_sections"] = parsed_sections
    if cover_sections is not None:
        row["cover_sections"] = cover_sections
    if first_date is not None:
        row["first_date"] = first_date
    if reread_date is not None:
        row["reread_date"] = reread_date
    with _SKIP_LOCK:
        skipped.append(row)


def require_tools() -> None:
    """Stop before any report is read when a tool this script calls is missing.

    A missing tool is not a skipped file. The process exits non-zero and
    names every tool that is absent.
    """
    missing: list[str] = []
    for name in ("ocrmypdf", "tesseract"):
        if shutil.which(name) is None:
            missing.append(name)
    try:
        import pypdfium2  # noqa: F401
    except ImportError:
        missing.append("pypdfium2")
    if not missing:
        return
    label = "tool" if len(missing) == 1 else "tools"
    names = ", ".join(missing)
    sys.exit(f"Missing required {label}: {names}. Install it and re-run. Nothing was read.")


def load_reports_from_db() -> tuple[list[dict[str, Any]], int, int]:
    import psycopg
    from psycopg.rows import dict_row

    url = database_url()
    if not url:
        sys.exit("DATABASE_URL is not set. Dry-run reads the database and does not write it.")
    with psycopg.connect(url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(COUNTS_SQL)
            counts = cur.fetchone()
            cur.execute(REPORTS_SQL)
            rows = list(cur.fetchall())
    group_a = int(counts["group_a"])
    group_b = int(counts["group_b"])
    reports = [
        {
            "license_number": row["license_number"],
            "source_url": row["source_url"],
            "posted_month": row["posted_month"],
            "doc_type": row["doc_type"],
            "local_path": row["local_path"],
            "cohort": row["cohort"],
        }
        for row in rows
    ]
    return reports, group_a, group_b


def _plumber_text(path: Path) -> tuple[str, int]:
    import pdfplumber

    with pdfplumber.open(str(path)) as pdf:
        text = "\n".join((page.extract_text() or "") for page in pdf.pages)
        return text, len(pdf.pages)


def starts_with_pdf(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(8).startswith(b"%PDF")
    except OSError:
        return False


def ocr_sidecar_path(path: Path) -> Path:
    """Cached OCR text sits next to the cache file as <digest>.ocr.txt."""
    return path.with_name(f"{path.stem}.ocr.txt")


def ocr_text(path: Path) -> tuple[str | None, str | None]:
    """Sidecar text from ocrmypdf, or (None, reason) when the file must be skipped.

    The original PDF is never overwritten. A missing tool or a failed run
    is not a clean visit.
    """
    cached = ocr_sidecar_path(path)
    if cached.is_file() and cached.stat().st_size > 0:
        return cached.read_text(encoding="utf-8", errors="replace"), None
    if shutil.which("ocrmypdf") is None:
        print(f"  ocrmypdf is not on PATH; skipping {path.name}", file=sys.stderr)
        return None, "ocrmypdf is not on PATH"
    with tempfile.TemporaryDirectory(prefix="wa-gate-ocr-") as tmp:
        tmp_dir = Path(tmp)
        sidecar = tmp_dir / "sidecar.txt"
        output_pdf = tmp_dir / "ocr.pdf"
        try:
            subprocess.run(
                [
                    "ocrmypdf",
                    "--force-ocr",
                    "--sidecar",
                    str(sidecar),
                    str(path),
                    str(output_pdf),
                ],
                check=True,
                capture_output=True,
                timeout=180,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
            detail = ""
            stderr = getattr(exc, "stderr", None)
            if isinstance(stderr, bytes):
                detail = stderr.decode("utf-8", "replace")[-400:]
            print(f"  OCR failed {path.name}: {detail or exc}", file=sys.stderr)
            return None, "OCR failed"
        if not sidecar.is_file():
            print(f"  OCR failed {path.name}: no sidecar", file=sys.stderr)
            return None, "OCR failed"
        text = sidecar.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        return None, "OCR failed"
    cached.write_text(text, encoding="utf-8")
    return text, None


# The re-read of "Full report dated" allows one OCR misspelling of "report"
# ("repart"). The date is still the date in that sentence.
_REREAD_FULL_REPORT = re.compile(
    r"corrected the violations listed in the Full\s+\w{4,12}\s+dated\s+(\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)
_REREAD_DPI = 300


def _us_date(raw: str) -> date | None:
    try:
        return datetime.strptime(raw, "%m/%d/%Y").date()
    except ValueError:
        return None


def reread_full_report_date(text: str) -> date | None:
    """Date Y from the 300 dpi text of "Full report dated Y"."""
    match = _REREAD_FULL_REPORT.search(re.sub(r"\s+", " ", text or ""))
    if not match:
        return None
    return _us_date(match.group(1))


def reread_bundle_date(text: str) -> date | None:
    """The full inspection day on a 300 dpi re-read of a follow-up bundle.

    Wording B never prints "Full report dated". The re-read uses the same
    confirmed day as the first read, and it has to be on the statement
    header. The follow-up sentence is not that day.
    """
    followup_day = inspection_sentence_date(text)
    headers = statement_header_dates(text)
    # Wording A already re-reads "Full report dated". Keep that day when the
    # statement header carries it, so a scan that passed before still passes.
    legacy = reread_full_report_date(text)
    if legacy is not None and legacy in headers and legacy != followup_day:
        return legacy
    found = followup_full_inspection_date(text)
    if found is not None and found in headers and found != followup_day:
        return found
    remaining = headers - ({followup_day} if followup_day is not None else set())
    if len(remaining) == 1:
        return next(iter(remaining))
    return None


def _page_text_300(pdf: Any, index: int) -> str:
    """Tesseract text of one page rendered at 300 dpi by pypdfium2."""
    page = pdf[index]
    bitmap = page.render(scale=_REREAD_DPI / 72)
    image = bitmap.to_pil()
    with tempfile.TemporaryDirectory(prefix="wa-gate-page-") as tmp:
        png = Path(tmp) / "page.png"
        image.save(png)
        proc = subprocess.run(
            ["tesseract", str(png), "stdout", "--psm", "6"],
            check=True,
            capture_output=True,
            timeout=90,
        )
    return proc.stdout.decode("utf-8", "replace")


def document_text_300(path: Path) -> str:
    """Every page, rendered at 300 dpi and read by tesseract.

    ocrmypdf sometimes drops a heading that this render still has. The date
    re-read stops at the first page with a date. Citation headings are later.
    """
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(path))
    try:
        return "\n".join(_page_text_300(pdf, index) for index in range(len(pdf)))
    finally:
        pdf.close()


def citation_check(text: str, *, source: str, path: Path | None) -> CitationCrossCheck:
    """Parent sections, with a 300 dpi second look when the cover lists more.

    The second look can only add a section the cover already lists. The visit
    is stored only when the combined set is that cover set.
    """
    check = cross_check_citations(text)
    if source != "ocr" or path is None or check.cover is None:
        return check
    if not (set(check.parsed) < set(check.cover)):
        return check
    try:
        rendered = document_text_300(path)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        return check
    return supplement_missing_sections(check, rendered)


def reread_date(path: Path, extract: Any) -> date | None:
    """The visit date from a 300 dpi re-read. Pages stop once the date is found.

    Rendering uses pypdfium2. Ghostscript is not called. A missing tesseract
    or pypdfium2 raises; the caller does not keep the first OCR date instead.
    """
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(path))
    try:
        chunks: list[str] = []
        for index in range(len(pdf)):
            chunks.append(_page_text_300(pdf, index))
            found = extract("\n".join(chunks))
            if found is not None:
                return found
        return None
    finally:
        pdf.close()


def _iso_date(value: date | None) -> str:
    return value.isoformat() if value is not None else "none"


def pdf_text(path: Path) -> PdfRead:
    """Text from one PDF. A short text layer is replaced by that file's OCR text."""
    text, pages = _plumber_text(path)
    pdf_path = str(path)
    if len(_readable_body(text)) >= MIN_READABLE_CHARS:
        return PdfRead(text, "text", None, page_count=pages, pdf_path=pdf_path)
    ocr, reason = ocr_text(path)
    if not ocr:
        return PdfRead(text, "text", reason or "OCR failed", page_count=pages, pdf_path=pdf_path)
    return PdfRead(ocr, "ocr", None, page_count=pages, pdf_path=pdf_path)


def _ocr_has_license(text: str, license_number: str) -> bool:
    """True when the whole OCR text contains this license, with or without zeros."""
    for match in re.finditer(r"(?<!\d)(\d{4,12})(?!\d)", text or ""):
        if same_license(license_number, match.group(1)):
            return True
    return False


def ocr_skip_reason(text: str, license_number: str) -> str | None:
    """Why this OCR text cannot be stored. None means the guards passed.

    The license and the visit date are checked on the whole report. A later
    page can carry a WAC citation without repeating the letterhead.
    """
    if len(_readable_body(text)) < MIN_READABLE_CHARS:
        return "OCR text still under 180 readable characters"
    if not _ocr_has_license(text, license_number):
        return "OCR text lacks license"
    if _US_DATE.search(text or "") is None:
        return "OCR text lacks a visit date"
    return None


def cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode()).hexdigest()[:24]
    return CACHE / f"{digest}.pdf"


def local_pdf_candidate(local_path: str | None) -> Path | None:
    """The inventory file when it exists under --local-pdf-root.

    local_path may be that absolute path, a path relative to the root, or
    an absolute path from another machine whose wa-pdfs tail matches.
    """
    if not local_path or local_pdf_root is None:
        return None
    root = local_pdf_root.expanduser().resolve()
    raw = Path(local_path)
    candidates: list[Path] = []
    if raw.is_absolute():
        candidates.append(raw)
    else:
        candidates.append(root / raw)
    parts = raw.parts
    if "wa-pdfs" in parts:
        tail = Path(*parts[parts.index("wa-pdfs") + 1 :])
        if tail.parts:
            candidates.append(root / tail)
            candidates.append(root / ".firecrawl" / "wa-pdfs" / tail)
    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if not resolved.is_file():
            continue
        try:
            resolved.relative_to(root)
        except ValueError:
            continue
        return resolved
    return None


def _begin_fetch() -> None:
    """Wait so network fetches stay at one request per second."""
    global _last_fetch_at
    with _FETCH_LOCK:
        now = time.monotonic()
        if _last_fetch_at is not None:
            wait = _last_fetch_at + 1.0 - now
            if wait > 0:
                time.sleep(wait)
                now = time.monotonic()
        _last_fetch_at = now


def _fetch_bytes(url: str) -> tuple[bytes | None, str | None]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error: Exception | None = None
    for _attempt in range(2):
        _begin_fetch()
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read(), None
        except Exception as exc:
            last_error = exc
    print(f"  fetch failed {url[:80]}: {last_error}", file=sys.stderr)
    return None, "fetch failed"


def download(url: str, local_path: str | None = None) -> tuple[Path | None, str | None]:
    """Cache path for one PDF, or (None, reason). HTML is never left in the cache."""
    dest = cache_path(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0 and starts_with_pdf(dest):
        return dest, None
    if dest.exists():
        dest.unlink()
    local = local_pdf_candidate(local_path)
    if local is not None:
        if not starts_with_pdf(local):
            return None, "file is not a PDF"
        shutil.copyfile(local, dest)
        if not starts_with_pdf(dest):
            dest.unlink(missing_ok=True)
            return None, "file is not a PDF"
        return dest, None
    data, reason = _fetch_bytes(url)
    if data is None:
        return None, reason or "fetch failed"
    if not data.startswith(b"%PDF"):
        if dest.exists():
            dest.unlink()
        return None, "file is not a PDF"
    dest.write_bytes(data)
    return dest, None


def _mismatch_fields(check: CitationCrossCheck) -> dict[str, str]:
    """Both sets, for a skip line. Empty is a dash so the two sides stay visible."""
    parsed = ",".join(sorted(check.parsed)) if check.parsed else "-"
    if check.cover is None:
        cover = "-"
    else:
        cover = ",".join(check.cover) if check.cover else "-"
    return {"parsed_sections": parsed, "cover_sections": cover}


def _has_identical_repeat(rows: object) -> bool:
    """True when a later heading repeats an earlier finding block verbatim."""
    for row in rows:  # type: ignore[union-attr]
        if getattr(row, "repeat_identical_block", False):
            return True
    return False


def _checked_citations(check: CitationCrossCheck) -> list[dict[str, Any]]:
    return [
        {"code": row.code, "description": row.title, "ordinal": row.ordinal}
        for row in check.rows
    ]


def read_report_result(row: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """One posted PDF, plus the skip reason when it cannot be stored.

    Zero citations are written only when is_clean is true. Anything else is
    a positive citation count, or a skip. There is no other path.
    """
    url = row["source_url"]
    license_number = row["license_number"]

    def skip(
        reason: str,
        *,
        visit_date: str | None = None,
        page_count: int | None = None,
        pdf_path: str | None = None,
        parsed_sections: str | None = None,
        cover_sections: str | None = None,
        first_date: str | None = None,
        reread_date: str | None = None,
    ) -> tuple[None, str]:
        note_skip(
            license_number,
            url,
            reason,
            visit_date=visit_date,
            page_count=page_count,
            pdf_path=pdf_path,
            parsed_sections=parsed_sections,
            cover_sections=cover_sections,
            first_date=first_date,
            reread_date=reread_date,
        )
        return None, reason

    path, reason = download(url, row.get("local_path"))
    if path is None:
        return skip(reason or "fetch failed")
    if not starts_with_pdf(path):
        path.unlink(missing_ok=True)
        return skip("file is not a PDF", pdf_path=str(path))
    try:
        read = pdf_text(path)
    except Exception as exc:
        print(f"  unreadable {license_number} {url[:80]}: {exc}", file=sys.stderr)
        return skip("unreadable", pdf_path=str(path))
    pages = read.page_count
    pdf_path = read.pdf_path or str(path)
    sentence = inspection_sentence_date(read.text) if read.text else None
    visit_date = sentence.isoformat() if sentence else None
    if read.skip_reason:
        return skip(read.skip_reason, visit_date=visit_date, page_count=pages, pdf_path=pdf_path)
    if read.source == "ocr":
        guard = ocr_skip_reason(read.text, license_number)
        if guard:
            return skip(guard, visit_date=visit_date, page_count=pages, pdf_path=pdf_path)
    text = read.text
    parsed = parse_wa_report(text)
    folder = license_in_pdf_url(url)
    if folder and not same_license(license_number, folder):
        return skip("mismatched license", visit_date=visit_date, page_count=pages, pdf_path=pdf_path)
    if parsed.license_digits and not same_license(license_number, parsed.license_digits):
        return skip("mismatched license", visit_date=visit_date, page_count=pages, pdf_path=pdf_path)
    if _has_identical_repeat(parsed.rows):
        return skip(
            "citation_repeat_identical_block",
            visit_date=visit_date,
            page_count=pages,
            pdf_path=pdf_path,
        )
    # A follow-up letter is not a full inspection. The visit is the earlier
    # day the letter confirms, and only when a licensee line on that
    # statement carries the same day. A follow-up sentence that is not
    # classified as a bundle still must not be stored on the follow-up day.
    # The citation count is the cross-checked parent set.
    if is_followup_bundle(text) or sentence_is_followup(text):
        full_date = followup_full_inspection_date(text)
        sod_license = statement_license_digits(text)
        check = citation_check(text, source=read.source, path=path)
        recorded = full_date.isoformat() if full_date else None
        if check.reason:
            return skip(
                check.reason,
                visit_date=recorded,
                page_count=pages,
                pdf_path=pdf_path,
                **_mismatch_fields(check),
            )
        if full_date is None:
            return skip(
                "followup_date_unresolved",
                visit_date=visit_date,
                page_count=pages,
                pdf_path=pdf_path,
            )
        header_dates = statement_header_dates(text)
        if full_date not in header_dates:
            return skip(
                "followup_date_mismatch",
                visit_date=recorded,
                page_count=pages,
                pdf_path=pdf_path,
            )
        if (
            sod_license
            and same_license(license_number, sod_license)
            and check.sections
        ):
            if read.source == "ocr":
                agreed = reread_date(path, reread_bundle_date)
                if agreed != full_date:
                    return skip(
                        "date_ocr_disagree",
                        page_count=pages,
                        pdf_path=pdf_path,
                        first_date=_iso_date(full_date),
                        reread_date=_iso_date(agreed),
                    )
            if _has_identical_repeat(check.rows):
                return skip(
                    "citation_repeat_identical_block",
                    visit_date=recorded,
                    page_count=pages,
                    pdf_path=pdf_path,
                )
            result = {
                "license_number": license_number,
                "inspection_date": full_date.isoformat(),
                "citation_count": len(check.rows),
                "source_url": url,
                "doc_type": row.get("doc_type"),
                "citations": _checked_citations(check),
                "date_source": "full_report",
                "source_text": read.source,
                "page_count": pages,
                "pdf_path": pdf_path,
                "followup_bundle": True,
            }
            if row.get("cohort"):
                result["cohort"] = row["cohort"]
            return result, None
        return skip(
            "followup_bundle_unparsed",
            visit_date=recorded,
            page_count=pages,
            pdf_path=pdf_path,
        )
    if is_consultation_letter(text):
        return skip("consultation_letter", visit_date=visit_date, page_count=pages, pdf_path=pdf_path)
    if sentence is None:
        return skip("no_visit_date_in_text", page_count=pages, pdf_path=pdf_path)
    if is_clean(text):
        count = 0
        citations: list[dict[str, Any]] = []
    elif parsed.citation_count is not None and parsed.citation_count > 0:
        # A scan, or any letter that lists the corrected sections, is stored
        # only when the parent-section cross-check agrees. A text-layer
        # statement with no such list keeps the parser's own rows, including
        # assisted-living 388-78A codes.
        if read.source == "ocr" or cover_letter_sections(text) is not None:
            check = citation_check(text, source=read.source, path=path)
            if check.reason or not check.sections:
                return skip(
                    check.reason or "citations_unparsed",
                    visit_date=visit_date,
                    page_count=pages,
                    pdf_path=pdf_path,
                    **_mismatch_fields(check),
                )
            if _has_identical_repeat(check.rows):
                return skip(
                    "citation_repeat_identical_block",
                    visit_date=visit_date,
                    page_count=pages,
                    pdf_path=pdf_path,
                )
            count = len(check.rows)
            citations = _checked_citations(check)
        else:
            count = parsed.citation_count
            citations = [
                {"code": row.code, "description": row.title, "ordinal": row.ordinal}
                for row in parsed.rows
            ]
    elif citation_text_unparsed(text, parsed.citation_count):
        return skip("citations_unparsed", visit_date=visit_date, page_count=pages, pdf_path=pdf_path)
    else:
        return skip("no citation count", visit_date=visit_date, page_count=pages, pdf_path=pdf_path)
    if read.source == "ocr":
        agreed = reread_date(path, inspection_sentence_date)
        if agreed != sentence:
            return skip(
                "date_ocr_disagree",
                page_count=pages,
                pdf_path=pdf_path,
                first_date=_iso_date(sentence),
                reread_date=_iso_date(agreed),
            )
    # A follow-up sentence is handled above. Reaching here with one would
    # store the follow-up day, which is never an inspection date.
    if sentence_is_followup(text):
        return skip(
            "followup_date_unresolved",
            visit_date=visit_date,
            page_count=pages,
            pdf_path=pdf_path,
        )
    result = {
        "license_number": license_number,
        "inspection_date": sentence.isoformat(),
        "citation_count": count,
        "source_url": url,
        "doc_type": row.get("doc_type"),
        "citations": citations,
        "date_source": "report",
        "source_text": read.source,
        "page_count": pages,
        "pdf_path": pdf_path,
    }
    if row.get("cohort"):
        result["cohort"] = row["cohort"]
    return result, None


def read_report(row: dict[str, Any]) -> dict[str, Any] | None:
    """One posted PDF. None when the license disagrees or the text has no count."""
    found, _reason = read_report_result(row)
    return found


def group_reports(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["license_number"]].append(row)
    for license_number in grouped:
        grouped[license_number].sort(key=lambda item: item.get("posted_month") or "", reverse=True)
    return grouped


def _posting_stamp(row: dict[str, Any]) -> str:
    """The posting index date. The inventory stores a month, YYYY-MM."""
    raw = row.get("posted_date") or row.get("posted_month") or ""
    return str(raw)


def _skip_fields(license_number: str, url: str) -> dict[str, Any]:
    with _SKIP_LOCK:
        for item in reversed(skipped):
            if item["license_number"] != license_number or item["source_url"] != url:
                continue
            if str(item.get("reason") or "").startswith("newest_report_skipped:"):
                continue
            return item
    return {}


def _prefer_visit(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    """One license and one inspection day is one visit.

    The file that is the inspection itself wins over a follow-up bundle
    that only attaches that same day.
    """
    if bool(left.get("followup_bundle")) != bool(right.get("followup_bundle")):
        return right if left.get("followup_bundle") else left
    if int(right["citation_count"]) > int(left["citation_count"]):
        return right
    return left


def _dedupe_visits(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    chosen: dict[tuple[str, str], dict[str, Any]] = {}
    order: list[tuple[str, str]] = []
    for item in found:
        key = (item["license_number"], item["inspection_date"])
        current = chosen.get(key)
        if current is None:
            chosen[key] = item
            order.append(key)
            continue
        chosen[key] = _prefer_visit(current, item)
    return [chosen[key] for key in order]


def passing_for_license(license_number: str, reports: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The newest posted report, and nothing older.

    A skipped newest file is not replaced by an older clean letter. An HTML
    error page is the exception: the next file is read only when the posting
    index gives it the same date. Any other skip writes nothing for the home.
    """
    if not reports:
        return None
    newest = reports[0]
    found, reason = read_report_result({**newest, "license_number": license_number})
    if found:
        return found
    reason = reason or "unreadable or mismatched"
    if reason == "file is not a PDF" and len(reports) > 1:
        nxt = reports[1]
        same_posting = _posting_stamp(newest) != "" and _posting_stamp(newest) == _posting_stamp(nxt)
        if same_posting:
            found, next_reason = read_report_result({**nxt, "license_number": license_number})
            if found:
                return found
            reason = next_reason or reason
    prior = _skip_fields(license_number, str(newest.get("source_url") or ""))
    note_skip(
        license_number,
        str(newest.get("source_url") or ""),
        f"newest_report_skipped:{reason}",
        visit_date=prior.get("inspection_date"),
        page_count=prior.get("page_count"),
        pdf_path=prior.get("pdf_path"),
        parsed_sections=prior.get("parsed_sections"),
        cover_sections=prior.get("cover_sections"),
        first_date=prior.get("first_date"),
        reread_date=prior.get("reread_date"),
    )
    return None


def plan(rows: list[dict[str, Any]], workers: int) -> list[dict[str, Any]]:
    clear_skipped()
    grouped = group_reports(rows)
    found: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(passing_for_license, license_number, reports): license_number
            for license_number, reports in grouped.items()
        }
        done = 0
        for future in as_completed(futures):
            done += 1
            result = future.result()
            if result:
                found.append(result)
            if done % 25 == 0:
                print(f"  read {done} of {len(futures)} homes", file=sys.stderr)
    found = _dedupe_visits(found)
    found.sort(key=lambda item: item["license_number"])
    return found


def _plan_path(item: dict[str, Any]) -> str:
    path = item.get("pdf_path") or item.get("source_url") or ""
    return str(path)


def _plan_pages(item: dict[str, Any]) -> str:
    pages = item.get("page_count")
    return str(pages) if isinstance(pages, int) else "?"


def _print_visits(title: str, rows: list[dict[str, Any]]) -> None:
    print(f"{title} ({len(rows)}):")
    for item in rows:
        print(
            f"  {item['license_number']}  {item['inspection_date']}  "
            f"pages={_plan_pages(item)}  {_plan_path(item)}  "
            f"citations={item['citation_count']}  source_text={item.get('source_text')}  "
            f"{item['doc_type']}"
        )


def print_plan(
    found: list[dict[str, Any]],
    failing: int | None,
    candidates: int,
    *,
    group_a: int | None = None,
    group_b: int | None = None,
    skipped_rows: list[dict[str, Any]] | None = None,
) -> None:
    newest = max((item["inspection_date"] for item in found), default=None)
    gained_a = sum(1 for item in found if item.get("cohort") == "A")
    gained_b = sum(1 for item in found if item.get("cohort") == "B")
    text_layer = [item for item in found if item.get("source_text") != "ocr"]
    ocr_cited = [
        item for item in found if item.get("source_text") == "ocr" and item["citation_count"] > 0
    ]
    ocr_clean = [
        item for item in found if item.get("source_text") == "ocr" and item["citation_count"] == 0
    ]
    print(f"WA Group A homes with no inspection: {group_a if group_a is not None else 'unknown'}")
    print(
        "WA Group B homes whose newest visit is older than 36 months: "
        f"{group_b if group_b is not None else 'unknown'}"
    )
    print(f"WA Group A homes that would gain a visit: {gained_a}")
    print(f"WA Group B homes that would gain a visit: {gained_b}")
    print(f"WA live pages failing before: {failing if failing is not None else 'unknown'}")
    print(f"WA facilities with a posted inspection or investigation PDF: {candidates}")
    print(f"WA facilities that would gain a passing inspection: {len(found)}")
    print(f"WA newest date among those inspections: {newest or 'none'}")
    if group_a is not None:
        print(f"WA Group A live pages still failing after: {group_a - gained_a}")
    elif failing is not None:
        print(f"WA live pages still failing after: {failing - len(found)}")
    _print_visits("Text-layer results", text_layer)
    _print_visits("OCR results with citations", ocr_cited)
    _print_visits("OCR results counted clean", ocr_clean)
    bundles = [item for item in found if item.get("followup_bundle")]
    print(f"Follow-up bundles written as the earlier inspection ({len(bundles)}):")
    for item in bundles:
        print(
            f"  {item['license_number']}  {item['inspection_date']}  "
            f"citations={item['citation_count']}  {_plan_path(item)}"
        )
    rows = skipped if skipped_rows is None else skipped_rows
    newest_skipped = [
        item
        for item in rows
        if str(item.get("reason") or "").startswith("newest_report_skipped:")
    ]
    newest_counts = Counter(
        str(item["reason"]).split(":", 1)[1] for item in newest_skipped
    )
    print(f"Homes whose newest report was skipped ({len(newest_skipped)}):")
    if newest_counts:
        for reason in sorted(newest_counts):
            print(f"  {reason}: {newest_counts[reason]}")
    else:
        print("  none")
    counts = Counter(str(item.get("reason") or "unknown") for item in rows)
    print("Skipped reason counts:")
    named = (
        "consultation_letter",
        "followup_bundle",
        "followup_bundle_unparsed",
        "followup_date_mismatch",
        "no_visit_date_in_text",
        "citations_unparsed",
        "citation_count_mismatch",
        "citation_repeat_identical_block",
        "date_ocr_disagree",
    )
    extra = sorted(reason for reason in counts if reason not in named)
    for reason in [*named, *extra]:
        print(f"  {reason}: {counts.get(reason, 0)}")
    print(f"Skipped ({len(rows)}):")
    for item in rows:
        when = item.get("inspection_date") or "no-date"
        detail = ""
        if item.get("parsed_sections") is not None or item.get("cover_sections") is not None:
            detail = (
                f"  parsed={item.get('parsed_sections') or '-'}  "
                f"cover={item.get('cover_sections') or '-'}"
            )
        if item.get("first_date") is not None or item.get("reread_date") is not None:
            detail += (
                f"  first={item.get('first_date') or '-'}  "
                f"reread={item.get('reread_date') or '-'}"
            )
        print(
            f"  {item['license_number']}  {when}  pages={_plan_pages(item)}  "
            f"{_plan_path(item)}  {item.get('reason')}{detail}"
        )


def apply_plan(found: list[dict[str, Any]]) -> None:
    import psycopg

    url = database_url()
    if not url:
        sys.exit("DATABASE_URL is not set. Refusing to write.")
    written = 0
    with psycopg.connect(url, autocommit=False) as conn:
        with conn.cursor() as cur:
            for item in found:
                cur.execute(
                    """
                    SELECT id::text FROM facilities
                    WHERE state_code = 'WA' AND license_number = %s
                    """,
                    (item["license_number"],),
                )
                facility = cur.fetchone()
                if not facility:
                    print(f"  skip {item['license_number']}: license is not on a facility row")
                    continue
                event_id = "wa-pdf-" + hashlib.sha256(item["source_url"].encode()).hexdigest()[:24]
                inspection_type = "complaint" if item["doc_type"] == "investigation" else "standard"
                cur.execute(
                    """
                    SELECT id::text FROM inspections
                    WHERE source_agency = %s AND source_event_id = %s
                    """,
                    (AGENCY, event_id),
                )
                existing = cur.fetchone()
                raw = {
                    "washington": True,
                    "date_source": item["date_source"],
                    "doc_type": item["doc_type"],
                    "pdf_url": item["source_url"],
                    "source_text": item.get("source_text"),
                }
                if existing:
                    cur.execute(
                        """
                        UPDATE inspections
                        SET inspection_date = %s,
                            total_deficiency_count = %s,
                            source_url = %s,
                            raw_data = coalesce(raw_data, '{}'::jsonb) || %s::jsonb
                        WHERE id = %s::uuid
                        """,
                        (
                            item["inspection_date"],
                            item["citation_count"],
                            item["source_url"],
                            json.dumps(raw),
                            existing[0],
                        ),
                    )
                    inspection_id = existing[0]
                else:
                    cur.execute(
                        """
                        INSERT INTO inspections (
                            facility_id, inspection_date, inspection_type, is_complaint,
                            total_deficiency_count, source_url, source_agency,
                            source_event_id, raw_data
                        ) VALUES (
                            %s::uuid, %s, %s, %s,
                            %s, %s, %s,
                            %s, %s::jsonb
                        )
                        RETURNING id::text
                        """,
                        (
                            facility[0],
                            item["inspection_date"],
                            inspection_type,
                            inspection_type == "complaint",
                            item["citation_count"],
                            item["source_url"],
                            AGENCY,
                            event_id,
                            json.dumps(raw),
                        ),
                    )
                    inspection_id = cur.fetchone()[0]
                existing_counts: dict[str, int] = {}
                for citation in item["citations"]:
                    code = citation["code"]
                    if code in existing_counts:
                        continue
                    cur.execute(
                        """
                        SELECT count(*) FROM deficiencies
                        WHERE inspection_id = %s::uuid AND code = %s
                        """,
                        (inspection_id, code),
                    )
                    existing_counts[code] = int(cur.fetchone()[0])
                planned = plan_inserts(
                    inspection_id,
                    [
                        (
                            citation["code"],
                            citation.get("description") or "",
                            int(citation["ordinal"]),
                        )
                        for citation in item["citations"]
                    ],
                    existing_counts,
                )
                for row in planned:
                    cur.execute(
                        """
                        INSERT INTO deficiencies (id, inspection_id, code, description)
                        VALUES (%s::uuid, %s::uuid, %s, %s)
                        ON CONFLICT (id) DO NOTHING
                        """,
                        (
                            row["id"],
                            inspection_id,
                            row["code"],
                            row["description"] or None,
                        ),
                    )
                written += 1
        conn.commit()
    print(f"WA wrote {written} inspections. This did not publish or unpublish any page.")


def main() -> None:
    global local_pdf_root
    parser = argparse.ArgumentParser(description="Washington inspection-gate backfill")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write inspections. Omit this flag to dry-run.",
    )
    parser.add_argument("--inventory", help="JSON list of posted reports, instead of the database")
    parser.add_argument(
        "--failing",
        type=int,
        help="Live pages already known to fail, when --inventory is used instead of the database",
    )
    parser.add_argument(
        "--local-pdf-root",
        help=(
            "Directory of PDFs already on disk. wa_pdf_inventory.local_path is used "
            "when that file exists under this directory. Only missing PDFs are fetched."
        ),
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    require_tools()
    load_env()
    if args.local_pdf_root:
        local_pdf_root = Path(args.local_pdf_root).expanduser()
        if not local_pdf_root.is_dir():
            sys.exit(f"--local-pdf-root is not a directory: {local_pdf_root}")
    else:
        local_pdf_root = None
    CACHE.mkdir(parents=True, exist_ok=True)

    failing: int | None
    group_b: int | None
    if args.inventory:
        rows = json.loads(Path(args.inventory).read_text())
        failing = args.failing
        group_b = None
    else:
        rows, failing, group_b = load_reports_from_db()
    candidates = len({row["license_number"] for row in rows})
    found = plan(rows, max(1, args.workers))
    print_plan(found, failing, candidates, group_a=failing, group_b=group_b)
    if args.apply:
        apply_plan(found)
    else:
        print("Dry-run only. No database writes. Re-run with --apply to store these rows.")


if __name__ == "__main__":
    main()
