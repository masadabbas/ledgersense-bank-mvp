# 09A | Chart coverage and the next data collection step

The local report is a planning aid. It does not assign or confirm account types,
modify chart import, retrain the classifier, change a client workspace or post.
The current column runs the existing chart preview with no prior approved heads.
The proposed column combines the preview's tentative types with a separate
name-based vocabulary. BANK is counted under ASSET. Unknowns are intentional.
All suggestions, including apparent controls, need an accountant's review.

## Coverage and data priorities

| Path | Heads | Unknown type | What to collect |
|---|---:|---:|---|
| Text | 20 | 0 | Labelled descriptions from multiple providers per category, plus misleading examples |
| Context | 67 | 30 | Direction, transaction purpose, relationships, original payments, splits and reviewed decisions |
| Journal | 36 | 17 | Fictional opening, adjustment and schedule cases, kept outside model training |
| Bank | 2 | 0 | Own-account links and synthetic paired-transfer tests |
| Hold | 9 | 5 | Explicit head definitions, posting restrictions and name collision decisions |

These 134 heads form 53 broad review families. The 20 text candidates span
16 families. A family groups related evidence and can contain several distinct
heads. It never selects an account by itself. Counts reflect the supplied chart,
not transaction frequency, expected accuracy or coverage in another company.

## Proposed Day 9B data brief

1. Collect UK examples for rent, bank fees, hosting, insurance, postage,
   subscriptions, telecom and travel. Seek interest credits separately.
   For the smaller families include training, advertising, equipment rental,
   publications, office supplies, motor costs and professional services.
   Authorised counterexamples should include rent received, refunded fees,
   a phone handset versus a service plan, equipment rental versus purchase,
   and a single vendor billing for multiple purposes.
2. Keep broad labels separate from head-specific targets. Day 9 utilities can
   offer a clue for two telecom heads. Public transport covers only a subset
   of travel, and fuel only a subset of motor costs. No mapping to an approved
   local account ID exists. Do not convert unrelated labels into false examples.
3. For each permitted source record origin, licence, synthetic status, market,
   direction, raw label, normalized event, provider family, source group and
   evidence available. Keep provider, statement and duplicate families together.
   Test on independent sources where possible. Exclude private chart information
   and never use a transaction's approved account as an input feature.
4. Build separate fictional context tests for transfers, loans, capital, payroll,
   taxes, reimbursements, refunds and asset decisions. A correct outcome may be
   a request for evidence. Avoid training a model to guess those answers.
5. Measure correct suggestions, incorrect suggestions, abstentions and per-class
   support separately. Measure account-level correctness only after mapping
   approval. Preserve a hold when there is no suitable approved head.

## Review before enabling any mapping

Two pairs of liability names lose their less-than and greater-than distinctions
during the current name normalization. All four retain distinct codes and should
remain held. The audit keeps the comparison signs. Confirm the maturity rules,
including exactly one year, and whether any of the four are group headings.
The original importer is unchanged. Also confirm the retained earnings and
clearing controls, personal subaccounts, payroll and tax balances, depreciation
and opening entries. There is no automatic suspense or catch-all account.

The private HTML has one row per nonblank source record with its original code,
workbook row, masked name, preview status, candidate type, path, family, partial
ML signal and evidence. A colon suffix is masked, which does not guarantee
anonymity. Keep the report private. No external scripts or web calls are used.
