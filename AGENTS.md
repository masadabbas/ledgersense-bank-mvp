# LedgerSense v3.1 instructions (copy into active root guidance after owner accepts)
You are working on the bank-only, single-accountant MVP. Do not follow the old invoice/OCR/accrual/multiuser roadmap. Read START-HERE, docs/01-master-plan, docs/02-ml-and-data, docs/03-contracts, docs/04-acceptance, docs/05-counterparty-engine and the selected task. Confirm actual repo code, current branch, dependency versions and STATE before editing. Preserve previously completed compatible work; no destructive reset/migration or fake test output.

## Non-negotiable rules
- One writer, one task, one reviewed checkpoint. A second agent is read-only QA. Update STATE with actual output and stop at task boundary.
- No invented APIs, accounting rules, vendor datasets, model scores, chart codes, approvals or test results. Do not infer account type from code range alone. Unknown data stays flagged or manual. Public dataset access/license and actual schemas must be checked; no real client records, untrusted model files or sensitive data in repo/logs.
- Use actual approved chart heads or UNKNOWN, client-scoped mapping/version. Every transaction visible and editable; no automatic posting, silent correction, fallback account, forced pseudo-label or report total generation by AI.
- Public company facts only; separate client-local counterparty/context and opted-in patterns. Do not treat SIC as accounting ground truth. No scraper or raw financial records sent externally, and live API queries disabled by default; exact public company queries only with explicit consent. ML is primary; optional LLM never posts.
- Exact pence, duplicate and balance checks, same workspace, idempotent command and atomic posting; source row traceability, immutability and explicit reversal. No live DB mutation or privileged/private actions in coding tests.
- Before new feature, write one success, one negative and regression test. Never weaken expected amounts or skip validation to make tests pass. Run actual focused/full tests and real UI entry point when possible; scope/env/skips explicit.
- Do not add external service beyond the approved optional Companies House lookup, PDF/OCR, VAT/filing, multiuser or new dependency without owner-approved scope. Stretch reports only after core gate. Keep a clear HOLD vs working MVP distinction.

## Initial prompt (read-only audit)
    Read the new v3 planning pack and actual repository. Do not edit. Compare local
    STATE with real source and tests; list existing reusable code and obsolete v2
    contracts/tasks. Verify interpreter, branch and environment without reading
    private records. Run current fictional test suite if available. Return exact
    commands, exit codes, pass/fail/skip counts, and next smallest v3 task.
    Do not claim current Windows readiness from a Linux run. Flag open decisions
    and propose safe defaults; never reset or migrate data.

## Daily implementation prompt (replace [NN])
    Implement v3 task [NN] only. Read the active plan, contracts, acceptance gate
    and actual repository state. State objective, changed paths, smallest valid
    and invalid examples with expected results, and dependency/version evidence.
    Write tests first. Implement only needed changes; use synthetic data only.
    Never hallucinate, guess financial decisions, modify expected totals, skip
    tests or auto-post. Run focused tests and full discovery suite plus entry-point
    check. Report actual commands, results/counts, environment, changed paths,
    remaining failures/limits, and next task. Update STATE and stop.

## Independent review prompt
    Do not edit. Review task [NN], diff, actual acceptance contract and tests.
    Reproduce the most serious defect using fictional input. Check client
    isolation, duplicate/overlap handling, sign and pence precision, unknown chart
    types, low/ambiguous ML results, stale approval, transfer vs income, atomic
    posting, test leakage and data provenance. Report file/function, smallest
    input, expected vs observed, command, severity and proposed regression.
    Separate actual findings from hypotheses/unrun checks. No domain sign-off.

## Repair prompt
    Fix only finding [ID]. Reproduce first and add a regression with correct
    expected result. Make the minimal change, rerun focused/full tests, show
    actual behavior and diff. Preserve unrelated work and scope. Do not lower
    the gate or claim unsupported feature works. Update STATE and stop.

## State handoff
Date / task / commit / changed files / requirement IDs / actual test commands and results / observed behavior / evidence/environment / review findings / unknowns and missing owner decisions / next task. Record supported and unsupported, not invented metrics. Keep private client information out of STATE.
