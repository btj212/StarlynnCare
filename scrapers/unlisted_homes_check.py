#!/usr/bin/env python3
"""Compare unlisted licensed homes with the state's own public record.

Reads the state source and stores what it says in backup.unlisted_homes_check.
It never writes to facilities, inspections or deficiencies, so nothing here can
change what the public site shows.

Usage:
    python3 scrapers/unlisted_homes_check.py --state MN
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import psycopg
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRAPERS_DIR = Path(__file__).resolve().parent
for entry in (str(REPO_ROOT), str(SCRAPERS_DIR)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

UA = "Mozilla/5.0 (compatible; public-records-check/1.0)"
CENSUS_BATCH = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"

CANDIDATES = """
SELECT f.id::text AS id, f.name, f.street, f.city, f.zip, f.beds, f.license_number,
       f.external_id, f.mn_hfid, f.az_sf_account_id, f.latitude, f.longitude, f.phone,
       f.wa_facility_type
FROM facilities f
WHERE f.state_code = %s
  AND NOT coalesce(f.publishable, false)
  AND f.license_status IN ('LICENSED', 'ON PROBATION', 'PROBATIONARY')
  AND coalesce(f.wa_facility_type, '') <> 'AFH'
  AND EXISTS (SELECT 1 FROM inspections i
              WHERE i.facility_id = f.id AND i.inspection_date >= DATE '2024-01-01')
ORDER BY f.name
"""


def squash(value: Any) -> str:
    return "".join(ch for ch in str(value or "").upper() if ch.isalnum())


def clean(value: Any) -> Any:
    """JSON-safe, and no NUL bytes, which Postgres refuses."""
    return json.loads(json.dumps(value, default=str).replace("\\u0000", ""))


class Store:
    def __init__(self, state: str) -> None:
        self.state = state
        self.conn = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
        self.conn.execute("CREATE SCHEMA IF NOT EXISTS backup")
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS backup.unlisted_homes_check (
                 state_code text NOT NULL, facility_id uuid, kind text NOT NULL,
                 ref text NOT NULL DEFAULT '', payload jsonb NOT NULL,
                 checked_at timestamptz NOT NULL DEFAULT now())"""
        )
        self.conn.execute("ALTER TABLE backup.unlisted_homes_check ENABLE ROW LEVEL SECURITY")
        self.count = 0

    def homes(self) -> list[dict[str, Any]]:
        with self.conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
            cur.execute(CANDIDATES, (self.state,))
            return cur.fetchall()

    def clear(self, kind: str) -> None:
        self.conn.execute(
            "DELETE FROM backup.unlisted_homes_check WHERE state_code = %s AND kind = %s",
            (self.state, kind),
        )

    def put(self, facility_id: str | None, kind: str, payload: Any, ref: str = "") -> None:
        self.conn.execute(
            "INSERT INTO backup.unlisted_homes_check (state_code, facility_id, kind, ref, payload) "
            "VALUES (%s, %s::uuid, %s, %s, %s::jsonb)",
            (self.state, facility_id, kind, ref, json.dumps(clean(payload))),
        )
        self.count += 1


def http() -> requests.Session:
    from _http_helpers import make_session

    return make_session(user_agent=UA)


def census_geocode(store: Store, homes: list[dict[str, Any]], state: str) -> None:
    """US Census batch geocoder. One upload, no key, no cost."""
    store.clear("geocode")
    todo = [h for h in homes if h["street"] and (h["latitude"] is None)]
    if not todo:
        print("  geocode: nothing missing")
        return
    buf = io.StringIO()
    writer = csv.writer(buf)
    for h in todo:
        writer.writerow([h["id"], h["street"], h["city"] or "", state, (h["zip"] or "")[:5]])
    resp = requests.post(
        CENSUS_BATCH,
        files={"addressFile": ("a.csv", buf.getvalue(), "text/csv")},
        data={"benchmark": "Public_AR_Current"},
        headers={"User-Agent": UA},
        timeout=600,
    )
    resp.raise_for_status()
    matched = 0
    for row in csv.reader(io.StringIO(resp.text)):
        ok = len(row) >= 6 and row[2] == "Match"
        matched += ok
        store.put(
            row[0],
            "geocode",
            {
                "input": row[1],
                "match": row[2] if len(row) > 2 else None,
                "quality": row[3] if len(row) > 3 else None,
                "matched": row[4] if len(row) > 4 else None,
                "lonlat": row[5] if len(row) > 5 else None,
            },
        )
    print(f"  geocode: {matched} of {len(todo)} matched")


def mn_directory(
    store: Store,
    sess: requests.Session,
    homes: list[dict[str, Any]],
    by_lic: dict[str, dict[str, Any]],
    by_addr: dict[tuple[str, str], list[dict[str, Any]]],
) -> None:
    from openpyxl import load_workbook

    resp = sess.get(
        "https://mdhprovidercontent.web.health.state.mn.us/facilityDirectoryExtract.cfm", timeout=180
    )
    resp.raise_for_status()
    sheet = load_workbook(io.BytesIO(resp.content), read_only=True, data_only=True).worksheets[0]
    header: list[str] | None = None
    store.clear("directory")
    hits = total = 0
    for row in sheet.iter_rows(values_only=True):
        if header is None:
            names = [str(c or "").strip().lower() for c in row]
            if "hfid" in names:
                header = names
            continue
        total += 1
        rec = dict(zip(header, row))
        digits = "".join(ch for ch in str(rec.get("hfid") or "") if ch.isdigit()).zfill(10)
        matches = [by_lic[digits]] if digits in by_lic else by_addr.get(
            (squash(rec.get("address"))[:10], str(rec.get("zip") or "")[:5]), []
        )
        for home in matches:
            store.put(home["id"], "directory", rec, digits)
            hits += 1
    print(f"  directory: {total} rows, {hits} match {len(homes)} homes; columns {header}")


def check_mn(store: Store) -> None:
    homes = store.homes()
    by_lic = {(h["license_number"] or "").zfill(10): h for h in homes}
    by_addr: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for h in homes:
        by_addr.setdefault((squash(h["street"])[:10], (h["zip"] or "")[:5]), []).append(h)
    sess = http()
    try:
        mn_directory(store, sess, homes, by_lic, by_addr)
    except Exception as exc:  # noqa: BLE001
        print(f"  directory: {type(exc).__name__}: {str(exc)[:160]}")
    census_geocode(store, homes, "MN")
    import mn_mdh_inspections_scrape as findings

    out = findings.fetch_all_alf_findings(Path("/tmp"))
    data = json.loads(out.read_text())
    store.clear("findings")
    sample_keys = {k: str(v)[:80] for k, v in data[0].items()} if data else {}
    hits = 0
    for rec in data:
        flat = json.dumps({k: v for k, v in rec.items() if not isinstance(v, (list, dict))})
        zip5 = str(rec.get("zipCode") or rec.get("zip") or rec.get("postalCode") or "")[:5]
        street = rec.get("address") or rec.get("address1") or rec.get("streetAddress") or ""
        for home in by_addr.get((squash(street)[:10], zip5), []):
            store.put(home["id"], "findings", rec, flat[:60])
            hits += 1
    if data:
        store.clear("sample")
        store.put(None, "sample", data[:3])
    print(f"  findings: {len(data)} records, {hits} match; keys {sample_keys}")


def mn_reports(store: Store, shard: int, shards: int) -> None:
    """Every stored MN report since 2023: the address and order numbers printed on it."""
    import re

    import fetch_mn_pdf_narratives as mn

    rows = store.conn.execute(
        """SELECT i.id::text, i.facility_id::text, i.source_url
             FROM inspections i JOIN backup.unlisted_publish_plan p ON p.facility_id = i.facility_id
            WHERE p.state_code = 'MN' AND p.batch = 1 AND i.source_url ILIKE '%%.pdf'
              AND abs(hashtext(i.id::text)) %% %s = %s
              AND NOT EXISTS (SELECT 1 FROM backup.unlisted_homes_check c
                              WHERE c.kind = 'reread' AND c.ref = i.id::text)
            ORDER BY i.id""",
        (shards, shard),
    ).fetchall()
    sess = mn.make_session()
    good = 0
    for insp_id, fac_id, url in rows:
        data = mn.download_pdf(sess, url)
        try:
            text = mn.extract_text_pdfplumber(data) if data else ""
        except Exception as exc:  # noqa: BLE001
            print(f"  {url}: {type(exc).__name__}")
            text = ""
        good += bool(text)
        store.put(fac_id, "reread", {
            "url": url, "bytes": len(data or b""), "chars": len(text), "head": text[:6000],
            "orders": sorted(set(re.findall(r"(?m)^\s*(0\d{3,4})\b", text))),
            "maltreatment_order": "02360" in text,
            "no_orders": bool(re.search(r"no (?:correction|state licensing) orders", text, re.I)),
        }, insp_id)
        time.sleep(0.5)
    print(f"  reread: {good} of {len(rows)} read")


def check_ca(store: Store) -> None:
    from _cdss_live import GIS_LAYER_URL, fetch_facility_detail, pad_license

    homes = store.homes()
    sess = http()
    store.clear("gis")
    by_lic = {pad_license(h["license_number"]): h for h in homes}
    keys = sorted(by_lic)
    hits = 0
    for start in range(0, len(keys), 60):
        chunk = keys[start : start + 60]
        nums = ",".join(str(int(k)) for k in chunk)
        resp = sess.post(
            f"{GIS_LAYER_URL}/query",
            data={"where": f"FAC_NBR IN ({nums})", "outFields": "*", "returnGeometry": "true",
                  "outSR": "4326", "f": "json"},
            timeout=60,
        )
        payload = resp.json()
        if payload.get("error"):
            quoted = ",".join(f"'{k}'" for k in chunk)
            resp = sess.post(
                f"{GIS_LAYER_URL}/query",
                data={"where": f"FAC_NBR IN ({quoted})", "outFields": "*", "returnGeometry": "true",
                      "outSR": "4326", "f": "json"},
                timeout=60,
            )
            payload = resp.json()
        for feat in payload.get("features") or []:
            attrs = feat.get("attributes") or {}
            home = by_lic.get(pad_license(attrs.get("FAC_NBR")))
            if home:
                store.put(home["id"], "gis", feat, str(attrs.get("FAC_NBR")))
                hits += 1
        time.sleep(0.5)
    print(f"  gis: {hits} of {len(homes)} homes listed as open")
    census_geocode(store, homes, "CA")
    store.clear("detail")
    misses = 0
    for n, (lic, home) in enumerate(by_lic.items()):
        try:
            store.put(home["id"], "detail", fetch_facility_detail(lic, session=sess), lic)
            misses = 0
        except Exception as exc:  # noqa: BLE001
            misses += 1
            print(f"  detail {n}: {type(exc).__name__}")
            if misses >= 3:
                print("  detail: state site not reachable from here, stopping")
                return
        time.sleep(1.0)
    print(f"  detail: read for {len(by_lic)} homes")


def check_mo(store: Store) -> None:
    homes = store.homes()
    by_ext = {str(h["external_id"]): h for h in homes}
    resp = http().get("https://data.mo.gov/resource/fenu-sipv.json?$limit=5000", timeout=60)
    resp.raise_for_status()
    rows = resp.json()
    store.clear("directory")
    hits = 0
    for rec in rows:
        for value in rec.values():
            if isinstance(value, str) and value in by_ext:
                store.put(by_ext[value]["id"], "directory", rec, value)
                hits += 1
                break
    print(f"  directory: {len(rows)} rows, {hits} match {len(homes)} homes; keys {sorted(rows[0])}")
    store.clear("portal")
    from playwright.sync_api import sync_playwright

    import mo_sod_ingest as portal

    wanted = {}
    for h in homes:
        wanted.setdefault((h["city"] or "").upper(), []).append(h)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_context(user_agent=UA).new_page()
        for city, group in sorted(wanted.items()):
            try:
                if not portal._search_city(page, city):
                    print(f"  portal: no results page for {city}")
                    continue
                listing = portal._grid_rows(page)
                for home in group:
                    target = "".join(c for c in home["name"].upper() if c.isalnum())
                    row = next(
                        (r for r in listing
                         if target[:18] in "".join(c for c in json.dumps(r).upper() if c.isalnum())),
                        None,
                    )
                    if row is None:
                        store.put(home["id"], "portal", {"found": False, "city": city})
                        continue
                    if not portal._search_city(page, city):
                        continue
                    portal._open_facility(page, str(row.get("idx", row.get("index", ""))))
                    store.put(
                        home["id"],
                        "portal",
                        {"found": True, "row": row, "inspections": portal._inspection_rows(page),
                         "text": page.inner_text("body")[:6000]},
                    )
                    time.sleep(1.0)
            except Exception as exc:  # noqa: BLE001
                print(f"  portal: {city}: {type(exc).__name__}: {str(exc)[:160]}")
        browser.close()


def check_az(store: Store) -> None:
    from playwright.sync_api import sync_playwright

    import az_adhs_inspections_ingest as az

    homes = store.homes()
    store.clear("visit")
    store.clear("deficiency")
    visits: list[tuple[dict[str, Any], dict[str, Any], date | None]] = []
    for h in homes:
        sf_id = h["az_sf_account_id"]
        if not sf_id:
            store.put(h["id"], "visit", {"missing": "no state account id"})
            continue
        try:
            records = az._aura_post(
                "AZCCInspectionHistoryController", "getFacilityOrLicenseInspections",
                params={"facilityId": sf_id, "licenseId": None}, cacheable=True,
                page_uri=f"/s/facility-details?facilityId={sf_id}&activeTab=Inspections",
            ) or []
        except Exception as exc:  # noqa: BLE001
            print(f"  {h['name']}: {type(exc).__name__}")
            continue
        for rec in records:
            store.put(h["id"], "visit", rec, str(rec.get("Id")))
            when = az._parse_date(rec.get("inspectionStartDate") or rec.get("inspectionDates"))
            visits.append((h, rec, when))
        time.sleep(0.6)
    cutoff = date(date.today().year - 3, date.today().month, 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        for h, rec, when in visits:
            if when is None or when < cutoff:
                continue
            try:
                found = az._scrape_deficiencies_page(
                    page, str(rec.get("Id")), h["az_sf_account_id"],
                    rec.get("inspectionStatus") or "", when,
                )
                store.put(h["id"], "deficiency", {"date": when, "rows": found}, str(rec.get("Id")))
            except Exception as exc:  # noqa: BLE001
                store.put(h["id"], "deficiency", {"date": when, "error": str(exc)[:300]}, str(rec.get("Id")))
            time.sleep(1.0)
        browser.close()


def az_directory(store: Store) -> None:
    """The state's list of active homes: today's name and license for each account."""
    import az_adhs_inspections_ingest as az

    homes = store.homes()
    store.clear("directory")
    accounts: list[dict[str, Any]] = []
    for kind in ("Assisted Living Home", "Assisted Living Center"):
        found = az._aura_post(
            "AZCCMapService", "getAccountsMapData",
            params={
                "program": "Health Care", "programLabel": "Health Care Facilities",
                "facilityType": kind, "facilityStatus": "Active", "licenseStatus": "Active",
                "searchQuery": "", "filterQueryParameters": '{"isEnforcement":false}',
            },
            cacheable=False,
        )
        accounts.extend(found if isinstance(found, list) else [])
        time.sleep(1.0)
    for h in homes:
        street = squash(h["street"])[:10]
        rows = [
            a for a in accounts
            if a.get("facilityId") == h["az_sf_account_id"]
            or (street and squash((a.get("location") or {}).get("Street"))[:10] == street)
        ]
        store.put(h["id"], "directory", {"account": h["az_sf_account_id"], "rows": rows})
    print(f"  directory: {len(accounts)} active accounts")


def check_or(store: Store) -> None:
    import or_csv_export as export
    import or_inspection_narratives as text

    homes = store.homes()
    by_ext = {str(h["external_id"]): h for h in homes}
    sess = http()
    for kind, page, url, filters, sorts, extra in (
        ("provider", export.PROVIDERS_PAGE, export.PROVIDERS_EXPORT, "", "Name", {"initialLoad": "false"}),
        ("inspection_list", export.INSPECTIONS_PAGE, export.INSPECTIONS_EXPORT, "", "InspectionDate_desc", None),
        ("violation_list", export.VIOLATIONS_PAGE, export.VIOLATIONS_EXPORT, "", "IncidentDate_desc", None),
    ):
        try:
            path = Path(f"/tmp/{kind}.csv")
            export._export_csv(sess, page, url, filters, sorts, path, extra)
            store.clear(kind)
            rows = list(csv.DictReader(io.StringIO(path.read_bytes().decode("utf-8-sig", "replace"))))
            hits = 0
            for rec in rows:
                for value in rec.values():
                    if isinstance(value, str) and value.strip() in by_ext:
                        store.put(by_ext[value.strip()]["id"], kind, rec, value.strip())
                        hits += 1
                        break
            print(f"  {kind}: {len(rows)} rows, {hits} match; keys {list(rows[0]) if rows else []}")
        except Exception as exc:  # noqa: BLE001
            print(f"  {kind}: {type(exc).__name__}: {str(exc)[:200]}")
        time.sleep(2.0)
    store.clear("detail")
    rows = store.conn.execute(
        """SELECT i.id::text, i.facility_id::text, i.complaint_id, i.inspection_date
           FROM inspections i WHERE i.facility_id = ANY(%s::uuid[])
             AND i.complaint_id IS NOT NULL
             AND i.inspection_date >= CURRENT_DATE - INTERVAL '36 months'
           ORDER BY i.inspection_date DESC""",
        ([h["id"] for h in homes],),
    ).fetchall()
    for insp_id, fac_id, event_id, when in rows:
        try:
            page_html = text.fetch_detail_html(sess, str(event_id))
            store.put(
                fac_id, "detail",
                {"inspection_id": insp_id, "event_id": event_id, "date": when,
                 "citations": text.parse_citations(page_html) if page_html else None},
                insp_id,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"  detail {event_id}: {type(exc).__name__}")
        time.sleep(1.5)
    print(f"  detail: {len(rows)} visits read")


def or_events(store: Store) -> None:
    """Citation text for listed visits that carry no event id in our rows."""
    import or_inspection_narratives as text

    store.clear("event")
    rows = store.conn.execute(
        """SELECT c.facility_id::text, c.payload->>'Event ID', c.payload->>'Date'
             FROM backup.unlisted_homes_check c JOIN facilities f ON f.id = c.facility_id
            WHERE c.state_code = 'OR' AND c.kind = 'inspection_list'
              AND to_date(c.payload->>'Date', 'MM/DD/YYYY') >= CURRENT_DATE - INTERVAL '36 months'
              AND NOT EXISTS (SELECT 1 FROM inspections i WHERE i.facility_id = f.id
                              AND i.complaint_id = c.payload->>'Event ID')"""
    ).fetchall()
    sess = http()
    for fac_id, event_id, when in rows:
        page_html = text.fetch_detail_html(sess, str(event_id))
        store.put(fac_id, "event", {
            "event_id": event_id, "date": when,
            "citations": text.parse_citations(page_html) if page_html else None,
        }, str(event_id))
        time.sleep(1.5)
    print(f"  event: {len(rows)} visits read")


def check_wa(store: Store) -> None:
    from wa_forms_links import parse_forms_links
    from wa_geo_directory_ingest import GEO_FEATURE_URL

    homes = store.homes()
    sess = http()
    store.clear("directory")
    store.clear("documents")
    layer = sess.get(GEO_FEATURE_URL.rsplit("/", 1)[0], params={"f": "json"}, timeout=60).json()
    fields = [f["name"] for f in layer.get("fields", [])]
    lic_field = next((f for f in fields if "lic" in f.lower() and "num" in f.lower()), None)
    print(f"  directory fields: {fields}")
    for h in homes:
        lic = h["license_number"]
        if not lic:
            continue
        if lic_field:
            for value in (f"'{lic}'", f"'{int(lic)}'", str(int(lic))):
                got = sess.get(
                    GEO_FEATURE_URL,
                    params={"where": f"{lic_field}={value}", "outFields": "*", "outSR": "4326", "f": "json"},
                    timeout=60,
                ).json()
                if got.get("features"):
                    for feat in got["features"]:
                        store.put(h["id"], "directory", feat, lic)
                    break
        page_url = f"https://fortress.wa.gov/dshs/adsaapps/lookup/BHForms.aspx?Lic={lic}"
        try:
            page = sess.get(page_url, timeout=60)
            links = parse_forms_links(page.text, page_url)
            store.put(h["id"], "documents", {"status": page.status_code, "links": [vars(x) for x in links]}, lic)
        except Exception as exc:  # noqa: BLE001
            store.put(h["id"], "documents", {"error": str(exc)[:300]}, lic)
        time.sleep(1.2)


def read_wa(store: Store, limit: int) -> None:
    """Read posted inspection and investigation PDFs into the staging table.

    One Claude Haiku call per PDF, the same reader the Washington job uses. The
    reader's severity letter is its own choice, not the state's, so it is dropped.
    """
    import tempfile

    import wa_pdf_parse as reader

    sess = http()
    already = {
        r[0]
        for r in store.conn.execute(
            "SELECT ref FROM backup.unlisted_homes_check WHERE state_code='WA' AND kind='report'"
        ).fetchall()
    }
    rows = store.conn.execute(
        """SELECT facility_id::text, l->>'url', l->>'doc_type', l->>'posted_month'
           FROM backup.unlisted_homes_check c, jsonb_array_elements(c.payload->'links') l
           WHERE c.state_code = 'WA' AND c.kind = 'documents'
             AND l->>'doc_type' IN ('inspection', 'investigation')
             AND l->>'posted_month' >= to_char(now() - interval '36 months', 'YYYY-MM')
           ORDER BY l->>'posted_month' DESC"""
    ).fetchall()
    todo = [r for r in rows if r[1] not in already][:limit]
    print(f"  reports: {len(rows)} posted in 36 months, {len(todo)} to read")
    calls = chars = 0
    for fac_id, url, doc_type, month in todo:
        payload: dict[str, Any] = {"doc_type": doc_type, "posted_month": month}
        try:
            resp = sess.get(url, timeout=60)
            resp.raise_for_status()
            with tempfile.TemporaryDirectory() as tmp:
                pdf = Path(tmp) / "r.pdf"
                pdf.write_bytes(resp.content)
                text = reader.extract_text_pdfplumber(pdf)
                payload["method"] = "text"
                if len(text) < 200:
                    ocr = Path(tmp) / "o.pdf"
                    text = reader.extract_text_pdfplumber(ocr) if reader.run_ocrmypdf(pdf, ocr) else ""
                    payload["method"] = "ocr"
            payload["chars"] = len(text)
            payload["text"] = text[:60_000]
            if text.strip():
                calls += 1
                chars += min(len(text), 12_000)
                found = reader.call_claude_haiku(text)
                payload["deficiencies"] = [
                    {k: v for k, v in d.items() if k != "severity"} for d in found
                ]
        except Exception as exc:  # noqa: BLE001
            payload["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        store.put(fac_id, "report", payload, url)
        time.sleep(1.0)
    print(f"  reports: {calls} model calls, {chars:,} characters sent")


def wa_visits(store: Store, shard: int, shards: int) -> None:
    """Turn the staged Washington reports into visit rows, still in staging.

    Counts come from the printed headings, by the same parser the site's loader
    uses. A page with only the state's footer as text is a scan, so the whole
    file is read by OCR. A count the model and the headings disagree on is flagged.
    """
    import re
    import subprocess
    import tempfile

    import pdfplumber
    import wa_pdf_backfill as loader
    import wa_pdf_parse as reader
    import wa_report_parse as parse

    sess = http()
    rows = store.conn.execute(
        """SELECT DISTINCT ON (c.ref) c.facility_id::text, c.ref, c.payload, f.license_number
           FROM backup.unlisted_homes_check c JOIN facilities f ON f.id = c.facility_id
           WHERE c.state_code = 'WA' AND c.kind = 'report' AND abs(hashtext(c.ref)) %% %s = %s
             AND NOT EXISTS (SELECT 1 FROM backup.unlisted_homes_check d
                             WHERE d.kind = 'wa_visit' AND d.ref = c.ref AND NOT d.payload ? 'error')
           ORDER BY c.ref, c.checked_at DESC""",
        (shards, shard),
    ).fetchall()
    calls = 0
    for fac_id, url, old, lic in rows:
        out: dict[str, Any] = {"posted_month": old.get("posted_month"), "doc_type": old.get("doc_type"), "method": "text"}
        try:
            resp = sess.get(url, timeout=60)
            resp.raise_for_status()
            with tempfile.TemporaryDirectory() as tmp:
                pdf = Path(tmp) / "r.pdf"
                pdf.write_bytes(resp.content)
                with pdfplumber.open(str(pdf)) as doc:
                    pages = [page.extract_text() or "" for page in doc.pages]
                text = "\n\n".join(p.strip() for p in pages if p.strip())
                thin = sum(1 for p in pages if len(parse._readable_body(p).strip()) < 120)
                out["pages"], out["thin_pages"] = len(pages), thin
                if thin:
                    ocr = Path(tmp) / "o.pdf"
                    subprocess.run(
                        ["ocrmypdf", "--force-ocr", "--rotate-pages", "--quiet", "--jobs", "2", str(pdf), str(ocr)],
                        capture_output=True, timeout=300, check=False,
                    )
                    read = reader.extract_text_pdfplumber(ocr) if ocr.exists() else ""
                    if len(read) > len(text):
                        text, out["method"] = read, "ocr"
            found = [{k: v for k, v in d.items() if k != "severity"} for d in old.get("deficiencies") or []]
            if out["method"] == "ocr" and len(text) > int(old.get("chars") or 0) * 1.1:
                calls += 1
                found = [{k: v for k, v in d.items() if k != "severity"} for d in reader.call_claude_haiku(text)]
            report = parse.parse_wa_report(text)
            check = parse.cross_check_citations(text)
            planned = loader.planned_deficiency_rows(f"staged:{url}", found, text)
            out.update(
                {
                    "chars": len(text),
                    "head": text[:5000],
                    "license_ok": parse.same_license(lic, report.license_digits),
                    "license": report.license_digits,
                    "date": str(report.inspection_date or ""),
                    "clean": parse.is_clean(text),
                    "followup": parse.is_followup_bundle(text),
                    "consultation": parse.is_consultation_letter(text),
                    "count": report.citation_count,
                    "headings": [[r.code, r.title[:140], r.repeat_identical_block] for r in report.rows],
                    "cross_check": check.reason,
                    "cover": list(check.cover or []),
                    "rows": [{"code": p["final_code"], "description": p["desc"], "ordinal": p["ordinal"]} for p in planned],
                    "model_rows": len(found),
                    "mental_health": len(re.findall(r"schizo|bipolar|mental (?:health|illness)|psychiatr|behavioral health", text, re.I)),
                    "dementia": len(re.findall(r"dementia|alzheimer", text, re.I)),
                }
            )
        except Exception as exc:  # noqa: BLE001
            out["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        store.put(fac_id, "wa_visit", out, url)
        time.sleep(0.7)
    print(f"  visits: {len(rows)} reports, {calls} extra model calls")


def wa_statements(store: Store, shard: int, shards: int) -> None:
    """Split each Washington report into the statements it holds, still in staging. No model.

    A follow-up letter often carries two statements: the full inspection, and an
    earlier follow-up that found one item uncorrected. Each statement page prints
    its own determination number and completion date, so citations go to the visit
    that wrote them. The finding is the state's own sentence, cut before the detail.
    """
    import re
    import subprocess
    import tempfile

    import pdfplumber
    import wa_report_parse as parse

    sess = http()
    rows = store.conn.execute(
        """SELECT DISTINCT ON (c.ref) c.facility_id::text, c.ref, c.payload->>'method'
           FROM backup.unlisted_homes_check c
           WHERE c.state_code = 'WA' AND c.kind = 'wa_visit' AND abs(hashtext(c.ref)) %% %s = %s
             AND NOT coalesce((c.payload->>'clean')::boolean, false)
             AND NOT EXISTS (SELECT 1 FROM backup.unlisted_homes_check d
                             WHERE d.kind = 'wa_statements' AND d.ref = c.ref AND NOT d.payload ? 'error')
           ORDER BY c.ref, c.checked_at DESC""",
        (shards, shard),
    ).fetchall()
    head_rx = re.compile(r"Compl?[a-z]*ance\s*Determination\s*#?\s*[:;]?\s*(\d{4,6})", re.I)
    date_rx = re.compile(r"(\d{2}/\d{2}/\d{4})")
    for fac_id, url, method in rows:
        out: dict[str, Any] = {}
        try:
            resp = sess.get(url, timeout=60)
            resp.raise_for_status()
            with tempfile.TemporaryDirectory() as tmp:
                src = Path(tmp) / "r.pdf"
                src.write_bytes(resp.content)
                if method == "ocr":
                    dst = Path(tmp) / "o.pdf"
                    subprocess.run(
                        ["ocrmypdf", "--force-ocr", "--rotate-pages", "--quiet", "--jobs", "2", str(src), str(dst)],
                        capture_output=True, timeout=400, check=False,
                    )
                    src = dst if dst.exists() else src
                with pdfplumber.open(str(src)) as doc:
                    pages = [page.extract_text() or "" for page in doc.pages]
            groups: dict[str, dict[str, Any]] = {}
            current = None
            letters: list[str] = []
            for text in pages:
                lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
                # The rotated locator stamp reads as a run of one-word lines at the foot of the page.
                cut = len(lines)
                while cut and " " not in lines[cut - 1] and len(lines[cut - 1]) <= 14:
                    cut -= 1
                if len(lines) - cut >= 5:
                    lines = lines[:cut]
                top = " ".join(lines[:12])
                is_statement = re.search(r"Statement of Def", top, re.I) is not None
                hit = head_rx.search(top)
                if is_statement and hit:
                    current = hit.group(1)
                    after = top[hit.end():hit.end() + 320]
                    day = date_rx.search(after)
                    slot = groups.setdefault(current, {"dates": [], "pages": []})
                    if day:
                        slot["dates"].append(day.group(1))
                elif re.search(r"Dear Administrator", " ".join(lines), re.I):
                    letters.append("\n".join(lines))
                    current = None
                    continue
                if current:
                    body = [ln for ln in lines if not re.match(
                        r"(Statement of Def|Plan of Corr|Page\s*\d+\s*of|\S{0,12}\s*\d\d:\d\d:\d\d\s+State)", ln, re.I)]
                    groups[current]["pages"].append("\n".join(body))
            done = []
            for number, slot in groups.items():
                text = "\n".join(slot["pages"])
                flat = re.sub(r"\s+", " ", text)
                cites = []
                for code, title, finding in parse._cited_heading_blocks(text, parse._LOOSE_HEADER):
                    words = re.sub(r"\s+", " ", finding)
                    start = re.search(r"Based (?:on|upon)", words)
                    words = words[start.start():] if start else words
                    words = re.split(r"Findings? includ|This is an? (?:uncorrected|recurring|repeat)", words)[0].strip()
                    cites.append([code, title[:160], words[:1200]])
                day = max(set(slot["dates"]), key=slot["dates"].count) if slot["dates"] else None
                kind = re.search(r"on-?site\s+([a-z ,-]{4,60}?)\s+on", flat, re.I)
                living = re.search(r"(\d+) of (\d+)\s*current residents", flat, re.I)
                done.append({
                    "determination": number, "completed": day, "pages": len(slot["pages"]), "chars": len(text),
                    "visit": kind.group(1) if kind else None, "residents": living.group(2) if living else None,
                    "uncorrected": len(re.findall(r"uncorrected deficienc", flat, re.I)), "cites": cites,
                })
            out = {"statements": done, "letter": (letters[0] if letters else "")[:5000]}
        except Exception as exc:  # noqa: BLE001
            out["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        store.put(fac_id, "wa_statements", out, url)
        time.sleep(0.7)
    print(f"  statements: {len(rows)} reports")


def scan_text(pdf: Path) -> str:
    import subprocess

    import wa_pdf_parse as reader

    dst = pdf.with_suffix(".ocr.pdf")
    subprocess.run(
        ["ocrmypdf", "--force-ocr", "--rotate-pages", "--quiet", "--jobs", "4", str(pdf), str(dst)],
        capture_output=True, timeout=600, check=False,
    )
    return reader.extract_text_pdfplumber(dst) if dst.exists() else ""


# The first read took the nursing home, or the sister building, on the same site.
WRONG_ROW = {
    "FARMINGTON PRESBYTERIAN MANOR": ("FARMINGTON PRESBYTERIAN MANOR", "ALF"),
    "KING'S DAUGHTERS HOME, THE": ("KING'S DAUGHTERS HOME", "RCF"),
    "HIDDEN ACRES ASSISTED LIVING II LLC": ("HIDDEN ACRES ASSISTED LIVING II", "ALF"),
    "BUTTERFIELD RESIDENTIAL CARE CENTER": ("BUTTERFIELD RESIDENTIAL CARE", "RCF II ("),
    "OAKS OF O'FALLON, THE": ("OAKS OF O", "RCF"),
}


def mo_visits(store: Store, shard: int, shards: int) -> None:
    """Read the Missouri visits the database lacks, still in staging.

    For each home found on the state portal: every visit since July 2023 with no
    row for that date, its detail page as text, and its deficiency document by OCR.
    """
    import tempfile

    from playwright.sync_api import sync_playwright

    import mo_sod_ingest as portal

    portal.TESSERACT_CMD = "tesseract"  # the module's default is a Mac path
    homes = {str(h["id"]): h for h in store.homes()}
    listed = store.conn.execute(
        """SELECT facility_id::text, payload FROM backup.unlisted_homes_check
           WHERE state_code = 'MO' AND kind = 'portal' AND (payload->>'found')::boolean
             AND abs(hashtext(facility_id::text)) %% %s = %s""",
        (shards, shard),
    ).fetchall()
    found = {str(r[0]) for r in listed}
    # A home the first read missed altogether still gets its look by name.
    listed += [(i, {"row": {}, "inspections": []}) for i, h in homes.items()
               if h["name"] in WRONG_ROW and i not in found and shard == 0]
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_context(user_agent=UA, accept_downloads=True).new_page()
        for fac_id, payload in listed:
            home = homes.get(fac_id)
            if home is None:
                continue
            have = {
                str(r[0])
                for r in store.conn.execute(
                    "SELECT inspection_date::date FROM inspections WHERE facility_id = %s::uuid", (fac_id,)
                ).fetchall()
            }
            city, row = (home["city"] or "").upper(), payload["row"]
            if home["name"] in WRONG_ROW:
                want_name, want_level = WRONG_ROW[home["name"]]
                if "'" in city:
                    # The state's city list may spell it without the apostrophe.
                    page.goto(portal.PORTAL, wait_until="domcontentloaded", timeout=60_000)
                    options = page.eval_on_selector_all(
                        "#ContentPlaceHolder1_ddlCity option", "els => els.map(e => e.value)")
                    plain = "".join(c for c in city if c.isalnum())
                    city = next((o for o in options if "".join(c for c in o.upper() if c.isalnum()) == plain), city)
                    print(f"  {home['name']}: city listed as {city!r}", flush=True)
                if not portal._search_city(page, city):
                    print(f"  {home['name']}: no results page for {city!r}", flush=True)
                    continue
                right = [g for g in portal._grid_rows(page)
                         if g["name"].upper().startswith(want_name) and g["level"].startswith(want_level)]
                print(f"  {home['name']}: {right}", flush=True)
                if len(right) != 1:
                    continue
                row = right[0]
                portal._open_facility(page, str(row["idx"]))
                payload = {"found": True, "row": row, "inspections": portal._inspection_rows(page)}
                store.put(fac_id, "portal_right", payload)
            mark = "right-" if home["name"] in WRONG_ROW else ""  # the first reads stay, under their own refs

            def reopen() -> bool:
                if not portal._search_city(page, city):
                    return False
                same = [g for g in portal._grid_rows(page) if g["name"] == row["name"] and g["level"] == row["level"]]
                if not same:
                    return False
                portal._open_facility(page, str(same[0]["idx"]))
                return True

            for n, visit in enumerate(payload["inspections"]):
                iso = portal._to_iso(visit["date"])
                if iso is None or iso < "2023-07-01" or iso in have:
                    continue
                if store.conn.execute(
                    """SELECT 1 FROM backup.unlisted_homes_check
                       WHERE kind = 'mo_visit' AND facility_id = %s::uuid AND ref = %s AND NOT payload ? 'error'""",
                    (fac_id, f"{mark}{iso}-{n}"),
                ).fetchone():
                    continue
                print(f"  {home['name']} {iso} {visit['type']!r} poc={visit['has_poc']}", flush=True)
                out: dict[str, Any] = {"date": iso, "type": visit["type"], "has_poc": visit["has_poc"]}
                try:
                    if not reopen():
                        raise RuntimeError("home not listed on a second look")
                    body = page.locator("#ContentPlaceHolder1_gvInspections tr").filter(has_text=visit["date"])
                    nth = sum(1 for v in payload["inspections"][:n] if v["date"] == visit["date"])
                    line = body.nth(nth)
                    with page.expect_navigation(timeout=30_000):
                        line.locator("a", has_text=visit["date"]).first.click()
                    hit = portal._INSID_RE.search(page.url)
                    out["insid"] = hit.group(1) if hit else None
                    out["detail"] = page.inner_text("body")[:60000]
                    if visit["has_poc"]:
                        # A download leaves the page unusable, so it comes last.
                        if not reopen():
                            raise RuntimeError("home not listed on a third look")
                        line = page.locator("#ContentPlaceHolder1_gvInspections tr").filter(has_text=visit["date"]).nth(nth)
                        with page.expect_download(timeout=30_000) as got:
                            line.locator("a", has_text="POC").first.click()
                        pdf = Path(tmp) / f"{fac_id}-{n}.pdf"
                        got.value.save_as(str(pdf))
                        text = scan_text(pdf)
                        out["text"], out["tags"] = text, portal._parse_tags(text)
                        out["provider_ids"] = sorted({m.group(1) for rx in portal._PROVIDER_DATE_RES for m in rx.finditer(text)})
                except Exception as exc:  # noqa: BLE001
                    out["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
                store.put(fac_id, "mo_visit", out, f"{mark}{iso}-{n}")
                time.sleep(1.0)
        browser.close()
    print(f"  missing visits read: {store.count}")


def az_details(store: Store) -> None:
    """The state's own page for each Arizona home, as text: license number and capacity."""
    from playwright.sync_api import sync_playwright

    store.clear("details")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        seen: list[str] = []

        def keep(resp: Any) -> None:
            if "aura" not in resp.url and "apexremote" not in resp.url:
                return
            try:
                body = resp.text()
            except Exception:  # noqa: BLE001
                return
            if "licenseNumber" in body or "LicenseNumber" in body or "apacity" in body:
                seen.append(body[:60000])

        page.on("response", keep)
        for h in store.homes():
            if not h["az_sf_account_id"]:
                continue
            out: dict[str, Any] = {}
            seen.clear()
            try:
                page.goto(
                    "https://azcarecheck.azdhs.gov/s/facility-details"
                    f"?facilityId={h['az_sf_account_id']}&activeTab=Details",
                    wait_until="networkidle", timeout=60_000,
                )
                try:
                    page.wait_for_selector("text=/licen[sc]e/i >> visible=true", timeout=15_000)
                except Exception:  # noqa: BLE001
                    pass
                page.wait_for_timeout(6_000)
                body = page.inner_text("body")
                out["text"] = body[body.find("Back to Search"):][:6000]
                out["frames"] = [f.url for f in page.frames][:10]
                out["calls"] = [b for b in seen if "$Label" not in b[:2000]][:6]
            except Exception as exc:  # noqa: BLE001
                out["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
            store.put(h["id"], "details", out)
            time.sleep(1.0)
        browser.close()
    print(f"  details: {store.count}")


def mn_texts(store: Store) -> None:
    """Full text of the Minnesota reports stored with no orders at homes held for it."""
    import subprocess
    import tempfile

    import fetch_mn_pdf_narratives as mn

    rows = store.conn.execute(
        """SELECT i.id::text, i.facility_id::text, i.source_url
             FROM inspections i JOIN backup.unlisted_publish_plan p ON p.facility_id = i.facility_id
             JOIN backup.unlisted_homes_check c ON c.kind = 'reread' AND c.ref = i.id::text
            WHERE p.state_code = 'MN' AND p.published_at IS NULL AND p.batch = 1
              AND coalesce(i.total_deficiency_count, 0) = 0
              AND (jsonb_array_length(c.payload->'orders') > 0 OR (c.payload->>'chars')::int = 0
                   OR (c.payload->>'no_orders') = 'false')
            ORDER BY i.id"""
    ).fetchall()
    store.clear("mn_text")
    sess = mn.make_session()
    for insp_id, fac_id, url in rows:
        out: dict[str, Any] = {"url": url, "method": "text"}
        try:
            data = mn.download_pdf(sess, url)
            text = mn.extract_text_pdfplumber(data) if data else ""
            if data and len(text) < 400:
                with tempfile.TemporaryDirectory() as tmp:
                    src, dst = Path(tmp) / "r.pdf", Path(tmp) / "o.pdf"
                    src.write_bytes(data)
                    subprocess.run(
                        ["ocrmypdf", "--force-ocr", "--rotate-pages", "--quiet", "--jobs", "2", str(src), str(dst)],
                        capture_output=True, timeout=600, check=False,
                    )
                    text = mn.extract_text_pdfplumber(dst.read_bytes()) if dst.exists() else ""
                    out["method"] = "ocr"
            out.update({"bytes": len(data or b""), "chars": len(text), "text": text[:200000]})
        except Exception as exc:  # noqa: BLE001
            out["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        store.put(fac_id, "mn_text", out, insp_id)
        time.sleep(0.5)
    print(f"  texts: {len(rows)}")


CHECKS = {"MN": check_mn, "CA": check_ca, "MO": check_mo, "AZ": check_az, "OR": check_or, "WA": check_wa}


NOMINATIM = "https://nominatim.openstreetmap.org/search"


def osm_points(store: Store) -> None:
    """Second source for addresses the Census file did not match exactly."""
    store.clear("osm")
    with store.conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
        cur.execute(
            """SELECT f.id::text AS id, f.name, f.street, f.city, f.zip
                 FROM backup.unlisted_homes_check c JOIN facilities f ON f.id = c.facility_id
                WHERE c.state_code = %s AND c.kind = 'geocode'
                  AND coalesce(c.payload->>'quality', '') <> 'Exact'
                  AND coalesce(f.beds, 16) >= 16""",
            (store.state,),
        )
        homes = cur.fetchall()
    sess = http()
    for h in homes:
        hits: dict[str, Any] = {}
        queries = {
            "street": {"street": h["street"], "city": h["city"], "state": store.state},
            "name": {"q": f"{h['name']}, {h['city']}, {store.state}"},
        }
        for key, params in queries.items():
            time.sleep(1.5)
            try:
                resp = sess.get(
                    NOMINATIM,
                    params={**params, "format": "jsonv2", "addressdetails": 1, "limit": 3,
                            "countrycodes": "us"},
                    timeout=30,
                )
                resp.raise_for_status()
                hits[key] = resp.json()
            except (requests.RequestException, ValueError) as exc:
                hits[key] = {"error": str(exc)[:200]}
        store.put(h["id"], "osm", hits)
    print(f"  osm: {len(homes)} homes asked")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, choices=sorted(CHECKS))
    parser.add_argument("--osm-only", action="store_true", help="only look up missing map points")
    parser.add_argument("--az-directory", action="store_true", help="only read the AZ active list")
    parser.add_argument("--or-events", action="store_true", help="only read OR visit text")
    parser.add_argument("--mn-reports", default="", help="only reread MN reports, as shard/shards")
    parser.add_argument("--mn-texts", action="store_true", help="only read MN reports stored with no orders")
    parser.add_argument("--az-details", action="store_true", help="only read each AZ home's state page")
    parser.add_argument("--mo-visits", default="", help="only read MO visits the database lacks, as shard/shards")
    parser.add_argument("--wa-visits", default="", help="only turn staged WA reports into visit rows, as shard/shards")
    parser.add_argument("--wa-statements", default="", help="only split WA reports by statement, as shard/shards")
    parser.add_argument("--read-reports", type=int, default=0, help="WA only: most PDFs to read")
    args = parser.parse_args()
    store = Store(args.state)
    print(f"{args.state} {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC, {len(store.homes())} homes")
    if args.mn_texts:
        mn_texts(store)
        return
    if args.az_details:
        az_details(store)
        return
    if args.mo_visits:
        mo_visits(store, *(int(n) for n in args.mo_visits.split("/")))
        return
    if args.wa_statements:
        wa_statements(store, *(int(n) for n in args.wa_statements.split("/")))
        return
    if args.wa_visits:
        wa_visits(store, *(int(n) for n in args.wa_visits.split("/")))
        return
    if args.mn_reports:
        mn_reports(store, *(int(n) for n in args.mn_reports.split("/")))
        print(f"stored {store.count} rows")
        return
    if args.or_events:
        or_events(store)
        print(f"stored {store.count} rows")
        return
    if args.az_directory:
        az_directory(store)
        print(f"stored {store.count} rows")
        return
    if args.osm_only:
        osm_points(store)
        print(f"stored {store.count} rows")
        return
    CHECKS[args.state](store)
    if args.state == "WA" and args.read_reports:
        read_wa(store, args.read_reports)
    print(f"stored {store.count} rows")


if __name__ == "__main__":
    main()
