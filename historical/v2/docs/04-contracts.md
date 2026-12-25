# Data dictionary and service contract v1
The headers in fixtures/documents.csv and fixtures/bank.csv are exact and ordered. UTF-8 with optional BOM, comma separated, standard double quotes, LF or CRLF. Enforce policy limits before processing. Read at most max_file_bytes + 1 bytes. Reject extra columns, duplicate headers, NUL, embedded line breaks, control characters, blank rows, malformed quotes, undecodable input and empty files. No formula evaluation. Use strict CSV parsing. Export all numeric identifiers from the source as text to preserve zeros.

| Field | Rule |
|---|---|
| id | Stable unique per table, 1–64 ASCII letters, digits, underscore or hyphen, starting with a letter or digit. Never use row position. |
| date | Valid YYYY-MM-DD in business local date. Check format and calendar. Store as day. |
| kind | BILL or CPR. Bills are incoming supplier expenses. CPR is evidence only. |
| vendor | Nonblank, up to 120 characters. For CPR use issuing authority. |
| reference | Up to 80 characters. Document requires at least 4 normalized characters. Bank may be empty. Store as ref. |
| description, narration | Up to 500 characters. Description required, narration optional. Keep as data. |
| base, tax, discount | All required for BILL, all blank for CPR. Base is before discount and tax. Require discount <= base. |
| total | Positive. For CPR use printed payment amount. |
| debit, credit, balance | Required nonnegative. Exactly one of debit and credit positive. Supply separate opening balance. |

Money text uses ASCII digits, up to 11 whole digits, optional point and one or two decimal digits. No leading zeros except zero itself, commas, exponents, signs or spaces. Convert decimal strings directly to integer paisa, never via float. One rupee equals 100 paisa. Reject malformed amounts. Keep a BILL with inconsistent arithmetic as blocked evidence. Do not repair numbers silently.

## Identity
Digest = SHA-256 of raw file bytes. Same digest returns the earlier import with zero inserts. Reject a reused ID in a different file. A document identity_key is compact JSON of [kind,normalized vendor,normalized reference]. Vendor uses Unicode NFKC then casefold and collapsed whitespace. Reference uses uppercase then removes all except ASCII A–Z and 0–9. Preserve the original. Reject duplicate identities for investigation even if amount or day differs. Bank ID must be stable across overlapping exports. Before Commit show a warning for identical day, amounts, normalized reference and narration under different IDs for inspection (including B2 and B3 in the sample). Keep both rows after the operator confirms the preview. Never silently remove equal debits. Require the original statement order, nondecreasing date, and continuity from supplied opening to each balance. One file is one contiguous period. Confirm the opening externally. Reject overlaps with existing statement date ranges in v1.

## Planned Python service boundary
| Function | Success |
|---|---|
| import_docs(raw) | import_id, inserted, blocked, repeated |
| import_bank(raw, opening_text) | same summary, blocked=0 |
| propose() | run_id and counts by status |
| list_rows(run_id, status=None, offset=0, limit=50) | stable doc ID order, candidates, current states, expected_seq |
| review(request) | event seq and refreshed states |
| export_bundle(destination) | new directory with three CSVs, manifest and counts |

Review request example for the future service, with a local operator alias and an illustrative proposal ID.

~~~json
{"request_id":"req-01","doc":"D1","txn":null,"proposal":"p1","action":"APPROVE","gl":"5400","actor":"demo","reason":"Paper for office use","expected_seq":0}
~~~

Reject unknown keys. Use fresh UUIDs in the app. Require actor length 2–60, reason 1–500 after trimming, proposal from current run for APPROVE or CONFIRM, otherwise null. Expected_seq is a nonnegative integer. Reject stale choices even if UI controls were enabled. Return structured errors with code, field, one-based record number including header when applicable, and safe recovery message. Codes include BAD_FILE, LIMIT, BAD_AMOUNT, BAD_DIRECTION, BAD_BALANCE, DUPLICATE, OVERLAP, BLOCKED, STALE, CONFLICT, BUSY, IO_ERROR. Example BAD_BALANCE at record 4 means check opening and row order, then retry the entire file.

## Output snapshot
- journal.csv columns doc,date,line,account,debit,credit. Sort by doc then line. Two lines per approved BILL. Line 1 debits final GL gross total. Line 2 credits payable_demo for the same total. Zero on the opposite side. Never book a CPR, settlement or separate tax line. Mark this as a gross draft in the UI and manifest.
- recon.csv columns side,id,linked_id,status,amount,direction. One row per document and one per bank row. Status LINKED when confirmed, otherwise document proposal status or REJECTED, bank OPEN or CREDIT. Direction BILL, CPR, DEBIT or CREDIT. Count linked payments from one side only.
- feedback.csv columns doc,proposal_id,suggested_gl,final_gl,review_seq. Only currently approved bills, using their reviewed snapshot. No free text.
- manifest.json includes generated_utc, schema version, config hash, run ID, largest event seq, row counts, draft warning and SHA-256 per output. Format money with exactly two decimals. Write to a fresh temporary sibling directory and rename only after validation. Refuse overwrite. Never export silently to a cloud-synced path.
