import secrets
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from ledgersense.local import run
from ledgersense.workspace import Workspace, WorkspaceError


class LocalTests(unittest.TestCase):
    def test_menu_setup_open_switch_logout_and_login(self):
        with tempfile.TemporaryDirectory() as folder:
            password = secrets.token_urlsafe(24)
            output = StringIO()
            answers = ["n", "Demo A", "2026-04-01", "1", "b", "Main",
                       "s", "n", "Demo B", "2026-01-01", "2", "b", "Main", "l", "q"]
            with patch("ledgersense.local.secret", return_value=password), redirect_stdout(output):
                with patch("builtins.input", side_effect=answers):
                    run(Workspace(folder))
                with patch("builtins.input", side_effect=["1", "q"]):
                    run(Workspace(folder))
            text = output.getvalue()
            for word in ["Demo A", "Demo B", "Main", "Signed out"]:
                self.assertIn(word, text)
            self.assertNotIn(password, text)

    def test_bank_head_binding(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Workspace(folder)
            app.setup(secrets.token_urlsafe(24))
            a, b = [app.create_company(n, "GBP", "2026-01-01") for n in ("A", "B")]
            path = Path(folder) / "companies" / a.id / "company.sqlite3"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("INSERT INTO bank_heads VALUES('approved-id')")
            ctx = app.open_company(a.id)
            bank = app.create_bank(ctx, "Main")
            self.assertIsNone(bank.linked_head)
            app.link_bank(ctx, bank.id, "approved-id")
            self.assertEqual(app.bank(ctx, bank.id).linked_head, "approved-id")
            with self.assertRaises(WorkspaceError):
                app.create_bank(ctx, "Savings", "approved-id")
            other = app.open_company(b.id)
            with self.assertRaises(WorkspaceError):
                app.create_bank(other, "Main", "approved-id")

