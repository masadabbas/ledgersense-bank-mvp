"""Read-only Day 9B governance validator. Never trains or opens a workspace."""
import json
from pathlib import Path
import re
import sys

from .chart_audit import INDEX

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "09B-dataset-registry.json"
MATRIX_PATH = ROOT / "docs" / "09B-coverage-matrix.json"

DISPOSITIONS = (
    "existing_baseline_only",
    "candidate_lexicon_only",
    "candidate_synthetic_reference_only",
    "excluded",
)
ADMISSIBLE = set(DISPOSITIONS[:-1])
ACCESS = {"open", "gated_auto", "gated_manual"}
SOURCE_TYPES = {"synthetic", "real_public_sector", "real", "mixed_or_unverified", "unknown"}
TRAINING_LICENSES = {"CC-BY-4.0", "CC0-1.0", "MIT", "Apache-2.0", "OGL-3.0"}
LICENSE_USE = {"allowed_with_attribution", "not_allowed", "unclear"}
PRIORITIES = {
    "primary_uk_examples",
    "secondary_uk_examples",
    "existing_partial_ml",
    "separate_credit_stream",
}
STATUSES = {
    "existing_partial": "Existing frozen baseline labels cover a subset only.",
    "partial_multi_source": "Existing baseline plus narrow public/synthetic references cover a subset only.",
    "public_lexicon_and_synthetic_reference": "Sparse public-sector labels plus small synthetic reference text; no UK business bank labels.",
    "public_lexicon_only": "Sparse public-sector expense vocabulary only; not bank narratives or approved chart labels.",
    "synthetic_reference_only": "Small non-UK synthetic invoice-line reference only; no UK public label source found.",
    "unresolved": "No admissible label source found; requires authored fictional examples and context rules.",
    "credit_context_only": "Credit-side event; requires separate fictional tests and context rules, never converted from debit labels.",
    "fictional_context_rule": "Requires fictional paired context tests and review rules; not a description-model target.",
    "fictional_journal_rule": "Requires reviewed calculations or adjustments outside text classification.",
    "bank_link_required": "Verify account ownership and transfer pairs before reconciliation.",
    "hold_policy": "Requires definition or restriction decision before use; never a fallback account.",
}
TEXT_FIELDS = {
    "id", "label", "route", "coverage_status", "approved_chart_mapping",
    "next_action", "requires_synthetic_examples", "requires_context_rule",
    "day9a_priority", "evidence", "rejected_analogues", "notes",
}
NON_TEXT_FIELDS = {
    "id", "label", "route", "coverage_status", "approved_chart_mapping",
    "next_action", "requires_synthetic_examples", "requires_context_rule",
    "evidence_needed",
}
SLUG = re.compile(r"^[a-z0-9_]+$")
SHA = re.compile(r"^[0-9a-f]{64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _nonempty(value, label, errors):
    if not isinstance(value, str) or not value.strip():
        errors.append(label + " must be a non-empty string")


# classify() also recognises patterns and bank accounts outside INDEX.
DYNAMIC_FAMILIES = {
    "Context": {"Asset movements"},
    "Journal": {"Depreciation", "Opening balances"},
    "Bank": {"Bank or cash"},
    "Hold": {prefix + "Liabilities " + sign + " 1 year"
             for prefix in ("", "HP ") for sign in "<>"},
}

TEXT_EVIDENCE = {
    "existing_partial": {"existing_baseline_only"},
    "partial_multi_source": {"existing_baseline_only", "candidate_lexicon_only",
                             "candidate_synthetic_reference_only"},
    "public_lexicon_and_synthetic_reference": {"candidate_lexicon_only",
                                               "candidate_synthetic_reference_only"},
    "public_lexicon_only": {"candidate_lexicon_only"},
    "synthetic_reference_only": {"candidate_synthetic_reference_only"},
    "unresolved": set(),
    "credit_context_only": set(),
}


def _families(route):
    indexed = {family for r, family, *_ in INDEX.values() if r == route}
    return indexed | DYNAMIC_FAMILIES.get(route, set())


def _source_checks(source, seen, errors):
    sid = source.get("id")
    prefix = "source " + str(sid)
    if not isinstance(sid, str) or not SLUG.fullmatch(sid):
        errors.append("source id must be a lowercase slug")
        return
    if sid in seen:
        errors.append("duplicate source id: " + sid)
        return
    seen.add(sid)
    for field in ("name", "publisher", "url", "revision", "accessed", "access",
                  "source_type", "market", "currency", "business_context",
                  "disposition", "source_family", "reason"):
        _nonempty(source.get(field), prefix + " " + field, errors)
    if not str(source.get("url", "")).startswith(("https://", "http://")):
        errors.append(prefix + " url must be http(s)")
    if not DATE.fullmatch(str(source.get("accessed", ""))):
        errors.append(prefix + " accessed must be YYYY-MM-DD")
    access = source.get("access")
    if not isinstance(access, str) or access not in ACCESS:
        errors.append(prefix + " invalid access")
    source_type = source.get("source_type")
    if not isinstance(source_type, str) or source_type not in SOURCE_TYPES:
        errors.append(prefix + " invalid source_type")
    disposition = source.get("disposition")
    if not isinstance(disposition, str) or disposition not in DISPOSITIONS:
        errors.append(prefix + " invalid disposition")
    if source.get("eligible_for_expanded_training") is not False:
        errors.append(prefix + " training approval is forbidden in Day 9B")
    license_ = source.get("license")
    if not isinstance(license_, dict):
        errors.append(prefix + " license must be an object")
    else:
        for key in ("id", "name"):
            _nonempty(license_.get(key), prefix + " license " + key, errors)
        if not isinstance(license_.get("declared"), bool):
            errors.append(prefix + " license declared must be boolean")
        training_use = license_.get("commercial_training_use")
        if not isinstance(training_use, str) or training_use not in LICENSE_USE:
            errors.append(prefix + " license commercial_training_use invalid")
        if isinstance(disposition, str) and disposition in ADMISSIBLE:
            if access != "open":
                errors.append(prefix + " non-excluded source must be open access")
            if license_.get("declared") is not True:
                errors.append(prefix + " non-excluded source license must be declared")
            license_id = license_.get("id")
            if not isinstance(license_id, str) or license_id not in TRAINING_LICENSES:
                errors.append(prefix + " non-excluded source licence is not approved for training research")
            if training_use != "allowed_with_attribution":
                errors.append(prefix + " non-excluded source license use must allow attributed training research")
    if "mirror_of" not in source:
        errors.append(prefix + " missing mirror_of")
    if not isinstance(source.get("schema"), (dict, list)) or not source.get("schema"):
        errors.append(prefix + " schema must be non-empty")
    if not isinstance(source.get("labels"), dict) or not source.get("labels"):
        errors.append(prefix + " labels must be non-empty object")
    if not isinstance(source.get("inspected"), dict) or not source.get("inspected"):
        errors.append(prefix + " inspected must be non-empty object")
    findings = source.get("quality_findings")
    if not isinstance(findings, list) or not findings:
        errors.append(prefix + " quality_findings must be non-empty list")
    else:
        for i, finding in enumerate(findings):
            _nonempty(finding, prefix + " quality_findings[%d]" % i, errors)
    files = source.get("sample_files", [])
    if not isinstance(files, list):
        errors.append(prefix + " sample_files must be list")
    else:
        for item in files:
            if not isinstance(item, dict):
                errors.append(prefix + " sample file must be object")
                continue
            _nonempty(item.get("name"), prefix + " sample file name", errors)
            _nonempty(item.get("role"), prefix + " sample file role", errors)
            size = item.get("bytes")
            if type(size) is not int or size < 0:
                errors.append(prefix + " sample file bytes invalid")
            if not SHA.fullmatch(str(item.get("sha256", ""))):
                errors.append(prefix + " sample file sha256 invalid")


def validate_registry(data):
    errors = []
    if not isinstance(data, dict):
        raise ValueError("Registry must be a JSON object")
    for field in ("registry_version", "as_of", "task", "scope", "method", "decisions", "sources"):
        if field not in data:
            errors.append("registry missing " + field)
    if not DATE.fullmatch(str(data.get("as_of", ""))):
        errors.append("registry as_of must be YYYY-MM-DD")
    decisions = data.get("decisions", {})
    if not isinstance(decisions, dict):
        errors.append("registry decisions must be object")
    else:
        if decisions.get("expanded_model_training") != "HOLD":
            errors.append("registry training decision must remain HOLD")
        if type(decisions.get("new_training_sources_approved")) is not int or decisions.get("new_training_sources_approved") != 0:
            errors.append("registry new_training_sources_approved must be 0")
        if type(decisions.get("approved_chart_mappings")) is not int or decisions.get("approved_chart_mappings") != 0:
            errors.append("registry approved_chart_mappings must be 0")
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("; ".join(errors + ["registry sources must be non-empty list"]))
    seen = set()
    by_id = {}
    for source in sources:
        if isinstance(source, dict):
            _source_checks(source, seen, errors)
            if isinstance(source.get("id"), str):
                by_id[source["id"]] = source
        else:
            errors.append("source entry must be object")
    canonical = {}
    for sid, source in by_id.items():
        family = source.get("source_family")
        mirror = source.get("mirror_of")
        if mirror is not None:
            if not isinstance(mirror, str):
                errors.append("mirror target invalid for " + sid)
            else:
                target = by_id.get(mirror)
                if target is None:
                    errors.append("mirror target missing for " + sid)
                elif target is source:
                    errors.append("mirror cannot target itself: " + sid)
                elif target.get("mirror_of") is not None:
                    errors.append("mirror cannot target another mirror: " + sid)
                elif target.get("source_family") != family:
                    errors.append("mirror source_family mismatch: " + sid)
            if source.get("disposition") != "excluded":
                errors.append("mirror must be excluded: " + sid)
            if not isinstance(family, str) or not family:
                errors.append("mirror missing source_family: " + sid)
        else:
            if not isinstance(family, str) or not family:
                errors.append("canonical source missing source_family: " + sid)
            elif family in canonical:
                errors.append("duplicate canonical source_family without mirror_of: " + str(family))
            else:
                canonical[family] = sid
    if errors:
        raise ValueError("; ".join(errors))
    return data


def _validate_evidence(entry, prefix, by_id, errors):
    evidence = entry.get("evidence")
    if not isinstance(evidence, list):
        errors.append(prefix + " evidence must be list")
        return
    dispositions = set()
    for item in evidence:
        if not isinstance(item, dict):
            errors.append(prefix + " evidence item must be object")
            continue
        sid = item.get("source")
        if not isinstance(sid, str) or sid not in by_id:
            errors.append(prefix + " unknown evidence source: " + str(sid))
        elif by_id[sid].get("disposition") == "excluded":
            errors.append(prefix + " excluded source in evidence: " + str(sid))
        elif isinstance(by_id[sid].get("disposition"), str):
            dispositions.add(by_id[sid]["disposition"])
        else:
            errors.append(prefix + " invalid evidence disposition")
        labels = item.get("raw_labels")
        if not isinstance(labels, list) or not labels or not all(isinstance(x, str) and x.strip() for x in labels):
            errors.append(prefix + " evidence raw_labels invalid")
        _nonempty(item.get("observed"), prefix + " evidence observed", errors)
        _nonempty(item.get("caveat"), prefix + " evidence caveat", errors)
    status = entry.get("coverage_status")
    if not isinstance(status, str) or TEXT_EVIDENCE.get(status) != dispositions:
        errors.append(prefix + " text coverage_status does not match evidence sources")


def _validate_analogues(entry, prefix, by_id, errors):
    analogues = entry.get("rejected_analogues", [])
    if not isinstance(analogues, list):
        errors.append(prefix + " rejected_analogues must be list")
        return
    for item in analogues:
        if not isinstance(item, dict):
            errors.append(prefix + " rejected analogue must be object")
            continue
        source_id = item.get("source")
        if not isinstance(source_id, str) or source_id not in by_id:
            errors.append(prefix + " unknown rejected analogue source: " + str(source_id))
        _nonempty(item.get("raw_label"), prefix + " rejected analogue label", errors)
        _nonempty(item.get("reason"), prefix + " rejected analogue reason", errors)


def validate_matrix(data, registry):
    errors = []
    if not isinstance(data, dict):
        raise ValueError("Coverage matrix must be a JSON object")
    for field in ("matrix_version", "as_of", "task", "scope", "claim_limits",
                  "approved_chart_mapping", "coverage_statuses", "text_families",
                  "context_families", "journal_families", "bank_families", "hold_families"):
        if field not in data:
            errors.append("matrix missing " + field)
    if data.get("approved_chart_mapping") is not False:
        errors.append("matrix approved_chart_mapping must be false")
    if data.get("coverage_statuses") != STATUSES:
        errors.append("matrix coverage_statuses must match validator definitions")
    if not isinstance(registry, dict):
        raise ValueError("Registry must be a JSON object")
    registry_sources = registry.get("sources", [])
    if not isinstance(registry_sources, list):
        registry_sources = []
    by_id = {s["id"]: s for s in registry_sources
             if isinstance(s, dict) and isinstance(s.get("id"), str)}
    sections = (("text_families", "Text"), ("context_families", "Context"),
                ("journal_families", "Journal"), ("bank_families", "Bank"), ("hold_families", "Hold"))
    ids = set()
    for key, route in sections:
        entries = data.get(key)
        if not isinstance(entries, list):
            errors.append("matrix " + key + " must be list")
            continue
        expected = _families(route)
        got = []
        for entry in entries:
            if not isinstance(entry, dict):
                errors.append(key + " entry must be object")
                continue
            label = entry.get("label")
            prefix = key + " " + str(label)
            if not isinstance(label, str) or not label.strip():
                errors.append(prefix + " label must be a non-empty string")
            else:
                got.append(label)
            allowed_fields = TEXT_FIELDS if route == "Text" else NON_TEXT_FIELDS
            unexpected_fields = sorted(k for k in entry if k not in allowed_fields)
            if unexpected_fields:
                errors.append(prefix + " unexpected fields: " + ", ".join(unexpected_fields))
            if entry.get("route") != route:
                errors.append(prefix + " route mismatch")
            eid = entry.get("id")
            if not isinstance(eid, str) or not SLUG.fullmatch(eid):
                errors.append(prefix + " invalid id")
            elif eid in ids:
                errors.append("duplicate family id: " + eid)
            else:
                ids.add(eid)
            if entry.get("approved_chart_mapping") is not False:
                errors.append(prefix + " approved_chart_mapping must be false")
            status = entry.get("coverage_status")
            if not isinstance(status, str) or status not in STATUSES:
                errors.append(prefix + " invalid coverage_status")
            _nonempty(entry.get("next_action"), prefix + " next_action", errors)
            for flag in ("requires_synthetic_examples", "requires_context_rule"):
                if not isinstance(entry.get(flag), bool):
                    errors.append(prefix + " " + flag + " must be boolean")
            if route == "Text":
                priority = entry.get("day9a_priority")
                if not isinstance(priority, str) or priority not in PRIORITIES:
                    errors.append(prefix + " invalid day9a_priority")
                _validate_evidence(entry, prefix, by_id, errors)
                _validate_analogues(entry, prefix, by_id, errors)
                evidence = entry.get("evidence")
                if status in ("unresolved", "credit_context_only"):
                    if evidence != []:
                        errors.append(prefix + " unresolved/credit_context status requires empty evidence")
                elif isinstance(evidence, list) and not evidence:
                    errors.append(prefix + " non-empty evidence required for status " + str(status))
                _nonempty(entry.get("notes"), prefix + " notes", errors)
            else:
                expected_status = {"Context": "fictional_context_rule",
                                   "Journal": "fictional_journal_rule",
                                   "Bank": "bank_link_required",
                                   "Hold": "hold_policy"}[route]
                if status != expected_status:
                    errors.append(prefix + " non-text status must be " + expected_status)
                _nonempty(entry.get("evidence_needed"), prefix + " evidence_needed", errors)
        if len(got) != len(set(got)):
            errors.append(key + " contains duplicate labels")
        if set(got) != expected:
            missing = sorted(expected - set(got))
            extra = sorted(set(got) - expected)
            errors.append("%s families mismatch; missing=%s extra=%s" % (route, missing, extra))
    if errors:
        raise ValueError("; ".join(errors))
    return data


def load_registry(path=REGISTRY_PATH):
    return json.loads(Path(path).read_text(encoding="utf8"))


def load_matrix(path=MATRIX_PATH):
    return json.loads(Path(path).read_text(encoding="utf8"))


def summary(registry, matrix):
    dispositions = {name: 0 for name in DISPOSITIONS}
    for source in registry["sources"]:
        dispositions[source["disposition"]] += 1
    text = matrix["text_families"]
    statuses = {}
    for entry in text:
        statuses[entry["coverage_status"]] = statuses.get(entry["coverage_status"], 0) + 1
    all_entries = (matrix["text_families"] + matrix["context_families"]
                   + matrix["journal_families"] + matrix["bank_families"] + matrix["hold_families"])
    flat = [s.get("eligible_for_expanded_training") for s in registry["sources"]]
    flat += [e.get("approved_chart_mapping") for e in all_entries]
    flat.append(matrix.get("approved_chart_mapping"))
    flat.append(registry.get("decisions", {}).get("expanded_model_training") != "HOLD")
    flat.append(registry.get("decisions", {}).get("new_training_sources_approved", 0) != 0)
    flat.append(registry.get("decisions", {}).get("approved_chart_mappings", 0) != 0)
    return {
        "sources": len(registry["sources"]),
        "eligible_for_expanded_training": sum(
            1 for s in registry["sources"] if s.get("eligible_for_expanded_training")),
        **dispositions,
        "text_families": len(text),
        "context_families": len(matrix["context_families"]),
        "journal_families": len(matrix["journal_families"]),
        "bank_families": len(matrix["bank_families"]),
        "hold_families": len(matrix["hold_families"]),
        "approved_chart_mappings": sum(
            1 for e in all_entries if e.get("approved_chart_mapping")) +
            int(matrix.get("approved_chart_mapping") is not False),
        "coverage_statuses": statuses,
        "unresolved_text_families": statuses.get("unresolved", 0),
        "credit_context_only_families": statuses.get("credit_context_only", 0),
        "expanded_training_approved": any(flat),
    }


def main(argv=None):
    try:
        registry = load_registry()
        matrix = load_matrix()
        validate_registry(registry)
        validate_matrix(matrix, registry)
        print(json.dumps(summary(registry, matrix), indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError) as exc:
        print("INVALID: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
