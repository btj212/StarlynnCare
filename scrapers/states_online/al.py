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
    page = post(source, at, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "P"})
    dump("def_P", page.encode())
    for row in ("Select$0", "Select$5", "Page$2"):
        dump("def_" + row.replace("$", ""), post(source, at, page, M + "GridViewByFacility", row).encode())
    page = source.text("https://dph1.adph.state.al.us/FacilitiesDirectory/", use_cache=False)
    at = last["url"]
    report = at.rsplit("/", 1)[0] + "/ReportView.aspx?Report=FacilitiesDirectory"
    page = post(source, at, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "P"})
    dump("dir_P", page.encode())
    dump("dir_report", source.fetch(report, use_cache=False))
    page = post(source, at, page, M + "RadioButtonListReportType$2", **{M + "RadioButtonListReportType": "Export to Excel"})
    dump("dir_xl", page.encode())
    dump("dir_report_xl", source.fetch(report, use_cache=False))
    return []
