"""Tests for or_inspection_narratives.py --missing-text-only.

Oregon citations stay hidden on the site until their text is loaded. This mode
must select exactly the visits that have a citation count and no citation text,
put published homes first, and never write without an explicit --write.
"""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers import or_inspection_narratives as narratives  # noqa: E402


class _Cursor:
    def __init__(self, log: list[tuple[str, list]]) -> None:
        self.log = log

    def __enter__(self) -> "_Cursor":
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def execute(self, sql: str, params: list | tuple | None = None) -> None:
        self.log.append((sql, list(params or [])))

    def fetchall(self) -> list:
        return []


class _Conn:
    def __init__(self) -> None:
        self.log: list[tuple[str, list]] = []

    def cursor(self) -> _Cursor:
        return _Cursor(self.log)


class MissingTextOnlyTests(unittest.TestCase):
    def test_sql_selects_counted_visits_without_text_in_the_window(self) -> None:
        sql = narratives.MISSING_TEXT_SQL
        self.assertIn("COALESCE(i.total_deficiency_count, 0) > 0", sql)
        self.assertIn("NOT EXISTS", sql)
        self.assertIn("NULLIF(BTRIM(d.description), '') IS NOT NULL", sql)
        # V-code citations keep their text in the narrative; a visit with one
        # of those already has text and must not be read again every week.
        self.assertIn("NULLIF(BTRIM(d.inspector_narrative), '') IS NOT NULL", sql)
        self.assertIn("INTERVAL '36 months'", sql)
        self.assertIn("i.complaint_id IS NOT NULL", sql)

    def test_selection_orders_published_homes_first_and_applies_limit(self) -> None:
        conn = _Conn()
        args = narratives.parse_args(["--missing-text-only", "--dry-run", "--limit", "40"])
        narratives._select_inspections(conn, args)
        sql, params = conn.log[0]
        self.assertTrue(sql.startswith(narratives.MISSING_TEXT_SQL))
        self.assertIn("ORDER BY f.publishable DESC, i.inspection_date DESC", sql)
        self.assertTrue(sql.rstrip().endswith("LIMIT %s"))
        self.assertEqual(params, [40])

    def test_mode_without_dry_run_or_write_exits_before_any_database_use(self) -> None:
        with patch.object(narratives, "get_conn", side_effect=AssertionError("db")):
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    narratives.main(["--missing-text-only"])
        self.assertEqual(ctx.exception.code, 2)

    def test_mode_cannot_combine_with_another_selection(self) -> None:
        with patch.object(narratives, "get_conn", side_effect=AssertionError("db")):
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    narratives.main(["--missing-text-only", "--capped-only", "--dry-run"])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
