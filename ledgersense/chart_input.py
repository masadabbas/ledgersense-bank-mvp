"""Bounded two-column chart input. No spreadsheet execution or external reads."""
import csv
import io
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zlib
from zipfile import BadZipFile, ZipFile

from .storage import WorkspaceError, safe_path

LIMIT = 4 * 1024 * 1024


def local_bytes(filename):
    path = Path(filename.strip().strip('"')).absolute()
    if path.drive.startswith("\\\\") or path.is_reserved() or not path.suffix.lower() in (".csv", ".xlsx"):
        raise WorkspaceError("BAD_FILE: choose a local CSV or XLSX.")
    try:
        safe_path(path)
        if not path.is_file():
            raise OSError
        with path.open("rb") as file:
            return file.read(LIMIT + 1)
    except (OSError, ValueError):
        raise WorkspaceError("BAD_FILE: check the local file and retry.") from None


def _excel(data):
    with ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        if (len(names) > 100 or len(set(names)) != len(names)
                or sum(i.file_size for i in z.infolist()) > 16 * LIMIT
                or [n for n in names if re.fullmatch(r"xl/worksheets/[^/]+\.xml", n)]
                != ["xl/worksheets/sheet1.xml"]):
            raise ValueError

        def xml(part):
            raw = z.read("xl/" + part + ".xml")
            if b"<!" in raw or b"\x00" in raw:
                raise ValueError
            return ET.fromstring(raw)

        def text(node):
            if node.find(".//{*}rPh") is not None:
                raise ValueError
            return "".join(t.text or "" for t in node.iterfind(".//{*}t"))

        strings = [text(i) for i in xml("sharedStrings")] if "xl/sharedStrings.xml" in names else []
        formats = ["0"]
        if "xl/styles.xml" in names:
            formats = [i.get("numFmtId") for i in xml("styles").find("{*}cellXfs")]
        sheet = xml("worksheets/sheet1")
        if sheet.find(".//{*}f") is not None or sheet.find(".//{*}mergeCell") is not None:
            raise WorkspaceError("BAD_XLSX: remove formulas and merged cells.")
        previous = 0
        for row in sheet.iterfind("{*}sheetData/{*}row"):
            number = int(row.get("r"))
            if not previous < number <= 1048576:
                raise ValueError
            previous = number
            cells = {}
            for cell in row.findall("{*}c"):
                address = cell.get("r", "")
                if address not in (f"A{number}", f"B{number}") or address[0] in cells:
                    raise ValueError
                kind = cell.get("t", "n")
                value = cell.findtext("{*}v", "")
                if kind == "inlineStr":
                    value = text(cell)
                elif not value:
                    continue
                elif kind == "s" and value.isdecimal():
                    value = strings[int(value)]
                elif kind == "n" and re.fullmatch("[0-9]{1,15}", value):
                    style = cell.get("s", "0")
                    if not style.isdecimal() or formats[int(style)] not in ("0", "1"):
                        raise WorkspaceError("BAD_CODE: use text for formatted account codes.")
                else:
                    raise ValueError
                cells[address[0]] = value
            if cells:
                yield number, [cells.get("A",""), cells.get("B","")]


def validate(rows):
    result, seen = [], set()
    for number, fields in rows:
        if len(fields) != 2:
            raise WorkspaceError(f"BAD_ROW: check two columns at row {number}.")
        code, name = (s.strip() for s in fields)
        if not (0 < len(code) <= 64 and 0 < len(name) <= 200 and code.isprintable() and name.isprintable()):
            raise WorkspaceError(f"BAD_ROW: check code and name at row {number}.")
        if code.casefold() in seen:
            raise WorkspaceError(f"DUPLICATE_CODE: check row {number}.")
        seen.add(code.casefold())
        result.append((code, name))
    if not result:
        raise WorkspaceError("EMPTY_CHART: supply at least one account.")
    return tuple(result)


def read_chart(data):
    if not data or len(data) > LIMIT:
        raise WorkspaceError("BAD_SIZE: choose a nonempty chart up to 4 MiB.")
    try:
        excel = data.startswith(b"PK")
        rows = (_excel(data) if excel else enumerate(csv.reader(
            io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True), 1))
        _, header = next(rows)
        if header != ["code","name"] and not (excel and header == ["CODE","DESCRIPTIONS"]):
            raise WorkspaceError("BAD_HEADER: expected code,name.")
        return validate(rows)
    except (BadZipFile, ET.ParseError, ValueError, TypeError, LookupError, zlib.error,
            RuntimeError, StopIteration, csv.Error, OSError, OverflowError):
        raise WorkspaceError("BAD_CHART: check UTF-8 CSV or a single plain two-column workbook.") from None

