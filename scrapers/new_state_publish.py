#!/usr/bin/env python3
"""List the checked homes of one new state, or take a run back.

    python3 scrapers/new_state_publish.py --state VA                       # saves nothing
    python3 scrapers/new_state_publish.py --state VA --apply
    python3 scrapers/new_state_publish.py --state VA --undo --run-id <id>

Only states in RULES can be touched, and only homes nobody has decided on
(``mc_review_status = 'needs_review'``). Each home listed carries the run id in
``mc_review_notes``, which is how ``--undo`` finds it. A page still answers 404
until the state is in ONLINE_STATES_LIVE (src/lib/states/online/index.ts).
"""

from __future__ import annotations

import argparse
import sys
import uuid
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from new_state_ingest import connect


@dataclass(frozen=True)
class Rule:
    """What a home needs in this state. Words are the state's own, in capitals."""

    open_statuses: frozenset[str]
    facility_types: frozenset[str]
    needs_beds: bool = True


RULES: dict[str, Rule] = {
    # Held: "Not renewed for 2027".
    "AL": Rule(
        frozenset({"LICENSED", "PROBATION"}),
        frozenset({"Assisted Living Facility", "Specialty Care Assisted Living Facility"}),
    ),
    # Held: both litigation statuses, suspended, inactive, and a denied renewal.
    "FL": Rule(
        frozenset({"LICENSED", "IN REVIEW", "PROVISIONAL"}),
        frozenset({"Assisted Living Facility"}),
    ),
    "NY": Rule(frozenset({"LICENSED"}), frozenset({"Adult Home", "Enriched Housing Program"})),
    "VA": Rule(
        frozenset({"LICENSED", "CONDITIONAL", "PROVISIONAL"}),
        frozenset({"Assisted Living Facility"}),
    ),
}

_HOMES_SQL = """
SELECT f.id::text AS id, f.name, f.street, f.city, f.city_slug, f.slug, f.zip, f.beds,
       f.license_number, f.license_status, f.facility_type, f.publishable, f.mc_review_status,
       f.state_records_checked_at IS NOT NULL AS fully_read,
       (SELECT count(*) FROM inspections i
         WHERE i.facility_id = f.id AND left(i.source_agency, 3) = f.state_code || '-'
           AND i.inspection_date <= current_date) AS visits,
       (SELECT count(*) FILTER (WHERE i.total_deficiency_count IS NULL) > 0
           AND coalesce(sum(i.total_deficiency_count), 0) = 0
          FROM inspections i WHERE i.facility_id = f.id) AS unknown_zero
FROM facilities f
WHERE f.state_code = %s
ORDER BY f.name, f.id
"""

# The state and the undecided mark are checked again here, in case a row moved.
_LIST_SQL = """
UPDATE facilities SET publishable = true, mc_review_status = 'auto_published',
    mc_review_notes = %s, updated_at = now()
WHERE id = %s AND state_code = %s AND publishable IS NOT TRUE AND mc_review_status = 'needs_review'
"""

_UNDO_SQL = """
UPDATE facilities SET publishable = false, mc_review_status = 'needs_review',
    mc_review_notes = NULL, updated_at = now()
WHERE state_code = %s AND mc_review_notes = %s AND mc_review_status = 'auto_published'
"""


def run_note(run_id: str) -> str:
    return f"new_state_publish run {run_id}"


def words(value: str | None) -> str:
    return " ".join((value or "").lower().split())


def place_key(home: dict[str, Any]) -> tuple[str, str, str]:
    return words(home["name"]), words(home["street"]), (home["zip"] or "")[:5]


def hold_reasons(home: dict[str, Any], rule: Rule, same_place: int) -> list[str]:
    """Why this home stays unlisted. Empty when it can be listed."""
    reasons: list[str] = []
    if home["mc_review_status"] != "needs_review":
        reasons.append("already decided by a person or an earlier run")
    if not home["visits"]:
        reasons.append("no state visit")
    if not home["fully_read"]:
        reasons.append("record not fully read")
    # Cards and search snippets would print "no citations" for this home.
    if home["unknown_zero"]:
        reasons.append("no citation held, and the state's file leaves a visit's count out")
    status = (home["license_status"] or "").strip()
    if status.upper() not in rule.open_statuses:
        reasons.append(f"license status: {status or 'none'}")
    if home["facility_type"] not in rule.facility_types:
        reasons.append(f"home type: {home['facility_type'] or 'none'}")
    for field in ("name", "street", "city", "city_slug", "slug", "zip"):
        if not (home[field] or "").strip():
            reasons.append(f"no {field}")
    if rule.needs_beds and not home["beds"]:
        reasons.append("no bed count")
    if same_place > 1:
        reasons.append("same name and address as another home")
    return reasons


def sort_homes(
    homes: list[dict[str, Any]], rule: Rule, allow: frozenset[str] = frozenset()
) -> tuple[list[dict[str, Any]], list[tuple[dict[str, Any], list[str]]]]:
    """Homes to list, and homes held with reasons. Homes already public are in neither.

    ``allow`` holds license numbers a person has looked at: two licenses can
    share one name and one address and still be two records.
    """
    places = Counter(place_key(home) for home in homes)
    ready, held = [], []
    for home in homes:
        if home["publishable"]:
            continue
        same_place = 1 if home["license_number"] in allow else places[place_key(home)]
        reasons = hold_reasons(home, rule, same_place)
        if reasons:
            held.append((home, reasons))
        else:
            ready.append(home)
    return ready, held


def publish(conn: Any, state: str, apply: bool, allow: frozenset[str]) -> int:
    from psycopg.rows import dict_row

    with conn.cursor(row_factory=dict_row) as cur:
        homes = cur.execute(_HOMES_SQL, (state,)).fetchall()
    conn.rollback()
    ready, held = sort_homes(homes, RULES[state], allow)
    public = sum(1 for home in homes if home["publishable"])
    print(f"{state}: {len(homes)} homes, {public} already listed, {len(ready)} ready, {len(held)} held")
    for reason, count in Counter(reason for _, reasons in held for reason in reasons).most_common():
        print(f"  held, {reason}: {count}")
    for home, reasons in held:
        print(f"    {home['name']} ({home['license_number']}): {'; '.join(reasons)}")
    if not apply:
        print("Dry run: nothing saved.")
        return 0
    if not ready:
        return 0
    run_id = str(uuid.uuid4())
    with conn.transaction():
        listed = sum(
            conn.execute(_LIST_SQL, (run_note(run_id), home["id"], state)).rowcount for home in ready
        )
        if listed != len(ready):
            raise RuntimeError(f"{listed} of {len(ready)} homes would change; nothing saved")
    print(f"{state}: {listed} homes listed. Undo with: --undo --run-id {run_id}")
    return 0


def undo(conn: Any, state: str, run_id: str) -> int:
    with conn.transaction():
        count = conn.execute(_UNDO_SQL, (state, run_note(str(uuid.UUID(run_id))))).rowcount
    print(f"{state}: {count} homes taken down from run {run_id}")
    return 0 if count else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", required=True, choices=sorted(RULES))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true", help="list the homes; without it nothing is written")
    action.add_argument("--undo", action="store_true")
    parser.add_argument("--run-id")
    parser.add_argument("--allow-same-place", default="", help="license numbers, split by commas")
    args = parser.parse_args()
    if args.undo and not args.run_id:
        parser.error("--undo needs --run-id")
    allow = frozenset(part.strip() for part in args.allow_same_place.split(",") if part.strip())
    with connect() as conn:
        if args.undo:
            return undo(conn, args.state, args.run_id)
        return publish(conn, args.state, args.apply, allow)


if __name__ == "__main__":
    sys.exit(main())
