"""Florida: first look at the form posts on the state's inspection pages."""
import base64
import lzma
from urllib.parse import urljoin

from bs4 import BeautifulSoup

AGENCY = "FL-AHCA"
MIN_GAP_S = 2.5
WEB = "https://apps.ahca.myflorida.com/dm_web"
TAIL = "provider_name=&provider_type=Assisted+Living+Facility"


def show(label, body):
    packed = base64.b64encode(lzma.compress(body)).decode()
    print(f"PAGE {label} {len(body)}")
    for at in range(0, len(packed), 4000):
        print(f"SAMPLE {label} {packed[at:at + 4000]}")


def post(source, url, page, target, argument):
    soup = BeautifulSoup(page, "html.parser")
    data = {i["name"]: i.get("value", "") for i in soup.select("form#form1 input[type=hidden]") if i.get("name")}
    data |= {"__EVENTTARGET": target, "__EVENTARGUMENT": argument}
    return source.fetch(url, method="POST", data=data, use_cache=False)


LAST = {}


def note(resp, **_):
    LAST["url"] = resp.url
    print("ANSWER", resp.request.method, resp.status_code, resp.headers.get("Content-Type"),
          resp.headers.get("Content-Disposition"), resp.headers.get("Location"), resp.url)


def attempt(label, call):
    try:
        body = call()
        show(label, body)
        return body
    except Exception as exc:
        print("FAIL", label, type(exc).__name__, exc)
        return b""


def roster(source):
    source.session.hooks["response"].append(note)
    source.tries = 1
    import re
    for number, picks in (("11968311", (1, 2)), ("11969105", (1, 2, 4))):
        docs = f"{WEB}/doc_results.aspx?file_number={number}&client_code=11&lic_id=&{TAIL}"
        page = attempt(f"docs{number}", lambda: source.fetch(docs))
        docs = LAST["url"]
        attempt(f"docexport{number}", lambda: post(source, docs, page, "lbtSpreadsheet", ""))
        for pick in picks:
            body = attempt(f"select{number}-{pick}", lambda: post(source, docs, page, "dg1", f"Select${pick}"))
            found = re.search(rb"window\.open\('http://([^']+\.pdf)'\)", body)
            if found:
                attempt(f"pdf{number}-{pick}", lambda: source.fetch("https://" + found[1].decode()))
    for number in ("11970253", "11969105"):
        url = f"{WEB}/facility_inspection_details.aspx?client_code=11&file_number={number}&{TAIL}"
        page = attempt(f"details{number}", lambda: source.fetch(url))
        url = LAST["url"]
        attempt(f"export{number}", lambda: post(source, url, page, "lbtSpreadsheet", ""))
    return []
