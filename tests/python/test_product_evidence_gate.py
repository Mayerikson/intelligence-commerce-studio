"""Regression tests for the deterministic nine-field commercial evidence gate."""
import unittest
from datetime import datetime, timedelta, timezone

from affiliate_automation.studio.product_evidence_gate import (
    REQUIRED_FIELDS,
    evaluate_source_readiness,
)


class ProductEvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 17, 15, 0, tzinfo=timezone.utc)

    def observation(self, field, **overrides):
        payload_hash = "a" * 64
        field_index = REQUIRED_FIELDS.index(field) + 1
        evidence_id = "PE-" + format(field_index, "032x")
        item = {
            "evidence_id": evidence_id,
            "source_id": "ML01",
            "field_name": field,
            "source_type": {
                "product_identity": "official_marketplace_listing",
                "variant": "official_marketplace_listing",
                "resolved_listing_url": "official_marketplace_listing",
                "price_brl": "official_marketplace_listing",
                "seller": "seller_policy_or_profile",
                "commission_percent": "official_affiliate_dashboard",
                "affiliate_program_eligibility": "official_program_terms",
                "channel_eligibility": "official_program_terms",
                "media_rights": "rights_holder_permission",
            }[field],
            "observed_at": (self.now - timedelta(hours=1)).isoformat(),
            "valid_until": (self.now + timedelta(days=7)).isoformat(),
            "payload_sha256": payload_hash,
            "freshness_status": "CURRENT",
            "conflict_status": "NO_CONFLICT_DETECTED",
            "verification_status": "VERIFIED",
            "review": {
                "review_id": "PR-" + format(field_index, "032x"),
                "decision": "VERIFIED",
                "evidence_id": evidence_id,
                "source_id": "ML01",
                "evidence_sha256": payload_hash,
                "reviewer_ref": "owner:" + ("d" * 20),
                "reviewer_note": "Conferido com a fonte oficial.",
                "reviewed_at": (self.now - timedelta(minutes=30)).isoformat(),
                "catalog_promotion": False,
            },
        }
        item.update(overrides)
        return item

    def complete_observations(self):
        return [self.observation(field) for field in REQUIRED_FIELDS]

    def test_all_nine_current_reviewed_fields_are_evidence_complete_not_approved(self):
        result = evaluate_source_readiness(self.complete_observations(), now=self.now)
        self.assertEqual(result["status"], "EVIDENCE_COMPLETE")
        self.assertEqual(result["verified_field_count"], 9)
        for field in REQUIRED_FIELDS:
            self.assertEqual(
                result["fields"][field]["evidence_sha256"],
                {"PE-" + format(REQUIRED_FIELDS.index(field) + 1, "032x"): "a" * 64},
            )
        self.assertFalse(result["approval_granted"])
        self.assertFalse(result["catalog_promotion"])

    def test_missing_field_blocks_gate(self):
        observations = self.complete_observations()[:-1]
        result = evaluate_source_readiness(observations, now=self.now)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["verified_field_count"], 8)
        self.assertIn("media_rights:EVIDENCE_MISSING", result["blockers"])

    def test_expired_evidence_blocks_field(self):
        item = self.observation(
            "price_brl",
            valid_until=(self.now - timedelta(seconds=1)).isoformat(),
        )
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("price_brl:EVIDENCE_EXPIRED", result["blockers"])

    def test_conflicting_evidence_blocks_field(self):
        item = self.observation("seller", conflict_status="CONFLICT")
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("seller:EVIDENCE_CONFLICT", result["blockers"])

    def test_unresolved_conflict_blocks_even_when_another_observation_is_verified(self):
        clean = self.observation("seller")
        conflicting = self.observation(
            "seller",
            evidence_id="PE-" + ("b" * 32),
            payload_sha256="b" * 64,
            review={
                "decision": "VERIFIED",
                "evidence_id": "PE-" + ("b" * 32),
                "source_id": "ML01",
                "evidence_sha256": "b" * 64,
            },
            conflict_status="CONFLICT",
        )
        result = evaluate_source_readiness([clean, conflicting], now=self.now)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["fields"]["seller"]["status"], "BLOCKED")
        self.assertIn("seller:EVIDENCE_CONFLICT", result["blockers"])

    def test_missing_conflict_status_fails_closed(self):
        item = self.observation("seller")
        item.pop("conflict_status")
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("seller:EVIDENCE_CONFLICT", result["blockers"])

    def test_missing_freshness_status_fails_closed(self):
        item = self.observation("seller")
        item.pop("freshness_status")
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("seller:EVIDENCE_EXPIRED", result["blockers"])

    def test_future_observation_is_rejected(self):
        item = self.observation(
            "price_brl",
            observed_at=(self.now + timedelta(minutes=1)).isoformat(),
            valid_until=(self.now + timedelta(days=8)).isoformat(),
        )
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("price_brl:OBSERVATION_FROM_FUTURE", result["blockers"])

    def test_unreviewed_evidence_blocks_field(self):
        item = self.observation(
            "commission_percent",
            verification_status="SUBMITTED_UNVERIFIED",
            review=None,
        )
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("commission_percent:HUMAN_REVIEW_REQUIRED", result["blockers"])

    def test_review_must_bind_exact_evidence_hash(self):
        item = self.observation(
            "product_identity",
            review={"decision": "VERIFIED", "evidence_sha256": "b" * 64},
        )
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("product_identity:HUMAN_REVIEW_REQUIRED", result["blockers"])

    def test_reused_evidence_id_with_different_field_or_hash_blocks_all_claims(self):
        identity = self.observation("product_identity")
        price = self.observation(
            "price_brl",
            evidence_id=identity["evidence_id"],
            payload_sha256="b" * 64,
            review={
                **identity["review"],
                "evidence_sha256": "b" * 64,
            },
        )
        result = evaluate_source_readiness([identity, price], now=self.now)
        self.assertEqual(result["fields"]["product_identity"]["status"], "BLOCKED")
        self.assertEqual(result["fields"]["price_brl"]["status"], "BLOCKED")
        self.assertIn("product_identity:EVIDENCE_ID_REUSED", result["blockers"])
        self.assertIn("price_brl:EVIDENCE_ID_REUSED", result["blockers"])

    def test_evidence_from_another_intake_source_blocks_field(self):
        item = self.observation("seller", source_id="AMZ01")
        result = evaluate_source_readiness(
            [item], now=self.now, expected_source_id="ML01"
        )
        self.assertEqual(result["fields"]["seller"]["status"], "BLOCKED")
        self.assertIn("seller:EVIDENCE_SOURCE_MISMATCH", result["blockers"])

    def test_missing_source_id_blocks_field(self):
        item = self.observation("seller")
        item.pop("source_id")
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("seller:EVIDENCE_SOURCE_ID_INVALID", result["blockers"])

    def test_review_requires_auditable_owner_and_timestamp(self):
        item = self.observation("seller")
        item["review"].pop("reviewer_ref")
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("seller:HUMAN_REVIEW_REQUIRED", result["blockers"])

    def test_future_human_review_is_rejected(self):
        item = self.observation(
            "seller",
            review={
                **self.observation("seller")["review"],
                "reviewed_at": (self.now + timedelta(minutes=1)).isoformat(),
            },
        )
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("seller:HUMAN_REVIEW_REQUIRED", result["blockers"])

    def test_human_review_before_evidence_observation_is_rejected(self):
        item = self.observation(
            "seller",
            review={
                **self.observation("seller")["review"],
                "reviewed_at": (self.now - timedelta(hours=2)).isoformat(),
            },
        )
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("seller:HUMAN_REVIEW_REQUIRED", result["blockers"])

    def test_wrong_source_type_blocks_field(self):
        item = self.observation("media_rights", source_type="official_marketplace_listing")
        result = evaluate_source_readiness([item], now=self.now)
        self.assertIn("media_rights:SOURCE_TYPE_NOT_AUTHORIZED", result["blockers"])

    def test_naive_clock_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone_required"):
            evaluate_source_readiness([], now=datetime(2026, 12, 17))

    def test_all_nine_fields_are_mandatory(self):
        self.assertEqual(len(REQUIRED_FIELDS), 9)
        self.assertEqual(len(set(REQUIRED_FIELDS)), 9)


if __name__ == "__main__":
    unittest.main()
