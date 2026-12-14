import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEEP_CATALOG = ROOT / "cybersf" / "data" / "tools_catalog.deep.json"


def run_catalog(*args):
    return subprocess.run(
        [sys.executable, "-m", "cybersf", "catalog", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )


class CatalogCliTests(unittest.TestCase):
    def test_ids_output(self):
        result = run_catalog("--query", "sqlmap", "--format", "ids")
        ids = result.stdout.split()
        self.assertIn("sqlmap", ids)
        self.assertIn("termux-lazysqlmap", ids)
        self.assertFalse(result.stderr)

    def test_json_output_is_machine_readable(self):
        result = run_catalog("--query", "sqlmap", "--format", "json")
        entries = json.loads(result.stdout)
        self.assertEqual([e["id"] for e in entries], ["sqlmap", "termux-lazysqlmap"])
        self.assertTrue(all(e["status"] == "active" for e in entries))

    def test_status_all_includes_excluded(self):
        result = run_catalog("--status", "all", "--query", "spammer", "--format", "ids")
        ids = result.stdout.split()
        self.assertIn("Email-Spammer", ids)
        self.assertIn("Spammer-Grab", ids)

    def test_category_and_limit(self):
        result = run_catalog(
            "--category", "wireless", "--format", "ids", "--limit", "3"
        )
        self.assertEqual(len(result.stdout.split()), 3)

    def test_catalog_override(self):
        result = run_catalog(
            "--catalog",
            str(DEEP_CATALOG),
            "--query",
            "wifite2",
            "--format",
            "json",
        )
        entries = json.loads(result.stdout)
        self.assertEqual(entries[0]["version"], "2.2.5")
        self.assertIn("version_verified", entries[0]["flags"])

    def test_table_output_with_limit(self):
        result = run_catalog("--query", "sqlmap", "--limit", "2")
        self.assertIn("sqlmap", result.stdout)


if __name__ == "__main__":
    unittest.main()
