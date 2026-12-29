# Day 9 complete | 29 December 2026 | day09d-complete

Restore LedgerSense-Day09D.bundle into a new directory. Base 09b8802.
Read docs/09D-review.md and the latest STATE.md entry first. The previous
handoffs below are historical. Use python -m ledgersense.day09_review
to reproduce the challenge with the existing environment.

Next task is tasks/10.md (G08b). Start with fictional company IDs, names,
aliases, status and SIC. Test ambiguous, missing and inactive candidates.
Leave live lookup off. Company facts are not evidence of accounting purpose.

G07/G08 reproduced. No ML runtime change or expanded training. The model
still suggests labels in 9 of 56 required abstentions on new probes.
Keep these cases for the later G09 integration review. Release remains on
HOLD. Accountant review is deferred until the first complete demo.

## Historical handoff

# Day 9C | 28 December 2026 | day09c-complete

Restore LedgerSense-Day09C.bundle into a fresh directory. Base 4a2e101.
Read docs/09C-review.md and the last STATE.md entry for scope and tests.
Run python -m ledgersense.synthetic_review in the project environment.
114 authored QA cases, zero eligible training rows. No runtime changes.
Next decision is domain review of proposed outcomes and sample expansion.
Keep training and release on HOLD. Task 10 is still pending.

## Previous checkpoint

# Handoff | Day 9B dataset research, registry and coverage

- **Date:** 28 December 2026
- **Task:** Day 9B only (no expanded model training, ingestion or original task 10)
- **Commit / tag:** `day09b-reviewed` on this checkpoint
- **Base:** `0767fbf3bc13f7ce590e6a5751a96907e51b827e` (Day 9A bundle)
- **Bundle:** `LedgerSense-Day09B-Reviewed.bundle` (code backup only; no raw research files)
- **Working environment:** Windows, `.venv` Python 3.12.10, SQLite 3.49.1,
  pip 25.0.1; scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1,
  openpyxl 3.1.5. No dependency changes; `pip check` clean.

## Review of OpenCode checkpoint f56dbb3

The original matrix checked only INDEX. Version 1.1 adds eight families
returned by classify() and checks text evidence against source dispositions.
All 53 observed families are represented, plus one generic Text family.
The reviewer spot-checked four publishers without rechecking every file hash.
The original research and test logs below describe the initial run.

## Changed files

- `README.md` — Day 9B heading, `LedgerSense-Day09B-Reviewed.bundle` restore name,
  validator/coverage commands.
- `STATE.md` — Day 9B evidence and handoff entry.
- `HANDOFF.md` — this handoff.
- `docs/09B-dataset-research.md` — pinned research report and training gate.
- `docs/09B-dataset-registry.json` — 15-source registry with revisions,
  licences, provenance, schema, quality findings and sample-file pins.
- `docs/09B-coverage-matrix.json` — family-level coverage matrix and gaps.
- `ledgersense/dataset_registry.py` — read-only validator/CLI.
- `tests/test_dataset_registry.py` — focused success, negative and regression
  tests (9 tests).

No runtime, chart, classifier, database or private/project input files were
changed. Raw public audit samples were kept outside the repo.

## Requirement coverage

- Read Day 9A audit and compared its families with `chart_audit.INDEX`.
- Researched 15 public sources with pinned revisions/dated assets; verified
  access, licensing labels, provenance, schema, labels and quality limits.
- Distinguished real public-sector extracts, synthetic data, unlabelled data,
  personal-finance data and a mirrored duplicate.
- Registry records 1 existing baseline-only, 1 lexicon-only candidate, 1
  synthetic-reference-only candidate and 12 excluded sources. **0 sources are
  eligible for expanded training and 0 chart mappings are approved.**
- Coverage matrix records 17 Text families, 23 Context, 7 Journal, 1 Bank and 6 Hold
  generic families. Statuses: 1 existing partial, 2 partial multi-source,
  4 public lexicon + synthetic reference, 1 synthetic reference only, 7 public
  lexicon only, 1 unresolved (`Rent`), 1 credit-context only
  (`Interest received`). Every Text family requires fictional examples;
  13 need context rules. All `approved_chart_mapping` values are false.
- Documented unavailable/unresolved coverage, leakage/duplicate risks and
  dataset-prep gates in the research report. No dataset ingested, no model
  trained, no auto-posting or live lookup change.

## Actual verification commands and results

Run from `D:\LedgerSense-Bank-MVP-v3.1`:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_dataset_registry tests.test_chart_audit tests.test_baseline tests.test_classifier
# 26 tests OK in 1.108s, exit 0

.\.venv\Scripts\python.exe run_tests.py
# active 102 tests OK in 54.343s; historical v2 53 tests OK in 1.137s; exit 0

.\.venv\Scripts\python.exe -m ledgersense.dataset_registry
# exit 0; sources 15; excluded 12; eligible_for_expanded_training 0;
# approved_chart_mappings 0; expanded_training_approved false;
# Text 17 / Context 22 / Journal 5 / Hold 2; unresolved 1; credit_context_only 1

.\.venv\Scripts\python.exe -m ledgersense --check --profile uk-gbp
# CHECK OK | Python 3.12.10 | SQLite 3.49.1; UK/GBP/pence/windows-desktop;
# Multiple banks True | Auto-post False | Live lookup False; exit 0

.\.venv\Scripts\python.exe -m pip check
# No broken requirements found.; exit 0
```

Local entry-point smoke through `ledgersense.local.main()` with a patched
hidden password and fictional `q` input printed the practice banner, header
`LedgerSense | UK | GBP | Local accountant` and `Companies` menu prompt and
returned 0. Tests were written first; the initial focused run failed on the
missing `dataset_registry` module before implementation.

## Research evidence and limitations

- Registry hashes/counts were checked against pinned files/previews on
  28 December 2026; all 19 recorded sample-file SHA-256 values and byte sizes
  matched the temporary research copies. No raw samples entered the repository.
- SFA public-sector extracts are real but sparse public expense vocabulary
  (2013); they are not UK business bank descriptions or approved chart labels.
- Swiss SME rows are synthetic German/English invoice lines with random splits,
  amount/VAT shortcuts, merged accounts, non-UK accounts and postage ambiguity;
  reference only, not training-approved.
- Excluded sources include noncommercial (`CC-BY-NC-4.0`), gated/separate
  licence, mixed or unverified upstream terms, unlabelled/OCR-only, personal
  non-UK categories, prompt-instruction data and a mirror duplicate.
- Licence/provenance status reflects publisher declarations and metadata;
  no legal clearance or independent remote re-verification beyond the saved
  pins was performed. This was not an exhaustive web/legal search.
- No domain sign-off, chart mapping, model accuracy claim or client-data use.

## Independent review findings

Read-only QA found **no factual, licensing, coverage, privacy or mapping
defect** in the current artifacts. It confirmed two validator defects, both
repaired with regressions:

1. Wrong-but-valid JSON types (for example list `access`, `mirror_of`,
   `source_family`, `coverage_status`, `day9a_priority`, `label` or evidence
   source IDs) raised uncaught `TypeError`; decision counts accepted `False`
   or `0.0`; boolean `bytes` passed. Validator now raises `ValueError`/CLI
   `INVALID`, uses strict zero/boolean checks and bounds route fields.
2. Non-text matrix entries could include an unexpected `evidence` field
   citing an excluded source. Validator now restricts Text vs non-Text
   fields and rejects unexpected fields.

Focused tests were expanded from 5 to 7 and rerun with the full suite; all
passed. Independent QA re-check confirmed both findings resolved: 182
malformed-type probes were all rejected with `ValueError` (no crash or
acceptance), representative CLI repros exited 1 with `INVALID` and no
traceback, non-text unexpected fields were rejected, focused tests passed 7/7
and the repository summary was unchanged. Current artifacts remain valid and
all decisions remain `HOLD`.

## Open decisions and next task

- Expanded model training remains **HOLD** until the owner accepts the five
  gates in `docs/09B-dataset-research.md` section 6: target taxonomy/approval
  boundary; per-source evidence/licence approval and attribution; cleaned
  grouped manifest with leakage audit; authored fictional UK business examples
  and context tests; frozen evaluation plan.
- **Next task:** owner review of Day 9B and the proposed dataset-prep gate.
  Original task 10 (offline public counterparty directory) remains pending and
  was not started. Do not begin Day 9C/expanded training in this checkpoint.
