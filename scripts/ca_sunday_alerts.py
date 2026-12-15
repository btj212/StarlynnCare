#!/usr/bin/env python3
"""Hold California watch notes until Sunday.

California family mail stays off unless CA_ALERTS_SEND is 1. The default is 0.

The morning crawl does not email. On Sunday, after the California data check,
a watched home is emailed when that home's own record gained an inspection or
a citation. Another home failing, or the statewide scan staying partial, does
not block that note. A failed or still-running scan sends nothing.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRAPERS_DIR = REPO_ROOT / "scrapers"
if str(SCRAPERS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRAPERS_DIR))

from _alert_rules import partition_by_age, prepare_family_summary  # noqa: E402

PACIFIC = ZoneInfo("America/Los_Angeles")
HOLD_DAYS = 7


def load_env() -> None:
    for name in (".env.local", ".env"):
        path = REPO_ROOT / name
        if path.is_file():
            load_dotenv(path)
            break


def pacific_is_sunday(moment: datetime) -> bool:
    if moment.tzinfo is None:
        raise ValueError("Sunday is decided in Pacific time, so the clock needs a timezone.")
    return moment.astimezone(PACIFIC).weekday() == 6


def held_scan_is_sendable(
    *,
    status: str,
    already_sent: bool,
    layer5_passed: bool,
    is_sunday: bool,
) -> bool:
    """Sunday can email a watched home from a finished or partial scan, once.

    Area mail still waits for a completed scan. That split happens in dispatch.
    A failed or running scan has no finished per-home result.
    """
    return bool(
        is_sunday
        and layer5_passed
        and status in {"completed", "partial"}
        and not already_sent
    )


def window_start(moment: datetime) -> datetime:
    """The week ending this Sunday. Older California scans stay unsent."""
    local = moment.astimezone(PACIFIC)
    start = (local - timedelta(days=HOLD_DAYS)).replace(hour=0, minute=0, second=0, microsecond=0)
    return start


def layer5_passes() -> bool:
    script = REPO_ROOT / "scripts" / "validate" / "post_ingest_check.py"
    result = subprocess.run(
        [sys.executable, "-u", str(script), "--state", "CA"],
        cwd=REPO_ROOT,
        env=os.environ.copy(),
        check=False,
    )
    return result.returncode == 0


def summary_for_send(
    summary: str,
    *,
    before: dict[str, object] | None = None,
    after: dict[str, object] | None = None,
) -> str:
    """Sunday mail is California. The wording is the same function every send uses."""
    return prepare_family_summary(summary, state_code="CA", before=before, after=after)


def dispatch_scan(scan_id: str, *, dry_run: bool, recipient_only: str | None) -> tuple[int, str]:
    cmd = [
        sys.executable,
        "-u",
        str(REPO_ROOT / "scripts" / "dispatch_watch_alerts.py"),
        "--scan-run-id",
        scan_id,
    ]
    if dry_run:
        cmd.append("--dry-run")
    if recipient_only:
        cmd.extend(["--recipient-only", recipient_only])
    result = subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        env=os.environ.copy(),
        check=False,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    return result.returncode, result.stdout


def parse_sent_counts(output: str) -> tuple[int, int, int]:
    """Return area sent, facility sent, and failed from the dispatch summary."""

    def value(line: str, label: str) -> int:
        marker = f"{label}="
        start = line.find(marker)
        if start < 0:
            return 0
        digits = []
        for char in line[start + len(marker):]:
            if not char.isdigit():
                break
            digits.append(char)
        return int("".join(digits) or "0")

    for line in output.splitlines():
        if line.startswith("Alerts:"):
            return value(line, "area sent"), value(line, "facility sent"), value(line, "failed")
    return 0, 0, 0


def load_recent_scans(conn: psycopg.Connection, start: datetime) -> list[dict[str, object]]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT id::text AS id,
                   status,
                   started_at,
                   changes_detected,
                   (
                     COALESCE(metadata->>'alerts_dispatched_at', '') <> ''
                     OR COALESCE(metadata->>'alert_expired_at', '') <> ''
                   ) AS already_sent
            FROM state_scan_runs
            WHERE state_code = 'CA'
              AND started_at >= %s
            ORDER BY started_at
            """,
            (start,),
        )
        return [dict(row) for row in cur.fetchall()]


def apply_expiry(conn: psycopg.Connection, expired: list[dict[str, object]], *, write: bool) -> None:
    """Record expiry only when this run is sending. Preview prints and does not write."""
    for scan in expired:
        if write:
            print(f"expiring unsent alert {scan['id']}: older than 7 days")
            mark_expired(conn, str(scan["id"]))
        else:
            print(f"would expire unsent alert {scan['id']}: older than 7 days")


def mark_expired(conn: psycopg.Connection, scan_id: str) -> None:
    """Drop an unsent note older than seven days. This does not mark it sent."""
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE state_scan_runs
            SET metadata = COALESCE(metadata, '{}'::jsonb)
                || jsonb_build_object(
                  'alert_expired_at',
                  to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')
                )
            WHERE id = %s::uuid
              AND COALESCE(metadata->>'alerts_dispatched_at', '') = ''
              AND COALESCE(metadata->>'alert_expired_at', '') = ''
            """,
            (scan_id,),
        )
    conn.commit()


def mark_dispatched(conn: psycopg.Connection, scan_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE state_scan_runs
            SET metadata = metadata || jsonb_build_object(
              'alerts_dispatched_at', to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')
            )
            WHERE id = %s::uuid
              AND status IN ('completed', 'partial')
              AND COALESCE(metadata->>'alerts_dispatched_at', '') = ''
            """,
            (scan_id,),
        )
    conn.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description="Send held California watch notes on Sunday")
    parser.add_argument("--send", action="store_true", help="Send mail. Without this, only print.")
    parser.add_argument("--recipient-only", metavar="EMAIL")
    parser.add_argument("--now", help="ISO timestamp. Defaults to the current Pacific time.")
    args = parser.parse_args()

    moment = datetime.fromisoformat(args.now) if args.now else datetime.now(PACIFIC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=PACIFIC)
    if not pacific_is_sunday(moment):
        print("California alerts are held until Sunday. No subscriber alerts were sent.")
        return 0

    load_env()
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        print("DATABASE_URL is not set. No subscriber alerts were sent.", file=sys.stderr)
        return 1

    print("California Sunday check: running the data check before any mail.")
    if not layer5_passes():
        print("California data check failed. No subscriber alerts were sent.")
        return 0

    recipient = args.recipient_only.strip().lower() if args.recipient_only else None
    send_enabled = os.environ.get("CA_ALERTS_SEND", "0").strip() == "1"
    preview = not args.send
    dry_run = preview or not send_enabled
    if not send_enabled:
        print("CA_ALERTS_SEND is 0. California alerts stay paused. Nothing will be sent.")

    conn = psycopg.connect(url)
    failures = 0
    try:
        scans = load_recent_scans(conn, window_start(moment))
        sendable = [
            scan
            for scan in scans
            if held_scan_is_sendable(
                status=str(scan["status"]),
                already_sent=bool(scan["already_sent"]),
                layer5_passed=True,
                is_sunday=True,
            )
        ]
        fresh, expired = partition_by_age(sendable, moment)
        apply_expiry(conn, expired, write=send_enabled and not preview)
        sendable = fresh
        print(f"California scans that can email a watched home: {len(sendable)}")
        if not sendable:
            print("No California scan with a checked home is waiting.")
            return 0
        for scan in sendable:
            scan_id = str(scan["id"])
            print(f"Scan {scan_id} changes={scan['changes_detected']} {'dry-run' if dry_run else 'send'}")
            # Paused runs still call dispatch so the would-send list is saved.
            code, output = dispatch_scan(
                scan_id,
                dry_run=preview and send_enabled,
                recipient_only=recipient,
            )
            failed = parse_sent_counts(output)[2]
            if code != 0 or failed:
                failures += 1
                print(f"Scan {scan_id} did not finish sending.", file=sys.stderr)
                continue
            if send_enabled and not preview:
                mark_dispatched(conn, scan_id)
    finally:
        conn.close()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
