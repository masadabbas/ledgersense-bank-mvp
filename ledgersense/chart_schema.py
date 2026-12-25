"""Additive company-local chart schema. No changes to the catalog or v2."""
from .storage import WorkspaceError

DDL = (
    "CREATE TABLE chart_state(schema_version INTEGER NOT NULL, revision INTEGER NOT NULL) STRICT",
    "INSERT INTO chart_state VALUES(1,0)",
    """CREATE TABLE heads(
       id TEXT PRIMARY KEY, code TEXT NOT NULL, code_key TEXT NOT NULL UNIQUE,
       name TEXT NOT NULL, inferred TEXT NOT NULL, kind TEXT NOT NULL,
       bank INTEGER NOT NULL, status TEXT NOT NULL, active INTEGER NOT NULL,
       revision INTEGER NOT NULL) STRICT""",
    """CREATE TABLE head_history(
       id TEXT NOT NULL REFERENCES heads(id), code TEXT NOT NULL, name TEXT NOT NULL,
       inferred TEXT NOT NULL, kind TEXT NOT NULL, bank INTEGER NOT NULL,
       status TEXT NOT NULL, active INTEGER NOT NULL, revision INTEGER NOT NULL,
       PRIMARY KEY(id,revision)) STRICT""",
    """CREATE TABLE head_usage(head_id TEXT REFERENCES heads(id), posting_id TEXT,
       PRIMARY KEY(head_id,posting_id)) STRICT""",
    """CREATE TABLE chart_requests(id TEXT PRIMARY KEY, digest TEXT NOT NULL,
       revision INTEGER NOT NULL) STRICT""",
    """CREATE TABLE parties(id TEXT PRIMARY KEY, name TEXT NOT NULL,
       company_number TEXT, version INTEGER NOT NULL, source TEXT NOT NULL,
       confirmed INTEGER NOT NULL, note TEXT NOT NULL) STRICT""",
    """CREATE TABLE party_aliases(alias_key TEXT PRIMARY KEY, alias TEXT NOT NULL,
       party_id TEXT NOT NULL REFERENCES parties(id)) STRICT""",
    """CREATE TABLE party_roles(party_id TEXT REFERENCES parties(id), role TEXT,
       PRIMARY KEY(party_id,role)) STRICT""",
    """CREATE TABLE approved_patterns(
       id TEXT PRIMARY KEY, party_id TEXT NOT NULL REFERENCES parties(id),
       party_version INTEGER NOT NULL, direction TEXT NOT NULL CHECK(direction IN ('IN','OUT')),
       pattern TEXT NOT NULL CHECK(length(trim(pattern))>0),
       head_id TEXT NOT NULL REFERENCES heads(id), head_type TEXT NOT NULL,
       chart_version INTEGER NOT NULL, decision_id TEXT NOT NULL UNIQUE,
       opted_in INTEGER NOT NULL CHECK(opted_in=1), active INTEGER NOT NULL CHECK(active IN (0,1))) STRICT""",
)


def version(db, create=False):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='chart_state'").fetchone():
        if not create:
            return 0
        for sql in DDL:
            db.execute(sql)
    state = db.execute("SELECT schema_version,revision FROM chart_state").fetchall()
    if len(state) != 1 or state[0][0] != 1:
        raise WorkspaceError("BAD_VERSION: check the chart schema.")
    return state[0][1]

