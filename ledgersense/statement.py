"""Read-only bank CSV v1. No database access or balance reconciliation."""
import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext
from hashlib import sha256
from io import StringIO
import re

from .storage import WorkspaceError

HEADER = ("date", "description", "money_out", "money_in", "reference", "running_balance")
MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 50_000
MAX_PENCE = 2**63 - 1
MAX_ISSUES = 100
AMOUNT = re.compile(r"[0-9]{1,17}(?:\.[0-9]{1,2})?")


@dataclass(frozen=True)
class Issue:
    line: int
    field: str
    reason: str

    def __str__(self):
        return f"Line {self.line} | {self.field} | {self.reason}"


class StatementError(WorkspaceError):
    def __init__(self, *issues):
        self.issues = issues
        super().__init__("INVALID_STATEMENT | No rows imported. Fix and preview again.\n" +
                         "\n".join(map(str, issues)))


@dataclass(frozen=True)
class StatementRow:
    line: int
    day: date
    description: str
    out_pence: int
    in_pence: int
    reference: str
    balance_pence: int | None

    @property
    def signed_pence(self):
        return self.in_pence - self.out_pence


@dataclass(frozen=True)
class Batch:
    digest: str
    rows: tuple[StatementRow, ...]
    in_pence: int
    out_pence: int


def iso_day(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError
    return date.fromisoformat(value)


def pence(value, *, balance=False):
    if value == "":
        return None if balance else 0
    unsigned = value.removeprefix("-") if balance else value
    if not AMOUNT.fullmatch(unsigned):
        raise ValueError
    with localcontext() as ctx:
        ctx.prec = 22
        result = int(Decimal(value) * 100)
    if abs(result) > MAX_PENCE:
        raise ValueError
    return result


def _lines(stream):
    # csv.reader(strict=True) accepts stray quotes in unquoted fields.
    # Check those before handing the same physical lines to the CSV reader.
    quoted = False
    at_start = True
    size = 0
    for number, line in enumerate(stream, 1):
        size += len(line)
        if size > 4096:
            raise StatementError(Issue(number,"row","Record exceeds 4096 characters."))
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == '"':
                if quoted and line[i+1:i+2] == '"':
                    i += 2
                    continue
                if not quoted and not at_start:
                    raise StatementError(Issue(number,"row","Unexpected quote. Use standard CSV quoting."))
                quoted = not quoted
            at_start = ch == "," and not quoted
            i += 1
        if not quoted:
            at_start = True
            size = 0
        yield line


def _validate(fields, line, start, end, previous, has_balance, issues):
    def error(field, reason):
        issues.append(Issue(line, field, reason))

    before = len(issues)
    if len(fields) != len(HEADER):
        error("row","Expected exactly six fields. Remove blank rows.")
        return
    day_text, description, outgoing, incoming, reference, balance = fields
    try:
        day = iso_day(day_text)
    except ValueError:
        error("date","Use a valid YYYY-MM-DD date.")
    else:
        if start and not start <= day <= end:
            error("date","Outside the selected period.")
        if previous and day < previous:
            error("date","Keep rows in chronological order.")
    visible = description.replace("\r","").replace("\n","")
    if not visible.strip() or len(description) > 1024 or not visible.isprintable():
        error("description","Enter 1 to 1024 characters of bank text.")
    if len(reference) > 256 or (reference and not reference.isprintable()):
        error("reference","Use up to 256 printable characters.")
    amounts = []
    for field, value in (("money_out", outgoing), ("money_in", incoming), ("running_balance", balance)):
        try:
            amounts.append(pence(value, balance=field == "running_balance"))
        except ValueError:
            error(field,"Use plain decimal money with up to two decimals. Only balances may be negative.")
            amounts.append(None)
    debit, credit, running = amounts
    if debit is not None and credit is not None and bool(debit) == bool(credit):
        error("money_out/money_in","Enter exactly one positive side.")
    if bool(balance) != has_balance:
        error("running_balance","Fill all balances or leave every balance blank.")
    if before == len(issues):
        return StatementRow(line, day, description, debit, credit, reference, running)


def parse_csv(raw: bytes, start: date | None = None, end: date | None = None) -> Batch:
    if not raw or len(raw) > MAX_BYTES:
        raise StatementError(Issue(1,"file","Choose a nonempty CSV up to 8 MiB."))
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        number = 1 + len(re.findall(rb"\r\n?|\n", exc.object[:exc.start]))
        raise StatementError(Issue(number,"encoding","Save as UTF-8 CSV.")) from None
    reader = csv.reader(_lines(StringIO(text, newline="")), strict=True)
    return normalize(raw, _csv_records(reader), start, end)


def _csv_records(reader):
    try:
        while True:
            line = reader.line_num + 1
            fields = next(reader, None)
            if fields is None:
                return
            yield line, fields
    except csv.Error:
        raise StatementError(Issue(line,"row","Check CSV quotes and separators.")) from None


def normalize(raw, records, start, end):
    if (start, end) != (None, None) and (type(start) is not date or type(end) is not date or start > end):
        raise StatementError(Issue(1,"period","Select a valid start and end date."))
    rows, issues = [], []
    previous = has_balance = None
    total_in = total_out = 0
    _, header = next(records, (1, ()))
    if tuple(header) != HEADER:
        raise StatementError(Issue(1,"header","Use the exact ordered columns from the blank template."))
    try:
        for count, (line, fields) in enumerate(records,1):
            if count > MAX_ROWS:
                raise StatementError(Issue(line,"file","Maximum 50000 rows per file."))
            if has_balance is None and len(fields) == len(HEADER):
                has_balance = bool(fields[-1])
            row = _validate(fields, line, start, end, previous, has_balance, issues)
            if row is not None:
                previous = row.day
                total_in += row.in_pence
                total_out += row.out_pence
                if max(total_in, total_out) > MAX_PENCE:
                    raise StatementError(Issue(line,"total","Total exceeds supported pence range."))
                rows.append(row)
            if len(issues) >= MAX_ISSUES:
                issues = issues[:MAX_ISSUES]
                raise StatementError(Issue(line,"file","Stopped at 100 errors."))
    except StatementError as exc:
        raise StatementError(*issues, *exc.issues) from None
    if issues:
        raise StatementError(*issues)
    if not rows:
        raise StatementError(Issue(2,"file","Add at least one transaction."))
    return Batch(sha256(raw).hexdigest(), tuple(rows), total_in, total_out)
