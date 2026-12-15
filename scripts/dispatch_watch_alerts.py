#!/usr/bin/env python3
"""Dispatch area alerts for a finished state scan, and facility alerts per watched home."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRAPERS_DIR = REPO_ROOT / "scrapers"
if str(SCRAPERS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRAPERS_DIR))

from _alert_rules import (  # noqa: E402
    alert_exit_code,
    alert_is_expired,
    ca_alerts_send_enabled,
    deliver_alert,
    flush_alert_ledger,
    prepare_family_summary,
    redact_email,
)
from _watch_alert import (  # noqa: E402
    RequestsLoopsClient,
    build_area_payload,
    build_facility_payload,
)

SITE_URL = os.environ.get("NEXT_PUBLIC_SITE_URL", "https://www.starlynncare.com").rstrip("/")
_loops_client: Any | None = None
STATE_SLUGS = {
    "AZ": "arizona",
    "CA": "california",
    "IL": "illinois",
    "MN": "minnesota",
    "MO": "missouri",
    "OR": "oregon",
    "PA": "pennsylvania",
    "TX": "texas",
    "UT": "utah",
    "WA": "washington",
    # Present so a future Colorado alert has a real path. Weekly dispatch is not enabled.
    "CO": "colorado",
}

# County watches store the county slug, not a city. Keep this aligned with
# ORANGE_COUNTY_CITIES in src/lib/regions.ts. California facilities have no
# county column, so the match is by city slug.
COUNTY_CITY_SLUGS = {
    "orange-county": {
        "aliso-viejo",
        "anaheim",
        "brea",
        "buena-park",
        "costa-mesa",
        "cypress",
        "dana-point",
        "fountain-valley",
        "fullerton",
        "garden-grove",
        "huntington-beach",
        "irvine",
        "la-habra",
        "la-palma",
        "laguna-beach",
        "laguna-hills",
        "laguna-niguel",
        "laguna-woods",
        "lake-forest",
        "los-alamitos",
        "mission-viejo",
        "newport-beach",
        "orange",
        "placentia",
        "rancho-santa-margarita",
        "san-clemente",
        "san-juan-capistrano",
        "santa-ana",
        "seal-beach",
        "stanton",
        "tustin",
        "villa-park",
        "westminster",
        "yorba-linda",
    },
}


def load_env() -> None:
    for name in (".env.local", ".env"):
        path = REPO_ROOT / name
        if path.is_file():
            load_dotenv(path)
            break


def get_conn() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        raise RuntimeError("DATABASE_URL / POSTGRES_URL not set")
    return psycopg.connect(url)


def _delivery_fingerprint(prefix: str, fingerprints: list[str]) -> str:
    joined = "|".join([prefix, *sorted(fingerprints)])
    return hashlib.sha256(joined.encode()).hexdigest()


def scan_is_dispatchable(status: str) -> bool:
    """Area mail waits for a finished statewide scan."""
    return status == "completed"


def facility_watch_is_sendable(status: str) -> bool:
    """A watched home can be emailed when its own record was read.

    A partial scan still counts. Another home's failure does not.
    A failed or still-running scan has no finished per-home result.
    """
    return status in {"completed", "partial"}


def facility_delta_has_new_record(delta: dict[str, Any]) -> bool:
    """Email for a new inspection or a new citation, not a checksum flicker."""
    if not delta.get("facility_id"):
        return False
    before = delta.get("before_payload") or {}
    after = delta.get("after_payload") or {}

    def count(payload: dict[str, Any], key: str) -> int:
        try:
            return int(payload.get(key) or 0)
        except (TypeError, ValueError):
            return 0

    return (
        count(after, "inspection_count") > count(before, "inspection_count")
        or count(after, "deficiency_count") > count(before, "deficiency_count")
    )


def counts_as_area_update(delta: dict[str, Any]) -> bool:
    """An area count is a new inspection or new citation rows, never a publish flip."""
    if delta.get("change_type") == "facility_updated":
        return False
    return facility_delta_has_new_record(delta)


def family_summary_for_delta(delta: dict[str, Any], state_code: str | None) -> str:
    """The note mailed for one home. The state is the scan's, not the saved sentence."""
    before = delta.get("before_payload")
    after = delta.get("after_payload")
    return prepare_family_summary(
        str(delta.get("summary") or ""),
        state_code=state_code,
        before=before if isinstance(before, dict) else None,
        after=after if isinstance(after, dict) else None,
    )


def render_area_alert(
    area_name: str,
    deltas: list[dict[str, Any]],
    *,
    state_code: str | None = None,
) -> tuple[str, str, int]:
    """Summary count equals the homes whose lines fit in the alert body."""
    homes = [delta for delta in deltas if counts_as_area_update(delta)]
    lines = [f"• {family_summary_for_delta(delta, state_code)}" for delta in homes]
    kept: list[str] = []
    for line in lines:
        candidate = "\n".join([*kept, line])
        if len(candidate) > 2000:
            break
        kept.append(line)
    count = len(kept)
    noun = "update" if count == 1 else "updates"
    summary = f"We found {count} public-record {noun} in {area_name}."
    return summary, "\n".join(kept), count


def record_alert_failure(conn: psycopg.Connection, scan_id: str, error: str) -> None:
    """Ledger entry for a send that did not go out. This does not mark the scan sent."""
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE state_scan_runs
            SET metadata = COALESCE(metadata, '{}'::jsonb)
                || jsonb_build_object('alert_send_error', %s::text)
            WHERE id = %s::uuid
            """,
            (error[:500], scan_id),
        )
    conn.commit()


def active_loops_client(passed: Any = None) -> Any:
    if passed is not None:
        return passed
    if _loops_client is not None:
        return _loops_client
    return RequestsLoopsClient()


def should_expire_unsent(
    *,
    state_code: str,
    started_at: datetime | None,
    now: datetime,
    dry_run: bool,
    sending: bool,
) -> bool:
    """Expire only a California note that this run is actually about to send.

    A dry run, a preview, and every other state leave the ledger alone.
    """
    if dry_run or not sending:
        return False
    if str(state_code or "").upper() != "CA":
        return False
    if not isinstance(started_at, datetime):
        return False
    return alert_is_expired(started_at, now)


def record_alert_expired(conn: psycopg.Connection, scan_id: str) -> None:
    """An unsent note older than seven days is expired, not mailed later."""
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
            """,
            (scan_id,),
        )
    conn.commit()


def family_alerts_allowed(
    *,
    event_name: str,
    dispatch_alerts: bool,
    ingest_outcome: str,
    layer5_outcome: str,
    skipped: bool,
) -> bool:
    """Sunday is the only automatic full send, and only after the data check.

    This is the area-and-facility step. A partial scan has its own facility-only
    step, so one failed home does not block a watched home that was read.
    A hand-started run sends only when its alert box is checked. A push, a
    skipped state, or a failed data check still sends nothing.
    """
    if skipped or ingest_outcome != "success" or layer5_outcome != "success":
        return False
    if event_name == "schedule":
        return True
    if event_name == "workflow_dispatch":
        return bool(dispatch_alerts)
    return False


def _create_delivery(
    conn: psycopg.Connection,
    *,
    watcher_type: str,
    watcher_id: str,
    scan_run_id: str,
    recipient: str,
    change_fingerprint: str,
    payload: dict[str, Any],
) -> str | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO watch_alert_deliveries (
              watcher_type,
              watcher_id,
              scan_run_id,
              recipient,
              change_fingerprint,
              payload
            )
            VALUES (%s, %s, %s, %s, %s, %s::jsonb)
            ON CONFLICT (watcher_type, watcher_id, change_fingerprint) DO UPDATE SET
              status = 'pending',
              error = NULL,
              payload = EXCLUDED.payload
            WHERE watch_alert_deliveries.status = 'failed'
            RETURNING id::text
            """,
            (
                watcher_type,
                watcher_id,
                scan_run_id,
                recipient,
                change_fingerprint,
                json.dumps(payload, default=str),
            ),
        )
        row = cur.fetchone()
    conn.commit()
    return row[0] if row else None


def _finish_delivery(
    conn: psycopg.Connection,
    delivery_id: str,
    *,
    status: str,
    error: str | None = None,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE watch_alert_deliveries
            SET status = %s,
                attempted_at = now(),
                sent_at = CASE WHEN %s = 'sent' THEN now() ELSE sent_at END,
                error = %s
            WHERE id = %s
            """,
            (status, status, error[:1000] if error else None, delivery_id),
        )
    conn.commit()


def _load_run(conn: psycopg.Connection, scan_run_id: str | None, state: str | None) -> dict[str, Any]:
    with conn.cursor(row_factory=dict_row) as cur:
        if scan_run_id:
            cur.execute("SELECT * FROM state_scan_runs WHERE id = %s", (scan_run_id,))
        else:
            cur.execute(
                """
                SELECT *
                FROM state_scan_runs
                WHERE state_code = %s
                ORDER BY started_at DESC
                LIMIT 1
                """,
                (state,),
            )
        row = cur.fetchone()
    if not row:
        raise RuntimeError("No matching state scan run found")
    return dict(row)


def _load_deltas(conn: psycopg.Connection, scan_run_id: str) -> list[dict[str, Any]]:
    """Load every family-facing delta. A visit with no new citation still alerts."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT d.*, f.slug, f.city_slug
            FROM state_scan_facility_deltas d
            LEFT JOIN facilities f ON f.id = d.facility_id
            WHERE d.scan_run_id = %s
            ORDER BY d.created_at, d.id
            """,
            (scan_run_id,),
        )
        return [dict(row) for row in cur.fetchall()]


def _delta_city_slug(delta: dict[str, Any]) -> str | None:
    payload = delta.get("after_payload") or {}
    city = payload.get("city_slug") or delta.get("city_slug")
    return city if isinstance(city, str) and city else None


def _delta_in_area(watcher: dict[str, Any], delta: dict[str, Any]) -> bool:
    if watcher.get("source") == "state_modal":
        return True
    city = _delta_city_slug(delta)
    if not city:
        return False
    county_cities = COUNTY_CITY_SLUGS.get(watcher.get("area_slug") or "")
    if county_cities is not None:
        return city in county_cities
    return city == watcher.get("area_slug")


def _area_url(watcher: dict[str, Any]) -> str:
    state_slug = STATE_SLUGS[watcher["state_code"]]
    if watcher.get("source") == "state_modal":
        return f"{SITE_URL}/{state_slug}"
    return f"{SITE_URL}/{state_slug}/{watcher['area_slug']}"


def _facility_url(state_code: str, city_slug: str, facility_slug: str) -> str:
    return f"{SITE_URL}/{STATE_SLUGS[state_code]}/{city_slug}/{facility_slug}"


def _apply_delivery(
    conn: psycopg.Connection,
    run: dict[str, Any],
    *,
    delivery_id: str | None,
    payload: dict[str, Any],
    ledger: list[dict[str, Any]],
    client: RequestsLoopsClient | Any,
    paused: bool,
) -> str:
    """Hold, send, or record a failure. A failure is never counted as sent."""
    if paused:
        return deliver_alert(
            state_code=str(run["state_code"]),
            payload=payload,
            client=client,
            ledger=ledger,
        )
    if not delivery_id:
        return "skipped"
    before = len(ledger)
    outcome = deliver_alert(
        state_code=str(run["state_code"]),
        payload=payload,
        client=client,
        ledger=ledger,
    )
    if outcome == "sent":
        _finish_delivery(conn, delivery_id, status="sent")
        return "sent"
    if outcome == "failed":
        item = ledger[-1] if len(ledger) > before else {"error": "send failed"}
        error = str(item.get("error") or "send failed")
        _finish_delivery(conn, delivery_id, status="failed", error=error)
        record_alert_failure(conn, str(run["id"]), error)
        return "failed"
    return outcome


def _send_area_alerts(
    conn: psycopg.Connection,
    run: dict[str, Any],
    deltas: list[dict[str, Any]],
    *,
    no_change_email: str | None,
    dry_run: bool,
    recipient_only: str | None = None,
    paused: bool = False,
    ledger: list[dict[str, Any]] | None = None,
    client: Any = None,
) -> tuple[int, int]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT *
            FROM area_watchers
            WHERE state_code = %s
              AND active
              AND baseline_at <= %s
            ORDER BY created_at
            """,
            (run["state_code"], run["started_at"]),
        )
        watchers = [dict(row) for row in cur.fetchall()]

    sent = 0
    failed = 0
    notes = ledger if ledger is not None else []
    mailer = active_loops_client(client)
    for watcher in watchers:
        if recipient_only and watcher["email"].lower() != recipient_only.lower():
            continue
        in_area = [delta for delta in deltas if _delta_in_area(watcher, delta)]
        summary, details, counted = render_area_alert(
            watcher["area_name"],
            in_area,
            state_code=str(run.get("state_code") or ""),
        )
        is_requested_no_change = (
            counted == 0
            and no_change_email is not None
            and watcher["email"].lower() == no_change_email.lower()
        )
        if counted == 0 and not is_requested_no_change:
            continue
        if is_requested_no_change:
            summary = (
                f"We checked the available public sources for {watcher['area_name']} "
                "and found no new family-facing records in this scan."
            )
            details = "The scan completed successfully across every configured source."
            fingerprints = [f"{run['id']}:verified-no-change"]
        else:
            fingerprints = [
                delta["fingerprint"]
                for delta in in_area
                if counts_as_area_update(delta)
            ][:counted]
        delivery_fp = _delivery_fingerprint(f"area:{watcher['id']}", fingerprints)
        unsubscribe_url = f"{SITE_URL}/watch/area/unsubscribe/{watcher['unsubscribe_token']}"
        payload = build_area_payload(
            to=watcher["email"],
            area_name=watcher["area_name"],
            area_url=_area_url(watcher),
            summary=summary,
            details=details,
            unsubscribe_url=unsubscribe_url,
        )
        if dry_run and not paused:
            print(f"[dry-run] area alert → {redact_email(watcher['email'])}: {summary}")
            continue
        delivery_id = None
        if not paused:
            delivery_id = _create_delivery(
                conn,
                watcher_type="area",
                watcher_id=watcher["id"],
                scan_run_id=run["id"],
                recipient=watcher["email"],
                change_fingerprint=delivery_fp,
                payload=payload["data_variables"],
            )
            if not delivery_id:
                continue
        outcome = _apply_delivery(
            conn,
            run,
            delivery_id=delivery_id,
            payload=payload,
            ledger=notes,
            client=mailer,
            paused=paused,
        )
        if outcome == "sent":
            sent += 1
        elif outcome == "failed":
            failed += 1
            reason = str(notes[-1].get("error") or "send failed") if notes else "send failed"
            print(
                f"Area alert failed for {redact_email(watcher['email'])}: {reason}",
                file=sys.stderr,
            )
    return sent, failed


def _send_facility_alerts(
    conn: psycopg.Connection,
    run: dict[str, Any],
    deltas: list[dict[str, Any]],
    *,
    dry_run: bool,
    recipient_only: str | None = None,
    paused: bool = False,
    ledger: list[dict[str, Any]] | None = None,
    client: Any = None,
) -> tuple[int, int]:
    sent = 0
    failed = 0
    notes = ledger if ledger is not None else []
    mailer = active_loops_client(client)
    for delta in deltas:
        if not delta.get("facility_id"):
            continue
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT *
                FROM facility_watchers
                WHERE facility_id = %s
                  AND confirmed_at IS NOT NULL
                  AND COALESCE(alerts_eligible, TRUE)
                  AND baseline_at <= %s
                """,
                (delta["facility_id"], run["started_at"]),
            )
            watchers = [dict(row) for row in cur.fetchall()]

        for watcher in watchers:
            if recipient_only and watcher["email"].lower() != recipient_only.lower():
                continue
            delivery_fp = _delivery_fingerprint(
                f"facility:{watcher['id']}",
                [delta["fingerprint"]],
            )
            after = delta.get("after_payload") or {}
            facility_url = _facility_url(
                run["state_code"],
                delta["city_slug"],
                delta["slug"],
            )
            note = family_summary_for_delta(delta, str(run.get("state_code") or ""))
            payload = build_facility_payload(
                to=watcher["email"],
                facility_name=str(after.get("name") or "Watched facility"),
                facility_url=facility_url,
                summary=note,
                details=note,
                detected_at=str(run["completed_at"]),
                unsubscribe_url=f"{SITE_URL}/watch/unsubscribe/{watcher['unsubscribe_token']}",
            )
            if dry_run and not paused:
                print(
                    f"[dry-run] facility alert → {redact_email(watcher['email'])}: {note}"
                )
                continue
            delivery_id = None
            if not paused:
                delivery_id = _create_delivery(
                    conn,
                    watcher_type="facility",
                    watcher_id=watcher["id"],
                    scan_run_id=run["id"],
                    recipient=watcher["email"],
                    change_fingerprint=delivery_fp,
                    payload=payload["data_variables"],
                )
                if not delivery_id:
                    continue
            outcome = _apply_delivery(
                conn,
                run,
                delivery_id=delivery_id,
                payload=payload,
                ledger=notes,
                client=mailer,
                paused=paused,
            )
            if outcome == "sent":
                sent += 1
            elif outcome == "failed":
                failed += 1
                reason = str(notes[-1].get("error") or "send failed") if notes else "send failed"
                print(
                    f"Facility alert failed for {redact_email(watcher['email'])}: {reason}",
                    file=sys.stderr,
                )
    return sent, failed


def main() -> int:
    parser = argparse.ArgumentParser(description="Dispatch State Watch alerts")
    selector = parser.add_mutually_exclusive_group(required=True)
    selector.add_argument("--scan-run-id")
    selector.add_argument("--state", choices=sorted(STATE_SLUGS))
    parser.add_argument("--send-no-change-to")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--facility-changes-only",
        action="store_true",
        help="Email facility watches only, and only for a new inspection or citation.",
    )
    parser.add_argument(
        "--recipient-only",
        metavar="EMAIL",
        help="Only dispatch alerts to this one email address; all other watchers are skipped.",
    )
    args = parser.parse_args()

    recipient_only: str | None = args.recipient_only.strip().lower() if args.recipient_only else None

    if args.state == "CO":
        print(
            "Colorado State Watch is not enabled. A directory refresh is not an inspection refresh.",
            file=sys.stderr,
        )
        return 1

    load_env()
    conn = get_conn()
    run = _load_run(conn, args.scan_run_id, args.state)
    if run.get("state_code") == "CO":
        print(
            "Colorado State Watch is not enabled. A directory refresh is not an inspection refresh.",
            file=sys.stderr,
        )
        return 1
    if not facility_watch_is_sendable(run["status"]):
        print(
            f"Skipping alerts for {run['id']}: scan status is {run['status']}. "
            "Facility notes go out only for a completed or partial scan.",
            file=sys.stderr,
        )
        return 0

    paused = str(run["state_code"]) == "CA" and not ca_alerts_send_enabled()
    sending = not args.dry_run and not paused
    started = run.get("started_at")
    if should_expire_unsent(
        state_code=str(run["state_code"]),
        started_at=started if isinstance(started, datetime) else None,
        now=datetime.now(timezone.utc),
        dry_run=bool(args.dry_run),
        sending=sending,
    ):
        print(f"expiring unsent alert {run['id']}: older than 7 days")
        record_alert_expired(conn, str(run["id"]))
        expired_ledger = [{"action": "expired", "counted_as_sent": False}]
        manifest_path = flush_alert_ledger(
            REPO_ROOT / "logs" / "run_manifests",
            str(run["state_code"]),
            expired_ledger,
        )
        print(f"alert manifest: {manifest_path}")
        conn.close()
        return 0

    if paused:
        print("CA_ALERTS_SEND is 0. California alerts stay paused. Nothing will be sent.")
    ledger: list[dict[str, Any]] = []

    facility_only = args.facility_changes_only or run["status"] == "partial"
    if recipient_only:
        print(f"[recipient-only] alerts scoped to: {recipient_only}")

    deltas = _load_deltas(conn, run["id"])
    facility_deltas = [delta for delta in deltas if facility_delta_has_new_record(delta)]
    if facility_only:
        print(
            f"Facility watches only: {len(facility_deltas)} home(s) with a new inspection or citation.",
            flush=True,
        )
        area_sent, area_failed = 0, 0
    else:
        area_sent, area_failed = _send_area_alerts(
            conn,
            run,
            deltas,
            no_change_email=args.send_no_change_to,
            dry_run=args.dry_run,
            recipient_only=recipient_only,
            paused=paused,
            ledger=ledger,
        )
    facility_sent, facility_failed = _send_facility_alerts(
        conn,
        run,
        facility_deltas,
        dry_run=args.dry_run,
        recipient_only=recipient_only,
        paused=paused,
        ledger=ledger,
    )

    if paused or ledger:
        manifest_path = flush_alert_ledger(
            REPO_ROOT / "logs" / "run_manifests",
            str(run["state_code"]),
            ledger,
            paused=paused,
        )
        print(f"alert manifest: {manifest_path}")

    if not args.dry_run and not paused:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE area_watchers
                SET last_successful_scan_at = %s
                WHERE state_code = %s AND active
                """,
                (run["completed_at"], run["state_code"]),
            )
            cur.execute(
                """
                UPDATE facility_watchers w
                SET last_successful_scan_at = %s
                FROM facilities f
                WHERE f.id = w.facility_id AND f.state_code = %s
                """,
                (run["completed_at"], run["state_code"]),
            )
        conn.commit()
    conn.close()

    failed = area_failed + facility_failed
    print(
        f"Alerts: area sent={area_sent}, facility sent={facility_sent}, "
        f"failed={failed}"
    )
    if alert_exit_code(ledger) or failed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
