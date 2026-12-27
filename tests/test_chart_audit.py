import unittest
from ledgersense.chart_audit import audit, render
from ledgersense.storage import WorkspaceError


def sample(rows):
    return audit(("code,name\n"+rows).encode())


class ChartAuditTests(unittest.TestCase):
    def test_semantic_scope(self):
        rows = sample("001,Travel\n002,Depreciation Charge\n003,Web Hosting\n004,Grant Income")
        self.assertEqual(rows[0].code,"001")
        self.assertEqual(rows[0].signal,"public_transport")
        self.assertEqual(rows[1].route,"Journal")
        self.assertEqual(rows[2].suggested,"EXPENSE")
        self.assertEqual(rows[3].suggested,"INCOME")
        self.assertFalse(any(r.direct for r in rows))

    def test_no_fallback_or_code_inference(self):
        rows = sample("1000,ZZZ\n4000,Director Loan Account: Fictional Person\n5000,Expenses")
        self.assertEqual(rows[0].suggested,"UNKNOWN")
        self.assertEqual(rows[1].suggested,"UNKNOWN")
        self.assertEqual(rows[2].route,"Hold")
        self.assertNotIn("Fictional Person",render(rows))
        with self.assertRaises(WorkspaceError):
            sample("01,Rent\n01,Travel")

    def test_maturity_distinct_despite_import_warning(self):
        a,b = sample("01,Liabilities < 1 Year\n02,Liabilities > 1 Year")
        self.assertNotEqual(a.family,b.family)
        self.assertTrue(all("DUPLICATE_NAME" in r.flags and r.route=="Hold" for r in (a,b)))
        self.assertIn("&lt;",render([a,b]))

    def test_unknown_duplicate_and_html(self):
        rows=sample("01,Rent\n02,Rent\n03,<script>alert(1)</script>\n04,Error")
        self.assertTrue(all(r.route=="Hold" for r in rows))
        self.assertNotIn("<script>alert(1)",render(rows))

    def test_direction_is_not_an_account(self):
        rows=sample("01,Sales\n02,Bank Transfer\n03,Computer Hardware\n04,Suspense Account")
        self.assertEqual(rows[0].route,"Context")
        self.assertEqual(rows[2].suggested,"UNKNOWN")
        self.assertEqual(rows[3].route,"Hold")
