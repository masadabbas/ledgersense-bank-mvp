# Day 9B | Dataset research, registry and category coverage

27 December 2026. This is a research and governance checkpoint. It does not ingest
a dataset, train or replace a model, change chart import, create chart mappings,
read a client workspace or post journals. Machine-readable evidence lives in
[09B-dataset-registry.json](09B-dataset-registry.json) and
[09B-coverage-matrix.json](09B-coverage-matrix.json), validated by
`ledgersense.dataset_registry`.

## 1. Outcome

Fifteen public sources were checked at pinned revisions or dated government
assets. **No new source is approved for expanded model training, and no head is
mapped to the chart.**

| Disposition | Sources | Meaning |
|---|---:|---|
| Existing baseline only | 1 | JALAPENO11 synthetic UK retail sample already frozen in Day 8/9 |
| Candidate lexicon only | 1 | UK Skills Funding Agency public-sector spend vocabulary |
| Candidate synthetic reference only | 1 | Small Swiss synthetic SME invoice-line set |
| Excluded or held | 12 | Gated, noncommercial, personal/non-UK, unlabelled, duplicate or irrelevant |

Missing coverage identified in Day 9A was checked against actual files and
metadata. No public dataset was found that supplies independently labelled UK
SME business bank descriptions across the missing accounting families. The
strongest gaps are **rent** (no admissible label source) and **interest received**
(credit-side context only). Most other families have only a few public-sector
expense terms and/or a small non-UK synthetic reference; none is training-ready.

## 2. Method, evidence and limits

- Hugging Face revisions were pinned from the dataset API; READMEs, file trees,
  preview endpoints and bounded raw CSV/JSON files were inspected. Exact
  downloaded-file SHA-256 values and sizes are recorded in the registry.
- Skills Funding Agency (SFA) extracts were downloaded from GOV.UK assets: two
  2013 spend-over-GBP-25,000 monthly files and one September 2013 GPC file. The
  OGL v3 licence and dataset pages were checked on data.gov.uk/GOV.UK.
- Downloaded audit samples stayed in the temporary research folder. No raw
  public dataset rows, PDFs, account numbers or client records are in the repo.
- This was not an exhaustive web or legal search. Gated or paid datasets were
  assessed from metadata/documentation or free previews only. Licences and
  provenance are recorded as declared by publishers; upstream rights were not
  legally cleared.
- Counts, duplicate checks and examples apply to the pinned files/previews on
  27 December 2026. They are not estimates of real UK SME prevalence.

## 3. Registry findings

### 3.1 Reference candidates and existing baseline

**JALAPENO11 `megathon-green-insights-synthetic` — existing baseline only**
(`b63103d333a49fd2b4f9976e355abb89b2d623d4`, CC BY 4.0, open).
Publisher describes synthetic UK retail banking with about 26.27 million
transactions and 20,000 customers. Day 8 inspected 20,000 rows and kept 1,223:
train 884, validation 159, test 180 for `fuel`, `public_transport` and
`utilities` only. Eight raw sustainability labels collapse to those three
classes; `Other`, `Automotive` and `Home Improvement` were excluded. There are
no independent accountant labels or real SME statements, and the sample used a
sequential prefix. It remains the frozen Day 8/9 baseline and is not expanded.

**Skills Funding Agency spend and GPC extracts — candidate lexicon only** (OGL
v3, open; exact URLs and hashes in the registry). Three real 2013 extracts total
19,743 rows:
- November 2013 spend: 7,228 rows; 157 expense types, 1,219 suppliers, 13
  generic descriptions, 6,182 transaction numbers; 500 multi-line transaction
  groups covering 1,546 rows (maximum 68 lines); 95 negative amounts; no exact
  duplicates.
- April 2013 spend: 12,291 rows; 177 expense types, 1,287 suppliers, 16 generic
  descriptions, 10,943 transaction numbers; 744 multi-line groups covering 2,092
  rows (maximum 16 lines); 840 negative amounts; no exact duplicates.
- September 2013 GPC: 224 rows; 113 merchants, 43 transaction descriptions, 210
  transaction numbers; 11 multi-line groups covering 25 rows (maximum 5 lines);
  7 negative amounts; 1 exact duplicate row.

The GPC descriptions contain useful UK expense vocabulary (for example `Rail
Standard Class / Oystercard / Underground`, `Hotel Accommodation UK`, `Training
Fees - Staff`, `Course Fees`, `Postage`, `Courier Services`, `Mobile
Telephones`, `Licences`, `Off The Shelf Software`, `Books`, `Stationery Corporate
Items`, `Professional Services`). The spend files are mostly programme funding
and internal `Expense Type` codes. Limits: public-sector procurement, not SME
bank statements; internal codes are not chart truth; supplier names and free
text can contain identifiers; split lines share a transaction number and leak
if split by row; negative rows need refund/direction rules; keyword hits on
supplier/programme names create false friends (`National Insurance`, rent-a-car
suppliers, apprenticeship funding, training suppliers). It is held for future
vocabulary research only, not training.

**ChadSaglam `swiss-sme-bookkeeping-dataset` — synthetic reference only**
(`a7e1b84ff6a14bd67075f2f025938a0ddee6f0c8`, CC BY 4.0, open). Synthetic Swiss
German/English invoice-line text mapped to six simplified Swiss accounts:
5830 Travel expenses (staff), 6200 Vehicle expenses, 6500 Office supplies and
administration, 6510 Telephone and internet, 6570 IT and software, 6600
Advertising. Main file: 372 rows, 62 per account, random split 260/56/56, no
duplicate texts. OOD file: 36 hand-written rows (6510 7, others 6 except 6500
5), no duplicate texts and no overlap with main. Known defects: random split is
not vendor-grouped; strong shortcuts (advertising alone exceeds CHF 950; VAT 3.8
and 0 only travel; VAT 2.6 only office supplies; amount+VAT lookup scores 27/56
on the random test split per README); account 6570 merges software, licences,
domains and cloud hosting; 6500 mixes supplies and administration; one OOD
postage item (`Post Einschreiben Gebühr Okt`) was relabelled from 6500 to 6510
after first evaluation and shows label ambiguity; OOD labels were reviewed by
the author, not an independent accountant. It is non-UK/CHF invoice text, not
bank narratives, too small for broad training and not approved for direct use.

### 3.2 Excluded or held sources

- **mitulshah/transaction-categorization** (`8597493f...`): MIT declared but
  auto-gated; raw README fetch failed; 4,501,043 described records, 10 broad
  categories, multi-country including UK/GBP. Access conditions and mixed
  upstream provenance/rights are unresolved; machine-generated annotations and
  no described direction/date/amount. Excluded.
- **mindweave/bank-transactions-uk** (`9e48d382...`): CC BY-NC 4.0, open free
  sample. Simulated UK retail company: 2,428 transactions, 24 statements, 2
  bank accounts, 1 company, 0 reconciliations; only one transaction-bearing
  account and four descriptions (`Customer payment received` 1,594, `Supplier
  payment` 762, `Payroll - net wages` 48, `Monthly account fee` 24). No category
  labels; noncommercial licence blocks commercial training; full version paid;
  preview bank/sort-code anomalies. Excluded (academic format note only, unused).
- **DoDataThings/us-bank-transaction-categories-v2** (`3e8d052c...`): MIT, open,
  synthetic US personal spending, 68,000 rows and 17 categories of 4,000 rows.
  Only 45,697 distinct descriptions; 22,303 rows repeat an existing description;
  5 descriptions have conflicting labels; direction is only synthetic
  `[debit]`/`[credit]` prefixes (60,007/7,993). US personal labels, not UK
  business heads. Excluded.
- **karthiksagarn/bank-statement-categorization** (`51dbd18b...`): no licence
  or synthetic origin declared; 7,512 rows, 12 Indian personal categories (626
  each), 5,867 distinct descriptions. Numeric stripping collapses rows to 50
  templates with one conflict (`POS DEBIT <N> CASHWITHDRAWAL`:
  `Miscellaneous`/`Withdrawals`). Excluded.
- **misatadata/us-bank-transactions** (`a3d5d6d2...`, CC BY 4.0) and
  **rasinmuhammed/us-bank-transactions** (`81957680...`, CC BY 4.0): synthetic US
  personal/household banking previews with real brand names, float amount
  fields and personal category/subcategory labels. Canonical preview reports
  100 households, 148,936 transactions, 284,091 rows across 14 tables, 329
  accounts, 449 cards, 11,022 merchants and 148 brands; the rasinmuhammed
  preview reports 284,124 rows and 11,055 merchants with the same schema/README
  family. They are one duplicate/mirror family and must never be counted as
  independent data. Excluded.
- **utkarshugale/BusinessTransactions** (`d73a8a0b...`): CC BY 4.0 declared,
  open; synthetic transaction strings derived from Foursquare Open-Source Places
  and generated with Qwen `qwen3-4b-instruct-2507` at temperature 2. Actual CSV
  has 17,471 rows, not the README's 17,667; 17,461 distinct transaction strings
  (10 duplicates), 681 place-category labels across 10 top-level categories
  (Retail 4,438; Business and Professional Services 4,130; Dining and Drinking
  3,964; etc.), no direction prefix. Labels are place categories, not accounting
  categories; text embeds dollar amounts/US locations/order references; upstream
  FSQ/model terms are not cleared. Excluded.
- **AgamiAI/Indian-Bank-Statements** (`e921370f...`): Apache 2.0, open;
  synthetic Indian business current-account PDF/JSON statements in INR, train
  split only, four layout directories (Digital/Scanned Type1/2), sample JSON
  includes realistic synthetic names, account numbers, IFSC/MICR and statement
  transactions. No accounting labels, not UK/GBP, OCR/PDF outside approved MVP
  scope; PII-like identifiers. Excluded.
- **useKled/bank-statements** (`a765f4e2...`): manual gated; `other` licence
  named `kled-commercial-training-license` on the card; real consented PDF
  statements without annotation; files delivered by email under separate
  licence, not repository download. Not downloaded. Excluded for gating,
  privacy, separate-licence terms and lack of category annotations.
- **Sumeetgpt/indian-transaction-categorization-synthetic** (`8c1257ed...`): MIT,
  open; 970 rows, 21 Indian personal-finance categories (Income & Deposits 70,
  others 45 each), 858 distinct texts. India/INR personal labels, small.
  Excluded.
- **osemars/bankStatementSynonyms** (`5a23c2f90f79cc80781574460ccf054517a6996d`):
  Apache 2.0, open; single `train.csv` 793,114 bytes, 2,000 rows, one `text`
  column of instruction prompts about renaming bank-statement column words.
  No transaction descriptions or category labels. Excluded.
- **mariozupan/bookkeeping-posting-schemes-2007-2023** (`e6b95f75...`): MIT
  declared, open; 30,685 train + 1,615 test conversations/text, 82,270,434 bytes
  dataset size. Inspected 76 first rows: Croatian double-entry posting schemes
  (documents such as RETINPUTPKV, URAEU, BASTATEMENT) with masked account
  titles, JSON debit/credit entries and Croatian tax/accounting rules. Not bank
  description labels, not UK, source provenance not declared synthetic; mixed
  years/EUR/HRK context. Excluded.

## 4. Missing category coverage

The matrix covers all 17 generic `Text` review families in `chart_audit.py`
(the supplied private chart had 20 text candidates across 16 of these
families), plus 23 Context, 7 Journal, 1 Bank and 6 Hold generic families. A family
groups evidence; it never selects a head.

| Family | Day 9A need | Status | Admissible evidence (not chart labels) |
|---|---|---|---|
| Utilities | Existing partial ML | `existing_partial` | JALAPENO Electricity/Gas/Utilities (464 frozen rows) |
| Travel | Primary UK examples | `partial_multi_source` | JALAPENO public transport subset; SFA travel/rail/hotel/taxi; Swiss 5830 |
| Motor costs | Secondary UK examples | `partial_multi_source` | JALAPENO Fuel subset; SFA mileage/car hire; Swiss 6200 |
| Hosting | Primary UK examples | `public_lexicon_and_synthetic_reference` | SFA Hosting (4 rows); Swiss 6570 contains cloud hosting/domains merged with software |
| Telecom | Primary UK examples | `public_lexicon_and_synthetic_reference` | SFA mobile/landline labels; Swiss 6510 telephone and internet |
| Subscriptions | Primary UK examples | `public_lexicon_and_synthetic_reference` | SFA professional subscriptions/software/licences; Swiss 6570 merged software plans |
| Office supplies | Secondary UK examples | `public_lexicon_and_synthetic_reference` | SFA stationery/consumables; Swiss 6500 |
| Advertising | Secondary UK examples | `synthetic_reference_only` | Swiss 6600 only; no explicit SFA advertising label found |
| Bank fees | Primary UK examples | `public_lexicon_only` | SFA Bank Charges (3 + 6 rows) |
| Insurance | Primary UK examples | `public_lexicon_only` | SFA Building Insurance (1 + 3 rows) |
| Postage | Primary UK examples | `public_lexicon_only` | SFA Postage (6 + 13, GPC 6) and Courier 2 |
| Training | Secondary UK examples | `public_lexicon_only` | SFA staff training/course fee labels; many apprenticeship labels are programme funding false friends |
| Books and publications | Secondary UK examples | `public_lexicon_only` | SFA Books 2 + 4, GPC Books 1, Printing Publications 1 |
| Professional services | Secondary UK examples | `public_lexicon_only` | SFA Professional Services 44 + 88, Single Assignments 26, GPC 8 |
| Equipment rental | Secondary UK examples | `public_lexicon_only` | SFA Photocopier Rental only (2 + 3 rows); effectively narrow/weak |
| Rent | Primary UK examples | **`unresolved`** | None; personal rent and photocopier/car hire are rejected analogues |
| Interest received | Separate credit stream | **`credit_context_only`** | None; credit/context tests required, never derived from debit labels |

Status counts: 1 existing partial, 2 partial multi-source, 4 public lexicon +
synthetic reference, 1 synthetic reference only, 7 public lexicon only, 1
unresolved (Rent), 1 credit/context only (Interest received). All 17 families
still need authored fictional examples; 13 also need contextual rules beyond
text alone. The remaining four (`Office supplies`, `Advertising`, `Postage`,
`Books and publications`) are mainly description-determined at family level but
still need misleading examples and normal review.

**Context, Journal, Bank and Hold families.** No public dataset was accepted as
labelled evidence for the 23 Context, 7 Journal, 1 Bank or 6 Hold generic families.
They need fictional paired facts, calculations or policy decisions (for example
transfers need both legs, payroll needs a register, tax needs notices/periods,
loans need agreements and principal/interest splits, restricted controls stay
unavailable). A correct outcome may be a request for evidence or HOLD. Personal
labels such as DoDataThings `Rent`/`Insurance`/`Utilities` and Indian `Income`
categories were recorded as rejected analogues, not evidence.

## 5. Duplicate and leakage controls

Observed issues already confirmed in the research:

| Source | Observed duplicate/conflict risk | Required handling |
|---|---|---|
| SFA spend/GPC | 500 + 744 + 11 multi-line transaction groups share transaction numbers; 1 exact GPC duplicate row | Group by Transaction Number; keep groups intact; deduplicate exact rows before any count |
| DoDataThings | 22,303 rows repeat a description; 5 descriptions have conflicting labels | Dedupe text and reject/hold conflicts; already excluded |
| Karthik | 50 digit-normalized templates from 7,512 rows; 1 template conflict | Normalize IDs before grouping; reject conflicts; already excluded |
| Utkarsh | 10 duplicate transaction strings; labels are place categories | Dedupe by normalized text; already excluded |
| JALAPENO baseline | Shared customer/family/key/normalized text; generator/merchant templates | Keep Day 8 grouped split; no test leakage; no expansion |
| Swiss SME | Random published split shares vendors/phrasings; 62 rows/account | Regroup by vendor/template; discard published random scores; shortcut ablation; not training-approved |
| misatadata / rasinmuhammed | Same source family; near-identical preview with slightly different counts | Treat as one family; one canonical source only; never train/test across them |
| Mindweave | Four repeated generic descriptions, one company/account | Group by company/account; no independent multiplicity; already excluded |

Rules for any future dataset preparation:

1. Register the canonical `source_family` and mirror links first. Never treat a
   mirror, re-upload or derivative as an independent evaluation source.
2. Group by source family, provider/merchant, customer/statement/account,
   generator template and transaction/reference number. Split groups, not rows;
   keep same-source families together. Use a separate independent source for a
   test claim where possible.
3. Normalize text for duplicate detection (case, whitespace, punctuation,
   variable reference/card/account numbers) while preserving raw text and
   provenance. Reject or hold conflicting labels instead of silently relabelling.
4. Remove or mask PII and direct identifiers before feature use. Exclude dates,
   amounts, balances, VAT rate, transaction IDs and chart decisions from text
   features; test any permitted field only as a separate ablation.
5. Record raw label, mapped semantic label, direction source, origin/licence,
   synthetic status, source group and exclusion reason for every row. Never
   invent direction from a category label.
6. Freeze a manifest with exact URL/revision/file SHA-256, counts, class support,
   group assignments, split seed and exclusions. Keep raw files outside the
   repository; commit only fictional/synthetic fixtures and derived manifests.
7. Keep public-sector, personal-finance, synthetic and real-business evidence
   separate in reporting. Do not claim UK business accuracy from public-sector
   or synthetic invoice data.

## 6. Gate before any expanded model training

Training remains on HOLD until the owner accepts all of the following:

1. Target taxonomy and approval boundary: which families are in scope, which
   are separate heads (for example software vs professional subscriptions,
   telecom vs hosting, legal vs accountancy), and no automatic chart mapping.
2. Evidence cards and licence approval for each admitted source, including
   attribution terms for OGL v3/CC BY 4.0 and resolution of any gated/upstream
   terms. Noncommercial, gated, personal and unverified sources stay excluded.
3. A cleaned, grouped, deduplicated sample manifest with frozen hashes, class
   support, ambiguous-label handling and leakage audit for every split.
4. Independently authored fictional UK business examples covering the missing
   families and misleading cases, clearly marked as authored rather than
   observed, with separate context tests for transfers, loans, payroll, tax,
   refunds, owner financing and capital decisions.
5. A frozen evaluation plan: majority/keyword/existing-model baselines, per-class
   support, abstentions/unknowns reported, no tuning on test, no score-to-posting
   authority, and an explicit hold when coverage or mapping is missing.

**Current status: 0 new training sources approved; 0 approved chart mappings.**
Original task 10 (offline public counterparty directory) remains pending; no
scope or dependency change was made in Day 9B.

## 7. Reproduce the checks

```powershell
.\.venv\Scripts\python.exe -m ledgersense.dataset_registry
.\.venv\Scripts\python.exe -m unittest tests.test_dataset_registry
```

The validator reads only the two JSON artifacts, confirms all required fields
and licences, blocks training approval, keeps mirrors in one source family,
requires admissible non-excluded evidence for covered text families and keeps
chart mappings false. It does not open a workspace, download data or train.
