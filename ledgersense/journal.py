"""Company-local manual journal commands. Amounts are integer GBP pence."""
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import date
from hashlib import sha256
import json
from uuid import UUID, uuid4
from weakref import WeakKeyDictionary

from .chart import _heads
from .chart_schema import version
from .statement import MAX_PENCE
from .storage import WorkspaceError


DDL = (
    """CREATE TABLE journal_events(
        seq INTEGER PRIMARY KEY, event TEXT UNIQUE NOT NULL, request TEXT UNIQUE NOT NULL,
        digest TEXT NOT NULL, action TEXT NOT NULL CHECK(action IN
        ('OPENING','ADJUSTMENT','REVERSAL','LOCK')), day TEXT NOT NULL,
        reason TEXT NOT NULL CHECK(length(trim(reason))>0), chart INTEGER NOT NULL,
        original TEXT UNIQUE REFERENCES journal_events(event),
        actor TEXT NOT NULL DEFAULT 'local-accountant', created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        schema_version INTEGER NOT NULL DEFAULT 1 CHECK(schema_version=1),
        CHECK((action='REVERSAL')=(original IS NOT NULL))) STRICT""",
    """CREATE TABLE journal_lines(
        event TEXT REFERENCES journal_events(event) DEFERRABLE INITIALLY DEFERRED,
        position INTEGER CHECK(position>0), head TEXT NOT NULL REFERENCES heads(id),
        code TEXT NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL,
        debit INTEGER NOT NULL CHECK(debit>=0), credit INTEGER NOT NULL CHECK(credit>=0),
        CHECK((debit>0)<>(credit>0)), PRIMARY KEY(event,position)) STRICT""",
    """CREATE TRIGGER sealed_lines BEFORE INSERT ON journal_lines
        WHEN EXISTS(SELECT 1 FROM journal_events WHERE event=NEW.event)
        BEGIN SELECT RAISE(ABORT,'sealed'); END""",
    """CREATE TRIGGER balanced_event BEFORE INSERT ON journal_events
        WHEN (SELECT CASE WHEN NEW.action='LOCK' THEN count(*)<>0
              ELSE count(*)<2 OR sum(debit)<>sum(credit) END
              FROM journal_lines WHERE event=NEW.event)
        BEGIN SELECT RAISE(ABORT,'unbalanced'); END""",
    *(f"""CREATE TRIGGER immutable_{table}_{op} BEFORE {op} ON {table}
          BEGIN SELECT RAISE(ABORT,'immutable'); END"""
      for table in ('journal_events', 'journal_lines') for op in ('UPDATE', 'DELETE')),
)


@dataclass(frozen=True)
class Line:
    head: str
    debit: int
    credit: int


@dataclass(frozen=True)
class Detail(Line):
    code: str
    name: str
    kind: str


@dataclass(frozen=True, eq=False)
class Entry:
    event: str
    action: str
    day: date
    reason: str
    lines: tuple[Detail, ...]
    original: str | None
    chart: int
    revision: int
    created: str = ""


def _uuid(value):
    try:
        return str(UUID(value))
    except (TypeError, ValueError, AttributeError):
        raise WorkspaceError("BAD_UUID: use a valid command or event ID.") from None


def _revision(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='journal_events'").fetchone():
        return 0
    seq, schema = db.execute("SELECT seq,schema_version FROM journal_events ORDER BY seq DESC LIMIT 1").fetchone()
    if schema != 1:
        raise WorkspaceError("BAD_VERSION: check the journal schema.")
    return seq


def _lines(db, event):
    return tuple(Detail(*row) for row in db.execute(
        "SELECT head,debit,credit,code,name,kind FROM journal_lines WHERE event=? ORDER BY position",
        (event,)))


def _manual(db, lines):
    available = {h.id: h for h in _heads(db) if h.postable}
    result = []
    for line in lines:
        if type(line) is not Line or type(line.head) is not str or line.head not in available:
            raise WorkspaceError("BAD_HEAD: choose a confirmed active account in this company.")
        if (any(type(n) is not int or not 0 <= n <= MAX_PENCE for n in (line.debit, line.credit))
                or bool(line.debit) == bool(line.credit)):
            raise WorkspaceError("BAD_AMOUNT: use one positive side in whole pence.")
        h = available[line.head]
        result.append(Detail(h.id, line.debit, line.credit, h.code, h.name, h.kind))
    total = sum(l.debit for l in result)
    if len(result) < 2 or total > MAX_PENCE or total != sum(l.credit for l in result):
        raise WorkspaceError("UNBALANCED: enter equal debit and credit totals within range.")
    return tuple(result)


def _inverse(db, original, day):
    source = db.execute("SELECT action,day FROM journal_events WHERE event=?", (original,)).fetchone()
    if (not source or source[0] not in ("OPENING", "ADJUSTMENT") or str(day) < source[1]
            or db.execute("SELECT 1 FROM journal_events WHERE original=?", (original,)).fetchone()):
        raise WorkspaceError("BAD_REVERSAL: choose an unreversed entry on or after its date.")
    # Invert only the historical lines, including any subsequently archived heads.
    return tuple(Detail(l.head, l.credit, l.debit, l.code, l.name, l.kind) for l in _lines(db, original))


class Journal:
    def __init__(self, app, context):
        self.app = app
        self.context = context
        self._issued = WeakKeyDictionary()

    def history(self):
        with self.app._bound(self.context) as db:
            if not _revision(db):
                return ()
            return tuple(Entry(key, action, date.fromisoformat(day), reason, _lines(db, key),
                               original, chart, seq-1, created)
                         for key, action, day, reason, original, chart, seq, created in db.execute(
                             """SELECT event,action,day,reason,original,chart,seq,created
                                FROM journal_events ORDER BY seq"""))

    def prepare(self, action, day, reason, lines=(), *, original=None, event=None):
        if type(day) is not date or type(reason) is not str or not reason.strip() or not reason.isprintable():
            raise WorkspaceError("BAD_INPUT: provide a date and a readable reason.")
        key = str(uuid4()) if event is None else _uuid(event)
        with self.app._bound(self.context) as db:
            if not version(db):
                raise WorkspaceError("NO_CHART: configure the company chart first.")
            seq = _revision(db)
            if seq:
                lock = db.execute("SELECT max(day) FROM journal_events WHERE action='LOCK'").fetchone()[0]
                if lock and str(day) <= lock:
                    raise WorkspaceError("LOCKED: choose a date after " + lock)
                if db.execute("SELECT 1 FROM journal_events WHERE event=?", (key,)).fetchone():
                    raise WorkspaceError("ALREADY_POSTED: check journal history.")
            if action in ("OPENING", "ADJUSTMENT") and original is None:
                details = _manual(db, lines)
            elif action == "REVERSAL" and not lines and seq:
                original = _uuid(original)
                details = _inverse(db, original, day)
            elif action == "LOCK" and not lines and original is None:
                details = ()
            else:
                raise WorkspaceError("BAD_ACTION: check the action and original journal.")
            entry = Entry(key, action, day, reason.strip(), details, original, version(db), seq)
            # Never persist caller-owned fields, even if a frozen object is mutated.
            self._issued[entry] = (self.context, deepcopy(entry))
            return entry

    def approve(self, entry, request, *, approved=False):
        if approved is not True or type(entry) is not Entry or entry not in self._issued:
            raise WorkspaceError("BAD_APPROVAL: confirm the issued preview.")
        context, snapshot = self._issued[entry]
        if context is not self.context or asdict(entry) != asdict(snapshot):
            raise WorkspaceError("STALE: preview details changed.")
        entry = snapshot
        request = _uuid(request)
        payload = [self.context.company.id, asdict(entry)]
        digest = sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
        with self.app._bound(self.context) as db:
            seq = _revision(db)
            if seq:
                prior = db.execute("SELECT digest,event FROM journal_events WHERE request=?", (request,)).fetchone()
                if prior:
                    if prior[0] != digest:
                        raise WorkspaceError("REQUEST_CONFLICT: command details changed.")
                    return prior[1]
            if (seq, version(db)) != (entry.revision, entry.chart):
                raise WorkspaceError("STALE: review the current chart and history again.")
            if not seq:
                for sql in DDL:
                    db.execute(sql)
            # Lines and their sealing event share a single BEGIN IMMEDIATE transaction.
            for pos, line in enumerate(entry.lines, 1):
                db.execute("INSERT INTO journal_lines VALUES(?,?,?,?,?,?,?,?)",
                           (entry.event, pos, line.head, line.code, line.name, line.kind,
                            line.debit, line.credit))
            db.execute("""INSERT INTO journal_events(event,request,digest,action,day,reason,chart,original)
                          VALUES(?,?,?,?,?,?,?,?)""",
                       (entry.event, request, digest, entry.action, str(entry.day), entry.reason,
                        entry.chart, entry.original))
            db.executemany("INSERT INTO head_usage VALUES(?,?)",
                           ((head, entry.event) for head in {l.head for l in entry.lines}))
            return entry.event
