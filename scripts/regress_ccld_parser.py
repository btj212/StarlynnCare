#!/usr/bin/env python3
"""Compare origin/main's CA report parser with the working-tree parser.

Reads saved CDSS HTML from a directory. Does not open a database and does not
fetch from CDSS. Prints JSON:

    pages_changed  how many pages have a different (section, type) list
    changed        those pages, each {file, old, new}
    lost           every (section, type) main found that this parser did not

old and new are the deficiencies parse_report returned, in order, including a
narrative-derived citation when that is what the parser produced. A page that
gains a citation is changed. It is a loss only when a pair from main is absent.

Run: python scripts/regress_ccld_parser.py scripts/fixtures/ca_9099d
"""

from __future__ import annotations

import importlib.util
import json
import os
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


def lost_pairs(filename: str, old: list, new: list) -> list[dict]:
    remaining = Counter(tuple(pair) for pair in new)
    lost = []
    for section, deficiency_type in old:
        key = (section, deficiency_type)
        if remaining[key]:
            remaining[key] -= 1
            continue
        lost.append({"file": filename, "section": section, "type": deficiency_type})
    return lost


def html_files(directory: Path) -> list[Path]:
    files = [
        path for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() == ".html"
    ]
    return sorted(files, key=lambda path: path.relative_to(directory).as_posix())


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
    for path in html_files(directory):
        html = read_html(path)
        filename = path.relative_to(directory).as_posix()
        old = pairs(old_parser.parse_report(html, meta, "0", ""))
        new = pairs(new_parser.parse_report(html, meta, "0", ""))
        if old != new:
            changed.append({"file": filename, "old": old, "new": new})
        lost.extend(lost_pairs(filename, old, new))
    return {
        "pages_changed": len(changed),
        "changed": changed,
        "lost": lost,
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
