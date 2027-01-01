"""MN visit dates: MDH's resolvedDate can fall long after the report is posted.

Why it matters: the visit date drives "newest inspection", the 12- and
36-month windows and each home's timeline. A complaint concluded in
February 2025 was stored as October 2026 because resolvedDate moved when
MDH closed the case, so the home looked recently investigated when it was not.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scrapers.mn_mdh_to_bundle import build_bundle, build_inspection_entry  # noqa: E402


def _entry(resolved: str | None, inserted: str | None) -> dict:
    return build_inspection_entry(
        {"resolvedDate": resolved, "insertDate": inserted, "nbr": "X1", "link": "https://example.test/X1.pdf"},
        "complaint",
    )


class MnVisitDateTest(unittest.TestCase):
    def test_resolved_before_posting_is_the_visit_date(self) -> None:
        # The usual case: the survey ends, the report posts about a month later.
        self.assertEqual(_entry("11/02/2026", "12/01/2026")["inspection_date"], "2026-11-02")

    def test_resolved_after_posting_is_capped_at_posting(self) -> None:
        # Report concluded 2025-02-18, posted 2025-03-11, resolvedDate 2026-10-28.
        e = _entry("10/28/2026", "03/11/2025")
        self.assertEqual(e["inspection_date"], "2025-03-11")
        # The raw MDH dates are kept as published.
        self.assertEqual(e["raw_data"]["resolved_date"], "2026-10-28")
        self.assertEqual(e["raw_data"]["insert_date"], "2025-03-11")

    def test_future_resolved_date_never_becomes_the_visit_date(self) -> None:
        self.assertEqual(_entry("12/21/2026", "12/17/2026")["inspection_date"], "2026-12-17")

    def test_missing_dates_fall_back(self) -> None:
        self.assertEqual(_entry(None, "12/17/2026")["inspection_date"], "2026-12-17")
        self.assertEqual(_entry("12/01/2026", None)["inspection_date"], "2026-12-01")
        self.assertEqual(_entry(None, None)["inspection_date"], "")


def _record(provider_id: str, name: str, city: str, report: str) -> dict:
    return {
        "id": provider_id,
        "providerName": name,
        "city": city,
        "inspections": [
            {"resolvedDate": "12/01/2026", "insertDate": "12/17/2026", "nbr": report,
             "link": f"https://example.test/{report}.pdf"}
        ],
        "complaints": [],
    }


class MnWrongBuildingTest(unittest.TestCase):
    """MDH has three records named Moose Lake Village Assisted Living in Moose Lake.

    Each is a different building. Only the one at 300 Talbot Drive is ALRC:510.
    """

    def _reports(self, alrc_id: int, name: str, city: str, records: list[dict]) -> list[tuple[str, str]]:
        key = "".join(c for c in name.lower() if c.isalnum()) + "|" + "".join(c for c in city.lower() if c.isalnum())
        out = build_bundle(records, {key: {"alrc_id": alrc_id}})
        return [(f["license_number"], i["source_id"]) for f in out["facilities"] for i in f["inspections"]]

    def test_only_the_homes_own_record_attaches(self) -> None:
        cases = [
            (510, "Moose Lake Village Assisted Li", "Moose Lake", "30390", ["28089", "20329"]),
            (484, "Residences at St. Anthony Assi", "St. Anthony", "30321", ["20451"]),
            (586, "Serenity Assisted Living", "Dilworth", "30526", ["29276"]),
        ]
        for alrc_id, name, city, own, others in cases:
            with self.subTest(name=name):
                records = [_record(p, name.upper(), city.upper(), f"R{p}") for p in [*others, own]]
                self.assertEqual(self._reports(alrc_id, name, city, records), [(f"ALRC:{alrc_id}", f"R{own}")])

    def test_the_same_record_still_attaches_to_another_report_card_home(self) -> None:
        # The block is on the pair. If 28089 is ever matched to its own home, its reports load.
        name, city = "Moose Lake Village Assisted Li", "Moose Lake"
        self.assertEqual(
            self._reports(55, name, city, [_record("28089", name, city, "R28089")]), [("ALRC:55", "R28089")]
        )

    def test_other_homes_sharing_a_name_are_unchanged(self) -> None:
        name, city = "Example Home", "Duluth"
        records = [_record("1", name, city, "R1"), _record("2", name, city, "R2")]
        self.assertEqual(self._reports(9, name, city, records), [("ALRC:9", "R1"), ("ALRC:9", "R2")])


if __name__ == "__main__":
    unittest.main()
