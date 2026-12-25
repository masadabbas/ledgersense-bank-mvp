# Decision rules | independent GL and settlement reviews
## A. Account suggestions
Read config/accounts.json. It is a sample chart derived from the supplied plan. Verify it with the intended firm. Require ten unique codes, distinct reserve and payable codes and nonempty keyword lists. Reject any safety switch set to true. Never infer tax law from a keyword.

For BILL lowercase the description, extract ASCII alphanumeric runs and join with spaces. Match complete keyword phrases on token boundaries. One distinct account gives a suggestion with matching phrases. Multiple accounts or none give 9999 and a manual choice. CPR has null GL. Always show the arithmetic check. Require base + tax − discount = total exactly in paisa. A mismatch blocks approval and matching even when a keyword matched. Show D5 as blocked with a 50.00 difference. Keep it for investigation outside this pilot. A correction to source facts requires a fresh workspace rebuilt from corrected originals with prior evidence archived and decisions reviewed again.

Never label a printed zero as proof of exemption. Missing is different from zero. Never derive withholding status or a legal rate from an amount difference. A CPR link proves only that a reviewer associated two records.

## B. Bank candidate logic
1. Exclude blocked, rejected or already linked documents and linked bank rows. Include outstanding bills even before expense review. Ignore credits for matching. Keep them in reconciliation totals.
2. lag = bank date minus document date in calendar days. Apply inclusive config bounds. delta = debit minus total in paisa. Reference hit requires identical complete normalized strings with at least four characters. A blank pair never matches.
3. Keep a pair if delta is zero OR the reference hits. Index debits by amount and reference. Union the two lists by ID before filtering dates. Check the indexed result against the sample brute-force oracle.
4. No candidates gives UNMATCHED. One exact amount with same reference gives SUGGEST. Exact amount alone gives CHECK. A different amount with matching reference gives VARIANCE. Show signed difference. No automatic explanation.
5. Two or more candidates, or a bank row claimed by two documents, gives AMBIGUOUS on every affected document. Keep per-pair differences visible. Sort candidates by ID. A conflict never disappears just because one ML score is higher. Avoid first-row wins.
6. Refresh after decisions. Confirm only a current candidate with zero delta after source verification. Require a specific reason for ambiguous cases. A linked bill must already be approved. CPR bypasses GL review only. A variance, apparent fee, net payment, split or aggregate stays open. Missing bank evidence does not prove nonpayment.

## C. Human actions
| Action | Preconditions | Effect |
|---|---|---|
| APPROVE | Pending valid BILL, actual account from chart | Record selected code. If different, show as override. |
| REJECT | Pending BILL and unlinked | Exclude until reopened |
| REOPEN | Approved or rejected, unlinked | Return to pending |
| CONFIRM | Eligible pair under B, no prior link on either side | Append event and insert unique link |
| UNLINK | Exact current link | Append reason and remove active link |

Require a reason for every action. Recheck all conditions in service. Only APPROVE has a non-null gl. Only CONFIRM and UNLINK carry txn. To correct a linked account, unlink, reopen, approve new code and confirm again. Never edit the first prediction. Keep unmatched and unknown independent. D6 can have a valid total, unresolved account and no payment at the same time.
