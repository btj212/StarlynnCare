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
c.execute("select id::text, city_slug, slug from backup.tx_hhsc_unlist_20270101_five order by slug"); hidden = c.fetchall()
post_profile_revalidation(sorted({p for _, ci, sl in hidden for p in profile_paths("TX", ci, sl)}), [r[0] for r in hidden])
c.execute("select count(*) from facilities where state_code='TX' and publishable"); print("PAGE database live", c.fetchone()[0])
for _, ci, sl in hidden:
    for x in ("", "/inspections"):
        s, h = fetch(f"{B}/texas/{ci}/{sl}{x}")
        print("PAGE hidden", sl + x, s, re.findall(r"<title>(.*?)</title>", h)[:1], re.findall(r'rel="canonical" href="([^"]+)"', h)[:1])
for p in ["/texas"] + sorted({f"/texas/{ci}" for _, ci, _ in hidden}):
    s, h = fetch(B + p); t = visible_text(h)
    print("PAGE", p, s, re.findall(r"<title>(.*?)</title>", h)[:1], re.findall(r"[\d,]+\s+Licensed facilities indexed", t)[:1], "hidden links:", [sl for _, _, sl in hidden if f"/{sl}" in h])
c.execute("select city_slug,count(*) from facilities where state_code='TX' and publishable and city_slug in ('manchaca','georgetown','richardson') group by 1"); print("PAGE db cities", c.fetchall())
