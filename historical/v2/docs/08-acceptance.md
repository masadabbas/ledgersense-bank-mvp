# Acceptance and demo
Before each test use an isolated workspace. The supplied six checks cover reference behavior only. Implement service and UI checks separately. Test the installed app after restart.

| ID | Exercise | Required observation |
|---|---|---|
| T01 R6 | Fresh start, corrupt policy, unknown schema | Empty screen works. Bad config or schema refuses writes. |
| T02 R1 | Import sample files with opening 10000.00 | 6 documents, 7 rows, final 7820.00. D5 blocked. Leading zero on CPR preserved. |
| T03 R1 | Repeat file, change D1 ID only, corrupt last balance by 0.01, both sides positive, oversized bytes | Repeat inserts zero. Invalid new batch writes nothing. Test each independently. |
| T04 R2 | Inspect all six GL results and “ad” within “road” | Exact fixture output. No substring hit. No CPR expense. |
| T05 R3 | Compare indexed candidates to fixture, shuffled eligible rows, day boundaries and shared B1 | Same pairs independent of iteration order. Shared B1 ambiguous. B6 never pays D6. |
| T06 R4 | Save approval twice with same key, then stale second editor | One event, stale rejected. Original proposal survives reopen. |
| T07 R3 R4 | Try D3/B4, link CPR, collide on used debit, simulate failure between event and link | Variance blocked. CPR permitted. Conflict rejected. No orphan event on failure. |
| T08 R5 | Run demo below, read all outputs back | 2 journal lines, 13 recon rows, 1 feedback row. No CPR expense. |
| T09 R6 | Offline start, unsafe cell, malformed UTF-8, read-only destination | No external calls or private log text. Errors actionable. No partial bundle. |
| T10 R4 | Close, restore a backup to a new folder, check history and totals | Events, links, sums and IDs match. |
| T11 R7 | Deliberately overlap vendor and statement IDs, remove positive class | Leakage blocks training. Undefined metrics labeled. |
| T12 R8 | Feed repeated totals, missing tax, bad JSON and embedded instructions | Draft stays unconfirmed. No service writes or tool actions. |

## Six-minute owner demonstration
- 0–1 min. Import both fixtures, opening PKR 10,000. Verify 3,130 debits and 950 credits. Explain D5.
- 1–2 min. Approve D1 as 5400 after checking the description. Leave all other expenses pending. Show the stored original suggestion.
- 2–3 min. Confirm D1/B1 and D4/B5 separately. Refresh after each write. Explain why the CPR never reaches the journal.
- 3–4 min. Show D2's two equal choices, D3's minus PKR 40 variance and D6's credit. Leave all open.
- 4–5 min. Export. Check draft debit 1100.00 and credit 1100.00. Confirm two linked bank rows, four open debits and one credit.
- 5–6 min. Restart, show history, then unlink D1 and reopen its approval. A new export has zero journal lines. The first export remains unchanged.

## Pilot decision
Use templates/pilot.csv to time comparable manual and assisted batches in alternating order. Count corrections, wrong confirmed links, blocked legitimate cases and total minutes including cleanup. Compute minutes per correctly completed case with unresolved counts alongside it. Require every applicable T01–T10 check, no unexplained differences, a successful restore, no privacy incidents and accountant review of the chart and draft. Stop on any wrong confirmed link. Investigate before resuming. Expand only if independent testing shows a useful time saving at acceptable quality.
