import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "exco-data-ai")
sys.path.insert(0, os.path.join(SKILL, "tools"))

import decision  # noqa: E402
import finance  # noqa: E402


def load(name):
    with open(os.path.join(SKILL, "examples", name), encoding="utf-8") as fh:
        return json.load(fh)


def simple():
    a = {"id": "A", "name": "A", "lines": [
        {"label": "inv", "nature": "capex", "amounts": [100, 0], "source": "D"},
        {"label": "sales", "nature": "revenue", "margin_rate": 0.5, "amounts": [0, 400], "source": "A"}]}
    return {"horizon": 2, "discount_rate": {"value": 0.1, "source": "D"},
            "budget": {"status": "approved", "year1_amount": 100},
            "options": [{"id": "0", "type": "do_nothing", "lines": []}, a]}


class Finance(unittest.TestCase):
    def test_hand_computed(self):
        a = finance.analyse(simple())["options"][1]
        self.assertEqual(a["central"]["ebitda"], [0, 200])
        self.assertEqual(a["central"]["cash"], [-100, 200])
        self.assertAlmostEqual(a["central"]["npv"], -100 / 1.1 + 200 / 1.21)
        self.assertAlmostEqual(a["central"]["payback"], 1.5)
        self.assertEqual(a["central"]["cash_need"], 100)
        self.assertEqual(a["year1_gap"], 0)

    def test_downside_delays_and_raises_costs(self):
        a = finance.analyse(simple())["options"][1]["downside"]
        self.assertEqual(a["cash"], [-125, 0])
        self.assertIsNone(a["payback"])

    def test_payback_after_relapse(self):
        self.assertAlmostEqual(finance.payback([-100, 200, -300, 400]), 3.5)
        self.assertEqual(finance.payback([10, 10]), 0)

    def test_budget_not_approved(self):
        s = simple()
        s["budget"] = {"status": "not_approved"}
        self.assertEqual(finance.analyse(s)["options"][1]["year1_gap"], 100)

    def test_avoided_risk_outside_ebitda(self):
        s = simple()
        s["options"][1]["lines"].append({"label": "r", "nature": "avoided_risk", "amounts": [999, 999], "source": "A"})
        self.assertEqual(finance.analyse(s)["options"][1]["central"]["ebitda"], [0, 200])

    def test_invalid_inputs(self):
        for breaker in (
            lambda s: s["options"].pop(0),
            lambda s: s["options"][1]["lines"][0].update(source="B"),
            lambda s: s["options"][1]["lines"][0].update(amounts=[1]),
            lambda s: s["options"][1]["lines"][0].update(amounts=[-1, 0]),
            lambda s: s["options"][1]["lines"][1].pop("margin_rate"),
            lambda s: s.pop("budget"),
        ):
            s = simple()
            breaker(s)
            with self.assertRaises(finance.InputError):
                finance.analyse(s)


class Gate(unittest.TestCase):
    def setUp(self):
        self.s = load("session.json")
        self.f = finance.analyse(load("finance.json"))

    def rejections(self):
        return " ".join(decision.check(self.s, self.f)[0])

    def test_example_is_admissible(self):
        self.assertEqual(self.rejections(), "")

    def test_missing_vote(self):
        self.s["votes"].pop()
        self.assertIn("R1", self.rejections())

    def test_obligation_never_accepted_as_risk(self):
        self.s["obligations"][0]["status"] = "risk_accepted"
        self.assertIn("R2", self.rejections())

    def test_unaddressed_obligation(self):
        self.s["obligations"][0]["status"] = "unaddressed"
        self.assertIn("R3", self.rejections())

    def test_compliance_after_launch(self):
        self.s["obligations"][0]["compliance_date"] = "2027-06-01"
        self.assertIn("R4", self.rejections())

    def test_delay_allowed_until_legal_deadline(self):
        self.s["obligations"][0].update(compliance_date="2027-06-01", legal_deadline="2027-12-02")
        self.assertEqual(self.rejections(), "")

    def test_to_verify_forbids_plain_go(self):
        self.s["obligations"][0]["status"] = "to_verify"
        self.s["decision"].update(verdict="GO")
        self.assertIn("R5", self.rejections())

    def test_obligation_veto_even_with_reason(self):
        self.s["votes"][3].update(positions={"A": "AGAINST"}, obligation_vetoes=["A"])
        self.s["decision"]["overrides"] = [{"role": "CISO", "reason": "urgent"}]
        self.assertIn("R7", self.rejections())

    def test_against_overridden_with_reason(self):
        self.s["votes"][1]["positions"]["A"] = "AGAINST"
        self.assertIn("R8", self.rejections())
        self.s["decision"]["overrides"] = [{"role": "CIO", "reason": "reduced scope"}]
        self.assertEqual(self.rejections(), "")

    def test_against_on_another_option_does_not_block(self):
        self.s["votes"][0].update(positions={"A": "FOR_IF", "B": "AGAINST"}, obligation_vetoes=["B"])
        self.assertEqual(self.rejections(), "")

    def test_missing_position_on_chosen_option(self):
        self.s["votes"][0]["positions"] = {"B": "FOR"}
        self.assertIn("R1", self.rejections())

    def test_short_and_long_term_required(self):
        self.s["decision"]["commitment"].pop("long_term")
        self.assertIn("R14", self.rejections())

    def test_budget(self):
        self.s["decision"]["conditions"][0]["origin"] = ["CFO"]
        self.assertIn("R11", self.rejections())

    def test_forgotten_seat_condition(self):
        self.s["decision"]["conditions"].pop()
        self.assertIn("R10", self.rejections())

    def test_group(self):
        self.s["group"] = True
        self.assertIn("R12", self.rejections())

    def test_defer_admissible_with_open_obligation(self):
        self.s["obligations"][0]["status"] = "unaddressed"
        self.s["decision"].update(verdict="DEFER", conditions=[], launch_date=None)
        self.assertEqual(self.rejections(), "")

    def test_rejected_sheet_is_marked(self):
        s = copy.deepcopy(self.s)
        s["votes"].pop()
        rejections, warnings = decision.check(s, self.f)
        self.assertIn("DRAFT REJECTED", decision.sheet(s, rejections, warnings, self.f))


if __name__ == "__main__":
    unittest.main()
