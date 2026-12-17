"""Contract tests for the evidence-first content engine."""
import unittest

from affiliate_automation.content_engine import ClaimEvidence, ContentBrief, ContentEngine, evaluate_content_package


def evidence():
    return ClaimEvidence(
        evidence_id="EV-001",
        fact="O organizador possui três compartimentos.",
        source_url="https://seller.example.org/item/123",
        observed_at="2026-12-15T12:00:00Z",
        limitation="Informação declarada pelo vendedor; não houve teste independente.",
    )


def brief(**changes):
    data = dict(
        product_id="P-001",
        product_name="Organizador doméstico",
        audience="Pessoas que desejam organizar espaços pequenos",
        problem="Falta de espaço para guardar pequenos objetos",
        objective="Ajudar a comparar características antes da compra",
        channel="Instagram",
        evidence=(evidence(),),
        affiliate_url="https://shop.example.org/affiliate/123",
    )
    data.update(changes)
    return ContentBrief(**data)


class ContentEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = ContentEngine()

    def test_generates_deterministic_reviewable_package(self):
        first = self.engine.generate(brief())
        second = self.engine.generate(brief())
        self.assertEqual(first.content_hash, second.content_hash)
        self.assertEqual(first.status, "draft")
        self.assertTrue(first.requires_human_review)
        self.assertEqual(len(first.hooks), 3)
        self.assertEqual([scene.order for scene in first.scenes], [1, 2, 3, 4, 5])
        self.assertIn("EV-001", first.scenes[2].evidence_ids)
        self.assertIn("HUMAN_FACT_CHECK_REQUIRED", first.quality_gates)
        self.assertIn(first.affiliate_disclosure, first.caption)
        self.assertIn(first.affiliate_disclosure, first.scenes[-1].voice_over)

    def test_missing_evidence_never_creates_product_claims(self):
        package = self.engine.generate(brief(evidence=()))
        self.assertIn("BLOCKED_NO_PRODUCT_EVIDENCE", package.quality_gates)
        self.assertIn("não apresenta alegações", package.script)
        self.assertNotIn("três compartimentos", package.script)

    def test_missing_affiliate_url_is_a_blocking_gate(self):
        package = self.engine.generate(brief(affiliate_url=None))
        self.assertIn("BLOCKED_AFFILIATE_URL_MISSING", package.quality_gates)
        self.assertNotIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", package.quality_gates)

    def test_present_affiliate_url_is_not_mistaken_for_verified_destination(self):
        package = self.engine.generate(brief())
        evaluation = evaluate_content_package(package)
        self.assertEqual(evaluation.status, "BLOCKED")
        self.assertIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", evaluation.blockers)
        self.assertIn(("affiliate_destination", "NOT_VERIFIED"), evaluation.checks)

    def test_verified_destination_can_pass_structural_release_gate(self):
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        evaluation = evaluate_content_package(package)
        self.assertEqual(evaluation.status, "REVIEWABLE")
        self.assertNotIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", evaluation.blockers)
        self.assertIn(("affiliate_destination", "PASS"), evaluation.checks)

    def test_evaluator_detects_missing_evidence_traceability(self):
        from dataclasses import replace
        package = self.engine.generate(brief())
        broken = replace(package, script=package.script.replace("O organizador possui três compartimentos.", ""))
        evaluation = evaluate_content_package(broken)
        self.assertIn("BLOCKED_EVIDENCE_NOT_RENDERED:EV-001", evaluation.blockers)

    def test_evaluator_detects_missing_affiliate_disclosure(self):
        from dataclasses import replace
        package = self.engine.generate(brief())
        broken_scene = replace(package.scenes[-1], voice_over="Confira os detalhes.")
        broken = replace(package, scenes=package.scenes[:-1] + (broken_scene,), caption="Legenda sem divulgação.")
        evaluation = evaluate_content_package(broken)
        self.assertIn("BLOCKED_AFFILIATE_DISCLOSURE_MISSING", evaluation.blockers)

    def test_external_evidence_requires_https_and_timestamp(self):
        with self.assertRaises(ValueError):
            evidence_bad = ClaimEvidence(
                evidence_id="EV-BAD", fact="Fato", source_url="http://example.org",
                observed_at="2026-12-15T12:00:00Z", limitation="Limitação",
            )

    def test_rejects_duplicate_evidence_ids_and_unsupported_channel(self):
        item = evidence()
        with self.assertRaises(ValueError):
            brief(evidence=(item, item))
        with self.assertRaises(ValueError):
            brief(channel="Unknown")

    def test_new_version_changes_package_identity(self):
        one = self.engine.generate(brief(), version=1)
        two = self.engine.generate(brief(), version=2)
        self.assertNotEqual(one.content_id, two.content_id)
        self.assertNotEqual(one.content_hash, two.content_hash)


if __name__ == "__main__":
    unittest.main()
