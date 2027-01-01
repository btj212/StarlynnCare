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
    site = "https://quality.healthfinder.fl.gov/Facility-Provider"
    attempt("file11", lambda: source.fetch(f"{site}/ExportFacilityData?countySelection=null&facilityType=11"))
    page = attempt("alf", lambda: source.fetch(f"{site}/ALF?&type=1")).decode()
    soup = BeautifulSoup(page, "html.parser")
    token = soup.find("input", {"name": "__RequestVerificationToken"})["value"]
    attempt("csv", lambda: source.fetch(f"{site}/ALF?handler=ExportAsCSV", method="POST", data={
        "LicenseID": "", "LinkID": "", "__RequestVerificationToken": token}, use_cache=False))
    attempt("sitejs", lambda: source.fetch("https://quality.healthfinder.fl.gov/js/site.js"))
    attempt("mapjs", lambda: source.fetch("https://quality.healthfinder.fl.gov/js/FacilityMap.js"))
    return []
