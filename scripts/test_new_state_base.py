"""The shared reader and writer behind every new-state loader.

These hold the promises the site makes: we obey a state's rules, we never show
a partly read home as complete, and nothing we load goes public by itself.
"""

import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scrapers"))

import new_state_records as records  # noqa: E402
from new_state_records import Citation, Home, Visit, facility_slug, problems  # noqa: E402
from state_source import SourceBlocked, StateSource, challenge_mark, parse_robots, rules_allow  # noqa: E402


class Reply:
    def __init__(self, status=200, body="", kind="text/html"):
        self.status_code, self.text, self.content = status, body, body.encode()
        self.headers, self.ok = {"Content-Type": kind}, status < 400


def source_with(monkeypatch, replies):
    source = StateSource(min_gap_s=0)
    monkeypatch.setattr(source.session, "get", lambda url, **_: replies["robots"])
    monkeypatch.setattr(source.session, "request", lambda method, url, **_: replies["page"])
    return source


def test_a_disallowed_page_is_never_requested(monkeypatch):
    source = source_with(monkeypatch, {"robots": Reply(body="User-agent: *\nDisallow: /homes/"), "page": Reply(body="x")})
    with pytest.raises(SourceBlocked):
        source.fetch("https://state.example/homes/1")
    assert source.requests_made == 0


def test_rules_for_a_named_bot_do_not_bind_us_and_allow_wins_a_tie():
    rules = parse_robots("User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nDisallow: /a\nAllow: /a\n")
    assert rules_allow(rules, "https://s.example/a/1")


def test_missing_robots_file_is_open_but_an_unreadable_one_is_closed(monkeypatch):
    page = Reply(body="<p>ok</p>")
    assert source_with(monkeypatch, {"robots": Reply(404), "page": page}).text("https://s.example/x") == "<p>ok</p>"
    with pytest.raises(SourceBlocked):
        source_with(monkeypatch, {"robots": Reply(403), "page": page}).fetch("https://s.example/x")


@pytest.mark.parametrize("page", [Reply(403), Reply(429), Reply(body="<title>Just a moment...</title>")])
def test_a_refusal_or_bot_check_stops_the_run(monkeypatch, page):
    with pytest.raises(SourceBlocked):
        source_with(monkeypatch, {"robots": Reply(404), "page": page}).fetch("https://s.example/x")


def test_an_outage_banner_is_not_a_bot_check():
    assert not challenge_mark("<p>The licensing search is temporarily unavailable.</p>")
    ordinary = '<h1>Homes</h1><script src="/cdn-cgi/challenge-platform/h/b/scripts/jsd/main.js"></script>'
    assert not challenge_mark(ordinary)


def home(**changes):
    visit = Visit("9", date(2026, 1, 5), "Monitoring", False, "https://s.example/9", [Citation("680-D")], 1)
    base = dict(external_id="12", name="Oak House", city="Richmond", source_url="https://s.example/12",
                facility_type="Assisted living facility", license_status="LICENSED", visits=[visit], visits_complete=True)
    return Home(**{**base, **changes})


def test_a_sound_home_passes_and_broken_ones_do_not():
    today = date(2026, 6, 1)
    assert problems(home(), today) == []
    visit = home().visits[0]
    assert problems(home(visits=[visit, visit]), today)
    assert problems(home(city=" "), today)
    future = Visit("1", date(2039, 2, 24), "Annual", False, "u")
    assert problems(home(visits=[future]), today)
    short = Visit("1", date(2026, 1, 1), "Annual", False, "u", [Citation("a"), Citation("b")], 1)
    assert problems(home(visits=[short]), today)


class Cursor:
    def __init__(self, existing=None):
        self.calls, self.existing, self.last = [], existing, ""

    def execute(self, sql, values):
        self.calls.append((sql, values))
        self.last = sql

    def fetchone(self):
        return self.existing if self.last == records._FIND_SQL else ("row-id",)


@pytest.fixture(autouse=True)
def jsonb(monkeypatch):
    import types as kinds

    module = kinds.ModuleType("psycopg.types.json")
    module.Jsonb = lambda value: value
    monkeypatch.setitem(sys.modules, "psycopg", kinds.ModuleType("psycopg"))
    monkeypatch.setitem(sys.modules, "psycopg.types", kinds.ModuleType("psycopg.types"))
    monkeypatch.setitem(sys.modules, "psycopg.types.json", module)


def test_homes_are_inserted_unpublished_and_a_reload_never_changes_publishing():
    assert "false, 'needs_review'" in " ".join(records._INSERT_SQL.split())
    assert "publishable" not in records._UPDATE_SQL
    for column in (" name =", "slug =", "city ="):
        assert column not in records._UPDATE_SQL


def test_a_count_the_state_did_not_give_stays_unknown():
    cur = Cursor()
    unknown = Visit("9", date(2026, 1, 5), "Monitoring", False, "u")
    records.write_home(cur, "VA", "VA-VDSS", "run", home(visits=[unknown]), "now")
    visit = next(values for sql, values in cur.calls if sql == records._VISIT_SQL)
    assert visit["count"] is None
    assert visit["event_id"] == "12:9"


def test_a_partly_read_home_is_not_marked_as_checked():
    cur = Cursor()
    records.write_home(cur, "VA", "VA-VDSS", "run", home(visits_complete=False), "now")
    row = next(values for sql, values in cur.calls if sql == records._INSERT_SQL)
    assert row["checked_at"] is None


def test_slug_keeps_same_name_homes_apart():
    assert facility_slug("Oakland Manor LLC", "45436") != facility_slug("Oakland Manor LLC", "52412")
