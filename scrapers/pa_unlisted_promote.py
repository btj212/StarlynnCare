#!/usr/bin/env python3
"""Copy checked Pennsylvania visits from the private tables into the live ones.

Dry run by default. --apply copies the records and publishes the homes.
To undo: delete the inspections whose raw_data reader is pa_lis_reader, then put
back `before` and `publishable_before` from backup.pa_publish_20270101b.

Held back: a home that pa_unlisted_choose.py holds, a visit whose report we could
not read in full, a home with a report that did not download, and every visit of a
home that already has a record here. A visit made under an earlier license is left
out too. The state lists those with the home, but they are the record of whoever
ran it before.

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
    FROM backup.pa_staged_visits_20270101b v
    JOIN facilities f ON f.id = v.facility_id
    JOIN backup.pa_publish_20270101b p ON p.facility_id = v.facility_id AND p.hold IS NULL
   WHERE v.problems = '[]'::jsonb
     AND v.id NOT IN (SELECT id FROM backup.pa_visit_license_20270101 WHERE left(external_id, 5) <> ALL (lic))
     AND f.state_code = 'PA' AND f.license_status = 'LICENSED'
     AND NOT EXISTS (SELECT 1 FROM inspections i WHERE i.facility_id = v.facility_id
                      AND i.raw_data->>'reader' IS DISTINCT FROM 'pa_lis_reader')
     AND NOT EXISTS (SELECT 1 FROM inspections i WHERE i.id = v.id)
     AND NOT EXISTS (SELECT 1 FROM backup.pa_report_text_20270101 t WHERE t.external_id = v.external_id AND t.body IS NULL)
"""

# A few summaries were written by hand, and the second reading fixed some titles and marks.
FOUND = """(
    SELECT d.id, d.visit_id, d.number, d.code, d.is_repeat, d.scanned, coalesce(x.title, d.title) AS title,
           CASE WHEN x.finding_id IS NULL THEN d.status ELSE x.status END AS status,
           CASE WHEN x.finding_id IS NULL THEN d.plan ELSE x.plan END AS plan, coalesce(h.summary, d.summary) AS summary
      FROM backup.pa_staged_findings_20270101b d
      LEFT JOIN backup.pa_finding_fixes_20270101 x ON x.finding_id = d.id
      LEFT JOIN backup.pa_hand_summaries_20270101 h ON h.text_md5 = md5(coalesce(d.title, '') || '|' || d.state_text))"""

# The state gives one or more reasons for each visit. A scan can read "Incident" as "/ncident".
REASON = "replace(coalesce(v.reason, ''), '/n', 'In')"
KIND = f"""
    CASE WHEN {REASON} LIKE '%%,%%' THEN
              replace(replace(replace({REASON}, 'Incident', 'Facility-reported incident'), 'Renewal', 'License renewal'),
                      'Change Legal Entity', 'Change of ownership')
         WHEN {REASON} = 'Complaint' THEN 'complaint'
         WHEN {REASON} = 'Incident' THEN 'facility_reported_incident'
         WHEN {REASON} = 'Monitoring' THEN 'monitoring'
         WHEN {REASON} = 'New' THEN 'initial'
         WHEN {REASON} = 'Change Legal Entity' THEN 'change of ownership'
         WHEN {REASON} LIKE 'Renewal%%' THEN 'inspection'
         ELSE 'other' END
"""

VISITS = f"""
    INSERT INTO inspections (id, facility_id, inspection_date, inspection_type, is_complaint,
                             total_deficiency_count, source_url, source_agency, narrative_summary, raw_data)
    SELECT v.id, v.facility_id, v.visit_date, {KIND}, {REASON} LIKE '%%Complaint%%',
           (SELECT count(*) FROM {FOUND} d WHERE d.visit_id = v.id),
           v.pdf_url, 'PA-DHS-OLTL',
           CASE WHEN v.clean THEN 'The Pennsylvania Department of Human Services report for this visit says no deficiencies were found.'
                ELSE (SELECT 'The Pennsylvania Department of Human Services report for this visit lists '
                             || CASE WHEN n = 1 THEN 'one citation. ' ELSE n || ' citations. One of them: ' END || summary
                        FROM (SELECT d.summary, d.code, d.number,
                                     (SELECT count(*) FROM {FOUND} a WHERE a.visit_id = v.id) AS n
                                FROM {FOUND} d WHERE d.visit_id = v.id AND d.summary IS NOT NULL) s
                       ORDER BY (code ~ ' (2600|2800)[.]42') DESC, number LIMIT 1) END
           || CASE WHEN v.letter ? 'provisional license' THEN ' In the letter sent with this report, the state issued the home a provisional license.' ELSE '' END,
           jsonb_build_object('reader', 'pa_lis_reader', 'reason', {REASON}, 'scope', v.scope,
                              'visit_dates', v.visit_dates, 'letter', v.letter, 'other_files', v.other_files)
    {READY}
    RETURNING id
"""

# Where the state blacked out too much to summarize, say so and name the rule.
FINDINGS = f"""
    INSERT INTO deficiencies (id, inspection_id, code, description, inspector_narrative, plan_of_correction,
                              severity, immediate_jeopardy, is_repeat, status, cited_date, state_severity_raw)
    SELECT d.id, d.visit_id, d.code, t.text, t.text,
           CASE WHEN d.scanned THEN NULL ELSE nullif(d.plan, '') END,
           1, false, d.is_repeat,
           CASE d.status WHEN 'implemented' THEN 'corrected' WHEN 'not implemented' THEN 'open' END,
           v.visit_date, 'Citation'
      FROM {FOUND} d
      JOIN backup.pa_staged_visits_20270101b v ON v.id = d.visit_id
     CROSS JOIN LATERAL (SELECT coalesce(d.summary, 'Cited under the rule on ' || lower(coalesce(d.title, 'this subject'))
                                || '. The state''s public copy is too blacked out to say more.') AS text) t
     WHERE d.visit_id = ANY(%s)
"""

# The homes were last read from the directory in May. Use today's name, size and license date.
HOMES = r"""
    UPDATE facilities f
       SET name = regexp_replace(regexp_replace(d.home->>'name', '\mLlc\M', 'LLC', 'g'), '\mIi\M', 'II', 'g'),
           publishable = true, has_inspection_text = true, beds = (d.home->>'beds')::int, license_subtype = d.home->>'license_subtype',
           license_expiration = (d.home->>'license_expiration')::date, phone = coalesce(d.home->>'phone', f.phone),
           license_status_checked_at = d.loaded_at, updated_at = now()
      FROM backup.pa_directory_20270101 d, backup.pa_publish_20270101b p
     WHERE p.facility_id = f.id AND p.hold IS NULL AND f.state_code = 'PA' AND d.external_id = f.external_id
       AND EXISTS (SELECT 1 FROM inspections i WHERE i.facility_id = f.id AND i.raw_data->>'reader' = 'pa_lis_reader')
"""

INVENTORY = """
    INSERT INTO pa_pdf_inventory (facility_id, inspection_id, pdf_url, inspection_date,
                                  download_status, parse_status, parse_method, backfill_status, parsed_at, backfilled_at)
    SELECT v.facility_id, v.id, v.pdf_url, v.visit_date, 'done', 'done', 'pa_lis_reader', 'done', now(), now()
      FROM backup.pa_staged_visits_20270101b v WHERE v.id = ANY(%s)
    ON CONFLICT (pdf_url) DO NOTHING
"""


def main() -> None:
    import psycopg

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn, conn.cursor() as cur:
        cur.execute("SELECT problems->>0, count(*) FROM backup.pa_staged_visits_20270101b WHERE problems <> '[]'::jsonb GROUP BY 1 ORDER BY 2 DESC")
        print("held:", json.dumps(dict(cur.fetchall()), indent=1))
        cur.execute("SELECT max(loaded_at) < now() - interval '3 days' FROM backup.pa_directory_20270101")
        if args.apply and cur.fetchone()[0]:
            raise SystemExit("FAIL: the state directory was read more than 3 days ago. Read it and choose the homes again first.")
        cur.execute(VISITS)
        ids = [row[0] for row in cur.fetchall()]
        cur.execute(FINDINGS, (ids,))
        findings = cur.rowcount
        cur.execute(INVENTORY, (ids,))
        cur.execute(HOMES)
        cur.execute("SELECT inspection_type, count(*), count(*) FILTER (WHERE is_complaint) FROM inspections WHERE id = ANY(%s) GROUP BY 1 ORDER BY 2 DESC", (ids,))
        for kind, count, complaints in cur.fetchall():
            print(f"{count:6} {kind} ({complaints} with a complaint)")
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
