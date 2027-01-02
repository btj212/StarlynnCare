#!/usr/bin/env python3
"""Compliance flags follow the letter, and a second run with the same letters changes nothing."""

from __future__ import annotations

import json
import sys
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import unquote

SCRAPERS = Path(__file__).resolve().parents[1] / "scrapers"
if str(SCRAPERS) not in sys.path:
    sys.path.insert(0, str(SCRAPERS))

from compliance.classify import (  # noqa: E402
    SourceDoc,
    build_diff,
    classify_documents,
)
from wa_forms_links import parse_forms_links  # noqa: E402

FIXTURES = SCRAPERS / "fixtures" / "compliance"
AS_OF = date(2026, 10, 27)
AS_OF_2027 = date(2027, 1, 1)
BANNED_BANNER = ("best", "top-rated", "does not offer memory care")


def load_home(license_number: str) -> list[SourceDoc]:
    manifest = json.loads((FIXTURES / "manifest.json").read_text())
    docs = []
    for row in manifest:
        if row["license"] != license_number:
            continue
        docs.append(
            SourceDoc(
                filename=row["filename"],
                text=(FIXTURES / row["text_file"]).read_text(),
                url=row["url"],
                doc_type=row["doc_type"],
                posted_month=row["posted_month"],
            )
        )
    return docs


class ComplianceFlagTests(unittest.TestCase):
    def test_relative_dshs_links_keep_their_category_and_month(self) -> None:
        """The forms page posts relative links. An absolute-only match used to find nothing."""
        html = (
            '<a href="/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement letters/2026/Rev SP.pdf">'
            "09/2026 - Enforcement Letters</a>"
        )
        links = parse_forms_links(
            html,
            "https://fortress.wa.gov/dshs/adsaapps/lookup/AFHForms.aspx?Lic=756400",
        )
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].doc_type, "enforcement_letter")
        self.assertEqual(links[0].posted_month, "2026-09")
        self.assertIn("enforcement%20letters", links[0].url)
        self.assertTrue(links[0].url.startswith("https://fortress.wa.gov/"))

    def test_an_apostrophe_in_the_filename_stays_in_the_path(self) -> None:
        """DSHS writes an apostrophe as &#39;. Treating # as a fragment dropped the file."""
        html = (
            '<a href="/dshs/adsaapps/lookup/RCSForms/AF/754275/inspections/2024/R Aysha&#39;s.pdf">'
            "04/2024 - Inspections</a>"
        )
        links = parse_forms_links(
            html,
            "https://fortress.wa.gov/dshs/adsaapps/lookup/AFHForms.aspx?Lic=754275",
        )
        self.assertEqual(len(links), 1)
        self.assertIn("%27", links[0].url)
        self.assertNotIn("%26", links[0].url)
        self.assertTrue(links[0].url.lower().endswith(".pdf"))

    def test_beacons_of_hope_revocation_stays_tier_1(self) -> None:
        """License 756400 was revoked and stop-placed. Returned mail is not a lift."""
        result = classify_documents(load_home("756400"), as_of=AS_OF)
        self.assertEqual(result.tier, 1)
        self.assertIn("revocation", result.open_actions)
        self.assertIn("stop_placement", result.open_actions)
        self.assertIsNotNone(result.banner_text)
        assert result.banner_text is not None
        self.assertIn("2026-09-15", result.banner_text)
        self.assertIn("2026-10-22", result.banner_text)
        self.assertNotIn("Stop Placement order on 2026-10-22", result.banner_text)
        self.assertIn("As of 2026-10-27", result.banner_text)

    def test_beacons_of_hope_one_lift_is_tier_2(self) -> None:
        """License 755245's stop placement and conditions were lifted. It is not Tier 1."""
        result = classify_documents(load_home("755245"), as_of=AS_OF)
        self.assertEqual(result.tier, 2)
        self.assertEqual(result.open_actions, [])
        assert result.banner_text is not None
        self.assertIn("2025-07-14", result.banner_text)
        self.assertIn("2025-11-12", result.banner_text)
        self.assertIn("lifted", result.banner_text)

    def test_beatrice_lift_is_tier_2(self) -> None:
        """License 753541's continued stop placement and conditions were lifted."""
        result = classify_documents(load_home("753541"), as_of=AS_OF)
        self.assertEqual(result.tier, 2)
        self.assertNotIn("stop_placement", result.open_actions)
        self.assertNotIn("conditions", result.open_actions)
        assert result.banner_text is not None
        self.assertIn("2026-10-14", result.banner_text)

    def test_clean_reports_and_boilerplate_are_not_flags(self) -> None:
        """A clean visit, a not-cited report, and a disclosure form do not flag the home."""
        docs = [
            SourceDoc(
                filename="Inspection.pdf",
                text="Inspection completed. No deficiencies were cited. The home was not cited.",
                url="https://example.test/clean.pdf",
                doc_type="inspection",
                posted_month="2026-01",
            ),
            SourceDoc(
                filename="Disclosure of Services.pdf",
                text="Disclosure of Services. The home provides the following services.",
                url="https://example.test/disclosure.pdf",
                doc_type="inspection",
                posted_month="2026-02",
            ),
        ]
        result = classify_documents(docs, as_of=AS_OF)
        self.assertEqual(result.tier, 0)
        self.assertIsNone(result.banner_text)

    def test_one_cited_report_is_tier_3(self) -> None:
        """One statement of deficiencies in the last three years is an info line, not a banner tier."""
        docs = [
            SourceDoc(
                filename="R Home Inspection.pdf",
                text="Statement of Deficiencies dated March 2, 2026. The home failed to keep a record.",
                url="https://example.test/sod.pdf",
                doc_type="inspection",
                posted_month="2026-03",
            )
        ]
        result = classify_documents(docs, as_of=AS_OF)
        self.assertEqual(result.tier, 3)
        assert result.banner_text is not None
        self.assertNotIn("families may want to ask", result.banner_text)

    def test_a_second_run_with_the_same_letters_reports_no_changes(self) -> None:
        """The weekly diff is empty when the state has not posted anything new."""
        result = classify_documents(load_home("756400"), as_of=AS_OF)
        snapshot = {
            "home-1": {"tier": result.tier, "docs": result.docs, "name": "Beacons of Hope"}
        }
        diff = build_diff(snapshot, snapshot)
        self.assertEqual(diff["new_flags"], [])
        self.assertEqual(diff["lifted_flags"], [])
        self.assertEqual(diff["tier_changes"], [])

        lifted = classify_documents(load_home("755245"), as_of=AS_OF)
        changed = build_diff(
            snapshot,
            {"home-1": {"tier": lifted.tier, "docs": lifted.docs, "name": "Beacons of Hope"}},
        )
        self.assertEqual(changed["tier_changes"][0]["from"], 1)
        self.assertEqual(changed["tier_changes"][0]["to"], 2)
        self.assertEqual(len(changed["lifted_flags"]), 1)
        self.assertEqual(changed["new_flags"], [])

    def _assert_banner_copy(self, banner: str | None) -> None:
        self.assertIsNotNone(banner)
        assert banner is not None
        lowered = banner.lower()
        for phrase in BANNED_BANNER:
            self.assertNotIn(phrase, lowered)
        self.assertNotIn("and was lifted", banner)
        self.assertNotRegex(banner, r"order on \d{4}-\d{2}-\d{2} and was lifted")
        sentences = banner.split(" Source:", 1)[0].split(". ")
        for sentence in sentences:
            self.assertTrue(sentence[:1].isupper(), sentence)

    def test_bella_serene_superseded_conditions_are_tier_2(self) -> None:
        """License 756680: Oct 27 letter superseded conditions with civil fines. Tier 2, not active conditions."""
        result = classify_documents(load_home("756680"), as_of=AS_OF_2027)
        self.assertEqual(result.tier, 2)
        self.assertNotIn("conditions", result.open_actions)
        self.assertNotIn("stop_placement", result.open_actions)
        conditions = [doc for doc in result.docs if doc["type"] == "conditions"]
        self.assertEqual(len(conditions), 1)
        self.assertIsNotNone(conditions[0]["lifted_by"])
        self.assertIn("Superseding Cond", unquote(conditions[0]["lifted_by"] or ""))
        self._assert_banner_copy(result.banner_text)
        assert result.banner_text is not None
        self.assertIn("superseded those conditions with civil fines", result.banner_text)
        self.assertIn("superseding letter:", result.banner_text)
        self.assertNotIn("lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP", result.banner_text)
        self.assertIn("2026-08-21", result.banner_text)
        self.assertIn("2026-10-27", result.banner_text)
        self.assertNotIn("placed conditions on the license on 2026-08-21. Source:", result.banner_text)
        stop = [doc for doc in result.docs if doc["type"] == "stop_placement"]
        self.assertEqual(len(stop), 1)
        self.assertEqual(stop[0]["date"], "2026-08-21")
        self.assertIn("Stop Placement order on 2026-08-21", result.banner_text)
        self.assertNotIn("Stop Placement order on 2026-10-27", result.banner_text)
        self.assertIn(
            "Washington DSHS issued a Stop Placement order on 2026-08-21. "
            "That order was lifted effective 2026-11-05 (letter dated 2026-11-17).",
            result.banner_text,
        )
        self.assertNotIn("and was lifted", result.banner_text)
        self.assertNotIn("and lifted effective", result.banner_text)
        self.assertNotIn("3 civil fines", result.banner_text)
        self.assertNotIn("5 civil fines", result.banner_text)
        self.assertNotIn("a civil fine", result.banner_text)
        self.assertNotRegex(result.banner_text, r"\d+ civil fines")
        self.assertIn("imposed civil fines on 2025-11-14 and 2026-10-27", result.banner_text)
        self.assertNotIn(", and ", result.banner_text)
        self.assertNotIn("and a later letter", result.banner_text)

    def test_beacons_stop_placement_uses_september_15_letter(self) -> None:
        """License 756400: Stop Placement is dated from the Sep 15 letter, not May 29 or the Oct 22 re-mail."""
        result = classify_documents(load_home("756400"), as_of=AS_OF_2027)
        self.assertEqual(result.tier, 1)
        stop = [doc for doc in result.docs if doc["type"] == "stop_placement"]
        self.assertEqual(len(stop), 1)
        self.assertEqual(stop[0]["date"], "2026-09-15")
        self.assertIn("Rev SP", unquote(stop[0]["url"]))
        self.assertNotIn("Returned Mail", unquote(stop[0]["url"]))
        self._assert_banner_copy(result.banner_text)
        assert result.banner_text is not None
        self.assertIn("Stop Placement order on 2026-09-15", result.banner_text)
        self.assertNotIn("Stop Placement order on 2026-05-29", result.banner_text)
        self.assertNotIn("Stop Placement order on 2026-10-22", result.banner_text)
        self.assertIn("mailed that notice again on 2026-10-22", result.banner_text)
        self.assertNotIn(", and ", result.banner_text)

    def test_blessed_shades_stop_placement_reads_october_7(self) -> None:
        """License 755287: Stop Placement is dated from the Oct 7 letter, not the Nov 19 returned-mail notice."""
        result = classify_documents(load_home("755287"), as_of=AS_OF_2027)
        self.assertEqual(result.tier, 1)
        stop = [doc for doc in result.docs if doc["type"] == "stop_placement"]
        self.assertEqual(len(stop), 1)
        self.assertEqual(stop[0]["date"], "2026-10-07")
        self.assertNotIn("Returned Mail", unquote(stop[0]["url"]))
        self._assert_banner_copy(result.banner_text)
        assert result.banner_text is not None
        self.assertIn("Stop Placement order on 2026-10-07", result.banner_text)
        self.assertNotIn("Stop Placement order on 2026-11-19", result.banner_text)

    def test_active_conditions_stay_active_without_a_superseding_letter(self) -> None:
        """A conditions letter with no later lift or supersede stays an active Tier 1 condition."""
        docs = [
            doc
            for doc in load_home("756680")
            if "Notice of Cond" in doc.filename or "SP and Cond" in doc.filename
        ]
        self.assertGreaterEqual(len(docs), 1)
        result = classify_documents(docs, as_of=AS_OF_2027)
        self.assertEqual(result.tier, 1)
        self.assertIn("conditions", result.open_actions)
        conditions = [doc for doc in result.docs if doc["type"] == "conditions"]
        self.assertEqual(len(conditions), 1)
        self.assertIsNone(conditions[0]["lifted_by"])
        self._assert_banner_copy(result.banner_text)
        assert result.banner_text is not None
        self.assertIn("placed conditions on the license on 2026-08-21", result.banner_text)
        self.assertNotIn("superseded", result.banner_text)

    def test_rescission_letter_does_not_become_the_stop_placement_date(self) -> None:
        """License 757168: a later rescission letter is not the current Stop Placement letter."""
        result = classify_documents(load_home("757168"), as_of=AS_OF_2027)
        stop = [doc for doc in result.docs if doc["type"] == "stop_placement"]
        self.assertEqual(len(stop), 1)
        self.assertEqual(stop[0]["date"], "2025-08-01")
        self.assertNotIn("Recission", unquote(stop[0]["url"]))
        self.assertNotIn("Rescission", unquote(stop[0]["url"]))
        assert result.banner_text is not None
        self.assertNotIn("Stop Placement order on 2026-03-30", result.banner_text)

    def test_lifted_stop_placement_reads_as_lifted_with_its_lift_date(self) -> None:
        """License 755245: a lifted Stop Placement is past, dated, and not an open action."""
        result = classify_documents(load_home("755245"), as_of=AS_OF)
        self.assertEqual(result.tier, 2)
        self.assertNotIn("stop_placement", result.open_actions)
        stop = [doc for doc in result.docs if doc["type"] == "stop_placement"]
        self.assertEqual(len(stop), 1)
        self.assertEqual(stop[0]["date"], "2025-07-14")
        self.assertIsNotNone(stop[0]["lifted_by"])
        self._assert_banner_copy(result.banner_text)
        assert result.banner_text is not None
        self.assertIn(
            "Washington DSHS issued a Stop Placement order on 2025-07-14. "
            "That order was lifted effective 2025-08-28 (letter dated 2025-11-12).",
            result.banner_text,
        )
        self.assertNotIn("and was lifted", result.banner_text)

    def test_best_comfort_keeps_february_17_order_date(self) -> None:
        """License 758114: the February 19 letter re-certified the February 17 order. The date stays 2026-02-17."""
        result = classify_documents(load_home("758114"), as_of=AS_OF_2027)
        self.assertEqual(result.tier, 2)
        stop = [doc for doc in result.docs if doc["type"] == "stop_placement"]
        conditions = [doc for doc in result.docs if doc["type"] == "conditions"]
        self.assertEqual(len(stop), 1)
        self.assertEqual(stop[0]["date"], "2026-02-17")
        self.assertEqual(conditions[0]["date"], "2026-02-17")
        self.assertNotIn("Amended", unquote(stop[0]["url"]))
        assert result.banner_text is not None
        sentences = result.banner_text.split(" Source:", 1)[0].lower()
        for phrase in BANNED_BANNER:
            self.assertNotIn(phrase, sentences)
        self.assertIn("Stop Placement order on 2026-02-17", result.banner_text)
        self.assertNotIn("Stop Placement order on 2026-02-19", result.banner_text)
        self.assertIn(
            "Washington DSHS issued a Stop Placement order on 2026-02-17. "
            "That order was lifted effective 2026-03-23 (letter dated 2026-04-03).",
            result.banner_text,
        )
        self.assertIn(
            "Washington DSHS placed conditions on the license on 2026-02-17. "
            "Those conditions were lifted effective 2026-03-23 (letter dated 2026-04-03).",
            result.banner_text,
        )
        self.assertNotIn("and was lifted", result.banner_text)
        self.assertNotIn("and lifted effective", result.banner_text)
        self.assertNotIn(", and ", result.banner_text)

    def test_lift_without_a_parsed_effective_date_says_was_lifted_on(self) -> None:
        """Licenses 2497 and 2481: a lift with no parsed effective date is its own sentence."""
        for license_number, imposed, lifted in (
            ("2497", "2024-03-04", "2024-04-16"),
            ("2481", "2024-02-27", "2024-04-16"),
        ):
            result = classify_documents(load_home(license_number), as_of=AS_OF_2027)
            assert result.banner_text is not None
            self.assertIn(
                f"Washington DSHS issued a Stop Placement order on {imposed}. "
                f"That order was lifted on {lifted}.",
                result.banner_text,
            )
            self.assertNotIn("and was lifted", result.banner_text)
            self.assertNotIn("and lifted on ", result.banner_text)
            self._assert_banner_copy(result.banner_text)

    def test_conditions_lift_without_an_effective_date_is_its_own_sentence(self) -> None:
        """A conditions lift with no effective date says those conditions were lifted on the letter date."""
        docs = [
            SourceDoc(
                filename="Example Home 1000 Cond CD 1 1 1 26.pdf",
                text=(
                    "January 15, 2026\n"
                    "IMPOSITION OF CONDITIONS ON A LICENSE\n"
                    "Dear Licensee:\n"
                    "Conditions are imposed.\n"
                ),
                url="https://example.test/cond.pdf",
                doc_type="enforcement_letter",
            ),
            SourceDoc(
                filename="Example Home 1000 Lift Cond CD 1 1 1 26.pdf",
                text=(
                    "March 2, 2026\n"
                    "LIFT CONDITIONS ON A LICENSE\n"
                    "Dear Licensee:\n"
                    "The conditions are lifted.\n"
                ),
                url="https://example.test/lift-cond.pdf",
                doc_type="enforcement_letter",
            ),
        ]
        result = classify_documents(docs, as_of=AS_OF_2027)
        assert result.banner_text is not None
        self.assertIn(
            "Washington DSHS placed conditions on the license on 2026-01-15. "
            "Those conditions were lifted on 2026-03-02.",
            result.banner_text,
        )
        self.assertNotIn("and was lifted", result.banner_text)
        self._assert_banner_copy(result.banner_text)

    def test_one_fine_letter_reads_as_a_civil_fine(self) -> None:
        """Licenses 1577 and 755689: each letter is one imposition of a civil fine."""
        for license_number, when in (("1577", "2025-08-07"), ("755689", "2025-02-25")):
            result = classify_documents(load_home(license_number), as_of=AS_OF_2027)
            self.assertEqual(result.tier, 3)
            assert result.banner_text is not None
            self.assertIn(f"imposed a civil fine on {when}", result.banner_text)
            self.assertNotIn("imposed civil fines", result.banner_text)
            self.assertNotRegex(result.banner_text, r"\d+ civil fines")

    def test_one_letter_with_several_fines_reads_as_civil_fines(self) -> None:
        """License 2596: the May 6, 2025 letter is headed IMPOSITION OF CIVIL FINES and lists two fines."""
        result = classify_documents(load_home("2596"), as_of=AS_OF_2027)
        assert result.banner_text is not None
        self.assertIn("imposed civil fines on 2025-05-06", result.banner_text)
        self.assertNotIn("imposed a civil fine", result.banner_text)
        self.assertNotRegex(result.banner_text, r"\d+ civil fines")
        self._assert_banner_copy(result.banner_text)

    def test_unclear_fine_letter_uses_neutral_wording(self) -> None:
        """A fine letter that does not say whether it imposed one fine or several uses neutral wording."""
        docs = [
            SourceDoc(
                filename="Example Home 1000 CF CD 1 1 26.pdf",
                text=(
                    "April 9, 2026\n"
                    "NOTICE OF ENFORCEMENT\n"
                    "Dear Licensee:\n"
                    "This letter concerns a civil fine.\n"
                ),
                url="https://example.test/unclear-cf.pdf",
                doc_type="enforcement_letter",
            )
        ]
        result = classify_documents(docs, as_of=AS_OF_2027)
        assert result.banner_text is not None
        self.assertIn("sent a civil-fine notice on 2026-04-09", result.banner_text)
        self.assertNotIn("imposed a civil fine", result.banner_text)
        self.assertNotIn("imposed civil fines", result.banner_text)
        self.assertNotRegex(result.banner_text, r"\d+ civil fines")
        self._assert_banner_copy(result.banner_text)

    def test_more_than_one_fine_letter_reads_as_civil_fines(self) -> None:
        """License 756680 has two fine letters, so the banner says civil fines and prints no count."""
        result = classify_documents(load_home("756680"), as_of=AS_OF_2027)
        assert result.banner_text is not None
        self.assertIn("imposed civil fines on 2025-11-14 and 2026-10-27", result.banner_text)
        self.assertNotIn("imposed a civil fine", result.banner_text)
        self.assertNotRegex(result.banner_text, r"\d+ civil fines")

    def test_fine_date_list_drops_a_repeated_date(self) -> None:
        """License 2497 has two fine letters dated 2024-05-21. The banner lists that date once."""
        result = classify_documents(load_home("2497"), as_of=AS_OF_2027)
        assert result.banner_text is not None
        self.assertIn("2024-05-21", result.banner_text)
        self.assertNotIn("2024-05-21, 2024-05-21", result.banner_text)
        dates = [
            doc["date"]
            for doc in result.docs
            if doc["type"] == "civil_fine"
        ]
        self.assertEqual(dates, sorted(dates))

    def test_rescinded_fine_is_omitted_and_the_other_fine_stays(self) -> None:
        """Licenses 2227 and 2536: a rescission drops only the fine it names."""
        hampton = classify_documents(load_home("2227"), as_of=AS_OF_2027)
        assert hampton.banner_text is not None
        self.assertNotIn("2026-05-28", hampton.banner_text)
        self.assertIn("2026-10-27", hampton.banner_text)
        self.assertIn("imposed a civil fine on 2026-10-27", hampton.banner_text)
        hampton_fines = [doc for doc in hampton.docs if doc["type"] == "civil_fine"]
        self.assertEqual([doc["date"] for doc in hampton_fines], ["2026-10-27"])

        rivers = classify_documents(load_home("2536"), as_of=AS_OF_2027)
        assert rivers.banner_text is not None
        self.assertNotIn("2025-07-23", rivers.banner_text)
        self.assertIn("imposed civil fines on 2025-04-14 and 2025-06-10", rivers.banner_text)
        rivers_fines = [doc for doc in rivers.docs if doc["type"] == "civil_fine"]
        self.assertEqual([doc["date"] for doc in rivers_fines], ["2025-04-14", "2025-06-10"])


if __name__ == "__main__":
    unittest.main()
