import hashlib
import io
from datetime import date
from pathlib import Path
import secrets
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

from ledgersense.statement import parse_csv, StatementError, MAX_BYTES
from ledgersense.statement_menu import save_template, menu, preview_file
from ledgersense.workspace import Workspace, WorkspaceError

FIX = Path(__file__).resolve().parents[1] / "fixtures"
HEADER = b"date,description,money_out,money_in,reference,running_balance\r\n"
GOOD = "2027-01-01,Demo,0.01,,0010,-0.01"
MAIN = FIX / "main-statement-example.csv"


def csv_data(*lines):
    return HEADER + "\r\n".join(lines).encode()


class ParserTests(unittest.TestCase):
    def test_main(self):
        raw = MAIN.read_bytes()
        batch = parse_csv(raw, date(2027,1,1), date(2027,1,31))
        self.assertEqual(batch.digest, hashlib.sha256(raw).hexdigest())
        self.assertEqual([r.line for r in batch.rows], list(range(2,8)))
        self.assertEqual([r.signed_pence for r in batch.rows], [50000,-20000,100000,-1000,-30000,-10000])
        self.assertEqual((batch.in_pence,batch.out_pence), (150000,61000))
        self.assertEqual(batch.rows[-1].balance_pence, 189000)

    def test_bom_quotes_pence_and_overdraft(self):
        raw = b'\xef\xbb\xbf' + csv_data(GOOD.replace('Demo','" Demo, ""UK"" "'))
        row, = parse_csv(raw).rows
        self.assertEqual((row.description,row.reference), (' Demo, "UK" ','0010'))
        self.assertEqual((row.out_pence,row.in_pence,row.balance_pence),(1,0,-1))

    def test_unbalanced_format_and_invalid_final_record(self):
        with self.assertRaises(StatementError) as err:
            parse_csv(MAIN.read_bytes().replace(b"100.00,0.00,TRANSFER-001", b"100.00,2.00,TRANSFER-001"))
        self.assertEqual(err.exception.issues[0].line, 7)
        self.assertEqual(err.exception.issues[0].field, "money_out/money_in")
        for line in ["", "2027-01-02,Demo,1,,ref,", "2027-01-02,Demo,1,,ref", GOOD+",extra"]:
            with self.assertRaises(StatementError):
                parse_csv(csv_data(GOOD,line)+"\r\n".encode())

    def test_money_errors(self):
        for value in ["-1", "+1","1.111","1e2","NaN"," 1","1 ","1.",".5","０.１",'"1,000"', "9"*30,"0",""]:
            with self.subTest(value=value), self.assertRaises(StatementError):
                parse_csv(csv_data(GOOD.replace(",0.01,",f",{value},")))
        for invalid in ["0.123","-2.555"," --2","=1","1e2"]:
            with self.assertRaises(StatementError):
                parse_csv(csv_data(GOOD.replace("-0.01",invalid)))

    def test_dates(self):
        for value in ["2027-02-29","20270101","01/01/2027","2027-13-01","2027-W01-1"]:
            with self.assertRaises(StatementError):
                parse_csv(csv_data(GOOD.replace("2027-01-01", value)))
        with self.assertRaises(StatementError):
            parse_csv(csv_data(GOOD),date(2027,1,2),date(2027,1,31))
        with self.assertRaises(StatementError):
            parse_csv(csv_data(GOOD,GOOD.replace("2027","2026")))

    def test_headers_text_and_limits(self):
        for raw in [b"",HEADER,HEADER.upper()+GOOD.encode(),b"\xff",b"x"*(MAX_BYTES+1),
                    csv_data(GOOD.replace("Demo",'bad"quote')),csv_data(GOOD.replace("Demo",'"unclosed')),
                    csv_data(GOOD.replace("Demo"," ")),csv_data(GOOD.replace("Demo","\x00")),
                    csv_data(GOOD.replace("Demo","x"*2000)),csv_data(GOOD.replace("0010","x"*600))]:
            with self.assertRaises(StatementError):
                parse_csv(raw)

    def test_blank_balances_and_genuine_repeats(self):
        line = "2028-02-29,Demo,,1.2,,"
        batch = parse_csv(csv_data(line,line))
        self.assertEqual([r.line for r in batch.rows],[2,3])
        self.assertEqual(batch.in_pence,240)
        self.assertIsNone(batch.rows[0].balance_pence)

    def test_multiline_and_source_positions(self):
        batch = parse_csv(csv_data(GOOD.replace("Demo", '"Demo\r\nUK"'), GOOD))
        self.assertEqual(batch.rows[0].description, "Demo\r\nUK")
        self.assertEqual(batch.rows[1].line, 4)

    def test_limits_and_totals(self):
        with patch("ledgersense.statement.MAX_ROWS", 1), self.assertRaises(StatementError):
            parse_csv(csv_data(GOOD, GOOD))
        maximum = GOOD.replace(",0.01,",",92233720368547758.07,")
        self.assertEqual(parse_csv(csv_data(maximum)).out_pence, 2**63-1)
        with self.assertRaises(StatementError):
            parse_csv(csv_data(maximum, GOOD))
        with self.assertRaises(StatementError):
            parse_csv(csv_data(GOOD), date(2027,1,31), date(2027,1,1))

    def test_prior_errors_survive_fatal_quotes(self):
        for invalid in ('bad"quote', '"unfinished'):
            with self.subTest(invalid=invalid), self.assertRaises(StatementError) as err:
                parse_csv(csv_data(GOOD.replace("Demo"," "), GOOD.replace("Demo",invalid)))
            self.assertEqual([issue.line for issue in err.exception.issues], [2,3])

    def test_collect_errors_without_private_values(self):
        with self.assertRaises(StatementError) as err:
            parse_csv(csv_data(GOOD.replace("Demo"," "), GOOD.replace("0.01,", "private,").replace("0010","secret")))
        self.assertEqual([(i.line,i.field) for i in err.exception.issues], [(2,"description"),(3,"money_out")])
        self.assertNotIn("private",str(err.exception))
        self.assertNotIn("secret",str(err.exception))


class MenuTests(unittest.TestCase):
    def test_downloads(self):
        with tempfile.TemporaryDirectory() as tmp:
            for sample,source in [(False,FIX/"bank-template.csv"),(True,MAIN)]:
                saved = save_template(Path(tmp), sample)
                self.assertEqual(saved.read_bytes(),source.read_bytes())
                with self.assertRaises(WorkspaceError):
                    save_template(Path(tmp),sample)

    def test_preview_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Workspace(tmp)
            app.setup(secrets.token_urlsafe(24))
            a,b = [app.create_company(n,"GBP","2027-01-01") for n in ("A","B")]
            ctx = app.open_company(a.id)
            bank = app.create_bank(ctx,"Main")
            output = io.StringIO()
            with patch("builtins.input",side_effect=["p","1",str(MAIN),"2027-01-01","2027-01-31","q"]), redirect_stdout(output):
                menu(app,ctx)
            self.assertIn("6 rows",output.getvalue())
            self.assertIn("UNVERIFIED",output.getvalue())
            other = app.open_company(b.id)
            for chosen in [ctx,other]:
                with self.assertRaises(WorkspaceError):
                    preview_file(app,chosen,bank.id,MAIN,date(2027,1,1),date(2027,1,31))


    def test_logout_withholds_next_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"test.csv"
            source.write_bytes(csv_data(*([GOOD]*20+[GOOD.replace("Demo","Withheld")])))
            app = Workspace(Path(tmp)/"app")
            app.setup(secrets.token_urlsafe(24))
            ctx = app.open_company(app.create_company("Demo","GBP","2027-01-01").id)
            app.create_bank(ctx,"Main")
            answers = iter(["p","1",str(source),"2027-01-01","2027-01-31"])
            def respond(prompt):
                if "more" in prompt:
                    app.logout()
                    return ""
                return next(answers)
            output = io.StringIO()
            with patch("builtins.input",side_effect=respond), redirect_stdout(output), self.assertRaises(WorkspaceError):
                menu(app,ctx)
            self.assertNotIn("Withheld",output.getvalue())
