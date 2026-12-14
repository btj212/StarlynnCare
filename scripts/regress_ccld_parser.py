#!/usr/bin/env python3
"""Compare origin/main's CA report parser with the working-tree parser.

Reads saved CDSS HTML from a directory. Does not open a database and does not
fetch from CDSS. Prints JSON:

    pages_changed  how many pages have a different (section, type) list
    changed        those pages, each {file, old, new}
    lost           old pairs with a real section that this parser did not return
    upgraded       old pairs whose section was empty, and this parser filled in
                   a printed section of the same type on that page
    skipped        AppleDouble sidecars (names starting with ._) and paths that
                   are not regular files

old and new are the deficiencies parse_report returned, in order, including a
narrative-derived citation when that is what the parser produced. A page that
gains a citation is changed. An empty section that becomes the printed section
is an upgrade, not a loss.

Run: python scripts/regress_ccld_parser.py scripts/fixtures/ca_9099d
"""

from __future__ import annotations

import importlib.util
import json
import os
import stat
import sys
import tempfile
import types
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NEW_PARSER = ROOT / "scrapers" / "ccld_citations_ingest.py"
MAIN_SPEC = "origin/main:scrapers/ccld_citations_ingest.py"


def _stub_psycopg() -> None:
    """The ingest module imports psycopg at load. Parsing does not connect."""
    for name in ("psycopg", "psycopg.errors", "psycopg.types", "psycopg.types.json"):
        sys.modules.setdefault(name, types.ModuleType(name))
    psycopg = sys.modules["psycopg"]
    psycopg.Connection = getattr(psycopg, "Connection", object)
    errors = sys.modules["psycopg.errors"]
    if not hasattr(errors, "UniqueViolation"):
        errors.UniqueViolation = type("UniqueViolation", (Exception,), {})
    psycopg.errors = errors
    types_mod = sys.modules["psycopg.types"]
    psycopg.types = types_mod
    json_mod = sys.modules["psycopg.types.json"]
    json_mod.Jsonb = getattr(json_mod, "Jsonb", dict)
    types_mod.json = json_mod


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_main_parser():
    import subprocess

    source = subprocess.check_output(
        ["git", "show", MAIN_SPEC],
        cwd=ROOT,
    )
    fd, path = tempfile.mkstemp(suffix=".py")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(source)
        return _load(Path(path), "ccld_main")
    finally:
        os.unlink(path)


def pairs(parsed: dict | None) -> list[list[str | None]]:
    if not parsed:
        return []
    return [[d.get("section"), d.get("type")] for d in parsed["deficiencies"]]


def _blank_section(section: str | None) -> bool:
    return not section


def classify_pairs(filename: str, old: list, new: list) -> tuple[list[dict], list[dict]]:
    """Split missing old pairs into real losses and null-section upgrades.

    A loss is an old pair whose section was printed and the new parser does not
    return that same section and type. An upgrade is an old pair with an empty
    section when the new parser has a printed section of that type on the page.
    """
    remaining = Counter((section, deficiency_type) for section, deficiency_type in new)
    lost = []
    blanks = []
    for section, deficiency_type in old:
        key = (section, deficiency_type)
        if remaining[key]:
            remaining[key] -= 1
            continue
        if _blank_section(section):
            blanks.append(deficiency_type)
        else:
            lost.append({"file": filename, "section": section, "type": deficiency_type})
    upgraded = []
    for deficiency_type in blanks:
        filled = None
        for (section, new_type), count in list(remaining.items()):
            if count and new_type == deficiency_type and not _blank_section(section):
                filled = section
                break
        if filled is None:
            continue
        remaining[(filled, deficiency_type)] -= 1
        upgraded.append({"file": filename, "section": filled, "type": deficiency_type})
    return lost, upgraded


def html_files(directory: Path) -> tuple[list[Path], int]:
    """Regular *.html pages, plus how many sidecars and non-files were skipped."""
    kept = []
    skipped = 0
    for path in directory.rglob("*"):
        if path.name.startswith("._"):
            skipped += 1
            continue
        try:
            mode = path.lstat().st_mode
        except OSError:
            skipped += 1
            continue
        if stat.S_ISDIR(mode):
            continue
        if not stat.S_ISREG(mode):
            skipped += 1
            continue
        if path.suffix.lower() != ".html":
            continue
        kept.append(path)
    kept.sort(key=lambda path: path.relative_to(directory).as_posix())
    return kept, skipped


def read_html(path: Path) -> str:
    data = path.read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        print(f"{path.name}: not utf-8, read as cp1252", file=sys.stderr)
        return data.decode("cp1252")


def compare(directory: Path) -> dict:
    _stub_psycopg()
    old_parser = load_main_parser()
    new_parser = _load(NEW_PARSER, "ccld_head")
    meta: dict = {}
    changed = []
    lost = []
    upgraded = []
    pages, skipped = html_files(directory)
    for path in pages:
        html = read_html(path)
        filename = path.relative_to(directory).as_posix()
        old = pairs(old_parser.parse_report(html, meta, "0", ""))
        new = pairs(new_parser.parse_report(html, meta, "0", ""))
        if old != new:
            changed.append({"file": filename, "old": old, "new": new})
        page_lost, page_upgraded = classify_pairs(filename, old, new)
        lost.extend(page_lost)
        upgraded.extend(page_upgraded)
    return {
        "pages_changed": len(changed),
        "changed": changed,
        "lost": lost,
        "upgraded": upgraded,
        "skipped": skipped,
    }


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "usage: python scripts/regress_ccld_parser.py <html-dir>",
            file=sys.stderr,
        )
        return 2
    directory = Path(sys.argv[1])
    if not directory.is_dir():
        print(f"not a directory: {directory}", file=sys.stderr)
        return 2
    json.dump(compare(directory), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
