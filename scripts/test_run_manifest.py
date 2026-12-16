"""Why these tests exist.

The Sunday job must keep the same successful step order, and it must stop a
state's publish refresh when a required loader fails or the inspection table
shrinks. Optional work (photos, geo, directory signals) must not hide that
failure and must not fail the state by itself. Manifests must not store
connection strings. Fingerprint SQL is read-only. A smoke run that is mostly
HTTP 429 is a failed run, not a green one.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "scrapers"))

import weekly_inspection_ingest as weekly  # noqa: E402
from _run_manifest import (  # noqa: E402
    RunManifest,
    drop_exceeds,
    fingerprint_dropped,
    fingerprint_sql,
    redact_argv,
)
from state_watch_ledger import STALE_RUNNING_SQL, StateCounts, select_stale_running  # noqa: E402

# The order a successful Sunday run used before the guard was added.
# Recompute stays after the state's loaders. TX has no subprocess when
# there is no TULIP file. WA summaries stay off unless WA_RUN_SUMMARIES=1.
SUCCESS_SEQUENCE = [
    ("ca_status_refresh.py", ("--apply",)),
    ("ca_client_served_refresh.py", ("--apply", "--limit", "400")),
    ("ccld_citations_ingest.py", ("--publishable",)),
    ("or_csv_export.py", ("--providers",)),
    ("or_inspections_ingest.py", None),  # --input path filled in the test
    # The endorsement roster updates mce_endorsed before the recompute reads it.
    ("or_mce_sync.py", None),  # --input path filled in the test
    # Citation text loads before the recompute so new visits can qualify.
    ("or_inspection_narratives.py", ("--missing-text-only", "--write", "--limit", "400")),
    ("recompute_publishable.py", ("--state", "OR")),
    ("wa_geo_directory_ingest.py", ()),
    ("recompute_physical_city.py", ("--state", "WA", "--apply", "--created-since-days", "14")),
    ("cms_nh_directory_ingest.py", ("--state", "WA")),
    ("cms_nh_deficiencies_ingest.py", ("--state", "WA")),
    ("wa_signal_sdcp.py", ()),
    ("wa_afh_directory_ingest.py", ("--skip-geo",)),
    ("wa_afh_inspections_scrape.py", ("--workers", "4", "--delay", "0.4")),
    ("wa_bh_inspections_scrape.py", ()),
    ("wa_esf_ingest.py", ("--skip-geo",)),
    ("wa_pdf_download.py", ()),
    ("compliance_flags_run.py", ("--state", "WA", "--approved-only")),
    ("wa_pdf_parse.py", ()),
    ("wa_pdf_backfill.py", ()),
    ("recompute_publishable.py", ("--state", "WA")),
    ("mn_mdh_inspections_scrape.py", ()),
    ("mn_mdh_to_bundle.py", None),
    ("mn_inspections_ingest.py", None),
    ("recompute_publishable.py", ("--state", "MN")),
    ("ut_ccl_inspections_scraper.py", ()),
    ("recompute_publishable.py", ("--state", "UT")),
    ("il_llcs_documents.py", ()),
    ("il_pdf_download.py", ()),
    ("il_pdf_parse.py", ()),
    ("il_pdf_backfill.py", ()),
    ("recompute_publishable.py", ("--state", "IL")),
    ("pa_dhs_inspections_scraper.py", ()),
    ("pa_pdf_download.py", ()),
    ("pa_pdf_parse.py", ()),
    ("pa_pdf_backfill.py", ()),
    ("recompute_publishable.py", ("--state", "PA")),
    ("az_adhs_inspections_ingest.py", ("--mode", "inspect")),
    ("recompute_publishable.py", ("--state", "AZ")),
    ("mo_dhss_directory_ingest.py", ()),
    ("recompute_publishable.py", ("--state", "MO")),
]


def _fp(inspections: int, deficiencies: int) -> dict[str, object]:
    return {
        "facilities": 1,
        "publishable_facilities": 1,
        "inspections": inspections,
        "deficiencies": deficiencies,
        "null_summaries": 0,
        "keyed_inspections": 0,
        "unkeyed_inspections": inspections,
        "inspection_hash": "fixture",
    }


class _Cursor:
    def __init__(self, rows: list[dict[str, object]] | None = None) -> None:
        self.sql: list[str] = []
        self.rows = rows or []
        self.rowcount = 0

    def __enter__(self) -> _Cursor:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def execute(self, sql: str, params: object = None) -> None:
        self.sql.append(sql)

    def fetchone(self) -> dict[str, object]:
        return {"inspection_count": 1, "max_date": None}

    def fetchall(self) -> list[dict[str, object]]:
        return self.rows


class _Conn:
    def __init__(self, rows: list[dict[str, object]] | None = None) -> None:
        self.cur = _Cursor(rows)
        self.commits = 0
        self.rollbacks = 0

    def __enter__(self) -> _Conn:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False

    def cursor(self, row_factory: object = None) -> _Cursor:
        return self.cur

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


def _install_weekly_fakes(monkeypatch: pytest.MonkeyPatch, fingerprints: list[dict[str, object]], calls: list[tuple[str, tuple[str, ...]]], run_result) -> dict[str, list[object]]:
    seen: dict[str, list[object]] = {"fail": [], "complete": [], "begin": []}

    def fake_run(cmd: list[str], *, label: str, allow_fail: bool = False) -> int:
        script = Path(cmd[2]).name
        args = tuple(cmd[3:])
        calls.append((script, args))
        rc = run_result(script, args)
        weekly._SOURCE_RESULTS.append((label, rc))
        return rc

    monkeypatch.setattr(weekly, "_run", fake_run)
    monkeypatch.setattr(weekly, "get_conn", lambda: _Conn())
    monkeypatch.setattr(weekly, "require_tables", lambda conn: None)
    monkeypatch.setattr(weekly, "capture_facility_state", lambda conn, state: {})
    monkeypatch.setattr(weekly, "state_counts", lambda conn, state: StateCounts(1, 10, 10))
    monkeypatch.setattr(weekly, "begin_scan", lambda *a, **k: seen["begin"].append(a) or "scan-id")
    monkeypatch.setattr(weekly, "record_source", lambda *a, **k: None)
    monkeypatch.setattr(weekly, "complete_scan", lambda *a, **k: seen["complete"].append(k) or 0)
    monkeypatch.setattr(weekly, "fail_scan", lambda *a, **k: seen["fail"].append(a))
    monkeypatch.setattr(weekly, "_baseline", lambda cur, state: {"inspection_count": 1, "max_date": None})
    monkeypatch.setattr(
        weekly,
        "_after_delta",
        lambda cur, state, before: {
            "new_inspections": 0,
            "max_date": None,
            "changed": False,
            "inspection_count": 1,
        },
    )
    remaining = list(fingerprints)

    def read_fp(conn: object, state: str) -> dict[str, object]:
        if not remaining:
            raise AssertionError(f"fingerprint read past the fixture for {state}")
        return remaining.pop(0)

    monkeypatch.setattr(weekly, "read_state_fingerprint", read_fp)
    monkeypatch.setattr(weekly, "MANIFEST_DIR", REPO / "logs" / "run_manifests")
    monkeypatch.setattr(weekly, "STEP_REPORTS", {})
    for key in (
        "WA_SAMPLE",
        "WA_RUN_SUMMARIES",
        "WA_SKIP_PHYSICAL_CITY",
        "CA_STATUS_APPLY",
        "CA_CLIENT_SERVED_REFRESH",
        "CA_RECOMPUTE_PUBLISHABLE",
    ):
        monkeypatch.delenv(key, raising=False)
    return seen


def _prepare_or_mn_files() -> None:
    today = date.today().isoformat()
    or_dir = REPO / ".firecrawl" / "or-scrape"
    mn_dir = REPO / ".firecrawl" / "mn-scrape"
    or_dir.mkdir(parents=True, exist_ok=True)
    mn_dir.mkdir(parents=True, exist_ok=True)
    (or_dir / f"inspections-{today}.csv").write_text("Date\n")
    (mn_dir / f"mn-findings-{today}.json").write_text("[]")
    (mn_dir / "mn-alrc-facilities-fixture.json").write_text("[]")
    (mn_dir / f"bundle-{today}.json").write_text("[]")


def test_manifest_redacts_connection_strings_and_keeps_state() -> None:
    redacted = redact_argv(["--database-url", "postgres://x", "--state", "WA"])
    assert redacted == ["--database-url", "***", "--state", "WA"]
    kept = redact_argv(["--state", "WA"])
    assert kept == ["--state", "WA"]


def test_manifest_summary_is_ten_lines(tmp_path: Path) -> None:
    manifest = RunManifest("WA", "weekly", ["--state", "WA"], git_sha="fixture")
    manifest.finish("ok")
    path = manifest.write(tmp_path / "WA_run.json")
    lines = manifest.summary_lines(path)
    assert len(lines) == 10
    assert path.is_file()


def test_fingerprint_sql_is_read_only_and_binds_the_state() -> None:
    sql = fingerprint_sql("WA")
    upper = sql.upper()
    for word in ("INSERT", "UPDATE", "DELETE", "ALTER"):
        assert word not in upper
    assert "%s" in sql
    assert "narrative_summary_version" not in sql
    assert "source_event_id IS NOT NULL" in sql
    assert "source_event_id IS NULL" in sql
    with pytest.raises(ValueError):
        fingerprint_sql("WA; DROP")


def test_row_drop_threshold_uses_the_smaller_of_half_a_percent_and_fifty() -> None:
    # 100 rows is more than min(10_000 * 0.005, 50) = 50, so the guard fails.
    assert drop_exceeds(10_000, 9_900) is True
    # 10 rows is under that same limit of 50, so the guard allows the run.
    assert drop_exceeds(10_000, 9_990) is False
    assert fingerprint_dropped(_fp(10_000, 10_000), _fp(9_900, 10_000)) is True
    assert fingerprint_dropped(_fp(10_000, 10_000), _fp(9_990, 10_000)) is False


def test_successful_run_keeps_the_previous_step_order(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _prepare_or_mn_files()
    calls: list[tuple[str, tuple[str, ...]]] = []
    fingerprints = [_fp(10, 10) for _ in range(20)]
    _install_weekly_fakes(monkeypatch, fingerprints, calls, lambda script, args: 0)
    assert weekly.main(["--skip-validate"]) == 0
    today = date.today().isoformat()
    expected: list[tuple[str, tuple[str, ...]]] = []
    for script, args in SUCCESS_SEQUENCE:
        if script == "or_inspections_ingest.py":
            expected.append((script, ("--input", str(REPO / ".firecrawl" / "or-scrape" / f"inspections-{today}.csv"))))
        elif script == "or_mce_sync.py":
            expected.append((script, ("--input", str(REPO / ".firecrawl" / "or-scrape" / f"providers-{today}.csv"))))
        elif script == "mn_mdh_to_bundle.py":
            expected.append(
                (
                    script,
                    (
                        "--findings",
                        str(REPO / ".firecrawl" / "mn-scrape" / f"mn-findings-{today}.json"),
                        "--alrc-facilities",
                        str(REPO / ".firecrawl" / "mn-scrape" / "mn-alrc-facilities-fixture.json"),
                        "--output",
                        str(REPO / ".firecrawl" / "mn-scrape" / f"bundle-{today}.json"),
                    ),
                )
            )
        elif script == "mn_inspections_ingest.py":
            expected.append((script, ("--import-json", str(REPO / ".firecrawl" / "mn-scrape" / f"bundle-{today}.json"))))
        else:
            assert args is not None
            expected.append((script, args))
    assert calls == expected
    assert "recompute_publishable.py" in {script for script, _args in calls}


def test_required_failure_skips_recompute_and_closes_the_ledger_failed(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[tuple[str, tuple[str, ...]]] = []
    seen = _install_weekly_fakes(
        monkeypatch,
        [_fp(10, 10), _fp(10, 10)],
        calls,
        lambda script, args: 1 if script == "ut_ccl_inspections_scraper.py" else 0,
    )
    assert weekly.main(["--state", "UT", "--skip-validate"]) == 1
    assert all(script != "recompute_publishable.py" for script, _args in calls)
    assert seen["fail"], "the scan must be closed as failed"
    assert "required step failed" in seen["fail"][-1][2]
    assert not seen["complete"]
    assert "recompute skipped: required step failed" in capsys.readouterr().out


def test_optional_failure_still_recomputes_and_marks_partial(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, tuple[str, ...]]] = []
    seen = _install_weekly_fakes(
        monkeypatch,
        [_fp(10, 10), _fp(10, 10)],
        calls,
        lambda script, args: 1 if script == "il_llcs_documents.py" else 0,
    )
    assert weekly.main(["--state", "IL", "--skip-validate"]) == 1
    assert ("recompute_publishable.py", ("--state", "IL")) in calls
    assert seen["complete"][-1]["status"] == "partial"
    assert seen["complete"][-1]["source_failures"]
    assert not seen["fail"]


def test_row_drop_of_one_hundred_fails_and_ten_does_not(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[tuple[str, tuple[str, ...]]] = []
    seen = _install_weekly_fakes(
        monkeypatch,
        [_fp(10_000, 10_000), _fp(9_900, 10_000)],
        calls,
        lambda script, args: 0,
    )
    assert weekly.main(["--state", "UT", "--skip-validate"]) == 1
    assert all(script != "recompute_publishable.py" for script, _args in calls)
    assert "row_drop" in seen["fail"][-1][2]
    assert "recompute skipped: row_drop" in capsys.readouterr().out

    calls.clear()
    seen["fail"].clear()
    seen["complete"].clear()
    _install_weekly_fakes(
        monkeypatch,
        [_fp(10_000, 10_000), _fp(9_990, 10_000)],
        calls,
        lambda script, args: 0,
    )
    assert weekly.main(["--state", "UT", "--skip-validate"]) == 0
    assert ("recompute_publishable.py", ("--state", "UT")) in calls


def test_exception_inside_a_state_still_closes_the_ledger(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, tuple[str, ...]]] = []
    seen = _install_weekly_fakes(monkeypatch, [_fp(10, 10)], calls, lambda script, args: 0)

    def boom(conn: object) -> bool:
        raise RuntimeError("loader crashed")

    monkeypatch.setitem(weekly.STATE_RUNNERS, "UT", boom)
    assert weekly.main(["--state", "UT", "--skip-validate"]) == 1
    assert seen["fail"]
    assert "loader crashed" in seen["fail"][-1][2]


def test_dry_run_prints_every_state_and_runs_nothing(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def refuse(*_a: object, **_k: object) -> None:
        raise AssertionError("dry-run must not connect or run a step")

    monkeypatch.setattr(weekly, "get_conn", refuse)
    monkeypatch.setattr(weekly, "_run", refuse)
    assert weekly.main(["--dry-run"]) == 0
    out = capsys.readouterr().out
    for state in weekly.COVERED_STATES:
        assert f"STATE {state}" in out


def test_close_stale_dry_run_selects_and_does_not_write(capsys: pytest.CaptureFixture[str]) -> None:
    upper = STALE_RUNNING_SQL.upper()
    for word in ("INSERT", "UPDATE", "DELETE", "ALTER"):
        assert word not in upper
    assert "12 hours" in STALE_RUNNING_SQL
    conn = _Conn(rows=[{"id": "scan-1", "state_code": "AZ", "started_at": "2026-12-01", "status": "running"}])
    rows = select_stale_running(conn)
    assert rows[0]["state_code"] == "AZ"
    assert "stale running rows: 1" in capsys.readouterr().out
    assert conn.commits == 0


def test_wa_afh_flag_does_not_alter_the_table_and_skips_rows_already_set() -> None:
    import wa_afh_directory_ingest as afh

    conn = _Conn()
    count = afh.tag_afh_residential_flag(conn, dry_run=False)
    joined = "\n".join(conn.cur.sql)
    assert "ALTER" not in joined.upper()
    assert "IS DISTINCT FROM" in joined
    assert "lock_timeout" in joined
    assert count == 0 or conn.commits == 1


def test_wa_pdf_skips_are_not_errors() -> None:
    import wa_pdf_backfill as backfill

    seen: list[str] = []

    def process(row: dict[str, object]) -> bool:
        seen.append(str(row["doc_type"]))
        return False

    counts = backfill.run_backfill_counts(
        [
            {"doc_type": "enforcement_letter"},
            {"doc_type": "fire_inspection"},
            {"doc_type": "inspection"},
            {"doc_type": "investigation"},
        ],
        process,
    )
    assert seen == ["inspection", "investigation"]
    assert counts == {"done": 0, "skipped": 2, "errors": 2}


def test_two_step_run_records_measured_counts_and_leaves_the_rest_null(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A step that did not measure a counter must not store 0 for it."""
    calls: list[tuple[str, tuple[str, ...]]] = []
    _install_weekly_fakes(monkeypatch, [_fp(10, 10), _fp(10, 10)], calls, lambda script, args: 0)
    monkeypatch.setattr(weekly, "MANIFEST_DIR", tmp_path)
    monkeypatch.setattr(
        weekly,
        "STEP_REPORTS",
        {
            "UT CCL inspections": {"read": 4, "inserted": 2, "skipped": 1, "updated": None},
            "UT recompute publishable": {"read": 3, "inserted": 1, "updated": None},
        },
    )
    assert weekly.main(["--state", "UT", "--skip-validate"]) == 0
    written = list(tmp_path.glob("UT_*.json"))
    assert len(written) == 1
    payload = json.loads(written[0].read_text())
    steps = payload["steps"]
    assert [step["label"] for step in steps] == ["UT CCL inspections", "UT recompute publishable"]
    assert steps[0]["counters"]["read"] == 4
    assert steps[0]["counters"]["inserted"] == 2
    assert steps[0]["counters"]["skipped"] == 1
    assert steps[0]["counters"]["updated"] is None
    assert steps[1]["counters"]["read"] == 3
    assert steps[1]["counters"]["inserted"] == 1
    assert steps[1]["counters"]["skipped"] is None
    assert steps[1]["sources"]
    assert "ut_ccl_inspections_scraper.py" in steps[0]["sources"][0]["url_or_file"]
    assert payload["counters"]["read"] == 7
    assert payload["counters"]["held"] is None


def test_sdcp_failure_is_optional_and_still_runs_later_washington_steps(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A zero-row SDCP signal must not skip discovery, PDFs, or recompute."""
    calls: list[tuple[str, tuple[str, ...]]] = []
    seen = _install_weekly_fakes(
        monkeypatch,
        [_fp(10, 10), _fp(10, 10)],
        calls,
        lambda script, args: 1 if script == "wa_signal_sdcp.py" else 0,
    )
    monkeypatch.setattr(weekly, "MANIFEST_DIR", tmp_path)
    assert weekly.main(["--state", "WA", "--skip-validate"]) == 1
    names = [script for script, _args in calls]
    assert names.index("wa_signal_sdcp.py") < names.index("wa_afh_inspections_scrape.py")
    assert names.index("wa_signal_sdcp.py") < names.index("wa_pdf_download.py")
    assert names.index("wa_signal_sdcp.py") < names.index("wa_pdf_parse.py")
    assert names.index("wa_signal_sdcp.py") < names.index("wa_pdf_backfill.py")
    assert ("recompute_publishable.py", ("--state", "WA")) in calls
    assert seen["complete"][-1]["status"] == "partial"
    assert any("WA SDCP signal" in item for item in seen["complete"][-1]["source_failures"])
    assert not seen["fail"]
    payload = json.loads(next(tmp_path.glob("WA_*.json")).read_text())
    sdcp = next(step for step in payload["steps"] if step["label"] == "WA SDCP signal")
    assert sdcp["exit_code"] == 1
    assert sdcp["counters"]["errors"] == 1
    assert sdcp["counters"]["read"] is None
    assert payload["status"] == "partial"


def test_missouri_directory_failure_skips_recompute(monkeypatch: pytest.MonkeyPatch) -> None:
    """The directory ingest is Missouri's loader. A failure must not refresh publish flags."""
    calls: list[tuple[str, tuple[str, ...]]] = []
    seen = _install_weekly_fakes(
        monkeypatch,
        [_fp(10, 10), _fp(10, 10)],
        calls,
        lambda script, args: 1 if script == "mo_dhss_directory_ingest.py" else 0,
    )
    assert weekly.main(["--state", "MO", "--skip-validate"]) == 1
    assert all(script != "recompute_publishable.py" for script, _args in calls)
    assert "required step failed" in seen["fail"][-1][2]


def test_smoke_retries_429_once_and_any_failed_check_exits(monkeypatch: pytest.MonkeyPatch) -> None:
    import validate.smoke_test as smoke
    from validate import _lib

    calls = {"n": 0}

    def fake_fetch(url: str) -> tuple[int, str]:
        calls["n"] += 1
        if calls["n"] == 1:
            return 429, ""
        return 200, "<html>ok</html>"

    monkeypatch.setattr(smoke, "fetch_page", fake_fetch)
    monkeypatch.setattr(smoke.time, "sleep", lambda seconds: None)
    status, body = smoke.fetch_smoke_page("https://example.test/page")
    assert status == 200
    assert calls["n"] == 2
    assert body == "<html>ok</html>"

    still_limited = {"n": 0}

    def always_429(url: str) -> tuple[int, str]:
        still_limited["n"] += 1
        return 429, ""

    monkeypatch.setattr(smoke, "fetch_page", always_429)
    status, _body = smoke.fetch_smoke_page("https://example.test/again")
    assert status == 429
    assert still_limited["n"] == 2

    _lib._passes[:] = ["one page ok"]
    _lib._failures[:] = ["rate limited"]
    try:
        with pytest.raises(SystemExit) as exc:
            smoke.run_all_checks("Layer 3 (smoke tests)")
        assert exc.value.code == 1
    finally:
        _lib._passes.clear()
        _lib._failures.clear()


def test_sdcp_zero_rows_exits_nonzero(monkeypatch: pytest.MonkeyPatch) -> None:
    os.environ.setdefault("DATABASE_URL", "postgresql://fixture-only/starlynn")
    import wa_signal_sdcp as sdcp

    monkeypatch.setattr(sdcp, "load_env", lambda: None)
    monkeypatch.setattr(sdcp, "get_conn", lambda: type("C", (), {"close": lambda self: None})())
    monkeypatch.setattr(sdcp, "scrape_sdcp_page", lambda: [])
    with pytest.raises(SystemExit) as exc:
        sdcp.main([])
    assert exc.value.code == 1
