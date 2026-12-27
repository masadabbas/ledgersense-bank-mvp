import io
import secrets
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from ledgersense.imports import prepare, commit, history
from ledgersense.statement_menu import menu
from ledgersense.workspace import Workspace, WorkspaceError

JAN = date(2027, 1, 1)
FEB = date(2027, 2, 1)


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Workspace(tmp.name)
        self.app.setup(secrets.token_urlsafe(24))
        self.ctx = self.app.open_company(self.app.create_company("Demo", "GBP", str(JAN)).id)
        self.bank = self.app.create_bank(self.ctx, "Main")
        self.path = Path(tmp.name) / "a.csv"
        self.write("001", "002")

    def write(self, *refs, day=JAN):
        self.path.write_bytes(("date,description,money_out,money_in,reference,running_balance\n" +
                               "".join(f"{day},Demo,12.50,,{ref},\n" for ref in refs)).encode())

    def plan(self, start=JAN, end=date(2027, 1, 31)):
        return prepare(self.app, self.ctx, self.bank.id, self.path, start, end)

    def save(self, plan, opening=10000, closing=7500, links=None):
        return commit(self.app, self.ctx, plan, opening, closing, links or {}, confirmed=True)

    def count(self):
        with self.app._bound(self.ctx) as db:
            return db.execute("SELECT count(*) FROM bank_rows").fetchone()[0]

    def test_renamed_retry_and_reviewed_partial_copy(self):
        p = self.plan()
        first = self.save(p)
        self.assertEqual(first, self.save(p))
        self.path = self.path.rename(self.path.with_name("copy.csv"))
        self.assertEqual(first, self.save(self.plan()))
        self.write("002")
        overlap = self.plan()
        with self.assertRaises(WorkspaceError):
            self.save(overlap, 8750, 7500)
        self.assertEqual(self.count(), 2)
        self.save(overlap, 8750, 7500, {2: (first, 3)})
        self.assertEqual(self.count(), 2)
        with self.app._bound(self.ctx) as db:
            self.assertEqual(db.execute("SELECT reference,signed FROM bank_rows ORDER BY line").fetchall(),
                             [("001", -1250), ("002", -1250)])

    def test_invalid_and_changed_source(self):
        p = self.plan()
        with self.assertRaises(WorkspaceError):
            self.save(p, closing=7501)
        with self.assertRaises(WorkspaceError):
            commit(self.app, self.ctx, p, 10000, 7500, {}, confirmed=False)
        self.write("003", "004")
        with self.assertRaises(WorkspaceError):
            self.save(p)
        self.assertFalse(history(self.app, self.ctx, self.bank.id))

    def test_overdraft_gap_and_scope(self):
        self.save(self.plan(), 0, -2500)
        self.write("003", day=FEB)
        p = self.plan(FEB, FEB)
        self.assertEqual(p.previous, -2500)
        with self.assertRaises(WorkspaceError):
            self.save(p, -2499, -3749)
        self.assertTrue(self.plan(date(2027, 1, 30), FEB).overlap)
        other = self.app.create_bank(self.ctx, "Other")
        self.assertIsNone(prepare(self.app, self.ctx, other.id, self.path, FEB, FEB).previous)
        self.write("004", day=date(2027, 3, 1))
        self.assertTrue(self.plan(date(2027, 3, 1), date(2027, 3, 1)).gap)
        self.app.open_company(self.app.create_company("Other", "GBP", str(JAN)).id)
        with self.assertRaises(WorkspaceError):
            self.save(self.plan())

    def test_rollback_and_stale_history(self):
        p = self.plan()
        self.save(p)
        with self.app._bound(self.ctx) as db:
            db.execute("""CREATE TRIGGER fail_second BEFORE INSERT ON bank_rows WHEN NEW.line=3
                          BEGIN SELECT RAISE(ABORT,'test'); END""")
        self.write("003", "004", day=FEB)
        later = self.plan(FEB, FEB)
        with self.assertRaises(WorkspaceError):
            self.save(later, 7500, 5000)
        self.assertEqual(self.count(), 2)
        self.assertEqual(len(history(self.app, self.ctx, self.bank.id)), 1)
        self.write("003", day=FEB)
        self.save(self.plan(FEB, FEB), 7500, 6250)
        self.write("003", "004", day=FEB)
        with self.assertRaisesRegex(WorkspaceError, "STALE"):
            self.save(later, 7500, 5000)

    def test_console_accept_and_history(self):
        answers = ["i", "1", str(self.path), str(JAN), str(JAN), "100", "75", "IMPORT", "h", "1", "q"]
        with patch("builtins.input", side_effect=answers), redirect_stdout(io.StringIO()) as output:
            menu(self.app, self.ctx)
        self.assertEqual(self.count(), 2)
        self.assertIn("75.00", output.getvalue())

    def test_preview_cannot_be_redirected(self):
        plan = self.plan()
        other = self.app.create_bank(self.ctx, "Savings")
        with self.assertRaises(WorkspaceError):
            self.save(replace(plan, bank=other))
        self.assertFalse(history(self.app, self.ctx, other.id))

    def test_ref_conflict_is_held(self):
        key = self.save(self.plan())
        self.write("003")
        with self.assertRaises(WorkspaceError):
            self.save(self.plan(), 8750, 7500, {2: (key, 3)})

    def test_extension_and_next_opening(self):
        key = self.save(self.plan())
        self.write("002")
        with self.path.open("ab") as f:
            f.write(b"2027-02-01,Demo,12.50,,003,\n")
        self.save(self.plan(JAN, FEB), 8750, 6250, {2: (key, 3)})
        self.assertEqual(self.count(), 3)
        tomorrow = date(2027, 2, 2)
        self.write("004", day=tomorrow)
        self.assertEqual(self.plan(tomorrow, tomorrow).previous, 6250)

    def test_csv_excel_same_rows(self):
        fixtures = Path(__file__).resolve().parents[1] / "fixtures"
        self.path = fixtures / "main-statement-example.csv"
        key = self.save(self.plan(), 100000, 189000)
        self.path = self.path.with_suffix(".xlsx")
        self.save(self.plan(), 100000, 189000, {n: (key, n) for n in range(2,8)})
        self.assertEqual(self.count(), 6)

    def test_backfill_uses_original_opening_after_partial_extension(self):
        key = self.save(self.plan())
        self.write("002")
        with self.path.open("ab") as f:
            f.write(b"2027-02-01,Demo,12.50,,003,\n")
        self.save(self.plan(JAN, FEB), 8750, 6250, {2: (key, 3)})
        dec = date(2026, 12, 31)
        self.write("000", day=dec)
        p = self.plan(dec, dec)
        with self.assertRaises(WorkspaceError):
            self.save(p, 11251, 10001)
        self.save(p, 11250, 10000)
        self.assertEqual(self.count(), 4)
