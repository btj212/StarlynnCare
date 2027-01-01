"""Temporary: lists the District's pages so the parser can be written."""
import base64, hashlib, lzma, re, subprocess, tempfile
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from new_state_records import Home
from state_source import SourceError

AGENCY = "DC-HEALTH"
MIN_GAP_S = 2.5
LIST = "https://dchealth.dc.gov/node/167282"


def links(page):
    s = BeautifulSoup(page, "html.parser")
    out, head = [], ""
    for t in s.find_all(["p", "h2", "h3", "h4", "li", "a"]):
        if t.name == "a":
            out.append((head, t.get_text(" ", strip=True), t.get("href") or ""))
        elif t.name != "li":
            head = t.get_text(" ", strip=True)[:60]
    h1 = s.find("h1")
    return h1.get_text(" ", strip=True) if h1 else "", out


def wanted(rows):
    return [r for r in rows if re.search(r"inspection|survey", r[1], re.I) or ".pdf" in r[2].lower()]


def roster(source):
    _, rows = links(source.text(LIST))
    homes = []
    s = BeautifulSoup(source.text(LIST), "html.parser")
    for a in s.select("li a[href]"):
        if re.search(r"/node/\d+$|/publication/pleasure", a["href"]) and a.find_parent(class_=re.compile("field")):
            homes.append(Home(external_id=a["href"].rsplit("/", 1)[1], name=a.get_text(" ", strip=True), city="Washington", source_url=urljoin(LIST, a["href"]), facility_type="x", license_status="LICENSED"))
            print("PROBE HOME", homes[-1].external_id, homes[-1].name)
    return homes


OLD = ("1767881", "1283141", "1283171")


def pdf(source, url):
    n = hashlib.md5(url.encode()).hexdigest()[:10]
    try:
        body = source.fetch(url)
    except SourceError as e:
        print("PROBE BAD", url, e)
        return
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(body); f.flush()
        r = subprocess.run(["pdftotext", "-bbox", f.name, "-"], capture_output=True)
    print("PROBE PDF", n, len(body), body[:5], len(r.stdout), url)
    t = base64.b64encode(lzma.compress(r.stdout)).decode()
    for i in range(0, len(t), 4000):
        print("DATA", n, t[i:i + 4000])


def read_home(source, home):
    seen = set()
    title, rows = links(source.text(home.source_url))
    print("PROBE ==", home.external_id, home.name, "|", title)
    for head, text, href in wanted(rows):
        url = urljoin(home.source_url, href)
        if ".pdf" in url.lower():
            print("PROBE DIRECT", head, "|", text, url)
            if url not in seen and (home.external_id in OLD or "/attachments/" not in url):
                seen.add(url); pdf(source, url)
            continue
        print("PROBE YEAR", head, "|", text, url)
        if url in seen or "/node" not in url and "/publication" not in url and "/page" not in url:
            continue
        seen.add(url)
        try:
            t2, r2 = links(source.text(url))
        except SourceError as e:
            print("PROBE BAD", url, e)
            continue
        print("PROBE TITLE", t2)
        for h, t, u in r2:
            if ".pdf" in u.lower():
                u = urljoin(url, u)
                print("PROBE FILE", h, "|", t, u)
                if u not in seen and (home.external_id in OLD or "/attachments/" not in u):
                    seen.add(u); pdf(source, u)
    return home
