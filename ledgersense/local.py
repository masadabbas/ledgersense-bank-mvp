"""Local accountant console. Passwords are never accepted as command arguments."""
import argparse
from getpass import getpass, GetPassWarning
import os
from pathlib import Path
import sys
import tempfile
import warnings

from .workspace import Workspace, WorkspaceError
from .chart_menu import menu
from .statement_menu import menu as statement_menu
from .journal_menu import menu as journal_menu


def secret(prompt):
    if not sys.stdin.isatty():
        raise WorkspaceError("Use an interactive terminal for password entry.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        try:
            return getpass(prompt)
        except GetPassWarning:
            raise WorkspaceError("Hidden input unavailable. Use a local terminal.") from None


def run(app):
    print("LedgerSense  |  UK  |  GBP  |  Local accountant")
    signed_in = False
    current = None
    try:
        while True:
            try:
                if not signed_in:
                    if app.configured():
                        app.login(secret("Password: "))
                    else:
                        password = secret("Choose a password (12 to 256 characters): ")
                        try:
                            if password != secret("Confirm password: "):
                                print("Passwords differ. Try again.")
                                continue
                            app.setup(password)
                        finally:
                            del password
                    signed_in = True
                if current is None:
                    companies = app.companies()
                    print("\nCompanies")
                    for i, c in enumerate(companies, 1):
                        print(f"{i}. {c.name}  |  {c.id[:8]}  |  {c.currency}  |  Fiscal start {c.fiscal_start}")
                    choice = input("Number to open, N new, L logout, Q quit > ").strip().lower()
                    if choice == "n":
                        app.create_company(input("Company name: "), "GBP", input("Fiscal start YYYY-MM-DD: "))
                        continue
                    if choice in {str(i) for i in range(1, len(companies)+1)}:
                        current = app.open_company(companies[int(choice)-1].id)
                        continue
                else:
                    c = current.company
                    banks = app.banks(current)
                    print(f"\n{c.name}  |  {c.id[:8]}  |  GBP  |  Cash basis")
                    for bank in banks:
                        print(f"  {bank.alias}  |  {bank.currency}  |  "
                              f"{'Linked' if bank.linked_head else 'Awaiting chart link'}")
                    if not banks:
                        print("No bank accounts yet.")
                    choice = input("B add bank, C chart, T statements, J journals, S switch company, L logout, Q quit > ").strip().lower()
                    if choice == "j":
                        journal_menu(app, current)
                        continue
                    if choice == "t":
                        statement_menu(app, current)
                        continue
                    if choice == "c":
                        menu(app, current)
                        continue
                    if choice == "b":
                        app.create_bank(current, input("Bank alias: "))
                        continue
                    if choice == "s":
                        app.close_company()
                        current = None
                        continue
                if choice == "q":
                    return
                if choice == "l":
                    app.logout()
                    current = None
                    signed_in = False
                    print("Signed out.")
                else:
                    print("Select a listed option.")
            except WorkspaceError as error:
                if not signed_in or str(error).startswith(("SIGNED_OUT", "STORAGE_ERROR", "BAD_VERSION")):
                    raise
                print(error)
                if current is not None:
                    app.close_company()
                    current = None
    finally:
        app.logout()


def main():
    parser = argparse.ArgumentParser(description="LedgerSense local UK accountant")
    parser.add_argument("--temporary", action="store_true", help="use a disposable practice workspace")
    args = parser.parse_args()
    try:
        if args.temporary:
            print("Practice mode. Nothing will be saved after exit.")
            with tempfile.TemporaryDirectory() as folder:
                run(Workspace(folder))
        else:
            base = os.environ.get("LOCALAPPDATA")
            if not base or not Path(base).is_absolute():
                raise WorkspaceError("Local application folder unavailable.")
            run(Workspace(Path(base) / "LedgerSense" / "v3.1" / "uk-gbp"))
    except (EOFError, KeyboardInterrupt):
        print("Session closed.")
    except WorkspaceError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())



