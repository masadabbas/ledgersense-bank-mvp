"""Read-only Day 9 evidence check. No fit, ledger access or account selection."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
import re

from . import baseline, classifier, dataset_registry as registry, synthetic_review, train

CASES = registry.ROOT / "fixtures/uk09d.csv"
MANIFEST = registry.ROOT / "docs/09D-manifest.json"
FIELDS = "id origin split family case direction pence merchant description facts head training".split()
# Only these specific authored purchases are comparable to the old retail labels.
# Never apply this correspondence to general transactions or chart heads.
SHARED = {
    **dict.fromkeys(("uk09d-001", "uk09d-002", "uk09d-003", "uk09d-004"), "utilities"),
    **dict.fromkeys(("uk09d-007", "uk09d-008", "uk09d-009", "uk09d-010"), "public_transport"),
    **dict.fromkeys(("uk09d-013", "uk09d-014", "uk09d-015", "uk09d-016"), "fuel"),
}
CONTEXT = Counter("transfers transfers finance finance owner_or_director_financing "
                  "owner_or_director_activity payroll payroll_control tax_settlement "
                  "tax_penalties capital_versus_expense asset_movements mileage_and_vehicles "
                  "receivables payables trading_receipts refund refund".split())


def read_cases():
    with CASES.open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected challenge columns")
        return list(reader)


def target(row):
    if row["case"] != "candidate":
        return "UNKNOWN"
    return SHARED.get(row["id"])  # No comparable label for other candidates.


def template(desc, merchant):
    # Ignore merchant, token order, punctuation, numbers and payment channel.
    return tuple(sorted(set(re.findall("[A-Z]+", desc.upper()))
                        - {merchant, "CARD", "DD", "SO", "POS"}))


def audit(rows):
    matrix = registry.load_matrix()
    text = {f["id"] for f in matrix["text_families"]}
    context = {f["id"] for f in matrix["context_families"]} | {"refund"}
    previous = [r for r in synthetic_review.read_cases() if r["description"]]
    old = [r for part in train.partitions() for r in part]
    legacy_text = {r["text"] for r in old} | {baseline.clean(r["description"]) for r in previous}
    seen = legacy_text.copy()
    legacy_names = {w.upper() for r in old for w in r["text"].split()}
    legacy_names.update(r["merchant"] for r in previous)
    patterns = {template(r["description"], r["merchant"]) for r in previous}
    ids, merchants = set(), {}
    cases = defaultdict(Counter)
    owners = defaultdict(set)
    for row in rows:
        if set(row) != set(FIELDS) or not all(isinstance(v, str) and v.strip() for v in row.values()):
            raise ValueError("Invalid challenge row")
        key, family, kind = row["id"], row["family"], row["case"]
        if not re.fullmatch(r"uk09d-[0-9]{3}", key) or key in ids:
            raise ValueError("Repeated or invalid ID")
        ids.add(key)
        if (row["origin"], row["split"], row["head"], row["training"]) != (
                "fictional", "challenge", "UNKNOWN", "false"):
            raise ValueError("Unsafe use or provenance")
        if not re.fullmatch("[1-9][0-9]*", row["pence"]):
            raise ValueError("Invalid GBP pence")
        if kind == "context":
            if family not in context or row["direction"] not in ("credit", "debit"):
                raise ValueError("Invalid context")
        elif family not in text or row["direction"] != (
                "credit" if kind in ("interest", "credit") else "debit"):
            raise ValueError("Invalid text case or direction")
        cases[family][kind] += 1
        desc, name = row["description"], row["merchant"]
        if (not re.fullmatch("[A-Z]+", name) or name not in desc.split()
                or name in legacy_names or merchants.setdefault(name, family) != family):
            raise ValueError("Invalid or overlapping merchant")
        owners[family, kind].add(name)
        cleaned, pattern = baseline.clean(desc), template(desc, name)
        # An extra vendor prefix can hide a copied description. Exclude singleton
        # cues such as "rail", which are legitimate across unrelated merchants.
        residual = baseline.clean(" ".join(w for w in desc.split() if w != name))
        if (not pattern or cleaned in seen or pattern in patterns
                or (" " in residual and residual in legacy_text)):
            raise ValueError("Duplicate or overlapping narrative")
        seen.add(cleaned)
        patterns.add(pattern)

    expected = {f: Counter(candidate=4, ambiguous=1, credit=1) for f in text}
    expected["interest_received"] = Counter(interest=6)
    expected.update({f: Counter(context=n) for f, n in CONTEXT.items()})
    if cases != expected:
        raise ValueError("Incomplete challenge coverage")
    for family in text - {"interest_received"}:
        vendors = owners[family, "candidate"]
        if (len(vendors) != 4 or not owners[family, "ambiguous"] <= vendors
                or not owners[family, "credit"] <= vendors):
            raise ValueError("Missing same-vendor counterexample")
    return {"day09d_rows": len(rows), "merchants": len(merchants),
            "text_families": {f: dict(cases[f]) for f in sorted(text)},
            "context": dict(CONTEXT), "legacy_rows_checked": len(old) + len(previous)}


def probe(rows, model, majority):
    """Run the same text input through all three methods. Metadata stays outside."""
    expected = [target(r) for r in rows]
    shared = [i for i, label in enumerate(expected) if label in classifier.CLASSES]
    unknown = [i for i, label in enumerate(expected) if label == "UNKNOWN"]
    outside = [i for i, label in enumerate(expected) if label is None]
    truth = [expected[i] for i in shared]
    result = {"shared_support": dict(Counter(truth)), "unknown_required": len(unknown),
              "outside_label_set": len(outside)}
    methods = {"majority": lambda _: majority,
               "keyword": lambda s: baseline.keyword(baseline.clean(s)),
               "console": lambda s: model.predict(s)[0]}
    for key, predict in methods.items():
        answers = [predict(r["description"]) for r in rows]
        result[key] = {
            "shared": baseline.score(truth, [answers[i] for i in shared]),
            "unknown_suggestions": sum(answers[i] != "UNKNOWN" for i in unknown),
            "outside_suggestions": sum(answers[i] != "UNKNOWN" for i in outside),
        }
        if key == "console":
            result[key]["review_flags"] = {rows[i]["id"]: answer for i, answer in enumerate(answers)
                                           if answer != "UNKNOWN" and answer != expected[i]}
    return result


def fingerprint(rows):
    digest = sha256(json.dumps(sorted(rows, key=lambda r: r["id"]), sort_keys=True).encode())
    return {"cases": digest.hexdigest(), "model": classifier.PIN,
            "day09c": sha256(json.dumps(synthetic_review.verify(), sort_keys=True).encode()).hexdigest(),
            "registry": sha256(json.dumps(registry.load_registry(), sort_keys=True).encode()).hexdigest()}


def verify():
    rows = read_cases()
    report = audit(rows)
    if fingerprint(rows) != json.loads(MANIFEST.read_text(encoding="utf8")):
        raise ValueError("Day 9 challenge manifest mismatch")
    source = registry.load_registry()
    registry.validate_registry(source)
    status = registry.summary(source, registry.load_matrix())
    model = classifier.load()
    if model is None:
        raise ValueError("Missing or unverified model")
    training, _, _ = train.partitions()
    majority = Counter(r["label"] for r in training).most_common(1)[0][0]
    report.update(training="HOLD", eligible_new_rows=0,
                  eligible_new_sources=status["eligible_for_expanded_training"],
                  approved_chart_mappings=status["approved_chart_mappings"],
                  probes=probe(rows, model, majority))
    return report


if __name__ == "__main__":
    report = verify()
    print(f"Day 9D | {report['day09d_rows']} fictional cases | {report['merchants']} merchants")
    probes = report["probes"]
    for name in ("majority", "keyword", "console"):
        scores = probes[name]
        print(f"{name:9} shared macro F1 {scores['shared']['macro_f1']:.3f} | "
              f"unexpected answers {scores['unknown_suggestions']}/{probes['unknown_required']} | "
              f"outside label set {scores['outside_suggestions']}/{probes['outside_label_set']}")
    print(f"Expanded training {report['training']} | Approved chart mappings "
          f"{report['approved_chart_mappings']}")
