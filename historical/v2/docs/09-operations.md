# Private pilot runbook
## Before use
Use fictional files until the bookkeeper authorizes the purpose, access, retention and deletion process. Use a dedicated, locked OS account, a private encrypted local volume and an encrypted offline backup. Keep private data outside the repo, outside sync folders and outside every AI tool's accessible workspace. Disable automatic folder indexing, cloud backups and telemetry for private material. If isolation cannot be verified, stay with synthetic data. SQLite here provides no built-in application password. This design assumes a single trusted OS user.

Prepare dependencies on a clean system before opening records. Record Python, SQLite, package versions and checksums. Test with networking disabled. Review outbound connections using operating-system tools. Never let a model select commands, files or destinations. Record only random request IDs, operation, duration, outcome code and counts in logs. Exclude raw errors, filenames, financial identifiers and snippets.

## Input and export threats
Accept only the contracted CSV in the pilot. Enforce size and row limits before storage, bound field length, parameterize SQL and use a fixed workspace directory. Do not follow paths embedded in records. Write exports using csv.writer with quoting for every cell. Restrict IDs to start with an ASCII letter or digit for export or reject before import. For any free-text extension reject control characters and formula starters after whitespace, including = + - @ and full-width equivalents. Never concatenate CSV manually. Test with intended spreadsheet software, including reopening. Reimport with text columns for identifiers. Prefer excluding uncontrolled text altogether.

## Recovery drill
1. Stop imports and close the app. Use sqlite3.Connection.backup to a new encrypted destination. Preserve matching configs and original authorized input files separately. Record checksums, schema version, latest event sequence and row counts.
2. Restore into a different workspace. Verify PRAGMA integrity_check returns ok and foreign_key_check returns zero rows. Compare source digests, balances, replayed links, approved totals and event counts. Keep the old copy intact.
3. On release failure reopen the last known working code with its matching database copy. If later decisions exist, reconcile them with the owner before using that copy. Do not silently lose newer reviews.
4. On suspected exposure stop using the workspace, restrict access, preserve minimal evidence and inform the responsible owner. Review data destinations and seek appropriate incident guidance. Delete expired data across originals, caches, exports and backups according to the approved schedule.

## Release checklist
Fresh Windows venv, clean checkout, no secrets or untracked private files, verified dependencies, offline test, T01–T10 evidence, backup restore, known limitations, owner sign-off and rollback location. Record startup time, peak memory and import duration at 50, 500 and 5000 rows. Include repeated equal amounts. If the candidate list is too large to handle safely, stop with a clear limit error before writing proposals. Never silently truncate candidates.
