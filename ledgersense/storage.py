"""Versioned, local SQLite files. Never create a missing file on open."""
import os
import sqlite3
import stat
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path

VERSION = 1


class WorkspaceError(Exception):
    """Safe for display, without database, path or credential details."""


CATALOG = (
    """CREATE TABLE accountant(
        id INTEGER PRIMARY KEY CHECK(id=1), salt BLOB NOT NULL,
        digest BLOB NOT NULL, scheme TEXT NOT NULL, session TEXT) STRICT""",
    """CREATE TABLE companies(
        id TEXT PRIMARY KEY, name TEXT NOT NULL, currency TEXT NOT NULL CHECK(currency='GBP'),
        fiscal_start TEXT NOT NULL, basis TEXT NOT NULL CHECK(basis='cash'),
        db_path TEXT NOT NULL UNIQUE, schema_version INTEGER NOT NULL) STRICT""",
)

COMPANY = (
    """CREATE TABLE identity(
        id TEXT PRIMARY KEY, currency TEXT NOT NULL CHECK(currency='GBP')) STRICT""",
    # Only a confirmed, postable bank/cash head may be registered here by the chart service.
    "CREATE TABLE bank_heads(head_id TEXT PRIMARY KEY) STRICT",
    """CREATE TABLE bank_accounts(
        id TEXT PRIMARY KEY, alias TEXT NOT NULL, alias_key TEXT NOT NULL UNIQUE,
        currency TEXT NOT NULL CHECK(currency='GBP'), active INTEGER NOT NULL CHECK(active IN (0,1)),
        linked_head TEXT UNIQUE REFERENCES bank_heads(head_id)) STRICT""",
)


def safe_path(path: Path):
    # Reject redirects even if their destination is another directory under the root.
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or
                (stat.S_ISREG(info.st_mode) and info.st_nlink != 1)):
            raise WorkspaceError("UNSAFE_PATH: restore the original local workspace.")


@contextmanager
def _file(path, create):
    safe_path(path)
    if not create:
        if not path.is_file():
            raise WorkspaceError("MISSING_DB: restore the original workspace.")
        yield path
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    safe_path(path)
    # Only publish a fully committed database. Never overwrite another setup.
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        temp = Path(staging) / "new.sqlite3"
        temp.touch(mode=0o600, exist_ok=False)
        yield temp
        if os.name == "nt":
            temp.rename(path)
        else:
            os.link(temp, path)


@contextmanager
def database(path: Path, *, initial=()):
    try:
        with _file(path, bool(initial)) as target, closing(
                sqlite3.connect(target.as_uri() + "?mode=rw", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                db.execute("BEGIN IMMEDIATE")
                if initial:
                    for statement in initial:
                        db.execute(statement)
                    db.execute(f"PRAGMA user_version={VERSION}")
                if db.execute("PRAGMA user_version").fetchone() != (VERSION,):
                    raise WorkspaceError("BAD_VERSION: use a compatible workspace.")
                yield db
    except sqlite3.IntegrityError:
        raise WorkspaceError("CONFLICT: check duplicate names or bank links.") from None
    except (sqlite3.Error, OSError):
        raise WorkspaceError("STORAGE_ERROR: check local storage and retry.") from None

