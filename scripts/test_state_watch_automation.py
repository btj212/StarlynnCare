#!/usr/bin/env python3
"""Intent tests for State Watch material-change and delivery deduplication."""

from __future__ import annotations

import inspect
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from dispatch_watch_alerts import (  # noqa: E402
    _delivery_fingerprint,
    counts_as_area_update,
    facility_delta_has_new_record,
    facility_watch_is_sendable,
    family_alerts_allowed,
    main as dispatch_main,
    render_area_alert,
    scan_is_dispatchable,
    should_expire_unsent,
)
from state_watch_ledger import (  # noqa: E402
    COUNTABLE_CITATION_SQL,
    OREGON_COUNTABLE_CITATION_SQL,
    _citation_clause,
    _delta_summary,
    capture_facility_state,
    countable_citation_sql,
    fingerprint,
    is_countable_citation,
    is_family_facing_delta,
)

SCRAPERS_DIR = SCRIPTS_DIR.parent / "scrapers"
if str(SCRAPERS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRAPERS_DIR))

from _alert_rules import (  # noqa: E402
    LoopsHTTPError,
    alert_exit_code,
    alert_is_expired,
    deliver_alert,
    flush_alert_ledger,
    partition_by_age,
    prepare_family_summary,
    redact_email,
)
from ca_sunday_alerts import apply_expiry  # noqa: E402
import dispatch_watch_alerts  # noqa: E402
import facility_watch_scan  # noqa: E402
from _watch_alert import build_area_payload  # noqa: E402
from ccld_citations_ingest import note_unexplained_bulk_change  # noqa: E402


class StateWatchAutomationTests(unittest.TestCase):
    def test_fingerprint_ignores_dictionary_key_order(self) -> None:
        """Equivalent regulator payloads must not generate duplicate alerts."""
        first = {"license": "123", "record": {"count": 2, "latest": "2026-07-01"}}
        second = {"record": {"latest": "2026-07-01", "count": 2}, "license": "123"}
        self.assertEqual(fingerprint(first), fingerprint(second))

    def test_record_change_has_family_facing_summary(self) -> None:
        """A new citation must be classified as an inspection-record change."""
        before = {
            "name": "Example Care",
            "city": "Seattle",
            "inspection_count": 2,
            "deficiency_count": 3,
            "record_fingerprint": "old",
        }
        after = {
            "name": "Example Care",
            "city": "Seattle",
            "inspection_count": 3,
            "deficiency_count": 5,
            "record_fingerprint": "new",
        }
        change_type, summary = _delta_summary(before, after)
        self.assertEqual(change_type, "inspection_record_changed")
        self.assertIn("+1 inspections", summary)
        self.assertIn("+2 citations", summary)

    def test_visit_with_no_new_citation_still_alerts(self) -> None:
        """A visit still alerts when the stored citation count stays above zero.

The note names the new inspection. It does not print a zero-citation claim,
because that would read as reassurance while citations are already on the record.
"""
        before = {
            "name": "Example Care",
            "city": "Seattle",
            "inspection_count": 2,
            "deficiency_count": 4,
            "record_fingerprint": "old",
        }
        after = {
            "name": "Example Care",
            "city": "Seattle",
            "inspection_count": 3,
            "deficiency_count": 4,
            "record_fingerprint": "new",
        }
        change_type, summary = _delta_summary(before, after)
        self.assertEqual(change_type, "inspection_record_changed")
        self.assertIn("+1 inspections", summary)
        self.assertNotIn("citations", summary)

    def test_delivery_fingerprint_is_order_independent(self) -> None:
        """The same scan changes can only produce one subscriber delivery."""
        first = _delivery_fingerprint("area:watcher", ["change-b", "change-a"])
        second = _delivery_fingerprint("area:watcher", ["change-a", "change-b"])
        self.assertEqual(first, second)

    def test_no_change_delivery_is_scoped_to_scan(self) -> None:
        """A requested verified-no-change note is sendable once per scan."""
        first = _delivery_fingerprint("area:watcher", ["run-1:verified-no-change"])
        second = _delivery_fingerprint("area:watcher", ["run-2:verified-no-change"])
        self.assertNotEqual(first, second)

    def test_partial_or_failed_scan_never_dispatches_area_mail(self) -> None:
        """Area mail waits for the whole state. A watched home does not."""
        self.assertTrue(scan_is_dispatchable("completed"))
        self.assertFalse(scan_is_dispatchable("partial"))
        self.assertFalse(scan_is_dispatchable("failed"))
        self.assertFalse(scan_is_dispatchable("running"))
        self.assertTrue(facility_watch_is_sendable("completed"))
        self.assertTrue(facility_watch_is_sendable("partial"))
        self.assertFalse(facility_watch_is_sendable("failed"))
        self.assertFalse(facility_watch_is_sendable("running"))

    def test_a_watched_home_emails_only_when_its_own_record_grew(self) -> None:
        """A new visit with no new citation still emails. A checksum flicker does not."""
        self.assertTrue(
            facility_delta_has_new_record(
                {
                    "facility_id": "home",
                    "before_payload": {"inspection_count": 4, "deficiency_count": 2},
                    "after_payload": {"inspection_count": 5, "deficiency_count": 2},
                }
            )
        )
        self.assertTrue(
            facility_delta_has_new_record(
                {
                    "facility_id": "home",
                    "before_payload": {"inspection_count": 4, "deficiency_count": 2},
                    "after_payload": {"inspection_count": 4, "deficiency_count": 3},
                }
            )
        )
        self.assertFalse(
            facility_delta_has_new_record(
                {
                    "facility_id": "home",
                    "before_payload": {"inspection_count": 4, "deficiency_count": 2},
                    "after_payload": {"inspection_count": 4, "deficiency_count": 2},
                }
            )
        )
        self.assertFalse(
            facility_delta_has_new_record(
                {
                    "facility_id": None,
                    "before_payload": {"inspection_count": 1, "deficiency_count": 0},
                    "after_payload": {"inspection_count": 2, "deficiency_count": 0},
                }
            )
        )

    def test_only_a_passed_sunday_scan_emails_families(self) -> None:
        """A weeknight push, a failed check, or an unchecked manual run stays silent."""
        passed = dict(
            ingest_outcome="success",
            layer5_outcome="success",
            skipped=False,
        )
        self.assertTrue(
            family_alerts_allowed(event_name="schedule", dispatch_alerts=False, **passed)
        )
        self.assertFalse(
            family_alerts_allowed(
                event_name="schedule",
                dispatch_alerts=False,
                ingest_outcome="success",
                layer5_outcome="failure",
                skipped=False,
            )
        )
        self.assertFalse(
            family_alerts_allowed(
                event_name="schedule",
                dispatch_alerts=False,
                ingest_outcome="failure",
                layer5_outcome="skipped",
                skipped=False,
            )
        )
        self.assertFalse(
            family_alerts_allowed(event_name="schedule", dispatch_alerts=False, **{**passed, "skipped": True})
        )
        self.assertFalse(
            family_alerts_allowed(event_name="push", dispatch_alerts=False, **passed)
        )
        self.assertFalse(
            family_alerts_allowed(
                event_name="workflow_dispatch", dispatch_alerts=False, **passed
            )
        )
        self.assertTrue(
            family_alerts_allowed(
                event_name="workflow_dispatch", dispatch_alerts=True, **passed
            )
        )
        self.assertFalse(
            family_alerts_allowed(
                event_name="workflow_dispatch",
                dispatch_alerts=True,
                ingest_outcome="success",
                layer5_outcome="failure",
                skipped=False,
            )
        )

    def test_workflow_matches_the_sunday_alert_gate(self) -> None:
        """The GitHub job, not just this helper, is what actually sends mail."""
        workflow = (
            Path(__file__).resolve().parents[1] / ".github/workflows/weekly-inspection-ingest.yml"
        ).read_text()
        trigger, _, _rest = workflow.partition("\njobs:")
        self.assertNotIn("\n  push:", trigger)
        self.assertIn('cron: "0 8 * * 0"', trigger)
        self.assertIn("California is not in this workflow.", trigger)
        self.assertNotIn("CA,", workflow.split("matrix:", 1)[1].split("steps:", 1)[0])
        self.assertIn(
            "steps.ingest.outcome == 'success' "
            "&& steps.gate.outputs.skip != 'true' "
            "&& steps.layer5.outcome == 'success' "
            "&& (github.event_name == 'schedule' || "
            "(github.event_name == 'workflow_dispatch' && inputs.dispatch_alerts))",
            workflow,
        )
        self.assertIn(
            "steps.ingest.outcome == 'failure' "
            "&& steps.gate.outputs.skip != 'true' "
            "&& steps.layer5.outcome == 'success' "
            "&& (github.event_name == 'schedule' || "
            "(github.event_name == 'workflow_dispatch' && inputs.dispatch_alerts))",
            workflow,
        )
        self.assertIn("always() && steps.gate.outputs.skip != 'true'", workflow)
        self.assertIn("scripts/report_scan_run.py", workflow)
        report = (
            Path(__file__).resolve().parents[1] / "scripts" / "report_scan_run.py"
        ).read_text()
        self.assertIn("No subscriber alerts were sent.", report)
        self.assertNotIn("Subscriber alerts still went out", workflow)

    def test_non_publishable_directory_churn_does_not_alert_families(self) -> None:
        """Roster changes outside the public memory-care directory are operational only."""
        self.assertFalse(is_family_facing_delta(None, {"publishable": False}))
        self.assertFalse(
            is_family_facing_delta(
                {"publishable": False},
                {"publishable": False},
            )
        )
        self.assertTrue(
            is_family_facing_delta(
                {"publishable": True},
                {"publishable": False},
            )
        )


class FakeLoops:
    """Stands in for Loops. A 401 raises before anything is recorded as sent."""

    def __init__(self, status_code: int = 200) -> None:
        self.status_code = status_code
        self.payloads: list[dict] = []

    def send(self, payload: dict) -> None:
        if self.status_code == 401:
            raise LoopsHTTPError(401, "Unauthorized")
        self.payloads.append(payload)


def _rose_area_payload() -> dict:
    return build_area_payload(
        to="family@example.com",
        area_name="Multnomah County",
        area_url="https://www.starlynncare.com/oregon/multnomah-county",
        summary="We found 1 public-record update in Multnomah County.",
        details="• Rose Home: inspection record changed (+1 inspections)",
        unsubscribe_url="https://www.starlynncare.com/watch/area/unsubscribe/token",
    )


class AlertContentTests(unittest.TestCase):
    def setUp(self) -> None:
        self._prior = os.environ.get("CA_ALERTS_SEND")
        os.environ.pop("CA_ALERTS_SEND", None)

    def tearDown(self) -> None:
        if self._prior is None:
            os.environ.pop("CA_ALERTS_SEND", None)
        else:
            os.environ["CA_ALERTS_SEND"] = self._prior

    def test_header_rows_are_not_counted(self) -> None:
        """C0000, C0010, and M9999 are column labels, not citations a family should see."""
        codes = ["C0000", "C0010", "M9999", "F0000", None, "  ", "F880"]
        self.assertEqual(sum(is_countable_citation(code) for code in codes), 3)
        self.assertIn("C0010", COUNTABLE_CITATION_SQL)
        self.assertIn("M9999", COUNTABLE_CITATION_SQL)
        self.assertIn("^[A-Z]0000$", COUNTABLE_CITATION_SQL)

    def test_zero_citation_claim_only_when_rows_are_loaded_and_stored_count_is_zero(self) -> None:
        """Missing rows must not read as a home with no citations."""
        before = {
            "name": "Rose Home",
            "inspection_count": 2,
            "deficiency_count": 0,
            "stored_cited_count": 5,
            "citations_loaded": False,
            "record_fingerprint": "old",
        }
        after = {
            "name": "Rose Home",
            "inspection_count": 3,
            "deficiency_count": 0,
            "stored_cited_count": 5,
            "citations_loaded": False,
            "record_fingerprint": "new",
        }
        _change, summary = _delta_summary(before, after)
        self.assertIn("+1 inspections", summary)
        self.assertNotIn("citations", summary)
        self.assertIsNone(_citation_clause(before, after))

        loaded = {
            "name": "Rose Home",
            "inspection_count": 3,
            "deficiency_count": 0,
            "stored_cited_count": 0,
            "citations_loaded": True,
            "record_fingerprint": "new",
        }
        prior = {
            "name": "Rose Home",
            "inspection_count": 2,
            "deficiency_count": 0,
            "stored_cited_count": 0,
            "citations_loaded": True,
            "record_fingerprint": "old",
        }
        _change, loaded_summary = _delta_summary(prior, loaded)
        self.assertNotIn("citation", loaded_summary.lower())

    def test_area_count_skips_publish_flips_and_matches_the_listed_homes(self) -> None:
        """Publish flips are not updates, and the number in the note is the number of lines."""
        homes = []
        for index in range(82):
            homes.append(
                {
                    "facility_id": f"home-{index}",
                    "change_type": "inspection_record_changed",
                    "summary": "A",
                    "before_payload": {"inspection_count": 1, "deficiency_count": 0},
                    "after_payload": {"inspection_count": 2, "deficiency_count": 0},
                }
            )
        for index in range(10):
            homes.append(
                {
                    "facility_id": f"flip-{index}",
                    "change_type": "facility_updated",
                    "summary": "publish flip",
                    "before_payload": {"inspection_count": 1, "deficiency_count": 2},
                    "after_payload": {"inspection_count": 1, "deficiency_count": 2},
                }
            )
        summary, details, count = render_area_alert("Multnomah County", homes)
        self.assertEqual(count, 82)
        self.assertEqual(summary, "We found 82 public-record updates in Multnomah County.")
        self.assertEqual(details.count("•"), 82)
        self.assertNotIn("publish flip", details)
        self.assertFalse(counts_as_area_update(homes[-1]))

        listed = [
            {
                "facility_id": f"home-{index}",
                "change_type": "inspection_record_changed",
                "summary": f"Home {index}",
                "before_payload": {"inspection_count": 1, "deficiency_count": 0},
                "after_payload": {"inspection_count": 2, "deficiency_count": 0},
            }
            for index in range(25)
        ]
        summary, details, count = render_area_alert("Orange County", listed)
        self.assertEqual(count, 25)
        self.assertIn("We found 25 public-record updates", summary)
        self.assertEqual(details.count("•"), 25)

    def test_default_send_switch_sends_nothing_and_records_the_would_send_list(self) -> None:
        """CA_ALERTS_SEND defaults to 0, so a pull cannot turn California mail back on."""
        payload = _rose_area_payload()
        client = FakeLoops()
        ledger: list[dict] = []
        outcome = deliver_alert(
            state_code="CA",
            payload=payload,
            client=client,
            ledger=ledger,
        )
        self.assertEqual(outcome, "held")
        self.assertEqual(client.payloads, [])
        self.assertEqual(ledger[0]["counted_as_sent"], False)
        self.assertEqual(ledger[0]["payload"], payload)
        with tempfile.TemporaryDirectory() as directory:
            path = flush_alert_ledger(directory, "CA", ledger, paused=True)
            manifest = json.loads(path.read_text())
        self.assertEqual(manifest["status"], "ok")
        self.assertEqual(
            manifest["sources"][0]["url_or_file"],
            "would-send:f***@example.com:We found 1 public-record update in Multnomah County.",
        )
        self.assertNotIn("family@example.com", manifest["sources"][0]["url_or_file"])
        script = (SCRIPTS_DIR / "run_ca_watch_local.sh").read_text()
        self.assertIn('os.environ.get("CA_ALERTS_SEND", "0")', script)
        self.assertIn("sys.exit(alert_code)", script)

    def test_loops_401_exits_nonzero_and_is_not_counted_as_sent(self) -> None:
        """A rejected Loops call fails the run and leaves a ledger entry."""
        os.environ["CA_ALERTS_SEND"] = "1"
        payload = _rose_area_payload()
        client = FakeLoops(status_code=401)
        ledger: list[dict] = []
        outcome = deliver_alert(
            state_code="CA",
            payload=payload,
            client=client,
            ledger=ledger,
        )
        self.assertEqual(outcome, "failed")
        self.assertEqual(client.payloads, [])
        self.assertEqual(ledger[0]["status_code"], 401)
        self.assertEqual(ledger[0]["counted_as_sent"], False)
        self.assertEqual(alert_exit_code(ledger), 1)
        with tempfile.TemporaryDirectory() as directory:
            path = flush_alert_ledger(directory, "CA", ledger)
            manifest = json.loads(path.read_text())
        self.assertEqual(manifest["status"], "failed")
        self.assertEqual(manifest["counters"]["errors"], 1)
        self.assertEqual(manifest["sources"][0]["url_or_file"], "loops-failed:401")

    def test_switch_on_sends_the_expected_payload_exactly(self) -> None:
        """When California mail is turned on, the fake client gets this body and no other."""
        os.environ["CA_ALERTS_SEND"] = "1"
        expected = {
            "to": "family@example.com",
            "template_env": "LOOPS_AREA_WATCH_CHANGE_ID",
            "data_variables": {
                "areaName": "Multnomah County",
                "summary": "We found 1 public-record update in Multnomah County.",
                "details": "• Rose Home: inspection record changed (+1 inspections)",
                "areaUrl": "https://www.starlynncare.com/oregon/multnomah-county",
                "unsubscribeUrl": "https://www.starlynncare.com/watch/area/unsubscribe/token",
            },
        }
        self.assertEqual(_rose_area_payload(), expected)
        client = FakeLoops()
        ledger: list[dict] = []
        outcome = deliver_alert(
            state_code="CA",
            payload=expected,
            client=client,
            ledger=ledger,
        )
        self.assertEqual(outcome, "sent")
        self.assertEqual(client.payloads, [expected])
        self.assertEqual(ledger, [])

    def test_alerts_older_than_seven_days_are_dropped(self) -> None:
        """An unsent note from last week is expired instead of mailed as a backlog."""
        now = datetime(2026, 10, 25, 6, 15, tzinfo=ZoneInfo("America/Los_Angeles"))
        old = {"id": "old", "started_at": now - timedelta(days=7, seconds=1)}
        edge = {"id": "edge", "started_at": now - timedelta(days=7)}
        fresh = {"id": "fresh", "started_at": now - timedelta(days=6)}
        self.assertTrue(alert_is_expired(old["started_at"], now))
        self.assertFalse(alert_is_expired(edge["started_at"], now))
        kept, expired = partition_by_age([old, edge, fresh], now)
        self.assertEqual([item["id"] for item in expired], ["old"])
        self.assertEqual([item["id"] for item in kept], ["edge", "fresh"])

    def test_bulk_change_without_a_report_id_is_a_warning(self) -> None:
        """The state file can move before the report list. That retries next run and does not fail the job."""
        stats = {"errors": 0, "warnings": 0}
        note_unexplained_bulk_change(stats, "Rose Home")
        self.assertEqual(stats["errors"], 0)
        self.assertEqual(stats["warnings"], 1)

    def test_oregon_null_codes_are_not_counted_and_other_states_still_count_them(self) -> None:
        """Oregon hides rows with no code. California still counts those rows."""
        self.assertFalse(is_countable_citation(None, "OR"))
        self.assertFalse(is_countable_citation("   ", "OR"))
        self.assertTrue(is_countable_citation(None, "CA"))
        self.assertTrue(is_countable_citation("", "CA"))
        self.assertFalse(is_countable_citation("C0000", "OR"))
        self.assertIn("IS NOT NULL", OREGON_COUNTABLE_CITATION_SQL)
        self.assertIn("IS NOT NULL", countable_citation_sql("OR"))
        self.assertIn("d.code IS NULL", countable_citation_sql("CA"))
        self.assertIn("d.code IS NULL", COUNTABLE_CITATION_SQL)
        capture_sql = inspect.getsource(capture_facility_state)
        self.assertIn("SUM(i2.total_deficiency_count)::int", capture_sql)
        self.assertNotIn("COALESCE(SUM(i2.total_deficiency_count)", capture_sql)

    def test_citation_clause_follows_the_state_and_never_prints_a_zero(self) -> None:
        """Oregon and Texas omit citation counts. California prints only a positive change."""
        def note(state: str, before_count: int, after_count: int, stored: int | None) -> str:
            before = {
                "name": "Rose Home",
                "inspection_count": 2,
                "deficiency_count": before_count,
                "stored_cited_count": stored,
                "citations_loaded": stored is not None,
                "state_code": state,
                "record_fingerprint": "old",
            }
            after = {
                "name": "Rose Home",
                "inspection_count": 3,
                "deficiency_count": after_count,
                "stored_cited_count": stored,
                "citations_loaded": stored is not None,
                "state_code": state,
                "record_fingerprint": "new",
            }
            _kind, summary = _delta_summary(before, after)
            return summary

        for state in ("OR", "TX"):
            summary = note(state, 1, 4, 4)
            self.assertIn("+1 inspections", summary)
            self.assertNotIn("citation", summary.lower())
        self.assertIn("+3 citations", note("CA", 1, 4, 4))
        for stored in (0, None):
            summary = note("CA", 2, 2, stored)
            self.assertIn("+1 inspections", summary)
            self.assertNotIn("citation", summary.lower())
        unknown_rise = note("CA", 1, 4, None)
        self.assertNotIn("citation", unknown_rise.lower())
        self.assertIsNone(
            _citation_clause(
                {"deficiency_count": 0, "stored_cited_count": None},
                {"deficiency_count": 0, "stored_cited_count": None, "state_code": "CA"},
            )
        )

    def test_a_saved_summary_is_rewritten_before_it_is_mailed(self) -> None:
        """Notes saved before this change still go out, without a zero or an Oregon or Texas count."""
        def old(clause: str) -> str:
            return f"Rose Home: inspection record changed (+1 inspections, {clause})"

        for state in ("CA", "AZ", "OR", "TX", None, "", "XX"):
            text = prepare_family_summary(old("+3 citations"), state_code=state)
            self.assertIn("+1 inspections", text)
            self.assertNotIn("citation", text.lower())
        missing_after = prepare_family_summary(
            old("+3 citations"),
            state_code="CA",
            before={"deficiency_count": 1},
            after={"deficiency_count": None},
        )
        self.assertNotIn("citation", missing_after.lower())
        unrecognized = prepare_family_summary(
            old("+3 citations"),
            state_code="XX",
            before={"deficiency_count": 1},
            after={"deficiency_count": 4},
        )
        self.assertNotIn("citation", unrecognized.lower())

        rebuilt = prepare_family_summary(
            old("+3 citations"),
            state_code="CA",
            before={"deficiency_count": 1},
            after={"deficiency_count": 4},
        )
        self.assertIn("+3 citations", rebuilt)
        self.assertIn(
            "+3 citations",
            prepare_family_summary(
                old("+3 citations"),
                state_code="AZ",
                before={"deficiency_count": 1},
                after={"deficiency_count": 4},
            ),
        )

    def test_expiry_is_california_only_and_a_dry_run_does_not_qualify(self) -> None:
        """A hand re-send of an old Oregon scan is not expired. A dry run writes nothing."""
        now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
        old = now - timedelta(days=8)
        self.assertFalse(
            should_expire_unsent(
                state_code="OR",
                started_at=old,
                now=now,
                dry_run=False,
                sending=True,
            )
        )
        self.assertFalse(
            should_expire_unsent(
                state_code="CA",
                started_at=old,
                now=now,
                dry_run=True,
                sending=True,
            )
        )
        self.assertFalse(
            should_expire_unsent(
                state_code="CA",
                started_at=old,
                now=now,
                dry_run=False,
                sending=False,
            )
        )
        self.assertTrue(
            should_expire_unsent(
                state_code="CA",
                started_at=old,
                now=now,
                dry_run=False,
                sending=True,
            )
        )

    def test_preview_expiry_does_not_write(self) -> None:
        """A Sunday preview may name an old California note and must not update the ledger."""
        class Conn:
            def __init__(self) -> None:
                self.statements: list[str] = []

            def cursor(self) -> "Conn":
                return self

            def __enter__(self) -> "Conn":
                return self

            def __exit__(self, *args: object) -> bool:
                return False

            def execute(self, sql: str, params: object = None) -> None:
                self.statements.append(sql)

            def commit(self) -> None:
                self.statements.append("COMMIT")

        conn = Conn()
        apply_expiry(conn, [{"id": "old-scan"}], write=False)
        self.assertEqual(conn.statements, [])
        apply_expiry(conn, [{"id": "old-scan"}], write=True)
        self.assertTrue(any("alert_expired_at" in sql for sql in conn.statements))


def _rose_delta() -> dict:
    return {
        "id": "delta-1",
        "facility_id": "fac-1",
        "fingerprint": "fp-1",
        "change_type": "inspection_record_changed",
        "summary": "Rose Home: inspection record changed (+1 inspections)",
        "slug": "rose-home",
        "city_slug": "oakland",
        "before_payload": {
            "inspection_count": 1,
            "deficiency_count": 2,
            "city_slug": "oakland",
            "name": "Rose Home",
        },
        "after_payload": {
            "inspection_count": 2,
            "deficiency_count": 2,
            "city_slug": "oakland",
            "name": "Rose Home",
            "state_code": "CA",
        },
    }


def _area_watcher(state: str) -> dict:
    return {
        "id": "watcher-1",
        "email": "family@example.com",
        "state_code": state,
        "area_name": "Alameda County",
        "area_slug": "alameda-county",
        "source": "state_modal",
        "unsubscribe_token": "token",
        "active": True,
    }


class _DispatchConn:
    def __init__(self, run: dict, deltas: list[dict], watchers: list[dict]) -> None:
        self.run = run
        self.deltas = deltas
        self.area_watchers = watchers
        self.facility_watchers: list[dict] = []
        self.statements: list[str] = []
        self.writes: list[str] = []
        self.closed = False

    def cursor(self, row_factory: object = None) -> "_DispatchCursor":
        return _DispatchCursor(self)

    def commit(self) -> None:
        self.statements.append("COMMIT")

    def close(self) -> None:
        self.closed = True


class _DispatchCursor:
    def __init__(self, conn: _DispatchConn) -> None:
        self.conn = conn
        self.rows: list[object] = []

    def __enter__(self) -> "_DispatchCursor":
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def execute(self, sql: str, params: object = None) -> None:
        compact = " ".join(sql.split())
        lowered = compact.lower()
        self.conn.statements.append(compact)
        if lowered.startswith("update") or lowered.startswith("insert"):
            self.conn.writes.append(compact)
        if "from state_scan_runs" in lowered:
            self.rows = [self.conn.run]
        elif "state_scan_facility_deltas" in lowered:
            self.rows = list(self.conn.deltas)
        elif "from area_watchers" in lowered:
            self.rows = list(self.conn.area_watchers)
        elif "from facility_watchers" in lowered:
            self.rows = list(self.conn.facility_watchers)
        elif lowered.startswith("insert into watch_alert_deliveries"):
            self.rows = [("delivery-1",)]
        else:
            self.rows = []

    def fetchone(self) -> object:
        return self.rows[0] if self.rows else None

    def fetchall(self) -> list[object]:
        return list(self.rows)


class DispatchSendTests(unittest.TestCase):
    def setUp(self) -> None:
        self._prior = os.environ.get("CA_ALERTS_SEND")
        os.environ.pop("CA_ALERTS_SEND", None)
        self.client = FakeLoops()
        dispatch_watch_alerts._loops_client = self.client

    def tearDown(self) -> None:
        dispatch_watch_alerts._loops_client = None
        if self._prior is None:
            os.environ.pop("CA_ALERTS_SEND", None)
        else:
            os.environ["CA_ALERTS_SEND"] = self._prior

    def _run(self, state: str, *, age_days: int) -> dict:
        started = datetime.now(timezone.utc) - timedelta(days=age_days)
        return {
            "id": "scan-1",
            "state_code": state,
            "status": "completed",
            "started_at": started,
            "completed_at": started,
        }

    def _conn(self, state: str, *, age_days: int) -> _DispatchConn:
        return _DispatchConn(self._run(state, age_days=age_days), [_rose_delta()], [_area_watcher(state)])

    def _expected_area_payload(self, state: str) -> dict:
        slug = dispatch_watch_alerts.STATE_SLUGS[state]
        return {
            "to": "family@example.com",
            "template_env": "LOOPS_AREA_WATCH_CHANGE_ID",
            "data_variables": {
                "areaName": "Alameda County",
                "summary": "We found 1 public-record update in Alameda County.",
                "details": "• Rose Home: inspection record changed (+1 inspections)",
                "areaUrl": f"{dispatch_watch_alerts.SITE_URL}/{slug}",
                "unsubscribeUrl": f"{dispatch_watch_alerts.SITE_URL}/watch/area/unsubscribe/token",
            },
        }

    def _main(self, conn: _DispatchConn, *args: str) -> tuple[int, str, str]:
        stdout, stderr = StringIO(), StringIO()
        with (
            patch.object(dispatch_watch_alerts, "load_env", lambda: None),
            patch.object(dispatch_watch_alerts, "get_conn", lambda: conn),
            patch.object(sys, "argv", ["dispatch_watch_alerts.py", *args]),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = dispatch_main()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_dry_run_of_an_old_scan_writes_nothing(self) -> None:
        """--dry-run must not expire or update any row, including an 8-day-old Oregon scan."""
        conn = self._conn("OR", age_days=8)
        code, _out, _err = self._main(conn, "--scan-run-id", "scan-1", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(conn.writes, [])
        self.assertEqual(self.client.payloads, [])
        self.assertNotIn("family@example.com", _out)
        self.assertIn(redact_email("family@example.com"), _out)

    def test_an_old_non_california_scan_is_not_expired(self) -> None:
        """The Orange County catch-up and other hand re-sends still go out."""
        conn = self._conn("OR", age_days=8)
        code, _out, _err = self._main(conn, "--scan-run-id", "scan-1")
        self.assertEqual(code, 0)
        self.assertEqual(self.client.payloads, [self._expected_area_payload("OR")])
        self.assertFalse(any("alert_expired_at" in sql for sql in conn.writes))

    def test_default_switch_sends_nothing_and_switch_on_posts_the_expected_body(self) -> None:
        """main() holds California mail at the default and posts one exact body when the switch is 1."""
        held = self._conn("CA", age_days=1)
        code, out, _err = self._main(held, "--scan-run-id", "scan-1")
        self.assertEqual(code, 0)
        self.assertEqual(self.client.payloads, [])
        self.assertNotIn("family@example.com", out)
        self.assertIn("would send to f***@example.com", out)
        self.assertEqual(held.writes, [])

        os.environ["CA_ALERTS_SEND"] = "1"
        self.client.payloads.clear()
        sending = self._conn("CA", age_days=1)
        code, _out, _err = self._main(sending, "--scan-run-id", "scan-1")
        self.assertEqual(code, 0)
        self.assertEqual(self.client.payloads, [self._expected_area_payload("CA")])

    def test_an_old_saved_summary_is_scrubbed_in_the_payload(self) -> None:
        """Dispatch mails the counts and the scan's state, not the sentence saved at crawl time."""
        os.environ["CA_ALERTS_SEND"] = "1"

        def old_delta(summary: str, before_count: int, after_count: int) -> dict:
            delta = _rose_delta()
            delta["summary"] = summary
            delta["before_payload"] = {
                "inspection_count": 1,
                "deficiency_count": before_count,
                "name": "Rose Home",
            }
            delta["after_payload"] = {
                "inspection_count": 2,
                "deficiency_count": after_count,
                "name": "Rose Home",
            }
            return delta

        california = self._conn("CA", age_days=1)
        california.deltas = [
            old_delta(
                "Rose Home: inspection record changed (+1 inspections, +0 citations)",
                1,
                4,
            )
        ]
        code, _out, _err = self._main(california, "--scan-run-id", "scan-1")
        self.assertEqual(code, 0)
        self.assertEqual(len(self.client.payloads), 1)
        mailed = json.dumps(self.client.payloads[0])
        self.assertIn("+3 citations", mailed)
        self.assertNotIn("+0 citations", mailed)
        self.assertNotIn("0 citations", mailed)

        self.client.payloads.clear()
        oregon = self._conn("OR", age_days=1)
        oregon.deltas = [
            old_delta(
                "Rose Home: inspection record changed (+1 inspections, +2 citations)",
                1,
                3,
            )
        ]
        code, _out, _err = self._main(oregon, "--scan-run-id", "scan-1")
        self.assertEqual(code, 0)
        mailed = json.dumps(self.client.payloads[0])
        self.assertNotIn("citation", mailed.lower())
        self.assertIn("+1 inspections", mailed)

    def test_unverified_citation_counts_are_omitted_from_the_payload(self) -> None:
        """A saved +3 is not mailed when the counts are missing or the after count is null."""
        os.environ["CA_ALERTS_SEND"] = "1"
        saved = "Home 1: inspection record changed (+1 inspections, +3 citations)"

        def delta_without_counts() -> dict:
            delta = _rose_delta()
            delta["summary"] = saved
            delta["before_payload"] = {"inspection_count": 1, "name": "Home 1"}
            delta["after_payload"] = {"inspection_count": 2, "name": "Home 1"}
            return delta

        def delta_with_null_after() -> dict:
            delta = delta_without_counts()
            delta["before_payload"] = {
                "inspection_count": 1,
                "deficiency_count": 1,
                "name": "Home 1",
            }
            delta["after_payload"] = {
                "inspection_count": 2,
                "deficiency_count": None,
                "name": "Home 1",
            }
            return delta

        for state, build in (
            ("CA", delta_without_counts),
            ("AZ", delta_without_counts),
            ("CA", delta_with_null_after),
        ):
            self.client.payloads.clear()
            conn = self._conn(state, age_days=1)
            conn.deltas = [build()]
            code, _out, _err = self._main(conn, "--scan-run-id", "scan-1")
            self.assertEqual(code, 0, msg=state)
            self.assertEqual(len(self.client.payloads), 1, msg=state)
            mailed = json.dumps(self.client.payloads[0])
            self.assertNotIn("citation", mailed.lower(), msg=state)
            self.assertIn("+1 inspections", mailed, msg=state)

    def test_loops_401_from_main_exits_nonzero_with_a_failed_manifest(self) -> None:
        """A rejected post fails the process, names the 401, and does not count as sent."""
        os.environ["CA_ALERTS_SEND"] = "1"
        self.client.status_code = 401
        conn = self._conn("CA", age_days=1)
        code, out, err = self._main(conn, "--scan-run-id", "scan-1")
        self.assertEqual(code, 1)
        self.assertEqual(self.client.payloads, [])
        self.assertIn("Loops 401 Unauthorized", err)
        self.assertNotIn("family@example.com", err)
        self.assertNotIn("family@example.com", out)
        manifest_line = next(line for line in out.splitlines() if line.startswith("alert manifest: "))
        manifest = json.loads(Path(manifest_line.split(": ", 1)[1]).read_text())
        self.assertEqual(manifest["status"], "failed")
        self.assertEqual(manifest["counters"]["errors"], 1)
        self.assertEqual(manifest["sources"][0]["url_or_file"], "loops-failed:401")


class FacilityWatchGateTests(unittest.TestCase):
    def test_california_facility_watch_stays_unsent_unless_the_switch_is_on(self) -> None:
        """The deferred daily path uses the same pause as the Sunday sender."""
        prior_send = os.environ.pop("CA_ALERTS_SEND", None)
        prior_admin = os.environ.pop("ADMIN_ALERT_EMAIL", None)
        sent: list[str] = []

        def fake_send(**kwargs: object) -> None:
            sent.append(str(kwargs.get("to")))

        event = (
            "evt-1",
            "Rose Home changed",
            {"kind": "visit"},
            datetime.now(timezone.utc),
            "Rose Home",
            "rose-home",
            "Oakland",
            "CA",
            "fac-1",
            "oakland",
        )

        class Conn:
            def __init__(self, state: str) -> None:
                self.state = state
                self.writes: list[str] = []

            def cursor(self) -> "Conn":
                return self

            def __enter__(self) -> "Conn":
                return self

            def __exit__(self, *args: object) -> bool:
                return False

            def execute(self, sql: str, params: object = None) -> None:
                lowered = " ".join(sql.split()).lower()
                if lowered.startswith("update") or lowered.startswith("insert"):
                    self.writes.append(sql)
                self._sql = lowered

            def fetchall(self) -> list[object]:
                if "from facility_watch_events" in self._sql:
                    row = list(event)
                    row[7] = self.state
                    return [tuple(row)]
                if "from facility_watchers" in self._sql:
                    return [("family@example.com",)]
                return []

            def commit(self) -> None:
                return None

        try:
            with patch.object(facility_watch_scan, "send_watch_change_alert", fake_send):
                paused = Conn("CA")
                facility_watch_scan.send_pending_alerts(paused, dry_run=False)
                self.assertEqual(sent, [])
                self.assertEqual(paused.writes, [])

                os.environ["CA_ALERTS_SEND"] = "1"
                live = Conn("CA")
                facility_watch_scan.send_pending_alerts(live, dry_run=False)
                self.assertEqual(sent, ["family@example.com"])

                os.environ.pop("CA_ALERTS_SEND", None)
                sent.clear()
                oregon = Conn("OR")
                facility_watch_scan.send_pending_alerts(oregon, dry_run=False)
                self.assertEqual(sent, ["family@example.com"])
        finally:
            if prior_send is None:
                os.environ.pop("CA_ALERTS_SEND", None)
            else:
                os.environ["CA_ALERTS_SEND"] = prior_send
            if prior_admin is None:
                os.environ.pop("ADMIN_ALERT_EMAIL", None)
            else:
                os.environ["ADMIN_ALERT_EMAIL"] = prior_admin

    def test_facility_watch_scrubs_a_saved_citation_clause(self) -> None:
        """The deferred path uses the facility's state, not the sentence stored on the event."""
        prior_send = os.environ.get("CA_ALERTS_SEND")
        os.environ["CA_ALERTS_SEND"] = "1"
        prior_admin = os.environ.pop("ADMIN_ALERT_EMAIL", None)
        notes: list[str] = []

        def fake_send(**kwargs: object) -> None:
            notes.append(str(kwargs.get("summary")))

        event = (
            "evt-1",
            "Rose Home: inspection record changed (+1 inspections, +0 citations)",
            {"kind": "visit"},
            datetime.now(timezone.utc),
            "Rose Home",
            "rose-home",
            "Oakland",
            "CA",
            "fac-1",
            "oakland",
        )

        class Conn:
            def __init__(self, state: str, summary: str) -> None:
                self.state = state
                self.summary = summary

            def cursor(self) -> "Conn":
                return self

            def __enter__(self) -> "Conn":
                return self

            def __exit__(self, *args: object) -> bool:
                return False

            def execute(self, sql: str, params: object = None) -> None:
                self._sql = " ".join(sql.split()).lower()

            def fetchall(self) -> list[object]:
                if "from facility_watch_events" in self._sql:
                    row = list(event)
                    row[1] = self.summary
                    row[7] = self.state
                    return [tuple(row)]
                if "from facility_watchers" in self._sql:
                    return [("family@example.com",)]
                return []

            def commit(self) -> None:
                return None

        try:
            with patch.object(facility_watch_scan, "send_watch_change_alert", fake_send):
                facility_watch_scan.send_pending_alerts(Conn("CA", event[1]), dry_run=False)
                self.assertEqual(len(notes), 1)
                self.assertNotIn("citation", notes[0].lower())
                notes.clear()
                facility_watch_scan.send_pending_alerts(
                    Conn(
                        "OR",
                        "Rose Home: inspection record changed (+1 inspections, +2 citations)",
                    ),
                    dry_run=False,
                )
                self.assertNotIn("citation", notes[0].lower())
                self.assertIn("+1 inspections", notes[0])
        finally:
            if prior_send is None:
                os.environ.pop("CA_ALERTS_SEND", None)
            else:
                os.environ["CA_ALERTS_SEND"] = prior_send
            if prior_admin is None:
                os.environ.pop("ADMIN_ALERT_EMAIL", None)
            else:
                os.environ["ADMIN_ALERT_EMAIL"] = prior_admin


if __name__ == "__main__":
    unittest.main()
