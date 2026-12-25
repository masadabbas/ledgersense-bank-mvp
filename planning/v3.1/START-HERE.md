# LedgerSense v3.1 | Bank-statement-only MVP + Counterparty Knowledge
**25 December 2026 | Planning package for Muhammad Asad Abbas**

This package supersedes the earlier v3 and accrual/invoice/OCR/multi-user roadmaps **once you approve it**. It is a specification and implementation guide, not a finished application or trained model. The previous 87-file v2 source archive remains unchanged. On December 23 its 60 archived tests passed on Linux, but those tests do not establish a working UK app or your current Windows progress.

## First actions
1. Read `docs/01-master-plan.md` and `docs/02-ml-and-data.md` and `docs/05-counterparty-engine.md`. They define the current requirements and labelled/unlabelled strategy.
2. Read the assumptions and settle any remaining choices before committing to the platform, region and bank-account scope. Recommended defaults: UK/GBP first, single local Windows accountant, multiple bank accounts per company in one currency.
3. Keep a local checkpoint of your current repo. Review actual code and tests. Copy this package under a new `planning/v3.1/` folder; do not overwrite code, STATE.md or old data. After approval, make this scope the sole active roadmap and archive v2 tasks/contracts as historical. Preserve compatible tested parsing, money, reporting and database code; never blindly merge old accrual tests as v3 requirements.
4. Give the coding agent `AGENT-INSTRUCTIONS.md`, the master plan, data contract, QA and only the next task from `tasks/`. If approved, copy the agent instructions into the active root guidance. Never run two writers.
5. `fixtures/` contains a synthetic chart, statement templates and independent expected results. The actual chart CSV is still awaited. Do not use the illustrative codes as the real chart or mistake demo data for real training labels.
6. Deliver the compulsory GL + working classifier by the end of Day 15. Reserve Days 16–18 for tests and demo. Days 19–21 are stretch for reports only if all critical gates pass; week 4 is submission.

## Files
- Master plan, ML/data strategy, fixed template/service contracts, counterparty knowledge and API design, QA/release gates.
- 18 core work sessions + three conditional stretch tasks.
- Copy-ready implementation, audit and repair prompts.
- CSV and XLSX fictional examples, plus explicit expected ledger and stretch report totals.

No live data, model files or implementation has been changed. No public dataset rows have been downloaded, trained on or inspected beyond the publisher's public documentation.
