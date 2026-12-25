import csv
import io
import secrets
import tempfile
import unittest
import zipfile
from pathlib import Path
from uuid import uuid4

from ledgersense.chart import Chart, WorkspaceError
from ledgersense.chart_input import read_chart
from ledgersense.workspace import Workspace

FIX = Path(__file__).resolve().parents[1] / "fixtures"


def upload(rows):
    return ("code,name\n" + rows).encode()


def workbook(value="0010", formula=""):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml", f"""<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>
        <row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>
        <row r="2"><c r="B2"/></row>
        <row r="3"><c r="A3" t="inlineStr"><is><t>{value}</t></is></c>
        <c r="B3" t="s">{formula}<v>2</v></c></row></sheetData></worksheet>""")
        z.writestr("xl/sharedStrings.xml", '<sst><si><t>CODE</t></si><si><t>DESCRIPTIONS</t></si><si><t>Rent</t></si></sst>')
    return data.getvalue()


class InputTests(unittest.TestCase):
    def test_validation(self):
        for raw in [upload(""), upload(",Rent"), upload("0010, "), upload("A,Rent\na,Test"),
                    upload("1,One,Two"), b"name,code\nTest,1", upload('1,"bad'),
                    b"code,name\n1,\xff", upload("1,Test\n ,Two")]:
            with self.subTest(raw=raw), self.assertRaises(WorkspaceError):
                read_chart(raw)
        self.assertEqual(read_chart(upload('0010,"Rent, UK"')), (("0010", "Rent, UK"),))

    def test_workbook(self):
        self.assertEqual(read_chart(workbook()), (("0010", "Rent"),))
        for raw in (workbook(formula="<f>1</f>"), workbook(""), b"PKbroken"):
            with self.assertRaises(WorkspaceError):
                read_chart(raw)


class ChartTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Workspace(tmp.name)
        self.app.setup(secrets.token_urlsafe(24))
        self.a, self.b = [self.app.create_company(n, "GBP", "2026-04-01") for n in ("A","B")]
        self.ctx = self.app.open_company(self.a.id)
        self.c = Chart(self.app, self.ctx)

    def save(self, preview, changes=None):
        return self.c.confirm(preview, changes or {}, str(uuid4()), approved=True)

    def test_fixture_types_and_bank_link(self):
        preview = self.c.preview((FIX / "chart-example.csv").read_bytes())
        with (FIX / "chart-expected-types.csv").open() as f:
            expected = {r["code"]:r["expected_type"] for r in csv.DictReader(f)}
        self.assertEqual({r.code:r.kind for r in preview.rows}, expected)
        self.assertEqual(self.c.heads(), [])
        self.assertEqual(self.save(preview), 1)
        heads = {h.code:h for h in self.c.heads()}
        self.app.create_bank(self.ctx, "Main", heads["1000"].id)
        with self.assertRaises(WorkspaceError):
            self.app.create_bank(self.ctx, "Other", heads["1500"].id)
        with self.assertRaises(WorkspaceError):
            self.c.archive(heads["1000"].id, 1)

    def test_flags_correction_and_history(self):
        p = self.c.preview(upload("0010,Custom\n2000,Custom\nX,Total expenses\nY,Director loan"))
        self.assertTrue(all(row.flags for row in p.rows))
        self.assertEqual(p.rows[0].kind, "UNKNOWN")
        self.save(p, {"0010":"EXPENSE"})
        heads = {h.code:h for h in self.c.heads()}
        self.assertTrue(heads["0010"].postable)
        self.assertFalse(heads["2000"].postable)
        self.assertFalse(heads["X"].postable)
        h = heads["0010"]
        self.c.edit(h.id, "Office costs", "EXPENSE", 1)
        self.assertEqual(self.c.history(h.id)[0].name, "Custom")
        self.c.archive(h.id, 2)
        self.assertFalse(self.c.history(h.id)[-1].active)
        with self.assertRaises(WorkspaceError):
            self.c.add("0010", "New")

    def test_stale_and_retry(self):
        p = self.c.add("0010", "Rent")
        request = str(uuid4())
        with self.assertRaises(WorkspaceError):
            self.c.confirm(p, {}, request, approved=False)
        self.c.confirm(p, {}, request, approved=True)
        self.assertEqual(self.c.confirm(p, {}, request, approved=True), 1)
        with self.assertRaises(WorkspaceError):
            self.c.confirm(p, {"0010":"ASSET"}, request, approved=True)
        with self.assertRaises(WorkspaceError):
            self.save(p)
        with self.assertRaises(WorkspaceError):
            self.c.edit(self.c.heads()[0].id, "Test", "EXPENSE", 0)

    def test_company_scope_and_party_roles(self):
        self.save(self.c.add("0010", "Rent"))
        self.c.confirm_party("Demo Ltd", ["CUSTOMER"], ["Demo"], "01234567")
        pending = self.c.add("A", "Salary")
        other = Chart(self.app, self.app.open_company(self.b.id))
        with self.assertRaises(WorkspaceError):
            self.c.heads()
        with self.assertRaises(WorkspaceError):
            other.confirm(pending, {}, str(uuid4()), approved=True)
        other.confirm(other.add("0010","Sales"), {}, str(uuid4()), approved=True)
        other.confirm_party("Demo Ltd", ["SUPPLIER"], ["Demo"], "01234567")
        self.assertEqual(other.party("Demo").roles, ("SUPPLIER",))
        self.assertEqual(other.heads()[0].kind, "INCOME")
        first = Chart(self.app, self.app.open_company(self.a.id))
        self.assertEqual(first.party("demo").roles, ("CUSTOMER",))
        self.assertEqual(first.heads()[0].kind, "EXPENSE")

    def test_atomic_failure_and_used_head(self):
        p = self.c.preview(upload("1,Rent\n2,Sales"))
        with self.assertRaises(WorkspaceError):
            self.save(p, {"2":"BAD"})
        self.assertEqual(self.c.heads(), [])
        self.save(p)
        head = self.c.heads()[0]
        with self.app._bound(self.ctx) as db:
            db.execute("INSERT INTO head_usage VALUES(?,?)", (head.id,"synthetic-post"))
        with self.assertRaises(WorkspaceError):
            self.c.edit(head.id, "Changed", "INCOME", 1)
        self.c.archive(head.id, 1)
        self.assertEqual(self.c.history(head.id)[0].kind, "EXPENSE")


    def test_alias_conflicts_and_pattern_consent(self):
        pid = self.c.confirm_party("Demo", ["SUPPLIER","CUSTOMER"], ["One"])
        with self.assertRaises(WorkspaceError):
            self.c.confirm_party("Other", ["BANK"], ["One"])
        self.assertIsNone(self.c.party("Other"))
        self.save(self.c.add("X", "Rent"))
        head = self.c.heads()[0]
        with self.assertRaises(WorkspaceError):
            with self.app._bound(self.ctx) as db:
                db.execute("INSERT INTO approved_patterns VALUES('p',?,1,'OUT','demo rent',?,'EXPENSE',1,'D',0,1)",
                           (pid,head.id))
        self.c.confirm_party("Demo", ["BANK"], ["Two"])
        self.assertIsNone(self.c.party("One"))
        self.assertEqual(self.c.party("Two").version, 2)

    def test_console_flow(self):
        from unittest.mock import patch
        from ledgersense.chart_menu import menu
        bank = self.app.create_bank(self.ctx, "Demo")
        answers = ["i", str(FIX/"chart-example.csv"), "", "YES", "l","1","1000","YES",
                   "a","0010","Uncertain","0010","EXPENSE","","YES","q"]
        with patch("builtins.input",side_effect=answers), patch("builtins.print"):
            menu(self.app, self.ctx)
        self.assertEqual(len(self.c.heads()),13)
        self.assertEqual(self.c.heads()[0].kind,"EXPENSE")
        self.assertIsNotNone(self.app.bank(self.ctx,bank.id).linked_head)

    def test_conservative_name_rules(self):
        p = self.c.preview(upload("1,Motor vehicles brought forward\n2,Depreciation charge\n3,Bank loan interest\n4,Director loan account\n5,Staff costs\n6,Interest payable"))
        self.assertEqual([r.kind for r in p.rows],["ASSET","EXPENSE","UNKNOWN","UNKNOWN","EXPENSE","UNKNOWN"])

    def test_public_identity_cannot_be_replaced_by_name(self):
        self.c.confirm_party("Demo Ltd", ["CUSTOMER"], ["Demo"], "01234567")
        with self.assertRaises(WorkspaceError):
            self.c.confirm_party("Demo Ltd", ["DIRECTOR"], ["Other"], "99999999")
        self.assertEqual(self.c.party("Demo").company_number,"01234567")
        self.assertIsNone(self.c.party("Other"))


class WorkbookIntegrityTests(unittest.TestCase):
    def test_invalid_xml_and_cross_row_cells(self):
        for old,new in [(b'B3', b'B4'), (b'<worksheet', b'<?xml version="1.0" encoding="bad-encoding"?><worksheet'),
                        (b'<t>0010</t>', b'<t>0010</t><rPh><t>1</t></rPh>')]:
            out = io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(workbook())) as src, zipfile.ZipFile(out, "w") as dest:
                for name in src.namelist():
                    dest.writestr(name,src.read(name).replace(old,new))
            with self.subTest(old=old), self.assertRaises(WorkspaceError):
                read_chart(out.getvalue())
