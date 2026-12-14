import unittest
from pathlib import Path

from cybersf.core.catalog import filtered, load_catalog

DEEP_CATALOG = (
    Path(__file__).resolve().parents[1] / "cybersf" / "data" / "tools_catalog.deep.json"
)


class DeepCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(DEEP_CATALOG)

    def test_size_and_statuses(self):
        self.assertEqual(len(self.catalog), 371)
        self.assertEqual(len(filtered(self.catalog)), 352)
        self.assertEqual(len(filtered(self.catalog, status="review")), 14)

    def test_versions_filled_from_github_releases(self):
        self.assertEqual(self.catalog["wifite2"]["version"], "2.2.5")
        self.assertEqual(self.catalog["netattack2"]["version"], "1.0")
        for tool_id in ("wifite2", "netattack2"):
            self.assertEqual(self.catalog[tool_id]["version_source"], "github_release")
            self.assertIn("version_verified", self.catalog[tool_id]["flags"])

    def test_superseded_variants_are_review(self):
        for tool_id, canonical in (("wifite", "wifite2"), ("netattack", "netattack2")):
            entry = self.catalog[tool_id]
            self.assertEqual(entry["status"], "review")
            self.assertEqual(entry["superseded_by"], canonical)
            self.assertIn("superseded", entry["flags"])

    def test_verified_repo_metadata(self):
        entry = self.catalog["wifite2"]
        self.assertEqual(entry["repo_meta"]["full_name"], "derv82/wifite2")
        self.assertEqual(entry["repo_meta"]["license"], "GPL-2.0")
        self.assertIn("verified_repo", entry["flags"])
        self.assertIn("stale", self.catalog["wifite"]["flags"])


if __name__ == "__main__":
    unittest.main()
