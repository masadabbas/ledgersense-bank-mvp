"""Company-scoped statement previews and optional balance reconciliation."""
from pathlib import Path

from .statement import MAX_BYTES, iso_day, parse_csv, pence
from .excel import parse_xlsx
from .reconcile import opening_hint, reconcile
from .storage import WorkspaceError, safe_path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _local(path):
    path = Path(path).absolute()
    if path.drive.startswith("\\\\") or path.is_reserved() or ":" in str(path)[len(path.drive):]:
        raise WorkspaceError("BAD_PATH: choose a local file or directory.")
    safe_path(path)
    return path


def save_template(folder, sample=False, *, excel=False):
    name = ("main-statement-example" if sample else "bank-template") + (".xlsx" if excel else ".csv")
    try:
        target = _local(folder) / name
        data = (FIXTURES / name).read_bytes()
        with target.open("xb") as f:
            f.write(data)
        return target
    except FileExistsError:
        raise WorkspaceError("EXISTS: select another folder. No file overwritten.") from None
    except (ValueError, OSError):
        raise WorkspaceError("SAVE_FAILED: choose an existing writable local folder.") from None


def preview_file(app, context, bank_id, path, start, end):
    bank = app.bank(context, bank_id)
    if not bank.active or bank.currency != context.company.currency:
        raise WorkspaceError("BAD_BANK: select an active bank in this company.")
    try:
        path = _local(path)
        if path.suffix.lower() not in (".csv",".xlsx") or not path.is_file():
            raise ValueError
        with path.open("rb") as f:
            data = f.read(MAX_BYTES + 1)
    except (ValueError, OSError):
        raise WorkspaceError("BAD_FILE: select a readable local CSV or XLSX.") from None
    parser = parse_xlsx if path.suffix.lower() == ".xlsx" else parse_csv
    batch = parser(data, start, end)
    if app.bank(context, bank_id) != bank:
        raise WorkspaceError("BANK_CHANGED: select the bank again.")
    return batch


def _money(p):
    if p is None:
        return ""
    return f"{'-' if p < 0 else ''}{abs(p)//100}.{abs(p)%100:02}"


def _show(batch, app, context, selected, verified=False):
    print(f"{len(batch.rows)} rows | GBP in {_money(batch.in_pence)} | out {_money(batch.out_pence)}"
          f" | net {_money(batch.in_pence-batch.out_pence)}")
    if verified:
        print("RECONCILED | Arithmetic only. Nothing saved or posted.")
    else:
        print("UNVERIFIED | Balances not reconciled. Nothing saved or posted.")
    for i, row in enumerate(batch.rows):
        if i and i % 20 == 0 and input("Enter for more or Q to stop > ").strip().lower() == "q":
            return
        if i % 20 == 0:
            if app.bank(context, selected.id) != selected:
                raise WorkspaceError("BANK_CHANGED: preview again.")
            print("Line | Date | Description | Out | In | Reference | Balance")
        print(row.line, row.day, repr(row.description), _money(row.out_pence),
              _money(row.in_pence), repr(row.reference), _money(row.balance_pence), sep=" | ")


def _balances(batch):
    hint = opening_hint(batch)
    if hint is not None:
        print(f"Suggested opening GBP {_money(hint)} from first running balance and transaction.")
    else:
        print("No running balances. Enter the opening from the original statement.")
    prompt = "YES to confirm suggested opening or enter amount" if hint is not None else "Opening GBP"
    value = input(prompt + " (blank keeps preview unverified) > ").strip()
    if not value:
        return False
    try:
        opening = hint if hint is not None and value == "YES" else pence(value,balance=True)
        closing = pence(input("Closing GBP from original statement > ").strip(),balance=True)
    except ValueError:
        raise WorkspaceError("BAD_BALANCE: use a signed amount with up to two decimals.") from None
    if closing is None:
        return False
    reconcile(batch, opening, closing)
    return True


def menu(app, context):
    while True:
        banks = [bank for bank in app.banks(context) if bank.active]
        print(f"\n{context.company.name} | Bank statements")
        choice = input("B blank CSV, E example CSV, X blank Excel, D example Excel, P preview, V verify balances, Q back > ").strip().lower()
        if choice == "q":
            return
        try:
            if choice in ("b","e","x","d"):
                folder = input("Destination folder > ").strip().strip('"')
                if folder:
                    print("Saved", save_template(folder, choice in ("e","d"), excel=choice in ("x","d")).name)
            elif choice in ("p","v"):
                if not banks:
                    print("Add a bank account first.")
                    continue
                for i, bank in enumerate(banks, 1):
                    print(i, bank.alias)
                number = input("Bank number > ").strip()
                selected = next((b for i,b in enumerate(banks,1) if str(i)==number), None)
                if not selected:
                    print("Select a listed bank.")
                    continue
                path = input("CSV or XLSX path > ").strip().strip('"')
                try:
                    start = iso_day(input("Start YYYY-MM-DD > ").strip())
                    end = iso_day(input("End YYYY-MM-DD > ").strip())
                except ValueError:
                    print("Use valid dates in YYYY-MM-DD format.")
                    continue
                batch = preview_file(app, context, selected.id, path, start, end)
                print(context.company.name, selected.alias, start, end, sep=" | ")
                verified = choice == "v" and _balances(batch)
                if app.bank(context, selected.id) != selected:
                    raise WorkspaceError("BANK_CHANGED: preview again.")
                _show(batch, app, context, selected, verified)
        except WorkspaceError as error:
            print(error)
