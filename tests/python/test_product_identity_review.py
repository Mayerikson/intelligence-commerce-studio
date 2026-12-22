import unittest
from affiliate_automation.studio.product_identity_review import identity_review


class ProductIdentityReviewTests(unittest.TestCase):
    def test_whitespace_case_unicode_collision_is_advisory(self):
        rows = [dict(id="B", name="  CAFÉ   500g ", category="food"),
                dict(id="A", name="Cafe\u0301 500g", category="food")]
        result = identity_review(rows)
        self.assertEqual(result["candidates"][0]["product_ids"], ["A", "B"])
        self.assertEqual(result["candidates"][0]["equivalence"], "UNKNOWN")
        self.assertFalse(result["automatic_merge"])
        self.assertEqual(result, identity_review(list(reversed(rows))))

    def test_variants_categories_and_repeated_ids_not_grouped(self):
        rows = [dict(id="A", name="Air fryer 4L", category="home"),
                dict(id="B", name="Air fryer 5L", category="home"),
                dict(id="C", name="Air fryer 4L", category="other"),
                dict(id="A", name="Air fryer 4L", category="home")]
        self.assertEqual(identity_review(rows)["candidates"], [])

    def test_studio_review_preserves_catalog(self):
        import tempfile
        from pathlib import Path
        from affiliate_automation.studio.store import Store
        from affiliate_automation.studio.service import Studio
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "identity.sqlite3")
            try:
                store.put("product", "P-A", dict(name="Café 500g", category="food"), 0)
                store.put("product", "P-B", dict(name="CAFÉ  500g", category="food"), 0)
                before = store.list("product")
                result = Studio(store).product_identity_review()
                self.assertEqual(result["candidates"][0]["product_ids"], ["P-A", "P-B"])
                self.assertEqual(store.list("product"), before)
            finally:
                store.close()
