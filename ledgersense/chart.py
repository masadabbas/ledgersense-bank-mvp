"""Company-scoped chart previews, decisions, snapshots and private relationships."""
from dataclasses import dataclass, replace
import hashlib
import json
import re
import secrets
from uuid import UUID

from .chart_input import read_chart, validate
from .chart_schema import version
from .storage import WorkspaceError
from .taxonomy import CHOICES, TYPES, key, suggest
from .workspace import _name

COLUMNS = "id,code,name,inferred,kind,bank,status,active,revision"
ROLES = {"CUSTOMER","SUPPLIER","DIRECTOR","INTERCOMPANY","BANK","OWN_ACCOUNT","UNKNOWN"}


@dataclass(frozen=True)
class Preview:
    context: object
    revision: int
    rows: tuple


@dataclass(frozen=True)
class Head:
    id: str
    code: str
    name: str
    inferred: str
    kind: str
    bank: bool
    status: str
    active: bool
    revision: int

    @property
    def postable(self):
        return bool(self.active and self.kind in TYPES and self.status == "CONFIRMED")


@dataclass(frozen=True)
class Party:
    id: str
    name: str
    roles: tuple
    company_number: str | None
    version: int


def _heads(db):
    if not version(db):
        return []
    return [Head(*r) for r in db.execute(f"SELECT {COLUMNS} FROM heads ORDER BY code_key")]


def _mapping(choice):
    if choice not in CHOICES:
        raise WorkspaceError("BAD_TYPE: select a supported type or HOLD.")
    bank = choice == "BANK"
    kind = "ASSET" if bank else choice if choice in TYPES else "UNKNOWN"
    return kind, bank, choice if kind == "UNKNOWN" else "CONFIRMED"


def _store(db, h):
    db.execute("""INSERT INTO heads VALUES(?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET name=excluded.name,kind=excluded.kind,
        bank=excluded.bank,status=excluded.status,active=excluded.active,revision=excluded.revision""",
        (h.id,h.code,h.code.casefold(),h.name,h.inferred,h.kind,h.bank,h.status,h.active,h.revision))
    db.execute(f"INSERT INTO head_history SELECT {COLUMNS} FROM heads WHERE id=?", (h.id,))
    if h.bank and h.postable:
        db.execute("INSERT OR IGNORE INTO bank_heads VALUES(?)", (h.id,))
    else:
        db.execute("DELETE FROM bank_heads WHERE head_id=?", (h.id,))


def _advance(db, revision):
    db.execute("UPDATE chart_state SET revision=?", (revision,))
    db.execute("UPDATE approved_patterns SET active=0 WHERE active=1")
    return revision


class Chart:
    def __init__(self, app, context):
        self.app = app
        self.context = context

    def _db(self):
        return self.app._bound(self.context)

    def snapshot(self):
        with self._db() as db:
            return version(db), _heads(db)

    def heads(self):
        return self.snapshot()[1]

    def history(self, head_id):
        with self._db() as db:
            if not version(db):
                return []
            return [Head(*r) for r in db.execute(
                f"SELECT {COLUMNS} FROM head_history WHERE id=? ORDER BY revision", (head_id,))]

    def _preview(self, rows):
        revision, heads = self.snapshot()
        return Preview(self.context, revision, suggest(rows, heads))

    def preview(self, data):
        return self._preview(read_chart(data))

    def add(self, code, name):
        return self._preview(validate([(1, (code, name))]))

    def confirm(self, preview, changes, request_id, *, approved=False):
        if approved is not True or preview.context is not self.context:
            raise WorkspaceError("BAD_APPROVAL: review in the original company.")
        try:
            request_id = str(UUID(request_id))
        except (ValueError, TypeError, AttributeError):
            raise WorkspaceError("BAD_REQUEST: use a request UUID.") from None
        rows = validate(enumerate(((r.code,r.name) for r in preview.rows), 1))
        if set(changes) - {r.code for r in preview.rows}:
            raise WorkspaceError("BAD_CODE: correct only previewed codes.")
        payload = [preview.revision, rows, changes]
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        with self._db() as db:
            revision = version(db, create=True)
            prior = db.execute("SELECT digest,revision FROM chart_requests WHERE id=?", (request_id,)).fetchone()
            if prior:
                if digest != prior[0]:
                    raise WorkspaceError("REQUEST_CONFLICT: review and start a new request.")
                return prior[1]
            if revision != preview.revision or suggest(rows, _heads(db)) != preview.rows:
                raise WorkspaceError("STALE_PREVIEW: preview the current chart again.")
            for r in preview.rows:
                kind, bank, status = _mapping(changes.get(r.code, r.choice))
                head = Head(secrets.token_hex(16), r.code, r.name, r.kind,
                            kind, bank, status, True, revision+1)
                _store(db, head)
            db.execute("INSERT INTO chart_requests VALUES(?,?,?)", (request_id,digest,revision+1))
            return _advance(db, revision+1)

    def edit(self, head_id, name, choice, revision):
        self._change(head_id, revision, (name, choice))

    def archive(self, head_id, revision):
        self._change(head_id, revision, None)

    def _change(self, head_id, revision, edit):
        with self._db() as db:
            if revision != version(db):
                raise WorkspaceError("STALE_CHART: refresh the chart.")
            h = next((h for h in _heads(db) if h.id == head_id and h.active), None)
            if not h:
                raise WorkspaceError("BAD_HEAD: choose an active local head.")
            if db.execute("SELECT 1 FROM bank_accounts WHERE linked_head=?", (head_id,)).fetchone():
                raise WorkspaceError("LINKED_BANK: keep the bank mapping intact.")
            if edit:
                if db.execute("SELECT 1 FROM head_usage WHERE head_id=?", (head_id,)).fetchone():
                    raise WorkspaceError("USED_HEAD: archive the used head instead.")
                name, choice = edit
                name = validate([(1,(h.code,name))])[0][1]
                kind, bank, status = _mapping(choice)
                h = replace(h, name=name, kind=kind, bank=bank, status=status)
            else:
                h = replace(h, active=False)
            _store(db, replace(h, revision=revision+1))
            _advance(db, revision+1)

    def confirm_party(self, name, roles, aliases=(), company_number=None, note=""):
        name = _name(name)
        labels = {key(label):label for label in [name, *map(_name, aliases)]}
        roles = set(roles)
        if (not roles or not roles <= ROLES or "" in labels or
                ("UNKNOWN" in roles and len(roles) > 1) or
                (company_number is not None and not re.fullmatch("[A-Z0-9]{8}", company_number))):
            raise WorkspaceError("BAD_PARTY: check aliases, roles and optional company number.")
        with self._db() as db:
            version(db, create=True)
            old = db.execute("""SELECT p.id,p.name,p.version,p.company_number FROM parties p JOIN party_aliases a
                              ON a.party_id=p.id WHERE a.alias_key=?""", (key(name),)).fetchone()
            if old:
                if old[3] and company_number and old[3] != company_number:
                    raise WorkspaceError("IDENTITY_CONFLICT: verify the original company number.")
                company_number = company_number or old[3]
                if key(old[1]) != key(name):
                    raise WorkspaceError("ALIAS_CONFLICT: use the original party name.")
                pid, rev = old[0], old[2]+1
                db.execute("DELETE FROM party_aliases WHERE party_id=?", (pid,))
                db.execute("DELETE FROM party_roles WHERE party_id=?", (pid,))
                db.execute("UPDATE approved_patterns SET active=0 WHERE party_id=?", (pid,))
            else:
                pid, rev = secrets.token_hex(16), 1
            db.execute("""INSERT INTO parties VALUES(?,?,?,?,'MANUAL',1,?)
                ON CONFLICT(id) DO UPDATE SET company_number=excluded.company_number,
                version=excluded.version,note=excluded.note""",
                (pid,name,company_number,rev,_name(note) if note else ""))
            db.executemany("INSERT INTO party_aliases VALUES(?,?,?)",
                           [(k,v,pid) for k,v in labels.items()])
            db.executemany("INSERT INTO party_roles VALUES(?,?)", [(pid,r) for r in roles])
            return pid

    def party(self, alias):
        with self._db() as db:
            version(db)
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='parties'").fetchone():
                return None
            row = db.execute("""SELECT p.id,p.name,p.company_number,p.version FROM parties p
                JOIN party_aliases a ON a.party_id=p.id WHERE a.alias_key=?""", (key(alias),)).fetchone()
            if row:
                roles = tuple(r[0] for r in db.execute(
                    "SELECT role FROM party_roles WHERE party_id=? ORDER BY role", (row[0],)))
                return Party(row[0],row[1],roles,row[2],row[3])

