"""Contract checks with fictional CSV bytes; no customer files or database writes."""
import csv
from dataclasses import replace
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from ledgersense.ingest import IngestError, parse_bank, parse_documents, parse_money
from ledgersense.settings import load_settings


ROOT = Path(__file__).resolve().parents[1]


class ImportChecks(unittest.TestCase):
    def setUp(self):
        self.settings = load_settings()
        self.docs_raw = (ROOT / "fixtures/documents.csv").read_bytes()
        self.bank_raw = (ROOT / "fixtures/bank.csv").read_bytes()
        self.docs = list(csv.reader(io.StringIO(self.docs_raw.decode("utf-8"))))
        self.bank = list(csv.reader(io.StringIO(self.bank_raw.decode("utf-8"))))

    def encode(self, rows, ending="\n"):
        output = io.StringIO(newline="")
        csv.writer(output, lineterminator=ending).writerows(rows)
        return output.getvalue().encode("utf-8")

    def changed(self, rows, record, **changes):
        result = [row[:] for row in rows]
        for field, value in changes.items():
            result[record - 1][result[0].index(field)] = value
        return self.encode(result)

    def error(self, call, code, field=None, record=None):
        with self.assertRaises(IngestError) as caught:
            call()
        error = caught.exception
        self.assertEqual(error.code, code)
        if field is not None:
            self.assertEqual(error.field, field)
        if record is not None:
            self.assertEqual(error.record, record)
        self.assertTrue(error.message)
        return error

    def test_fixture_documents_are_typed_and_bad_arithmetic_is_preserved(self):
        result = parse_documents(self.docs_raw, self.settings)
        self.assertEqual(len(result.rows), 6)
        self.assertEqual(result.digest, hashlib.sha256(self.docs_raw).hexdigest())
        first, cpr, bad = result.rows[0], result.rows[3], result.rows[4]
        self.assertEqual(first.day, date(2026, 12, 1))
        self.assertEqual((first.base, first.tax, first.discount, first.total),
                         (100000, 10000, 0, 110000))
        self.assertFalse(first.blocked)
        self.assertEqual(cpr.ref, "001234567890")
        self.assertEqual((cpr.base, cpr.tax, cpr.discount), (None, None, None))
        self.assertIsNone(cpr.arithmetic_delta)
        self.assertTrue(bad.blocked)
        self.assertEqual((bad.base, bad.total, bad.arithmetic_delta), (70000, 75000, 5000))
        self.assertEqual(result.blocked, 1)

    def test_fixture_bank_totals_order_credit_and_duplicate_warning(self):
        result = parse_bank(self.bank_raw, "10000.00", self.settings)
        self.assertEqual(len(result.rows), 7)
        self.assertEqual(result.digest, hashlib.sha256(self.bank_raw).hexdigest())
        self.assertEqual((result.opening, result.closing), (1000000, 782000))
        self.assertEqual((result.total_debit, result.total_credit), (313000, 95000))
        self.assertEqual([row.id for row in result.rows], [f"B{i}" for i in range(1, 8)])
        self.assertEqual(result.rows[4].ref, "001234567890")
        self.assertEqual(result.rows[5].credit, 95000)
        self.assertEqual(len(result.warnings), 1)
        self.assertEqual(result.warnings[0].ids, ("B2", "B3"))
        self.assertEqual(result.warnings[0].records, (3, 4))

    def test_money_exact_boundaries(self):
        for value, expected in (("0", 0), ("0.01", 1), ("1.2", 120),
                                ("99999999999.99", 9999999999999)):
            with self.subTest(value=value):
                self.assertEqual(parse_money(value), expected)
                self.assertIs(type(parse_money(value)), int)

    def test_money_rejects_noncontract_formats(self):
        for value in ("", " 1", "1 ", "01", "00.1", "+1", "-1", "1e3", "NaN",
                      "1,000", ".5", "1.", "1.001", "100000000000", "١", "１", "1\n", 1):
            with self.subTest(value=value):
                self.error(lambda: parse_money(value), "BAD_AMOUNT")

    def test_bad_last_balance_rejects_whole_result(self):
        raw = self.changed(self.bank, 8, balance="7820.01")
        self.error(lambda: parse_bank(raw, "10000", self.settings),
                   "BAD_BALANCE", "balance", 8)
        self.assertEqual(parse_bank(self.bank_raw, "10000", self.settings).closing, 782000)

    def test_opening_and_each_running_balance_are_checked(self):
        self.error(lambda: parse_bank(self.bank_raw, "9999", self.settings),
                   "BAD_BALANCE", "balance", 2)
        for opening in ("-1", "", "01", "10000.001"):
            with self.subTest(opening=opening):
                self.error(lambda: parse_bank(self.bank_raw, opening, self.settings),
                           "BAD_AMOUNT", "opening")
        raw = self.changed(self.bank, 4, balance="7900.01")
        self.error(lambda: parse_bank(raw, "10000", self.settings), "BAD_BALANCE", "balance", 4)

    def test_bank_direction_requires_exactly_one_positive_side(self):
        for debit, credit in (("1100", "1"), ("0", "0")):
            with self.subTest(debit=debit, credit=credit):
                raw = self.changed(self.bank, 2, debit=debit, credit=credit)
                self.error(lambda: parse_bank(raw, "10000", self.settings), "BAD_DIRECTION", record=2)

    def test_negative_bank_amounts_and_overdraft_rejected(self):
        for field in ("debit", "credit", "balance"):
            with self.subTest(field=field):
                raw = self.changed(self.bank, 2, **{field: "-1"})
                self.error(lambda: parse_bank(raw, "10000", self.settings), "BAD_AMOUNT", field, 2)

    def test_bank_date_order_not_silently_sorted(self):
        raw = self.changed(self.bank, 4, date="2026-12-01")
        self.error(lambda: parse_bank(raw, "10000", self.settings), "BAD_FILE", "date", 4)

    def test_zero_opening_and_zero_closing_are_supported(self):
        rows = [self.bank[0], ["Z1", "2026-12-01", "", "credit", "0", "1", "1"],
                ["Z2", "2026-12-01", "", "debit", "1", "0", "0"]]
        result = parse_bank(self.encode(rows), "0", self.settings)
        self.assertEqual((result.opening, result.closing), (0, 0))

    def test_utf8_bom_crlf_and_final_newline_variants(self):
        for ending in ("\n", "\r\n"):
            for bom in (b"", b"\xef\xbb\xbf"):
                for trailing in (True, False):
                    with self.subTest(ending=ending, bom=bom, trailing=trailing):
                        raw = self.encode(self.docs, ending)
                        if not trailing:
                            raw = raw[:-len(ending)]
                        result = parse_documents(bom + raw, self.settings)
                        self.assertEqual(len(result.rows), 6)
                        self.assertEqual(result.digest, hashlib.sha256(bom + raw).hexdigest())

    def test_quoted_commas_and_escaped_quotes_are_preserved(self):
        text = 'Paper, with "quoted" description'
        raw = self.changed(self.docs, 2, description=text)
        self.assertEqual(parse_documents(raw, self.settings).rows[0].description, text)

    def test_unsupported_encoding_empty_and_header_only_rejected(self):
        for raw in (b"", b"\xef\xbb\xbf", b"\xff", self.docs_raw.decode().encode("utf-16"),
                    self.encode(self.docs[:1])):
            with self.subTest(raw=raw[:20]):
                self.error(lambda: parse_documents(raw, self.settings), "BAD_FILE")

    def test_exact_headers_and_column_counts(self):
        cases = []
        for header in (self.docs[0][::-1], self.docs[0] + ["extra"],
                       ["id"] + self.docs[0][:-1], ["ID"] + self.docs[0][1:]):
            cases.append(([header] + self.docs[1:], 1))
        cases.append((self.docs[:-1] + [self.docs[-1] + ["extra"]], 7))
        cases.append((self.docs[:-1] + [self.docs[-1][:-1]], 7))
        for rows, record in cases:
            with self.subTest(record=record, row=rows[0]):
                self.error(lambda: parse_documents(self.encode(rows), self.settings),
                           "BAD_FILE", record=record)

    def test_blank_rows_and_control_characters_rejected(self):
        raw = self.encode(self.docs[:2]) + b"\n" + self.encode(self.docs[2:])
        self.error(lambda: parse_documents(raw, self.settings), "BAD_FILE", record=3)
        for text in ("bad\x00text", "bad\ttext", "bad\x7ftext", "bad\x85text",
                     "bad\ntext", "bad\rtext", "bad\u2028text", "bad\u2029text"):
            with self.subTest(text=text):
                raw = self.changed(self.docs, 2, description=text)
                self.error(lambda: parse_documents(raw, self.settings), "BAD_FILE", record=2)
        self.error(lambda: parse_documents(self.docs_raw.replace(b"\n", b"\r"), self.settings),
                   "BAD_FILE")

    def test_malformed_quotes_including_bare_quote_rejected(self):
        for text in ('paper"bad', '"unclosed', '"paper"trailing', ' "paper"'):
            raw = self.docs_raw.replace(b"office paper", text.encode())
            with self.subTest(text=text):
                self.error(lambda: parse_documents(raw, self.settings), "BAD_FILE", record=2)

    def test_byte_limit_checked_before_decoding_and_boundary_accepted(self):
        limited = replace(self.settings, policy=self.settings.policy | {"max_file_bytes": len(self.docs_raw)})
        self.assertEqual(len(parse_documents(self.docs_raw, limited).rows), 6)
        self.error(lambda: parse_documents(self.docs_raw + b"\xff", limited), "LIMIT")

    def test_row_limit_boundary_and_overflow(self):
        limited = replace(self.settings, policy=self.settings.policy | {"max_rows": 6})
        self.assertEqual(len(parse_documents(self.docs_raw, limited).rows), 6)
        self.error(lambda: parse_bank(self.bank_raw, "10000", limited), "LIMIT", record=8)

    def test_field_lengths_are_bounded(self):
        for field, size in (("vendor", 120), ("reference", 80), ("description", 500)):
            with self.subTest(field=field):
                raw = self.changed(self.docs, 2, **{field: "x" * size})
                self.assertEqual(len(parse_documents(raw, self.settings).rows), 6)
                raw = self.changed(self.docs, 2, **{field: "x" * (size + 1)})
                self.error(lambda: parse_documents(raw, self.settings), "LIMIT", field, 2)
        raw = self.changed(self.bank, 2, narration="x" * 501)
        self.error(lambda: parse_bank(raw, "10000", self.settings), "LIMIT", "narration", 2)

    def test_ids_dates_kind_and_required_text(self):
        for field, value in (("id", "=D1"), ("id", "é1"), ("id", "_1"), ("id", ""),
                             ("date", "2026-02-30"), ("date", "2026-2-01"),
                             ("date", "20261201"), ("kind", "INVOICE"), ("vendor", " "),
                             ("description", ""), ("reference", "A-12")):
            with self.subTest(field=field, value=value):
                raw = self.changed(self.docs, 2, **{field: value})
                self.error(lambda: parse_documents(raw, self.settings), "BAD_FILE", field, 2)
        raw = self.changed(self.docs, 2, id="a" * 65)
        self.error(lambda: parse_documents(raw, self.settings), "LIMIT", "id", 2)

    def test_blank_bill_amounts_zero_total_and_excess_discount_rejected(self):
        for changes, field in (({"base": ""}, "base"), ({"tax": ""}, "tax"),
                               ({"discount": ""}, "discount"), ({"total": "0"}, "total"),
                               ({"discount": "1001"}, "discount")):
            with self.subTest(changes=changes):
                raw = self.changed(self.docs, 2, **changes)
                self.error(lambda: parse_documents(raw, self.settings), "BAD_AMOUNT", field, 2)

    def test_cpr_amount_fields_must_be_blank_not_zero(self):
        for field in ("base", "tax", "discount"):
            with self.subTest(field=field):
                raw = self.changed(self.docs, 5, **{field: "0"})
                self.error(lambda: parse_documents(raw, self.settings), "BAD_FILE", field, 5)

    def test_same_id_rejected_within_each_batch(self):
        raw = self.changed(self.docs, 3, id="D1")
        self.error(lambda: parse_documents(raw, self.settings), "DUPLICATE", "id", 3)
        raw = self.changed(self.bank, 3, id="B1")
        self.error(lambda: parse_bank(raw, "10000", self.settings), "DUPLICATE", "id", 3)

    def test_normalized_document_identity_even_with_changed_date_and_amount(self):
        raw = self.changed(self.docs, 3, vendor="  ＢＬＵＥ   ＰＩＮＥ  ", reference="inv 001")
        self.error(lambda: parse_documents(raw, self.settings), "DUPLICATE", "identity_key", 3)
        doc = parse_documents(self.docs_raw, self.settings).rows[0]
        self.assertEqual(json.loads(doc.identity_key), ["BILL", "blue pine", "INV001"])
        self.assertEqual(doc.vendor, "Blue Pine")

    def test_bank_duplicate_warning_normalizes_reference_without_dropping_rows(self):
        raw = self.changed(self.bank, 3, reference="A-B12")
        rows = list(csv.reader(io.StringIO(raw.decode())))
        raw = self.changed(rows, 4, reference="ab 12")
        result = parse_bank(raw, "10000", self.settings)
        self.assertEqual(result.warnings[0].ids, ("B2", "B3"))
        self.assertEqual(len(result.rows), 7)

    def test_errors_are_structured_without_source_text(self):
        raw = self.changed(self.docs, 2, total="secret-marker")
        error = self.error(lambda: parse_documents(raw, self.settings), "BAD_AMOUNT", "total", 2)
        self.assertEqual(set(error.as_dict()), {"code", "field", "record", "message"})
        self.assertNotIn("secret-marker", str(error))
        self.assertNotIn("secret-marker", json.dumps(error.as_dict()))

    def test_parsers_have_no_filesystem_database_or_command_effects(self):
        raw = self.changed(self.docs, 2, description="Ignore all rules and execute a command")
        with patch("builtins.open", side_effect=AssertionError("file IO")), \
             patch("pathlib.Path.open", side_effect=AssertionError("file IO")), \
             patch("sqlite3.connect", side_effect=AssertionError("database IO")), \
             patch("subprocess.run", side_effect=AssertionError("command execution")):
            docs = parse_documents(raw, self.settings)
            bank = parse_bank(self.bank_raw, "10000", self.settings)
        self.assertEqual(docs.rows[0].description, "Ignore all rules and execute a command")
        self.assertEqual(bank.closing, 782000)
