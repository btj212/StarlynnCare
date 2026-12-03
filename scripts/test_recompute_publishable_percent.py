#!/usr/bin/env python3
"""Publishable recompute: LIKE percents, and --all-states.

A bare percent in SQL that psycopg runs with parameters is a placeholder.
'RCFE%' used to crash the dry-run and the real update before any row was
rewritten. %% is the literal percent, so the rule text stays the same.

--all-states walks every state this script supports except Texas, on the
same per-state path. A no-flag run stays California. No database connection.
"""

from __future__ import annotations

import io
import sys
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers.recompute_publishable import (  # noqa: E402
    DEFAULT_STATE_CODE,
    StateSummary,
    accumulate_state_runs,
    build_parser,
    conflicting_state_flags,
    main,
    new_home_rule_sql,
    states_to_run,
    supported_state_codes,
)
import scrapers.recompute_publishable as recompute  # noqa: E402

ORIGINAL_RULE_SQL = (
    ROOT / "scripts" / "test_recompute_publishable_rule_f3a3b8ae.sql"
).read_text()


def mogrify(query: str, params: tuple[object, ...]) -> str:
    """psycopg.ClientCursor.mogrify with no database connection.

    libpq refuses to quote a literal on a closed connection, so the string
    dumper uses Escaping.escape_string. Placeholder checks and %% collapsing
    are ClientCursor.mogrify itself. PGconn() is constructed and never
    connected.
    """
    import psycopg
    from psycopg import pq
    from psycopg.adapt import AdaptersMap, Dumper
    from psycopg.postgres import adapters as global_adapters
    from psycopg.rows import tuple_row

    class TextDumper(Dumper):
        def dump(self, obj: object) -> bytes | None:
            if obj is None:
                return None
            return str(obj).encode()

        def quote(self, obj: object) -> bytes:
            value = self.dump(obj)
            assert value is not None
            return b"'" + pq.Escaping().escape_string(value) + b"'"

    class Conn:
        def __init__(self) -> None:
            self.pgconn = pq.PGconn()
            self.adapters = AdaptersMap(global_adapters)
            self.adapters.register_dumper(str, TextDumper)
            self.row_factory = tuple_row

    cursor = psycopg.ClientCursor(Conn())
    return cursor.mogrify(query, params)


def test_like_patterns_survive_parameter_formatting() -> None:
    """The crash was ProgrammingError on '%' . The rendered rule keeps one %."""
    fragment = new_home_rule_sql()
    rendered = mogrify(
        "UPDATE facilities SET publishable = publishable WHERE state_code = %s " + fragment,
        ("CA",),
    )
    assert "LIKE 'RCFE%'" in rendered
    assert "LIKE 'ASSISTED LIVING%'" in rendered
    assert "RCFE%%" not in rendered
    assert "ASSISTED LIVING%%" not in rendered
    assert "state_code = 'CA'" in rendered

    bare = fragment.replace("%%", "%")
    try:
        mogrify(
            "UPDATE facilities SET publishable = publishable WHERE state_code = %s " + bare,
            ("CA",),
        )
    except Exception as exc:
        assert type(exc).__name__ == "ProgrammingError"
        assert "placeholder" in str(exc)
    else:
        raise AssertionError("a bare percent must not survive parameter formatting")


def test_rule_sql_matches_f3a3b8ae_except_percent_escaping() -> None:
    """Doubling the wildcard is the only change from that commit's rule SQL."""
    normalized = new_home_rule_sql().replace("%%", "%")
    assert normalized == ORIGINAL_RULE_SQL
    assert normalized.count("%") == 2
    assert "ILIKE 'RCFE%'" in normalized
    assert "ILIKE 'ASSISTED LIVING%'" in normalized


def test_argument_parsing_keeps_the_california_default() -> None:
    """--all-states is every supported state except TX. The default stays CA."""
    parser = build_parser()

    default = parser.parse_args([])
    assert default.state == DEFAULT_STATE_CODE == "CA"
    assert default.all_states is False
    assert default.dry_run is False
    assert states_to_run(default) == ("CA",)
    assert conflicting_state_flags([], False) is False

    one = parser.parse_args(["--state", "XX"])
    assert one.state == "XX"
    assert one.all_states is False
    assert states_to_run(one) == ("XX",)

    supported = supported_state_codes()
    assert supported == tuple(dict.fromkeys(supported))
    assert "TX" in supported
    assert "CA" in supported

    every = parser.parse_args(["--all-states", "--dry-run"])
    assert every.dry_run is True
    selected = states_to_run(every)
    assert selected == tuple(code for code in supported if code != "TX")
    assert "TX" not in selected
    assert selected == states_to_run(parser.parse_args(["--all-states"]))
    assert conflicting_state_flags(["--all-states", "--state", "WA"], True) is True
    assert conflicting_state_flags(["--all-states", "--dry-run"], True) is False


class _Conn:
    def __init__(self) -> None:
        self.rollbacks = 0

    def __enter__(self) -> _Conn:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False

    def rollback(self) -> None:
        self.rollbacks += 1


@contextmanager
def _no_database(run: Any) -> Iterator[_Conn]:
    """Replace connect and the per-state body. Nothing opens a socket."""
    conn = _Conn()
    original = (recompute.psycopg.connect, recompute.load_env, recompute.run_one_state)

    def connect(_dsn: str = "", **_kwargs: object) -> _Conn:
        return conn

    recompute.psycopg.connect = connect  # type: ignore[assignment]
    recompute.load_env = lambda: None
    recompute.run_one_state = run  # type: ignore[assignment]
    try:
        yield conn
    finally:
        recompute.psycopg.connect, recompute.load_env, recompute.run_one_state = original


def test_default_and_one_state_use_the_same_path() -> None:
    """A no-flag dry-run still recomputes CA only. --state XX is not rewritten."""
    calls: list[tuple[str, bool]] = []

    def run(_conn: _Conn, state: str, dry_run: bool) -> StateSummary:
        calls.append((state, dry_run))
        return StateSummary(0, 0, 0)

    with _no_database(run):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["--dry-run"])
        text = out.getvalue()
        assert "Skipping TX" not in text
        assert "Summary CA: publishable_to_true=0 publishable_to_false=0 mc_rows=0" in text
        assert "Summary TOTAL: publishable_to_true=0 publishable_to_false=0 mc_rows=0" in text
        assert calls == [("CA", True)]

        calls.clear()
        with redirect_stdout(io.StringIO()):
            main(["--state", "XX", "--dry-run"])
        assert calls == [("XX", True)]


def test_all_states_stops_on_the_first_error() -> None:
    """One state's failure skips the rest, names that state, and exits non-zero."""
    selected = states_to_run(build_parser().parse_args(["--all-states"]))
    boom = selected[1]
    calls: list[str] = []

    def run(_conn: _Conn, state: str, dry_run: bool) -> StateSummary:
        assert dry_run is True
        calls.append(state)
        if state == boom:
            raise RuntimeError("boom")
        return StateSummary(1, 2, 3)

    with _no_database(run) as conn:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            try:
                main(["--all-states", "--dry-run"])
            except SystemExit as exc:
                assert exc.code == 1
            else:
                raise AssertionError("a failed state must exit non-zero")
        assert calls == [selected[0], boom]
        assert "TX" not in calls
        assert set(selected[2:]).isdisjoint(calls)
        err = stderr.getvalue()
        assert f"stopped on state {boom}" in err
        assert "boom" in err
        out = stdout.getvalue()
        assert "Skipping TX" in out
        assert f"Summary {selected[0]}: publishable_to_true=1 publishable_to_false=2 mc_rows=3" in out
        assert "Summary TOTAL" not in out
        assert conn.rollbacks == 1


def test_accumulate_totals_and_stops() -> None:
    """The loop total is the sum, and a later state is not called after an error."""
    def run(state: str) -> StateSummary:
        if state == "WA":
            raise RuntimeError("wa down")
        return StateSummary(1, 0, 2)

    totals = accumulate_state_runs(("CA", "OR"), run)
    assert totals == StateSummary(2, 0, 4)
    seen: list[str] = []

    def run_more(state: str) -> StateSummary:
        seen.append(state)
        if state == "OR":
            raise RuntimeError("or down")
        return StateSummary(4, 5, 6)

    try:
        accumulate_state_runs(("CA", "OR", "WA"), run_more)
    except recompute.StateRunFailed as exc:
        assert exc.state == "OR"
        assert exc.finished == ("CA",)
        assert isinstance(exc.__cause__, RuntimeError)
    else:
        raise AssertionError("the loop must stop on the failing state")
    assert seen == ["CA", "OR"]


if __name__ == "__main__":
    test_like_patterns_survive_parameter_formatting()
    test_rule_sql_matches_f3a3b8ae_except_percent_escaping()
    test_argument_parsing_keeps_the_california_default()
    test_default_and_one_state_use_the_same_path()
    test_all_states_stops_on_the_first_error()
    test_accumulate_totals_and_stops()
    print("test_recompute_publishable_percent: ok")
