import unittest
import json
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from ledgersense.baseline import clean, audit, keyword, freeze, run, SAMPLE


class AuditTests(unittest.TestCase):
    def test_basics(self):
        self.assertEqual(keyword(clean("DD DEMO WATER 00031")), "utilities")
        self.assertEqual(keyword("ambiguous ltd"), "UNKNOWN")
        self.assertEqual(keyword("water petrol"), "UNKNOWN")

    def test_reject_unverified(self):
        with self.assertRaises(ValueError):
            freeze([], source="unverified")
        with TemporaryDirectory() as tmp:
            bad = Path(tmp)/"bad.csv"
            bad.write_bytes(SAMPLE.read_bytes()+b"x")
            with self.assertRaises(ValueError):
                run(bad)

    def test_fictional_gaps_stay_out(self):
        with SAMPLE.with_name("uk08-gaps.csv").open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                self.assertIn("fiction", row["provenance"])
                self.assertEqual(keyword(clean(row["description"])), "UNKNOWN")

    def test_no_leakage(self):
        first = dict(split="train", family="demo", customer="1", text="POS Demo shop 121")
        other = dict(split="test", family="second", customer="2", text="Petrol station")
        audit([first, other])
        for field, value in (("family","demo"), ("customer","1"), ("text","pos DEMO shop 345")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit([first, {**other, field:value}])

    def test_reproducible_sample(self):
        result = run(SAMPLE)
        manifest = SAMPLE.parents[1]/"docs"/"08-manifest.json"
        self.assertEqual(result, json.loads(manifest.read_text(encoding="utf8")))
        self.assertEqual(result["inspected"], 20000)
        self.assertEqual(sum(result["excluded"].values()) + result["kept"], 20000)
        for split in ("train","validation","test"):
            self.assertEqual(set(result["support"][split]), {"utilities","fuel","public_transport"})
        self.assertEqual(result["majority"]["coverage"], 1.0)

    def test_related_brand_groups(self):
        with SAMPLE.open(encoding="utf8") as f:
            groups = {row["family"] for row in csv.DictReader(f)}
        for a,b in [("ARRIVA","CROSSCOUNTRY"), ("VODAFONE","THREE"),
                    ("OCTOPUS ENERGY","BULB ENERGY")]:
            self.assertFalse({a,b} <= groups)
