"""After hiding 30 Texas homes: refresh their pages, then read live pages against the database."""
import os, re, sys
import psycopg
sys.path.insert(0, "scripts/validate"); sys.path.insert(0, "scripts")
_src = open("scripts/validate/comparison_guard_check.py").read()
_g = {"__name__": "guard", "__file__": os.path.abspath("scripts/validate/comparison_guard_check.py")}
exec(_src[: _src.index("def main(")], _g)
fetch, fetch_with_retry, visible_text = _g["fetch"], _g["fetch_with_retry"], _g["visible_text"]
from revalidate_profiles import post_profile_revalidation, profile_paths
B = "https://www.starlynncare.com"
conn = psycopg.connect(os.environ["DATABASE_URL"], prepare_threshold=None); c = conn.cursor()
c.execute("select id::text, city_slug, slug from backup.tx_hhsc_unlist_20270101 order by slug"); hidden = c.fetchall()
c.execute("""select distinct f.id::text, f.city_slug, f.slug from backup.tx_hhsc_p1735_text_20270101 b join inspections i on i.id=b.inspection_id
 join facilities f on f.id=i.facility_id where f.publishable"""); p35 = c.fetchall()
ids = [r[0] for r in hidden + p35]
paths = sorted({p for _, ci, sl in hidden + p35 for p in profile_paths("TX", ci, sl)})
post_profile_revalidation(paths, ids)
for _, ci, sl in hidden:
    s, h = fetch(f"{B}/texas/{ci}/{sl}"); t = visible_text(h)
    print("PAGE hidden", sl, s, re.findall(r"<title>(.*?)</title>", h)[:1], re.findall(r'rel="canonical" href="([^"]+)"', h)[:1], re.findall(r'name="robots" content="([^"]+)"', h)[:2], "refresh" if "http-equiv=\"refresh\"" in h else "", len(t))
c.execute("select count(*) from facilities where state_code='TX' and publishable"); print("PAGE database live", c.fetchone()[0])
for p in ("/", "/texas", "/texas/irving", "/texas/wimberley", "/texas/anna", "/texas/conroe", "/texas/galveston"):
    s, h = fetch(B + p); t = visible_text(h)
    left = [sl for _, ci, sl in hidden if f"/{sl}" in h]
    print("PAGE", p, s, re.findall(r"<title>(.*?)</title>", h)[:1], re.findall(r"[\d,]+ licensed (?:facilities|homes)|[\d,]+\s+Licensed facilities indexed", t)[:2], "1,803" in t, "hidden links:", left)
c.execute("""select city_slug,count(*) from facilities where state_code='TX' and publishable and city_slug in ('irving','wimberley','anna','conroe','galveston') group by 1"""); print("PAGE db cities", c.fetchall())
c.execute("""with v as (select i.id,i.facility_id,i.inspection_date,max(d.severity) mx,count(*) n,(array_agg(d.severity order by d.code))[1] s1,
 count(*) over (partition by i.facility_id,i.inspection_date) same from inspections i join deficiencies d on d.inspection_id=i.id join facilities f on f.id=i.facility_id
 where f.state_code='TX' and f.publishable group by i.id)
 select f.city_slug,f.slug,v.inspection_date,v.mx,v.n from v join facilities f on f.id=v.facility_id where mx>=3 and s1<3 and same=1 and inspection_date>'2026-01-01' order by md5(v.id::text) limit 40""")
L = {3: "Actual harm", 4: "Immediate threat"}; ok = 0; bad = []; off = 0
for ci, sl, d, mx, n in c.fetchall():
    s, h = fetch_with_retry(f"{B}/texas/{ci}/{sl}"); t = visible_text(h)
    m = re.search(rf"{d:%b} {d.day}, {d.year} (?:(?!HHSC).){{0,120}}HHSC (.{{0,60}}?) · {n}\b", t)
    if not m: off += 1; continue
    if L[mx].lower() in m[1].lower(): ok += 1
    else: bad.append((sl, str(d), m[1], mx))
print("PAGE badges right", ok, "wrong", bad, "visit not in the short list", off)
n = 0
for _, ci, sl in p35:
    for x in ("", "/inspections"):
        s, h = fetch_with_retry(f"{B}/texas/{ci}/{sl}{x}"); n += "must notify the fire department (new large" in h
print("PAGE pages still carrying the removed rule text", n, "of", 2 * len(p35))
