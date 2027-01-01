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

    def post(at, page, target, arg="", **fields):
        data = form_data(page)
        data.update({"__EVENTTARGET": target, "__EVENTARGUMENT": arg})
        data.update({P + k.replace("__", "$"): v for k, v in fields.items()})
        return source.fetch(at, method="POST", data=data, use_cache=False)

    try:
        first = source.text(SEARCH, use_cache=False)
        u = "ucLicenseeSearchPublic__"
        picked = post(SEARCH, first, P + "ucLicenseeSearchPublic$cmbLicenseType", **{u + "cmbLicenseType": "AGC"}).decode("utf-8", "replace")
        saved["1picked.html"] = picked
        found = post(SEARCH, picked, P + "CommonLinkButton1", **{u + "cmbLicenseType": "AGC"}).decode("utf-8", "replace")
        saved["2found.html"] = found
        res = P + "ucLicenseeSearchResult$ResultsGrid"
        for step in (11, 21, 31, 41, 45):
            found = post(SEARCH, found, res, arg=f"Page${step}").decode("utf-8", "replace")
            saved[f"2roster{step}.html"] = found
            if step == 31:
                addresses = re.findall(r"window\.open\('(/Protected/INS/SODPublicView[^']+)'", html.unescape(found))
        for number, path in (("old", "/Protected/INS/SODPublicView.aspx?LicenseeId=55252&Program=HHF&CredentialType=AGC&LicenseeType=B&mode=&EntityType=LSE&LicenseNumber=2194&AddressTypeCode=PHL&LicenseId=61088&LikePopUp=&Mode=V&IsPopUp=Y"), ("x", addresses[0]), ("y", addresses[4])):
            at = urljoin(SEARCH, path)
            page = source.text(at, use_cache=False)
            for grid, short in (("ucSODgrid", "s"), ("GridSODPOCAttachmentList", "a")):
                step, view = 1, page
                while True:
                    saved[f"{number}_{short}{step}.html"] = view
                    rows = BeautifulSoup(view, "html.parser").select(f"a[id*={grid}_ResultsGrid_]")
                    for a in rows:
                        target = re.search(r'PostBackOptions\("([^"]+)', a["href"])
                        if target and not target[1].endswith("lnkDoc") and (number == "old" or a["id"].endswith(("ctl04_lnkStatementOfDeficiency", "ctl02_lnkDocument", "ctl08_lnkStatementOfDeficiency"))):
                            try:
                                saved[f"{number}_{short}{step}_{a['id'].split('_')[-2]}.pdf"] = post(at, view, target[1])
                            except Exception as exc:
                                print("Error link", exc)
                    if f"{grid}$ResultsGrid','Page${step + 1}'" not in html.unescape(view):
                        break
                    step += 1
                    view = post(at, view, P + f"{grid}$ResultsGrid", arg=f"Page${step}").decode("utf-8", "replace")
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
