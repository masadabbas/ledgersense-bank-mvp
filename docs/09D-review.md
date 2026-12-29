# Day 9 closeout | 29 December 2026

**Decision.** The offline experiment is reproducible. Continue to Day 10
with a fictional company directory. Keep expanded training, chart mapping
and release on HOLD. The classifier can confuse a vehicle sale with a fare.

## Evidence by task

| Work | Verified outcome |
|---|---|
| G07 supervised model | [Day 9](09-model.md) trained on 884 rows, selected thresholds on 159 and evaluated 180. Rebuilding in a temporary directory reproduced the exact model bytes, validation grid, test and console metrics. |
| G08 grouping | [Masked experiment](09-validation.json) reproduced all 884 assignments and representative descriptions. Best of 5, 8 and 12 clusters was 12 with silhouette 0.197. No extra unlabelled data or pseudo-labels. |
| 9A | [Chart review](09A-coverage.md) reported 134 heads in 53 review families. No private chart data is needed to run this check. |
| 9B | [Registry](09B-dataset-research.md) records 15 sources. The matrix includes one additional generic family. No new training source has approval. |
| 9C | [Review pack](09C-review.md) has 114 fictional checks including 25 paired scenarios and 13 non-bank controls. The manifest is unchanged. |
| 9D | [New cases](../fixtures/uk09d.csv) add 120 fictional bank descriptions and 88 invented merchant tokens. The two packs now have 234 checks, including 221 bank-shaped rows. Pairs repeat wording intentionally. |

The standalone console answered 114 of 180
synthetic retail examples. Of these, 104 were correct and 10 wrong, with 66
abstentions. This is 91.23% among answers and 57.78% over all examples.
Raw ML macro F1 was 0.757, keyword 0.447 and majority 0.198. The console
scored 0.674 after its earlier safety checks. These numbers do not estimate
UK business ledger accuracy. No new observations are mixed into those results.

## Day 9D challenge

Run from the project root in the existing virtual environment.

    python -m ledgersense.day09_review
    python -m unittest tests.test_day09_review

The verifier reads the [pins](09D-manifest.json) and runs the three methods
on identical descriptions. Tests compare the entire [results file](09D-results.json)
including supports, class scores and confusion matrices in fuel, public_transport,
utilities, UNKNOWN order. The model receives the description alone. All other
columns are QA metadata. In particular, the direction is an authored fact,
not an inferred feature. Amounts are positive GBP pence. All heads are UNKNOWN.

For each of 16 debit families there are four example purchases, one ambiguous
payment and one credit involving the same suppliers. Six further credits
cover interest. Eighteen cases exercise context, including repayments,
transfers, reimbursements and refunds. All rows stay in one challenge set.

| Method | Clear retail examples correct / 12 | Answers when review required / 56 | Answers outside comparable set / 52 |
|---|---:|---:|---:|
| Majority from training | 4 | 56 | 52 |
| Keyword | 12 | 18 | 0 |
| Frozen console | 12 | 9 | 8 |

Only 12 hand-selected examples have a comparable retail target, four each
for utility bills, travel tickets and motor fuel. They contain obvious cues
and both the keyword rule and model recognise them. The 52 other purchases
have no equivalent evaluation label. Their outputs are counted separately.
Do not pool the sets into an accuracy percentage or tune the model on them.

### Review queue for the later suggestion workflow

Case numbers below refer to the uk09d IDs in the CSV. The console suggested
a class on each of these. The application must retain manual review for them.

| Cases | Risk | Evidence to request |
|---|---|---|
| 005, 011 | Utility deposit or luggage repair resembles an ordinary bill or ticket | Contract or itemised receipt |
| 018, 114, 116 | Credit looks like an expense | Direction, original charge, asset register or outstanding invoice |
| 108, 113, 115, 117 | Private use, asset purchase, reimbursement or already recorded bill | Business purpose, asset policy, expense claim or liability match |
| 025, 031, 061–063, 067, 085, 088 | Phone plan, software, delivery, training or hire unsupported by this benchmark | Confirm the actual service and allowed client head |

For accountant review after the first complete demo, also compare 025 and
029 (airtime and handset), 085 and 089 (hire and purchase), 049 and 054
(fee and refund), and 091 and 096 (rent paid and received). Record which
need more facts and whether the candidate family should be split. No outcome
here constitutes approval or an instruction to post.

## Integrity and next training decision

The manifest pins the 120 rows sorted by ID, verified Day 9C summary
(including matrix and case hashes), source registry and model. JSON uses
sorted keys and Python default separators. The old sample has its own pin.
The audit compares cleaned text and merchant tokens against 1,223 baseline
and 101 earlier fictional bank rows. It checks copied multiword descriptions
with a new vendor prefix and repeated token sets within 9D and against 9C
after removing merchant, numbers and common channels. Generic phrases such
as petrol can still recur. Alias detection is limited to declared tokens.
These developer-authored cases are neither independent market samples nor
a substitute for a blinded evaluation.

All five [training conditions](09B-dataset-research.md#6-gate-before-any-expanded-model-training)
remain subject to owner review.

1. Confirm the intended classes, ambiguous cases and account boundaries with
   the accountant. Distinguish broad retail signals from client chart heads.
2. Clear usage rights, source lineage and attribution for each proposed source.
   Existing public vocabulary and invoice references remain research only.
3. Obtain eligible evidence for each target with independent merchant groups.
   Freeze the group assignments, duplicates, exclusions and support per split.
   A missing class or unresolved overlap blocks the claim for that class.
4. Independently review the authored cases and verify that the later workflow
   sends unresolved events to review, with no invented fallback head.
5. Agree the acceptable error and abstention limits before testing a fresh
   blinded sample. Follow the [evaluation plan](09C-review.md). Report
   unknowns, unsupported classes and mapping errors separately.

The next engineering task can proceed offline. It adds company identity
evidence and SIC descriptions. A company match alone cannot establish the
purpose of a transaction.
