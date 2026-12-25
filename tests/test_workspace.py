import secrets
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from ledgersense.workspace import Workspace, WorkspaceError


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "local"
        self.app = Workspace(self.root)
        self.password = secrets.token_urlsafe(24)
        self.app.setup(self.password)

    def company(self, name="Fictional A"):
        return self.app.create_company(name, "GBP", "2026-04-01")

    def test_setup_login_and_logout(self):
        with self.assertRaises(WorkspaceError):
            self.app.setup(self.password)
        self.app.logout()
        with self.assertRaises(WorkspaceError):
            self.company()
        with self.assertRaises(WorkspaceError):
            self.app.login("wrong")
        self.app.login(self.password)
        company = self.company()
        self.app.logout()
        with self.assertRaises(WorkspaceError):
            self.app.open_company(company.id)
        for file in self.root.rglob("*"):
            if file.is_file():
                self.assertNotIn(self.password.encode(), file.read_bytes())

    def test_restart_and_stale_session(self):
        a = self.company()
        ctx = self.app.open_company(a.id)
        bank = self.app.create_bank(ctx, "Main")
        other = Workspace(self.root)
        self.assertTrue(other.configured())
        other.login(self.password)
        self.assertEqual(other.companies(), [a])
        with self.assertRaises(WorkspaceError):
            self.app.banks(ctx)
        current = other.open_company(a.id)
        self.assertEqual(other.bank(current, bank.id), bank)
        other.logout()
        other.login(self.password)
        with self.assertRaises(WorkspaceError):
            other.banks(current)

    def test_isolation_and_switch_back(self):
        a, b = self.company(), self.company("Fictional B")
        first = self.app.open_company(a.id)
        main = self.app.create_bank(first, "Main")
        self.app.create_bank(first, "Savings")
        second = self.app.open_company(b.id)
        self.assertEqual(self.app.banks(second), [])
        other = self.app.create_bank(second, "Main")
        self.assertNotEqual(main.id, other.id)
        with self.assertRaises(WorkspaceError):
            self.app.bank(second, main.id)
        with self.assertRaises(WorkspaceError):
            self.app.create_bank(first, "Stale")
        again = self.app.open_company(a.id)
        with self.assertRaises(WorkspaceError):
            self.app.banks(first)
        self.assertEqual(len(self.app.banks(again)), 2)
        self.assertEqual(len(list(self.root.glob("companies/*/company.sqlite3"))), 2)

    def test_invalid_input(self):
        for args in [("", "GBP", "2026-01-01"), ("Demo", "PKR", "2026-01-01"),
                     ("Demo", "GBP", "2026-02-29")]:
            with self.assertRaises(WorkspaceError):
                self.app.create_company(*args)
        with self.assertRaises(WorkspaceError):
            self.app.open_company("../bad")
        ctx = self.app.open_company(self.company().id)
        self.app.create_bank(ctx, "Main")
        for label in ["", " main ", "A\nB"]:
            with self.assertRaises(WorkspaceError):
                self.app.create_bank(ctx, label)
        with self.assertRaises(WorkspaceError):
            self.app.create_bank(ctx, "Funds", linked_head="unconfirmed")

    def test_wrong_path_and_db_identity(self):
        a, b = self.company(), self.company("Fictional B")
        ctx = self.app.open_company(a.id)
        with closing(sqlite3.connect(self.root / "catalog.sqlite3")) as db, db:
            db.execute("UPDATE companies SET db_path='../other' WHERE id=?", (a.id,))
        with self.assertRaises(WorkspaceError):
            self.app.banks(ctx)
        path = lambda c: self.root / "companies" / c.id / "company.sqlite3"
        shutil.copyfile(path(a), path(b))
        with self.assertRaises(WorkspaceError):
            self.app.open_company(b.id)

    def test_missing_db_never_recreated(self):
        a = self.company()
        ctx = self.app.open_company(a.id)
        path = self.root / "companies" / a.id / "company.sqlite3"
        path.unlink()
        with self.assertRaises(WorkspaceError):
            self.app.banks(ctx)
        self.assertFalse(path.exists())

    def test_schema_version(self):
        a = self.company()
        with closing(sqlite3.connect(self.root / "companies" / a.id / "company.sqlite3")) as db:
            db.execute("PRAGMA user_version=42")
        with self.assertRaises(WorkspaceError):
            self.app.open_company(a.id)

    def test_weak_password(self):
        with self.assertRaises(WorkspaceError):
            Workspace(self.root / "other").setup("short")


    def test_setup_can_retry_after_storage_failure(self):
        from unittest.mock import patch
        app = Workspace(self.root.parent / "failed")
        with patch("ledgersense.storage.sqlite3.connect", side_effect=sqlite3.OperationalError):
            with self.assertRaises(WorkspaceError):
                app.setup(self.password)
        self.assertFalse(app.configured())
        app.setup(self.password)
        self.assertEqual(app.companies(), [])

    def test_close_invalidates_context_and_wrong_password(self):
        ctx = self.app.open_company(self.company().id)
        self.app.close_company()
        with self.assertRaises(WorkspaceError):
            self.app.banks(ctx)
        with self.assertRaisesRegex(WorkspaceError, "LOGIN_FAILED"):
            self.app.login(secrets.token_urlsafe(24))
        with self.assertRaises(WorkspaceError):
            self.app.companies()
