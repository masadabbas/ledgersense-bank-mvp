"""Company-scoped statement previews and optional balance reconciliation."""
from pathlib import Path

from .statement import iso_day, pence
from .reconcile import opening_hint, reconcile
from .storage import WorkspaceError
from .imports import prepare, commit, history, preview_file, _local

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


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
            return False
        if i % 20 == 0:
            if app.bank(context, selected.id) != selected:
                raise WorkspaceError("BANK_CHANGED: preview again.")
            print("Line | Date | Description | Out | In | Reference | Balance")
        print(row.line, row.day, repr(row.description), _money(row.out_pence),
              _money(row.in_pence), repr(row.reference), _money(row.balance_pence), sep=" | ")
    return True


def _balances(batch, previous=None):
    hint = opening_hint(batch)
    if previous is not None:
        if hint is not None and hint != previous:
            raise WorkspaceError("BAD_OPENING: running balance conflicts with accepted history.")
        print(f"Previous accepted closing GBP {_money(previous)}.")
        hint = previous
    elif hint is not None:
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
    return opening, closing


def _import(app, context, bank, path, start, end):
    plan = prepare(app, context, bank.id, path, start, end)
    if plan.bank != bank:
        raise WorkspaceError("BANK_CHANGED: preview again.")
    if plan.existing:
        print("Already imported. No changes.", plan.existing.id, plan.existing.start, plan.existing.end)
        return
    if plan.gap:
        print("GAP: missing statement period. History is incomplete.")
    if plan.overlap:
        print("OVERLAP: check against accepted rows. Unmatched conflicts block import.")
    balances = _balances(plan.batch, plan.previous)
    if not balances or not _show(plan.batch, app, context, bank, True):
        return
    links = {}
    running = balances[0]
    for row in plan.batch.rows:
        running += row.signed_pence
        choices = plan.candidates.get((str(row.day), row.signed_pence, running), ())
        if not choices:
            continue
        if app.bank(context, bank.id) != bank:
            raise WorkspaceError("BANK_CHANGED: preview again.")
        print("Possible copies of line", row.line, repr(row.description), repr(row.reference), "closing", _money(running))
        for i, (key, line, desc, ref, balance) in enumerate(choices, 1):
            print(i, key, "line", line, repr(desc), repr(ref), "closing", _money(balance))
        answer = input("Number of confirmed original, blank to hold entire import > ").strip()
        match = next((c for i,c in enumerate(choices,1) if str(i)==answer), None)
        if not match:
            print("Held. Nothing saved.")
            return
        links[row.line] = match[:2]
    print(context.company.name, bank.alias, start, end, "| new", len(plan.batch.rows)-len(links),
          "| linked copies", len(links))
    if input("Confirm source and decisions. Type IMPORT to save for review > ").strip() == "IMPORT":
        key = commit(app, context, plan, *balances, links, confirmed=True)
        print("Saved for review. Nothing posted.", key)


def menu(app, context):
    while True:
        banks = [bank for bank in app.banks(context) if bank.active]
        print(f"\n{context.company.name} | Bank statements")
        choice = input("B blank CSV, E example CSV, X blank Excel, D example Excel, P preview, V verify balances, I import, H history, Q back > ").strip().lower()
        if choice == "q":
            return
        try:
            if choice in ("b","e","x","d"):
                folder = input("Destination folder > ").strip().strip('"')
                if folder:
                    print("Saved", save_template(folder, choice in ("e","d"), excel=choice in ("x","d")).name)
            elif choice in ("p","v","i","h"):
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
                if choice == "h":
                    records = history(app, context, selected.id)
                    print(selected.alias, "| imports", len(records))
                    for r in records:
                        print(r.start, r.end, _money(r.opening), "to", _money(r.closing),
                              "new", r.new_count, "of", r.row_count, r.id, r.accepted, "UTC",
                              "GAP at import" if r.gap else "", "OVERLAP" if r.overlap else "")
                    continue
                path = input("CSV or XLSX path > ").strip().strip('"')
                try:
                    start = iso_day(input("Start YYYY-MM-DD > ").strip())
                    end = iso_day(input("End YYYY-MM-DD > ").strip())
                except ValueError:
                    print("Use valid dates in YYYY-MM-DD format.")
                    continue
                print(context.company.name, selected.alias, start, end, sep=" | ")
                if choice == "i":
                    _import(app, context, selected, path, start, end)
                    continue
                batch = preview_file(app, context, selected.id, path, start, end)
                verified = choice == "v" and _balances(batch)
                if app.bank(context, selected.id) != selected:
                    raise WorkspaceError("BANK_CHANGED: preview again.")
                _show(batch, app, context, selected, verified)
        except WorkspaceError as error:
            print(error)
