"""Explicit startup checks; importing this module performs no application I/O."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import struct
import sys
import tempfile


class CheckError(Exception):
    """An actionable, public error containing no input values or paths."""


@dataclass(frozen=True)
class Settings:
    accounts: dict
    policy: dict
    policy_hash: str


def _bad_config():
    return CheckError(
        "BAD_CONFIG: Check the account chart and pilot policy against the supplied "
        "configuration. All three safety switches must be false."
    )


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("nonstandard JSON constant")


def _decode(raw):
    # Decode UTF-8 explicitly: JSON's automatic UTF-16/32 detection is unnecessary.
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                       parse_constant=_reject_constant)
    if not isinstance(value, dict):
        raise ValueError("expected object")
    return value


def _text(value):
    return (isinstance(value, str) and bool(value.strip())
            and all(ord(char) >= 32 and not 127 <= ord(char) <= 159 for char in value))


def _identifier(value):
    return (isinstance(value, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value) is not None)


def _validate_accounts(chart):
    if set(chart) != {"accounts", "unresolved", "payable_demo"}:
        raise _bad_config()
    accounts = chart["accounts"]
    if not isinstance(accounts, list) or len(accounts) != 10:
        raise _bad_config()
    codes = []
    for account in accounts:
        if not isinstance(account, dict) or set(account) != {
            "code", "label", "description", "examples", "keywords"
        }:
            raise _bad_config()
        if (not _identifier(account["code"]) or not _text(account["label"])
                or not _text(account["description"])):
            raise _bad_config()
        for field in ("examples", "keywords"):
            values = account[field]
            if not isinstance(values, list) or not values or not all(map(_text, values)):
                raise _bad_config()
        codes.append(account["code"])
    codes.extend((chart["unresolved"], chart["payable_demo"]))
    if not all(map(_identifier, codes)) or len(set(codes)) != 12:
        raise _bad_config()


def _validate_policy(policy):
    if set(policy) != {
        "version", "currency", "lag_min", "lag_max", "auto_post", "auto_match",
        "tax_advice", "max_file_bytes", "max_rows",
    }:
        raise _bad_config()
    if not _text(policy["version"]) or policy["currency"] != "PKR":
        raise _bad_config()
    if any(policy[key] is not False for key in ("auto_post", "auto_match", "tax_advice")):
        raise _bad_config()
    # bool is an int subclass, but is not a valid limit or day count.
    if any(type(policy[key]) is not int
           for key in ("lag_min", "lag_max", "max_file_bytes", "max_rows")):
        raise _bad_config()
    if (policy["lag_min"] > policy["lag_max"]
            or policy["max_file_bytes"] <= 0 or policy["max_rows"] <= 0):
        raise _bad_config()


def load_settings(config_dir=None):
    """Read each config once and hash its exact bytes in accounts:policy order."""
    directory = (Path(config_dir) if config_dir is not None
                 else Path(__file__).resolve().parents[1] / "config")
    try:
        account_bytes = (directory / "accounts.json").read_bytes()
        policy_bytes = (directory / "policy.json").read_bytes()
        accounts = _decode(account_bytes)
        policy = _decode(policy_bytes)
    except (OSError, ValueError, RecursionError):
        raise _bad_config() from None
    _validate_accounts(accounts)
    _validate_policy(policy)
    hashes = (hashlib.sha256(raw).hexdigest() for raw in (account_bytes, policy_bytes))
    policy_hash = hashlib.sha256(":".join(hashes).encode("ascii")).hexdigest()
    return Settings(accounts, policy, policy_hash)


def check_runtime():
    """Check the pilot interpreter, STRICT-table support and Tcl/Tk bindings."""
    if sys.version_info[:2] != (3, 12) or struct.calcsize("P") != 8:
        raise CheckError("RUNTIME_ERROR: Use 64-bit Python 3.12 with Tcl/Tk installed.")
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise CheckError("RUNTIME_ERROR: Use a Python build with SQLite 3.37 or newer.")
    try:
        import tkinter
    except ImportError:
        raise CheckError("RUNTIME_ERROR: Install Python's Tcl/Tk component and retry.") from None
    try:
        interpreter = tkinter.Tcl()
        tcl_version = str(interpreter.call("info", "patchlevel"))
    except (tkinter.TclError, RuntimeError, OSError):
        raise CheckError("RUNTIME_ERROR: Repair Python's Tcl/Tk component and retry.") from None
    return {
        "python": ".".join(map(str, sys.version_info[:3])),
        "sqlite": sqlite3.sqlite_version,
        "tcl": tcl_version,
        "tk": str(tkinter.TkVersion),
    }


def check_workspace(workspace=None):
    """Probe a unique temporary child, preserving all pre-existing workspace files.

    An explicit workspace must already exist. Without one, use the OS temporary
    directory. Only the temporary directory created by this call is cleaned up.
    """
    try:
        with tempfile.TemporaryDirectory(prefix="ledgersense-check-", dir=workspace) as name:
            probe = Path(name) / "probe.tmp"
            with probe.open("xb") as output:
                output.write(b"LedgerSense workspace check")
            renamed = probe.with_name("probe.ok")
            probe.replace(renamed)
            if renamed.read_bytes() != b"LedgerSense workspace check":
                raise OSError("probe mismatch")
    except (OSError, ValueError):
        raise CheckError(
            "WORKSPACE_ERROR: Choose an existing writable local workspace and retry."
        ) from None
