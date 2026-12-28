"""Offline checks for authored UK examples. No database or model access."""
from collections import Counter, defaultdict
import hashlib
import json
import re

from . import dataset_registry as dr

CASES = dr.ROOT / "fixtures/uk09c.jsonl"
MANIFEST = dr.ROOT / "docs/09C-manifest.json"
SPLITS = ("train", "validation", "test")
FIELDS = set("id origin family split merchant description direction pence facts expected head training".split())


def read_cases():
    return [json.loads(line) for line in CASES.read_text(encoding="utf8").splitlines()]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit(rows):
    registry, matrix = dr.load_registry(), dr.load_matrix()
    dr.validate_registry(registry)
    dr.validate_matrix(matrix, registry)
    routes = {f["id"]: f["route"] for k, items in matrix.items()
              if k.endswith("_families") for f in items}
    routes["refund"] = "Context"
    grouped = defaultdict(list)
    owners = {}
    support = Counter()
    hashes = {}
    for r in rows:
        require(isinstance(r, dict) and r.keys() == FIELDS, "Invalid case schema")
        require(all(isinstance(r[k], str) and r[k].strip() for k in
                    ("id", "family", "facts", "split")), "Invalid case metadata")
        key, family, split = r["id"], r["family"], r["split"]
        require(key not in hashes and re.fullmatch(r"uk09c-[0-9]{3}", key), "Invalid or repeated id")
        require(r["origin"] == "fictional" and r["head"] == "UNKNOWN" and
                r["training"] is False, "Unsafe approval or origin")
        route = routes.get(family)
        require(route is not None, "Unknown family")
        grouped[family].append(r)
        payload = json.dumps(r, sort_keys=True, separators=(",", ":")).encode()
        hashes[key] = hashlib.sha256(payload).hexdigest()
        if route in ("Journal", "Hold"):
            require(split == "control" and r["expected"] == "HOLD" and
                    all(r[k] is None for k in ("direction", "merchant", "description", "pence")),
                    "Control must stay outside bank rows")
            continue
        require(type(r["pence"]) is int and r["pence"] > 0 and
                r["direction"] in ("debit", "credit"), "Invalid bank amount or direction")
        merchant, desc = r["merchant"], r["description"]
        require(isinstance(merchant, str) and re.fullmatch("[A-Z]+", merchant)
                and isinstance(desc, str) and merchant in desc.split(), "Missing merchant token")
        # Remove numbers, punctuation and the authored alias to catch reused templates.
        words = re.findall("[A-Z]+", desc.upper())
        template = " ".join(w for w in words if w != merchant)
        require(template, "Missing narrative")
        for token in (("merchant", merchant), ("text", " ".join(words)), ("template", template)):
            require(owners.setdefault(token, (split, family)) == (split, family),
                    "Merchant or narrative leakage")
        if route == "Text":
            credit = family == "interest_received"
            require(split in SPLITS and r["direction"] == ("credit" if credit else "debit")
                    and r["expected"] == ("UNKNOWN" if credit else "candidate"),
                    "Invalid text candidate")
            if not credit:
                support[split] += 1
        else:
            require(split == "challenge" and r["expected"] in ("review", "UNKNOWN"),
                    "Context must stay outside text splits")
            if family == "refund":
                require(r["direction"] == "credit" and r["expected"] == "UNKNOWN",
                        "Refund must abstain")

    for family, route in routes.items():
        cases = grouped[family]
        if route == "Text":
            require(sorted(r["split"] for r in cases) == sorted(SPLITS), "Missing text split")
        elif route in ("Journal", "Hold"):
            require(len(cases) == 1, "Incomplete control coverage")
        else:
            require(len(cases) == 2, "Missing challenge pair")
            a, b = cases
            require(all(a[k] == b[k] for k in ("merchant", "description", "direction", "pence"))
                    and a["facts"] != b["facts"], "Invalid context pair")
            if family != "refund":
                require(a["expected"] != b["expected"], "Missing abstention case")

    return {"version": 1, "origin": "fictional", "currency": "GBP", "training_rows": 0,
            "families": len(routes) - 1, "additional_challenge": "refund",
            "text_support": dict(support), "rows": len(rows),
            "splits": dict(Counter(r["split"] for r in rows)),
            "matrix_sha256": hashlib.sha256(json.dumps(matrix, sort_keys=True).encode()).hexdigest(),
            "case_sha256": hashes}


def verify():
    result = audit(read_cases())
    frozen = json.loads(MANIFEST.read_text(encoding="utf8"))
    require(json.dumps(result, sort_keys=True) == json.dumps(frozen, sort_keys=True),
            "Frozen manifest mismatch")
    return result


if __name__ == "__main__":
    report = verify()
    del report["case_sha256"]
    print(json.dumps(report, indent=2))
