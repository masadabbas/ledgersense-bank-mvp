"""Check the local runtime without touching any company files."""
import argparse
import sqlite3
import sys
from contextlib import closing

from .profile import load_profile


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--check", required=True, action="store_true")
    parser.add_argument("--profile", required=True, action="append")
    args = parser.parse_args(argv)
    if len(args.profile) != 1:
        parser.error("Select exactly one profile.")
    try:
        profile = load_profile(args.profile[0])
    except ValueError as error:
        parser.error(str(error))

    if sys.version_info < (3, 12) or sys.maxsize <= 2**32:
        print("Use 64-bit Python 3.12 or newer.", file=sys.stderr)
        return 1
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys = ON")
        if db.execute("PRAGMA foreign_keys").fetchone() != (1,):
            print("SQLite foreign keys unavailable.", file=sys.stderr)
            return 1
    print(f"CHECK OK | Python {sys.version.split()[0]} | SQLite {sqlite3.sqlite_version}")
    print(f"{profile.region} | {profile.currency} | {profile.minor_unit} | {profile.platform}")
    print(f"Multiple banks: {profile.multiple_banks} | Auto-post: {profile.auto_post} | Live lookup: {profile.live_lookup}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

