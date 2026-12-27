# Day 8 | UK transaction baseline

## Attribution and scope

LedgerSense adapted [Megathon Green Customer Insights](https://huggingface.co/datasets/JALAPENO11/megathon-green-insights-synthetic/tree/b63103d333a49fd2b4f9976e355abb89b2d623d4)
by JALAPENO11 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Downloaded 27 December 2026. The publisher describes generated UK retail transactions.
The sample is synthetic. Brand names are descriptive. No affiliation or endorsement.
This adaptation samples, filters, normalizes, groups and merges categories.
Keep this credit with fixtures/uk08.csv and further derivatives. No real bank records,
accountant-verified heads, amount features or independently verified currency column.
The gated mitulshah/transaction-categorization dataset was excluded because access
and mixed-source rights were unresolved. No other data source was admitted.

## Evidence and reproduction

The two Parquet files expose these fields, verified from the pinned revision.

- transactions contains transaction_id, customer_id, date, merchant_description,
  amount, debit_credit and transaction_type.
- transaction_labels contains transaction_id, category, boundary_rule, merchant_key,
  merchant_brand and vehicle_id.

Read only the first 20 million bytes and final 524288 bytes of each file.
Validate the first million sequential transaction IDs on both sides before
joining 20000 sampled ordinals without replacement (Python 3.12, seed 42).
This prefix can bias customer and date coverage. It is not representative of UK SMEs.
The optional rebuild utility needs DuckDB 1.4.4 in a tooling environment only.
Run python -m tools.rebuild_uk08 from the root with the project requirements
and that reader installed. It verifies both hashes before accepting the fixture.
The normal offline run uses python -m ledgersense.baseline and no Parquet reader.
See 08-manifest.json for hashes, exclusion counts, class support and validation metrics.

Only DR rows are eligible. Electricity, Gas and Utilities combine into utilities.
Fuel and Public Transport retain their meanings. Other, Automotive and Home
Improvement are excluded. No source label grants posting permission.
Text uses Unicode NFKC, case folding and ASCII alphabetic tokens. This removes
numbers and mixed tokens, which can lose brand detail. Blank cases are excluded.
The six authored review cases in fixtures/uk08-gaps.csv are outside all metrics.

## Split and baseline

Use only text for future learning. The ordinal, hashed synthetic customer,
family, product key, class and split are audit metadata. Assign each multi-class
family once by its most common label. Use conservative brand buckets defined in
baseline.py, not verified corporate structures. Select the closest class support
to 70/15/15 across 100 deterministic vendor assignments without prediction scores.
Discard rows crossing the independent customer assignment and remove repeated
normalized text. Shared customers, families, keys and normalized descriptions
are rejected. Generic banking phrases can recur. Parent ownership, generator
templates and fuzzy alias separation beyond these checks remain unverified.

Independent review led to three extra brand buckets after a provisional
validation run. The final split supersedes that experiment. Some earlier
validation examples may have moved. The final test partition has no Day 8
score and should not be used to tune Day 9. Use a new independent source
for any real-world claim.

| Partition | Fuel | Public transport | Utilities | Total |
|---|---:|---:|---:|---:|
| Train | 257 | 304 | 323 | 884 |
| Validation | 61 | 33 | 65 | 159 |
| Test | 40 | 64 | 76 | 180 |

The most-frequent DummyClassifier fitted on train always chose utilities
(65/159 correct). A unique keyword class answered 68/159 correctly and
abstained on 91. Missing or conflicting signals return UNKNOWN. Abstentions
count as misses for overall accuracy. Macro F1 averages the three source
classes. These baselines do not estimate chart mapping or posting accuracy.
No classifier is connected to the app. G07 remains open for Day 9.
