#!/usr/bin/env python3
"""Read the state's report list for every licensed Pennsylvania home with no record here.

pa_dhs_inspections_scraper.py only visited homes with a memory care label, so
the other licensed personal care homes and assisted living residences never got
a record. This reads the state's pages and files and writes them to a folder.
It makes no database write.

    python3 scrapers/pa_unlisted_collect.py --out out --index
    python3 scrapers/pa_unlisted_collect.py --out out --reports --since 2023-12-01
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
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


def collect_index(out: Path, limit: int | None) -> None:
    session = make_session()
    directory = session.get(f"{DHS_BASE}/HUMAN_SERVICE_PROVIDER_DIRECTORY/Home/ExportToExcel", timeout=180)
    directory.raise_for_status()
    (out / "directory.xlsx").write_bytes(directory.content)
    homes = load_homes()
    if limit:
        homes = homes[:limit]
    print(f"{len(homes)} licensed homes with no record", flush=True)
    rows: list[dict[str, Any]] = []
    for number, home in enumerate(homes, 1):
        url = home["inspection_index_url"] or inspection_index_url(home["external_id"], home["name"])
        html, blocked = fetch_inspection_page(session, url)
        if blocked:
            time.sleep(15)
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
        if number % 50 == 0:
            print(f"  {number}/{len(homes)}", flush=True)
        polite_sleep()
    (out / "index.json").write_text(json.dumps(rows, indent=1))
    tally: dict[str, int] = {}
    for row in rows:
        key = f"{row['status']}:{'reports' if row['reports'] else 'empty'}"
        tally[key] = tally.get(key, 0) + 1
    print(json.dumps(tally), flush=True)


def text_of(pdf: Path, ocr: bool) -> tuple[str, str]:
    """Return (text, method). A scan with no text layer is read with Tesseract."""
    plain = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, timeout=120)
    if len(plain.stdout.strip()) >= 200:
        return plain.stdout, "text"
    if not ocr:
        return plain.stdout, "scan"
    stem = pdf.with_suffix("")
    subprocess.run(["pdftoppm", "-r", "200", "-gray", "-png", str(pdf), str(stem)], check=True, timeout=300)
    pages = sorted(pdf.parent.glob(f"{stem.name}-*.png"))
    parts = []
    for page in pages:
        done = subprocess.run(
            ["tesseract", str(page), "-", "--psm", "4", "-c", "preserve_interword_spaces=1"],
            capture_output=True, text=True, timeout=300, env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
        parts.append(done.stdout)
        page.unlink()
    return "\f".join(parts), "ocr"


def collect_reports(out: Path, index: Path, since: date, shard: str, keep_pdf: bool, limit: int | None) -> None:
    session = make_session()
    homes = [home for home in json.loads(index.read_text()) if home["reports"]]
    if limit:
        homes = homes[:limit]
    homes = shard_of(homes, shard)
    texts = out / "text"
    texts.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    def read(row: dict[str, Any], pdf: Path) -> None:
        try:
            text, method = text_of(pdf, ocr=True)
            (texts / f"{row['sha256']}.txt").write_text(text)
            row.update(method=method, chars=len(text))
            if not keep_pdf:
                pdf.unlink()
        except Exception as exc:  # one bad file must not stop the rest; it is reported
            row["error"] = f"{type(exc).__name__}: {exc}"[:300]

    # Downloads stay one at a time. Only the reading of scans runs side by side.
    with ThreadPoolExecutor(max_workers=4) as pool:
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
                    row.update(sha256=digest, size=len(body), pdf=body[:5] == b"%PDF-")
                    # The same file can be listed twice, so the name carries the row number.
                    pdf = out / "pdf" / f"{home['external_id']}-{report['date']}-{len(results)}.pdf"
                    pdf.parent.mkdir(exist_ok=True)
                    pdf.write_bytes(body)
                    row["pdf_file"] = pdf.name
                    pool.submit(read, row, pdf)
                except Exception as exc:
                    row["error"] = f"{type(exc).__name__}: {exc}"[:300]
                polite_sleep()
            if number % 20 == 0:
                print(f"  {number}/{len(homes)} homes, {len(results)} reports", flush=True)
    name = f"reports-{shard.replace('/', 'of')}.json"
    (out / name).write_text(json.dumps(results, indent=1))
    errors = [row for row in results if row.get("error")]
    print(f"{len(results)} reports, {len(errors)} errors", flush=True)
    for row in errors[:20]:
        print(f"  {row['external_id']} {row['date']}: {row['error']}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--index", action="store_true")
    parser.add_argument("--reports", action="store_true")
    parser.add_argument("--index-file", type=Path)
    parser.add_argument("--since", type=date.fromisoformat, default=date(2023, 12, 1))
    parser.add_argument("--shard", default="1/1")
    parser.add_argument("--keep-pdf", action="store_true")
    parser.add_argument("--limit", type=int, help="first N homes, largest first")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.index:
        collect_index(args.out, args.limit)
    if args.reports:
        collect_reports(
            args.out, args.index_file or args.out / "index.json", args.since, args.shard, args.keep_pdf, args.limit
        )


if __name__ == "__main__":
    main()
