# LedgerSense v3.1 handoff | 27 December 2026

## Task 01 | G0 and G01

Active scope for implementation follows the proposed defaults in the Day 1 request.
UK, one GBP currency per company, integer pence, local Windows desktop,
one accountant, isolated client companies, multiple same-currency banks.
All suggestions require review and explicit approval. Live lookup is off.
The General Ledger and trained classifier are mandatory later deliverables.
No invoicing, OCR, multi-user access, migration or automatic posting.

## Inventory and changes

- D:\LedgerSense-Project-Context\LedgerSense was on main with no commits and untracked source.
  Its STATE recorded 53 tests and two completed legacy tasks. The 60-test archive
  mentioned in the plan is a different baseline. Seven additional tests were
  unavailable here. No old project files or databases were edited.
- historical/v2 contains 59 byte-checked source, documentation and synthetic files.
  Reuse the strict CSV quoting, bounds, exact minor-unit parsing, safe errors,
  temporary workspace probes, balance and duplicate test patterns after adapting them.
  The legacy settings, fixed ten expense accounts, PKR, positive balance rules,
  invoice workflow, schema and task sequence remain historical. Do not import them
  into the active application. No existing desktop app or trained model verified.
- planning/v3.1 preserves the supplied plan. Root AGENTS.md activates the current
  guidance. See README.md, .gitignore, ledgersense/profile.py, ledgersense/__main__.py,
  tests/test_profile.py, package initializers and run_tests.py for Day 1 changes.
- Root .git initialization was denied by workspace permissions. Use the standalone
  Git bundle with tags day01-baseline and day01-complete. No remote push.
- The two user-supplied files remain unchanged and excluded from Git. Structural
  check only. Workbook has 134 data rows with distinct first-column values.
  Preserve codes as text, including nonnumeric codes. Prepare code,name CSV at
  chart intake. Statement has 1,285 data rows and six fields. Map Date, Details,
  Paid out, Paid in and Balance explicitly, retain transaction type in source and
  leave unavailable reference blank. Verify date format, signs, opening/closing
  and chronology before importing. Never treat these rows as approved labels.
  Neither file was used for app tests or uploaded.

## Windows verification

64-bit Python 3.12.10, SQLite 3.49.1, pip 25.0.1. System python defaults to
3.10.0 and py launcher was inaccessible. Use the project environment.
No third-party packages required for Day 1. Before each later feature verify
and pin vetted versions for password hashing, PySide6, openpyxl and scikit-learn.
No GUI, Excel engine or ML runtime tested today.

PowerShell commands from project root and observed results

    & 'C:\Users\ASAD\AppData\Local\Python\pythoncore-3.12-64\python.exe' -m venv .venv
    $py = (Resolve-Path .venv\Scripts\python.exe).Path
    & $py -m pip check
    Push-Location historical\v2
    & $py -m unittest discover
    & $py -m ledgersense --check
    Pop-Location
    & $py -m unittest tests.test_profile
    & $py -m ledgersense --check --profile uk-gbp
    & $py -m ledgersense --check --profile pk-pkr
    & $py run_tests.py

- Environment creation and pip check succeeded. Legacy discovery 53 passed,
  0 failed, 0 skipped, exit 0. Legacy PKR startup check exit 0.
- Focused suite first failed with missing profile module, exit 1. After implementation
  4 passed, 0 failed, 0 skipped, exit 0. UK check printed GBP, pence, multiple
  banks enabled and automatic posting and live lookup disabled, exit 0.
  PKR rejected as unsupported, expected exit 2. No company database opened.
- Combined runner 4 active + 53 historical passed, 0 failures, 0 skips, exit 0.
  Separate processes prevent the old package from shadowing the new one.

## Next step

Task 02 only after review. Implement local login and isolated company workspaces.
Arrange review with an accountant of fictional entries, chart headings, transfer
handling, ambiguous loans, opening balances and statement conventions before
relying on financial output. Domain sign-off still pending. No live use.
An explicit profile prevents accidentally treating legacy paisa as UK pence.

## Independent review and repair

Read-only QA found repeated --profile options could mask an invalid first value.
Regression reproduced with pk-pkr then uk-gbp (focused exit 1). The CLI now
requires exactly one selection. Both orders reject with exit 2. Repeated focused
and full commands above passed with 4 and 57 tests respectively, exit 0.

## 25 December 2026 | Task 02 | G02 passed

Based on day01-complete c08f7c3, main. Checkpoint tag day02-complete in
LedgerSense-Day02.bundle. Day 1 handoff above is historical. Active next task
is 03, chart preview, mapping and private party schema.

Changed ledgersense/storage.py, workspace.py and local.py, tests/test_workspace.py,
tests/test_local.py, README.md and STATE.md. No new packages. Python 3.12.10 x64,
SQLite 3.49.1. One local account with password-only login, random 16-byte salt,
hashlib.scrypt (N=131072, r=8, p=1), constant-time digest comparison, hidden input,
session digest and logout. Latest login wins. One cash-basis GBP catalog with
generated IDs and schema v1 per-company files. Selection changes invalidate the
old context even after returning to the same company. Bank aliases unique per
company, links unique and restricted to the local bank_heads registry. Day 3 must
populate eligible confirmed IDs. Until then new banks remain unlinked.

PowerShell verification from root, fictional temporary workspaces only

    .\.venv\Scripts\python -m unittest tests.test_workspace tests.test_local
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

Initial tests failed on missing workspace and local modules (exit 1 each).
Final focused 12/12 passed, combined 16 active + 53 legacy = 69 passed,
0 failed, 0 skips, exit 0. Runtime check exit 0. Actual interactive terminal
exit 0. Created Example A and B, added Main in each, verified B initially empty,
signed out and back in, reopened A with Main. Password stayed hidden.
Wrong path, replaced or missing files, schema mismatch, cross-company bank IDs,
stale selection, failed login, duplicate setup and invalid head links rejected.

Independent read-only QA found setup could leave an empty database on connection
failure. Regression tests.test_workspace.WorkspaceTests.test_setup_can_retry_after_storage_failure
failed before repair (exit 1). Staging new databases until commit fixed retry.
Independent rerun with both local tests 3/3 passed, exit 0. No remaining QA blockers.
The UI is a console. Persistent real data was never opened. Local authentication
does not encrypt files. No password reset, chart import, posting or model yet.
No domain sign-off or production readiness implied.

## 25 December 2026 | Task 03 | G03 passed

Base main 361e1e5, checkpoint day03-complete in LedgerSense-Day03.bundle.
Changed ledgersense/chart_input.py, taxonomy.py, chart_schema.py, chart.py,
chart_menu.py, local.py, tests/test_chart.py, README.md and STATE.md.
Windows 64-bit Python 3.12.10, SQLite 3.49.1. Standard library only.

Chart import is a preview. Confirmation requires an explicit decision and
the original context and revision. Duplicate request UUIDs with the same
payload are idempotent. New company-local tables are created transactionally
on first save, with chart schema version 1 and a separate mapping revision.
No existing live database opened. Unlinked unused heads can be edited. History
is retained after archival. Link eligibility is restricted to confirmed BANK
heads. Public numbers never determine private roles. Opt-in pattern storage
only, no automatic learning. Future posting must record head_usage within its
transaction and recheck active, confirmed head IDs and chart revision.

PowerShell checks from project root

    .\.venv\Scripts\python -m unittest tests.test_chart
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

Initial focused test failed on missing chart module. Additional console and
name-rule tests failed before implementation. Independent QA found cross-row
cell references, phonetic text, bad XML encoding and conflicting public numbers.
All four reproduced (3 failures and 1 error, exit 1). Fixes independently
verified by two regression tests, exit 0. Final focused 12/12. Full 28 active
and 53 historical passed, 0 failures, 0 skips. All four final commands exit 0.
Windows manual run used synthetic CSV, linked Main to 1000, added 0010,
changed HOLD to EXPENSE, archived that head and saw revision 3.

Separate read-only local input preview of the supplied chart, no private rows
stored in tests or checkpoint. 134 heads, 69 proposed types including 2 bank
assets, 65 held. Coverage is not accuracy. No approval or persistent import.
Only the supplied plain workbook layout and documented CSV are targeted.
No statement parsing, posting, external lookup, trained model or domain sign-off.
Next task 04, fixed statement template and CSV validation.

## 25 December 2026 | Task 04 | G04 CSV portion passed

Base main 8702407. Day 4 tag day04-complete in LedgerSense-Day04.bundle.
Changed ledgersense/statement.py, ledgersense/statement_menu.py,
ledgersense/local.py, tests/test_statement.py, README.md and STATE.md.
Windows x64, Python 3.12.10, SQLite 3.49.1, pip 25.0.1. No new dependencies.
The working directory uses portable Git bundles. Day 3 baseline matched main.

Commands from PowerShell using only fictional data

    .\.venv\Scripts\python -m unittest tests.test_statement
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

First focused run failed on missing module (exit 1). Initial last-row test
appended line 8 while expecting line 7. Corrected to corrupt the actual last
row of the six-row fixture and assert line 7 and both money fields.
Independent QA reproduced lost earlier validation issues after a malformed
quote and stale preview output on logout. Both regressions failed first
(exit 1), then passed after preserving collected issues and rechecking the
bank binding before each page. QA reran 14/14 with exit 0.
Final focused 14 passed, full 42 active plus 53 historical passed, 0 failed,
0 skipped. Runtime and terminal checks passed. All final commands exited 0.
Manual terminal check used project PYTHONPATH and a temporary output directory.
Saved blank and sample CSVs. Previewed six rows dated January 2027, input
150000 pence, output 61000 and net 89000. One penny out becomes -1 signed
penny and 0010 stays text. Two positive sides reject the whole batch.
No real statements read. File digest and original line numbers are preserved
in memory. Limits and format are in README. No rows saved or posted.

HOLD for G04 Excel parity and G05 reconciliation. Next Task 05 only, XLSX
and opening, running and closing balance checks. Requires approved openpyxl
dependency before installation. Duplicate history and commit remain Task 06.

## 25 December 2026 | Task 05 | G04 and arithmetic portion of G05 passed

Baseline main dec5993 verified against working files. Portable checkpoint tag
day05-complete in LedgerSense-Day05.bundle. Changed ledgersense/excel.py,
ledgersense/reconcile.py, ledgersense/statement.py, ledgersense/statement_menu.py,
tests/test_reconcile.py, requirements.txt, README.md and STATE.md.

Windows x64 Python 3.12.10, SQLite 3.49.1 and pip 25.0.1. Package index DNS
failed on pip install (exit 1). Reused installed pure-Python openpyxl 3.1.5
and et_xmlfile 2.0.0 (MIT) after checking local RECORD hashes and Python 3
wheel tags. Copied package files into project venv only. Verified workbook
load and pinned versions for fresh environments. No dependency files bundled.

    .\.venv\Scripts\python -m pip check
    .\.venv\Scripts\python -m unittest tests.test_reconcile tests.test_statement
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

First focused module run failed before implementation (missing excel module).
Menu test failed before Excel download support. Independent QA and regression
tests reproduced conflicting cell values, fictitious Excel serial 60 and
mislocated malformed numeric errors. Fixed all three. Independent rerun
tests.test_reconcile.IntegrityTests passed 5/5. Final commands above all
exit 0, focused 28/28, full 56 active + 53 historical = 109, no skips or
failures. Terminal run from temporary output folder with project PYTHONPATH
saved both Excel files. V suggested GBP 1000.00. A confirmed 1890.01 closing
was rejected on line 7 (+1 penny). 1890.00 reconciled for six rows, net 890.
Main and savings CSV and XLSX normalized rows matched. Negative balances,
missing row, wrong period balances, formula, hidden sheet, unsafe attachments
and raw sub-penny amounts covered by fictional tests. No client files used.

Opening is inferred only from first running balance less signed movement.
Manual confirmation remains mandatory. No history lookup or persistence yet.
Next task 06, G05 history and commit. Suggest an adjacent accepted closing
only for the same company and bank, including overdrafts. Hold conflicting
balances, flag gaps and overlaps, retain provenance and reject stale changes,
ensure reimports do not add duplicate rows. No posting or completeness claim.

## 27 December 2026 | Task 06 | G05 | day06-complete

Base main feb6a79 from verified LedgerSense-Day05.bundle matched working files.
Root .git creation denied. Separate temporary Git metadata, full source checkpoint
LedgerSense-Day06.bundle. Changed README.md, STATE.md, ledgersense/imports.py,
ledgersense/statement_menu.py, ledgersense/workspace.py and tests/test_imports.py.

Windows Python 3.12.10, SQLite 3.49.1, openpyxl 3.1.5, et_xmlfile 2.0.0.
No new dependencies. All tests used fictional data and temporary storage.

    .\.venv\Scripts\python -m unittest tests.test_imports tests.test_statement tests.test_reconcile
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python -m pip check
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

All final commands exit 0. Focused 38 passed. Full 66 active + 53 historical
passed (baseline 56 + 53), zero failures, errors or skips. UK checks and pip OK.
Console T/I confirmed January XLSX 1000.00 to 1890.00. Repeat returned original
ID. H displayed one batch with six new rows. No journal or live DB changes.

Initial tests.test_imports exited 1 before implementation (missing module).
QA reproduced redirected preview and conflicting reference. Both failed as
regressions before fixes, then passed independent rerun (2/2, exit 0).
Require original issued preview and compatible evidence. Fixed December
backfill regression by tracking only the new suffix of an extended statement.
Two 12.50 payments survive reviewed overlap. Changed files, stale history,
one-penny mismatches and simulated mid-write failure leave no partial import.

I requires confirmed balances and IMPORT. H lists per-bank history. Adjacent
closing is a suggestion only. Gaps are flagged. Existing-period conflicts
are held, no overwrite or correction workflow. Save parsed evidence and
digest, retain original files separately. No completeness or domain sign-off.
Full MVP remains HOLD. Next task 07 G06 accounting kernel only.

## 27 December 2026 | Task 07 G06 | day07-complete

Base f9da6ae main via temporary Git metadata. README.md, STATE.md,
ledgersense/journal.py, journal_menu.py, local.py and tests/test_journal.py.
Windows Python 3.12.10 SQLite 3.49.1. Prior session verified before disconnect:

    .\.venv\Scripts\python -m unittest tests.test_journal tests.test_chart tests.test_local
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python -m pip check
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

All exit 0. Focused 24, full 76 active + 53 historical, no failures/skips.
Fictional console rejected 100.00 vs 99.99, accepted 100.00 both sides,
locked through Jan 31, reversed Feb 1 and blocked second reversal. Tests
initially failed before journal and menu modules. QA reproduced preview
mutation, missing-chart lock and invalid preview errors. Fixed with snapshot
and validation, independent rerun 3/3 passed. Manual approvals only, locks
advance only, check history before fresh console commands. ACCA review deferred
until first complete demo per owner. MVP HOLD. Next task 08 G07.

## 27 December 2026 | Task 08 G07 baseline | day08-complete

Temporary Git main from restored Day07 9badd72. Windows Python 3.12.10,
SQLite 3.49.1, scikit-learn 1.10.0 and pinned dependencies in requirements.txt.
DuckDB 1.4.4 isolated in ignored artifacts/day08-tools for Parquet audit only.
Changed README.md, STATE.md, requirements.txt, docs/08-data.md, docs/08-manifest.json,
fixtures/uk08.csv, fixtures/uk08-gaps.csv, ledgersense/baseline.py,
ledgersense/uk_source.py, tools/rebuild_uk08.py and tests/test_baseline.py.

    .\.venv\Scripts\python -m unittest tests.test_baseline
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python -m pip check
    .\.venv\Scripts\python -m ledgersense.baseline
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary
    $env:PYTHONPATH=(Resolve-Path artifacts/day08-tools).Path
    .\.venv\Scripts\python -m tools.rebuild_uk08

Final exit 0 each. Focused 6/6. Full 82 active + 53 historical, zero failures,
errors or skips. Profile, dependencies and temporary console setup/quit passed.
Initial missing module, report key and group regression failures resolved.
Rebuilt hash verified from pinned CC BY 4.0 public synthetic files. Of 20000
sampled, 1223 retained (884/159/180). Validation majority 65 correct, rules
68 correct with 91 abstentions. No final test score. QA flagged three related
brand pairs, regrouped and regenerated before final run. Independent 6/6
and exact split checks passed. No private data used. See docs/08-data.md
for earlier validation exposure, scope and limits. MVP and ACCA review HOLD.
Next 09 G07/G08 supervised model and unlabelled experiment.

## 27 December 2026 | Task 09 G07/G08 | day09-complete

Base main c3d40fc via temporary Git metadata. Windows Python 3.12.10, SQLite
3.49.1, scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1. No dependency changes.
Paths README.md, STATE.md, ledgersense/classifier.py, ledgersense/train.py,
ledgersense/uk09.json, tests/test_classifier.py, docs/09-model.md,
docs/09-validation.json, docs/09-test.json and docs/09-runtime.json.

    .\.venv\Scripts\python -m unittest tests.test_classifier tests.test_baseline
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense.train
    .\.venv\Scripts\python -m ledgersense.train --test
    .\.venv\Scripts\python -m ledgersense.classifier
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python -m pip check
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

Final commands succeeded. 14 focused and 90 active + 53 historical passed,
zero failures/errors/skips. Temporary company menu opened and exited. Initial
missing-module test and unsupported-text probes failed before implementation.
QA reproduced five unsafe guesses including LOAN123 PETROL. Added raw input
checks and independently verified five holds and 8/8 classifier tests. CLI
SHELL PETROL gave fuel. Missing or modified model returns UNKNOWN.

884 training descriptions also clustered with labels hidden, 159 validation,
180 test. Rebuild matched weights, validation grid and clusters. Frozen raw
139 correct, guarded 106. After QA runtime 104 correct, 10 wrong, 66 unknown
on same data. See docs/09-model.md for limitations and complete metrics.
Only synthetic UK retail debit text. No client mapping, upload integration,
posting or professional validation. MVP HOLD. Next 10 G08b offline directory.

## 27 December 2026 | Owner-requested 09A | day09a-complete

Scoped chart audit before further dataset work. Base main bc67439 from
Day09 bundle with temporary Git metadata. Windows Python 3.12.10 SQLite
3.49.1, scikit-learn 1.10.0, openpyxl 3.1.5. No new dependencies.
README.md, STATE.md, docs/09A-coverage.md, ledgersense/chart_audit.py and
tests/test_chart_audit.py. Workbook and private HTML excluded from checkpoint.

    .\.venv\Scripts\python -m ledgersense.chart_audit "ACCOUNTS HEAD.xlsx"
    .\.venv\Scripts\python -m unittest tests.test_chart_audit tests.test_chart
    .\.venv\Scripts\python run_tests.py
    .\.venv\Scripts\python -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python -m pip check
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

First test run failed before module creation. Final commands exit 0.
Focused 17 passed, full 95 active plus 53 historical passed, no failures
or skips. Temporary console opened and quit. Read-only local chart audit
matched all 134 codes and row positions including a blank-row gap. Input
hash unchanged. Six filter checks via Node with a simulated document.
53 review families, 20 text candidates, 67 context, 36 journal, 2 bank,
9 hold. 65 current type holds, 52 unknown under proposed vocabulary.
Four partial ML clues, zero direct chart mappings. Existing normalization
collapses two pairs of maturity names. All four held. No runtime import
or model changes, no domain sign-off. MVP HOLD. Proposed next 09B dataset
research subject to owner direction. Original task 10 remains pending.

## 27 December 2026 | Task 09B | day09b-complete

Research and governance only, base main 0767fbf from Day09A bundle with
temporary Git metadata. Windows Python 3.12.10, SQLite 3.49.1, scikit-learn
1.10.0, NumPy 2.5.5, SciPy 1.18.1, openpyxl 3.1.5. No new dependencies.
Changed README.md, STATE.md, HANDOFF.md, docs/09B-dataset-research.md,
docs/09B-dataset-registry.json, docs/09B-coverage-matrix.json,
ledgersense/dataset_registry.py and tests/test_dataset_registry.py.
No raw public samples, private data, model assets or bundles added except the
excluded portable bundle generated for handoff.

Wrote focused tests first; initial run failed with missing dataset_registry
import before implementation. Final actual commands:

    .\.venv\Scripts\python.exe -m unittest tests.test_dataset_registry tests.test_chart_audit tests.test_baseline tests.test_classifier
    .\.venv\Scripts\python.exe run_tests.py
    .\.venv\Scripts\python.exe -m ledgersense.dataset_registry
    .\.venv\Scripts\python.exe -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe -m pip check

Focused 26 tests OK in 1.108s, exit 0. Full 102 active tests OK in 54.343s
plus 53 historical v2 tests OK in 1.137s, exit 0. Registry validator exit 0:
15 sources, dispositions existing_baseline_only 1, candidate_lexicon_only 1,
candidate_synthetic_reference_only 1, excluded 12; eligible_for_expanded_training
0; approved_chart_mappings 0; expanded_training_approved false; 17 Text,
22 Context, 5 Journal, 2 Hold families; unresolved 1 (Rent), credit_context_only
1 (Interest received), expanded model training HOLD. Profile check exit 0
(Windows desktop, UK/GBP/pence, multiple banks True, auto-post False, live
lookup False); pip check exit 0. Local entry-point smoke through local.main()
with patched hidden password and fictional quit input showed practice banner,
header and Companies menu prompt, exit 0.

All 15 public sources pinned with revisions/hashes in registry and examined in
docs/09B-dataset-research.md; 19 recorded sample-file SHA-256 hashes and byte
sizes matched temporary audit files outside the repo. No dataset ingested, no
model retrained, no chart mapped, no runtime/app change. Coverage matrix marks
all 17 Text families requiring fictional examples; 13 require context rules;
Rent has no admissible label source and Interest received is credit-side
context only.

Independent read-only QA found no factual, licensing, coverage, privacy or
mapping defect in the artifacts. QA found two validator defects: TypeError on
valid-JSON wrong types (unhashable enum/mirror/family/evidence values) and a
non-text matrix entry accepting an unexpected evidence field referencing an
excluded source. Added regressions; validator now rejects malformed types
with ValueError, checks strict zero/boolean fields and restricts route fields.
Re-ran focused 26 and full 102 active + 53 historical, all passed. Independent
QA re-check confirmed both findings resolved: 182 malformed-type probes all
rejected with ValueError (no crash/acceptance), representative CLI repros
returned exit 1 with INVALID and no traceback, non-text unexpected fields
rejected, focused 7/7 passed, summary unchanged. Raw research samples stayed
in temp only. No domain sign-off, MVP and expanded training HOLD. Next: owner
decision on Day 9B gate and original task 10 pending.

## Day 9B review | 28 December 2026 | day09b-reviewed

Reviewed f56dbb3 against 0767fbf. Day 9A and the frozen model are unchanged.
Added eight missing pattern and bank families to matrix v1.1. Local aggregate
check found no uncovered heads. Added source disposition checks for text
claims and regression tests. Four publisher spot checks only. No fresh
verification of every source file or licence. No ingestion or training.
Registry CLI passed, 14 focused, 104 active and 53 historical tests passed.
Restore LedgerSense-Day09B-Reviewed.bundle into a new directory.
Expanded training and MVP release remain on HOLD pending owner/domain review.

## Day 9C | 28 December 2026 | day09c-complete

Owner assigned fictional data preparation only. Base main 4a2e101.
Day 9B section 6 items 3-5, preparation toward G07/G08. Added
fixtures/uk09c.jsonl, docs/09C-manifest.json, docs/09C-review.md,
ledgersense/synthetic_review.py, tests/test_synthetic_review.py.
Updated README, HANDOFF and STATE. Python 3.12.10, SQLite 3.49.1,
scikit-learn 1.10.0. No dependency change. Commands from active venv.

- python -m ledgersense.synthetic_review returned 0. 114 cases, 54 families
  plus refunds. 48 candidate debits, 3 unknown credits, 50 challenge rows,
  13 controls. Zero training rows. First draft reused an invoice template
  across two families. Revised the customer remittance before freezing.
- python -m unittest tests.test_synthetic_review tests.test_dataset_registry
  returned 0, 15 passed. Initial test import failed before implementation.
- python run_tests.py returned 0, 110 active and 53 historical passed,
  no failures or skips. python -m ledgersense.local --temporary returned 0
  after opening the Companies menu and quitting.
- Checks apply to fixtures only. No classifier evaluation, domain approval,
  independent reviewer sign-off, production readiness or training approval.
  Next review fictional expectations and wider data needs with accountant.
  Original task 10 remains pending. Backup LedgerSense-Day09C.bundle.

## Day 9 closeout | 29 December 2026 | day09d-complete

Main restored in temporary Git metadata from 09b8802 (Day 9C). G07 and G08
experiment checks repeated. New docs/09D-review.md, docs/09D-manifest.json,
docs/09D-results.json, fixtures/uk09d.csv, ledgersense/day09_review.py,
tests/test_day09_review.py. Updated README, HANDOFF and STATE. No changes
to runtime, dependencies, model bytes, private inputs or Day 9C pack.
Windows Python 3.12.10, SQLite 3.49.1 and scikit-learn 1.10.0.

Successful commands in .venv (exit 0, no skips or failures):

- python -m pip check and python -m ledgersense --check --profile uk-gbp
- python -m ledgersense.train and python -m ledgersense.train --test
  in a fresh temporary directory with project root on PYTHONPATH. Identical
  candidate bytes, test/runtime JSON and validation except elapsed time and
  peak memory. Masked clustering repeated on 884 train rows.
- python -m ledgersense.day09_review verified the four pins. 120 fictional
  challenge cases, 88 merchants. Model 12/12 cue-rich shared probes, 9/56
  unwanted suggestions, 8/52 outputs beyond comparable labels. No tuning.
- python -m unittest tests.test_baseline tests.test_classifier tests.test_chart_audit tests.test_dataset_registry tests.test_synthetic_review tests.test_day09_review
  passed 43 focused tests. python run_tests.py passed 119 active + 53 historical.
- python -m ledgersense.local --temporary reached Companies then quit.
  python -m ledgersense.classifier returned fuel for SHELL PETROL and UNKNOWN
  for LOAN123 PETROL. GROVECAB BUS SOLD incorrectly suggested transport.

Initial new tests failed before module creation. Independent read-only QA
confirmed the counts and identified legacy text hidden by a fresh vendor
prefix. Reproduced before fixing. Added multiword residual matching and
regressions. Restricted comparable retail targets to 12 specific case IDs.
See docs/09D-review.md for remaining alias limits, review examples and
training gates. No chart approvals, expanded training or domain sign-off.
MVP HOLD. Next task 10 G08b offline company directory, with no live calls.
Backup LedgerSense-Day09D.bundle.
