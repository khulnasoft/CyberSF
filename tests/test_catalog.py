import unittest

from cybersf.core.catalog import (
    categories,
    filtered,
    load_catalog,
    matches,
    parse_command,
)


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()

    def test_load_and_size(self):
        self.assertGreaterEqual(len(self.catalog), 300)

    def test_default_status_is_active(self):
        active = filtered(self.catalog)
        self.assertTrue(active)
        self.assertTrue(all(e.get("status") == "active" for e in active))

    def test_all_includes_excluded_and_duplicate(self):
        all_entries = filtered(self.catalog, status="all")
        statuses = {e["status"] for e in all_entries}
        self.assertIn("excluded", statuses)
        self.assertIn("duplicate", statuses)
        self.assertGreater(len(all_entries), len(filtered(self.catalog)))

    def test_query_and_category_filters(self):
        results = filtered(self.catalog, query="sqlmap", status="all")
        self.assertTrue(any(e["id"] == "sqlmap" for e in results))
        wireless = filtered(self.catalog, category="wireless")
        self.assertTrue(wireless)
        self.assertTrue(any("wireless" in e["categories"] for e in wireless))

    def test_matches_query_fields(self):
        entry = self.catalog["sqlmap"]
        self.assertTrue(matches(entry, "SQLMAP", None))
        self.assertTrue(matches(entry, "", "web_application"))
        self.assertFalse(matches(entry, "", "wireless"))

    def test_categories_sorted_unique(self):
        cats = categories(self.catalog)
        self.assertEqual(cats, sorted(set(cats)))

    def test_parse_command(self):
        self.assertEqual(parse_command("/status review"), ("status", "review"))
        self.assertEqual(
            parse_command("/category web_application"), ("category", "web_application")
        )
        self.assertEqual(parse_command("/reset"), ("reset", ""))
        self.assertIsNone(parse_command("nmap"))


if __name__ == "__main__":
    unittest.main()
