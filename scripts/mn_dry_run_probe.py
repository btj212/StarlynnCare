"""Read-only: what Sunday's Minnesota load would add with the old and the new matching.

Uses the loader's own matching and its own duplicate check. Prints ids, counts and report file names.
"""
import json, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import psycopg
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scrapers"), str(ROOT / "scripts")]
import mn_mdh_to_bundle as new
import mn_mdh_to_bundle_old as old
import mn_inspections_ingest as ing

d = ROOT / ".firecrawl/mn-scrape"
findings = json.loads(sorted(d.glob("mn-findings-*.json"))[-1].read_text())
alrc = json.loads(sorted(d.glob("mn-alrc-facilities-*.json"))[-1].read_text())
by_key = {f"{new.slugify_name(f['name'])}|{new.slugify_name(f['city'])}": f for f in alrc}

with psycopg.connect(os.environ["DATABASE_URL"], options="-c default_transaction_read_only=on") as conn:
    facs = ing.fetch_target_facilities(conn, license_filter=None, limit=None, dementia_only=False)
    cur = conn.cursor()
    cur.execute("""select f.id::text, f.license_number, f.street, coalesce(f.publishable,false)
                   from facilities f where f.state_code='MN'""")
    info = {r[0]: r[1:] for r in cur.fetchall()}
    cur.execute("""select i.facility_id::text, i.source_url, i.inspection_date, i.inspection_type, coalesce(i.complaint_id,'')
                   from inspections i join facilities f on f.id=i.facility_id where f.state_code='MN'""")
    rows = cur.fetchall()
have = {(r[0], r[1]) for r in rows}
taken = {(r[0], str(r[2]), r[3], r[4]) for r in rows}

def run(mod):
    b = mod.build_bundle(findings, by_key)
    attached, adds = set(), set()
    for fac, insps in ing.match_bundle_to_facilities(b, facs):
        for i in insps:
            attached.add((fac["id"], i["source_url"]))
            if (fac["id"], i["source_url"]) in have: continue
            if (fac["id"], i["inspection_date"], i["inspection_type"], i["complaint_id"] or "") in taken: continue
            adds.add((fac["id"], i["source_url"]))
    return attached, adds

print("OLD"); oa, od = run(old)
print("NEW"); na, nd = run(new)
n = lambda s: sorted((info[f][0], u.split("/")[-1]) for f, u in s)
print("reports attached: old", len(oa), "new", len(na)); print("would be added: old", len(od), "new", len(nd))
print("attached only with the new matching:", n(na - oa))
print("no longer attached:", n(oa - na))
print("no longer added:", n(od - nd))
print("homes with at least one report: old", len({f for f, _ in oa}), "new", len({f for f, _ in na}))
for lic in ("ALRC:510", "ALRC:484", "ALRC:586"):
    print(lic, "still attached:", [u for l, u in n(na) if l == lic], "; would be added:", [u for l, u in n(nd) if l == lic])
print("still added by home:", Counter(l for l, _ in n(nd)).most_common(60))

# How far the same cause reaches, counts only.
num = lambda s: (re.match(r"\s*(\d+)", s or "") or [None, None])[1]
groups, wrong_live, wrong_reports = set(), set(), 0
recs = defaultdict(list)
for f in findings: recs[f"{new.slugify_name(f.get('providerName',''))}|{new.slugify_name(f.get('city',''))}"].append(f)
lic2 = {v[0]: k for k, v in info.items()}
for k, rs in recs.items():
    a = by_key.get(k)
    if not a or len(rs) < 2: continue
    fid = lic2.get(f"ALRC:{a['alrc_id']}")
    if not fid: continue
    groups.add(k); mine = num(info[fid][1])
    for r in rs:
        if mine and num(r.get("address")) and num(r["address"]) != mine:
            for i in (r.get("inspections") or []) + (r.get("complaints") or []):
                if (fid, i.get("link")) in have:
                    wrong_reports += 1
                    if info[fid][2]: wrong_live.add(fid)
print("name+city groups with several state records on our list:", len(groups))
print("stored reports whose state record has a different street number:", wrong_reports, "; at live homes:", len(wrong_live))
