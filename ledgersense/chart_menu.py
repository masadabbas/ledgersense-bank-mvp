"""Interactive chart review for the active local company."""
from uuid import uuid4

from .chart import Chart, ROLES
from .chart_input import local_bytes
from .storage import WorkspaceError
from .taxonomy import CHOICES


def _yes(action):
    return input(f"{action}? Type YES to confirm > ").strip() == "YES"


def _choice():
    return input(" / ".join(CHOICES) + " > ").strip().upper()


def _review(chart, preview):
    changes = {}
    codes = {row.code for row in preview.rows}
    for row in preview.rows:
        print(f"{row.code} | {row.name} | {row.choice} | {', '.join(row.flags)}")
    print("BANK = bank/cash asset. HOLD and HEADING cannot post.")
    while True:
        code = input("Code to correct, Enter to finish review > ").strip()
        if not code:
            break
        if code not in codes:
            print("Choose a displayed code.")
            continue
        choice = _choice()
        if choice in CHOICES:
            changes[code] = choice
            print(f"{code} -> {choice}")
        else:
            print("Unsupported choice. No change.")
    held = sum(changes.get(r.code,r.choice) in ("HOLD","HEADING") for r in preview.rows)
    if _yes(f"Save {len(codes)} heads including {held} unavailable for posting"):
        revision = chart.confirm(preview, changes, str(uuid4()), approved=True)
        print(f"Saved chart version {revision}.")


def _party(chart):
    name = input("Party name or alias > ").strip()
    current = chart.party(name)
    if current:
        print(current.name, ", ".join(current.roles), current.company_number or "No public number")
        name = current.name
    if not _yes("Enter or replace all roles, aliases, optional number and note"):
        return
    print(", ".join(sorted(ROLES)))
    roles = input("Roles separated by commas > ").upper().split(",")
    aliases = input("Aliases separated by commas, optional > ").split(",")
    number = input("Confirmed public company number, optional > ").strip().upper()
    if _yes("Confirm these private relationships for this company"):
        chart.confirm_party(name, [r.strip() for r in roles],
                            [a.strip() for a in aliases if a.strip()], number or None)


def menu(app, context):
    chart = Chart(app, context)
    while True:
        revision, heads = chart.snapshot()
        print(f"\n{context.company.name} | Chart version {revision} | {len(heads)} heads")
        choice = input("I import, V view, A add, E edit, R archive, L link bank, P party, Q back > ").strip().lower()
        if choice == "q":
            return
        try:
            if choice == "i":
                _review(chart, chart.preview(local_bytes(input("Chart CSV or XLSX path > "))))
            elif choice == "a":
                _review(chart, chart.add(input("Code > "), input("Name > ")))
            elif choice == "v":
                for h in heads:
                    print(h.code, h.name, "BANK" if h.bank else h.kind, h.status if h.active else "ARCHIVED")
            elif choice in ("e","r"):
                code = input("Active head code > ").strip()
                h = next((h for h in heads if h.code == code and h.active), None)
                if not h:
                    print("No active head with that code.")
                    continue
                print(h.code, h.name, h.kind, h.status)
                if choice == "r":
                    if _yes("Archive this head"):
                        chart.archive(h.id, revision)
                else:
                    name = input("New name or Enter to keep > ").strip() or h.name
                    kind = _choice()
                    if _yes(f"Save {name} as {kind}"):
                        chart.edit(h.id, name, kind, revision)
            elif choice == "l":
                banks = [b for b in app.banks(context) if not b.linked_head and b.active]
                eligible = {h.code:h for h in heads if h.bank and h.postable}
                if not banks or not eligible:
                    print("Create a bank and confirm a BANK head first.")
                    continue
                for i, bank in enumerate(banks, 1):
                    print(i, bank.alias)
                for code,h in eligible.items():
                    print(code, h.name)
                selected = input("Bank number > ").strip()
                bank = next((b for i,b in enumerate(banks,1) if str(i)==selected), None)
                head = eligible.get(input("BANK head code > ").strip())
                if bank and head and _yes(f"Link {bank.alias} to {head.name}"):
                    app.link_bank(context, bank.id, head.id)
                    print("Linked.")
            elif choice == "p":
                _party(chart)
        except WorkspaceError as error:
            print(error)

