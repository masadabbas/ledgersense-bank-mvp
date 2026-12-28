import unittest

from ledgersense import synthetic_review as sr


class SyntheticReviewTests(unittest.TestCase):
    def setUp(self):
        self.rows = sr.read_cases()

    def test_frozen_pack(self):
        report = sr.verify()
        self.assertEqual(report["families"], 54)
        self.assertEqual(report["training_rows"], 0)
        self.assertEqual(report["text_support"], {"train": 16, "validation": 16, "test": 16})

    def test_reject_approval_and_wrong_money(self):
        for key, value in (("head", "rent"), ("pence", True), ("pence", 12.5),
                           ("training", True), ("direction", "credit")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                sr.audit([dict(self.rows[0], **{key: value})] + self.rows[1:])

    def test_interest_and_refund_never_debit_targets(self):
        for family in ("interest_received", "refund"):
            row = next(r for r in self.rows if r["family"] == family)
            self.assertEqual(row["direction"], "credit")
            self.assertEqual(row["expected"], "UNKNOWN")
            row["expected"] = "candidate"
            with self.assertRaises(ValueError):
                sr.audit(self.rows)
            row["expected"] = "UNKNOWN"

    def test_leakage_and_duplicates(self):
        a, b = self.rows[:2]
        for changes in ({"merchant": a["merchant"]}, {"description": a["description"]},
                        {"description": a["description"].replace(a["merchant"], b["merchant"]) + " 111"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                sr.audit([a, dict(b, **changes)] + self.rows[2:])
        with self.assertRaises(ValueError):
            sr.audit(self.rows + [a])

    def test_context_twins_and_control_boundary(self):
        for family in ("transfers", "payroll", "finance", "tax_settlement",
                       "owner_or_director_financing", "capital_versus_expense"):
            twins = [r for r in self.rows if r["family"] == family]
            self.assertEqual(len(twins), 2)
            self.assertEqual(twins[0]["description"], twins[1]["description"])
            self.assertNotEqual(twins[0]["facts"], twins[1]["facts"])
        with self.assertRaises(ValueError):
            sr.audit(self.rows[:-1])
        next(r for r in self.rows if r["family"] == "depreciation")["pence"] = 99
        with self.assertRaises(ValueError):
            sr.audit(self.rows)

    def test_fingerprint_detects_changed_facts(self):
        self.rows[0]["facts"] += " Changed."
        self.assertNotEqual(sr.audit(self.rows), sr.verify())
