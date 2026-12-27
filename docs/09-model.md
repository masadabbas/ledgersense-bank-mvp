# Day 9 | Experimental UK description classifier

For fictional descriptions only. The three possible labels are fuel, public_transport
and utilities. UNKNOWN asks for review. This tool has no client access, chart
mapping, statement integration or posting authority.

## Evidence

[Day 8 provenance](08-data.md) covers the cleaned sample adapted from
[JALAPENO11, Megathon Green Customer Insights](https://huggingface.co/datasets/JALAPENO11/megathon-green-insights-synthetic)
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The data contain
synthetic UK retail debits. No independent accountant labels or actual SME results.
Day 8 revised the grouping after preliminary validation. Earlier validation rows
may have moved. This benchmark needs replication on an independent source.

Only cleaned descriptions enter the model. The Day 8 transform normalizes Unicode,
case and spaces and keeps alphabetic tokens. Word 1–2 grams and within-word
character 3–5 grams (minimum two documents for characters) each use L2-normalized
TF-IDF. Concatenated sparse features feed class-balanced logistic regression
(alpha 0.25, seed 42). Vocabulary, IDF and coefficients use 884 training rows.
The approved method used scikit-learn 1.10.0 and Python 3.12.10 on Windows.
Fit and round-trip verification took 0.334 seconds with 5,433,422 peak bytes
tracked by tracemalloc, excluding untracked native memory.

The 159 validation rows select a minimum uncalibrated score of 0.45 and a
top-two gap of 0.05 from 18 pairs by macro F1, then selective accuracy, margin
and threshold. These are experiment settings, not probabilities of correctness.
Keyword disagreement, weak evidence and sensitive cases trigger review.
The weights and cutoffs were frozen before the Day 9 test evaluation.

## Results on 180 synthetic descriptions

| Comparison | Correct | Wrong | Unknown | Overall accuracy | Macro F1 |
|---|---:|---:|---:|---:|---:|
| Majority | 76 | 104 | 0 | 42.22% | 0.198 |
| Keyword | 62 | 0 | 118 | 34.44% | 0.447 |
| Raw classifier | 139 | 39 | 2 | 77.22% | 0.757 |
| Frozen review checks | 106 | 12 | 62 | 58.89% | 0.683 |
| Console after QA | 104 | 10 | 66 | 57.78% | 0.674 |

Overall accuracy counts abstentions as misses. The final console answered
63.33% of rows and got 91.23% of those answers right. All ten errors were
public transport predicted as fuel. A top-three list includes every class
for any supported vector, so the 98.89% top-three result is uninformative.
The console row is a follow-up on the same data after independent fictional
probes revealed dropped mixed reference tokens and place-name dependence.
This is not a fresh blind test. The input guard checks sensitive words before
cleaning and conservatively flags some location-only signals. The cleaned
test fixture cannot measure recovery of dropped raw words. Unknown merchants,
locations and ambiguous purposes can still yield unsupported suggestions.

[Validation grid and cluster assignments](09-validation.json) |
[Frozen comparison](09-test.json) | [Console metrics](09-runtime.json).
Matrices use actual rows and predicted columns, in fuel, public_transport,
utilities, UNKNOWN order. The final actual row is empty.

## Clustering

MiniBatch K-Means used the same 884 training descriptions with labels hidden,
zero separately collected unlabelled records. Training-only character TF-IDF
and cosine silhouette gave 0.096, 0.150 and 0.197 for 5, 8 and 12 groups.
The best run found recurring merchant wording but weak separation. Sizes were
5, 51, 126, 51, 64, 63, 53, 75, 55, 230, 61 and 50. Examples and assignments
follow training fixture order in the validation file. These groups are never
used as ledger labels or classifier targets.

## Reproduce from the project root

    .\.venv\Scripts\python -m ledgersense.train
    .\.venv\Scripts\python -m ledgersense.train --test
    .\.venv\Scripts\python -m ledgersense.classifier

Training writes a candidate and diagnostics under artifacts/day09. Test evaluates
only the shipped JSON in ledgersense/uk09.json. Compare the candidate hash
against the pinned SHA-256 before comparing runs. Missing or altered release
bytes disable predictions. There is no automatic replacement or pickle loading.

    89fe443697e93492b4fa1bd7619cc909ac5bd5bfb82781e51b7798c1392b9512
