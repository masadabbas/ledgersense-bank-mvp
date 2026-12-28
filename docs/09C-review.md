# Day 9C | Fictional UK review pack v1

Run from the active root with the existing virtual environment.

    python -m ledgersense.synthetic_review
    python -m unittest tests.test_synthetic_review tests.test_dataset_registry

The CLI verifies fixtures/uk09c.jsonl against docs/09C-manifest.json and the
Day 9B matrix. It never fits a model, imports a statement or opens a company.
All descriptions, merchant tokens, amounts and facts are invented for QA.
No client rows or public dataset samples were used. A name resemblance is
incidental. No source or account mapping has been approved.

## Reading the 114 cases

- 48 debit examples cover 16 text families. Each family has one case in
  each proposed partition. Candidate means a topic to review. For example,
  uk09c-046 has an agreement and a rent narrative, but its head stays UNKNOWN.
- Three interest credits must abstain. They sit one per partition and are
  excluded from debit support. All monetary amounts use positive integer GBP
  pence with a separate direction.
- 50 challenges cover 23 Context families, Bank and an extra refund scenario.
  Each pair holds the narrative, merchant, amount and direction constant.
  With supporting facts, review the evidence. With missing or contradictory
  facts, abstain. Both refund variants stay UNKNOWN pending reconciliation.
  A missing transfer leg or an unknown finance split must never force a head.
- 13 non-bank checks cover seven Journal and six Hold families. Their banking
  fields are null. Keep these out of imports and transaction classifiers.

The family is the scenario topic, including on negative cases. Expected
outcomes are proposed QA expectations awaiting accounting review. The
validator checks fixture integrity and structural constraints only. It does
not measure how the application responds. Every row has training=false.

## Frozen evaluation proposal

1. Before any future fit, obtain domain review, evidence permissions and a
   sufficiently large independent sample. Keep published and authored
   results separate. Review aliases and near duplicates across all future
   sources and the old model data before comparing. The current checks
   cover only this pack, using exact merchant tokens and uppercase narrative
   templates stripped of numbers, punctuation and the declared merchant.
2. Keep groups intact. ID, family, facts, expected result, split, head and
   merchant metadata are never text features. Use only the description for
   text prediction, with direction checked separately. Context facts belong
   only to a separate review test. Preserve controls outside all splits.
3. After approval, fit on train only, select abstention threshold on validation
   only and evaluate once on untouched test. Compare majority, keyword and
   frozen Day 9 baselines on shared labels only. Report unsupported labels
   explicitly. Report per-family support, precision, recall, macro F1, coverage,
   abstention and wrong confident suggestions. Separately count incorrect
   suggestions on unknowns, failed review pairs and control violations.
4. One example per family per split is insufficient for performance claims.
   These visible examples are development checks. Reserve a fresh blinded
   test set for any release decision. Keep expanded training on HOLD.

The manifest pins each case by ID using sorted compact JSON and SHA-256.
The matrix pin uses sorted JSON with default Python separators. File order
and line endings are immaterial. Changes require a reviewed new snapshot.
Do not regenerate the manifest to silence a failed integrity check.
