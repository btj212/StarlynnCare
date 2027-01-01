"""Texas directory and visit loader. No database."""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))
from tx_hhsc_refresh import (  # noqa: E402
    rule_text, tidy, tidy_name,
    REFRESH, changed_fields, load_rules, parse_violations, plan_directory, severity_and_scope, six, visit_rows,
)


def home(**kw):
    base = {k: None for k in REFRESH}
    base.update(id="a", name="Old Name", license_number="100001", tx_facility_id="000011", tx_alzheimer_certified=False, license_status="LICENSED",
                serves_memory_care=False, memory_care_designation=None, care_category="alf_general",
                memory_care_disclosure_filed=False, memory_care_disclosure_source=None)
    return {**base, **kw}


def visit(**kw):
    base = {"STATEID": "000011", "EVENTID": "EV1", "EXIT_DATE": "2026-10-30", "VisitType": "Health",
            "Investigation": "Yes", "StateViolations": "P-1861 s/s: D, P-2293 s/s: J, P-0016 s/s: 0"}
    return {**base, **kw}


class Letters(unittest.TestCase):
    def test_state_matrix(self):
        self.assertEqual(severity_and_scope("A"), (1, "isolated"))
        self.assertEqual(severity_and_scope("F"), (2, "widespread"))
        self.assertEqual(severity_and_scope("H"), (3, "pattern"))
        self.assertEqual(severity_and_scope("L"), (4, "widespread"))

    def test_zero_is_not_a_level(self):
        self.assertEqual(severity_and_scope("0"), (None, None))

    def test_none_cited(self):
        self.assertEqual(parse_violations("(none)"), [])


class Matching(unittest.TestCase):
    def test_relicensed_home_keeps_its_row_and_takes_the_new_name(self):
        row = home(license_number="200002", name="New Name")
        plan = plan_directory([row], [home()])
        self.assertEqual((len(plan["update"]), len(plan["insert"]), len(plan["gone"])), (1, 0, 0))
        self.assertEqual(changed_fields(row, home())["name"], "New Name")

    def test_same_license_keeps_the_stored_name(self):
        self.assertNotIn("name", changed_fields(home(name="Renamed", beds=9), home(beds=8)))

    def test_missing_home_is_gone_and_new_home_is_inserted(self):
        plan = plan_directory([home(license_number="300003", tx_facility_id="000033")], [home()])
        self.assertEqual((len(plan["insert"]), len(plan["gone"])), (1, 1))

    def test_an_id_on_two_homes_is_not_guessed(self):
        plan = plan_directory([home(license_number="9")], [home(), home(id="b", license_number="100002")])
        self.assertEqual((len(plan["conflict"]), len(plan["update"]), len(plan["gone"])), (1, 0, 0))

    def test_a_closed_home_is_not_closed_again(self):
        self.assertEqual(plan_directory([], [home(license_status="CLOSED")])["gone"], [])

    def test_a_blank_id_matches_nothing(self):
        plan = plan_directory([home(license_number="9", tx_facility_id="")], [home(tx_facility_id="")])
        self.assertEqual(len(plan["insert"]), 1)

    def test_certificate_fields_follow_the_certificate(self):
        row = home(tx_alzheimer_certified=True, serves_memory_care=True, care_category="alf_memory_care")
        self.assertTrue(changed_fields(row, home())["serves_memory_care"])
        self.assertNotIn("serves_memory_care", changed_fields(home(beds=3), home(serves_memory_care=True)))


class Visits(unittest.TestCase):
    def rows(self, visits, known=(), other=()):
        return visit_rows(visits, {"000011": "a"}, set(known), set(other), "t", load_rules())

    def test_counts_every_citation_and_invents_no_text(self):
        insp, defs, tally = self.rows([visit()])
        self.assertEqual(insp[0][5], 3)
        self.assertEqual([d[4] for d in defs], [2, 4, None])
        self.assertEqual([d[9] for d in defs], [False, True, False])
        self.assertEqual([d[7] for d in defs], ["D", "J", None])
        self.assertEqual(tally["to load"], 1)
        self.assertEqual(defs[0][8], "Enough staff to supervise and care for residents (26 TAC §553.253(c)(3)(E))")

    def test_old_rule_numbers_get_no_text(self):
        _, defs, _ = self.rows([visit(EXIT_DATE="2022-05-01")])
        self.assertEqual({d[8] for d in defs}, {None})

    def test_skips_loaded_unknown_and_same_day_visits(self):
        _, _, tally = self.rows(
            [visit(), visit(EVENTID="EV2"), visit(EVENTID="EV3", STATEID="000099"), visit(EVENTID="EV4", STATEID="")],
            known=["tx-fvh:EV1"], other=[("a", "2026-10-30")])
        self.assertEqual(tally["to load"], 0)
        self.assertEqual(sum(v for k, v in tally.items() if k != "citations to load"), 4)


class RuleText(unittest.TestCase):
    def test_renumbered_and_old_events_get_no_text(self):
        rules = {"P-1948": "a", "P-2035": "b"}
        self.assertEqual(rule_text(rules, "P-1948", "2024-12-30", "2024-12-30"), "a")
        self.assertIsNone(rule_text(rules, "P-1948", "2024-12-31", "2024-12-31"))
        self.assertEqual(rule_text(rules, "P-2035", "2025-02-01", "2025-02-01"), "b")
        self.assertIsNone(rule_text(rules, "P-2035", "2024-01-17", "2022-06-01"))

    def test_unreadable_violations_stop_the_load(self):
        with self.assertRaises(ValueError):
            parse_violations("P-1861 s/s: Q")
        with self.assertRaises(ValueError):
            parse_violations("see report")


class Ids(unittest.TestCase):
    def test_tidy_drops_invisible_characters(self):
        self.assertEqual(tidy("Mckinney\u200e"), "Mckinney")
        self.assertIsNone(tidy(None))
        self.assertEqual(tidy_name("Sage Oak Viii, Llc"), "Sage Oak VIII, Llc")

    def test_six_digits(self):
        self.assertEqual(six("821.0"), "000821")
        self.assertEqual(six(None), "")



if __name__ == "__main__":
    unittest.main()
