"""Why the DHCS Assisted Living Waiver load cleans rows and refuses a short feed.

A row without a provider number cannot be tracked across loads, so it is
dropped. Names and addresses arrive with trailing spaces. A feed far shorter
than the ~1,200 homes DHCS lists means the source broke, and publishing it
would strip badges from homes still on the waiver.

Run: python3 scripts/test_ca_alw_ingest.py
"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scrapers"))

import ca_alw_ingest as ingest  # noqa: E402


class ToRecord(unittest.TestCase):
    def test_cleans_and_keeps_source(self) -> None:
        edited = datetime(2026, 3, 3, tzinfo=timezone.utc)
        row = ingest.to_record(
            {
                "Number": "1316171846",
                "Business_Name": "218TH STREET HOUSE  ",
                "Legal_Name": None,
                "Capacity_Per_PEU": 6,
                "Address": "  1234  W 218th St ",
                "City": "TORRANCE ",
                "Zip_Code": "90501",
            },
            edited,
        )
        assert row is not None
        self.assertEqual(row["business_name"], "218TH STREET HOUSE")
        self.assertEqual(row["address"], "1234 W 218th St")
        self.assertEqual(row["capacity"], 6)
        self.assertEqual(row["source_edited_at"], edited)
        self.assertTrue(row["source_url"].startswith("https://www.dhcs.ca.gov/"))
        self.assertEqual(row["row_key"], "1316171846|1234 W 218TH ST|90501")

    def test_one_operator_two_homes_stay_two_rows(self) -> None:
        a = ingest.to_record({"Number": "1083979116", "Address": "8616 BANFF VISTA DR", "Zip_Code": "95757"}, None)
        b = ingest.to_record({"Number": "1083979116", "Address": "8609 BANFF VISTA DR", "Zip_Code": "95757"}, None)
        assert a and b
        self.assertNotEqual(a["row_key"], b["row_key"])

    def test_drops_rows_without_a_provider_number(self) -> None:
        self.assertIsNone(ingest.to_record({"Number": "  ", "Business_Name": "X"}, None))

    def test_short_feed_guard(self) -> None:
        self.assertGreaterEqual(ingest.MIN_ROWS, 800)
        self.assertEqual(
            set(ingest.PUBLISHED_METHODS),
            {"address_name", "address_publishable", "name_city"},
            "an address match whose names disagree, ambiguous rows and unmatched rows never publish",
        )


if __name__ == "__main__":
    unittest.main()
