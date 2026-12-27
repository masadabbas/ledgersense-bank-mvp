import io
import secrets
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import date
from unittest.mock import patch
from uuid import uuid4

from ledgersense.chart import Chart
from ledgersense.journal import Journal, Line
from ledgersense.workspace import Workspace, WorkspaceError

DAY = date(2027, 1, 1)
NEXT = date(2027, 2, 1)


def uid():
    return str(uuid4())


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Workspace(tmp.name)
        self.app.setup(secrets.token_urlsafe(24))
        self.ctx = self.app.open_company(self.app.create_company("Demo", "GBP", str(DAY)).id)
        self.chart = Chart(self.app, self.ctx)
        preview = self.chart.preview(b"code,name\n001,Main Bank Account\n002,Opening Equity\n"
                                     b"003,Group\n004,Unclear\n005,Rent Expense\n")
        self.chart.confirm(preview, {"001":"BANK", "002":"EQUITY", "003":"HEADING",
                                     "004":"HOLD", "005":"EXPENSE"}, uid(), approved=True)
        self.bank, self.equity, self.group, self.unknown, self.rent = self.chart.heads()
        self.j = Journal(self.app, self.ctx)
        self.lines = (Line(self.bank.id, 10000, 0), Line(self.equity.id, 0, 10000))

    def draft(self, **kwargs):
        return self.j.prepare("OPENING", DAY, "Demo opening", self.lines, **kwargs)

    def save(self, draft, request=None):
        return self.j.approve(draft, request or uid(), approved=True)

    def test_once_and_conflicts(self):
        p, request = self.draft(), uid()
        key = self.save(p, request)
        self.assertEqual(key, self.save(p, request))
        self.assertEqual(key, p.event)
        with self.assertRaises(WorkspaceError):
            self.save(self.draft(), request)
        with self.assertRaises(WorkspaceError):
            self.save(self.draft(event=key))
        self.assertEqual(len(self.j.history()), 1)
        with self.assertRaises(WorkspaceError):
            self.chart.edit(self.equity.id, "Changed", "ASSET", 1)

    def test_bad_money_or_head(self):
        for bad in [Line(self.bank.id, 9999, 0), Line(self.bank.id, 10001, 1),
                    Line(self.bank.id, 10000.0, 0), Line(self.bank.id, 0, -10000),
                    Line(self.bank.id, 0, 0), Line(self.group.id, 10000, 0),
                    Line(self.unknown.id, 10000, 0), Line("001", 10000, 0),
                    Line(self.bank.id, 2**63, 0)]:
            with self.subTest(bad=bad), self.assertRaises(WorkspaceError):
                self.j.prepare("OPENING", DAY, "Demo", (bad, self.lines[1]))
        self.assertFalse(self.j.history())

    def test_explicit_and_stale(self):
        p = self.draft()
        with self.assertRaises(WorkspaceError):
            self.save(None)
        with self.assertRaises(WorkspaceError):
            self.j.approve(p, uid())
        with self.assertRaises(WorkspaceError):
            self.save(replace(p, reason="Changed"))
        with self.assertRaises(WorkspaceError):
            self.j.prepare("ADJUSTMENT", DAY, " ", self.lines)
        self.chart.archive(self.rent.id, 1)
        with self.assertRaises(WorkspaceError):
            self.save(p)
        self.assertFalse(self.j.history())

    def test_period_and_reversal(self):
        key = self.save(self.draft())
        old = self.draft()
        self.save(self.j.prepare("LOCK", DAY, "January opening checked"))
        with self.assertRaises(WorkspaceError):
            self.save(old)
        with self.assertRaises(WorkspaceError):
            self.draft()
        with self.assertRaises(WorkspaceError):
            self.j.prepare("REVERSAL", DAY, "Error", original=key)
        inverse = self.save(self.j.prepare("REVERSAL", NEXT, "Correction", original=key))
        for target in [key, inverse]:
            with self.assertRaises(WorkspaceError):
                self.j.prepare("REVERSAL", NEXT, "Again", original=target)
        first, lock, last = self.j.history()
        self.assertEqual(last.original, first.event)
        self.assertEqual([(l.debit,l.credit) for l in last.lines], [(0,10000),(10000,0)])
        self.assertEqual(first.lines[0].debit, 10000)

    def test_rollback_and_split(self):
        self.save(self.draft())
        lines = (Line(self.rent.id, 50, 0), Line(self.rent.id, 51, 0), Line(self.bank.id, 0, 101))
        p = self.j.prepare("ADJUSTMENT", NEXT, "Split test", lines)
        with self.app._bound(self.ctx) as db:
            db.execute("""CREATE TRIGGER fail_second BEFORE INSERT ON journal_lines WHEN NEW.position=2
                          BEGIN SELECT RAISE(ABORT,'test'); END""")
        request = uid()
        with self.assertRaises(WorkspaceError):
            self.save(p, request)
        self.assertEqual(len(self.j.history()), 1)
        with self.app._bound(self.ctx) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM journal_lines").fetchone()[0], 2)
            db.execute("DROP TRIGGER fail_second")
        self.save(p, request)
        self.assertEqual(len(self.j.history()[-1].lines), 3)

    def test_company_isolation(self):
        p = self.draft()
        other = self.app.open_company(self.app.create_company("Second", "GBP", str(DAY)).id)
        with self.assertRaises(WorkspaceError):
            self.save(p)
        second = Journal(self.app, other)
        with self.assertRaises(WorkspaceError):
            second.approve(p, uid(), approved=True)
        self.assertFalse(second.history())

    def test_menu(self):
        from ledgersense.journal_menu import menu
        answers = ["o", str(DAY), "Sample", "001", "100", "", "002", "", "100", "", "POST", "h", "q"]
        with patch("builtins.input", side_effect=answers), redirect_stdout(io.StringIO()) as out:
            menu(self.app, self.ctx)
        self.assertIn("100.00", out.getvalue())
        self.assertEqual(len(self.j.history()), 1)

    def test_issued_snapshot_tampering(self):
        self.save(self.j.prepare("LOCK", DAY, "Checked"))
        p = self.j.prepare("ADJUSTMENT", NEXT, "Checked", self.lines)
        vars(p)["day"] = DAY
        vars(p.lines[0])["head"] = self.group.id
        with self.assertRaises(WorkspaceError):
            self.save(p)
        self.assertEqual(len(self.j.history()), 1)

    def test_no_lock_without_chart(self):
        ctx = self.app.open_company(self.app.create_company("Empty", "GBP", str(DAY)).id)
        journal = Journal(self.app, ctx)
        with self.assertRaises(WorkspaceError):
            journal.prepare("LOCK", DAY, "First lock")

    def test_database_seals_history(self):
        key = self.save(self.draft())
        for sql in ["UPDATE journal_lines SET debit=123 WHERE position=1",
                    "DELETE FROM journal_events", "UPDATE journal_events SET reason='changed'",
                    "INSERT INTO journal_lines SELECT event,3,head,code,name,kind,debit,credit FROM journal_lines WHERE position=1"]:
            with self.assertRaises(WorkspaceError), self.app._bound(self.ctx) as db:
                db.execute(sql)
        self.assertEqual(self.j.history()[0].event, key)
        self.assertEqual(len(self.j.history()[0].lines), 2)
