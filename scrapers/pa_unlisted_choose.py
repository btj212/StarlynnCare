#!/usr/bin/env python3
"""Decide which unlisted Pennsylvania homes are ready to list, and say why not.

A home is ready when the state's directory lists its license today and it serves
older adults. Each report counts residents and how many are 60 or older. Homes
run as mental health, brain injury or disability programs, or where most
residents are under 60, are held. The choice goes to a private table. No home
changes here.

    python3 scrapers/pa_unlisted_choose.py
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from statistics import median

TABLE = "backup.pa_publish_20270101b"
PROGRAM = re.compile(
    r"\bremed\b|action recovery|recovery center|neurorehab|neurorestorative|neuro trans|mentor abi|success rehab"
    r"|beechwood center|mental h|behavioral|developmental serv|counseling|keystone service|elwyn|merakey|devereux"
    r"|passavant mem|step by step|fitzmaurice|community services group|mon.yough|stairways|i & a residential|mercy life",
    re.I,
)
SERVED = re.compile(r"License\s*Capacity\s*:?\s*\d+\s+Residents\s*Served\s*:?\s*(\d{1,3})", re.I)
OLDER = re.compile(r"60\s*Years\s*of\s*Age\s*or\s*Older\s*:?\s*(\d{1,3})", re.I)


def older_share(body: str, beds: int | None) -> float | None:
    """Share of residents aged 60 or older on one report. None when the counts do not read.

    Scans often turn a 1 into a 7, so an impossible count is tried again with 1s.
    """
    served, older = SERVED.search(body), OLDER.search(body)
    if not served or not older:
        return None
    total, old = int(served[1]), int(older[1])
    if beds and total > beds:
        total = int(served[1].replace("7", "1"))
    if old > total:
        old = int(older[1].replace("7", "1"))
    if not total or old > total or (beds and total > beds):
        return None
    return old / total


def hold_reason(home: dict, directory: dict | None, shares: list[float]) -> str | None:
    if directory is None:
        return "license no longer in the state directory"
    if directory["license_status"] != "LICENSED":
        return "license under appeal"
    if PROGRAM.search(f"{home['name']} {home['legal_entity_name'] or ''}"):
        return "mental health, brain injury or disability program"
    if shares and median(shares) < 0.5:
        return "most residents under 60"
    return None


def main() -> None:
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute("SELECT external_id, home FROM backup.pa_directory_20270101")
        directory = {row["external_id"]: row["home"] for row in cur.fetchall()}
        cur.execute("""
            SELECT f.* FROM facilities f JOIN backup.pa_report_index_20270101 i ON i.external_id = f.external_id
             WHERE f.state_code = 'PA' AND NOT EXISTS (SELECT 1 FROM inspections n WHERE n.facility_id = f.id)""")
        homes = cur.fetchall()
        beds = {home["external_id"]: home["beds"] for home in homes}
        cur.execute("SELECT external_id, left(body, 20000) AS body FROM backup.pa_report_text_20270101 WHERE body IS NOT NULL")
        shares: dict[str, list[float]] = defaultdict(list)
        for row in cur:
            share = older_share(row["body"], beds.get(row["external_id"]))
            if share is not None:
                shares[row["external_id"]].append(share)
        cur.execute("""
            SELECT DISTINCT facility_id FROM backup.pa_staged_findings_20270101b d
              JOIN backup.pa_staged_visits_20270101b v ON v.id = d.visit_id
             WHERE v.problems = '[]'::jsonb AND v.id NOT IN (SELECT id FROM backup.pa_visit_license_20270101 WHERE left(external_id, 5) <> ALL (lic))
               AND v.visit_date > current_date - interval '36 months'""")
        cited = {row["facility_id"] for row in cur.fetchall()}
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {TABLE} (
                facility_id uuid PRIMARY KEY, external_id text, name text, beds int, older_share numeric,
                hold text, publishable_before boolean, before jsonb, chosen_at timestamptz DEFAULT now())""")
        cur.execute(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
        kinds: Counter[str] = Counter()
        rooms: Counter[str] = Counter()
        for home in homes:
            own = shares[home["external_id"]]
            hold = hold_reason(home, directory.get(home["external_id"]), own)
            if hold is None and home["id"] not in cited:
                hold = "no citation under this license in the last three years"
            kinds[hold or "ready"] += 1
            rooms[hold or "ready"] += home["beds"] or 0
            before = {key: home[key] for key in ("name", "beds", "license_subtype", "license_expiration", "phone", "has_inspection_text")}
            # The values from before the first run are the ones to go back to.
            cur.execute(
                f"""INSERT INTO {TABLE} (facility_id, external_id, name, beds, older_share, hold, publishable_before, before)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (facility_id) DO UPDATE SET hold = excluded.hold, older_share = excluded.older_share, chosen_at = now()""",
                (home["id"], home["external_id"], home["name"], home["beds"], round(median(own), 2) if own else None,
                 hold, home["publishable"], json.dumps(before, default=str)),
            )
    for kind, count in kinds.most_common():
        print(f"{count} homes, {rooms[kind]} beds: {kind}")


if __name__ == "__main__":
    main()
