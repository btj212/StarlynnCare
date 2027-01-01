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
    page = source.text(DEF, use_cache=False)
    page = post(source, DEF, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "P"})
    dump("def_P", page.encode())
    for row in ("Select$0", "Select$5"):
        try:
            dump("def_" + row[7:], post(source, DEF, page, M + "GridViewByFacility", row).encode())
        except SourceError as exc:
            print("PROBE failed", row, exc)
    try:
        page = source.text(DIR, use_cache=False)
        page = post(source, DIR, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "P"})
        dump("dir_P", page.encode())
        dump("dir_report", source.fetch("https://dph1.adph.state.al.us/FacilitiesDirectory/ReportView.aspx?Report=FacilitiesDirectory", use_cache=False))
        page = post(source, DIR, page, M + "RadioButtonListReportType$2", **{M + "RadioButtonListReportType": "Export to Excel"})
        dump("dir_xl", page.encode())
        dump("dir_report_xl", source.fetch("https://dph1.adph.state.al.us/FacilitiesDirectory/ReportView.aspx?Report=FacilitiesDirectory", use_cache=False))
    except SourceError as exc:
        print("PROBE failed dir", exc)
    return []
