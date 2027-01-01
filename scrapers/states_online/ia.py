"""Iowa: first look at the search results."""
import base64, lzma, re, sys
from state_source import SourceError
AGENCY = "IA-DIAL"
MIN_GAP_S = 2.5
SITE = "https://dia-hfd.iowa.gov"
def show(tag, body):
    data = base64.b64encode(lzma.compress(body)).decode()
    for i in range(0, len(data), 3000):
        print(f"SAMPLE {tag} {data[i:i+3000]}")
def roster(source):
    import json
    ids = []
    for kind in ("22", "28", "12", "23"):
        rows, total = [], 1
        while len(rows) < total:
            page = json.loads(source.fetch(SITE + "/Report/PublicEntityReportAjax", method="POST", data={
                "draw": "1", "start": str(len(rows)), "length": "100", "Search.EntityTypeIds": kind,
                "search[value]": "", "search[regex]": "false"}))
            total = page["recordsTotal"]
            if not page["data"]:
                break
            rows += page["data"]
        for row in rows:
            for key in ("administratorLicense", "email", "fax"):
                row.pop(key, None)
        show("roster" + kind, json.dumps({"total": total, "rows": rows}).encode())
        if kind in ("22", "28"):
            ids += [row["id"] for row in rows[::30]][:6]
    for home in [1789, 3216] + ids:
        body = source.fetch(f"{SITE}/home/VisitListAjax?id={home}", method="POST", data={
            "draw": "1", "start": "0", "length": "100", "search[value]": "", "search[regex]": "false"})
        show(f"visits{home}", body)
        if home in (1789, ids[0], ids[7]):
            for visit in json.loads(body)["data"]:
                if visit["violationsState"]:
                    show(f"codes{home}-{visit['id']}", source.fetch(f"{SITE}/home/GetRuleCodesForVisit?visitId={visit['id']}"))
                    break
    raise SourceError("first look only")
def read_home(source, home):
    return home
