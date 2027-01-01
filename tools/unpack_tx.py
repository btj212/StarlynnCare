"""Unpack the private Texas visits table to a CSV on the runner. Prints counts only."""
import base64, hashlib, json, lzma, os, sys
import csv
from datetime import date, timedelta
import psycopg

F = [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME, "dict_size": 1 << 23, "lc": 4, "lp": 0, "pb": 0}]
with psycopg.connect(os.environ["DATABASE_URL"]) as c:
    body = "".join(r[0] for r in c.execute("SELECT body FROM backup.tx_visits_private_20270101 ORDER BY n"))
assert hashlib.md5(body.encode()).hexdigest() == "328be25d9c4563f3c29773228fb8859b"
p = lzma.decompress(base64.b64decode(body), format=lzma.FORMAT_RAW, filters=F).decode().split("\x00")
cats, c = json.loads(p[0]), p[1:]
homes = [(h, int(m)) for h, m in zip(c[0].split("\n"), c[1].split("\n"))]
gap, length, viol = c[2].split("\n"), c[3].split("\n"), c[-1].split("\n")
rows, i = [], 0
for home, n in homes:
    day = date(2020, 1, 1)
    for _ in range(n):
        day += timedelta(days=int(gap[i]))
        r = {"STATEID": home, "EVENTID": c[4][i * 6 : i * 6 + 6], "EntranceDate": str(day - timedelta(days=int(length[i]))), "EXIT_DATE": str(day)}
        r |= {k: cats[k][ord(c[5 + j][i]) - 97] for j, k in enumerate(cats)}
        v = viol[i]
        r["StateViolations"] = "(none)" if v == "-" else "; ".join(f"P-{x[:-1]} s/s: {x[-1]}" for x in v.split(",")) if v else ""
        r |= {"NAME": "", "Address": "", "City": "", "Zip": ""}
        rows.append(r); i += 1
cols = ["CARES Region", "ABBREV", "STATEID", "EVENTID", "EntranceDate", "EXIT_DATE", "VisitType", "VisitSequence", "FullBook", "FullBookType", "Investigation", "InfectionControl", "SurveyLocation", "StateViolations"]
with open("/tmp/check.csv", "w", newline="") as f:
    w = csv.DictWriter(f, cols, extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows(rows)
assert hashlib.md5(open("/tmp/check.csv", "rb").read()).hexdigest() == "7638f541e81731fd90036190af6a90f3"
with open(sys.argv[1], "w", newline="") as f:
    w = csv.DictWriter(f, cols + ["NAME", "Address", "City", "Zip"]); w.writeheader(); w.writerows(rows)
print("homes", len(homes), "visits", len(rows))
