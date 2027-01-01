"""Read-only look at the Minnesota state listing. Writes nothing to the database."""
import json, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))
from mn_mdh_to_bundle import slugify_name

d = Path(".firecrawl/mn-scrape")
findings = json.loads(sorted(d.glob("mn-findings-*.json"))[-1].read_text())
alrc = json.loads(sorted(d.glob("mn-alrc-facilities-*.json"))[-1].read_text())
print("finding keys", {k: type(v).__name__ for k, v in findings[0].items()})
print("inspection keys", next(f["inspections"][0] for f in findings if f.get("inspections")))
print("alrc keys", alrc[0])
addr = sorted(d.glob("mn-alrc-addresses-*.json"))
if addr:
    a = json.loads(addr[-1].read_text()); print("alrc addresses", len(a), a[:1])
by, al = defaultdict(list), defaultdict(list)
for f in findings:
    by[slugify_name(f.get("providerName", "")) + "|" + slugify_name(f.get("city", ""))].append(f)
for a in alrc:
    al[slugify_name(a["name"]) + "|" + slugify_name(a["city"])].append(a)
dup = [k for k in by if len(by[k]) > 1 and k in al]
print("name+city keys with more than one state record, on report card:", len(dup), "; more than one report-card row:", sum(len(v) > 1 for v in al.values()))
for k in al:
    ids = {a["alrc_id"] for a in al[k]}
    if ids & {510, 484, 586}:
        print("==", k, al[k])
        for f in by.get(k, []):
            print({x: y for x, y in f.items() if x not in ("inspections", "complaints")})
            print("   ", [i.get("link", "").split("/")[-1] for i in (f.get("inspections") or []) + (f.get("complaints") or [])])
