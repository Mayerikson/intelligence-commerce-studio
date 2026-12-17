import hashlib
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.store import Store
from affiliate_automation.studio.voice_governance import VoiceRegistry, SCORES


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def evaluation(**changes):
    values = {key: 4 for key in SCORES}
    return values | {
        "reviewer": "owner-review",
        "sample_sha256": sha("sample"),
        "text_sha256": sha("approved-script"),
        "notes": "Offline fixture; not an actual voice audition.",
    } | changes


class VoiceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / "voice.sqlite3")
        self.addCleanup(self.store.close)
        self.registry = VoiceRegistry(self.store)

    def register(self, provider="piper_local", profile_id="test-voice", intended_role="affiliate-presenter"):
        return self.registry.register({
            "id": profile_id,
            "provider_id": provider,
            "model_id": "pinned-model-candidate",
            "voice_id": "pt-BR-candidate",
            "language": "pt-BR",
            "intended_role": intended_role,
            "configuration": {"speed": 1.0},
            "notes": "Candidate metadata only.",
        })

    def test_registers_candidate_without_activation_or_credentials(self):
        profile = self.register()
        self.assertEqual(profile["status"], "candidate")
        self.assertIsNone(profile["approval"])
        self.assertIsNone(profile["activation"])
        self.assertFalse(profile["data_processing"]["required"])
        with self.assertRaisesRegex(ValueError, "credentials"):
            self.registry.register({
                "id": "unsafe", "provider_id": "piper_local", "model_id": "m",
                "voice_id": "v", "language": "pt-BR", "intended_role": "presenter",
                "configuration": {"api_key": "must-not-persist"},
            })

    def test_unknown_provider_and_duplicate_profile_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "not_allowlisted"):
            self.register("unknown")
        self.register()
        with self.assertRaisesRegex(ValueError, "already_exists"):
            self.register()

    def test_evaluation_requires_all_scores_and_hashes(self):
        self.register()
        with self.assertRaisesRegex(ValueError, "prosody"):
            self.registry.record_evaluation("test-voice", evaluation(prosody=0))
        with self.assertRaisesRegex(ValueError, "sample_sha256"):
            self.registry.record_evaluation("test-voice", evaluation(sample_sha256="unknown"))

    def test_azure_speech_is_catalog_only_remote_candidate(self):
        profile = self.register("azure_speech", profile_id="azure-voice")
        self.assertEqual(profile["provider_id"], "azure_speech")
        self.assertEqual(profile["provider_kind"], "remote")
        self.assertTrue(profile["data_processing"]["required"])
        self.assertFalse(profile["data_processing"]["accepted"])
        self.assertEqual(profile["status"], "candidate")
        self.assertIsNone(profile["approval"])
        self.assertIsNone(profile["activation"])

    def test_remote_approval_requires_rights_and_data_processing_separately(self):
        self.register("google_gemini_api")
        self.registry.record_evaluation("test-voice", evaluation())
        self.registry.record_rights("test-voice", evidence_ref="license-record-001",
                                    reviewer="owner-rights", confirmed=True)
        with self.assertRaisesRegex(ValueError, "data_processing"):
            self.registry.approve("test-voice", owner_authorized=True)
        self.registry.acknowledge_data_processing(
            "test-voice", service_tier="free_tier", accepted_by="owner", accepted=True,
        )
        approved = self.registry.approve("test-voice", owner_authorized=True)
        self.assertEqual(approved["status"], "approved")
        self.assertEqual(approved["approval"]["decision"], "approved")
        self.assertIsNone(approved["activation"])

    def record_local_model_provenance(self, profile_id="test-voice"):
        return self.registry.record_model_provenance(
            profile_id,
            model_sha256=sha("local-model-bytes"),
            config_sha256=sha("local-config-bytes"),
            source_ref="local-inventory://verified-model-source",
            license_evidence_ref="local-inventory://verified-commercial-license",
            reviewer="owner-provenance",
            commercial_use_confirmed=True,
        )

    def test_local_voice_still_requires_rights_and_explicit_approval(self):
        self.register()
        self.registry.record_evaluation("test-voice", evaluation())
        with self.assertRaisesRegex(ValueError, "rights_evidence"):
            self.registry.approve("test-voice", owner_authorized=True)
        self.registry.record_rights("test-voice", evidence_ref="license-record-002",
                                    reviewer="owner-rights", confirmed=True)
        with self.assertRaisesRegex(ValueError, "model_provenance"):
            self.registry.approve("test-voice", owner_authorized=True)
        self.record_local_model_provenance()
        with self.assertRaisesRegex(ValueError, "owner_approval"):
            self.registry.approve("test-voice", owner_authorized=False)
        approved = self.registry.approve("test-voice", owner_authorized=True)
        self.assertEqual(approved["status"], "approved")
        with self.assertRaisesRegex(ValueError, "owner_activation"):
            self.registry.activate("test-voice", owner_authorized=False)
        active = self.registry.activate("test-voice", owner_authorized=True)
        self.assertEqual(active["status"], "active")
        revoked = self.registry.revoke("test-voice", owner_authorized=True, reason="candidate withdrawn")
        self.assertEqual(revoked["status"], "revoked")

    def test_local_model_provenance_requires_hashes_license_and_commercial_confirmation(self):
        self.register()
        with self.assertRaisesRegex(ValueError, "model"):
            self.registry.record_model_provenance(
                "test-voice", model_sha256="bad", config_sha256=sha("cfg"),
                source_ref="source", license_evidence_ref="license",
                reviewer="owner", commercial_use_confirmed=True,
            )
        with self.assertRaisesRegex(ValueError, "confirmation_required"):
            self.registry.record_model_provenance(
                "test-voice", model_sha256=sha("model"), config_sha256=sha("cfg"),
                source_ref="source", license_evidence_ref="license",
                reviewer="owner", commercial_use_confirmed=False,
            )
        self.registry.record_evaluation("test-voice", evaluation())
        self.registry.record_rights("test-voice", evidence_ref="voice-rights",
                                    reviewer="owner-rights", confirmed=True)
        with self.assertRaisesRegex(ValueError, "model_provenance"):
            self.registry.approve("test-voice", owner_authorized=True)

    def test_low_scores_cannot_be_approved(self):
        self.register()
        self.registry.record_evaluation("test-voice", evaluation(brand_fit=3))
        self.registry.record_rights("test-voice", evidence_ref="license-record-003",
                                    reviewer="owner-rights", confirmed=True)
        self.record_local_model_provenance()
        with self.assertRaisesRegex(ValueError, "below_approval_threshold"):
            self.registry.approve("test-voice", owner_authorized=True)

    def test_changing_local_model_provenance_invalidates_approval(self):
        self.register()
        self.registry.record_evaluation("test-voice", evaluation())
        self.registry.record_rights("test-voice", evidence_ref="license-record-model",
                                    reviewer="owner-rights", confirmed=True)
        self.record_local_model_provenance()
        self.registry.approve("test-voice", owner_authorized=True)
        updated = self.registry.record_model_provenance(
            "test-voice",
            model_sha256=sha("replacement-model"),
            config_sha256=sha("replacement-config"),
            source_ref="replacement-source",
            license_evidence_ref="replacement-license",
            reviewer="owner-provenance",
            commercial_use_confirmed=True,
        )
        self.assertEqual(updated["status"], "under_evaluation")
        self.assertIsNone(updated["approval"])
        self.assertIsNone(updated["activation"])

    def test_approval_integrity_is_rechecked(self):
        self.register()
        self.registry.record_evaluation("test-voice", evaluation())
        self.registry.record_rights("test-voice", evidence_ref="license-record-004",
                                    reviewer="owner-rights", confirmed=True)
        self.record_local_model_provenance()
        self.registry.approve("test-voice", owner_authorized=True)
        profile = self.store.get("voice_profile", "test-voice")
        profile["rights"]["evidence_ref"] = "changed"
        self.store.put("voice_profile", "test-voice", profile, profile["version"])
        with self.assertRaisesRegex(ValueError, "approval_integrity"):
            self.registry.checked("test-voice")

    def test_changing_remote_data_acknowledgment_invalidates_approval(self):
        self.register("google_gemini_api")
        self.registry.record_evaluation("test-voice", evaluation())
        self.registry.record_rights("test-voice", evidence_ref="license-record-005",
                                    reviewer="owner-rights", confirmed=True)
        self.registry.acknowledge_data_processing(
            "test-voice", service_tier="free_tier", accepted_by="owner", accepted=True,
        )
        self.registry.approve("test-voice", owner_authorized=True)
        updated = self.registry.acknowledge_data_processing(
            "test-voice", service_tier="standard", accepted_by="owner", accepted=True,
        )
        self.assertEqual(updated["status"], "under_evaluation")
        self.assertIsNone(updated["approval"])
        with self.assertRaisesRegex(ValueError, "must_be_approved_before_activation"):
            self.registry.activate("test-voice", owner_authorized=True)

    def test_role_assignment_requires_active_profile_exact_role_and_owner_confirmation(self):
        self.register(intended_role="presenter")
        with self.assertRaisesRegex(ValueError, "must_be_active"):
            self.registry.assign("presenter", "test-voice",
                                 owner_authorized=True, confirm=True)
        self.registry.record_evaluation("test-voice", evaluation())
        self.registry.record_rights("test-voice", evidence_ref="rights-001",
                                    reviewer="owner", confirmed=True)
        self.registry.record_model_provenance(
            "test-voice", model_sha256=sha("model"), config_sha256=sha("config"),
            source_ref="model-source", license_evidence_ref="commercial-license",
            reviewer="owner", commercial_use_confirmed=True,
        )
        self.registry.approve("test-voice", owner_authorized=True)
        self.registry.activate("test-voice", owner_authorized=True)
        with self.assertRaisesRegex(ValueError, "role_invalid"):
            self.registry.assign("unknown", "test-voice", owner_authorized=True, confirm=True)
        with self.assertRaisesRegex(ValueError, "role_mismatch"):
            self.registry.assign("presenter", "test-voice", owner_authorized=True, confirm=True)
        with self.assertRaisesRegex(ValueError, "confirmation_required"):
            self.registry.assign("presenter", "test-voice",
                                 owner_authorized=True, confirm=False)

    def test_role_assignment_is_versioned_and_becomes_stale_after_profile_revocation(self):
        self.register(intended_role="presenter")
        self.registry.record_evaluation("test-voice", evaluation())
        self.registry.record_rights("test-voice", evidence_ref="rights-001",
                                    reviewer="owner", confirmed=True)
        self.registry.record_model_provenance(
            "test-voice", model_sha256=sha("model"), config_sha256=sha("config"),
            source_ref="model-source", license_evidence_ref="commercial-license",
            reviewer="owner", commercial_use_confirmed=True,
        )
        self.registry.approve("test-voice", owner_authorized=True)
        self.registry.activate("test-voice", owner_authorized=True)
        first = self.registry.assign("presenter", "test-voice",
                                     owner_authorized=True, confirm=True)
        self.assertEqual(first["version"], 1)
        self.assertEqual(self.registry.assignments()[0]["assignment_state"], "ACTIVE")
        second = self.registry.assign("presenter", "test-voice",
                                      owner_authorized=True, confirm=True)
        self.assertEqual(second["version"], 1)  # identical selection is idempotent
        self.registry.revoke("test-voice", owner_authorized=True, reason="test revocation")
        self.assertEqual(self.registry.assignments()[0]["assignment_state"], "STALE_OR_INELIGIBLE")

    def test_remote_consent_cannot_be_used_for_local_provider(self):
        self.register()
        with self.assertRaisesRegex(ValueError, "local_provider"):
            self.registry.acknowledge_data_processing(
                "test-voice", service_tier="free_tier", accepted_by="owner", accepted=True,
            )


if __name__ == "__main__":
    unittest.main()
