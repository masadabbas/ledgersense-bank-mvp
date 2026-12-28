import copy
import io
import json
import unittest
from contextlib import redirect_stdout

from ledgersense import dataset_registry as dr


class DatasetRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = dr.load_registry()
        self.matrix = dr.load_matrix()

    def test_repository_artifacts_valid_and_training_on_hold(self):
        dr.validate_registry(self.registry)
        dr.validate_matrix(self.matrix, self.registry)
        result = dr.summary(self.registry, self.matrix)
        self.assertEqual(result["sources"], 15)
        self.assertEqual(result["eligible_for_expanded_training"], 0)
        self.assertEqual(result["approved_chart_mappings"], 0)
        self.assertEqual(result["excluded"], 12)
        self.assertEqual(result["existing_baseline_only"], 1)
        self.assertEqual(result["candidate_lexicon_only"], 1)
        self.assertEqual(result["candidate_synthetic_reference_only"], 1)
        self.assertEqual(result["text_families"], 17)
        self.assertEqual(result["context_families"], 23)
        self.assertEqual(result["journal_families"], 7)
        self.assertEqual(result["hold_families"], 6)
        self.assertEqual(result["bank_families"], 1)
        self.assertEqual(result["unresolved_text_families"], 1)
        self.assertEqual(result["credit_context_only_families"], 1)
        sources = {s["id"]: s for s in self.registry["sources"]}
        self.assertEqual(sources["rasinmuhammed_us_bank_transactions"]["source_family"],
                         sources["misatadata_us_bank_transactions"]["source_family"])
        self.assertEqual(sources["rasinmuhammed_us_bank_transactions"]["mirror_of"],
                         "misatadata_us_bank_transactions")
        for source in sources.values():
            self.assertFalse(source["eligible_for_expanded_training"])
        text = {f["id"]: f for f in self.matrix["text_families"]}
        for family in ("rent", "bank_fees", "hosting", "insurance", "postage", "subscriptions",
                       "telecom", "travel", "interest_received"):
            self.assertIn(family, text)
            self.assertFalse(text[family]["approved_chart_mapping"])
        self.assertEqual(text["interest_received"]["coverage_status"], "credit_context_only")
        self.assertEqual(text["rent"]["coverage_status"], "unresolved")
        self.assertEqual(text["rent"]["evidence"], [])

    def test_dynamic_chart_routes_are_covered(self):
        from ledgersense.chart_audit import classify

        pairs = {(f["route"], f["label"]) for key, rows in self.matrix.items()
                 if key.endswith("_families") for f in rows}
        cases = [("Example account", "BANK"), ("Investments purchase", "ASSET"),
                 ("Depreciation charge", "EXPENSE"), ("Balance brought forward", "ASSET")]
        cases.extend((prefix + "Liabilities " + sign + " 1 year", "LIABILITY")
                     for prefix in ("", "Non-bill HP ") for sign in "<>")
        for name, kind in cases:
            with self.subTest(name=name):
                self.assertIn(classify(name, kind)[:2], pairs)
        self.matrix.pop("bank_families", None)
        with self.assertRaisesRegex(ValueError, "bank_families"):
            dr.validate_matrix(self.matrix, self.registry)

    def test_text_status_requires_matching_evidence(self):
        for status, source in (("hold_policy", "jalapeno_megathon_uk"),
                               ("existing_partial", "sfa_spend_2013"),
                               ("partial_multi_source", "jalapeno_megathon_uk")):
            with self.subTest(status=status), self.assertRaises(ValueError):
                entry = self.matrix["text_families"][0]
                entry["coverage_status"] = status
                entry["evidence"][0]["source"] = source
                dr.validate_matrix(self.matrix, self.registry)

    def test_registry_rejects_training_duplicate_and_license_bypass(self):
        bad = copy.deepcopy(self.registry)
        bad["sources"][0]["eligible_for_expanded_training"] = True
        with self.assertRaisesRegex(ValueError, "training"):
            dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        bad["sources"][1]["id"] = bad["sources"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate source id"):
            dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        for source in bad["sources"]:
            if source["id"] == "karthik_bank_statement_categorization":
                source["disposition"] = "candidate_lexicon_only"
        with self.assertRaisesRegex(ValueError, "candidate|licence|license"):
            dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        for source in bad["sources"]:
            if source["id"] == "mindweave_bank_transactions_uk":
                source["disposition"] = "candidate_lexicon_only"
        with self.assertRaises(ValueError):
            dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        for source in bad["sources"]:
            if source["id"] == "mindweave_bank_transactions_uk":
                source["disposition"] = "existing_baseline_only"
        with self.assertRaisesRegex(ValueError, "non-excluded source"):
            dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        for source in bad["sources"]:
            if source["id"] == "mitulshah_transaction_categorization":
                source["disposition"] = "candidate_lexicon_only"
                source["access"] = "open"
        with self.assertRaises(ValueError):
            dr.validate_registry(bad)

    def test_registry_rejects_broken_mirror_family(self):
        bad = copy.deepcopy(self.registry)
        for source in bad["sources"]:
            if source["id"] == "rasinmuhammed_us_bank_transactions":
                source["source_family"] = "separate_family"
        with self.assertRaisesRegex(ValueError, "mirror"):
            dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        for source in bad["sources"]:
            if source["id"] == "rasinmuhammed_us_bank_transactions":
                source["mirror_of"] = "missing_source"
        with self.assertRaisesRegex(ValueError, "mirror"):
            dr.validate_registry(bad)

    def test_matrix_rejects_excluded_evidence_mapping_and_missing_family(self):
        bad = copy.deepcopy(self.matrix)
        for family in bad["text_families"]:
            if family["id"] == "rent":
                family["evidence"] = [{"source": "dodatathings_us_v2",
                                       "raw_labels": ["Rent"], "observed": "fictional bypass",
                                       "caveat": "not admissible"}]
        with self.assertRaisesRegex(ValueError, "excluded source"):
            dr.validate_matrix(bad, self.registry)

        bad = copy.deepcopy(self.matrix)
        for family in bad["text_families"]:
            if family["id"] == "travel":
                family["evidence"][0]["source"] = "missing_source"
        with self.assertRaisesRegex(ValueError, "unknown evidence source"):
            dr.validate_matrix(bad, self.registry)

        bad = copy.deepcopy(self.matrix)
        bad["text_families"][0]["approved_chart_mapping"] = True
        with self.assertRaisesRegex(ValueError, "approved_chart_mapping"):
            dr.validate_matrix(bad, self.registry)

        bad = copy.deepcopy(self.matrix)
        bad["text_families"] = [f for f in bad["text_families"] if f["id"] != "interest_received"]
        with self.assertRaisesRegex(ValueError, "Text families"):
            dr.validate_matrix(bad, self.registry)

        bad = copy.deepcopy(self.matrix)
        for family in bad["text_families"]:
            if family["id"] == "telecom":
                family["coverage_status"] = "unresolved"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            dr.validate_matrix(bad, self.registry)

    def test_validator_rejects_mistyped_fields_without_crashing(self):
        for field, value in (("access", []), ("source_type", {}), ("disposition", []),
                             ("source_family", []), ("mirror_of", [])):
            bad = copy.deepcopy(self.registry)
            bad["sources"][0][field] = value
            with self.subTest(registry_field=field):
                with self.assertRaises(ValueError):
                    dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        bad["sources"][0]["license"]["commercial_training_use"] = []
        with self.assertRaises(ValueError):
            dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        bad["sources"][0]["license"]["id"] = ["CC-BY-4.0"]
        with self.assertRaises(ValueError):
            dr.validate_registry(bad)

        for value in (False, 0.0):
            bad = copy.deepcopy(self.registry)
            bad["decisions"]["new_training_sources_approved"] = value
            with self.subTest(decision_value=value):
                with self.assertRaises(ValueError):
                    dr.validate_registry(bad)

        bad = copy.deepcopy(self.registry)
        with_files = next(s for s in bad["sources"] if s.get("sample_files"))
        with_files["sample_files"][0]["bytes"] = True
        with self.assertRaises(ValueError):
            dr.validate_registry(bad)

        for field, value in (("coverage_status", []), ("day9a_priority", []),
                             ("label", [])):
            bad = copy.deepcopy(self.matrix)
            bad["text_families"][0][field] = value
            with self.subTest(matrix_field=field):
                with self.assertRaises(ValueError):
                    dr.validate_matrix(bad, self.registry)

        bad = copy.deepcopy(self.matrix)
        bad["text_families"][0]["evidence"][0]["source"] = []
        with self.assertRaises(ValueError):
            dr.validate_matrix(bad, self.registry)

        bad = copy.deepcopy(self.matrix)
        bad["text_families"][0]["rejected_analogues"] = [{
            "source": [], "raw_label": "Rent", "reason": "fictional bypass"}]
        with self.assertRaises(ValueError):
            dr.validate_matrix(bad, self.registry)

    def test_matrix_rejects_evidence_on_non_text_entries(self):
        bad = copy.deepcopy(self.matrix)
        bad["context_families"][0]["evidence"] = [{
            "source": "dodatathings_us_v2",
            "raw_labels": ["Rent"],
            "observed": "fictional bypass",
            "caveat": "not admissible",
        }]
        with self.assertRaisesRegex(ValueError, "unexpected fields: evidence"):
            dr.validate_matrix(bad, self.registry)

        bad = copy.deepcopy(self.matrix)
        bad["hold_families"][0]["rejected_analogues"] = []
        with self.assertRaisesRegex(ValueError, "unexpected fields: rejected_analogues"):
            dr.validate_matrix(bad, self.registry)

    def test_cli_prints_hold_summary(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = dr.main([])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["sources"], 15)
        self.assertEqual(result["eligible_for_expanded_training"], 0)
        self.assertFalse(result["expanded_training_approved"])


if __name__ == "__main__":
    unittest.main()
