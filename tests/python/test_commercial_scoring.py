import math
import unittest

from affiliate_automation.studio.scoring import WEIGHTS, commercial_score, segment


def evidence(value=80, source="official-panel", reason="observed evidence", observed_at="2026-12-17T00:00:00Z"):
    return {"value": value, "source": source, "reason": reason, "observed_at": observed_at}


class CommercialScoreEvidenceTests(unittest.TestCase):
    def test_empty_evidence_stays_unknown_and_does_not_create_a_score(self):
        result = commercial_score({})
        self.assertIsNone(result["points"])
        self.assertIsNone(result["observed_score"])
        self.assertEqual(result["coverage"], 0)
        self.assertFalse(result["complete"])
        self.assertEqual(result["classification"], "dados insuficientes")
        self.assertTrue(all(item["source"] is None for item in result["criteria"].values()))

    def test_partial_evidence_keeps_full_rubric_points_and_reports_coverage(self):
        result = commercial_score({"demand": evidence(100)})
        self.assertEqual(result["points"], 25)
        self.assertEqual(result["coverage"], 0.25)
        self.assertEqual(result["observed_score"], 100)
        self.assertFalse(result["complete"])
        self.assertEqual(result["classification"], "dados insuficientes")
        self.assertIsNone(result["criteria"]["commission"]["points"])

    def test_complete_evidence_is_scored_against_all_declared_weights(self):
        criteria = {name: evidence(100) for name in WEIGHTS}
        result = commercial_score(criteria)
        self.assertEqual(result["points"], 100)
        self.assertEqual(result["coverage"], 1)
        self.assertEqual(result["observed_score"], 100)
        self.assertTrue(result["complete"])
        self.assertEqual(result["classification"], "oportunidade prioritária")

    def test_evidence_requires_nonempty_source_reason_and_timestamp(self):
        for field in ("source", "reason", "observed_at"):
            item = evidence()
            item[field] = "  "
            with self.subTest(field=field), self.assertRaises(ValueError):
                commercial_score({"demand": item})

    def test_observation_timestamp_must_be_timezone_aware_iso8601(self):
        for timestamp in ("not-a-date", "2026-12-17", "2026-12-17T12:00:00"):
            with self.subTest(timestamp=timestamp), self.assertRaises(ValueError):
                commercial_score({"demand": evidence(observed_at=timestamp)})
        result = commercial_score({"demand": evidence(
            observed_at="2026-12-17T12:00:00-03:00"
        )})
        self.assertEqual(result["criteria"]["demand"]["observed_at"],
                         "2026-12-17T12:00:00-03:00")

    def test_nonfinite_and_boolean_scores_are_rejected(self):
        for value in (math.nan, math.inf, -math.inf, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                commercial_score({"demand": evidence(value)})

    def test_unknown_criteria_and_extra_evidence_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            commercial_score({"viral_potential": evidence()})
        item = evidence()
        item["invented_metric"] = 99
        with self.assertRaises(ValueError):
            commercial_score({"demand": item})

    def test_segment_rejects_nonfinite_thresholds_and_prices(self):
        with self.assertRaises(ValueError):
            segment(20, economic=math.nan)
        with self.assertRaises(ValueError):
            segment(math.inf)
        with self.assertRaises(ValueError):
            segment(True)


if __name__ == "__main__":
    unittest.main()
