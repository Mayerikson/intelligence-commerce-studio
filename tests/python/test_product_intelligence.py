"""Product Intelligence model, score and commission calculation contracts."""
import unittest
from decimal import Decimal

from affiliate_automation.product_intelligence import (
    CommissionEstimate, CriterionObservation, Decision, Eligibility,
    ProductCandidate, ProductEvidence, ProductScorer, ScoreCriterion,
    estimate_gross_commission,
)


def evidence(field="price"):
    return ProductEvidence(
        evidence_id=f"EV-{field}", field_name=field, source="Official seller listing",
        source_url="https://seller.example.org/item/123",
        observed_at="2026-12-15T12:00:00Z",
        excerpt_or_value="Captured value", limitation="Seller-declared; not independently verified.",
    )


def candidate(**changes):
    data = dict(
        product_id="P-001", product_name="Organizador", marketplace="Marketplace A",
        listing_url="https://seller.example.org/item/123",
        price_brl=Decimal("49.90"), price_observed_at="2026-12-15T12:00:00Z",
        commission_percent=Decimal("8.5"), commission_source="Official affiliate panel",
        eligibility=Eligibility.ELIGIBLE, media_rights_notes="Official product images permitted by program terms.",
        evidence=(evidence(),),
    )
    data.update(changes)
    return ProductCandidate(**data)


class ProductIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.scorer = ProductScorer(
            (ScoreCriterion("utility", Decimal("3")),
             ScoreCriterion("demonstrability", Decimal("2")),
             ScoreCriterion("price", Decimal("1"))),
            shortlist_threshold=Decimal("4"),
        )

    def test_score_is_weighted_and_coverage_is_explicit(self):
        product = candidate(evidence=(evidence("utility"), evidence("demonstrability"), evidence("price")))
        observations = (
            CriterionObservation("utility", Decimal("5"), ("EV-utility",)),
            CriterionObservation("demonstrability", Decimal("4"), ("EV-demonstrability",)),
            CriterionObservation("price", Decimal("3"), ("EV-price",)),
        )
        result = self.scorer.assess(product, observations)
        self.assertEqual(result.score, Decimal("4.33"))
        self.assertEqual(result.coverage, Decimal("1.0000"))
        self.assertEqual(result.decision, Decision.SHORTLIST)

    def test_missing_observation_reduces_coverage_and_holds(self):
        product = candidate(evidence=(evidence("utility"),))
        result = self.scorer.assess(product, (
            CriterionObservation("utility", Decimal("5"), ("EV-utility",)),
        ))
        self.assertEqual(result.coverage, Decimal("0.5000"))
        self.assertEqual(result.missing_criteria, ("demonstrability", "price"))
        self.assertEqual(result.decision, Decision.HOLD)

    def test_unknown_eligibility_or_commission_blocks_shortlist(self):
        product = candidate(eligibility=Eligibility.UNKNOWN, commission_percent=None,
                            commission_source=None,
                            evidence=(evidence("utility"), evidence("demonstrability"),
                                      evidence("price")))
        result = self.scorer.assess(product, (
            CriterionObservation("utility", Decimal("5"), ("EV-utility",)),
            CriterionObservation("demonstrability", Decimal("5"), ("EV-demonstrability",)),
            CriterionObservation("price", Decimal("5"), ("EV-price",)),
        ))
        self.assertEqual(result.decision, Decision.HOLD)
        self.assertIn("AFFILIATE_ELIGIBILITY_UNKNOWN", result.blocking_gates)
        self.assertIn("COMMISSION_UNKNOWN", result.blocking_gates)

    def test_ineligible_candidate_is_rejected(self):
        product = candidate(eligibility=Eligibility.INELIGIBLE)
        result = self.scorer.assess(product, ())
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertIn("AFFILIATE_PROGRAM_INELIGIBLE", result.blocking_gates)

    def test_score_requires_existing_evidence(self):
        with self.assertRaises(ValueError):
            CriterionObservation("utility", Decimal("5"))
        with self.assertRaises(ValueError):
            self.scorer.assess(candidate(), (
                CriterionObservation("utility", Decimal("5"), ("EV-NOT-FOUND",)),
            ))

    def test_score_rejects_evidence_from_a_different_criterion(self):
        product = candidate(evidence=(evidence("price"),))
        with self.assertRaisesRegex(ValueError, "outro critério"):
            self.scorer.assess(product, (
                CriterionObservation("utility", Decimal("5"), ("EV-price",)),
            ))

    def test_commission_uses_exact_supplied_price_base_and_rate(self):
        result = estimate_gross_commission(Decimal("49.90"), Decimal("8.5"))
        self.assertEqual(result, CommissionEstimate(
            Decimal("49.90"), Decimal("8.5"), Decimal("4.24")
        ))

    def test_naive_timestamps_are_rejected(self):
        with self.assertRaises(ValueError):
            ProductEvidence(
                evidence_id="EV-NAIVE", field_name="price", source="Listing",
                source_url="https://seller.example.org/item/123",
                observed_at="2026-12-15T12:00:00",
                excerpt_or_value="49.90", limitation="Seller-declared",
            )
        with self.assertRaises(ValueError):
            candidate(price_observed_at="2026-12-15T12:00:00")

    def test_zero_price_and_non_integer_review_count_are_blocked(self):
        product = candidate(price_brl=Decimal("0"),
                            evidence=(evidence("utility"), evidence("demonstrability"),
                                      evidence("price")))
        result = self.scorer.assess(product, (
            CriterionObservation("utility", Decimal("5"), ("EV-utility",)),
            CriterionObservation("demonstrability", Decimal("5"), ("EV-demonstrability",)),
            CriterionObservation("price", Decimal("5"), ("EV-price",)),
        ))
        self.assertEqual(result.decision, Decision.HOLD)
        self.assertIn("PRICE_NOT_POSITIVE", result.blocking_gates)
        with self.assertRaises(ValueError):
            candidate(review_count=True)

    def test_zero_commission_blocks_shortlist(self):
        product = candidate(commission_percent=Decimal("0"),
                            evidence=(evidence("utility"), evidence("demonstrability"),
                                      evidence("price")))
        result = self.scorer.assess(product, (
            CriterionObservation("utility", Decimal("5"), ("EV-utility",)),
            CriterionObservation("demonstrability", Decimal("5"), ("EV-demonstrability",)),
            CriterionObservation("price", Decimal("5"), ("EV-price",)),
        ))
        self.assertEqual(result.decision, Decision.HOLD)
        self.assertIn("COMMISSION_NOT_POSITIVE", result.blocking_gates)

    def test_rejects_non_https_listing_and_out_of_range_rating(self):
        with self.assertRaises(ValueError):
            candidate(listing_url="http://seller.example.org/item")
        with self.assertRaises(ValueError):
            candidate(rating=Decimal("6"), review_observed_at="2026-12-15T12:00:00Z")


if __name__ == "__main__":
    unittest.main()
