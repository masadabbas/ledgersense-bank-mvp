# LedgerSense v3.1 | Day 9 complete

See the [Day 9 results and review queue](docs/09D-review.md).
Run `python -m ledgersense.day09_review` for the offline challenge summary.
The next task is the offline company directory.

Verify the [fictional review pack](docs/09C-review.md) with `python -m ledgersense.synthetic_review`. Training stays on HOLD.

## Start from PowerShell

    Set-Location D:\LedgerSense-Bank-MVP-v3.1
    .\.venv\Scripts\python.exe -m ledgersense.local --temporary

Practice mode discards all entries on exit. For a persistent local workspace,
omit --temporary. Use fictional data during development. The console is the
current interface. The desktop screens will come later.

1. Choose and confirm a local password (12 to 256 characters). Input stays hidden.
   One accountant uses this installation. There is no password recovery UI yet.
2. Enter N, a company name and the fiscal start date in YYYY-MM-DD format.
3. Enter the company number. Use B to create a bank alias such as Main.
4. Use S to switch companies, L to sign out and Q to quit. Close the terminal
   or press Ctrl+C to exit at the password prompt.
5. A bank awaits its chart link until the chart service confirms an eligible head.
   Statement previews do not save rows, create ledger entries or make live lookups.

Persistent files live under %LOCALAPPDATA%\LedgerSense\v3.1\uk-gbp.
The local password check does not encrypt SQLite files. Use a protected Windows
account. Do not move or replace individual company files. A new successful
login invalidates the earlier session on its next operation.

## Verification and recovery

    .\.venv\Scripts\python.exe -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe -m unittest tests.test_workspace tests.test_local tests.test_chart tests.test_statement tests.test_reconcile tests.test_imports tests.test_journal
    .\.venv\Scripts\python.exe run_tests.py

Restore the source checkpoint to a new directory only.

    git clone .\LedgerSense-Day09D.bundle ..\LedgerSense-Day09D-Restored

For a fresh checkout use 64-bit Python 3.12 to run python -m venv .venv.
Then run .\.venv\Scripts\python -m pip install -r requirements.txt. The bundle excludes the virtual environment,
user input files and all private data. It is a code backup only.

Root docs and tasks are active. planning/v3.1 preserves the original plan.
historical/v2 is isolated and must never open v3 company data.


## Chart of accounts

1. Open a company, press C, then I. Enter fixtures\chart-example.csv for practice.
   The importer accepts UTF-8 code,name CSV or a single plain XLSX worksheet
   with code,name or CODE,DESCRIPTIONS headers. Use text cells for leading zeros.
   Formula cells, merges and custom numeric formats are unsupported. Limit 4 MiB.
2. Review each suggestion. Enter a displayed code to correct it. BANK is a
   bank/cash asset eligible for linking. HOLD and HEADING stay unavailable.
   Press Enter to finish and type YES to save. Any other response cancels.
3. V lists saved heads. A adds a new head. E edits a previously unused,
   unlinked head, including a held one. R archives a head and preserves its
   history. Codes cannot be reused. Import adds new codes only.
4. L links a company bank to a confirmed BANK head. The mapping is protected
   once linked. P records local party roles and aliases, with an optional public
   number. Replacing roles replaces the alias list as well. No online search.
5. Q returns to the company. Recheck the selected company before each import.

The importer uses name rules and previously confirmed mappings in that company.
These suggestions require accountant review. No transaction model runs here.


## Bank statement CSV and Excel preview

Open a company and press T. B copies the blank CSV and E copies the fictional
example into an existing local folder. Existing files are never overwritten.
Add a bank first to use P. Pick the bank and enter the CSV or XLSX path and inclusive
period. For the example use 2027-01-01 through 2027-01-31. Review every page
with Enter. Q stops the preview. The preview is read-only and unverified.

Use these six columns in order with UTF-8 encoding, optionally with BOM.

    date,description,money_out,money_in,reference,running_balance
    2027-01-01,Demo,0.01,,0010,-0.01

Keep dates chronological in YYYY-MM-DD format. Exactly one side must be
positive. Use plain decimals with up to two fractional digits, no grouping.
The opposite side may be zero or empty. A reference is optional. Keep leading
zeros as text. Fill every running balance or leave them all blank. Only
running balances may be negative. Invalid rows reject the whole preview.

Per-file safeguards are 8 MiB, 50,000 transactions and 4,096 characters per
record including line endings. Description and reference limits are 1,024 and
256 characters. Amounts and directional totals must fit 9,223,372,036,854,775,807
pence in magnitude. Up to 100 validation issues are reported. Structural errors
can stop parsing earlier.


## Verify balances

In T, X saves the blank Excel file and D saves the fictional example.
Use one visible Transactions sheet. Save descriptions and reference numbers
as text. Use real date cells without times or ISO date strings. Use plain
amounts. The fixed template excludes formulas, hidden rows, merged cells,
external links, macros and extra worksheets. The XLSX size limit is 8 MiB
compressed and 32 MiB expanded, with the same 50,000 transaction limit.

P previews the rows without reconciliation. V checks balances in CSV or
Excel. For practice choose fixtures\main-statement-example.xlsx and the
January 2027 period. Check the suggested opening of 1000.00 against the bank
statement, type YES or supply the actual amount, then enter 1890.00 for closing.
An empty answer leaves the preview unverified. No preview saves transactions.

The suggestion subtracts the first signed transaction from its running balance.
When running balances are absent, enter both amounts manually. Check every
suggestion against the original statement. Matching totals cannot prove that
all transactions are present.

## Save a statement for review

1. Choose T, then I and select the bank. Use the same fictional January example
   as above. Confirm the period and balances. An adjacent statement for the same
   bank supplies a suggested opening. Gaps require checking the original.
2. Review the rows. For overlapping exports, choose the matching original row
   for each copy. Enter a blank response to cancel. Conflicting references,
   balances or descriptions and new rows inside accepted periods are held.
   Split earlier missing periods into separate statements. Correcting an
   accepted statement is outside this release.
3. Type IMPORT to save. H lists the selected bank's history, including original
   counts, new rows and warnings at import time. Renaming the file does not
   create another batch. Matching exports in another format retain separate
   evidence links. Keep original files separately. Only their names, digests,
   statement metadata and parsed rows are stored.

Statement imports never post journals. Practice mode discards data on exit.

## Manual journals

In a temporary company, confirm the fictional chart first. Press J in the
company menu. O creates an opening and A creates an adjustment. Enter the
date and reason. Use an exact listed account code and fill only one side
per line. Press Enter at the next code prompt to review the complete entry.
Type POST to approve or press Enter to cancel. No attachment is required.

For practice only, debit 1000 by GBP 100 and credit 3000 by GBP 100 using
the example chart. The operator selects both heads. Never infer the other
side from a bank statement alone. H shows event IDs, dates, UTC history,
reasons and original account details. Check H before re-entering an
interrupted command. Each newly entered journal has a new event ID.

R takes the original UUID, date and reason. Review the inverse before
typing POST. The original remains visible. A reversal can use the original
account snapshot even after archival. L requires LOCK to close all dates
up to and including the chosen day for the current company. Locks only
advance. There is no unlock command. Corrections require an open date
on or after the original. These are demo policies pending accountant review.

## Offline ML baseline

    .\.venv\Scripts\python.exe -m ledgersense.baseline

Runs the validation comparison on the frozen synthetic sample. See
[dataset audit and attribution](docs/08-data.md) and [results](docs/08-manifest.json).
The sample adapts JALAPENO11's Megathon Green Customer Insights under CC BY 4.0.
No application data is read.

## Try the trained classifier

    .\.venv\Scripts\python.exe -m ledgersense.classifier

Enter fictional text such as SHELL PETROL, LONDON BUS, WATER BILL or LOAN123 PETROL.
Press Enter on a blank line to leave. This standalone experiment suggests
three broad categories or UNKNOWN. It cannot post or classify uploaded files.
See the [model card and reproduction steps](docs/09-model.md).

## Audit chart coverage

    .\.venv\Scripts\python.exe -m ledgersense.chart_audit "ACCOUNTS HEAD.xlsx"

Open the printed HTML path in your browser. The report is private and stored
outside the source checkpoint. Repeated runs preserve earlier reports. Use the
filters to find partial ML clues, unresolved types and duplicate name warnings.
See [coverage and data priorities](docs/09A-coverage.md). No account is approved
or changed by this command.

## Dataset registry and coverage

    .\.venv\Scripts\python.exe -m ledgersense.dataset_registry
    .\.venv\Scripts\python.exe -m unittest tests.test_dataset_registry

Matrix v1.1 includes pattern-based families and bank links. Coverage means a review route exists. All mappings remain unapproved.

Read-only validation of the [Day 9B dataset registry](docs/09B-dataset-registry.json)
and [category coverage matrix](docs/09B-coverage-matrix.json). The
[research report](docs/09B-dataset-research.md) records pinned sources,
licences, duplicate/leakage controls and unresolved categories. It does not
train a model, ingest public rows, open a workspace or approve any chart
mapping. Expanded training remains on hold. Task 10 can proceed offline.
"# ledgersense-bank-mvp" 
