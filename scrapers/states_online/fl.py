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


def note(resp, **_):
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
    url = f"{WEB}/facility_inspection_details.aspx?client_code=11&file_number=11969202&{TAIL}"
    page = attempt("details", lambda: source.fetch(url))
    attempt("export", lambda: post(source, url, page, "lbtSpreadsheet", ""))
    attempt("page2", lambda: post(source, url, page, "gridView", "Page$2"))
    attempt("page3", lambda: post(source, url, page, "gridView", "Page$3"))
    attempt("emptydocs", lambda: source.fetch(f"{WEB}/doc_results.aspx?file_number=11970253&client_code=11&lic_id=&{TAIL}"))
    docs = f"{WEB}/doc_results.aspx?file_number=11968311&client_code=11&lic_id=&{TAIL}"
    page = attempt("docs", lambda: source.fetch(docs))
    attempt("select", lambda: post(source, docs, page, "dg1", "Select$1"))
    attempt("docs2", lambda: post(source, docs, page, "dg1", "Page$2"))
    return []
