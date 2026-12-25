# LedgerSense | Start here
**Development context v1 • 17 December 2026 • Muhammad Asad Abbas**

Build a private Windows desktop assistant that answers two questions. Which expense account fits this bill? Which statement line might pay it? A person decides both. The first useful result is a reviewed file a bookkeeper can check against their records.

This folder contains a plan, contracts, small runnable examples and checks. The desktop app, production importers and trained customer models are work for the sprints. The examples use invented data. Keep this folder as your repository root. Avoid copying earlier chat instructions into it.

## First 15 minutes on Windows 11
1. Extract the entire ZIP to a short local path outside OneDrive, e.g. C:\dev\LedgerSense. Open that folder in VS Code or Antigravity. Open a PowerShell terminal there.
2. Use 64-bit Python 3.12 with Tcl/Tk. If the launcher is missing, use the full path to python.exe in the first two commands. No activation or PowerShell policy change is needed.
3. Run these commands individually. Close the Tk test window to continue.

~~~powershell
py -3.12 -V
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m tkinter
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m reference.core
git init
git status --short
~~~

Expect six passing checks before development and the same six results as fixtures/expected.json. D1 should suggest B1. D3 must stay unresolved. If discovery reports zero, check the folder and reference/__init__.py. If SQLite is older than 3.37, use a Python build with newer SQLite for STRICT tables. On Mac use python3.12 then .venv/bin/python. Windows is the primary target. This pack was checked on Linux.

4. Read docs/01-product.md and docs/02-plan.md. Paste tasks/01.md into your coding assistant with this folder open. For a chat without filesystem access attach AGENTS.md, STATE.md, that task and only its named public inputs. Never attach private files. Review the diff yourself. Keep a local Git checkpoint after each passing task.
5. When you reach ML, run the optional example using the same virtual environment. Install only while working with public fixtures.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m reference.ml_smoke
~~~

The two pinned packages describe the tested direct dependencies. A Windows install and transitives still need verification. Record the resolved environment using pip freeze after a clean pass. Never treat this toy experiment as a customer benchmark.

## Where to look
| Question | File |
|---|---|
| What changed from Gemini? | docs/01-product.md and docs/11-roadmap.md |
| What do I do today? | STATE.md, docs/02-plan.md, tasks/NN.md |
| How does it fit together? | docs/03-design.md, reference/schema.sql |
| What counts as valid input? | docs/04-contracts.md, fixtures/ |
| Which suggestions are allowed? | docs/05-decisions.md, config/ |
| How do I train and measure both models? | docs/06-learning.md, templates/ |
| What does a reviewer see? | docs/07-screens.md |
| How do I prove it works? | docs/08-acceptance.md, docs/09-operations.md |
| How do I use AI safely? | AGENTS.md, docs/10-agent-guide.md |
| Where are external references? | docs/12-sources.md |

A GL is a general ledger account. A debit on this bank statement means money went out. CPR here means a Computerized Payment Receipt. Matching evidence to a bank debit does not verify tax compliance. A fixture is a fixed example with an expected answer.
