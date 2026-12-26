"""The audit must tell our misses apart from a family who has not sent the contract yet."""

from __future__ import annotations

import os
import sys
import unittest
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_customer_promises import (
    _alert_admin,
    add_business_days,
    is_our_miss,
    should_open_follow_up,
)

LOOPS_USER_AGENT = "Mozilla/5.0 (compatible; StarlynnCare/1.0; +https://www.starlynncare.com)"


def _utc(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, tzinfo=timezone.utc)


class PromiseAuditTests(unittest.TestCase):
    def test_two_business_days_skips_the_weekend(self) -> None:
        # Friday 23 Oct 2026 plus two business days is Tuesday the 27th.
        self.assertEqual(
            add_business_days(_utc(2026, 10, 23), 2).date().isoformat(),
            "2026-10-27",
        )

    def test_contract_waiting_on_the_family_is_not_our_miss(self) -> None:
        now = _utc(2026, 10, 30)
        self.assertFalse(is_our_miss("open", "requested", _utc(2026, 10, 27), now))

    def test_file_in_hand_past_the_due_date_is_our_miss(self) -> None:
        now = _utc(2026, 10, 30)
        self.assertTrue(is_our_miss("open", "file_received", _utc(2026, 10, 27), now))

    def test_already_overdue_stays_visible(self) -> None:
        self.assertTrue(is_our_miss("overdue", "asset_pending", None, _utc(2026, 10, 30)))

    def test_follow_up_opens_once(self) -> None:
        now = _utc(2026, 10, 30)
        due = _utc(2026, 10, 29)
        self.assertTrue(should_open_follow_up("fulfilled", due, now, False))
        self.assertFalse(should_open_follow_up("fulfilled", due, now, True))
        self.assertFalse(should_open_follow_up("unsubscribed", due, now, False))

    def test_admin_alert_sends_browser_user_agent(self) -> None:
        """Cloudflare in front of Loops returns 403 error 1010 for Python's default urllib agent, so the operator never sees an overdue promise."""
        captured: dict[str, urllib.request.Request] = {}

        class FakeResponse:
            def read(self) -> bytes:
                return b"{}"

            def __enter__(self) -> FakeResponse:
                return self

            def __exit__(self, *_exc: object) -> bool:
                return False

        def fake_urlopen(request: urllib.request.Request, timeout: int = 20) -> FakeResponse:
            captured["request"] = request
            return FakeResponse()

        env = {
            "LOOPS_API_KEY": "test-loops-key",
            "LOOPS_ADMIN_ALERT_ID": "test-template-id",
            "ADMIN_ALERT_EMAIL": "admin@example.invalid",
        }
        summary = {
            "newly_overdue": 1,
            "follow_ups": 0,
            "overdue": 1,
            "needs_review": 0,
            "waiting_on_family": 0,
            "failed": 0,
            "staged": 0,
        }
        now = _utc(2026, 10, 30)
        with patch.dict(os.environ, env), patch(
            "scripts.audit_customer_promises.urllib.request.urlopen",
            side_effect=fake_urlopen,
        ):
            _alert_admin(summary, now)

        request = captured["request"]
        headers = {key.lower(): value for key, value in request.header_items()}
        self.assertEqual(headers["user-agent"], LOOPS_USER_AGENT)
        self.assertEqual(headers["authorization"], "Bearer test-loops-key")
        self.assertEqual(headers["content-type"], "application/json")
        self.assertEqual(headers["idempotency-key"], "sla-admin-2026-10-30")


if __name__ == "__main__":
    unittest.main()
