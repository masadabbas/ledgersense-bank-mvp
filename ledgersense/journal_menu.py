"""Console for explicit manual journals. All writes go through Journal."""
from uuid import uuid4

from .chart import Chart
from .journal import Journal, Line
from .statement import iso_day, pence
from .statement_menu import _money
from .storage import WorkspaceError


def _display(entry):
    print(entry.day, entry.action, entry.event, entry.reason, entry.created)
    if entry.original:
        print("Reverses", entry.original)
    for l in entry.lines:
        print(l.code, l.name, l.kind, "Dr", _money(l.debit), "Cr", _money(l.credit))
    if entry.lines:
        print("GBP debit", _money(sum(l.debit for l in entry.lines)),
              "| credit", _money(sum(l.credit for l in entry.lines)))


def _input_lines(app, context):
    heads = {h.code: h for h in Chart(app, context).heads() if h.postable}
    if not heads:
        raise WorkspaceError("Confirm chart accounts first.")
    for h in heads.values():
        print(h.code, h.name, h.kind)
    lines = []
    while True:
        code = input("Account code or Enter to finish > ").strip()
        if not code:
            return lines
        if code not in heads:
            raise WorkspaceError("Choose an exact listed code.")
        debit = pence(input("Debit GBP or blank > ").strip())
        credit = pence(input("Credit GBP or blank > ").strip())
        lines.append(Line(heads[code].id, debit, credit))


def menu(app, context):
    journal = Journal(app, context)
    actions = {"o":"OPENING", "a":"ADJUSTMENT", "r":"REVERSAL", "l":"LOCK"}
    while True:
        print(context.company.name, "| Manual journals | GBP")
        choice = input("O opening, A adjustment, R reverse, L lock through date, H history, Q back > ").strip().lower()
        if choice == "q":
            return
        try:
            if choice == "h":
                for entry in journal.history():
                    _display(entry)
                continue
            if choice not in actions:
                continue
            original = input("Original journal UUID > ").strip() if choice == "r" else None
            day = iso_day(input("Date YYYY-MM-DD > ").strip())
            reason = input("Reason > ").strip()
            lines = _input_lines(app, context) if choice in ("o","a") else ()
            draft = journal.prepare(actions[choice], day, reason, lines, original=original)
            print("Review |", context.company.name, "|", context.company.id[:8])
            _display(draft)
            word = "POST"
            if choice == "l":
                print("Blocks all entries through this date inclusive. No unlock in this version.")
                word = "LOCK"
            if input(f"Type {word} to confirm or Enter to cancel > ").strip() == word:
                print("Recorded", journal.approve(draft, str(uuid4()), approved=True))
            else:
                print("Cancelled. Nothing saved.")
        except ValueError:
            print("Check the ISO date and nonnegative GBP amounts with up to two decimals.")
        except WorkspaceError as error:
            print(error)
