"""Nevada: first look at the state's public search (temporary, prints pages to the job log)."""

from __future__ import annotations

import base64
import html
import io
import re
import sys
import tarfile
from urllib.parse import urljoin

from bs4 import BeautifulSoup

AGENCY = "NV-HCQC"
MIN_GAP_S = 3.0
SEARCH = "https://nvdpbh.aithent.com/Protected/LIC/LicenseeSearch.aspx?Program=HHF&PubliSearch=Y&returnURL=%7E%2FLogin.aspx%3FTI%3D0"
P = "ctl00$ContentPlaceHolder1$"


def form_data(page):
    soup = BeautifulSoup(page, "html.parser")
    data = {}
    for tag in soup.select("form input[name]"):
        kind = tag.get("type", "text")
        if kind in ("submit", "button", "image") or tag.has_attr("disabled") or (kind in ("radio", "checkbox") and not tag.has_attr("checked")):
            continue
        data[tag["name"]] = tag.get("value", "")
    for tag in soup.select("form select[name]"):
        if tag.has_attr("disabled"):
            continue
        option = tag.select_one("option[selected]") or tag.select_one("option")
        data[tag["name"]] = option.get("value", "") if option else ""
    return data


def roster(source):
    saved = {}

    def note(resp, *a, **k):
        print("HTTP", resp.request.method, resp.status_code, resp.url[:200], resp.headers.get("Content-Type"), resp.headers.get("Content-Disposition"), len(resp.content))
        source.last = resp.url

    source.session.hooks["response"].append(note)

    def post(at, page, target, **fields):
        data = form_data(page)
        data.update({"__EVENTTARGET": target, "__EVENTARGUMENT": ""})
        data.update({P + k.replace("__", "$"): v for k, v in fields.items()})
        return source.fetch(at, method="POST", data=data, use_cache=False)

    try:
        first = source.text(SEARCH, use_cache=False)
        u = "ucLicenseeSearchPublic__"
        picked = post(SEARCH, first, P + "ucLicenseeSearchPublic$cmbLicenseType", **{u + "cmbLicenseType": "AGC"}).decode("utf-8", "replace")
        saved["1picked.html"] = picked
        found = post(SEARCH, picked, P + "CommonLinkButton1", **{u + "cmbLicenseType": "AGC"}).decode("utf-8", "replace")
        saved["2found.html"] = found
        excel = post(SEARCH, found, P + "btnGenerateExcel", **{u + "cmbLicenseType": "AGC"}).decode("utf-8", "replace")
        frame = re.search(r'src="(/Protected/LIC/ReportRender[^"]*)"', excel)
        try:
            saved["3excel.bin"] = source.fetch(urljoin(SEARCH, frame[1]), use_cache=False)
        except Exception as exc:
            print("Error excel", exc)
        addresses = re.findall(r"window\.open\('(/Protected/INS/SODPublicView[^']+)'", html.unescape(found))
        for number in (0, 5, 9):
            at = urljoin(SEARCH, addresses[number])
            page = source.text(at, use_cache=False)
            saved[f"4home{number}.html"] = page
            n = 0
            for a in BeautifulSoup(page, "html.parser").select("a[href], input[type=submit], input[type=image]"):
                href, click = a.get("href", ""), a.get("onclick", "")
                print("HOMELINK", number, a.get("id"), href[:160], "|", click[:200], "|", a.get_text(" ", strip=True)[:60])
                opened = re.search(r"window\.open\('(/?[^']+)'", click)
                if n < 3 and number != 5 and ("ctl00_ContentPlaceHolder1" in (a.get("id") or "") or opened):
                    target = re.search(r"(?:__doPostBack\('|PostBackOptions\(\")([^'\"]+)", href)
                    if not (opened or target) or re.search("Sort|Close|Print", href + a.get_text()):
                        continue
                    n += 1
                    try:
                        saved[f"5home{number}link{n}.bin"] = source.fetch(urljoin(at, opened[1]), use_cache=False) if opened else post(at, page, target[1])
                    except Exception as exc:
                        print("Error link", exc)
    finally:
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:xz") as tar:
            for name, body in saved.items():
                body = body.encode() if isinstance(body, str) else body
                info = tarfile.TarInfo(name)
                info.size = len(body)
                tar.addfile(info, io.BytesIO(body))
        text = base64.b64encode(buf.getvalue()).decode()
        for i in range(0, len(text), 4000):
            print("SAMPLE " + text[i : i + 4000])
        sys.stdout.flush()
    sys.exit(0)
