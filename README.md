# LedgerSense v3.1 | Day 4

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
    .\.venv\Scripts\python.exe -m unittest tests.test_workspace tests.test_local tests.test_chart tests.test_statement
    .\.venv\Scripts\python.exe run_tests.py

Restore the source checkpoint to a new directory only.

    git clone .\LedgerSense-Day04.bundle ..\LedgerSense-Day02-Restored

For a fresh checkout use 64-bit Python 3.12 to run python -m venv .venv.
Day 4 uses only the standard library. The bundle excludes the virtual environment,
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


## Bank statement CSV preview

Open a company and press T. B copies the blank CSV and E copies the fictional
example into an existing local folder. Existing files are never overwritten.
Add a bank first to use P. Pick the bank and enter the CSV path and inclusive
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
can stop parsing earlier. Excel, reconciliation and saving imports are later tasks.
