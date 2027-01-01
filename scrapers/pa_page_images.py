#!/usr/bin/env python3
"""Save sharp pictures of named report pages to a private table, for a close reading by eye.

    python3 scrapers/pa_page_images.py 20240411_21064:21 20260212_43004:1,2
"""

from __future__ import annotations

import base64
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import psycopg

from pa_dhs_inspections_scraper import make_session, polite_sleep

TABLE = """
    CREATE TABLE IF NOT EXISTS backup.pa_page_images_20270101 (
        file text, page int, pages int, image text, loaded_at timestamptz DEFAULT now(), PRIMARY KEY (file, page));
    ALTER TABLE backup.pa_page_images_20270101 ENABLE ROW LEVEL SECURITY;
"""


def main() -> None:
    session = make_session()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(TABLE)
        for wanted in sys.argv[1:]:
            name, pages = wanted.split(":")
            row = conn.execute(
                "SELECT url FROM backup.pa_report_text_20270101 WHERE url LIKE %s", (f"%={name}.pdf",)
            ).fetchone()
            if not row:
                print(f"{name}: not on file")
                continue
            response = session.get(row[0], timeout=90)
            response.raise_for_status()
            with tempfile.TemporaryDirectory() as folder:
                pdf = Path(folder) / "report.pdf"
                pdf.write_bytes(response.content)
                info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
                total = int(info.split("Pages:")[1].split()[0])
                for page in map(int, pages.split(",")):
                    if page > total:
                        continue
                    picture = Path(folder) / "page"
                    subprocess.run(
                        ["pdftoppm", "-f", str(page), "-l", str(page), "-singlefile", "-r", "130", "-gray", "-jpeg",
                         "-jpegopt", "quality=60", str(pdf), str(picture)], check=True)
                    conn.execute(
                        "INSERT INTO backup.pa_page_images_20270101 (file, page, pages, image) VALUES (%s,%s,%s,%s)"
                        " ON CONFLICT DO NOTHING",
                        (name, page, total, base64.b64encode(picture.with_suffix(".jpg").read_bytes()).decode()))
                print(f"{name}: {total} pages")
            polite_sleep()


if __name__ == "__main__":
    main()
