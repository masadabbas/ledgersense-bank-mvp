# LedgerSense v3.1 — bank-to-ledger implementation plan
**25 Dec 2026 · UK-first academic MVP · Proposed 18–21 focused work sessions**

## 1. What we are building
One accountant operates LedgerSense and creates multiple client companies. Each company's bank accounts, uploaded statements, chart of accounts, suggestions, decisions and ledger remain isolated. Accountant uploads CSV or XLSX in fixed downloadable format; system validates all rows, automatically predicts an account head and type for every transaction, displays the entire batch, highlights uncertainty or accounting problems, permits correction, then posts only explicitly approved entries. The main deliverable is a correct General Ledger. The ML classifier is a real trained component, not a prompt-only demonstration. Trial Balance, cash-basis management P&L and draft Balance Sheet are stretch reports after the core is complete.

The product is a bank-transaction bookkeeping assistant, not a bank statement reader for arbitrary files, invoice system, nor full statutory accounting application. Industry inspiration: [Xero bank reconciliation](https://central.xero.com/0/article/About-auto-bank-reconciliation-powered-by-JAX) combines matching, rules, history and predictions; [QuickBooks categorisation](https://quickbooks.intuit.com/learn-support/en-uk/help-article/banking/categorise-match-online-bank-transactions-online/L1bTafTz3_GB_en_GB) suggests categories for human review. Their descriptions are not proof of a particular proprietary implementation. LedgerSense's differentiator to validate is a simple local workflow with custom chart, all suggestions visible, controlled approvals and exact ledger arithmetic.

## 2. Final scope and assumptions
| Decision | Status |
|---|---|
| One accountant login; multiple separate companies; no client-side or other user accounts | Confirmed |
| Only bank statement CSV/XLSX with downloadable fixed template | Confirmed; no PDF/OCR or arbitrary formats |
| Chart CSV contains codes and names; accountant can add new heads | Confirmed; infer types automatically and flag ambiguous mappings |
| System suggests every transaction's head/type, displays all rows and flags; accountant can edit any row and explicitly approve | Confirmed |
| Cash-basis management reports and IFRS-informed classification; future accrual support | Confirmed; no claim of full IFRS compliance |
| Mandatory GL; Trial Balance, P&L and Balance Sheet if time remains | Confirmed |
| Manual opening balances / adjustments approved, no supporting-document attachment required | Confirmed; record reason and approval, not fabricated evidence |
| Use existing labelled and unlabelled datasets if eligible; no assumption ACCA will supply a labelled dataset | Confirmed |
| Counterparty knowledge | Confirmed v3.1 addition: offline Companies House/SIC directory, per-client relationship and approved patterns; optional explicit live lookup |
| Approved correction learning | Store and reuse narrow opted-in patterns in core; model retraining optional |
| Submission in week 4 | Confirmed; exact date and daily hours unknown |
| UK/GBP first, single currency per company; Pakistan later | Recommended assumption based on UK data preference; confirm before profile lock |
| Windows local-first desktop with PySide6 + SQLite | Recommended assumption based on v2 and single operator; verify before UI work |
| Multiple bank accounts per company, transfers within same currency | Recommended assumption; at least one bank supported; unresolved transfers held, no double expense/income |
| PDF and editable Excel/CSV report exports | Recommended; GL CSV/XLSX required, PDF after working export; stretch reports only when enabled |

Do not implement cloud hosting, multi-user roles, client portals, invoices/receipts, VAT filing, automated tax determination, arbitrary statement layouts, PDF extraction/OCR, live banking, FX, or a large LLM/RAG service. No subscription, quotas or billing. If time runs short, cut optional reports/feedback learning, not data validation or posting safeguards.

### Accounting boundary
IFRS-based financial statements generally require accrual recognition ([IFRS for SMEs education material](https://www.ifrs.org/content/dam/ifrs/supporting-implementation/smes/module-02.pdf#page=34)). UK cash-basis tax eligibility is not universal; [HMRC guidance](https://www.gov.uk/simpler-income-tax-cash-basis/who-can-use-cash-basis) excludes limited companies, for example. Confirm entity and jurisdiction before private use. Bank statements show cash movements, not all liabilities/assets, capitalisation facts, non-bank cash or payments not appearing in that account. Reports are cash-basis management outputs, labelled partial/draft if openings or other facts missing. No statutory compliance or tax advice claim. No invented balancing entry.

## 3. User workflow and screens
1. First-use accountant setup / sign in: local password hashed with vetted library, never stored plaintext; device/file protection still necessary. Dashboard lists company name, currency, last import, items pending and ledger status.
2. Create company: name, stable ID, fiscal-period start and reporting basis. Open the selected company; show identity prominently. Switching clears pending UI state and stale worker results.
3. Configure chart: upload code/name CSV. Validate unique codes and names; preserve codes as text (leading zeros), allow new heads. System infers account type using a known account taxonomy, approved mappings and semantic name matching. Exact unique mappings can show suggested type; conflicting or unknown mappings have a flag. Accountant can correct/approve chart batch. Applied type follows stable account ID; it is not guessed anew per transaction. Never accept a contradictory account type for an established head.
4. Configure bank account (belongs to client, maps to a bank/cash ledger head); download blank template and fictional example. Show required date, description, money-in/out, optional reference/balance, and import metadata for opening/closing.
5. Upload CSV/XLSX; validate file and headers, preview every original row, date, amount, opening/closing and duplicates. Invalid rows block affected import batch rather than disappear. Show row number/reason. Explicit commit of valid source creates review records, not ledger lines.
6. Generate suggestions in background. Normalize text; detect existing matches and potential transfers first, then approved private context, public company-directory candidates, rules, trained model and chart-specific mapping, conflicts and uncertainty. Each row shows original description, direction/amount, suggested account code/name/type, reason, model/rule version, review flags and status. If no defensible chart candidate exists, show UNKNOWN with likely alternatives if any. Never create a head silently.
7. Accountant reviews all rows, filters flagged ones, edits any account, checks bank accounts, handles duplicates and sees debit/credit preview. Bulk approve selected eligible rows only after preview and explicit confirmation; flagged/unresolved rows must be resolved or held. Only approval+successful posting creates entries. Use idempotent commands, lock revision, record who/when. Post fails as one atomic selected batch or unchanged. No hidden automatic accounting action.
8. General Ledger: account and date filters, opening and running balance, journal ID, source batch/row, original bank text, debit, credit. Reversals add new records with reason, never overwrite approved history. Export approved ledger to CSV/XLSX; PDF if ready. Save private backups, verify restore.
9. Stretch: Trial Balance generated from the same posted ledger; P&L aggregates income/expenses by period; Balance Sheet aggregates assets/liabilities/equity as of date, includes current-period result exactly once. Report status flags known missing opening/adjustments. Edit via reviewed underlying classification/adjustments, not overwriting calculated report totals.

## 4. Architecture
```
PySide6 local desktop (owner dashboard, chart, import, review, GL)
                  |
Typed application services (workspace, ingest, propose, approve/post, reports)
        |                 |                    |
CSV/XLSX parser       Classification engine   Deterministic ledger
strict validation     rules + TF-IDF/LR       exact pence, posting/reversal
        |                 |                    |
      SQLite per-client DB + local private files and trusted model manifests
                  | 
              backup/restore
```
Recommended Python 3.12 x64, SQLite/standard library csv, decimal, hashlib, openpyxl for Excel, PySide6 for UI, scikit-learn with TF-IDF + Logistic Regression (CPU). Use openpyxl and a verified PDF library or Qt PDF printing for export, not cloud APIs. Choose installed versions deliberately after small Windows smoke check and license review; record exact versions. User's stated laptop is HP Omen i7-13620H, RTX 4050 6 GB, 16 GB RAM. CPU-first; no mandatory GPU. Actual performance not measured. Use offline indexed Companies House/SIC lookup and client-local relationship history. Optional manual API fallback only with approved public-name query. Optional local LLM Qwen3-4B remains a benchmarked stretch adviser; no cloud AI. See docs/05-counterparty-engine.md.

Use separate per-company database and evidence directory with generated internal IDs, strict workspace selection. Central local catalog holds company IDs/path mapping and accountant account, no cross-company financial joins. Every financial command validates the active workspace, bank account and chart. Constrain file/path access; SQLite per-operation connections, foreign_keys ON, explicit transaction boundaries, serialized writer. One UI process, background model work never writes ledger directly. Public directory stores only public company facts separately; per-client relationship/patterns stay isolated. Private data stays outside the coding-agent repo and backups stay local. Audit trail is application-enforced; the device owner can still alter files, not tamper-proof security. Encrypt disk/backup as appropriate; no real-client trial without authorization and privacy checks.

### Reuse existing v2 work
The archived v2 tests verified legacy PKR parsing/settings and separately tested UK design examples. Keep original 60 tests and fixtures intact when relevant, preserve already implemented reusable parser/config logic. Build a new explicit v3 profile; never interpret old PKR data as GBP, invent migrated account types, or run old accrual/invoice/OCR tasks. Inventory actual current local branch first. Implement v3 services as compatible additions/refactors with focused regression tests. No live DB migration unless specifically needed, backed up and independently tested.

## 5. Financial logic and ML boundary
The model predicts economic category/head, not debit/credit amounts or financial reports. A bank feed line contains a cash direction from the business perspective. Debit and credit in double-entry are separate from bank-column terminology. For a new £150 reviewed utilities payment, Dr Utilities £150, Cr Bank £150. For a £500 reviewed sale receipt, Dr Bank £500, Cr Sales £500. Loan receipt is liability, not income; repayment needs principal/interest split or hold. Own-account transfer is neither income nor expense and must not be duplicated when both statements are uploaded.

Classification engine:
- Infer chart types from account name and approved ontology, not arbitrary account-code ranges. Establish chart code→type map once; accountant can review/correct batch. No transaction-level type independently overrides a head.
- Detect duplicate records, known posted entries and same-client internal transfer candidates before ordinary classification.
- Resolve counterparty locally: approved client aliases and role/pattern first, then indexed Companies House record/SIC and optional explicit public-company API lookup. Company activity is only a clue; missing transaction purpose remains flagged.
- Rules cover narrowly recognizable ordinary events; conflicts and contextual risks (tax, transfer, capital vs expenses, personal spending/refunds) flagged even if model high confidence.
- Train text classifier from eligible labelled data on a stable semantic taxonomy, not client-specific account numbers. Map category to active head candidates using name/type/synonym, direction and explicit mapping where needed. Unique clear mapping may be high priority; ambiguous mapping -> review.
- Unlabelled data: discover recurring normalized text clusters with TF-IDF and MiniBatch K-Means, grouping for reviewer rather than treating each cluster as a correct accounting label. Optional semi-supervised learning only as comparison after core classifier exists; see ML plan. No auto-posting from either path. A narrow, opted-in repeat pattern may be saved after explicit review; full model retraining is optional.

For multiple client charts, never retrain a universal model for every uploaded file. Store common taxonomy -> current client's actual code mapping separately. Two customers may each use code 5000 for different accounts. The system auto-suggests mapping at chart setup; correct once and reuse. If mapping missing, proposed alternatives are labelled as such instead of fabricated codes. All predictions restricted to current client's active heads or UNKNOWN.

## 6. The three-week working schedule
18 core focused sessions (rough planning assumption 4–7 h each, 72–126 h; 6 h average ≈108 h). Stretch days 19–21 (up to 18 more hours). Exact availability unknown. Do not promise every report before GL is proven. Keep week 4 as submission and buffer. Each session is one coding task; review and run the tests before next. Use tasks/01–21, not old v2 task numbering.

| Session | What is delivered | Gate |
|---|---|---|
| D0 (initial short planning) | Verify actual repo, approve v3 scope; request chart CSV; settle UK/GBP/Desktop/multi-bank defaults; ACCA confirms handful of fictional treatments, not a labelled dataset | G0 |
| 1 | Source audit, dependency plan, v3 profile, preserve historical tests | G01 |
| 2 | Local login and isolated company workspace/storage services | G02 |
| 3 | Chart code/name import, unique keys, type suggestions, add/edit/archive; private party/pattern schema | G03 |
| 4 | Downloadable template plus strict CSV parser and deterministic normalized rows | G04 |
| 5 | Excel parser, opening/closing verification, invalid batch errors and preview | G04–05 |
| 6 | Commit imports, row provenance, duplicate/overlap/reimport handling | G05 |
| 7 | Accounting kernel (exact pence, opening/adjustment commands, balanced immutable journal, lock/reversal) | G06 |
| 8 | Classifier dataset audit, taxonomy and preprocessing, grouped split, rules baseline | G07 |
| 9 | Fit real TF-IDF+LR supervised model; evaluate/model card; 60–90 minute unlabelled clustering experiment | G07–08 |
| 10 | Offline Companies House/SIC index, name resolution; optional explicit public API lookup with cache and safe fallback | G08b |
| 11 | Hybrid suggestion service: client context, public facts, rules, classifier, chart mapping, flags | G09 |
| 12 | All-row review, flags, relationship clarification/opt-in repeat pattern, editable draft and explicit approval | G09–10 |
| 13 | Post accepted rows once, verify full bank-to-ledger and transfer handling; GL service | G10–11 |
| 14 | GL UI, date/account filtering and running balances, CSV/Excel export | G11 |
| 15 | Complete accountant dashboard, integrated flow, two client isolation and offline test | G12 |
| 16 | Backup/restore and crash/invalid inputs, complete negative suite | G13 |
| 17 | Reviewer blind golden cases, usability/timing, classification error report. No private data uploaded | G14 |
| 18 | Feature freeze and release rehearsal; actual Windows demo, ML report, fix critical bugs | G15 |
| 19 stretch | Trial Balance (deterministic GL query) and cash-basis P&L, filter/export; only if core passes | G16 |
| 20 stretch | Draft Balance Sheet with approved openings/adjustments and current-period result; PDF export if feasible | G17 |
| 21 stretch/buffer | Either correction learning or finish report/QA, not both if time is tight. Rehearse actual submission | G18 |

Target: core vertical slice ready by end of Day 15 and 3 days for hardening. If dataset access blocks Day 8, use licensed synthetic benchmark plus deterministic rules and preserve clear limitations; do not delay ledger. If account CSV not ready, develop using included synthetic fixture. Avoid mandatory local LLM, large model pretraining or external API dependency. If public data is unavailable/too large, use a verified small local index or synthetic fixture; explicit live API remains optional.

## 7. What to confirm with ACCA (20–30 min, not data annotation)
- Actual company type, jurisdiction, cash-basis policy, fiscal period and currency; cash-only/statement coverage.
- Chart CSV's actual codes/names, any non-postable headings/control accounts, correct types for ambiguous heads, new head governance.
- Which common bank descriptions can identify an account with enough context, which need review; loans, transfers, capital, refunds, cash withdrawals, tax/VAT, equipment, mixed uses.
- Bank template fields and sign conventions; opening and closing; multiple statements and overlap; acceptable duplicate resolution.
- Independently calculate the included fictional example's entries, and proposed validation/approval flow. Do not ask for real client data or a labelled dataset. Reviewer can verify a few fictional cases without supplying training data.
- How to review every transaction efficiently: flagged filter, meaningful reason, bulk approvals with explicit preview.
- Whether GL CSV/XLSX columns/date filters are useful; stretch report layout if needed. Agree a measurable time-saving target and what errors are intolerable.

## 8. Success and submission
Core release is a working offline Windows demo on declared CSV/XLSX templates: one accountant creates two clients; chart import and manual add; both statements validate; trained classifier predicts against actual chart; every row visible; flagged/unknown rows editable or held; approve once, exact GL; retry/reupload doesn't duplicate; opening and running balances reconcile; private backup and restore; model evaluation and limits. No cross-client data. All core acceptance checks passed and actual commands/screens recorded. If not, declare partial honestly. No promise of arbitrary data accuracy or full IFRS.

The academic report should compare majority baseline, keyword baseline, supervised ML and if time semi-supervised comparison against identical locked independent test partitions. Show macro-F1, per-class support, confusion matrix, coverage, errors and mapping success separately. Unsupervised cluster quality uses cluster examples and cohesion; not accuracy without independent labels. The app does not use test labels or pseudo labels as accountant approvals.

Use `docs/02-ml-and-data.md`, `docs/03-contracts.md`, `docs/04-acceptance.md`, `docs/05-counterparty-engine.md` and the current task as implementation details. Authority: owner-approved v3 decisions first, contracts second, actual code and tests as evidence. No guessed API, result, accountant signoff or licence.
