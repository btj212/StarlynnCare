#!/usr/bin/env python3
"""
Weekly source scan + ingest for all live states.

Queries the DB for baseline max inspection dates, runs each state's source
scraper/ingest pipeline, records source outcomes and material facility deltas,
then runs post-ingest validation.

Triggered by nightly cron probe when new OR/MN source data is detected.
Cron probe 2026-08-07: MN insertDate +7 (resolved dates through 7/22).

Usage:
  python3 scripts/weekly_inspection_ingest.py
  python3 scripts/weekly_inspection_ingest.py --state CA
  python3 scripts/weekly_inspection_ingest.py --skip-ca   # CA is the Mac launchd job, not GitHub

Requires DATABASE_URL in .env.local or environment.

See also scripts/probe_inspection_freshness.py for source-only reconnaissance
when DATABASE_URL is unavailable (Cursor automation env).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import signal
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRAPERS = REPO_ROOT / "scrapers"
COVERED_STATES = ("CA", "TX", "OR", "WA", "MN", "UT", "IL", "PA", "AZ", "MO")
MANIFEST_DIR = REPO_ROOT / "logs" / "run_manifests"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(SCRAPERS))
from validate._lib import get_conn  # noqa: E402
from _run_manifest import (  # noqa: E402
    RunManifest,
    fingerprint_dropped,
    fingerprint_params,
    fingerprint_sql,
)
from state_watch_ledger import (  # noqa: E402
    begin_scan,
    capture_facility_state,
    complete_scan,
    fail_scan,
    record_source,
    require_tables,
    state_counts,
)

# REQUIRED: the state's primary inspection loader. A failure stops the rest of
# that state, including recompute_publishable. OPTIONAL: signals, directories,
# geo, photos, physical-city, and CMS overlays. A failure is partial and the
# run continues. RECOMPUTE: the existing publishable pass, same place as before.
STEP_CLASS: dict[str, str] = {
    "CA live license status refresh": "optional",
    "CA CDSS client-served refresh": "optional",
    "CA county RCFE roster": "optional",
    "CA recompute publishable": "recompute",
    "CA county citations ingest": "required",
    "CA citations ingest": "required",
    "OR CSV export": "required",
    "OR MCE sync": "optional",
    "OR citation text": "optional",
    "OR inspections ingest": "required",
    "OR recompute publishable": "recompute",
    "WA Geo universe": "optional",
    "WA physical-city recompute": "optional",
    "WA CMS nursing-home directory": "optional",
    "WA CMS nursing-home deficiencies": "optional",
    # A zero-row SDCP page is a failed signal, not a reason to skip the
    # inspection download. Optional: later steps still run, and the process
    # exits non-zero so the failure is not silent.
    "WA SDCP signal": "optional",
    "WA AFH directory": "optional",
    "WA AFH inspection discovery": "required",
    "WA ALF/ESF inspection discovery": "required",
    "WA ESF directory": "optional",
    "WA PDF download": "required",
    "WA compliance flags": "optional",
    "WA PDF parse": "required",
    "WA PDF backfill": "required",
    "WA new inspection summaries": "optional",
    "WA recompute publishable": "recompute",
    "MN MDH findings scrape": "required",
    "MN ALRC scrape": "required",
    "MN bundle build": "required",
    "MN inspections ingest": "required",
    "MN recompute publishable": "recompute",
    "UT CCL inspections": "required",
    "UT recompute publishable": "recompute",
    # Illinois has no inspection loader in this job. These scripts only record
    # that the public portal has no PDF URL. The real visits are a FOIA file.
    # Flagged for the owner. A failure still exits non-zero and does not halt.
    "IL LLCS document attempts": "optional",
    "IL PDF download": "optional",
    "IL PDF parse": "optional",
    "IL PDF backfill": "optional",
    "IL recompute publishable": "recompute",
    "PA DHS inspections scrape": "required",
    "PA PDF download": "required",
    "PA PDF parse": "required",
    "PA PDF backfill": "required",
    "PA recompute publishable": "recompute",
    "AZ ADHS inspections": "required",
    "AZ recompute publishable": "recompute",
    # The directory ingest is Missouri's only automated loader. Inspection
    # rows themselves still arrive from a manual FOIA file.
    "MO DHSS directory": "required",
    "MO recompute publishable": "recompute",
}

_SOURCE_RESULTS: list[tuple[str, int]] = []
# Tests fill this with measured row counts for a step label. A missing key
# means that counter was not measured and stays null on the manifest.
STEP_REPORTS: dict[str, dict[str, int | None]] = {}

def _run(cmd: list[str], *, label: str, allow_fail: bool = False) -> int:
    print(f"\n── {label} ──")
    print(f"  $ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=REPO_ROOT)
    _SOURCE_RESULTS.append((label, result.returncode))
    if result.returncode != 0 and not allow_fail:
        print(f"  ERROR: exit {result.returncode}", file=sys.stderr)
    return result.returncode


def _python(script: str, *args: str, label: str | None = None, allow_fail: bool = False) -> int:
    cmd = [sys.executable, "-u", script, *args]
    return _run(cmd, label=label or script, allow_fail=allow_fail)


class _RunFlags:
    def __init__(self) -> None:
        self.halted = False
        self.required_failed = False
        self.optional_failed = False
        self.recompute_failed = False
        self.row_drop = False
        self.note_printed = False
        self.guarded = False
        self.closed = False
        self.scan_run_id: str | None = None
        self.conn: Any = None
        self.state: str | None = None
        self.before_fp: dict[str, Any] | None = None
        self.after_fp: dict[str, Any] | None = None
        self.manifest: RunManifest | None = None


_RUN = _RunFlags()


def _reset_run() -> None:
    global _RUN
    _RUN = _RunFlags()


def _class_label(label: str) -> str:
    """County labels carry the county name. The table stores the stable form."""
    if label.startswith("CA ") and label.endswith(" County RCFE roster"):
        return "CA county RCFE roster"
    if label.startswith("CA ") and label.endswith(" County citations ingest"):
        return "CA county citations ingest"
    return label


def _note_recompute_skipped() -> None:
    if _RUN.note_printed:
        return
    if _RUN.row_drop:
        print("recompute skipped: row_drop")
    elif _RUN.required_failed:
        print("recompute skipped: required step failed")
    else:
        return
    _RUN.note_printed = True


def _source_fingerprint(path_str: str) -> tuple[str | None, int | None]:
    path = Path(path_str)
    if not path.is_file():
        return None, None
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def _record_manifest_step(label: str, script: str, args: tuple[str, ...], rc: int) -> None:
    """Record the step's exit, the files it named, and any counts the step measured."""
    manifest = _RUN.manifest
    if manifest is None:
        return
    manifest.begin_step(label, rc)
    sha, nbytes = _source_fingerprint(script)
    manifest.add_source(script, sha, nbytes)
    for arg in args:
        if arg.startswith("-"):
            continue
        if not Path(arg).is_file():
            continue
        file_sha, file_bytes = _source_fingerprint(arg)
        manifest.add_source(arg, file_sha, file_bytes)
    report = STEP_REPORTS.get(label, {})
    for name, value in report.items():
        manifest.record(name, value)
    if "errors" not in report:
        manifest.record("errors", 0 if rc == 0 else 1)


def _step(script: str, *args: str, label: str, allow_fail: bool = False) -> int:
    kind = STEP_CLASS[_class_label(label)]
    if _RUN.halted:
        if kind == "recompute":
            _note_recompute_skipped()
        return 1
    rc = _python(script, *args, label=label, allow_fail=allow_fail)
    _record_manifest_step(label, script, args, rc)
    if rc != 0 and kind == "required":
        _RUN.halted = True
        _RUN.required_failed = True
    elif rc != 0 and kind == "optional":
        _RUN.optional_failed = True
    elif rc != 0 and kind == "recompute":
        _RUN.recompute_failed = True
    return rc


def read_state_fingerprint(conn: Any, state: str) -> dict[str, Any]:
    """Run the read-only fingerprint. Tests replace this; they do not open a database."""
    sql = fingerprint_sql(state)
    with conn.cursor() as cur:
        cur.execute(sql, fingerprint_params(state))
        row = cur.fetchone()
    if row is None:
        return {}
    if isinstance(row, dict):
        return dict(row)
    columns = (
        "facilities",
        "publishable_facilities",
        "inspections",
        "deficiencies",
        "null_summaries",
        "keyed_inspections",
        "unkeyed_inspections",
        "inspection_hash",
    )
    return dict(zip(columns, row, strict=True))


def _guard_rows() -> None:
    """After the required loaders, fail the state when inspections or deficiencies drop."""
    if _RUN.guarded or _RUN.halted or _RUN.conn is None or _RUN.state is None:
        return
    _RUN.guarded = True
    after = read_state_fingerprint(_RUN.conn, _RUN.state)
    _RUN.after_fp = after
    if fingerprint_dropped(_RUN.before_fp, after):
        _RUN.row_drop = True
        _RUN.halted = True
        _note_recompute_skipped()


def _state_failed() -> bool:
    return _RUN.required_failed or _RUN.row_drop or _RUN.recompute_failed


def _baseline(cur, state: str) -> dict[str, Any]:
    cur.execute(
        """
        SELECT
            COUNT(DISTINCT i.id) AS inspection_count,
            MAX(i.inspection_date) AS max_date
        FROM inspections i
        JOIN facilities f ON f.id = i.facility_id
        WHERE f.state_code = %s
        """,
        (state,),
    )
    row = cur.fetchone()
    return {
        "inspection_count": row["inspection_count"] or 0,
        "max_date": row["max_date"],
    }


def _after_delta(cur, state: str, before: dict[str, Any]) -> dict[str, Any]:
    after = _baseline(cur, state)
    max_before = before["max_date"]
    max_after = after["max_date"]
    new_max = (
        max_after is not None
        and (max_before is None or max_after > max_before)
    )
    return {
        **after,
        "new_inspections": after["inspection_count"] - before["inspection_count"],
        "new_max_date": new_max,
        "changed": after["inspection_count"] != before["inspection_count"] or new_max,
    }


def _latest_glob(directory: Path, pattern: str) -> Path | None:
    if not directory.is_dir():
        return None
    matches = sorted(directory.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return matches[0] if matches else None


def _max_date_in_or_csv(path: Path) -> date | None:
    if not path.is_file():
        return None
    max_d: date | None = None
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw = (row.get("Date") or row.get("Inspection Date") or "").strip()
            if not raw:
                continue
            for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y"):
                try:
                    d = datetime.strptime(raw, fmt).date()
                    if max_d is None or d > max_d:
                        max_d = d
                    break
                except ValueError:
                    continue
    return max_d


def _max_date_in_mn_findings(path: Path) -> date | None:
    if not path.is_file():
        return None
    data = json.loads(path.read_text())
    max_d: date | None = None
    for fac in data:
        for key in ("inspections", "complaints"):
            for insp in fac.get(key) or []:
                for field in ("resolvedDate", "insertDate"):
                    raw = insp.get(field)
                    if not raw:
                        continue
                    try:
                        d = datetime.strptime(raw, "%m/%d/%Y").date()
                        if max_d is None or d > max_d:
                            max_d = d
                    except ValueError:
                        pass
    return max_d


def _ca_citation_args(county: str | None = None) -> list[str]:
    """Local runs pass scope through the environment. Alerts stay a separate step."""
    args = ["--publishable"]
    if county:
        args.extend(["--county", county])
    for env_name, flag in (
        ("CA_CRAWL_MAX_MINUTES", "--max-minutes"),
        ("CA_CRAWL_LIMIT", "--limit"),
        ("CA_CRAWL_LICENSE", "--license"),
        ("CA_CRAWL_WORKERS", "--workers"),
    ):
        value = os.environ.get(env_name)
        if value:
            args.extend([flag, value])
    return args


def ingest_ca(skip: bool, county: str | None = None) -> bool | None:
    if skip:
        print("\n[CA] Skipped (--skip-ca)")
        return None
    citation_args = _ca_citation_args(county)
    # Live license status first (CDSS bulk file, FacilityDetail confirmation).
    # Writes license-status columns only; never publishable. A failure here
    # (CDSS down) does not block the report scan.
    status_args = ["--apply"] if os.environ.get("CA_STATUS_APPLY", "1") == "1" else []
    _step(
        str(SCRAPERS / "ca_status_refresh.py"),
        *status_args,
        label="CA live license status refresh",
        allow_fail=True,
    )
    # CDSS client types (983 = RCFE / DEMENTIA) for the page's memory-care
    # basis. Oldest-checked first, a few hundred a day. Never publishes.
    if os.environ.get("CA_CLIENT_SERVED_REFRESH", "1") == "1":
        _step(
            str(SCRAPERS / "ca_client_served_refresh.py"),
            "--apply",
            "--limit", os.environ.get("CA_CLIENT_SERVED_LIMIT", "400"),
            label="CA CDSS client-served refresh",
            allow_fail=True,
        )
    if county:
        # Roster refresh for one county
        _step(
            str(SCRAPERS / "ccld_rcfe_ingest.py"),
            "--county", county,
            label=f"CA {county.title()} County RCFE roster",
            allow_fail=True,
        )
        # recompute_publishable re-derives every CA publish flag (memory-care
        # gates, review state). Closed homes are already unpublished by the
        # status refresh; publishing is a human decision, so run it only when asked.
        # It stays before citations, which is where it ran before this guard.
        if os.environ.get("CA_RECOMPUTE_PUBLISHABLE") == "1":
            _step(
                str(SCRAPERS / "recompute_publishable.py"),
                "--state", "CA",
                label="CA recompute publishable",
                allow_fail=True,
            )
        else:
            print("  [CA] recompute_publishable skipped (set CA_RECOMPUTE_PUBLISHABLE=1 to run it)")
        _step(
            str(SCRAPERS / "ccld_citations_ingest.py"),
            *citation_args,
            label=f"CA {county.title()} County citations ingest",
            allow_fail=True,
        )
        _guard_rows()
        return not _state_failed()
    _step(
        str(SCRAPERS / "ccld_citations_ingest.py"),
        *citation_args,
        label="CA citations ingest",
    )
    _guard_rows()
    return not _state_failed()


def ingest_or(conn) -> bool:
    out_dir = REPO_ROOT / ".firecrawl" / "or-scrape"
    rc = _step(str(SCRAPERS / "or_csv_export.py"), "--providers", label="OR CSV export", allow_fail=True)
    if rc != 0:
        _note_recompute_skipped()
        return False

    today = date.today().isoformat()
    insp_csv = out_dir / f"inspections-{today}.csv"
    viol_csv = out_dir / f"violations-{today}.csv"
    if not insp_csv.is_file():
        print("  OR: inspections CSV missing after export", file=sys.stderr)
        _RUN.required_failed = True
        _RUN.halted = True
        _note_recompute_skipped()
        return False

    source_max = _max_date_in_or_csv(insp_csv)
    with conn.cursor() as cur:
        base = _baseline(cur, "OR")
    db_max = base["max_date"]
    print(f"  OR: source max {source_max or 'none'} ; database max {db_max or 'none'}")
    if source_max and db_max and source_max <= db_max:
        print("  OR: source is not newer than the database. Ingest still runs and only writes what changed.")

    # Violations are not part of the weekly CSV ingest. Portal rows load by hand
    # with scrapers/or_violations_ingest.py and scrapers/or_regulatory_actions_load.py.
    ingest_rc = _step(
        str(SCRAPERS / "or_inspections_ingest.py"),
        "--input", str(insp_csv),
        label="OR inspections ingest",
    )
    if ingest_rc != 0:
        _note_recompute_skipped()
        return False
    _guard_rows()
    # The endorsement roster sets mce_endorsed before the recompute reads it.
    # The providers ingest keeps mce_endorsed as first inserted, so without this
    # the label froze at the May 2026 import (MEMORY.md 2026-12-15).
    prov_csv = out_dir / f"providers-{today}.csv"
    _step(
        str(SCRAPERS / "or_mce_sync.py"),
        "--input", str(prov_csv),
        label="OR MCE sync",
        allow_fail=True,
    )
    # Citation text for visits that have a count and no text, published homes
    # first, capped so the step stays near 15 minutes. A visit needs text or a
    # citation row before the recompute's value rule will publish its home.
    _step(
        str(SCRAPERS / "or_inspection_narratives.py"),
        "--missing-text-only", "--write", "--limit", "400",
        label="OR citation text",
        allow_fail=True,
    )
    rc = _step(str(SCRAPERS / "recompute_publishable.py"), "--state", "OR", label="OR recompute publishable")
    return rc == 0 and not _state_failed()


def _env_flag_args(*pairs: tuple[str, str]) -> list[str]:
    args: list[str] = []
    for env_name, flag in pairs:
        value = os.environ.get(env_name)
        if value:
            args.extend([flag, value])
    return args


def ingest_wa(conn) -> bool:
    sample = os.environ.get("WA_SAMPLE") == "1"
    if sample:
        os.environ.setdefault("WA_AFH_LIMIT", "25")
        os.environ.setdefault("WA_BH_LIMIT", "10")
        os.environ.setdefault("WA_COMPLIANCE_LIMIT", "5")
        os.environ.setdefault("WA_PDF_LIMIT", "10")
        os.environ.setdefault("WA_SUMMARY_LIMIT", "5")
        os.environ.setdefault("WA_AFH_WORKERS", "2")
    skip_physical_city = sample or os.environ.get("WA_SKIP_PHYSICAL_CITY") == "1"
    physical_city_days = os.environ.get("WA_PHYSICAL_CITY_DAYS", "14")
    afh_workers = os.environ.get("WA_AFH_WORKERS", "4")
    afh_delay = os.environ.get("WA_AFH_DELAY", "0.4")
    afh_extra = _env_flag_args(("WA_AFH_LIMIT", "--limit"))
    bh_extra = _env_flag_args(("WA_BH_LIMIT", "--limit"))
    compliance_extra = _env_flag_args(("WA_COMPLIANCE_LIMIT", "--limit"))
    pdf_extra = _env_flag_args(("WA_PDF_LIMIT", "--limit"))

    steps = [
        _step(str(SCRAPERS / "wa_geo_directory_ingest.py"), label="WA Geo universe", allow_fail=True),
    ]
    if skip_physical_city:
        print("  [WA] physical-city recompute skipped (sample / WA_SKIP_PHYSICAL_CITY=1)")
        _SOURCE_RESULTS.append(("WA physical-city recompute", 0))
    else:
        steps.append(
            _step(
                str(SCRAPERS / "recompute_physical_city.py"),
                "--state", "WA", "--apply",
                "--created-since-days", physical_city_days,
                label="WA physical-city recompute",
                allow_fail=True,
            )
        )
    steps.extend(
        [
            _step(
                str(SCRAPERS / "cms_nh_directory_ingest.py"),
                "--state", "WA",
                label="WA CMS nursing-home directory",
                allow_fail=True,
            ),
            _step(
                str(SCRAPERS / "cms_nh_deficiencies_ingest.py"),
                "--state", "WA",
                label="WA CMS nursing-home deficiencies",
                allow_fail=True,
            ),
            _step(str(SCRAPERS / "wa_signal_sdcp.py"), label="WA SDCP signal", allow_fail=True),
            # wa_signal_dementia_specialty.py is not run. It guessed an ASP.NET
            # form field, stamped nothing, and is type-blind. ArcGIS Speciality
            # stays on the row as raw data via wa_geo_directory_ingest. The
            # training flag is not a memory-care signal.
            _step(
                str(SCRAPERS / "wa_afh_directory_ingest.py"),
                "--skip-geo",
                label="WA AFH directory",
                allow_fail=True,
            ),
            _step(
                str(SCRAPERS / "wa_afh_inspections_scrape.py"),
                "--workers", afh_workers,
                "--delay", afh_delay,
                *afh_extra,
                label="WA AFH inspection discovery",
                allow_fail=True,
            ),
            _step(
                str(SCRAPERS / "wa_bh_inspections_scrape.py"),
                *bh_extra,
                label="WA ALF/ESF inspection discovery",
                allow_fail=True,
            ),
            _step(
                str(SCRAPERS / "wa_esf_ingest.py"),
                "--skip-geo",
                label="WA ESF directory",
                allow_fail=True,
            ),
            _step(
                str(SCRAPERS / "wa_pdf_download.py"),
                *pdf_extra,
                label="WA PDF download",
                allow_fail=True,
            ),
            _step(
                str(SCRAPERS / "compliance_flags_run.py"),
                "--state",
                "WA",
                "--approved-only",
                *compliance_extra,
                label="WA compliance flags",
                allow_fail=True,
            ),
            _step(
                str(SCRAPERS / "wa_pdf_parse.py"),
                *pdf_extra,
                label="WA PDF parse",
                allow_fail=True,
            ),
            # Do not pass --rescore. That re-summarized every WA inspection
            # (~3,300 Claude calls, ~85 minutes) even when 58 PDFs were new.
            _step(
                str(SCRAPERS / "wa_pdf_backfill.py"),
                label="WA PDF backfill",
                allow_fail=True,
            ),
        ]
    )
    # Disabled by default per Blake's decision 2026-12-14: WA summaries must go through the QA checking step first.
    if os.environ.get("WA_RUN_SUMMARIES") == "1":
        steps.append(
            _step(
                str(SCRAPERS / "summarize_inspections.py"),
                "--state", "WA",
                "--limit", os.environ.get("WA_SUMMARY_LIMIT", "80"),
                label="WA new inspection summaries",
                allow_fail=True,
            )
        )
    else:
        print("  [WA] inspection summaries skipped (set WA_RUN_SUMMARIES=1 to run)")
        _SOURCE_RESULTS.append(("WA new inspection summaries skipped", 0))
    _guard_rows()
    steps.append(
        _step(
            str(SCRAPERS / "recompute_publishable.py"),
            "--state", "WA",
            label="WA recompute publishable",
            allow_fail=True,
        )
    )
    return not _state_failed()


def ingest_mn(conn) -> bool:
    out_dir = REPO_ROOT / ".firecrawl" / "mn-scrape"
    rc = _step(str(SCRAPERS / "mn_mdh_inspections_scrape.py"), label="MN MDH findings scrape", allow_fail=True)
    if rc != 0:
        _note_recompute_skipped()
        return False

    today = date.today().isoformat()
    findings = out_dir / f"mn-findings-{today}.json"
    if not findings.is_file():
        print("  MN: findings JSON missing", file=sys.stderr)
        _RUN.required_failed = True
        _RUN.halted = True
        _note_recompute_skipped()
        return False
    source_max = _max_date_in_mn_findings(findings)
    with conn.cursor() as cur:
        base = _baseline(cur, "MN")
    print(f"  MN: source max {source_max or 'none'} ; database max {base['max_date'] or 'none'}")

    alrc = _latest_glob(out_dir, "mn-alrc-facilities-*.json")
    if alrc is None:
        _step(str(SCRAPERS / "mn_alrc_scrape.py"), label="MN ALRC scrape", allow_fail=True)
        alrc = _latest_glob(out_dir, "mn-alrc-facilities-*.json")
    if alrc is None or _RUN.required_failed:
        print("  MN: no ALRC facilities JSON — cannot bundle", file=sys.stderr)
        _RUN.required_failed = True
        _RUN.halted = True
        _note_recompute_skipped()
        return False

    bundle = out_dir / f"bundle-{today}.json"
    bundle_rc = _step(
        str(SCRAPERS / "mn_mdh_to_bundle.py"),
        "--findings", str(findings),
        "--alrc-facilities", str(alrc),
        "--output", str(bundle),
        label="MN bundle build",
    )
    if bundle_rc != 0:
        _note_recompute_skipped()
        return False
    if bundle.is_file():
        rc = _step(
            str(SCRAPERS / "mn_inspections_ingest.py"),
            "--import-json", str(bundle),
            label="MN inspections ingest",
        )
        if rc != 0:
            _note_recompute_skipped()
            return False
    _guard_rows()
    rc = _step(str(SCRAPERS / "recompute_publishable.py"), "--state", "MN", label="MN recompute publishable")
    return rc == 0 and not _state_failed()


def ingest_tx(_conn: object) -> bool:
    # No automated loader. Flagged for the owner. A TULIP folder still fails
    # the state, and this function does not call recompute_publishable.
    capture_dirs = list((REPO_ROOT / ".firecrawl").glob("tulip*"))
    if not capture_dirs:
        print("\n[TX] No new TULIP capture. Inspections stay on the last manual file.")
        _SOURCE_RESULTS.append(("TX TULIP inspection source (manual file)", 0))
        return True
    print("\n[TX] A TULIP capture is present and still needs a manual ingest.")
    _SOURCE_RESULTS.append(("TX TULIP inspection source requires manual capture", 2))
    return False


def ingest_ut(_conn: object) -> bool:
    _step(
        str(SCRAPERS / "ut_ccl_inspections_scraper.py"),
        label="UT CCL inspections",
        allow_fail=True,
    )
    _guard_rows()
    rc = _step(str(SCRAPERS / "recompute_publishable.py"), "--state", "UT", label="UT recompute publishable")
    return rc == 0 and not _state_failed()


def ingest_il(_conn: object) -> bool:
    print("  IL: new visits come from the FOIA file. This run records that LLCS has no public PDF URL.")
    _step(str(SCRAPERS / "il_llcs_documents.py"), label="IL LLCS document attempts", allow_fail=True)
    _step(str(SCRAPERS / "il_pdf_download.py"), label="IL PDF download", allow_fail=True)
    _step(str(SCRAPERS / "il_pdf_parse.py"), label="IL PDF parse", allow_fail=True)
    _step(str(SCRAPERS / "il_pdf_backfill.py"), label="IL PDF backfill", allow_fail=True)
    _guard_rows()
    rc = _step(str(SCRAPERS / "recompute_publishable.py"), "--state", "IL", label="IL recompute publishable")
    return rc == 0 and not _state_failed()


def ingest_pa(_conn: object) -> bool:
    _step(
        str(SCRAPERS / "pa_dhs_inspections_scraper.py"),
        label="PA DHS inspections scrape",
        allow_fail=True,
    )
    _step(str(SCRAPERS / "pa_pdf_download.py"), label="PA PDF download", allow_fail=True)
    _step(str(SCRAPERS / "pa_pdf_parse.py"), label="PA PDF parse", allow_fail=True)
    _step(str(SCRAPERS / "pa_pdf_backfill.py"), label="PA PDF backfill", allow_fail=True)
    _guard_rows()
    rc = _step(str(SCRAPERS / "recompute_publishable.py"), "--state", "PA", label="PA recompute publishable")
    return rc == 0 and not _state_failed()


def ingest_az(_conn: object) -> bool:
    _step(
        str(SCRAPERS / "az_adhs_inspections_ingest.py"),
        "--mode", "inspect",
        label="AZ ADHS inspections",
        allow_fail=True,
    )
    _guard_rows()
    rc = _step(str(SCRAPERS / "recompute_publishable.py"), "--state", "AZ", label="AZ recompute publishable")
    return rc == 0 and not _state_failed()


def ingest_mo(_conn: object) -> bool:
    _step(
        str(SCRAPERS / "mo_dhss_directory_ingest.py"),
        label="MO DHSS directory",
        allow_fail=True,
    )
    _SOURCE_RESULTS.append(("MO inspection records (manual FOIA source)", 0))
    print("  MO inspections: manual FOIA source unchanged; directory refresh only")
    _guard_rows()
    publish_rc = _step(
        str(SCRAPERS / "recompute_publishable.py"),
        "--state", "MO",
        label="MO recompute publishable",
        allow_fail=True,
    )
    return publish_rc == 0 and not _state_failed()


STATE_RUNNERS = {
    "CA": lambda conn, skip_ca: ingest_ca(skip_ca),
    "OR": ingest_or,
    "WA": ingest_wa,
    "MN": ingest_mn,
    "TX": ingest_tx,
    "UT": ingest_ut,
    "IL": ingest_il,
    "PA": ingest_pa,
    "AZ": ingest_az,
    "MO": ingest_mo,
}


def planned_steps(state: str) -> list[tuple[str, str, str]]:
    """Default-env step table. Nothing here is executed."""
    plans: dict[str, list[tuple[str, str]]] = {
        "CA": [
            ("CA live license status refresh", "ca_status_refresh.py"),
            ("CA CDSS client-served refresh", "ca_client_served_refresh.py"),
            ("CA citations ingest", "ccld_citations_ingest.py"),
        ],
        "TX": [("TX TULIP inspection source (manual file)", "(no subprocess)")],
        "OR": [
            ("OR CSV export", "or_csv_export.py"),
            ("OR inspections ingest", "or_inspections_ingest.py"),
            ("OR MCE sync", "or_mce_sync.py"),
            ("OR citation text", "or_inspection_narratives.py"),
            ("OR recompute publishable", "recompute_publishable.py"),
        ],
        "WA": [
            ("WA Geo universe", "wa_geo_directory_ingest.py"),
            ("WA physical-city recompute", "recompute_physical_city.py"),
            ("WA CMS nursing-home directory", "cms_nh_directory_ingest.py"),
            ("WA CMS nursing-home deficiencies", "cms_nh_deficiencies_ingest.py"),
            ("WA SDCP signal", "wa_signal_sdcp.py"),
            ("WA AFH directory", "wa_afh_directory_ingest.py"),
            ("WA AFH inspection discovery", "wa_afh_inspections_scrape.py"),
            ("WA ALF/ESF inspection discovery", "wa_bh_inspections_scrape.py"),
            ("WA ESF directory", "wa_esf_ingest.py"),
            ("WA PDF download", "wa_pdf_download.py"),
            ("WA compliance flags", "compliance_flags_run.py"),
            ("WA PDF parse", "wa_pdf_parse.py"),
            ("WA PDF backfill", "wa_pdf_backfill.py"),
            ("WA recompute publishable", "recompute_publishable.py"),
        ],
        "MN": [
            ("MN MDH findings scrape", "mn_mdh_inspections_scrape.py"),
            ("MN bundle build", "mn_mdh_to_bundle.py"),
            ("MN inspections ingest", "mn_inspections_ingest.py"),
            ("MN recompute publishable", "recompute_publishable.py"),
        ],
        "UT": [
            ("UT CCL inspections", "ut_ccl_inspections_scraper.py"),
            ("UT recompute publishable", "recompute_publishable.py"),
        ],
        "IL": [
            ("IL LLCS document attempts", "il_llcs_documents.py"),
            ("IL PDF download", "il_pdf_download.py"),
            ("IL PDF parse", "il_pdf_parse.py"),
            ("IL PDF backfill", "il_pdf_backfill.py"),
            ("IL recompute publishable", "recompute_publishable.py"),
        ],
        "PA": [
            ("PA DHS inspections scrape", "pa_dhs_inspections_scraper.py"),
            ("PA PDF download", "pa_pdf_download.py"),
            ("PA PDF parse", "pa_pdf_parse.py"),
            ("PA PDF backfill", "pa_pdf_backfill.py"),
            ("PA recompute publishable", "recompute_publishable.py"),
        ],
        "AZ": [
            ("AZ ADHS inspections", "az_adhs_inspections_ingest.py"),
            ("AZ recompute publishable", "recompute_publishable.py"),
        ],
        "MO": [
            ("MO DHSS directory", "mo_dhss_directory_ingest.py"),
            ("MO recompute publishable", "recompute_publishable.py"),
        ],
    }
    rows: list[tuple[str, str, str]] = []
    for label, script in plans[state]:
        kind = STEP_CLASS.get(label, "optional")
        rows.append((label, kind, script))
    return rows


def _print_dry_run(states: list[str]) -> None:
    print("dry-run: planned steps, nothing executed")
    for state in states:
        print(f"\nSTATE {state}")
        print(f"{'label':<44} {'class':<10} script")
        for label, kind, script in planned_steps(state):
            print(f"{label:<44} {kind:<10} {script}")


def _write_manifest(state: str, argv: list[str], ledger_status: str) -> None:
    manifest_status = {"completed": "ok", "partial": "partial", "failed": "failed"}[ledger_status]
    manifest = _RUN.manifest or RunManifest(state, "weekly_inspection_ingest", argv)
    manifest.before = _RUN.before_fp
    manifest.after = _RUN.after_fp
    manifest.finish(manifest_status)
    path = MANIFEST_DIR / f"{state}_{manifest.run_id}.json"
    manifest.write(path)
    print("\n".join(manifest.summary_lines(path)))


def _close_open_scan(conn: Any, scan_run_id: str, reason: str) -> None:
    if _RUN.closed:
        return
    fail_scan(conn, scan_run_id, reason[:2000])
    _RUN.closed = True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Weekly inspection ingest for all covered states")
    ap.add_argument("--state", choices=COVERED_STATES, help="Run one state only")
    ap.add_argument("--skip-ca", action="store_true", help="Skip California")
    ap.add_argument(
        "--ca-county",
        metavar="COUNTY",
        help="Scope CA ingest to one county (e.g. ORANGE). Refreshes roster + citations for that county only.",
    )
    ap.add_argument("--skip-validate", action="store_true", help="Skip post-ingest validation")
    ap.add_argument(
        "--scan-run-output",
        type=Path,
        help="Write the latest state_scan_runs UUID for downstream alert dispatch",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the planned step table for each state and exit without running anything.",
    )
    args = ap.parse_args(argv)
    manifest_argv = list(sys.argv[1:] if argv is None else argv)

    states = [args.state] if args.state else list(COVERED_STATES)
    if args.dry_run:
        _print_dry_run(states)
        return 0

    print("=" * 60)
    print("StarlynnCare — Weekly inspection ingest")
    print(f"  States: {', '.join(states)}")
    print(f"  Date:   {date.today().isoformat()}")
    print("=" * 60)

    with get_conn() as conn:
        require_tables(conn)
        baselines: dict[str, dict[str, Any]] = {}
        with conn.cursor() as cur:
            for st in states:
                baselines[st] = _baseline(cur, st)
                print(f"  {st} baseline: {baselines[st]['inspection_count']} inspections, max={baselines[st]['max_date']}")

        changed_states: list[str] = []
        failed_states: list[str] = []
        partial_states: list[str] = []
        previous_handlers = {
            signal.SIGTERM: signal.getsignal(signal.SIGTERM),
            signal.SIGINT: signal.getsignal(signal.SIGINT),
        }

        def _on_stop(signum: int, _frame: object) -> None:
            if _RUN.scan_run_id and not _RUN.closed and _RUN.conn is not None:
                _close_open_scan(_RUN.conn, _RUN.scan_run_id, f"signal {signum}")
            raise SystemExit(128 + signum)

        signal.signal(signal.SIGTERM, _on_stop)
        signal.signal(signal.SIGINT, _on_stop)
        try:
            for st in states:
                print(f"\n{'=' * 60}\n  STATE: {st}\n{'=' * 60}")
                _reset_run()
                _RUN.conn = conn
                _RUN.state = st
                _RUN.manifest = RunManifest(st, "weekly_inspection_ingest", manifest_argv)
                before_snapshot = capture_facility_state(conn, st)
                before_counts = state_counts(conn, st)
                scan_metadata: dict[str, Any] = {"orchestrator": "weekly_inspection_ingest.py"}
                if st == "CA" and args.ca_county:
                    scan_metadata["ca_county"] = args.ca_county
                scan_run_id = begin_scan(
                    conn,
                    st,
                    before_counts,
                    scan_metadata,
                )
                _RUN.scan_run_id = scan_run_id
                print(f"  state_scan_run id: {scan_run_id}")
                if args.scan_run_output:
                    args.scan_run_output.write_text(scan_run_id)
                _SOURCE_RESULTS.clear()
                ledger_status = "failed"
                reason = "runner did not finish"
                saw_failure = False
                try:
                    _RUN.before_fp = read_state_fingerprint(conn, st)
                    runner = STATE_RUNNERS[st]
                    os.environ["STATE_SCAN_STARTED_AT"] = datetime.now().astimezone().isoformat()
                    try:
                        if st == "CA":
                            ok = ingest_ca(args.skip_ca, county=args.ca_county)
                        else:
                            ok = runner(conn)
                    finally:
                        os.environ.pop("STATE_SCAN_STARTED_AT", None)
                    if not _RUN.guarded:
                        _guard_rows()

                    after_snapshot = capture_facility_state(conn, st)
                    after_counts = state_counts(conn, st)
                    composite_watermark = (
                        f"facilities={after_counts.facilities};"
                        f"inspections={after_counts.inspections};"
                        f"deficiencies={after_counts.deficiencies}"
                    )
                    source_failures: list[str] = []
                    for label, return_code in _SOURCE_RESULTS:
                        status = "completed" if return_code == 0 else "failed"
                        record_source(
                            conn,
                            scan_run_id,
                            label,
                            status=status,
                            records_before=before_counts.inspections,
                            records_after=after_counts.inspections,
                            watermark=composite_watermark,
                            error=f"exit {return_code}" if return_code else None,
                        )
                        if return_code:
                            source_failures.append(f"{label}: exit {return_code}")

                    if _RUN.required_failed:
                        ledger_status = "failed"
                        reason = "required step failed"
                    elif _RUN.row_drop:
                        ledger_status = "failed"
                        reason = "row_drop"
                    elif _RUN.recompute_failed or ok is False:
                        ledger_status = "failed"
                        reason = "ingest failed"
                    elif _RUN.optional_failed or source_failures:
                        ledger_status = "partial"
                        reason = "; ".join(source_failures) if source_failures else "optional step failed"
                        partial_states.append(st)
                    else:
                        ledger_status = "completed"
                        reason = ""

                    if ledger_status == "failed":
                        fail_scan(conn, scan_run_id, reason)
                        failed_states.append(st)
                        saw_failure = True
                    else:
                        material_changes = complete_scan(
                            conn,
                            scan_run_id,
                            before_snapshot,
                            after_snapshot,
                            after_counts,
                            source_failures=source_failures,
                            status=ledger_status,
                        )
                        print(
                            f"  {st} watch ledger: run={scan_run_id}, "
                            f"status={ledger_status}, "
                            f"material facility changes={material_changes}"
                        )
                    _RUN.closed = True
                except Exception as exc:
                    ledger_status = "failed"
                    reason = str(exc)
                    if not saw_failure:
                        failed_states.append(st)
                    print(f"  {st} scan failed: {exc}", file=sys.stderr)
                finally:
                    if not _RUN.closed:
                        try:
                            _close_open_scan(conn, scan_run_id, reason or "runner did not finish")
                        except Exception as close_exc:
                            print(f"  {st} ledger close failed: {close_exc}", file=sys.stderr)
                    try:
                        _write_manifest(st, manifest_argv, ledger_status)
                    except Exception as manifest_exc:
                        print(f"  {st} manifest write failed: {manifest_exc}", file=sys.stderr)
                if ledger_status == "failed":
                    continue

                with conn.cursor() as cur:
                    delta = _after_delta(cur, st, baselines[st])
                print(
                    f"  {st} result: +{delta['new_inspections']} inspections, "
                    f"max={delta['max_date']} (was {baselines[st]['max_date']})"
                )
                if delta["changed"]:
                    changed_states.append(st)
        finally:
            signal.signal(signal.SIGTERM, previous_handlers[signal.SIGTERM])
            signal.signal(signal.SIGINT, previous_handlers[signal.SIGINT])

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    if failed_states:
        print(f"  States with ingest failures: {', '.join(failed_states)}", file=sys.stderr)
    if partial_states:
        print(
            f"  States with a failed optional step: {', '.join(partial_states)}",
            file=sys.stderr,
        )
    if changed_states:
        print(f"  States with new/changed inspection data: {', '.join(changed_states)}")
    else:
        print("  No new inspection data ingested in any state.")

    if args.skip_validate:
        return 1 if failed_states or partial_states else 0

    for st in changed_states or states:
        _python(
            str(REPO_ROOT / "scripts" / "validate" / "post_ingest_check.py"),
            "--state", st,
            label=f"Layer 5 post-ingest — {st}",
            allow_fail=True,
        )

    _python(
        str(REPO_ROOT / "scripts" / "validate" / "hub_content_drift_check.py"),
        label="Layer 5b hub content drift",
        allow_fail=True,
    )

    _python(
        str(REPO_ROOT / "scripts" / "validate" / "smoke_test.py"),
        "--env", "production",
        label="Layer 3 production smoke",
        allow_fail=True,
    )

    return 1 if failed_states or partial_states else 0


if __name__ == "__main__":
    raise SystemExit(main())
