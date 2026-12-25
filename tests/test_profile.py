import subprocess
import sys
import unittest
from pathlib import Path

from ledgersense.profile import load_profile

ROOT = Path(__file__).resolve().parents[1]


class ProfileTests(unittest.TestCase):
    def test_uk_gbp(self):
        profile = load_profile("uk-gbp")
        self.assertEqual((profile.region, profile.currency, profile.minor_unit), ("UK", "GBP", "pence"))
        self.assertEqual(profile.platform, "windows-desktop")
        self.assertTrue(profile.multiple_banks)
        self.assertFalse(profile.auto_post)
        self.assertFalse(profile.live_lookup)

    def test_invalid_profile(self):
        for name in ("", None, "unknown", "pk-pkr", "uk-gbp ", "uk-usd"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                load_profile(name)

    def test_legacy_currency_rejected(self):
        with self.assertRaises(ValueError):
            load_profile("uk-gbp").validate_currency("PKR")
        load_profile("uk-gbp").validate_currency("GBP")

    def test_entry_point(self):
        for args, expected in ((["--profile", "uk-gbp"], 0), ([], 2),
                               (["--profile", "pk-pkr", "--profile", "uk-gbp"], 2),
                               (["--profile", "uk-gbp", "--profile", "pk-pkr"], 2),
                               (["--profile", "private-invalid"], 2)):
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, "-m", "ledgersense", "--check", *args],
                                        cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected)
                self.assertNotIn("private-invalid", result.stderr)
                if not expected:
                    self.assertIn("GBP", result.stdout)
                    self.assertIn("SQLite", result.stdout)

