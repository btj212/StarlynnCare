#!/usr/bin/env python3
"""Copy checked Pennsylvania visits from the private tables into the live ones.

Dry run by default. --apply copies the records. The weekly job publishes a home
once it holds a recent visit, so apply only when these homes may go public.

Held back: a visit whose report we could not read in full, and every visit of a
home that already has a record here. Each is printed with its reason.

    python3 scrapers/pa_unlisted_promote.py
    python3 scrapers/pa_unlisted_promote.py --apply
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

SCRAPERS_DIR = Path(__file__).resolve().parent
if str(SCRAPERS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRAPERS_DIR))

READY = """
    FROM backup.pa_staged_visits_20270101 v
    JOIN facilities f ON f.id = v.facility_id
   WHERE v.problems = '[]'::jsonb
     AND f.state_code = 'PA' AND f.license_status = 'LICENSED'
     AND NOT EXISTS (SELECT 1 FROM inspections i WHERE i.facility_id = v.facility_id
                      AND i.raw_data->>'reader' IS DISTINCT FROM 'pa_lis_reader')
     AND NOT EXISTS (SELECT 1 FROM inspections i WHERE i.id = v.id)
"""

VISITS = f"""
    INSERT INTO inspections (id, facility_id, inspection_date, inspection_type, is_complaint,
                             total_deficiency_count, source_url, source_agency, narrative_summary, raw_data)
    SELECT v.id, v.facility_id, v.visit_date, 'inspection', false,
           (SELECT count(*) FROM backup.pa_staged_findings_20270101 d WHERE d.visit_id = v.id),
           v.pdf_url, 'PA-DHS-OLTL',
           CASE WHEN v.clean THEN 'The Pennsylvania Department of Human Services report for this visit says no deficiencies were found.'
                ELSE (SELECT 'The Pennsylvania Department of Human Services report for this visit lists '
                             || CASE WHEN n = 1 THEN 'one citation. ' ELSE n || ' citations. One of them: ' END || summary
                        FROM (SELECT d.summary, d.code, d.number,
                                     (SELECT count(*) FROM backup.pa_staged_findings_20270101 a WHERE a.visit_id = v.id) AS n
                                FROM backup.pa_staged_findings_20270101 d WHERE d.visit_id = v.id AND d.summary IS NOT NULL) s
                       ORDER BY (code ~ ' (2600|2800)[.]42') DESC, number LIMIT 1) END,
           jsonb_build_object('reader', 'pa_lis_reader', 'reason', v.reason, 'scope', v.scope,
                              'visit_dates', v.visit_dates, 'letter', v.letter, 'other_files', v.other_files)
    {READY}
    RETURNING id
"""

# Where the state blacked out too much to summarize, say so and name the rule.
FINDINGS = """
    INSERT INTO deficiencies (id, inspection_id, code, description, inspector_narrative, plan_of_correction,
                              severity, immediate_jeopardy, is_repeat, status, cited_date, state_severity_raw)
    SELECT d.id, d.visit_id, d.code, t.text, t.text,
           CASE WHEN d.scanned THEN NULL ELSE nullif(d.plan, '') END,
           1, false, d.is_repeat,
           CASE d.status WHEN 'implemented' THEN 'corrected' WHEN 'not implemented' THEN 'open' END,
           v.visit_date, 'Citation'
      FROM backup.pa_staged_findings_20270101 d
      JOIN backup.pa_staged_visits_20270101 v ON v.id = d.visit_id
     CROSS JOIN LATERAL (SELECT coalesce(d.summary, 'Cited under the rule on ' || lower(coalesce(d.title, 'this subject'))
                                || '. The state''s public copy is too blacked out to say more.') AS text) t
     WHERE d.visit_id = ANY(%s)
"""

INVENTORY = """
    INSERT INTO pa_pdf_inventory (facility_id, inspection_id, pdf_url, inspection_date,
                                  download_status, parse_status, parse_method, backfill_status, parsed_at, backfilled_at)
    SELECT v.facility_id, v.id, v.pdf_url, v.visit_date, 'done', 'done', 'pa_lis_reader', 'done', now(), now()
      FROM backup.pa_staged_visits_20270101 v WHERE v.id = ANY(%s)
    ON CONFLICT (pdf_url) DO NOTHING
"""


def main() -> None:
    import psycopg

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn, conn.cursor() as cur:
        cur.execute("SELECT problems->>0, count(*) FROM backup.pa_staged_visits_20270101 WHERE problems <> '[]'::jsonb GROUP BY 1 ORDER BY 2 DESC")
        print("held:", json.dumps(dict(cur.fetchall()), indent=1))
        cur.execute(VISITS)
        ids = [row[0] for row in cur.fetchall()]
        cur.execute(FINDINGS, (ids,))
        findings = cur.rowcount
        cur.execute(INVENTORY, (ids,))
        cur.execute("SELECT count(DISTINCT facility_id) FROM inspections WHERE id = ANY(%s)", (ids,))
        homes = cur.fetchone()[0]
        print(f"{homes} homes, {len(ids)} visits, {findings} findings")
        if not ids:
            raise SystemExit("FAIL: nothing ready to copy")
        if args.apply:
            conn.commit()
            print("copied")
        else:
            conn.rollback()
            print("dry run, nothing kept")


if __name__ == "__main__":
    main()
