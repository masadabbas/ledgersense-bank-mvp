"""Offline Day 8 experiment. Never read a workspace or write posting suggestions."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
import io
import json
from pathlib import Path
import random
import re
import unicodedata

from sklearn import __version__
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "fixtures" / "uk08.csv"
SOURCE = "JALAPENO11/megathon-green-insights-synthetic@b63103d333a49fd2b4f9976e355abb89b2d623d4"
RAW = "dd8b3893349f902d3a8bbba15f9c5fa2f7ef77319f4e2a6e07781ea6e61cbb20"
MAP = {"Electricity":"utilities", "Gas":"utilities", "Utilities":"utilities",
       "Fuel":"fuel", "Public Transport":"public_transport"}
RULES = {"fuel":{"petrol","diesel","fuel","forecourt"},
         "utilities":{"electric","electricity","energy","water","gas","broadband","telecom"},
         "public_transport":{"rail","railway","train","bus","metro","transport","tram"}}
SPLITS = ("train", "validation", "test")


def clean(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.findall(r"\b[a-z]+\b", text))


def keyword(text):
    words = set(text.split())
    hits = [label for label, tokens in RULES.items() if tokens & words]
    return hits[0] if len(hits) == 1 else "UNKNOWN"


def audit(rows):
    seen = {}
    for row in rows:
        if row["split"] not in SPLITS:
            raise ValueError("Invalid partition")
        for field in ("family", "customer", "text", "key"):
            if field == "key" and field not in row:
                continue
            value = clean(row[field]) if field == "text" else row[field]
            if not value or seen.setdefault((field, value), row["split"]) != row["split"]:
                raise ValueError("Missing or shared group: " + field)


def _groups(groups, seed):
    # Retain intersections of two independent assignments. 55^2:22^2:23^2 ~ 75:12:13.
    groups = sorted(groups)
    random.Random(seed).shuffle(groups)
    return {key: SPLITS[0 if i/len(groups) < .55 else 1 if i/len(groups) < .77 else 2]
            for i,key in enumerate(groups)}


def freeze(raw, *, source):
    if source != SOURCE or sha256(raw).hexdigest() != RAW:
        raise ValueError("Unverified source or changed sample")
    excluded = Counter()
    eligible = []
    families = defaultdict(Counter)
    for row in csv.DictReader(io.StringIO(raw.decode("utf8"))):
        if row["side"] != "DR":
            excluded["non_debit"] += 1
            continue
        if row["category"] not in MAP:
            excluded[row["category"]] += 1
            continue
        text = clean(row["text"])
        # Conservative experimental buckets, not ownership or legal-identity labels.
        family = {"SHELL ENERGY":"SHELL", "EE":"BT", "VIRGIN MEDIA":"O2",
                  "CROSSCOUNTRY":"ARRIVA", "THREE":"VODAFONE", "BULB ENERGY":"OCTOPUS ENERGY",
                  "GWR":"FIRSTGROUP", "SOUTH WESTERN RAILWAY":"FIRSTGROUP",
                  "AVANTI":"FIRSTGROUP", "TRANSPENNINE":"FIRSTGROUP"}.get(row["brand"],row["brand"])
        if not text or not family or not row["key"]:
            excluded["missing"] += 1
            continue
        label = MAP[row["category"]]
        families[family][label] += 1
        eligible.append(dict(ordinal=row["ordinal"], customer=sha256(row["customer"].encode()).hexdigest()[:16],
                             family=family, key=row["key"], text=text, label=label))
    # A multi-category brand is assigned once, using its largest source class.
    customers = _groups({r["customer"] for r in eligible}, 42)
    labels = defaultdict(set)
    for row in eligible:
        labels[row["text"]].add(row["label"])
    # Select by class support only, before evaluating any predictions.
    buckets = defaultdict(list)
    for family, counts in families.items():
        buckets[counts.most_common(1)[0][0]].append(family)
    def candidate(seed):
        vendors = {}
        for group in buckets.values():
            vendors.update(_groups(group, seed))
        counts = Counter()
        seen = set()
        for r in eligible:
            s = vendors[r["family"]]
            if s == customers[r["customer"]] and len(labels[r["text"]]) == 1 and r["text"] not in seen:
                seen.add(r["text"])
                counts[r["label"],s] += 1
        error = 0
        for label in RULES:
            total = sum(counts[label,s] for s in SPLITS)
            error += sum((counts[label,s]/max(total,1)-target)**2
                         for s,target in zip(SPLITS,(.7,.15,.15)))
        return error, vendors
    _, vendors = min((candidate(seed) for seed in range(42,142)), key=lambda pair:pair[0])
    kept, seen = [], set()
    for row in eligible:
        row["split"] = vendors[row["family"]]
        if customers[row["customer"]] != row["split"]:
            excluded["customer_family_crossing"] += 1
        elif len(labels[row["text"]]) > 1:
            excluded["ambiguous_text"] += 1
        elif row["text"] in seen:
            excluded["duplicate_text"] += 1
        else:
            seen.add(row["text"])
            kept.append(row)
    audit(kept)
    return kept, dict(excluded)


def score(truth, guesses):
    names = sorted(RULES)
    report = classification_report(truth, guesses, labels=names, output_dict=True, zero_division=0)
    n = len(truth) - guesses.count("UNKNOWN")
    return dict(accuracy=accuracy_score(truth, guesses), coverage=n/len(truth),
                selective_accuracy=sum(a == b for a,b in zip(truth,guesses))/n if n else None,
                macro_f1=report["macro avg"]["f1-score"], classes={k:report[k] for k in names},
                confusion=confusion_matrix(truth,guesses,labels=names+["UNKNOWN"]).tolist())


def run(sample):
    from .uk_source import FROZEN, EXCLUDED
    data = sample.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != FROZEN:
        raise ValueError("Frozen sample changed")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf8"))))
    audit(rows)
    parts = {s:[r for r in rows if r["split"] == s] for s in SPLITS}
    support = {s:dict(Counter(r["label"] for r in part)) for s,part in parts.items()}
    if any(set(c) != set(RULES) for c in support.values()):
        raise ValueError("Missing class support")
    train = parts["train"]
    validation = parts["validation"]
    model = DummyClassifier(strategy="most_frequent")
    model.fit([[0]]*len(train), [r["label"] for r in train])
    truth = [r["label"] for r in validation]
    return dict(source=SOURCE, licence="CC BY 4.0", raw_sha256=RAW, frozen_sha256=FROZEN,
                train_sha256=sha256(json.dumps(train, sort_keys=True).encode()).hexdigest(),
                inspected=20000, excluded=EXCLUDED, kept=len(rows), mapping=MAP, support=support,
                families={s:len({r["family"] for r in part}) for s,part in parts.items()},
                sklearn=__version__, evaluated="validation", confusion_order=sorted(RULES)+["UNKNOWN"],
                majority=score(truth, model.predict([[0]]*len(truth)).tolist()),
                keywords=score(truth, [keyword(r["text"]) for r in validation]))


if __name__ == "__main__":
    print(json.dumps(run(SAMPLE), indent=2, sort_keys=True))
