from datetime import date, datetime
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from unittest.mock import patch
from zipfile import ZipFile
import secrets
import unittest

from openpyxl import Workbook

from ledgersense.statement import HEADER, StatementError, parse_csv
from ledgersense.excel import parse_xlsx
from ledgersense.reconcile import opening_hint, reconcile
from ledgersense.statement_menu import menu, save_template
from ledgersense.workspace import Workspace

FIX = Path(__file__).resolve().parents[1] / "fixtures"
MAIN = (FIX / "main-statement-example.csv").read_bytes()
XLSX = (FIX / "main-statement-example.xlsx").read_bytes()
START, END = date(2027,1,1), date(2027,1,31)


def book(row=None, extra=False, title="Transactions"):
    w = Workbook()
    w.active.title = title
    w.active.append(HEADER)
    w.active.append(row or [date(2027,1,1),"Demo",0.01,None,"0010",-0.01])
    if extra:
        w.create_sheet("Hidden").sheet_state = "hidden"
    out = BytesIO()
    w.save(out)
    return out.getvalue()


def mutate(raw, part, old, new):
    out = BytesIO()
    with ZipFile(BytesIO(raw)) as src, ZipFile(out,"w") as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == part:
                assert old in data
                data = data.replace(old,new,1)
            dst.writestr(name,data)
    return out.getvalue()


class ExcelTests(unittest.TestCase):
    def test_equivalence(self):
        for name in ["main-statement-example","savings-statement-example"]:
            csv = parse_csv((FIX/(name+".csv")).read_bytes(),START,END)
            excel = parse_xlsx((FIX/(name+".xlsx")).read_bytes(),START,END)
            self.assertEqual(csv.rows, excel.rows)
            self.assertNotEqual(csv.digest, excel.digest)
        self.assertEqual(reconcile(parse_xlsx(XLSX),100000,189000),189000)

    def test_native_dates_and_overdraft(self):
        batch = parse_xlsx(book())
        self.assertEqual(batch.rows[0].day,START)
        self.assertEqual(batch.rows[0].reference,"0010")
        self.assertEqual(opening_hint(batch),0)
        self.assertEqual(reconcile(batch,0,-1),-1)

    def test_invalid_cells(self):
        for col,value in [(0,datetime(2027,1,1,3)),(1,"=1+1"),(2,0.001),(3,2),(4,12),(5,"#N/A")]:
            row = [START,"Demo",1,None,"0010",-1]
            row[col] = value
            with self.subTest(col=col), self.assertRaises(StatementError) as err:
                parse_xlsx(book(row))
            self.assertEqual(err.exception.issues[0].line,2)

    def test_bad_container(self):
        for raw in [b"PK",book(extra=True),book(title="Sheet1"),
                    mutate(XLSX,"xl/worksheets/sheet1.xml",b'B2"',b'B3"'),
                    mutate(XLSX,"xl/worksheets/sheet1.xml",b'<row r="2"',b'<row hidden="1" r="2"'),
                    mutate(XLSX,"xl/_rels/workbook.xml.rels",b'<Relationship ',b'<Relationship TargetMode="External" ')]:
            with self.assertRaises(StatementError):
                parse_xlsx(raw)

    def test_raw_number_precision(self):
        for value in [b'1e-2', b'0.01000000000000000001']:
            raw = mutate(book(),"xl/worksheets/sheet1.xml", b'<v>0.01</v>', b'<v>'+value+b'</v>')
            with self.assertRaises(StatementError):
                parse_xlsx(raw)

    def test_template_and_menu(self):
        with TemporaryDirectory() as tmp:
            for sample in [True,False]:
                f = save_template(tmp,sample,excel=True)
                self.assertEqual(f.read_bytes(),(FIX/f.name).read_bytes())
            app = Workspace(Path(tmp)/"local")
            app.setup(secrets.token_urlsafe(24))
            ctx = app.open_company(app.create_company("Demo","GBP",START.isoformat()).id)
            app.create_bank(ctx,"Main")
            answers = ["v","1",str(FIX/"main-statement-example.xlsx"),str(START),str(END),"YES","1890","q"]
            out = StringIO()
            with patch("builtins.input",side_effect=answers),redirect_stdout(out):
                menu(app,ctx)
            self.assertIn("1000.00",out.getvalue())
            self.assertIn("RECONCILED",out.getvalue())


class BalanceTests(unittest.TestCase):
    def test_opening_and_closing(self):
        batch = parse_csv(MAIN)
        self.assertEqual(opening_hint(batch),100000)
        self.assertEqual(reconcile(batch,100000,189000),189000)
        for opening,closing in [(99999,189000),(100000,189001),(None,189000),(100000,None)]:
            with self.assertRaises(StatementError):
                reconcile(batch,opening,closing)

    def test_missing_row_or_bad_intermediate(self):
        for raw in [b"\n".join(MAIN.splitlines()[:2]+MAIN.splitlines()[3:]),
                    MAIN.replace(b"1300.00",b"1300.01")]:
            with self.assertRaises(StatementError) as err:
                reconcile(parse_csv(raw),100000,189000)
            self.assertEqual(err.exception.issues[0].line,3)

    def test_no_running_or_unverified_opening(self):
        batch = parse_csv((",".join(HEADER)+"\n2027-01-01,Demo,1,,,").encode())
        self.assertIsNone(opening_hint(batch))
        self.assertEqual(reconcile(batch,-200,-300),-300)
        with self.assertRaises(StatementError):
            reconcile(batch,-200,-301)



class IntegrityTests(unittest.TestCase):
    def test_excel_phantom_leap_day(self):
        raw = book([date(1900,2,28),"Demo",1,None,None,None])
        self.assertEqual(parse_xlsx(raw).rows[0].day,date(1900,2,28))
        with self.assertRaises(StatementError):
            parse_xlsx(mutate(raw,"xl/worksheets/sheet1.xml",b"<v>59</v>",b"<v>60</v>"))

    def test_ambiguous_cell_and_phonetic_codes(self):
        for old,new in [(b"<v>0.01</v>", b"<v>0.01</v><v>3</v>"),
                        (b"<t>0010</t>",b"<t>0010</t><rPh><t>123</t></rPh>")]:
            with self.subTest(new=new), self.assertRaises(StatementError):
                parse_xlsx(mutate(book(),"xl/worksheets/sheet1.xml",old,new))

    def test_excess_size_and_attachments(self):
        with patch("ledgersense.excel.EXPANDED_LIMIT", 100), self.assertRaises(StatementError):
            parse_xlsx(XLSX)
        buf = BytesIO(XLSX)
        with ZipFile(buf,"a") as z:
            z.writestr("xl/embeddings/object.bin",b"demo")
        with self.assertRaises(StatementError):
            parse_xlsx(buf.getvalue())

    def test_first_payment_is_outgoing(self):
        batch = parse_xlsx(book([START,"Rent",12.50,None,None,-20]))
        self.assertEqual(opening_hint(batch),-750)
        self.assertEqual(reconcile(batch,-750,-2000),-2000)


    def test_malformed_money_reports_cell(self):
        raw = mutate(book(),"xl/worksheets/sheet1.xml",b"<v>0.01</v>",b"<v>NaN</v>")
        with self.assertRaises(StatementError) as err:
            parse_xlsx(raw)
        self.assertEqual((err.exception.issues[0].line,err.exception.issues[0].field),(2,"money_out"))

