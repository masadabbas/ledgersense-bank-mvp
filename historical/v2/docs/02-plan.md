# Solo schedule | 10 core workdays plus 5 extension days
Budget 3–5 focused hours per day. Ten workdays are roughly 30–50 hours. Fifteen are 45–75. These are estimates for one developer using AI assistance. Use the first 20 minutes to understand the contract, then build one slice, reserve 45 minutes for verification and 10 for handoff. A day is a work block, independent of calendar dates.

| Day | Focus | Finish when |
|---|---|---|
| [01](../tasks/01.md) | Foundation | Bad safety switch fails, valid check prints versions without paths. |
| [02](../tasks/02.md) | Typed imports | Verify opening 10000, closing 7820, leading zeros, blocked D5 and malformed last row. |
| [03](../tasks/03.md) | Storage | Repeat imports, identity collision and injected mid-write failure leave expected counts after reopening. |
| [04](../tasks/04.md) | Expense suggestions | Match all six expected codes including null and 9999. Test substring and mixed items. |
| [05](../tasks/05.md) | Bank candidates | Match expected.json and test the date boundaries, empty reference, credit and shared debit. |
| [06](../tasks/06.md) | Review actions | Prove collision handling, rollback, override history, stale rejection, unlink and reopen. |
| [07](../tasks/07.md) | Draft outputs | Automate the demo sequence and read all three outputs back. Simulate write failure. |
| [08](../tasks/08.md) | Import and expense screens | Manually select both CSVs, inspect D5, approve D1 and verify restart. Record untested UI explicitly. |
| [09](../tasks/09.md) | Reconciliation and export screens | Walk through the demo in a clean temporary workspace. Verify no default selection on D2. |
| [10](../tasks/10.md) | Pilot rehearsal | Compare totals, history and links after restore. Mark pilot blocked for any missing required evidence. |
| [11](../tasks/11.md) | Data partitions | Check disjoint components, deliberate overlap rejection, deterministic regeneration and missing classes. |
| [12](../tasks/12.md) | Account experiment | Show support, macro F1, abstentions, top three and failures. Label synthetic results. |
| [13](../tasks/13.md) | Pair experiment | Report AP, ROC AUC, F1, blocking recall, conflict suppression and top-1 results with denominators. Test single class. |
| [14](../tasks/14.md) | Optional capture | Repeated totals, missing fields and malicious instructions stay unresolved. If time is short skip this task and document it. |
| [15](../tasks/15.md) | Release decision | Record measured evidence and skipped items. Give the owner a go or hold recommendation with reasons. |

## Recovery when behind
At day 5 compare the six outputs before designing the UI. If behind, keep the service and simplify screen styling. At day 7 protect the tested review and export workflow. At day 10 keep the release private if recovery or any critical check fails. Use extension days for fixes before optional features. Delay capture first, then model comparisons. Keep the command-line examples as the teaching fallback. Never trade away human checks, privacy, balance validation or history to meet the calendar.
