# LedgerSense v3.1

Use this directory as the active Windows project. Read STATE.md for verified progress.
The approved work for Day 1 is the bank-only foundation. The original planning
package remains in planning/v3.1. Root docs and tasks are the working plan.
Historical v2 is isolated and must never be used to open v3 company data.

## Run from PowerShell in the project root

    .\.venv\Scripts\python.exe -m ledgersense --check --profile uk-gbp
    .\.venv\Scripts\python.exe run_tests.py

For a fresh checkout, create .venv with 64-bit Python 3.12 using
`python -m venv .venv` after confirming the interpreter version.
Day 1 needs only the standard library. The command checks the profile and
in-memory SQLite support. It does not launch a GUI or import data.

## Checkpoint

The portable Git history is in LedgerSense-Day01.bundle. Restore only to a
new directory with `git clone .\LedgerSense-Day01.bundle ..\LedgerSense-Day01-Restored`.
The bundle excludes the environment and both user inputs. Keep those inputs
private and outside version control. Only fictional data belongs in fixtures.
