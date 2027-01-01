"""Read the live page of every listed Texas home and compare it with the database."""
import os, re, sys
from concurrent.futures import ThreadPoolExecutor
import psycopg
sys.path.insert(0, "scripts/validate")
_src = open("scripts/validate/comparison_guard_check.py").read()
_g = {"__name__": "guard", "__file__": os.path.abspath("scripts/validate/comparison_guard_check.py")}
exec(_src[: _src.index("def main(")], _g)
fetch, fetch_with_retry, visible_text = _g["fetch"], _g["fetch_with_retry"], _g["visible_text"]
print("START", flush=True)
B = "https://www.starlynncare.com"
for p in ("/", "/texas", "/texas/new-braunfels", "/texas/el-paso"):
    s, h = fetch(B + p)
    t = visible_text(h)
    print("PAGE", p, s, re.findall(r"<title>(.*?)</title>", h)[:1], re.findall(r"[\d,]+ (?:licensed )?(?:facilities|homes)", t)[:4])
c = psycopg.connect(os.environ["DATABASE_URL"], prepare_threshold=None).cursor()
c.execute("""select f.city_slug,f.slug,f.license_number,f.beds,f.last_inspection_date,
 count(distinct i.id) filter (where i.inspection_date>=current_date-interval '36 months'),
 count(d.id) filter (where i.inspection_date>=current_date-interval '36 months'), bool_or(i.raw_data->>'pia_batch'='tx_hhsc_b2')
 from facilities f left join inspections i on i.facility_id=f.id left join deficiencies d on d.inspection_id=i.id
 where f.state_code='TX' and f.publishable group by f.id order by 8 desc, md5(f.id::text)""")
rows = c.fetchall(); n2 = sum(1 for r in rows if r[7]); rows = rows[:n2 + 150]
print("added homes", n2, "reading", len(rows))
def one(r):
    city, slug, lic, beds, last, v, cit, b2 = r
    s, h = fetch_with_retry(f"{B}/texas/{city}/{slug}")
    if s != 200: return slug, [f"status {s}"], ""
    t = visible_text(h); bad = []
    if lic not in t: bad.append("license")
    if beds and not re.search(rf"Licensed beds\s+{beds}\b", t): bad.append("beds")
    d = f"{last:%B} {last.day}, {last.year}"
    if d not in t and f"{last:%b} {last.day}, {last.year}" not in t: bad.append("last visit")
    b = re.search(r"(\d+|No) citations? in the last 3 years", t)
    got = None if not b else 0 if b[1] == "No" else int(b[1])
    if got is None and cit: bad.append("no citation count")
    elif got is not None and got != cit: bad.append(f"citations {got}/{cit}")
    elif got is None: k0.append(t[t.find("bed ALF"): t.find("bed ALF") + 120])
    if "Not enough homes in this care setting" in t: bad.append("no comparison")
    return slug, bad, t
from collections import Counter
k0 = []; k = Counter(); shown = 0
with ThreadPoolExecutor(4) as ex:
    for i, (slug, bad, t) in enumerate(ex.map(one, rows)):
        if i == 0: j = t.find("Licensed beds"); print("SAMPLE", slug, t[max(0, j - 700): j + 1500])
        for b in bad: k[re.sub(r"[\d/,]+", "#", b)] += 1
        k["ok" if not bad else "differs"] += 1
        if bad and shown < 40: shown += 1; print("DIFF", slug, bad)
        if i % 100 == 99: print(i + 1, dict(k), flush=True)
print("TOTAL", dict(k)); print("PAGE none-in-3-years wording", Counter(re.sub(r"\d+", "#", x)[:60] for x in k0).most_common(4))
