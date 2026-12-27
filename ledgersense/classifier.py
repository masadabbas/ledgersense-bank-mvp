"""Offline synthetic-data experiment. No workspace, chart or posting access."""
from hashlib import sha256
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
from scipy.sparse import hstack
from scipy.special import softmax
from sklearn.feature_extraction.text import TfidfVectorizer

from .baseline import RULES, clean

FILE = Path(__file__).with_name("uk09.json")
PIN = "89fe443697e93492b4fa1bd7619cc909ac5bd5bfb82781e51b7798c1392b9512"
CLASSES = sorted(RULES)
FEATURES = {"word": dict(ngram_range=(1, 2)),
            "char": dict(analyzer="char_wb", ngram_range=(3, 5), min_df=2)}
HOLD = set(("loan loans repayment director transfer tfr capital refund reversal salary payroll vat hmrc "
            "cash intercompany dividend credit rent mortgage pension insurance paypal amazon").split())
GENERIC = set(("dd debit card payment paid pos deb purchase contactless ltd limited plc uk gb gbr "
               "to on from by at ref co the and online gbp bank charge charges via london "
               "jan feb mar apr may jun jul aug sep oct nov dec").split())
CUES = set.union(*RULES.values()) | set("railcard trains buses elec electric power mobile fibre transit coach".split())
LOCATIONS = set("manchester leeds birmingham glasgow cardiff edinburgh bristol liverpool belfast".split())


def needs_review(description):
    # Inspect the original first. Feature cleaning drops reference tokens like LOAN123.
    raw = unicodedata.normalize("NFKC", description).casefold()
    words = set(re.findall("[a-z]+", raw))
    if words & HOLD or ("own" in words and words & {"account", "accounts", "savings"}):
        return True
    return bool(words & LOCATIONS and not words & CUES)


def decide(text, probabilities, threshold, margin, vocabulary=()):
    words = set(text.split())
    if not words or words & HOLD:
        return "UNKNOWN", "needs context"
    if not any(w in CUES or (w in vocabulary and w not in GENERIC) for w in words):
        return "UNKNOWN", "unsupported description"
    ranking = np.argsort(probabilities)
    best, second = ranking[-1], ranking[-2]
    label = CLASSES[best]
    if any(words & tokens for k, tokens in RULES.items() if k != label):
        return "UNKNOWN", "keyword conflict"
    if probabilities[best] < threshold or probabilities[best]-probabilities[second] < margin:
        return "UNKNOWN", "uncertain"
    return label, "experimental suggestion"


class Model:
    def __init__(self, data):
        self.vectors = []
        for key, config in FEATURES.items():
            vec = TfidfVectorizer(**config, vocabulary=data[key]["vocab"])
            vec.idf_ = np.asarray(data[key]["idf"])
            self.vectors.append(vec)
        self.weights = np.asarray(data["weights"])
        self.bias = np.asarray(data["bias"])
        self.threshold, self.margin = data["threshold"], data["margin"]

    def probabilities(self, texts):
        x = hstack([v.transform(texts) for v in self.vectors], format="csr")
        scores = softmax(x @ self.weights.T + self.bias, axis=1)
        scores[x.getnnz(axis=1) == 0] = 0
        return scores

    def predict(self, description):
        if needs_review(description):
            return "UNKNOWN", "needs context"
        text = clean(description)
        return decide(text, self.probabilities([text])[0], self.threshold, self.margin,
                      self.vectors[0].vocabulary_)


def load(path=FILE):
    try:
        with path.open("rb") as f:
            raw = f.read(8_000_001)
        if len(raw) > 8_000_000 or sha256(raw).hexdigest() != PIN:
            return None
        return Model(json.loads(raw))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def main():
    model = load()
    print("Synthetic UK demo | fuel, utilities, public transport | no posting")
    if model is None:
        print("UNKNOWN | model missing or failed integrity check")
        return
    while True:
        try:
            text = input("Fictional description or Enter to exit > ").strip()
        except EOFError:
            return
        if not text or text.casefold() == "exit":
            return
        if len(text) > 1024:
            print("UNKNOWN | too long")
            continue
        print(*model.predict(text), sep=" | ")


if __name__ == "__main__":
    main()
