# LedgerSense v3.1 | Day 2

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
   No imports, ledger entries or live lookups occur in this menu.

Persistent files live under %LOCALAPPDATA%\LedgerSense\v3.1\uk-gbp.
The local password check does not encrypt SQLite files. Use a protected Windows
account. Do not move or replace individual company files. A new successful
login invalidates the earlier session on its next operation.

## Verification and recovery

    .\.venv\Scripts\python.exe -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe -m unittest tests.test_workspace tests.test_local
    .\.venv\Scripts\python.exe run_tests.py

Restore the source checkpoint to a new directory only.

    git clone .\LedgerSense-Day02.bundle ..\LedgerSense-Day02-Restored

For a fresh checkout use 64-bit Python 3.12 to run python -m venv .venv.
Day 2 uses only the standard library. The bundle excludes the virtual environment,
user input files and all private data. It is a code backup only.

Root docs and tasks are active. planning/v3.1 preserves the original plan.
historical/v2 is isolated and must never open v3 company data.
