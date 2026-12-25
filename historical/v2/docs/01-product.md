# Product brief | One bookkeeper closing one month
A small firm receives supplier bills and a bank export. The reviewer currently scans rows for repeated amounts and checks expense codes by hand. LedgerSense should expose uncertain cases and preserve the original suggestion when corrected. The benefit to measure is time saved per correctly reviewed document.

## Release contract
| ID | Need | Observable result |
|---|---|---|
| R1 | Import a known format twice safely | A repeated file creates zero new rows. Bad bank math rolls back the whole batch. |
| R2 | Suggest one of ten configurable accounts | Show the evidence, a reviewer choice and an explicit unknown. |
| R3 | Reconcile bills and CPR evidence | Show competing rows, credits, variance and unmatched items without guessing causes. |
| R4 | Correct and reverse decisions | Old evidence survives restart. One debit cannot settle two bills. |
| R5 | Export workpapers | A balanced, approved draft, full reconciliation and reviewed feedback can be checked independently. |
| R6 | Keep records local | Offline demo works. Error messages reveal no document contents. |
| R7 | Test learning against rules | Both experiments report denominators, errors and data origin or say insufficient data. |
| R8 | Optional assisted capture | A reviewer confirms evidence before a draft enters the same importer. |

**Days 1–10 target** R1–R6 on the two CSV formats. A pasted or typed bill can be entered in the CSV template. Use one local database per company and account. The bill represents an expense payable, even when a bank row is linked. The draft records that liability only. No payment entry is generated.

**Days 11–15 target** R7 and optional R8. Keep rules usable when no training data is available. For an ML course, protect days 11–13 by cutting capture first. Decide with the instructor whether two baselines meet the rubric before promising advanced models.

**Outside this pilot** Unmapped bank layouts, PDF bank statements, mixed currencies, overdrafts, refunds as expenses, payroll, inventory, capital assets, split settlements, opening ledger migration, statutory tax decisions, tax returns, bank connections, automated posting, multi-user access and cloud deployment. Route exceptions to the accountant's existing process.

## Validate before expanding
Ask a bookkeeper for a blank statement header, their expense list, what counts as a unique transaction and one invented example of a difficult payment. Confirm whether the bookkeeper needs payment entries or bills only. If their bank has no stable row IDs, keep real imports disabled until an adapter has an approved duplicate policy. If tax needs separate postings, keep draft journal disabled for that business.
