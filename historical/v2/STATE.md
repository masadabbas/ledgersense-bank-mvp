# Current handoff
Next task 03. Tasks 01 (Foundation) and 02 (Typed imports) completed and checked on Windows with fictional data. All 53 tests pass: six reference, twenty foundation and twenty-seven parser checks. Storage, desktop workflow and later application tasks remain pending. Use fictional data.
Assumptions to check on day 1: one business, one PKR bank account, positive balances or zero, expense bills on accrual basis, stable transaction IDs and separate review by an accountant before live use.

## Append per session
Date / task / requirement / changed paths / checks with counts / manual observation / outstanding risk / next action / checkpoint commit if available.

## 2026-12-17 / Task 01 / R6, foundation portion of T01

### Changes
- Created `.venv/` using the installed 64-bit Python 3.12.10; no optional ML packages installed.
- Added `ledgersense/__init__.py`, `ledgersense/settings.py`, `ledgersense/__main__.py`.
- Added `tests/__init__.py` and `tests/test_day01.py`; updated this handoff.
- Added explicit configuration loading, ten-account/identifier validation, literal-false safety switches, policy validation and the specified exact-byte configuration hash.
- Added `--check`, optional `--config-dir` and optional `--workspace`. An explicit workspace must already exist. The default probe uses the OS temporary directory. Each probe creates and removes only its own temporary child and checks writing, renaming and reading.
- CLI errors report recovery guidance without raw input, paths or tracebacks. Module imports perform no application file or database I/O.

### Commands and observed results
Run from `D:\LedgerSense-Project-Context\LedgerSense` in PowerShell. Commands below were executed individually.

```powershell
git status --short
py -3.12 -V
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -c "import platform, struct, sqlite3, tkinter; root = tkinter.Tk(); root.title('LedgerSense Tk verification'); root.update(); print('Python:', platform.python_version()); print('Architecture:', struct.calcsize('P') * 8); print('SQLite:', sqlite3.sqlite_version); print('Tk:', root.tk.call('package', 'require', 'Tk')); print('Tk window created, updated and closed successfully'); root.destroy()"
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m reference.core
.\.venv\Scripts\python.exe -m unittest -v tests.test_day01
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m ledgersense --check
.\.venv\Scripts\python.exe -m ledgersense --check --workspace .
.\.venv\Scripts\python.exe -m ledgersense --check --workspace fixtures\capture.txt
```

- Git status returned exit 1: this folder is not a Git repository. No checkpoint commit exists.
- Virtual environment creation succeeded. Python 3.12.10, 64-bit; SQLite 3.49.1; actual Tk package 8.6.15. A Tk window was programmatically created, updated and destroyed successfully.
- Before implementation: all 6 reference tests passed. `test_golden` compares the entire result to `fixtures/expected.json`; the example command printed the same six results. D1 suggests B1; D2 is ambiguous; D3 has variance; D4 suggests B5; D5 is blocked; D6 is unmatched.
- Tests were added before the application package. The initial focused run failed with `ModuleNotFoundError: ledgersense`, as expected. After implementation, all 20 focused tests passed.
- Final full suite: 26 tests passed (6 reference + 20 foundation), with no outstanding failures. Subcases cover all three unsafe switches, incorrect types, malformed configuration, account collisions, identifiers, old SQLite, wrong Python, Tcl failure and workspace failures.
- Both valid CLI workspace modes returned exit 0 and `CHECK OK`, versions and readiness information without paths. The first CLI output used a dash that rendered incorrectly in the Windows tool output; changed it to ASCII and reran the full suite and default CLI successfully.
- A fixture file supplied as the workspace returned the expected exit 1 and safe `WORKSPACE_ERROR`, with no traceback or path. The automated invalid-switch CLI check returns `BAD_CONFIG` before attempting the workspace probe.

### Two-minute owner check
1. Run `.\.venv\Scripts\python.exe -m ledgersense --check`. Expect `CHECK OK`, Python/SQLite/Tcl versions, ten accounts and all three safety switches disabled.
2. Run `.\.venv\Scripts\python.exe -m ledgersense --check --workspace fixtures\capture.txt`. Expect `WORKSPACE_ERROR`, because a text file is not a directory. The fixture stays intact.
3. Run `.\.venv\Scripts\python.exe -m reference.core`. Check D1/B1 and D3/VARIANCE against `fixtures/expected.json`.

These command observations were made through the terminal; no human visual UI review is claimed. The CLI checks Tcl initialization and Tk bindings without opening a window; the separate environment command above exercised an actual Tk window.

### Boundaries and next action
- Task 01 is complete. Full T01 acceptance is still pending: application empty-screen behavior belongs to the UI work, and unknown database schema rejection belongs to storage work.
- Windows ACL-denied access was simulated with PermissionError; actual restricted-directory ACL testing, network-disabled operation, installed-app packaging and all later workflow/UI/recovery checks remain unverified.
- No task-level blocker remains. Git checkpoints are unavailable until the owner initializes a repository.
- Next: Task 02 (R1, T02/T03), typed CSV parsers using integer paisa, limits and bank balance validation.
- Teaching example: if a fictional configuration enables automatic matching, startup rejects it before probing the workspace; a valid configuration lets the check report readiness without touching any business records.

## 2026-12-17 / Repository setup follow-up
- Owner requested Git initialization. Ran `git init -b main` from the project root successfully using Git 2.54.0.windows.1.
- `git status --short --branch` confirmed branch `main`, no commits and untracked project files. `git remote -v` returned no remotes.
- `git check-ignore .venv/ .env example.db example.sqlite private/ exports/ reference/__pycache__/` confirmed the existing ignore rules cover these paths. Example filenames were pattern checks only; no such data files were opened or created.
- Created local `.git/` metadata and updated this handoff. No commit has been created yet. Git checkpointing is now available.
- No application code changed, so the previously passing 26 tests were not rerun. Next task remains 02.
- Teaching note: initializing Git prepares local version tracking; files enter saved history only after staging and committing.

## 2026-12-17 / Task 02 / R1, parser portions of T02 and T03

### Changes and interface
- Added `ledgersense/ingest.py`, `tests/test_day02.py`; updated this handoff. Inspected the existing untracked project files and preserved prior work. No reference, fixture, configuration or contract files changed.
- Pure `parse_documents(raw, settings)` and `parse_bank(raw, opening_text, settings)` accept bytes and validated Settings, returning immutable typed rows and the raw-byte SHA-256 digest. They perform no file/database writes. Dates are `datetime.date`; money is integer paisa; original source strings and leading zeros are preserved.
- Strict ordered headers, UTF-8 with optional BOM, LF/CRLF, file/row/text limits, valid IDs/dates, quote grammar, required fields and within-batch duplicate IDs/identities are checked. NUL, control characters, embedded newlines, blank rows and malformed CSV are rejected. Error fields are `code`, `field`, `record` (header is record 1) and a safe recovery `message`.
- Inconsistent BILL arithmetic is retained as blocked evidence with signed `arithmetic_delta` = printed total minus calculated total. CPR amount components remain None, not zero.
- Bank checks enforce nondecreasing dates, one positive debit/credit side and running balance continuity from the supplied opening. Duplicate-looking rows remain present with grouped preview warnings. No partial parsed result is returned on failure.

### Commands and actual results
Commands executed individually from the project root in PowerShell:

```powershell
git status --short --branch
.\.venv\Scripts\python.exe -m unittest -v tests.test_day02
.\.venv\Scripts\python.exe -m unittest discover -v
```

- Tests were written first. The initial focused run failed with the expected `ModuleNotFoundError: ledgersense.ingest`. After implementation, 27 focused checks passed. Final full suite: 53 tests passed, zero failures (6 reference + 20 foundation + 27 parser).
- Cases include exact monetary boundaries, malformed amounts, blank versus zero CPR fields, incorrect final bank balance, same-ID and normalized-identity collisions, duplicate-looking bank rows, byte/row/field limits, invalid encodings, bare/unfinished quotes, BOM/CRLF and source instructions treated as inert text.
- Git reports branch main, no commits yet. No checkpoint commit was created.

### Two-minute terminal demonstration
This exact fictional-data command was executed successfully. The owner can rerun it from the project root:

```powershell
@'
from pathlib import Path
from ledgersense.settings import load_settings
from ledgersense.ingest import IngestError, parse_documents, parse_bank

settings = load_settings()
docs = parse_documents(Path('fixtures/documents.csv').read_bytes(), settings)
raw = Path('fixtures/bank.csv').read_bytes()
bank = parse_bank(raw, '10000.00', settings)
print('Documents:', len(docs.rows), '| blocked:', docs.blocked)
print('CPR reference:', docs.rows[3].ref)
print('D5 difference (paisa):', docs.rows[4].arithmetic_delta)
print('Bank rows:', len(bank.rows))
print('Opening / closing (paisa):', bank.opening, bank.closing)
print('Debit / credit (paisa):', bank.total_debit, bank.total_credit)
print('Duplicate warning:', bank.warnings[0].ids)
try:
    parse_bank(raw.replace(b'7820', b'7820.01'), '10000.00', settings)
except IngestError as error:
    print('Invalid final row:', error.as_dict())
else:
    raise AssertionError('Invalid final balance was accepted')
'@ | .\.venv\Scripts\python.exe -
```

Observed: 6 documents, 1 blocked; CPR reference `001234567890`; D5 difference 5000 paisa; 7 bank rows; opening/closing 1000000/782000 paisa; debits/credits 313000/95000 paisa; B2/B3 duplicate warning. The altered final balance returned `BAD_BALANCE`, field `balance`, record 8, with a safe recovery message. Source fixtures were unchanged; only in-memory bytes were altered.

### Remaining boundaries and next action
- Task 02 is complete; no outstanding parser-test failures. Full T02/T03 acceptance remains pending for database insertion and transaction behavior.
- The future file-reading adapter must read at most `max_file_bytes + 1` bytes. Current pure parsers receive bytes and enforce the byte limit before decoding; the demonstration reads only the small trusted fixtures.
- Repeat-import zero inserts, cross-file identity/ID collisions, overlapping statement periods, persistence and rollback require Task 03. UI confirmation of duplicate warnings, real-world bank adapters, customer-data validation and throughput benchmarks are not verified here.
- Next: Task 03, initialize the supplied SQLite schema and implement transactional imports in store.py/service.py.
- Teaching example: changing the fictional bank's final balance from 7820.00 to 7820.01 rejects the batch at record 8, while a bill whose printed total is wrong is retained as blocked evidence for review.
