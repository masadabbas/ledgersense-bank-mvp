# Technical design | One process
Use Python 3.12, Tkinter/ttk, csv, datetime, hashlib, json, sqlite3 and unittest. No network listener, server, browser, GPU or model daemon is required. This choice leaves time for review logic and data quality. Machine learning imports belong only in the optional experiment package.

## Planned package boundaries
| Path under ledgersense/ | Responsibility |
|---|---|
| __main__.py, settings.py | Resolve explicit workspace, load validated policy and account list once and start UI |
| ingest.py | Bytes to typed rows, digest and row errors. No writes |
| store.py | Connection factory, schema version, transactions and read queries |
| decisions.py | Pure classification, candidate generation and conflict flags |
| service.py | Coordinate imports, save snapshots, review and export |
| ui.py | Widgets, keyboard bindings, progress and actionable errors |
| exports.py | Read a consistent snapshot and serialize approved workpapers |
| experiments/ | Offline training and evaluation on isolated datasets |
| capture.py | Optional local draft adapter |

The supplied reference/ package is separate. Avoid depending on its trusted-only CSV reader. Use a single connection per operation. Keep database transactions short. For slow work run one worker with its own connection and return results via queue + Tk after(). Only the main thread updates widgets. Disable duplicate clicks.

## Storage and consistency
Create a new empty database from reference/schema.sql once. Check PRAGMA user_version on reopen. Refuse unknown versions. Enable foreign_keys on every connection, set busy_timeout to 3000 ms and handle busy as retryable. Never use INSERT OR REPLACE on history. Persist money as integers and UTC timestamps as ISO 8601 with Z. Never store the original file path. Use UUIDs for internal IDs. The document and bank primary keys are the imported IDs.

Use BEGIN IMMEDIATE for a write. Recheck digest, identifiers and review version inside the transaction. Insert the import and every accepted row, then commit. On any exception roll back. Hash each config file's exact bytes with SHA-256 and combine the two hex digests in accounts, policy order with a colon, then SHA-256 that ASCII string. Store this in proposals.policy_hash. A run saves one summary for every document including CPR, blocked and closed items, stored as a GL summary with txn NULL plus one proposal per candidate. Payload is JSON with status, reasons, gl, lag, delta and optional score. Use null for absent facts. Preserve old runs. If data changed, mark the prior view stale and require a refresh.

Review reads max events.seq for the document (zero if none) and compares expected_seq. A repeated request_id with identical fields returns the original result before checking freshness. Different payload with same key fails. Append event and change links in one transaction. Derive GL state from the last APPROVE, REJECT or REOPEN event. Link state comes from links. Replay CONFIRM and UNLINK in sequence to check links on restore. The triggers guard ordinary edits. A database owner can alter history. Make no tamper-proof claim.

For a larger deployment, design authentication, tenant isolation, backups, migrations and concurrency before replacing the service boundary with FastAPI/PostgreSQL. Maintain contract tests at that boundary. No HTTP API is required by this release.

For v1, keep the current run ID in process memory. Clear it after imports or decisions and regenerate on startup or refresh. Track input revisions with the import count and max event sequence. Compare these inside each review transaction. Limit each workspace to one active app instance. After an export or review failure show a safe recovery action. Store approved GL evidence via the proposal referenced in the event, even if a newer run exists. Do not allow silent changes to chart codes in an existing workspace.
