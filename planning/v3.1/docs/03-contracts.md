# Fixed format, data boundaries and commands
Proposed v3 contracts. Confirm recommended open choices before coding. Use actual chart from owner when supplied, synthetic examples until then. Existing v2 docs are historical wherever contradictory.

## Input contract: bank statement template v1
A single upload corresponds to one selected company and bank account. Currency follows selected company. User enters confirmed opening and closing balances and statement date range in the import screen; these are metadata, not extra transaction rows. Statement file uses exact ordered headers:

    date,description,money_out,money_in,reference,running_balance
    2027-01-03,DEMO CUSTOMER PAYMENT,0.00,500.00,SALE-001,1500.00
    2027-01-05,DEMO OFFICE RENT,200.00,0.00,RENT-001,1300.00

- date: ISO YYYY-MM-DD, valid and within selected period; chronological rows preserved. For XLSX date cells can be actual Excel date or exact ISO string, no formula.
- description: nonempty bank text, preserved verbatim in local source; normalized copy only for prediction. Bound length and sanitize when exporting.
- money_out, money_in: nonnegative numeric amounts up to 2 decimals; exactly one positive side, other 0.00 or blank normalized to zero; reject negatives/scientific notation/ambiguous separators, invalid amount and totals. Parse with Decimal and store integer pence. Incoming increases bank balance, outgoing decreases; not a claim about bank's debit terminology or financial class.
- reference: optional text; preserve leading zeros, do not assume unique by itself.
- running_balance: column required, values either present consistently across rows or all blank. Signed amount accepts overdraft. If present verify every step; opening + sum(in-out) = confirmed closing required even if absent. Never assume opening or closing from unsupported source. If missing metadata, save preview as unverified only; no ledger posting until resolved.
- CSV UTF-8 with or without BOM, standard quoting. XLSX only (single Transactions sheet; do not support XLS/XLSM/macros, formula cells, external links, embedded attachments, extra hidden worksheets). Reject layout mismatch, formula, corrupt archive, excessive decompressed size or row limits before writes. File size/row resource guardrails chosen and documented; no recurring quotas. Blank template downloads and synthetic examples included.
- Import preview displays exact row counts and row errors; if any malformed row, whole batch remains uncommitted so totals cannot silently change. Rechecking input hash on commit prevents changing contents after preview.
- Reconcile initial balance and overlapping/gapped periods against accepted statement history. A validated statement proves amount arithmetic and file rows, not that the provider's original had no omissions; accountant confirms source completeness.
- Exact raw digest scoped to client/bank returns previous import. Stable source row id from original import+row number. For different files, look for same trusted external reference if available plus date, amount, original description and balance; identical amounts/date/merchant can be genuine. Treat overlaps or conflicts as candidates, not auto-delete. Record reviewer resolution and evidence link. No claims beyond checked files.

## Chart template contract

    code,name
    1000,Main Bank Account
    1500,Computer Equipment
    2000,Bank Loan
    3000,Opening Equity
    4000,Service Income
    5000,Rent

Example only. Source from accountant contains code/name; preserve codes as strings, reject blank/duplicate codes, flag duplicate names, never infer type solely from code. V3 chart import is a preview. System suggests classification type (ASSET/LIABILITY/EQUITY/INCOME/EXPENSE), sub-group/normal balance if supported, and whether likely postable; flag ambiguous custom codes and non-postable headings for review. Accountant confirms/corrects chart mapping once, can edit active unused head, add a new head with unique code and inferred/confirmed type, archive instead of deleting used heads. Chart changes must version mappings and prevent inconsistent report types or stale suggestions; avoid mutating posted history. If an unresolved type prevents safe posting or reports, mark head unavailable until resolved. For already posted account changes use controlled correction/migration, not hidden edits.

## Data entities (conceptual, not final SQL)
| Table/service | Key fields and invariants |
|---|---|
| local accountant | one account, salted password hash, setup/version; no network auth; owner resets explicitly |
| company catalog | generated company_id, name, base currency, fiscal start, db path mapping, schema version |
| accounts | internal id, code TEXT unique per client, name, inferred_type, confirmed_type, mapping status, postable, active, chart version; historical snapshot |
| bank_accounts | bank internal id, linked ledger head, currency, alias, active |
| import_batches | bank, statement start/end, opening/closing pence, digest, template version, original file path/handle, row_count, status |
| bank_rows | unique import+line id, date/raw text, amount_signed_pence, money in/out, ref, balance, normalized text, revision, duplicate resolution and source |
| public_directory (separate shared read-only db) | registered public company_no, name, normalized name, status, SIC codes, snapshot version and source only |
| private_counterparties | client-local id, name/alias, optional confirmed company_no, relationship(s), origin, confirmation and version |
| approved_patterns | client+party+direction+specific normalized pattern, head id/chart version, explicit decision ID and status |
| proposals | row id/revision, model version/rule, chart version, intended head id/type, identity candidates, public/private context provenance, scores, alternatives, flags, state |
| approvals/events | request UUID and payload digest, actor, UTC action time, expected revisions, action/result, reason; append-only application history |
| journals | stable event id, business date, source link(s) or manual opening reason, status, version, reversal_of, approval id; no duplicate live event |
| journal_lines | journal_id, account_id and historical code/name/type, nonnegative int debit/credit (exactly one positive per line), at least two lines, sum(debit)=sum(credit) |
| links | bank row -> journal bank line; unique current use; transfer pair links to a single journal; unlink history |
| corrections/model_registry | old/new suggestion, approved reason/consent, client/chart scope, model card/digest, version and active state |
| backup manifest | same-snapshot DB + source files/config/trusted model manifest, schema, counts, hashes |

All keys from current workspace, foreign keys and unique constraints. Exact integer minor units; DB constraints plus service validation. Prevent unknown/unapproved state, stale revisions, wrong client, invalid posting head, lock date, zero/dual-sided lines, overflow and mismatched balance. Local JSON settings or schema changes require version and migration. No access to real client material from coding-agent prompts, logs or repo.

## Public service contracts (names proposed; adapt compatibly after code audit)
- create_company(name, currency, fiscal_start); open_company(id); create_bank(label, linked_head).
- preview_chart(upload)->draft/errors/type suggestions; confirm_chart(edits, expected_revision, request_id); add_head(...).
- preview_statement(upload, bank_id, date_range, opening, closing)->verified_rows/errors/duplicates/digest; commit_statement(preview_id, digest, explicit_resolutions, request_id).
- lookup_public_company(cleaned_public_name_or_number, explicit_live_permission=False)->candidate facts or no result; offline index by default; optional API never accepts raw bank text or amounts.
- confirm_counterparty(candidate, relationship, decision); save_approved_pattern(client, party, direction, narrow_pattern, active_head, chart_version, explicit_opt_in). These are private to the client.
- propose(row_ids)->ranked chart-specific proposals/flags with context source and identity status, no ledger mutation.
- edit_proposal(row_id, head_id, expected_revision, reason); prepare_post(selected_row_ids, revisions)->journal previews (does not post).
- approve_and_post(preview_id, digest, explicit_confirmation, request_id)->committed IDs or no changes. Every row must be eligible and confirmed; identical request returns prior result, same UUID changed payload rejects. Batch atomically writes posted journals+lines+history or rolls back all. Held rows excluded explicitly, not hidden. Transfer pair is one journal with two bank lines, one economic event; match to an existing bank line does not create new journal. Unresolved types/match/duplicate/accounting treatment held.
- create_opening(lines, business_date, reason, approval), manual_adjustment(balanced_lines, reason, approval). No document upload is required but record manual provenance as such; no false source evidence. Opening set can be incomplete; flag reports. No default plug/suspense to fake balancing.
- reverse(journal_id, open_date, reason, explicit_confirmation), creates inverse lines once and keeps original history. Never overwrite or delete posted lines. After a correction use reviewed replacement, respecting locks and event uniqueness.
- general_ledger(account_filter, start, end), signed running balance and brought-forward values as-of start, stable order by date/journal/line. Only posted lines.
- export_gl(report_snapshot, format, destination); atomic CSV/XLSX. Quote/sanitize all text to prevent spreadsheet formulas; preserve IDs as text and money exact display. PDF option only if verified. Do not round wrong intermediate values.
- stretch: trial_balance(as_of), profit_loss(period, reporting_policy), balance_sheet(as_of, opening/adjustment completeness). All derive from same posted ledger snapshot, no independent sums of bank descriptions.

Error responses include code, row/field, safe reason and next action, no private paths/credentials. Example flags INVALID_TEMPLATE, BAD_DATE, BAD_AMOUNT, BAD_BALANCE, DUPLICATE_CANDIDATE, UNSUPPORTED_EVENT, MODEL_MISSING, UNCERTAIN_HEAD, TYPE_UNKNOWN, STALE, LOCKED, UNBALANCED, WRONG_CLIENT, ALREADY_POSTED.

See docs/05-counterparty-engine.md for directory/API privacy boundary, ML model choice and relationship/pattern rules. Public facts and confirmed private financial context are separate. A public SIC code never proves a transaction's purpose.
