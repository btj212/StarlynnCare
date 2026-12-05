#!/usr/bin/env python3
"""Send due records and tour follow-ups. Leaves the row pending if Loops is not configured.

Does not email Ned. Does not link a hidden Texas page. Missouri and Colorado
notes say we will not email a future inspection.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRAPERS_DIR = REPO_ROOT / "scrapers"
if str(SCRAPERS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRAPERS_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.decision_followups import address_blocked, follow_up_note  # noqa: E402
from _watch_alert import send_decision_followup  # noqa: E402

SITE_URL = os.environ.get("NEXT_PUBLIC_SITE_URL", "https://www.starlynncare.com").rstrip("/")
STATE_SLUGS = {
    "AZ": "arizona",
    "CA": "california",
    "CO": "colorado",
    "IL": "illinois",
    "MN": "minnesota",
    "MO": "missouri",
    "OR": "oregon",
    "PA": "pennsylvania",
    "UT": "utah",
    "WA": "washington",
}


def load_env() -> None:
    for name in (".env.local", ".env"):
        path = REPO_ROOT / name
        if path.is_file():
            load_dotenv(path)
            break


def facility_url(state_code: str, city_slug: str, facility_slug: str) -> str | None:
    slug = STATE_SLUGS.get(state_code.upper())
    if not slug or not city_slug or not facility_slug:
        return None
    return f"{SITE_URL}/{slug}/{city_slug}/{facility_slug}"


def main() -> int:
    load_env()
    if not os.environ.get("LOOPS_API_KEY", "").strip() or not os.environ.get(
        "LOOPS_DECISION_FOLLOWUP_ID", ""
    ).strip():
        print("LOOPS_DECISION_FOLLOWUP_ID is not set. Follow-ups stay pending. Nothing was sent.")
        return 0

    database_url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not database_url:
        print("DATABASE_URL is not set. Nothing was sent.", file=sys.stderr)
        return 1

    sent = 0
    skipped = 0
    failed = 0
    with psycopg.connect(database_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                select
                  d.id as delivery_id,
                  c.email,
                  c.product,
                  f.name as facility_name,
                  f.state_code,
                  f.city_slug,
                  f.slug as facility_slug,
                  p.token as preference_token
                from public.customer_deliveries d
                join public.customer_commitments c on c.id = d.commitment_id
                left join public.facilities f on f.id = c.facility_id
                left join public.customer_preferences p on p.email = c.email
                where d.kind = 'follow_up'
                  and d.status = 'pending'
                  and c.product in ('records_email', 'tour_pack')
                  and c.status not in ('unsubscribed', 'canceled')
                  and coalesce(p.unsubscribed_all, false) = false
                  and not (c.product = any(coalesce(p.unsubscribed_products, '{}')))
                order by d.created_at
                """
            )
            rows: list[dict[str, Any]] = list(cur.fetchall())

        for row in rows:
            email = str(row["email"] or "")
            product = str(row["product"] or "")
            delivery_id = row["delivery_id"]
            note = follow_up_note(product, str(row.get("facility_name") or ""), row.get("state_code"))
            url = None
            if row.get("state_code") and row.get("city_slug") and row.get("facility_slug"):
                url = facility_url(str(row["state_code"]), str(row["city_slug"]), str(row["facility_slug"]))
            token = row.get("preference_token")
            unsubscribe = f"{SITE_URL}/preferences/{token}" if token else f"{SITE_URL}/privacy"
            if address_blocked(email) or note is None or url is None:
                _mark(conn, delivery_id, "skipped", "not_sendable")
                skipped += 1
                continue
            try:
                send_decision_followup(
                    to=email,
                    facility_name=str(row.get("facility_name") or "this home"),
                    summary=note["summary"],
                    details=note["details"],
                    facility_url=url,
                    unsubscribe_url=unsubscribe,
                )
            except Exception as exc:  # noqa: BLE001 — one bad address must not stop the rest
                _mark(conn, delivery_id, "failed", str(exc)[:500])
                failed += 1
                continue
            _mark(conn, delivery_id, "sent", None)
            sent += 1
        conn.commit()

    print(f"decision follow-ups: sent={sent} skipped={skipped} failed={failed}")
    return 0 if failed == 0 else 1


def _mark(conn: psycopg.Connection, delivery_id: object, status: str, error: str | None) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            update public.customer_deliveries
            set status = %s,
                error = %s,
                attempted_at = now(),
                sent_at = case when %s = 'sent' then now() else sent_at end
            where id = %s
            """,
            (status, error, status, delivery_id),
        )


if __name__ == "__main__":
    raise SystemExit(main())
