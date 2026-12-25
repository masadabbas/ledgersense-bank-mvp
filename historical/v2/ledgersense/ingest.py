"""Pure CSV-bytes validation. Results contain no database IDs or file paths.

Callers supply validated Settings and immutable bytes. A future file adapter must
read at most max_file_bytes + 1 bytes; these parsers reject oversized bytes before
decoding. No partial batch is returned on failure, and no files or databases are
opened here. Cross-import deduplication and period overlaps belong to storage.
"""
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
import json
import re
import unicodedata

from .settings import Settings


DOCUMENT_FIELDS = (
    "id", "kind", "date", "vendor", "reference", "description",
    "base", "tax", "discount", "total",
)
BANK_FIELDS = ("id", "date", "reference", "narration", "debit", "credit", "balance")
TEXT_LIMITS = {"id": 64, "vendor": 120, "reference": 80, "description": 500, "narration": 500}
RECOVERY = {
    "BAD_FILE": "Check the CSV template, field format and row order, then retry the whole file.",
    "LIMIT": "Reduce the file, row count or field length to the configured limits and retry.",
    "BAD_AMOUNT": "Use unsigned decimal amounts with at most two decimals and check bill amounts.",
    "BAD_DIRECTION": "Supply a positive debit or credit, with zero on the opposite side.",
    "BAD_BALANCE": "Check the opening balance and original statement row order, then retry the whole file.",
    "DUPLICATE": "Investigate repeated identifiers or document identities before retrying.",
}


class IngestError(ValueError):
    """Public structured error; messages never interpolate document contents."""

    def __init__(self, code, field=None, record=None):
        self.code = code
        self.field = field
        self.record = record
        self.message = RECOVERY[code]
        super().__init__(f"{code}: {self.message}")

    def as_dict(self):
        return {"code": self.code, "field": self.field,
                "record": self.record, "message": self.message}


@dataclass(frozen=True)
class Document:
    id: str
    identity_key: str
    kind: str
    day: date
    vendor: str
    ref: str
    description: str
    base: int | None
    tax: int | None
    discount: int | None
    total: int
    blocked: bool
    # Printed total minus calculated total, in paisa. CPR has no bill arithmetic.
    arithmetic_delta: int | None


@dataclass(frozen=True)
class BankRow:
    id: str
    day: date
    ref: str
    narration: str
    debit: int
    credit: int
    balance: int


@dataclass(frozen=True)
class DuplicateWarning:
    """Rows requiring preview confirmation, not automatic removal."""

    ids: tuple[str, ...]
    records: tuple[int, ...]


@dataclass(frozen=True)
class ParsedDocuments:
    digest: str
    rows: tuple[Document, ...]

    @property
    def blocked(self):
        return sum(row.blocked for row in self.rows)


@dataclass(frozen=True)
class ParsedBank:
    digest: str
    rows: tuple[BankRow, ...]
    opening: int
    warnings: tuple[DuplicateWarning, ...]

    @property
    def closing(self):
        return self.rows[-1].balance

    @property
    def total_debit(self):
        return sum(row.debit for row in self.rows)

    @property
    def total_credit(self):
        return sum(row.credit for row in self.rows)


def parse_money(text, *, field=None, record=None):
    """Convert exact decimal text to integer paisa without a floating-point step."""
    if not isinstance(text, str) or re.fullmatch(r"(0|[1-9][0-9]{0,10})(\.[0-9]{1,2})?", text) is None:
        raise IngestError("BAD_AMOUNT", field, record)
    whole, _, fraction = text.partition(".")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def normalize_reference(text):
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def _check_quotes(line, record):
    # csv.reader(strict=True) still accepts quotes inside an unquoted field.
    # Restrict quote placement before asking the standard reader to decode cells.
    state = "start"
    for char in line:
        if state == "quoted":
            if char == '"':
                state = "closed"
        elif state == "closed":
            if char == '"':
                state = "quoted"  # Doubled quote inside the quoted field.
            elif char == ",":
                state = "start"
            else:
                raise IngestError("BAD_FILE", record=record)
        elif char == ",":
            state = "start"
        elif char == '"':
            if state != "start":
                raise IngestError("BAD_FILE", record=record)
            state = "quoted"
        else:
            state = "bare"
    if state == "quoted":
        raise IngestError("BAD_FILE", record=record)


def _csv_rows(raw, fields, settings):
    if not isinstance(raw, bytes):
        raise IngestError("BAD_FILE")
    if len(raw) > settings.policy["max_file_bytes"]:
        raise IngestError("LIMIT")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise IngestError("BAD_FILE") from None
    if not text:
        raise IngestError("BAD_FILE")
    count = text.count("\n") + int(not text.endswith("\n"))
    if count > settings.policy["max_rows"] + 1:
        raise IngestError("LIMIT", record=settings.policy["max_rows"] + 2)
    # Bound the encoded row before csv.reader, independently of its process-wide
    # field_size_limit. This ceiling allows every valid field to be fully quoted
    # and every character doubled. Numeric/date/kind fields fit within 14 chars.
    max_line = sum(2 * TEXT_LIMITS.get(field, 14) + 3 for field in fields)
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if index == len(lines) - 1 and not line and text.endswith("\n"):
            break  # One terminal newline is not an extra blank row.
        record = index + 1
        if index < len(lines) - 1 and line.endswith("\r"):
            line = line[:-1]
        if not line or any(unicodedata.category(char) == "Cc" or char in "\u2028\u2029"
                           for char in line):
            raise IngestError("BAD_FILE", record=record)
        if len(line) > max_line:
            raise IngestError("LIMIT", record=record)
        _check_quotes(line, record)
        try:
            values = next(csv.reader([line], strict=True))
        except csv.Error:
            raise IngestError("BAD_FILE", record=record) from None
        if index == 0:
            if tuple(values) != fields:
                raise IngestError("BAD_FILE", record=1)
            continue
        if len(values) != len(fields):
            raise IngestError("BAD_FILE", record=record)
        row = dict(zip(fields, values))
        for field, value in row.items():
            if field in TEXT_LIMITS and len(value) > TEXT_LIMITS[field]:
                raise IngestError("LIMIT", field, record)
        yield record, row
    if count < 2:
        raise IngestError("BAD_FILE")


def _id(text, record):
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", text) is None:
        raise IngestError("BAD_FILE", "id", record)
    return text


def _day(text, record):
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text) is None:
        raise IngestError("BAD_FILE", "date", record)
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise IngestError("BAD_FILE", "date", record) from None


def _unique(value, seen, field, record):
    if value in seen:
        raise IngestError("DUPLICATE", field, record)
    seen.add(value)


def parse_documents(raw: bytes, settings: Settings) -> ParsedDocuments:
    rows, ids, identities = [], set(), set()
    for record, row in _csv_rows(raw, DOCUMENT_FIELDS, settings):
        identifier = _id(row["id"], record)
        _unique(identifier, ids, "id", record)
        day = _day(row["date"], record)
        kind = row["kind"]
        if kind not in ("BILL", "CPR"):
            raise IngestError("BAD_FILE", "kind", record)
        for field in ("vendor", "description"):
            if not row[field].strip():
                raise IngestError("BAD_FILE", field, record)
        reference = normalize_reference(row["reference"])
        if len(reference) < 4:
            raise IngestError("BAD_FILE", "reference", record)
        vendor = " ".join(unicodedata.normalize("NFKC", row["vendor"]).casefold().split())
        identity = json.dumps([kind, vendor, reference], separators=(",", ":"))
        _unique(identity, identities, "identity_key", record)
        total = parse_money(row["total"], field="total", record=record)
        if total <= 0:
            raise IngestError("BAD_AMOUNT", "total", record)
        if kind == "BILL":
            base, tax, discount = (parse_money(row[field], field=field, record=record)
                                   for field in ("base", "tax", "discount"))
            if discount > base:
                raise IngestError("BAD_AMOUNT", "discount", record)
            delta = total - (base + tax - discount)
        else:
            for field in ("base", "tax", "discount"):
                if row[field] != "":
                    raise IngestError("BAD_FILE", field, record)
            base = tax = discount = delta = None
        rows.append(Document(identifier, identity, kind, day, row["vendor"], row["reference"],
                             row["description"], base, tax, discount, total,
                             delta is not None and delta != 0, delta))
    return ParsedDocuments(hashlib.sha256(raw).hexdigest(), tuple(rows))


def parse_bank(raw: bytes, opening_text: str, settings: Settings) -> ParsedBank:
    rows, ids, signatures = [], set(), {}
    opening = parse_money(opening_text, field="opening")
    balance = opening
    previous_day = None
    for record, row in _csv_rows(raw, BANK_FIELDS, settings):
        identifier = _id(row["id"], record)
        _unique(identifier, ids, "id", record)
        day = _day(row["date"], record)
        if previous_day is not None and day < previous_day:
            raise IngestError("BAD_FILE", "date", record)
        debit, credit, printed_balance = (
            parse_money(row[field], field=field, record=record)
            for field in ("debit", "credit", "balance")
        )
        if (debit > 0) == (credit > 0):
            raise IngestError("BAD_DIRECTION", "debit", record)
        balance += credit - debit
        if balance != printed_balance:
            raise IngestError("BAD_BALANCE", "balance", record)
        previous_day = day
        rows.append(BankRow(identifier, day, row["reference"], row["narration"],
                            debit, credit, printed_balance))
        signature = (day, debit, credit, normalize_reference(row["reference"]), row["narration"])
        signatures.setdefault(signature, []).append((identifier, record))
    warnings = tuple(DuplicateWarning(tuple(item[0] for item in group),
                                      tuple(item[1] for item in group))
                     for group in signatures.values() if len(group) > 1)
    return ParsedBank(hashlib.sha256(raw).hexdigest(), tuple(rows), opening, warnings)
