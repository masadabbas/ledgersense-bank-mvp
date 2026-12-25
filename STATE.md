# LedgerSense v3.1 handoff | 25 December 2026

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
