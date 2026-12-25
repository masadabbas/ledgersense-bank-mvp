# Working with one developer and an AI assistant
Use a single writer. You own scope, sample answers, privacy and the final review. An assistant can generate code, explain a traceback or inspect a diff. A second pass may review the result. No IDE-specific slash command is required.

## Session routine
1. Open only the clean source folder. Select the venv interpreter. Check the active task and latest handoff. Verify the assistant can name the relevant contract and test before allowing edits.
2. Paste today's task. Ask for a tiny example first if a term is unfamiliar. Use a fresh session when changing tasks. In a hosted tool use fictional data only.
3. Inspect git diff and git status --short. Check new files as well as tracked edits. Run the commands yourself. Try one bad input in the UI. If a test passes unexpectedly, temporarily break the relevant local condition in an isolated copy and check the test catches it.
4. Stage only reviewed paths. Inspect git diff --cached. Commit locally with task ID and behavior. Never upload records or model artifacts. Start the next task from STATE.md.

## Copy for read-only review
Read AGENTS.md, STATE.md, the current task, the named requirements and the actual diff. Make no changes. Identify the highest-impact reproducible bug first. For each finding give path, function, smallest fictional input, expected behavior, observed behavior and a regression test. Check integer money, stale reviews, transaction rollback, leakage, unsafe exports and privacy. Separate verified defects from suspicions. Report what you did not run.

## Copy for a failing test
Reproduce this failure using the smallest synthetic case. Inspect the exact traceback, interpreter and installed signature. Explain the first broken assumption in beginner English. Add a regression test, make the smallest in-scope fix and run the focused and full suites. Preserve the expected answer and public contract. If blocked, record the specific missing evidence.

## Red flags
“Works perfectly” without command output, changed test data to hide a mismatch, hardcoded demo metrics, missing requirements inferred from chats, unexpected model downloads, hidden network calls and a new dependency without a reason. Reject a change that silently treats a missing value as zero or approves a suggestion.
