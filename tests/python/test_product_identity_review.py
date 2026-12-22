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

    def test_gtin_canonicalization(self):
        from affiliate_automation.studio.product_identity_review import canonical_gtin
        self.assertEqual(canonical_gtin("036000291452"), "00036000291452")
        self.assertEqual(canonical_gtin("0036000291452"), "00036000291452")
        self.assertEqual(canonical_gtin("4006381333931"), "04006381333931")
        self.assertEqual(canonical_gtin("96385074"), "00000096385074")

    def test_invalid_gtin_rejected(self):
        from affiliate_automation.studio.product_identity_review import canonical_gtin
        for value in ("036000291453", "00000000", "123", " 036000291452",
                      "０３６０００２９１４５２", 36000291452, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                canonical_gtin(value)

    def test_variant_differences_and_unknowns(self):
        from affiliate_automation.studio.product_identity_review import compare_variants
        result = compare_variants(
            dict(brand="ACME", voltage="110V", capacity="4L", pack_quantity="1"),
            dict(brand="acme", voltage="220V", capacity="5L", pack_quantity="2"))
        self.assertEqual(result["matching"], ["brand"])
        self.assertEqual(result["different"], ["capacity", "voltage", "pack_quantity"])
        self.assertIn("mpn", result["unknown"])
        self.assertEqual(result["equivalence"], "UNKNOWN")
        self.assertFalse(result["automatic_merge"])

    def test_variant_matching_is_not_proof(self):
        from affiliate_automation.studio.product_identity_review import compare_variants
        result = compare_variants(dict(mpn="A-1"), dict(mpn="A-1"))
        self.assertEqual(result["status"], "INSUFFICIENT_PROOF")
        self.assertEqual(result["matching"], ["mpn"])
        with self.assertRaises(ValueError):
            compare_variants(dict(voltage=110), {})
        with self.assertRaises(ValueError):
            compare_variants(dict(unrecognized="x"), {})

    def test_identity_observation_evidence_gates(self):
        import tempfile
        from pathlib import Path
        from affiliate_automation.studio.store import Store
        from affiliate_automation.studio.research.evidence import acquire, reference
        from affiliate_automation.studio.product_identity_review import link_identity_observation
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "identity.sqlite3")
            try:
                evidence = acquire(store, dict(url="https://amazon.com.br/example",
                    excerpt="Fixture GTIN 036000291452",
                    observed_at="2026-12-01T00:00:00Z",
                    valid_until="2027-01-01T00:00:00Z"), "Amazon", "manual")
                observation = dict(field="gtin", value="036000291452",
                                   reference=reference("research_evidence", evidence))
                instant = "2026-12-22T00:00:00Z"
                result = link_identity_observation(store, observation, instant)
                self.assertEqual(result["normalized_value"], "00036000291452")
                self.assertFalse(result["identity_verified"])
                self.assertFalse(result["automatic_merge"])
                with self.assertRaises(ValueError):
                    link_identity_observation(store, dict(observation, value="96385074"), instant)
                with self.assertRaises(ValueError):
                    link_identity_observation(store, observation, "2027-01-02T00:00:00Z")
                with self.assertRaises(ValueError):
                    link_identity_observation(store, dict(observation,
                        reference=dict(observation["reference"], hash="invalid")), instant)
            finally:
                store.close()
