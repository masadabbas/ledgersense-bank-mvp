"""Single-account session and per-company services for the UK desktop app."""
import hashlib
import hmac
import re
import secrets
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from threading import RLock
from weakref import WeakValueDictionary

from .profile import load_profile
from .storage import CATALOG, COMPANY, VERSION, WorkspaceError, database, safe_path

SCHEME = "scrypt-131072-8-1-v1"


def _derive(password, salt):
    if not isinstance(password, str) or not 12 <= len(password) <= 256 or not password.strip():
        raise WorkspaceError("PASSWORD: use 12 to 256 characters.")
    return hashlib.scrypt(password.encode(), salt=salt, n=2**17, r=8, p=1,
                          maxmem=256 * 1024**2, dklen=32)


def _session_id(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def _name(text):
    if not isinstance(text, str) or not text.isprintable() or not 1 <= len(text.strip()) <= 120:
        raise WorkspaceError("BAD_NAME: enter 1 to 120 printable characters.")
    return text.strip()


@dataclass(frozen=True)
class Company:
    id: str
    name: str
    currency: str
    fiscal_start: str
    basis: str


@dataclass(frozen=True)
class Bank:
    id: str
    alias: str
    currency: str
    active: bool
    linked_head: str | None


@dataclass(frozen=True)
class Context:
    company: Company


class Workspace:
    def __init__(self, root):
        self._root = Path(root).absolute()
        if self._root.drive.startswith("\\\\") or ".." in self._root.parts:
            raise WorkspaceError("BAD_ROOT: select a local folder.")
        self._catalog = self._root / "catalog.sqlite3"
        self._lock = RLock()
        self._import_previews = WeakValueDictionary()
        self._session = self._active = None

    def configured(self):
        try:
            safe_path(self._catalog)
            return self._catalog.exists()
        except OSError:
            raise WorkspaceError("STORAGE_ERROR: check local storage.") from None

    def setup(self, password):
        with self._lock:
            if self.configured() or (self._root / "companies").exists():
                raise WorkspaceError("ALREADY_SETUP: sign in or restore the catalog.")
            salt = secrets.token_bytes(16)
            digest = _derive(password, salt)
            token = secrets.token_hex(32)
            with database(self._catalog, initial=CATALOG) as db:
                db.execute("INSERT INTO accountant VALUES(1,?,?,?,?)",
                           (salt, digest, SCHEME, _session_id(token)))
            self._session, self._active = token, None

    def login(self, password):
        with self._lock:
            self._session = self._active = None
            with database(self._catalog) as db:
                record = db.execute("SELECT salt,digest,scheme FROM accountant WHERE id=1").fetchone()
                if not record or record[2] != SCHEME:
                    raise WorkspaceError("BAD_CONFIG: restore a supported catalog.")
                if not hmac.compare_digest(_derive(password, record[0]), record[1]):
                    raise WorkspaceError("LOGIN_FAILED: check your password.")
                token = secrets.token_hex(32)
                db.execute("UPDATE accountant SET session=? WHERE id=1", (_session_id(token),))
            self._session = token

    def logout(self):
        with self._lock:
            token = self._session
            self._session = self._active = None
            if token:
                with database(self._catalog) as db:
                    db.execute("UPDATE accountant SET session=NULL WHERE session=?", (_session_id(token),))

    @contextmanager
    def _authenticated(self):
        with self._lock:
            if self._session:
                with database(self._catalog) as db:
                    if db.execute("SELECT 1 FROM accountant WHERE session=?", (_session_id(self._session),)).fetchone():
                        yield db
                        return
            self._session = self._active = None
            raise WorkspaceError("SIGNED_OUT: sign in again.")

    def companies(self):
        with self._authenticated() as db:
            return [Company(*row) for row in db.execute(
                "SELECT id,name,currency,fiscal_start,basis FROM companies ORDER BY name,id")]

    def create_company(self, name, currency, fiscal_start):
        with self._authenticated() as db:
            try:
                load_profile("uk-gbp").validate_currency(currency)
                if date.fromisoformat(fiscal_start).isoformat() != fiscal_start:
                    raise ValueError
            except (TypeError, ValueError):
                raise WorkspaceError("BAD_COMPANY: use GBP and a valid YYYY-MM-DD fiscal start.") from None
            company = Company(secrets.token_hex(16), _name(name), currency, fiscal_start, "cash")
            relative = f"companies/{company.id}/company.sqlite3"
            db.execute("INSERT INTO companies VALUES(?,?,?,?,?,?,?)",
                       (company.id, company.name, currency, fiscal_start, company.basis, relative, VERSION))
            with database(self._root / relative, initial=COMPANY) as local:
                local.execute("INSERT INTO identity VALUES(?,?)", (company.id, currency))
            return company

    @contextmanager
    def _open(self, catalog, company_id):
        if not isinstance(company_id, str) or not re.fullmatch("[0-9a-f]{32}", company_id):
            raise WorkspaceError("BAD_ID: select a listed company.")
        row = catalog.execute("SELECT id,name,currency,fiscal_start,basis,db_path,schema_version "
                              "FROM companies WHERE id=?", (company_id,)).fetchone()
        relative = f"companies/{company_id}/company.sqlite3"
        if not row or row[5:] != (relative, VERSION) or row[2] != "GBP":
            raise WorkspaceError("BAD_MAPPING: verify the selected company.")
        with database(self._root / relative) as db:
            if db.execute("SELECT id,currency FROM identity").fetchall() != [(company_id, "GBP")]:
                raise WorkspaceError("WRONG_COMPANY: restore the correct company file.")
            yield Company(*row[:5]), db

    def open_company(self, company_id):
        with self._authenticated() as catalog:
            self._active = None
            with self._open(catalog, company_id) as (company, _):
                self._active = Context(company)
                return self._active

    @contextmanager
    def _bound(self, context):
        with self._authenticated() as catalog:
            if context is None or context is not self._active:
                raise WorkspaceError("STALE_CONTEXT: reopen the selected company.")
            with self._open(catalog, context.company.id) as (company, db):
                if company != context.company:
                    raise WorkspaceError("COMPANY_CHANGED: reopen the selected company.")
                yield db

    def create_bank(self, context, label, linked_head=None):
        with self._bound(context) as db:
            alias = _name(label)
            if linked_head is not None and not db.execute(
                    "SELECT 1 FROM bank_heads WHERE head_id=?", (linked_head,)).fetchone():
                raise WorkspaceError("UNKNOWN_HEAD: confirm a bank head in this company first.")
            bank = Bank(secrets.token_hex(16), alias, "GBP", True, linked_head)
            db.execute("INSERT INTO bank_accounts VALUES(?,?,?,'GBP',1,?)",
                       (bank.id, alias, alias.casefold(), linked_head))
            return bank

    def banks(self, context):
        with self._bound(context) as db:
            return [Bank(key, name, currency, bool(active), head)
                    for key, name, currency, active, head in db.execute(
                        "SELECT id,alias,currency,active,linked_head FROM bank_accounts ORDER BY alias_key")]

    def bank(self, context, bank_id):
        for bank in self.banks(context):
            if bank.id == bank_id:
                return bank
        raise WorkspaceError("UNKNOWN_BANK: select a bank in the active company.")


    def close_company(self):
        with self._lock:
            self._active = None

    def link_bank(self, context, bank_id, linked_head):
        with self._bound(context) as db:
            result = db.execute(
                "UPDATE bank_accounts SET linked_head=? WHERE id=? AND active=1 "
                "AND linked_head IS NULL AND EXISTS(SELECT 1 FROM bank_heads WHERE head_id=?)",
                (linked_head, bank_id, linked_head))
            if result.rowcount != 1:
                raise WorkspaceError("INVALID_LINK: select an unlinked bank and confirmed local head.")

