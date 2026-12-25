"""Bounded XLSX input for the fixed six-column Transactions template."""
from contextlib import closing
from datetime import date, datetime, time
from io import BytesIO
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED

from openpyxl import load_workbook

from .statement import HEADER, MAX_BYTES, MAX_ROWS, Issue, StatementError, normalize, pence

SHEET = "xl/worksheets/sheet1.xml"
PARTS = {SHEET, "[Content_Types].xml", "_rels/.rels", "xl/workbook.xml",
         "xl/_rels/workbook.xml.rels", "xl/styles.xml", "xl/sharedStrings.xml",
         "xl/theme/theme1.xml", "docProps/app.xml", "docProps/core.xml"}
EXPANDED_LIMIT = 32 * 1024 * 1024


def _fail(message, line=1, field="workbook"):
    raise StatementError(Issue(line, field, message))


def _archive(raw):
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        if (set(names) - PARTS or len(names) != len(set(names)) or SHEET not in names
                or sum(p.file_size for p in z.infolist()) > EXPANDED_LIMIT):
            _fail("Use one plain Transactions sheet without attachments, macros or extra sheets.")
        for part in z.infolist():
            if part.flag_bits & 1 or part.compress_type not in (ZIP_STORED, ZIP_DEFLATED):
                _fail("Use an unencrypted standard Excel workbook.")
            data = z.read(part)
            if b"\x00" in data or b"<!" in data:
                _fail("Unsupported XML content. Save a plain workbook.")
            if part.filename == SHEET:
                sheet_data = data
                continue
            root = ET.fromstring(data)
            for node in root.iter():
                tag = node.tag.split("}")[-1]
                if tag == "Relationship":
                    target = node.get("Target","")
                    if (node.get("TargetMode","Internal") != "Internal" or ":" in target
                            or "\\" in target or ".." in target or target.startswith("//")):
                        _fail("External links are unsupported.")
                if tag in ("definedName","externalReference","rPh","f"):
                    _fail("Remove formulas, named ranges and external references.")
                if "macroenabled" in node.get("ContentType","").lower():
                    _fail("Macro-enabled files are unsupported.")
    return sheet_data


def _layout(data):
    # Verify coordinates before openpyxl can expand sparse rows or hide duplicates.
    # Retain the raw numeric strings to avoid binary floating-point rounding.
    numbers = []
    for event, node in ET.iterparse(BytesIO(data), events=("end",)):
        tag = node.tag.split("}")[-1]
        if tag in ("mergeCell","hyperlink","formula","formula1","formula2","rPh"):
            _fail("Remove merged cells, links and formulas.")
        if tag == "col" and node.get("hidden","0") not in ("0","false"):
            _fail("Unhide all columns.")
        if tag != "row":
            continue
        line = len(numbers)+1
        if line > MAX_ROWS+1 or node.get("r") != str(line) or node.get("hidden","0") not in ("0","false"):
            _fail("Use consecutive visible rows within the row limit.",line,"row")
        seen = set()
        values = {}
        for cell in node:
            addr = cell.get("r","")
            if (not re.fullmatch("[A-F]"+str(line),addr) or addr in seen
                    or cell.tag.split("}")[-1] != "c"):
                _fail("Invalid or duplicate cell address. Use columns A to F.",line,"row")
            seen.add(addr)
            col = ord(addr[0])-65
            if cell.find("{*}f") is not None or cell.get("t") in ("b","e","str"):
                _fail("Use a literal value, not a formula, Boolean or error.",line,HEADER[col])
            if (len(cell.findall("{*}v")) + len(cell.findall("{*}is")) > 1
                    or (cell.find("{*}is") is not None and cell.get("t") != "inlineStr")
                    or (cell.find("{*}v") is not None and cell.get("t") == "inlineStr")):
                _fail("Use exactly one value per cell.",line,HEADER[col])
            if cell.get("t","n") == "n":
                value = cell.findtext("{*}v","")
                if value:
                    if col == 0 and not re.fullmatch(r"[0-9]{1,7}(?:\.0+)?",value):
                        _fail("Use a whole Excel date.",line,"date")
                    if col in (1,4):
                        _fail("Format descriptions and references as text.",line,HEADER[col])
                    if col in (2,3,5):
                        try:
                            pence(value, balance=col == 5)
                        except ValueError:
                            _fail("Use plain money with up to two decimals.",line,HEADER[col])
                    values[col] = value
        numbers.append(values)
        node.clear()
    return numbers


def _records(sheet, numbers):
    sheet.reset_dimensions()
    seen = 0
    for line, cells in enumerate(sheet.iter_rows(max_col=6),1):
        seen = line
        fields = []
        for col, cell in enumerate(cells):
            value = cell.value
            literal = numbers[line-1].get(col)
            if cell.data_type == "f":
                _fail("Remove formulas.",line,HEADER[col])
            if value is None:
                text = ""
            elif isinstance(value,str):
                text = value
            elif col == 0 and isinstance(value,date):
                if literal and sheet.parent.epoch.year == 1899 and int(literal.split(".")[0]) == 60:
                    _fail("Excel serial 60 is not a valid calendar date.",line,"date")
                if isinstance(value,datetime) and value.time() != time.min:
                    _fail("Use a date without a time.",line,"date")
                text = value.date().isoformat() if isinstance(value,datetime) else value.isoformat()
            elif col in (2,3,5) and cell.data_type == "n" and literal is not None:
                text = literal
            else:
                _fail("Unsupported cell type. Check the template.",line,HEADER[col])
            fields.append(text)
        yield line, fields
    if seen != len(numbers):
        _fail("Worksheet row count mismatch.")


def parse_xlsx(raw, start=None, end=None):
    if not raw.startswith(b"PK\x03\x04") or len(raw) > MAX_BYTES:
        _fail("Choose a plain XLSX up to 8 MiB.")
    try:
        numbers = _layout(_archive(raw))
        with closing(load_workbook(BytesIO(raw), read_only=True, data_only=False,
                                   keep_links=False)) as book:
            if book.sheetnames != ["Transactions"] or book.active.sheet_state != "visible":
                _fail("Use exactly one visible Transactions sheet.")
            return normalize(raw, _records(book.active, numbers), start, end)
    except StatementError:
        raise
    except Exception:
        # Library parse errors may include cell contents or local paths.
        _fail("Invalid workbook. Copy values into the blank template and retry.")

