import sqlite3
import unittest
from reference.core import ROOT, read, rows, run, pair, check_bank, money

class Checks(unittest.TestCase):
    def setUp(self):
        self.d=rows("documents")
        self.b=rows("bank")

    def test_golden(self):
        check_bank(self.b,1000000)
        self.assertEqual(run(self.d,self.b),read("fixtures/expected.json"))

    def test_money(self):
        self.assertEqual(money("0.01"),1)
        for s in ("-1","1e5","1.234","NaN","1,000","","01"," 1"):
            with self.assertRaises(ValueError):
                money(s)

    def test_balance(self):
        self.b[2]["balance"]="7900.01"
        with self.assertRaisesRegex(ValueError,"BAD_BALANCE"):
            check_bank(self.b,1000000)

    def test_window(self):
        for day,ok in [("2026-11-27",False),("2026-11-28",True),
                       ("2027-01-15",True),("2027-01-16",False)]:
            self.assertEqual(bool(pair(self.d[0],dict(self.b[0],date=day))),ok)

    def test_collision(self):
        self.d.append(dict(self.d[0],id="D7",reference="Z123"))
        self.assertEqual(run(self.d,self.b)["D1"][1],"AMBIGUOUS")

    def test_schema(self):
        db=sqlite3.connect(":memory:")
        db.executescript((ROOT/"reference/schema.sql").read_text())
        db.execute("INSERT INTO imports VALUES('a','DOC','hash','now',NULL)")
        for i in ('1','2'):
            db.execute("INSERT INTO docs VALUES(?,'a',?,'BILL','2026-12-01','v','r','x',1,0,0,1,0)",(i,i))
        db.execute("INSERT INTO imports VALUES('b','BANK','hash2','now',0)")
        db.execute("INSERT INTO bank VALUES('b1','b','2026-12-01','','',1,0,0)")
        for i in ('1','2'):
            db.execute("INSERT INTO events(request_id,doc,txn,action,actor,reason,created) VALUES(?,?,'b1','CONFIRM','me','demo','now')",(i,i))
        db.execute("INSERT INTO links VALUES('1','b1',1)")
        for sql in ["INSERT INTO links VALUES('2','b1',2)","DELETE FROM events","UPDATE events SET actor='x'"]:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(sql)
        db.close()
