"""Alabama (probe, to be replaced by the parser)."""
from __future__ import annotations
import base64, lzma, re
from bs4 import BeautifulSoup
from new_state_records import Home
from state_source import SourceError, StateSource

AGENCY = "AL-ADPH"
MIN_GAP_S = 3.0
DEF = "https://dph1.adph.state.al.us/Deficiencies/default"
DIR = "https://dph1.adph.state.al.us/FacilitiesDirectory/default"


def form(page: str) -> dict[str, str]:
    soup = BeautifulSoup(page, "html.parser")
    data = {}
    for tag in soup.select("form input[name]"):
        kind = tag.get("type", "text")
        if kind in ("submit", "button", "image") or (kind in ("radio", "checkbox") and not tag.has_attr("checked")):
            continue
        data[tag["name"]] = tag.get("value", "")
    for tag in soup.select("form select[name]"):
        option = tag.select_one("option[selected]") or tag.select_one("option")
        data[tag["name"]] = option.get("value", "") if option else ""
    return data


def dump(name: str, body: bytes) -> None:
    print(f"PROBE {name} {len(body)}")
    text = base64.b64encode(lzma.compress(body)).decode()
    for at in range(0, len(text), 4000):
        print(f"DATA {name} {text[at:at + 4000]}")


def post(source, url, page, target, argument="", **changes):
    data = form(page)
    data.update({"__EVENTTARGET": target, "__EVENTARGUMENT": argument})
    data.update(changes)
    return source.text(url, method="POST", data=data, use_cache=False)


def roster(source: StateSource) -> list[Home]:
    M = "ctl00$MainContent$"
    last = {}

    def show(resp, *args, **kwargs):
        last["url"] = resp.url
        print("PROBE http", resp.request.method, resp.url, resp.status_code, resp.headers.get("Location"),
              resp.headers.get("Content-Type"), resp.headers.get("Content-Disposition"))

    source.session.hooks["response"].append(show)
    page = source.text("https://dph1.adph.state.al.us/Deficiencies/", use_cache=False)
    at = last["url"]
    first = post(source, at, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "P"})
    for row in (5, 15, 0):
        home = post(source, at, first, M + "GridViewByFacility", f"Select${row}")
        dump(f"home{row}", home.encode())
        rows = home.count("GridViewSurveys&#39;,&#39;Select$")
        for n in sorted({0, 1, rows - 1}):
            try:
                dump(f"home{row}_survey{n}", post(source, at, home, M + "GridViewSurveys", f"Select${n}").encode())
            except SourceError as exc:
                print("PROBE failed", row, n, exc)
    second = post(source, at, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "D"})
    dump("def_D", second.encode())
    page = source.text("https://dph1.adph.state.al.us/FacilitiesDirectory/", use_cache=False)
    at = last["url"]
    post(source, at, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "D"})
    dump("dir_D", source.fetch(at.rsplit("/", 1)[0] + "/ReportView?Report=FacilitiesDirectory", use_cache=False))
    return []
