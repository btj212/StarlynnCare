"""Sunday Arizona inspect must not put the page back over a stored visit.

A hand-corrected count and status, and a summary held off the live page,
have to survive the weekly --mode inspect run. New visits still insert.
Their summary column stays empty. --mode deficiencies deletes findings,
so it does not run unless someone passes --apply.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

os.environ.setdefault("DATABASE_URL", "postgresql://fixture-only/starlynn")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import scrapers.az_adhs_inspections_ingest as az  # noqa: E402

FAC_ID = "11111111-1111-1111-1111-111111111111"
SF_ID = "001FIXTURE"
EXISTING_DATE = date(2026, 1, 15)
PAGE_COMMENT = "The posted menu was missing for one day."


def _conflict_key(params: dict[str, Any]) -> tuple[str, str, str, str, str]:
    day = params["inspection_date"]
    if hasattr(day, "isoformat"):
        day = day.isoformat()
    return (
        str(params["facility_id"]),
        str(day),
        params["inspection_type"],
        "AZ-ADHS",
        params.get("complaint_id") or "",
    )


class _Result:
    def __init__(self, rows: list[Any] | None = None, one: Any = None) -> None:
        self._rows = rows or []
        self._one = one

    def fetchall(self) -> list[Any]:
        return list(self._rows)

    def fetchone(self) -> Any:
        return self._one


class _Visits:
    """Applies the inspect INSERT the way Postgres would, and records it."""

    def __init__(self) -> None:
        self.rows: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
        self.writes: list[tuple[str, dict[str, Any] | None]] = []

    def apply(self, sql: str, params: dict[str, Any] | None) -> _Result:
        self.writes.append((sql, params))
        folded = " ".join(sql.split()).upper()
        if params is None:
            raise AssertionError("inspect insert needs parameters")
        key = _conflict_key(params)
        if "DO UPDATE" in folded or "EXCLUDED." in folded:
            if key in self.rows:
                raw = json.loads(params["raw_data"])
                self.rows[key]["total_deficiency_count"] = params["total_deficiency_count"]
                self.rows[key]["raw_data"] = raw
                self.rows[key]["status"] = raw.get("status")
                if "%(narrative_summary)s" in sql:
                    self.rows[key]["narrative_summary"] = params.get("narrative_summary")
            return _Result(one=("updated",))
        if key in self.rows:
            return _Result(one=None)
        raw = json.loads(params["raw_data"])
        narrative = params.get("narrative_summary")
        if "%(narrative_summary)s" not in sql:
            narrative = None
        self.rows[key] = {
            "total_deficiency_count": params["total_deficiency_count"],
            "narrative_summary": narrative,
            "narrative_summary_version": params.get("narrative_summary_version"),
            "raw_data": raw,
            "status": raw.get("status"),
        }
        return _Result(one=("new-id",))


class _Conn:
    def __init__(self, calls: list[tuple[str, Any]], facilities: list[tuple[Any, ...]], visits: _Visits) -> None:
        self.calls = calls
        self.facilities = facilities
        self.visits = visits

    def __enter__(self) -> _Conn:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def execute(self, sql: str, params: Any = None) -> _Result:
        self.calls.append((sql, params))
        if "FROM facilities" in sql:
            return _Result(rows=self.facilities)
        if "INSERT INTO inspections" in sql:
            return self.visits.apply(sql, params)
        raise AssertionError(f"unexpected SQL: {' '.join(sql.split())[:160]}")


def _page(day: str, status: str) -> dict[str, str]:
    return {
        "Id": f"sf-{day}",
        "inspectionStartDate": day,
        "inspectionType": "Compliance (Annual)",
        "inspectionName": "Annual visit",
        "initialComments": PAGE_COMMENT,
        "inspectionStatus": status,
    }


def _run_inspect(monkeypatch: Any, visits: _Visits, records: list[dict[str, str]]) -> list[tuple[str, Any]]:
    calls: list[tuple[str, Any]] = []
    facilities = [(FAC_ID, "Example Home", SF_ID)]

    def connect(_url: str, autocommit: bool = False) -> _Conn:
        return _Conn(calls, facilities, visits)

    monkeypatch.setattr(az.psycopg, "connect", connect)
    monkeypatch.setattr(az, "_aura_post", lambda *_a, **_k: records)
    monkeypatch.setattr(az.time, "sleep", lambda *_a, **_k: None)
    az.inspect_mode(dry_run=False)
    return calls


def test_existing_visit_keeps_count_and_status(monkeypatch: Any, capsys: Any) -> None:
    """A page that says 1 and SOD must not replace a stored 5 and Complete."""
    visits = _Visits()
    existing = {
        "total_deficiency_count": 5,
        "narrative_summary": "Hand-corrected summary stays on the row.",
        "narrative_summary_version": "held-1",
        "raw_data": {"status": "Complete", "sf_inspection_id": "sf-2026-01-15"},
        "status": "Complete",
    }
    key = (FAC_ID, EXISTING_DATE.isoformat(), "routine", "AZ-ADHS", "")
    visits.rows[key] = existing
    before = json.dumps(existing, sort_keys=True)

    calls = _run_inspect(monkeypatch, visits, [_page("2026-01-15", "SOD")])

    assert json.dumps(existing, sort_keys=True) == before
    assert existing["total_deficiency_count"] == 5
    assert existing["status"] == "Complete"
    assert existing["narrative_summary_version"] == "held-1"
    inserts = [params for sql, params in calls if "INSERT INTO inspections" in sql]
    assert len(inserts) == 1
    assert inserts[0]["total_deficiency_count"] == 1
    assert json.loads(inserts[0]["raw_data"])["status"] == "SOD"
    insert_sql = next(sql for sql, _params in calls if "INSERT INTO inspections" in sql)
    assert "DO NOTHING" in insert_sql
    assert "EXCLUDED." not in insert_sql
    out = capsys.readouterr().out
    assert "Skipped existing inspections: 1" in out


def test_new_visit_inserts_with_null_summary(monkeypatch: Any) -> None:
    """A visit that is not stored yet is inserted, and the summary column is empty."""
    visits = _Visits()
    calls = _run_inspect(monkeypatch, visits, [_page("2026-03-02", "SOD")])
    insert_sql = next(sql for sql, _params in calls if "INSERT INTO inspections" in sql)
    assert "DO NOTHING" in insert_sql
    assert "%(narrative_summary)s" not in insert_sql
    assert "NULL" in insert_sql
    assert "narrative_summary_version" not in insert_sql
    stored = next(iter(visits.rows.values()))
    assert stored["narrative_summary"] is None
    assert stored["narrative_summary_version"] is None
    assert stored["total_deficiency_count"] == 1
    assert stored["status"] == "SOD"
    params = next(params for sql, params in calls if "INSERT INTO inspections" in sql)
    blob = insert_sql + str(params)
    assert PAGE_COMMENT not in blob


def test_skipped_existing_count_is_logged(monkeypatch: Any, capsys: Any) -> None:
    """The operator can see how many stored visits the page did not touch."""
    visits = _Visits()
    key = (FAC_ID, EXISTING_DATE.isoformat(), "routine", "AZ-ADHS", "")
    visits.rows[key] = {"total_deficiency_count": 5, "status": "Complete", "raw_data": {"status": "Complete"}}
    _run_inspect(
        monkeypatch,
        visits,
        [_page("2026-01-15", "SOD"), _page("2026-03-02", "SOD")],
    )
    out = capsys.readouterr().out
    assert "Skipped existing inspections: 1" in out
    assert "skipped_existing=1" in out


def test_deficiencies_without_apply_makes_no_writes(monkeypatch: Any, capsys: Any) -> None:
    """The delete-and-rewrite mode is not a weekly step and must not run by default."""

    def fail_connect(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("deficiencies without --apply must not open a connection")

    monkeypatch.setattr(az.psycopg, "connect", fail_connect)
    az.main(["--mode", "deficiencies", "--limit", "3", "--offset", "1"])
    out = capsys.readouterr().out
    assert "--apply" in out
    assert "No writes." in out
    assert "delete deficiency rows" in out


def test_deficiencies_apply_reaches_the_old_read(monkeypatch: Any, capsys: Any) -> None:
    """--apply still enters the existing select. An empty fake database writes nothing."""
    calls: list[tuple[str, Any]] = []

    class Conn:
        def __enter__(self) -> Conn:
            return self

        def __exit__(self, *_exc: object) -> bool:
            return False

        def execute(self, sql: str, params: Any = None) -> _Result:
            calls.append((sql, params))
            return _Result(rows=[])

    monkeypatch.setattr(az.psycopg, "connect", lambda *_a, **_k: Conn())
    az.main(["--mode", "deficiencies", "--apply", "--limit", "2"])
    assert len(calls) == 1
    sql, params = calls[0]
    folded = sql.upper()
    assert "FROM INSPECTIONS" in folded
    assert "DEFICIENCIES" in folded
    assert "INSERT" not in folded
    assert "UPDATE" not in folded
    assert "DELETE" not in folded
    assert params == (0,)
    assert "Nothing to do." in capsys.readouterr().out
    worker = Path(az.__file__).read_text()
    assert "DELETE FROM deficiencies" in worker
    assert "UPDATE inspections SET total_deficiency_count" in worker


def test_no_scheduled_caller_passes_deficiencies_mode() -> None:
    """The Sunday job calls inspect. Nothing in workflows or scripts passes deficiencies."""
    weekly = (ROOT / "scripts" / "weekly_inspection_ingest.py").read_text()
    az_call = weekly.split("az_adhs_inspections_ingest.py", 1)[1].split("label=", 1)[0]
    assert '--mode", "inspect"' in az_call
    assert "deficiencies" not in az_call
    for path in (ROOT / ".github" / "workflows").glob("*.yml"):
        text = path.read_text()
        assert "--mode deficiencies" not in text
        assert 'mode", "deficiencies"' not in text
