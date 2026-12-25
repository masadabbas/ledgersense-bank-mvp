"""Run with python -m ledgersense --check."""
import argparse
import sys

from .settings import CheckError, check_runtime, check_workspace, load_settings


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes invalid arguments, which may contain private paths.
        self.exit(2, "BAD_ARGUMENT: Check command options with --help and retry.\n")


def main(argv=None):
    parser = SafeParser(prog="ledgersense", description="LedgerSense local startup checks.")
    parser.add_argument("--check", action="store_true", help="validate foundation readiness")
    parser.add_argument("--config-dir", help="directory containing both configuration files")
    parser.add_argument("--workspace", help="existing local directory for a temporary write probe")
    args = parser.parse_args(argv)
    if not args.check:
        parser.print_help()
        return 0
    try:
        settings = load_settings(args.config_dir)
        versions = check_runtime()
        check_workspace(args.workspace)
    except CheckError as error:
        print(str(error), file=sys.stderr)
        return 1
    print("CHECK OK - foundation readiness")
    print(f"Python {versions['python']} (64-bit)")
    print(f"SQLite {versions['sqlite']}")
    print(f"Tcl/Tk {versions['tcl']} / {versions['tk']} (bindings)")
    print(f"Configuration valid: {len(settings.accounts['accounts'])} expense accounts; PKR")
    print("Automatic posting, automatic matching and tax advice: disabled")
    print("Workspace writable; temporary probe cleaned up")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
