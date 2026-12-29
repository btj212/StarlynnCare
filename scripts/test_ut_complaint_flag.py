"""The Utah loader worked out which visits began with a complaint and never stored it.

Run: python3 scripts/test_ut_complaint_flag.py
"""

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scrapers")]

try:
    import psycopg  # noqa: F401
except ModuleNotFoundError:
    stub = types.ModuleType("psycopg")
    stub.Connection = object
    stub.rows = types.SimpleNamespace(dict_row=None)
    sys.modules["psycopg"] = stub
    sys.modules["psycopg.rows"] = types.ModuleType("psycopg.rows")

import ut_ccl_inspections_scraper as ut  # noqa: E402


class Cursor:
    """Records statements. `known` rows conflict on insert and are found by the lookup."""

    def __init__(self, known: bool):
        self.known, self.calls, self.row = known, [], None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, sql, params=()):
        flat = " ".join(sql.split())
        self.calls.append((flat, params))
        self.row = None
        if flat.startswith("INSERT INTO inspections") and not self.known:
            self.row = ("new",)
        if flat.startswith("SELECT id FROM inspections"):
            self.row = ("old",)

    def fetchone(self):
        return self.row


def run(types_str: str, known: bool) -> Cursor:
    cursor = Cursor(known)
    conn = types.SimpleNamespace(cursor=lambda: cursor)
    detail = {"inspections": [{"inspectionDate": "2026-12-02", "inspectionTypes": types_str, "findings": []}]}
    ut.store_detail(conn, "home", 1, detail, dry_run=False)
    return cursor


def inserted_flag(cursor: Cursor) -> bool:
    sql, params = next(c for c in cursor.calls if c[0].startswith("INSERT INTO inspections"))
    columns = [c.strip() for c in sql.split("(", 1)[1].split(")", 1)[0].split(",")]
    return params[columns.index("is_complaint")]


def marked(cursor: Cursor) -> list:
    return [p for s, p in cursor.calls if "SET is_complaint = true" in s]


def test_new_visit_is_stored_with_its_flag() -> None:
    assert inserted_flag(run("Complaint, Investigation Inspection", known=False)) is True
    assert inserted_flag(run("Unannounced, Annual Inspection", known=False)) is False


def test_visit_loaded_before_the_fix_is_marked_and_nothing_is_unmarked() -> None:
    assert marked(run("Complaint, Investigation Inspection", known=True)) == [("old",)]
    assert marked(run("Unannounced, Annual Inspection", known=True)) == []


if __name__ == "__main__":
    test_new_visit_is_stored_with_its_flag()
    test_visit_loaded_before_the_fix_is_marked_and_nothing_is_unmarked()
    print("utah complaint flag: ok")
