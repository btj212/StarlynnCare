#!/usr/bin/env python3
"""Recount Illinois FOIA citations with the rule-section parser.

Every Illinois citation row and count came from the FOIA "tags" cell through
il_foia_parse. The old parser counted complaint numbers, COI/FRI headers and
notes as citations and merged lines that named two rules (MEMORY.md
2026-12-15). This recounts every Illinois visit that has a FOIA cell.

Default is a dry run: it reads the database and prints what would change.
--write needs --confirm-changes N, where N is the changed-visit count the dry
run printed, so a write never changes more than was reviewed. Before writing
it copies the affected inspections and citation rows into backup tables.

For each changed visit it replaces the citation rows, sets
total_deficiency_count, and clears narrative_summary so the summary pipeline
rewrites it from the corrected facts.

Usage:
  python3 scrapers/il_foia_recount.py
  python3 scrapers/il_foia_recount.py --write --confirm-changes 412
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scrapers.il_foia_parse import citation_count_from_tags, parse_citations  # noqa: E402

AGENCY = "IDPH-DAL"

LOAD_SQL = """
SELECT
    i.id::text AS inspection_id,
    i.source_event_id,
    i.total_deficiency_count AS stored_count,
    f.publishable,
    coalesce(s.raw->>'tags', '') AS tags,
    coalesce(
        (SELECT array_agg(d.code ORDER BY d.code) FROM deficiencies d WHERE d.inspection_id = i.id),
        ARRAY[]::text[]
    ) AS stored_codes
FROM inspections i
JOIN facilities f ON f.id = i.facility_id
JOIN il_source_rows s
  ON s.source = 'foia_visits'
 AND s.raw->>'visit_id' = i.source_event_id
WHERE f.state_code = 'IL'
  AND i.source_agency = %s
"""


def load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    for name in (".env.local", ".env"):
        path = REPO_ROOT / name
        if path.exists():
            load_dotenv(path)


def database_url() -> str:
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        sys.exit("DATABASE_URL is not set.")
    return url


def plan_visit(row: dict) -> dict | None:
    """The change for one visit, or None when the stored rows already match."""
    tags = row["tags"] or ""
    new_count = citation_count_from_tags(tags, row["source_event_id"] or "visit")
    citations = parse_citations(tags, row["source_event_id"] or "visit")
    new_codes = sorted(c["code"] for c in citations)
    stored_codes = sorted(row["stored_codes"] or [])
    if row["stored_count"] == new_count and stored_codes == new_codes:
        return None
    return {
        "inspection_id": row["inspection_id"],
        "source_event_id": row["source_event_id"],
        "publishable": bool(row["publishable"]),
        "old_count": row["stored_count"],
        "new_count": new_count,
        "old_codes": stored_codes,
        "citations": citations,
        "tags": tags,
    }


def bucket(change: dict) -> str:
    old, new = change["old_count"], change["new_count"]
    if new is None:
        return "becomes unknown"
    if (old or 0) > 0 and new == 0:
        return "citations to zero"
    if not old and new > 0:
        return "zero or unknown to citations"
    if new > (old or 0):
        return "count up"
    if new < (old or 0):
        return "count down"
    return "same count, rows corrected"


def show_bucket(plans: list[dict], name: str) -> None:
    print(f"\nEvery visit in '{name}':")
    for plan in plans:
        if bucket(plan) != name:
            continue
        cell = " | ".join(line.strip() for line in plan["tags"].replace("_x000D_", "\n").splitlines() if line.strip())
        print(f"  {plan['source_event_id']}: {plan['old_count']} -> {plan['new_count']}  {cell[:220]}")


def summarize(plans: list[dict], total: int) -> None:
    print(f"Illinois FOIA visits read: {total}")
    print(f"Visits that would change: {len(plans)}")
    print(f"  on published homes: {sum(1 for p in plans if p['publishable'])}")
    buckets: dict[str, int] = {}
    for plan in plans:
        buckets[bucket(plan)] = buckets.get(bucket(plan), 0) + 1
    for name in sorted(buckets):
        print(f"  {name}: {buckets[name]}")
    old_rows = sum(len(p["old_codes"]) for p in plans)
    new_rows = sum(len(p["citations"]) for p in plans)
    print(f"Citation rows: {old_rows} replaced by {new_rows}")
    print("\nSample (visit, old count -> new count, cell):")
    for plan in plans[:40]:
        cell = " | ".join(line.strip() for line in plan["tags"].replace("_x000D_", "\n").splitlines() if line.strip())
        print(f"  {plan['source_event_id']}: {plan['old_count']} -> {plan['new_count']}  {cell[:170]}")


def write(conn, plans: list[dict]) -> None:
    stamp = date.today().strftime("%Y%m%d")
    insp_backup = f"backup.il_recount_{stamp}_inspections"
    defs_backup = f"backup.il_recount_{stamp}_deficiencies"
    ids = [p["inspection_id"] for p in plans]
    with conn.cursor() as cur:
        cur.execute("CREATE SCHEMA IF NOT EXISTS backup")
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS {insp_backup} AS "
            "SELECT id, total_deficiency_count, narrative_summary, narrative_summary_version, now() AS backed_up_at "
            "FROM inspections WHERE false"
        )
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS {defs_backup} AS "
            "SELECT d.*, now() AS backed_up_at FROM deficiencies d WHERE false"
        )
        cur.execute(
            f"INSERT INTO {insp_backup} SELECT id, total_deficiency_count, narrative_summary, "
            "narrative_summary_version, now() FROM inspections WHERE id::text = ANY(%s)",
            (ids,),
        )
        cur.execute(
            f"INSERT INTO {defs_backup} SELECT d.*, now() FROM deficiencies d WHERE d.inspection_id::text = ANY(%s)",
            (ids,),
        )
        for table in (insp_backup, defs_backup):
            cur.execute(f"REVOKE ALL ON {table} FROM anon, authenticated")
    conn.commit()
    print(f"Backed up {len(ids)} inspections to {insp_backup} and their rows to {defs_backup}")

    for start in range(0, len(plans), 100):
        chunk = plans[start:start + 100]
        with conn.cursor() as cur:
            for plan in chunk:
                cur.execute("DELETE FROM deficiencies WHERE inspection_id = %s", (plan["inspection_id"],))
                for citation in plan["citations"]:
                    cur.execute(
                        """
                        INSERT INTO deficiencies (
                            inspection_id, code, description, severity, state_severity_raw,
                            is_repeat, civil_money_penalty, status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            plan["inspection_id"],
                            citation["code"][:200],
                            (citation.get("raw_line") or "")[:2000] or None,
                            citation.get("severity"),
                            citation.get("state_severity_raw"),
                            bool(citation.get("is_repeat")),
                            citation.get("civil_money_penalty"),
                            citation.get("status") or "open",
                        ),
                    )
                cur.execute(
                    "UPDATE inspections SET total_deficiency_count = %s, narrative_summary = NULL, "
                    "narrative_summary_version = NULL WHERE id = %s",
                    (plan["new_count"], plan["inspection_id"]),
                )
        conn.commit()
        print(f"  wrote {start + len(chunk)} of {len(plans)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--confirm-changes", type=int, default=None)
    parser.add_argument("--show", default=None, help="Print every visit in this bucket, e.g. 'becomes unknown'.")
    args = parser.parse_args(argv)
    if args.write and args.confirm_changes is None:
        print("ERROR: --write needs --confirm-changes N from the dry run", file=sys.stderr)
        return 2

    load_env()
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(database_url(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(LOAD_SQL, (AGENCY,))
            rows = list(cur.fetchall())
        plans = [plan for plan in (plan_visit(row) for row in rows) if plan]
        summarize(plans, len(rows))
        if args.show:
            show_bucket(plans, args.show)
        if not args.write:
            print("\nDry run: nothing written.")
            return 0
        if args.confirm_changes != len(plans):
            print(
                f"ERROR: --confirm-changes {args.confirm_changes} does not match {len(plans)} changed visits. "
                "Nothing written.",
                file=sys.stderr,
            )
            return 2
        write(conn, plans)
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
