#!/usr/bin/env python3
"""Stale inspection summaries must clear only when citation text actually arrives.

Why these matter: on Dec 19, 2026 a Colorado loader attached real
inspector_narrative text to 66 visits whose summaries still said
"No citation text was included...". Families then read a missing-text
sentence while the citation was already on the deficiency row. A weekly
re-run of the same citation text must not blank a good summary, or the
next summarize pass spends tokens rewriting visits that did not change.

Run: python3 -m pytest -q scripts/test_stale_summary_invalidation.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers._summary_invalidation import (  # noqa: E402
    CLEAR_SQL,
    clear_stale_summaries,
    should_clear_stale_summary,
)
from scrapers.co_hfq_parse import (  # noqa: E402
    Assembly,
    DeficiencyRecord,
    InspectionRecord,
)
from scrapers import co_hfq_records_ingest as hfq  # noqa: E402


STALE_CO_SUMMARY = (
    "This survey is in the Colorado Department of Public Health and Environment "
    "public file. No citation text was included for this visit."
)
GROUNDED_SUMMARY = (
    "On this survey, the Colorado file includes this account: "
    "The medication cart was unlocked during the tour."
)
CITATION = "The medication cart was unlocked and resident medications were accessible."
INSPECTION_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
FACILITY_UUID = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


class RecordingCursor:
    def __init__(self, store: "FakeStore") -> None:
        self.store = store
        self._rows: list[Any] = []

    def __enter__(self) -> "RecordingCursor":
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def execute(self, sql: str, params: Any = None) -> None:
        self.store.statements.append((sql, params))
        self.rowcount = 0
        text = " ".join(sql.split()).lower()
        if "from inspections" in text and "narrative_summary" in text:
            ids = list(params[0]) if params else []
            self._rows = [
                (
                    inspection_id,
                    self.store.inspections[inspection_id]["narrative_summary"],
                    list(self.store.narratives.get(inspection_id, [])),
                )
                for inspection_id in ids
                if inspection_id in self.store.inspections
            ]
            return
        if "from inspections" in text and "co_event_key" in text:
            if "facility_id" in text:
                self._rows = list(self.store.existing_rows)
            else:
                self._rows = [(row[0], row[1]) for row in self.store.existing_rows]
            return
        if text.startswith("update inspections") and "narrative_summary = null" in text:
            inspection_id, expected = params
            row = self.store.inspections.get(inspection_id)
            if row is not None and row["narrative_summary"] == expected:
                self.store.cleared_ids.append(inspection_id)
                row["narrative_summary"] = None
                row["narrative_summary_version"] = None
                self.rowcount = 1
            return
        if text.startswith("update inspection_summary_drafts"):
            self.store.undone_draft_ids.append(params[0])
            self.rowcount = 1
            return
        if text.startswith("delete from deficiencies"):
            ids = list(params[0]) if params else []
            for inspection_id in ids:
                self.store.narratives[inspection_id] = []
            return
        self._rows = []

    def executemany(self, sql: str, batch: list[Any]) -> None:
        self.store.statements.append((sql, batch))
        text = " ".join(sql.split()).lower()
        if "insert into deficiencies" in text:
            for row in batch:
                inspection_id = str(row["inspection_id"])
                self.store.narratives.setdefault(inspection_id, []).append(
                    row.get("inspector_narrative")
                )

    def fetchall(self) -> list[Any]:
        return list(self._rows)

    def fetchone(self) -> Any:
        return self._rows[0] if self._rows else None


class FakePipeline:
    def __enter__(self) -> "FakePipeline":
        return self

    def __exit__(self, *exc: object) -> None:
        return None


class FakeConn:
    def __init__(self, store: "FakeStore") -> None:
        self.store = store

    def __enter__(self) -> "FakeConn":
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def cursor(self) -> RecordingCursor:
        return RecordingCursor(self.store)

    def pipeline(self) -> FakePipeline:
        return FakePipeline()

    def commit(self) -> None:
        self.store.commits += 1


class FakeStore:
    def __init__(self) -> None:
        self.statements: list[tuple[str, Any]] = []
        self.cleared_ids: list[str] = []
        self.undone_draft_ids: list[str] = []
        self.commits = 0
        self.inspections = {
            INSPECTION_ID: {
                "narrative_summary": STALE_CO_SUMMARY,
                "narrative_summary_version": "tmpl-4",
            }
        }
        self.narratives: dict[str, list[Any]] = {INSPECTION_ID: []}
        self.existing_rows = [
            ("evt-1|AL18", INSPECTION_ID, FACILITY_UUID, date(2026, 5, 1), "Survey"),
        ]


def _deficiency(narrative: str | None) -> DeficiencyRecord:
    return DeficiencyRecord(
        citation_code="R1",
        citation_title="Medication",
        regulation_text="The home shall keep medications secure.",
        inspector_narrative=narrative,
        plan_of_correction=None,
        scope=None,
        severity=2,
        severity_letter="D",
        immediate_jeopardy=False,
        source_key="s1",
    )


def _assembly(narrative: str | None) -> Assembly:
    inspection = InspectionRecord(
        facility_id="035H13",
        event_id="evt-1",
        regset_id="AL18",
        event_key="evt-1|AL18",
        inspection_date=date(2026, 5, 1),
        date_source="survey",
        inspection_type_label="Survey",
        is_complaint=False,
        deficiencies=[_deficiency(narrative)],
    )
    return Assembly(inspections=[inspection], dispositions=[])


def test_stale_co_summary_clears_when_citation_text_arrives() -> None:
    """The Dec 19 failure: a pre-citation sentence must not survive new citation text."""
    assert should_clear_stale_summary(STALE_CO_SUMMARY, [], [CITATION]) is True


def test_zero_to_cited_transition_clears_differently_worded_summary() -> None:
    """A visit that first gains citation text cannot keep a summary written without it."""
    summary = "This survey is in the public file. The inspector described the tour."
    assert should_clear_stale_summary(summary, [None, ""], [CITATION]) is True


def test_idempotent_rerun_does_not_clear_summary() -> None:
    """Weekly reloads of the same citation text must not spend another summary pass."""
    assert should_clear_stale_summary(STALE_CO_SUMMARY, [CITATION], [CITATION]) is False
    assert should_clear_stale_summary(GROUNDED_SUMMARY, [CITATION], [f"  {CITATION}  "]) is False


def test_duplicate_citation_row_counts_as_new_text() -> None:
    """A second cited row with the same wording is still new citation text."""
    same = "Staff left the medication cart unlocked."
    assert should_clear_stale_summary(STALE_CO_SUMMARY, [same], [same, same]) is True
    assert should_clear_stale_summary(STALE_CO_SUMMARY, [same, same], [same, same]) is False


def test_empty_inspector_narrative_does_not_clear_summary() -> None:
    """A deficiency row with no citation text is not new finding text."""
    assert should_clear_stale_summary(STALE_CO_SUMMARY, [], [None, "", "   "]) is False


def test_grounded_summary_survives_identical_citation_rewrite() -> None:
    """A grounded summary stays when the loader rewrites the same cited narratives."""
    assert should_clear_stale_summary(GROUNDED_SUMMARY, [CITATION], [CITATION]) is False


def test_dry_run_does_not_write() -> None:
    """Dry-run reports the stale rows and leaves narrative_summary unchanged."""
    store = FakeStore()
    cur = RecordingCursor(store)
    previous = {
        INSPECTION_ID: {
            "narrative_summary": STALE_CO_SUMMARY,
            "narrative_summary_version": "tmpl-4",
        }
    }
    # snapshot_citation_state is not used here; previous_state is explicit.
    previous[INSPECTION_ID]["narratives"] = []
    cleared = clear_stale_summaries(
        cur,
        previous_state=previous,
        incoming_narratives={INSPECTION_ID: [CITATION]},
        dry_run=True,
    )
    assert cleared == [INSPECTION_ID]
    assert store.cleared_ids == []
    assert store.inspections[INSPECTION_ID]["narrative_summary"] == STALE_CO_SUMMARY
    assert not any(
        "narrative_summary = null" in " ".join(sql.split()).lower()
        for sql, _params in store.statements
    )
    assert CLEAR_SQL.strip().lower().startswith("update inspections")


def test_live_clear_writes_only_summary_columns() -> None:
    store = FakeStore()
    cur = RecordingCursor(store)
    previous = {
        INSPECTION_ID: {
            "narrative_summary": STALE_CO_SUMMARY,
            "narratives": [],
        }
    }
    cleared = clear_stale_summaries(
        cur,
        previous_state=previous,
        incoming_narratives={INSPECTION_ID: [CITATION]},
        dry_run=False,
    )
    assert cleared == [INSPECTION_ID]
    update_sql = next(
        sql for sql, _params in store.statements if "narrative_summary = NULL" in sql
    )
    lowered = update_sql.lower()
    assert "narrative_summary_version" in lowered
    assert "publishable" not in lowered
    assert store.inspections[INSPECTION_ID]["narrative_summary"] is None
    assert store.inspections[INSPECTION_ID]["narrative_summary_version"] is None
    assert store.undone_draft_ids == [INSPECTION_ID]


def test_clear_does_not_erase_a_summary_rewritten_after_snapshot() -> None:
    """A summarizer rewrite that lands after the snapshot must survive the clear."""
    store = FakeStore()
    store.inspections[INSPECTION_ID]["narrative_summary"] = GROUNDED_SUMMARY
    cur = RecordingCursor(store)
    previous = {
        INSPECTION_ID: {
            "narrative_summary": STALE_CO_SUMMARY,
            "narratives": [],
        }
    }
    cleared = clear_stale_summaries(
        cur,
        previous_state=previous,
        incoming_narratives={INSPECTION_ID: [CITATION]},
        dry_run=False,
    )
    assert cleared == []
    assert store.cleared_ids == []
    assert store.undone_draft_ids == []
    assert store.inspections[INSPECTION_ID]["narrative_summary"] == GROUNDED_SUMMARY


def test_colorado_hfq_loader_invalidates_existing_inspection(monkeypatch: pytest.MonkeyPatch) -> None:
    """The HFQ rewrite path must ask the helper about the existing inspection id."""
    store = FakeStore()
    invoked: dict[str, Any] = {}

    def fake_connect(_dsn: str) -> FakeConn:
        return FakeConn(store)

    real_clear = hfq.clear_stale_summaries

    def wrapped_clear(cur: Any, **kwargs: Any) -> list[str]:
        invoked["previous"] = kwargs["previous_state"]
        invoked["incoming"] = kwargs["incoming_narratives"]
        invoked["dry_run"] = kwargs.get("dry_run", False)
        return real_clear(cur, **kwargs)

    monkeypatch.setenv("DATABASE_URL", "postgresql://fixture-only/starlynn")
    monkeypatch.setattr(hfq, "load_env", lambda: None)
    monkeypatch.setattr(hfq.psycopg, "connect", fake_connect)
    monkeypatch.setattr(hfq, "clear_stale_summaries", wrapped_clear)

    hfq.write_assembly(_assembly(CITATION), {"035H13": FACILITY_UUID})

    assert INSPECTION_ID in invoked["incoming"]
    assert invoked["incoming"][INSPECTION_ID] == [CITATION]
    assert invoked["dry_run"] is False
    assert INSPECTION_ID in store.cleared_ids
    assert store.inspections[INSPECTION_ID]["narrative_summary"] is None


def test_colorado_hfq_dry_run_logs_without_writing(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    store = FakeStore()

    def fake_connect(_dsn: str) -> FakeConn:
        return FakeConn(store)

    monkeypatch.setenv("DATABASE_URL", "postgresql://fixture-only/starlynn")
    monkeypatch.setattr(hfq, "load_env", lambda: None)
    monkeypatch.setattr(hfq.psycopg, "connect", fake_connect)

    cleared = hfq.preview_stale_summaries(_assembly(CITATION))
    captured = capsys.readouterr()
    assert cleared == [INSPECTION_ID]
    assert "would clear 1 stale inspection summaries" in captured.out
    assert store.cleared_ids == []
    assert store.commits == 0
    assert store.inspections[INSPECTION_ID]["narrative_summary"] == STALE_CO_SUMMARY
