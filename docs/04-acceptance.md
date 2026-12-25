# Acceptance and release gates
## Verify before advancing
| ID | Test | Required result |
|---|---|---|
| G0 | Owner agrees assumptions, source chart pending or supplied, domain reviewer plan | Explicit status; no claims of verified real chart or code progress |
| G01 | Audit current repo, run preserved old tests and new profile checks | No destructive reset/migration; GBP separated from legacy; exact results logged |
| G02 | Create/open company A/B with same references; local login/logout and switch stale context | Separate records, paths, bank accounts and queries; no plaintext passwords/logs |
| G03 | Import chart code/name only; duplicate/blank/leading-zero code, ambiguous heads, create/retire head | Auto type suggestions; unresolved type flagged; only active validated heads can post; no historical mutation |
| G04 | Download blank and example; parse same fictional CSV and XLSX, invalid column/date/amount/formula | Identical normalized output, comprehensive row errors, no hidden skipping |
| G05 | Opening/closing and row balance, overdraft sign; duplicate exact/reimport overlap/genuine equal debits | Correct pence, reject wrong balance, duplicate resolved explicitly; no double record |
| G06 | Opening/adjustment and journal: one-penny imbalance, two debit/credit sides, stale, reverse twice, lock | Atomic, balanced, approved, immutable originals, invalid no ledger changes |
| G07 | Dataset license/schema, split audit, actual trained ML vs rules and majority; remove source leakage | Real manifests/results, grouped unseen evaluation, counts and limitations; no fake score |
| G08 | Unlabelled cluster experiment, group display, no label leakage or auto-post | Repeatable cluster artifact; sample count, representative groups, honest limits |
| G08b | Offline public-company lookup, SIC hints, alias/ties/no match; optional explicit live lookup with mock 429/timeout | Valid source and snapshot, no false entity confirmation, no private data in outbound query; offline fallback |
| G09 | Every row visible; use two charts, ambiguous code/type, out-of-scope desc, rules conflict, absent model | Only current active chart suggestions or UNKNOWN; flags and reasons visible; no fabricated label/score |
| G09b | Same merchant name different client/role/direction; loan/transfer/missing purpose; narrow approved repeat rule and invalidation | Only scoped context applies; candidate/UNKNOWN with reasons; no invented treatment or score |
| G10 | Preview + edit + approve, no approval before correction, selected batch and repeat click; loan/transfer | Only accepted valid rows post, exact event once; held rows remain visible, no hidden duplicates |
| G11 | Golden GL totals, date/account filter, running opening, source link, CSV and XLSX, formula-safe data | Exact approved money and source trace; reimport leaves totals unchanged |
| G12 | Full entry-point flow on two fresh fictional companies; app opens offline and without trained model fallback | Actual UI working (not mock); no cross-client leak |
| G13 | Backup frozen DB/source/config/trusted model manifests, corruption, restore elsewhere, crash rollback | Restore hashes/counts/journals/bank balances agree; corrupt restore fails safely |
| G14 | Independent ACCA confirms some fictional treatments; usability and benchmark | Actual reviewed decision and measured time/error vs normal work; no approval by proxy |
| G15 | Release candidate Windows rehearsal and academic model demo | Core gates verified, actual pass/fail/skip counts, README and limitations; unresolved critical gate means partial/HOLD |
| G16 stretch | Trial Balance and cash P&L using GL, period filters, zero net TB, loan not income | Exact expected totals in fixture; correct inclusive period; no duplicated entries |
| G17 stretch | Balance Sheet opening and current result, reported incomplete if unavailable; PDF/XLSX | Assets = liabilities + equity including period result once; no unsupported compliance claim |
| G18 stretch | Correction history, optional client-specific learning; retrain/rollback/no leakage | No cross-client change or silent promotion. If no time, explicit deferral |

## Golden synthetic example (assumes approved chart and treatments)
Template fixtures show one company with two bank accounts. Start main bank £1,000 and savings £0, manually approved opening equity £1,000. Main statement has six bank lines; savings statement one linked transfer line. The expected approval is fictional, not evidence of ACCA review.

| Event | Dr | Cr | GBP |
|---|---|---|---:|
| Opening | Main Bank | Opening Equity | 1,000 |
| Sale received | Main Bank | Service Income | 500 |
| Rent paid | Rent Expense | Main Bank | 200 |
| Loan received | Main Bank | Bank Loan | 1,000 |
| Fee | Bank Charges | Main Bank | 10 |
| Equipment purchase (fictionally approved capital treatment) | Computer Equipment | Main Bank | 300 |
| Transfer main→savings | Savings Bank | Main Bank | 100 |

Expected totals: 7 journals, 14 lines, both sides £3,110 (311000 pence). Main bank £1,890 (189000), savings £100 (10000), total cash £1,990. Main bank statement opens £1,000 and closes £1,890; savings opens 0 and closes £100. Transfer links both source rows to two bank lines of one entry. Reimport must not add a journal. Loan receipt is not income. Opening is not income.

Stretch report outputs, if all fixture facts approved and no other missing balances: Trial Balance closing debit balances: Main £1890, Savings £100, Equipment £300, Rent £200, Bank Charges £10 = £2500. Credit balances: Loan £1000, Opening Equity £1000, Service Income £500 = £2500. P&L for Jan: revenue £500, expenses £210, result £290. Draft BS: assets £2290, liabilities £1000, opening equity £1000 + current profit £290, total liabilities/equity £2290. No depreciation/tax implied, capital treatment is illustrative. Actual business treatment requires review.

## Extra stress tests
- £100 opening; two genuine £12.50 debits same merchant/date distinct references; closing £75. Second overlapping export contains one payment. Keep exactly two after reviewed overlap; don't drop genuine match or add third.
- Malformed late row, mismatched statement closing by 1 penny, signed overdraft, zero amount, duplicate code with leading zero, imported spreadsheet formula, wrong bank/client, missing model, contradictory mapping and stale approval.
- Transfers with one side absent or uncertain; show unresolved, not income/expense guess. Loan repayment no split evidence -> hold. Amazon ambiguous -> possible heads and reason. Reviewer corrects ordinary suggestion and approves; a repeat approval rejected/idempotent.
- Recompute opening, date filter and net balances independently from posted rows. Tests measure accounting correctness separately from ML accuracy.

## Release decisions
- PASS means observed actual command/manual result with evidence. Record task, exact build/commit, expected/actual, command, environment, counts, dates, reviewer and limitations. Not run is not pass.
- Mandatory: tested chart and template -> row import -> classifier suggestions and review -> explicit approve -> balanced GL -> export -> restore, two clients, actual Windows run, trained ML evidence. Core GL takes precedence over extra reports.
- No real/production claim from fictional cases. Do not deploy or handle private records without permitted data controls and independent domain review.
- HOLD for duplicate/missing accepted data, wrong posted amount/type/date, cross-client leak, approval bypass, private leakage, unbalanced ledger, failed restore, fake ML results. Fix and add regression before advancing.
- Keep week 4 for submission and demonstration; no optional feature that destabilises the core.

V3.1 additional gates and tests are in docs/05-counterparty-engine.md and fixtures/counterparty-cases.csv. Keep directory matching separate from accounting accuracy. All API tests use mock public queries unless an explicitly authorised setup test; no client fields leave the device.
