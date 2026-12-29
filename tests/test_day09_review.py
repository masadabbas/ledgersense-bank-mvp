import json
import unittest
from unittest.mock import patch

from ledgersense import day09_review as review


class Day09ReviewTests(unittest.TestCase):
    def setUp(self):
        self.rows = review.read_cases()

    def test_frozen_evidence(self):
        report = review.verify()
        evidence = review.MANIFEST.with_name("09D-results.json")
        self.assertEqual(report, json.loads(evidence.read_text(encoding="utf8")))
        self.assertEqual(report["training"], "HOLD")
        self.assertEqual(report["eligible_new_rows"], 0)
        self.assertEqual(report["approved_chart_mappings"], 0)
        self.assertEqual(report["day09d_rows"], 120)
        self.assertEqual(len(report["text_families"]), 17)
        self.assertEqual(report["probes"]["shared_support"],
                         dict(fuel=4, public_transport=4, utilities=4))
        self.assertEqual(report["probes"]["unknown_required"], 56)
        self.assertEqual(report["probes"]["outside_label_set"], 52)

    def test_reject_mislabelling_and_bad_amounts(self):
        a = self.rows[0]
        for field, bad in (("pence", "1.00"), ("pence", "-20"), ("pence", "0"),
                           ("direction", "credit"), ("origin", "public"), ("head", "001"),
                           ("training", "true"), ("family", "suspense"), ("split", "train")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                review.audit([dict(a, **{field: bad}), *self.rows[1:]])

    def test_no_duplicate_or_legacy_leakage(self):
        a, b = self.rows[:2]
        for merchant, desc in ((a["merchant"], a["description"]),
                               (b["merchant"], a["description"].replace(a["merchant"], b["merchant"]) + " 0099"),
                               ("MEREVOLT", "MEREVOLT OTHER DD"),
                               ("SHELL", "SHELL IPSWICH")):
            with self.subTest(desc=desc), self.assertRaises(ValueError):
                review.audit([a, dict(b, merchant=merchant, description=desc), *self.rows[2:]])

    def test_legacy_text_hidden_behind_a_different_vendor(self):
        for desc in ("BAYEMBER DD MEREVOLT GAS BILL", "BAYEMBER SHELL IPSWICH"):
            with self.subTest(desc=desc), self.assertRaisesRegex(ValueError, "overlapping"):
                review.audit([self.rows[0], dict(self.rows[1], description=desc), *self.rows[2:]])

    def test_shared_labels_apply_to_explicit_cases_only(self):
        self.assertIsNone(review.target(dict(self.rows[0], id="unreviewed")))

    def test_missing_family_and_reversal(self):
        for case in ("credit", "ambiguous", "context"):
            with self.subTest(case=case), self.assertRaises(ValueError):
                review.audit([r for r in self.rows if r["case"] != case])

    def test_same_vendor_multiple_purposes_and_credit(self):
        phone = [r for r in self.rows if r["family"] == "telecom"]
        self.assertEqual(len(phone), 6)
        self.assertIn("HANDSET", next(r for r in phone if r["case"] == "ambiguous")["description"])
        self.assertTrue(any(r["merchant"] == phone[0]["merchant"] for r in phone[1:]))
        for r in self.rows:
            if r["direction"] == "credit" or r["case"] in ("ambiguous", "context"):
                self.assertEqual(review.target(r), "UNKNOWN")

    def test_unsupported_categories_are_not_scored_as_correct(self):
        class AlwaysFuel:
            def predict(self, description):
                return "fuel", "example"

        result = review.probe(self.rows, AlwaysFuel(), "fuel")
        self.assertEqual(result["console"]["shared"]["accuracy"], 4/12)
        self.assertEqual(result["console"]["unknown_suggestions"], 56)
        self.assertEqual(result["console"]["outside_suggestions"], 52)

    def test_frozen_data_and_missing_model_fail_closed(self):
        with patch.object(review.classifier, "load", return_value=None):
            with self.assertRaisesRegex(ValueError, "model"):
                review.verify()
        self.rows[0]["pence"] = "73125"
        with patch.object(review, "read_cases", return_value=self.rows):
            with self.assertRaisesRegex(ValueError, "manifest"):
                review.verify()
