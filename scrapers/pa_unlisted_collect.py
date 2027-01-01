#!/usr/bin/env python3
"""Read the state's report list for every licensed Pennsylvania home with no record here.

pa_dhs_inspections_scraper.py only visited homes with a memory care label, so
the other licensed personal care homes and assisted living residences never got
a record. This reads the state's pages and files and writes them to a folder.
It makes no database write.

    python3 scrapers/pa_unlisted_collect.py --out out --index
    python3 scrapers/pa_unlisted_collect.py --out out --reports --since 2023-12-01
    python3 scrapers/pa_unlisted_collect.py --out out --read out/pdf
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any

SCRAPERS_DIR = Path(__file__).resolve().parent
if str(SCRAPERS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRAPERS_DIR))

from pa_dhs_inspections_scraper import (  # noqa: E402
    DHS_BASE,
    fetch_inspection_page,
    inspection_index_url,
    make_session,
    parse_inspection_table,
    polite_sleep,
)

UNLISTED_SQL = """
    SELECT id::text, external_id, name, city, license_type, beds, inspection_index_url
      FROM facilities f
     WHERE state_code = 'PA'
       AND license_status = 'LICENSED'
       AND external_id IS NOT NULL
       AND facility_type IS DISTINCT FROM 'Nursing Home'
       AND NOT EXISTS (SELECT 1 FROM inspections i WHERE i.facility_id = f.id)
     ORDER BY beds DESC NULLS LAST, external_id
"""


def load_homes() -> list[dict[str, Any]]:
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        conn.read_only = True
        return list(conn.execute(UNLISTED_SQL).fetchall())


def shard_of(items: list[Any], shard: str) -> list[Any]:
    index, total = (int(part) for part in shard.split("/"))
    return items[index - 1 :: total]


def collect_index(out: Path, shard: str, limit: int | None) -> None:
    session = make_session()
    if shard.startswith("1/"):
        directory = session.get(f"{DHS_BASE}/HUMAN_SERVICE_PROVIDER_DIRECTORY/Home/ExportToExcel", timeout=180)
        directory.raise_for_status()
        (out / "directory.xlsx").write_bytes(directory.content)
    homes = load_homes()
    if limit:
        homes = homes[:limit]
    homes = shard_of(homes, shard)
    print(f"{len(homes)} licensed homes with no record in this part", flush=True)
    rows: list[dict[str, Any]] = []
    for number, home in enumerate(homes, 1):
        url = home["inspection_index_url"] or inspection_index_url(home["external_id"], home["name"])
        html, blocked = fetch_inspection_page(session, url)
        reports = parse_inspection_table(html) if html else []
        status = "blocked" if blocked else "missing" if html is None else "ok"
        if status == "ok" and not reports and "Inspection/Violation Report" not in html:
            status = "no_table"
        rows.append(
            {
                **home,
                "index_url": url,
                "status": status,
                "reports": [
                    {"date": r["inspection_date"].isoformat(), "url": r["pdf_url"], "url_id": r["license_url_id"]}
                    for r in reports
                ],
            }
        )
        if number % 25 == 0 or number == len(homes):
            (out / f"index-{shard.replace('/', 'of')}.json").write_text(json.dumps(rows, indent=1))
            print(f"  {number}/{len(homes)}", flush=True)
        polite_sleep()
    tally: dict[str, int] = {}
    for row in rows:
        key = f"{row['status']}:{'reports' if row['reports'] else 'empty'}"
        tally[key] = tally.get(key, 0) + 1
    print(json.dumps(tally), flush=True)


def page_text(pdf: Path, number: int, scratch: Path) -> str:
    """Read one page that has no text layer with Tesseract."""
    stem = scratch / f"{pdf.stem}-p{number}"
    subprocess.run(
        ["pdftoppm", "-r", "200", "-gray", "-png", "-singlefile", "-f", str(number), "-l", str(number), str(pdf), str(stem)],
        check=True, timeout=120,
    )
    image = stem.with_name(stem.name + ".png")
    done = subprocess.run(
        ["tesseract", str(image), "-", "--psm", "4", "-c", "preserve_interword_spaces=1"],
        capture_output=True, text=True, timeout=180, env={**os.environ, "OMP_THREAD_LIMIT": "1"}, check=True,
    )
    image.unlink()
    return done.stdout.replace("\f", "")


def solid(text: str) -> int:
    return len("".join(text.split()))


def needs_scan(page: str) -> bool:
    """True when the text layer can't be the whole page.

    Some pages are a picture with a few typed words on top ("Not Implemented"),
    and some fonts come out as symbols. Both look like text until you read them.
    """
    if solid(page) < 500:
        return True
    return not re.search(r"\b(?:the|of|and)\b", page, re.I)


def text_of(pdf: Path, scratch: Path) -> tuple[str, str]:
    """Return (text, method), pages separated by a form feed.

    The state blacks out names by turning a page into a picture, so one report
    often mixes pages with text and pages without. Every page is checked on its
    own: judging the whole file by its first page loses findings.
    """
    plain = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, timeout=120, check=True)
    pages = plain.stdout.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    marks = []
    for number, page in enumerate(pages, 1):
        if not needs_scan(page):
            marks.append("t")
            continue
        scan = page_text(pdf, number, scratch)
        readable = solid(page) >= 40 and re.search(r"\b(?:the|of|and|by|date|implemented|accept|page)\b", page, re.I)
        if readable and solid(scan) <= solid(page) * 1.3:
            marks.append("t")
            continue
        pages[number - 1] = scan
        marks.append("o")
    return "\f".join(pages), "".join(marks)


def collect_reports(out: Path, index: Path, since: date, shard: str, limit: int | None) -> None:
    """Download each report once, one at a time. Reading them is a separate step."""
    session = make_session()
    homes = [home for home in json.loads(index.read_text()) if home["reports"]]
    if limit:
        homes = homes[:limit]
    (out / "pdf").mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    for number, home in enumerate(homes, 1):
        for report in home["reports"]:
            if date.fromisoformat(report["date"]) < since:
                continue
            row = {"external_id": home["external_id"], **report}
            results.append(row)
            try:
                response = session.get(report["url"], timeout=90)
                if response.status_code != 200:
                    time.sleep(10)
                    response = session.get(report["url"], timeout=90)
                response.raise_for_status()
                body = response.content
                digest = hashlib.sha256(body).hexdigest()
                row.update(sha256=digest, size=len(body))
                if body[:5] != b"%PDF-":
                    row["error"] = "not a PDF"
                else:
                    (out / "pdf" / f"{digest}.pdf").write_bytes(body)
            except Exception as exc:  # one bad file must not stop the rest; it is reported
                row["error"] = f"{type(exc).__name__}: {exc}"[:300]
            polite_sleep()
        if number % 20 == 0:
            print(f"  {number}/{len(homes)} homes, {len(results)} reports", flush=True)
    (out / f"reports-{shard.replace('/', 'of')}.json").write_text(json.dumps(results, indent=1))
    errors = [row for row in results if row.get("error")]
    print(f"{len(results)} reports, {len(errors)} errors", flush=True)
    for row in errors[:20]:
        print(f"  {row['external_id']} {row['date']}: {row['error']}", flush=True)


def read_reports(folder: Path, out: Path, shard: str) -> None:
    """Turn downloaded files into text. Touches no website."""
    pdfs = shard_of(sorted({pdf.name: pdf for pdf in folder.rglob("*.pdf")}.values(), key=lambda p: p.name), shard)
    (out / "text").mkdir(parents=True, exist_ok=True)
    scratch = out / "scratch"
    scratch.mkdir(exist_ok=True)

    def read(pdf: Path) -> dict[str, Any]:
        try:
            text, method = text_of(pdf, scratch)
            (out / "text" / f"{pdf.stem}.txt").write_text(text)
            return {"sha256": pdf.stem, "method": method, "chars": len(text)}
        except Exception as exc:
            return {"sha256": pdf.stem, "error": f"{type(exc).__name__}: {exc}"[:300]}

    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        rows = list(pool.map(read, pdfs))
    (out / f"read-{shard.replace('/', 'of')}.json").write_text(json.dumps(rows, indent=1))
    failed = [row for row in rows if row.get("error")]
    print(f"{len(rows)} files read, {sum('o' in r.get('method', '') for r in rows)} with scanned pages, {len(failed)} failed", flush=True)
    for row in failed[:20]:
        print(f"  {row['sha256'][:12]}: {row['error']}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--index", action="store_true")
    parser.add_argument("--reports", action="store_true")
    parser.add_argument("--index-file", type=Path)
    parser.add_argument("--since", type=date.fromisoformat, default=date(2023, 12, 1))
    parser.add_argument("--shard", default="1/1")
    parser.add_argument("--read", type=Path, metavar="FOLDER", help="folder of downloaded PDF files")
    parser.add_argument("--limit", type=int, help="first N homes, largest first")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.index:
        collect_index(args.out, args.shard, args.limit)
    if args.reports:
        collect_reports(
            args.out, args.index_file or args.out / f"index-{args.shard.replace('/', 'of')}.json", args.since, args.shard, args.limit
        )
    if args.read:
        read_reports(args.read, args.out, args.shard)


if __name__ == "__main__":
    main()
