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


def show(resp, *args, **kwargs):
    print("PROBE http", resp.request.method, resp.url, resp.status_code, "->", resp.headers.get("Location"),
          "set-cookie", re.sub(r"=[^;,]{6,}", "=..", resp.headers.get("Set-Cookie", "")),
          "sent", [c.split("=")[0].strip() for c in (resp.request.headers.get("Cookie") or "").split(";")])


def roster(source: StateSource) -> list[Home]:
    M = "ctl00$MainContent$"
    source.session.hooks["response"].append(show)
    page = source.text("https://dph1.adph.state.al.us/Deficiencies/", use_cache=False)
    dump("first", page.encode())
    for name, url in (("slash", "https://dph1.adph.state.al.us/Deficiencies/"), ("default", DEF), ("aspx", DEF + ".aspx")):
        try:
            got = post(source, url, page, M + "DropDownListFacTypes", **{M + "DropDownListFacTypes": "P"})
        except SourceError as exc:
            print("PROBE failed", name, exc)
            continue
        print("PROBE", name, got.count("Specialty Care)</td>"))
        dump("post_" + name, got.encode())
    return []
