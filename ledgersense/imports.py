"""Reviewed, append-only bank imports. No journal or chart writes."""
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

from .reconcile import reconcile
from .statement import Batch, MAX_BYTES, parse_csv
from .excel import parse_xlsx
from .storage import WorkspaceError, safe_path
from .workspace import Bank, Context


# Additive component schema, installed only inside the first successful import.
SCHEMA = (
    """CREATE TABLE import_batches(
        id TEXT PRIMARY KEY, bank TEXT NOT NULL REFERENCES bank_accounts(id),
        digest TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL CHECK(end>=start),
        opening INTEGER NOT NULL, closing INTEGER NOT NULL, source TEXT NOT NULL,
        coverage_start TEXT NOT NULL, coverage_opening INTEGER NOT NULL,
        row_count INTEGER NOT NULL CHECK(row_count>0), new_count INTEGER NOT NULL,
        gap INTEGER NOT NULL, overlap INTEGER NOT NULL, accepted TEXT DEFAULT CURRENT_TIMESTAMP,
        actor TEXT DEFAULT 'local-accountant', version INTEGER DEFAULT 1 CHECK(version=1),
        UNIQUE(bank,digest)) STRICT""",
    """CREATE TABLE bank_rows(
        batch TEXT REFERENCES import_batches(id), line INTEGER, day TEXT NOT NULL,
        description TEXT NOT NULL, signed INTEGER NOT NULL CHECK(signed<>0),
        reference TEXT NOT NULL, balance INTEGER, calculated INTEGER NOT NULL,
        revision INTEGER DEFAULT 1, status TEXT DEFAULT 'REVIEW',
        PRIMARY KEY(batch,line)) STRICT""",
    """CREATE TABLE import_links(
        batch TEXT REFERENCES import_batches(id), line INTEGER, original TEXT NOT NULL,
        original_line INTEGER NOT NULL, description TEXT NOT NULL, reference TEXT NOT NULL,
        balance INTEGER, PRIMARY KEY(batch,line), UNIQUE(batch,original,original_line),
        FOREIGN KEY(original,original_line) REFERENCES bank_rows(batch,line)) STRICT""",
    "CREATE INDEX bank_dates ON bank_rows(day,signed)",
)


@dataclass(frozen=True)
class Record:
    id: str
    digest: str
    start: date
    end: date
    opening: int
    closing: int
    new_count: int
    row_count: int
    accepted: str
    coverage_start: str
    coverage_opening: int
    gap: int
    overlap: int


@dataclass(frozen=True)
class Preview:
    context: Context
    bank: Bank
    path: Path
    start: date
    end: date
    batch: Batch
    records: tuple[Record, ...]
    candidates: dict
    previous: int | None
    gap: bool
    overlap: bool

    @property
    def existing(self):
        return next((r for r in self.records if r.digest == self.batch.digest), None)


def _history(db, bank):
    row = db.execute("SELECT alias,currency,active,linked_head FROM bank_accounts WHERE id=?",
                     (bank.id,)).fetchone()
    if row != (bank.alias, "GBP", 1, bank.linked_head):
        raise WorkspaceError("BANK_CHANGED: select an active bank again.")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='import_batches'").fetchone():
        return ()
    rows = db.execute("""SELECT id,digest,start,end,opening,closing,new_count,row_count,accepted,
                                coverage_start,coverage_opening,gap,overlap,version
                         FROM import_batches WHERE bank=? ORDER BY end,start,rowid""", (bank.id,))
    records = []
    for key, digest, start, end, *values, version in rows:
        if version != 1:
            raise WorkspaceError("BAD_VERSION: incompatible import history.")
        records.append(Record(key, digest, date.fromisoformat(start), date.fromisoformat(end), *values))
    return tuple(records)


def history(app, context, bank_id):
    bank = app.bank(context, bank_id)
    with app._bound(context) as db:
        return _history(db, bank)


def _periods(records):
    # For an extended statement only its new suffix contributes to coverage.
    return [replace(r, start=date.fromisoformat(r.coverage_start), opening=r.coverage_opening)
            for r in records if r.new_count]


def _inspect(db, context, bank, path, start, end, batch):
    records = _history(db, bank)
    # A reviewed copy is evidence only. It cannot change a period's closing.
    periods = _periods(records)
    before = [r for r in periods if r.end < start]
    after = [r for r in periods if r.start > end]
    prior = before[-1] if before else None
    following = min(after, key=lambda r: r.start, default=None)
    previous = prior.closing if prior and (start-prior.end).days == 1 else None
    gap = bool((prior and previous is None) or (following and (following.start-end).days > 1))
    overlap = any(r.start <= end and start <= r.end for r in periods)
    candidates = {}
    if overlap:
        for key, line, day, signed, desc, ref, balance in db.execute(
                """SELECT batch,line,day,signed,description,reference,calculated
                   FROM bank_rows JOIN import_batches ON batch=id
                   WHERE bank=? AND day BETWEEN ? AND ? ORDER BY bank_rows.rowid""",
                (bank.id, str(start), str(end))):
            candidates.setdefault((day, signed, balance), []).append((key, line, desc, ref, balance))
    return Preview(context, bank, path, start, end, batch, records, candidates, previous, gap, overlap)


def _local(path):
    path = Path(path).absolute()
    if path.drive.startswith("\\\\") or path.is_reserved() or ":" in str(path)[len(path.drive):]:
        raise WorkspaceError("BAD_PATH: choose a local file or directory.")
    safe_path(path)
    return path


def preview_file(app, context, bank_id, path, start, end):
    bank = app.bank(context, bank_id)
    if not bank.active or bank.currency != context.company.currency:
        raise WorkspaceError("BAD_BANK: select an active bank in this company.")
    try:
        path = _local(path)
        if path.suffix.lower() not in (".csv",".xlsx") or not path.is_file():
            raise ValueError
        with path.open("rb") as f:
            data = f.read(MAX_BYTES + 1)
    except (ValueError, OSError):
        raise WorkspaceError("BAD_FILE: select a readable local CSV or XLSX.") from None
    parser = parse_xlsx if path.suffix.lower() == ".xlsx" else parse_csv
    batch = parser(data, start, end)
    if app.bank(context, bank_id) != bank:
        raise WorkspaceError("BANK_CHANGED: select the bank again.")
    return batch


def prepare(app, context, bank_id, path, start, end):
    if type(start) is not date or type(end) is not date or start > end:
        raise WorkspaceError("BAD_PERIOD: confirm both statement dates.")
    bank = app.bank(context, bank_id)
    path = Path(path).absolute()
    batch = preview_file(app, context, bank_id, path, start, end)
    with app._bound(context) as db:
        plan = _inspect(db, context, bank, path, start, end, batch)
        app._import_previews[id(plan)] = plan
        return plan


def _resolve(plan, opening, closing, links):
    periods = _periods(plan.records)
    coverage = plan.start, opening
    if plan.previous is not None and opening != plan.previous:
        raise WorkspaceError("BAD_OPENING: conflicts with previous confirmed closing.")
    for r in periods:
        if (r.start-plan.end).days == 1 and closing != r.opening:
            raise WorkspaceError("BAD_CLOSING: conflicts with next confirmed opening.")
    new, copies = [], []
    used = set()
    running = opening
    for row in plan.batch.rows:
        running += row.signed_pence
        day = str(row.day)
        matches = plan.candidates.get((day, row.signed_pence, running), ())
        if any(r.start <= row.day <= r.end for r in periods):
            target = links.get(row.line)
            match = next((m for m in matches if m[:2] == target), None)
            if not match or target in used or match[4] != running:
                raise WorkspaceError(f"OVERLAP line {row.line}: confirm a distinct matching source "
                                     "with the same balance or hold for investigation.")
            if (match[2].strip().casefold() != row.description.strip().casefold()
                    or (match[3] and row.reference and match[3] != row.reference)):
                raise WorkspaceError(f"CONFLICT line {row.line}: description or reference differs.")
            used.add(target)
            copies.append((row.line, *target, row.description, row.reference, row.balance_pence))
        else:
            new.append((row.line, day, row.description, row.signed_pence, row.reference,
                        row.balance_pence, running))
    if len(copies) != len(links):
        raise WorkspaceError("BAD_LINK: remove unrelated decisions.")
    if new and plan.overlap:
        # Only extend an accepted prefix. Never splice transactions into closed periods.
        covered = sorted((r for r in periods if r.end >= plan.start and r.start <= plan.end),
                         key=lambda r: r.start)
        frontier = covered[0].end
        if plan.start < covered[0].start:
            raise WorkspaceError("OVERLAP: split earlier uncovered dates into a separate import.")
        for period in covered[1:]:
            if (period.start-frontier).days > 1:
                raise WorkspaceError("GAP: import the missing period separately.")
            frontier = max(frontier, period.end)
        last = next(r for r in periods if r.end == frontier)
        if date.fromisoformat(new[0][1]) <= frontier or new[0][-1]-new[0][3] != last.closing:
            raise WorkspaceError("OVERLAP: new movements must continue from the accepted closing.")
        coverage = frontier + timedelta(days=1), last.closing
    return new, copies, coverage


def commit(app, context, plan, opening, closing, links, *, confirmed):
    if app._import_previews.get(id(plan)) is not plan:
        raise WorkspaceError("STALE: use the original issued preview.")
    if confirmed is not True or context is not plan.context:
        raise WorkspaceError("CONFIRM: review in the original company and confirm import.")
    batch = preview_file(app, context, plan.bank.id, plan.path, plan.start, plan.end)
    if batch != plan.batch:
        raise WorkspaceError("STALE: source changed. Preview again.")
    reconcile(batch, opening, closing)
    with app._bound(context) as db:
        current = _inspect(db, context, plan.bank, plan.path, plan.start, plan.end, batch)
        prior = current.existing
        if prior:
            if (prior.start, prior.end, prior.opening, prior.closing) != (
                    plan.start, plan.end, opening, closing):
                raise WorkspaceError("CONFLICT: same file already saved with different metadata.")
            return prior.id
        if current != plan:
            raise WorkspaceError("STALE: history changed. Preview again.")
        new, copies, (start, balance) = _resolve(current, opening, closing, links)
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='import_batches'").fetchone():
            for sql in SCHEMA:
                db.execute(sql)
        key = uuid4().hex
        db.execute("""INSERT INTO import_batches
                      (id,bank,digest,start,end,opening,closing,source,row_count,new_count,gap,overlap,
                       coverage_start,coverage_opening)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (key, plan.bank.id, batch.digest, str(plan.start), str(plan.end), opening,
                    closing, plan.path.name, len(batch.rows), len(new), plan.gap, plan.overlap,
                    str(start), balance))
        db.executemany("""INSERT INTO bank_rows
                          (batch,line,day,description,signed,reference,balance,calculated)
                          VALUES(?,?,?,?,?,?,?,?)""", ((key, *row) for row in new))
        db.executemany("INSERT INTO import_links VALUES(?,?,?,?,?,?,?)",
                       ((key, *row) for row in copies))
        return key
