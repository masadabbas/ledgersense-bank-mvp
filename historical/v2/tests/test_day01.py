"""Foundation checks using shipped configuration and temporary fictional workspaces."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from ledgersense.settings import (
    CheckError, check_runtime, check_workspace, load_settings,
)


ROOT = Path(__file__).resolve().parents[1]


class FoundationChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ledgersense-test-")
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.config = self.workspace / "config"
        self.config.mkdir()
        self.accounts = json.loads((ROOT / "config/accounts.json").read_bytes())
        self.policy = json.loads((ROOT / "config/policy.json").read_bytes())
        self.write_config()

    def write_config(self):
        for name, value in (("accounts", self.accounts), ("policy", self.policy)):
            (self.config / f"{name}.json").write_text(
                json.dumps(value), encoding="utf-8"
            )

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "ledgersense", *args],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )

    def test_valid_config_and_exact_byte_hash(self):
        settings = load_settings(self.config)
        self.assertEqual(len(settings.accounts["accounts"]), 10)
        self.assertEqual(settings.policy["currency"], "PKR")
        hashes = [hashlib.sha256((self.config / name).read_bytes()).hexdigest()
                  for name in ("accounts.json", "policy.json")]
        expected = hashlib.sha256(":".join(hashes).encode("ascii")).hexdigest()
        self.assertEqual(settings.policy_hash, expected)
        with (self.config / "policy.json").open("a", encoding="utf-8") as output:
            output.write("\n")
        self.assertNotEqual(load_settings(self.config).policy_hash, expected)

    def test_safety_switches_require_literal_false(self):
        for key in ("auto_post", "auto_match", "tax_advice"):
            for value in (True, 0, "false", None):
                with self.subTest(key=key, value=value):
                    self.policy[key] = value
                    self.write_config()
                    with self.assertRaisesRegex(CheckError, "BAD_CONFIG"):
                        load_settings(self.config)
            self.policy[key] = False

    def test_invalid_policy_values(self):
        original = copy.deepcopy(self.policy)
        changes = [
            {"currency": "USD"}, {"version": ""}, {"max_rows": 0},
            {"max_file_bytes": -1}, {"max_rows": True}, {"lag_min": False},
            {"lag_max": 2.5}, {"lag_min": 46, "lag_max": 45},
            {"unexpected": "value"},
        ]
        for change in changes:
            with self.subTest(change=change):
                self.policy = original | change
                self.write_config()
                with self.assertRaises(CheckError):
                    load_settings(self.config)

    def test_missing_policy_key(self):
        del self.policy["auto_match"]
        self.write_config()
        with self.assertRaises(CheckError):
            load_settings(self.config)

    def test_chart_count_duplicates_and_reserved_codes(self):
        original = copy.deepcopy(self.accounts)
        variants = []
        chart = copy.deepcopy(original)
        chart["accounts"].pop()
        variants.append(chart)
        chart = copy.deepcopy(original)
        chart["accounts"][1]["code"] = chart["accounts"][0]["code"]
        variants.append(chart)
        for key in ("unresolved", "payable_demo"):
            chart = copy.deepcopy(original)
            chart[key] = chart["accounts"][0]["code"]
            variants.append(chart)
        chart = copy.deepcopy(original)
        chart["payable_demo"] = chart["unresolved"]
        variants.append(chart)
        for chart in variants:
            with self.subTest(chart=chart):
                self.accounts = chart
                self.write_config()
                with self.assertRaises(CheckError):
                    load_settings(self.config)

    def test_chart_identifiers_and_keywords(self):
        original = copy.deepcopy(self.accounts)
        for field, value in (
            ("code", "=123"), ("code", "é123"), ("code", "a" * 65),
            ("code", 5100), ("keywords", []), ("keywords", [""]),
            ("keywords", ["   "]), ("keywords", [123]), ("label", ""),
        ):
            with self.subTest(field=field, value=value):
                self.accounts = copy.deepcopy(original)
                self.accounts["accounts"][0][field] = value
                self.write_config()
                with self.assertRaises(CheckError):
                    load_settings(self.config)

    def test_text_codes_preserve_leading_zeros(self):
        self.accounts["accounts"][0]["code"] = "0010"
        self.write_config()
        self.assertEqual(load_settings(self.config).accounts["accounts"][0]["code"], "0010")

    def test_malformed_config_has_safe_errors(self):
        for raw in (b"{private-marker", b"\xff", b"[]", b"null",
                    b'{"version":"one","version":"two"}', b'{"max_rows":NaN}'):
            with self.subTest(raw=raw):
                (self.config / "policy.json").write_bytes(raw)
                with self.assertRaises(CheckError) as caught:
                    load_settings(self.config)
                self.assertNotIn(str(self.config), str(caught.exception))
                self.assertNotIn("private-marker", str(caught.exception))

    def test_missing_config_has_safe_error(self):
        with self.assertRaisesRegex(CheckError, "BAD_CONFIG") as caught:
            load_settings(self.workspace / "missing-private-marker")
        self.assertNotIn("private-marker", str(caught.exception))

    def test_workspace_probe_cleans_up_and_preserves_existing_files(self):
        marker = self.workspace / "fictional.txt"
        marker.write_text("keep", encoding="utf-8")
        before = set(self.workspace.iterdir())
        check_workspace(self.workspace)
        self.assertEqual(set(self.workspace.iterdir()), before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_workspace_failure_is_safe(self):
        with patch("ledgersense.settings.tempfile.TemporaryDirectory",
                   side_effect=PermissionError("private-marker")):
            with self.assertRaisesRegex(CheckError, "WORKSPACE_ERROR") as caught:
                check_workspace(self.workspace)
        self.assertNotIn("private-marker", str(caught.exception))

    def test_missing_workspace_not_created(self):
        missing = self.workspace / "missing"
        with self.assertRaises(CheckError):
            check_workspace(missing)
        self.assertFalse(missing.exists())

    def test_old_sqlite_refused(self):
        with patch("ledgersense.settings.sqlite3.sqlite_version_info", (3, 36, 0)):
            with self.assertRaisesRegex(CheckError, "RUNTIME_ERROR"):
                check_runtime()

    def test_wrong_python_refused(self):
        with patch("ledgersense.settings.sys.version_info", (3, 11, 9)):
            with self.assertRaisesRegex(CheckError, "RUNTIME_ERROR"):
                check_runtime()

    def test_32_bit_python_refused(self):
        with patch("ledgersense.settings.struct.calcsize", return_value=4):
            with self.assertRaisesRegex(CheckError, "RUNTIME_ERROR"):
                check_runtime()

    def test_tk_failure_is_safe(self):
        with patch("tkinter.Tcl", side_effect=RuntimeError("private-marker")):
            with self.assertRaisesRegex(CheckError, "RUNTIME_ERROR") as caught:
                check_runtime()
        self.assertNotIn("private-marker", str(caught.exception))

    def test_check_command_success_without_paths(self):
        result = self.cli("--check", "--config-dir", str(self.config),
                          "--workspace", str(self.workspace))
        self.assertEqual(result.returncode, 0, result.stderr)
        for text in ("CHECK OK", "Python 3.12", "SQLite", "Tcl/Tk", "Workspace writable"):
            self.assertIn(text, result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertNotIn(str(ROOT), result.stdout)
        self.assertNotIn(str(self.workspace), result.stdout)

    def test_bad_switch_command_fails_before_workspace_probe(self):
        self.policy["auto_post"] = True
        self.write_config()
        result = self.cli("--check", "--config-dir", str(self.config),
                          "--workspace", str(self.workspace / "missing"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("BAD_CONFIG", result.stderr)
        self.assertNotIn("WORKSPACE_ERROR", result.stderr)
        self.assertNotIn(str(self.workspace), result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_unknown_cli_argument_not_echoed(self):
        result = self.cli("--check", "--private-marker")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("private-marker", result.stderr)

    def test_import_has_no_file_or_workspace_io(self):
        script = """
from unittest.mock import patch
with patch('pathlib.Path.open', side_effect=AssertionError('file IO')), \
     patch('tempfile.TemporaryDirectory', side_effect=AssertionError('workspace IO')), \
     patch('sqlite3.connect', side_effect=AssertionError('database IO')):
    import ledgersense.settings
    import ledgersense.__main__
"""
        result = subprocess.run([sys.executable, "-c", script], cwd=ROOT,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
