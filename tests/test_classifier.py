import tempfile
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from ledgersense import classifier as ml
from ledgersense import train as training


class ClassifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.texts = ["diesel petrol", "petrol fuel", "train bus", "metro railway",
                     "water bill", "power energy"]
        cls.labels = ["fuel"]*2 + ["public_transport"]*2 + ["utilities"]*2
        cls.data = training.fit(cls.texts, cls.labels)
        cls.data.update(threshold=.40, margin=.02)
        cls.model = ml.Model(cls.data)

    def test_signal_and_conflict(self):
        self.assertEqual(self.model.predict("WATER BILL 123")[0], "utilities")
        for text in ("123", "DEMO BANK LOAN", "REFUND WATER BILL", "petrol bus", "zzzqqq"):
            self.assertEqual(self.model.predict(text)[0], "UNKNOWN")

    def test_missing_modified_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"model.json"
            self.assertIsNone(ml.load(path))
            raw = training.encode(self.data)
            path.write_bytes(raw)
            self.assertIsNone(ml.load(path))
            with patch.object(ml, "PIN", ml.sha256(raw).hexdigest()):
                restored = ml.load(path)
                np.testing.assert_allclose(restored.probabilities(self.texts),
                                           self.model.probabilities(self.texts))
                path.write_bytes(raw+b" ")
                self.assertIsNone(ml.load(path))

    def test_uncertain(self):
        p = np.array([.48,.47,.05])
        self.assertEqual(ml.decide("petrol", p, .55, .01)[0], "UNKNOWN")
        self.assertEqual(ml.decide("petrol", p, .40, .10)[0], "UNKNOWN")
        self.assertEqual(ml.decide("water", p, .40, .001)[0], "UNKNOWN")

    def test_out_of_scope(self):
        for text in ("amazon uk", "card payment to amazon", "paypal", "abc ltd", "unknown gb"):
            with self.subTest(text=text):
                self.assertEqual(ml.decide(text, np.array([.99,.005,.005]), .45, .05)[0], "UNKNOWN")

    def test_training_only(self):
        train, validation, test = training.partitions()
        self.assertEqual((len(train),len(validation),len(test)), (884,159,180))
        with self.assertRaises(ValueError):
            training.train_text(train+validation[:1])
        self.assertNotIn("unseen", self.data["word"]["vocab"])
        self.assertEqual(len(training.train_text(train)), 884)

    def test_clusters(self):
        result = training.cluster(self.texts*4, (3,))
        self.assertEqual(sum(g["size"] for g in result["groups"]), 24)
        self.assertNotIn("label", result["groups"][0])

    def test_release_evidence(self):
        model = ml.load()
        self.assertIsNotNone(model)
        train, _, test = training.partitions()
        docs = ml.FILE.parents[1]/"docs"
        report = json.loads((docs/"09-test.json").read_text())
        self.assertEqual(report["sha256"], ml.PIN)
        self.assertEqual(training.evaluate(model, [r["label"] for r in train], test),
                         report["test"])
        runtime = training.score([r["label"] for r in test],
                                 [model.predict(r["text"])[0] for r in test])
        self.assertEqual(runtime, json.loads((docs/"09-runtime.json").read_text()))
        self.assertEqual(model.predict("DIRECTOR LOAN")[0], "UNKNOWN")
        self.assertEqual(model.predict("SHELL PETROL")[0], "fuel")

    def test_sensitive_tokens_before_cleanup(self):
        model = ml.load()
        for text in ("LOAN123 PETROL", "REFUND123 WATER", "TRANSFER123 SHELL",
                     "OWN ACCOUNT SHELL", "DD ABC MANCHESTER"):
            with self.subTest(text=text):
                self.assertEqual(model.predict(text)[0], "UNKNOWN")
