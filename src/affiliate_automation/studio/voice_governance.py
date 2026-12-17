"""Versioned voice governance registry. Metadata only: no TTS dispatch or credentials."""
from __future__ import annotations

import re
from typing import Any

from .store import digest, now


SCHEMA_VERSION = "ics.voice-profile.v1"
EVALUATION_VERSION = "ics.voice-evaluation.v1"
SCORES = (
    "pronunciation", "naturalness", "prosody", "clarity",
    "warmth", "brand_fit",
)
REMOTE_PROVIDERS = frozenset({
    "google_gemini_api", "google_cloud_tts", "azure_speech", "elevenlabs", "fish_audio",
})
LOCAL_PROVIDERS = frozenset({"piper_local", "kokoro_local", "pyttsx3_local"})
PROVIDERS = REMOTE_PROVIDERS | LOCAL_PROVIDERS
SECRET_FIELD = re.compile(r"(?:api.?key|secret|token|credential|password|authorization)", re.I)


def _text(value: Any, field: str, limit: int = 500) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"voice_{field}_invalid")
    return value.strip()


def _sha256(value: Any, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(f"voice_{field}_sha256_invalid")
    return value


def _no_secrets(value: Any) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str) or SECRET_FIELD.search(key):
                raise ValueError("voice_registry_must_not_store_credentials")
            _no_secrets(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            _no_secrets(child)


class VoiceRegistry:
    """Persist candidates and human decisions without activating a provider."""

    def __init__(self, store):
        self.store = store

    def register(self, data: dict) -> dict:
        if not isinstance(data, dict):
            raise ValueError("voice_profile_invalid")
        allowed = {
            "id", "provider_id", "model_id", "voice_id", "language",
            "intended_role", "configuration", "notes",
        }
        if set(data) - allowed:
            raise ValueError("voice_profile_unknown_fields")
        profile_id = _text(data.get("id"), "profile_id", 80)
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", profile_id):
            raise ValueError("voice_profile_id_invalid")
        provider = _text(data.get("provider_id"), "provider_id", 80)
        if provider not in PROVIDERS:
            raise ValueError("voice_provider_not_allowlisted")
        configuration = data.get("configuration", {})
        if not isinstance(configuration, dict):
            raise ValueError("voice_configuration_invalid")
        _no_secrets(configuration)
        body = {
            "schema_version": SCHEMA_VERSION,
            "provider_id": provider,
            "provider_kind": "remote" if provider in REMOTE_PROVIDERS else "local",
            "model_id": _text(data.get("model_id"), "model_id", 160),
            "voice_id": _text(data.get("voice_id"), "voice_id", 160),
            "language": _text(data.get("language"), "language", 32),
            "intended_role": _text(data.get("intended_role"), "intended_role", 120),
            "configuration": configuration,
            "notes": str(data.get("notes", ""))[:2000],
            "status": "candidate",
            "rights": {"confirmed": False, "evidence_ref": None, "reviewer": None},
            "model_provenance": None,
            "data_processing": {
                "required": provider in REMOTE_PROVIDERS,
                "accepted": False,
                "service_tier": None,
                "accepted_by": None,
                "accepted_at": None,
            },
            "evaluation": None,
            "evaluation_hash": None,
            "approval": None,
            "activation": None,
            "created_at": now(),
        }
        try:
            self.store.get("voice_profile", profile_id)
        except ValueError:
            return self.store.put("voice_profile", profile_id, body, 0)
        raise ValueError("voice_profile_already_exists")

    def record_evaluation(self, profile_id: str, data: dict) -> dict:
        profile = self._get(profile_id)
        if profile["status"] not in ("candidate", "under_evaluation"):
            raise ValueError("voice_profile_not_evaluable")
        if not isinstance(data, dict) or set(data) - (set(SCORES) | {
            "reviewer", "sample_sha256", "text_sha256", "notes",
        }):
            raise ValueError("voice_evaluation_invalid")
        scores = {}
        for key in SCORES:
            value = data.get(key)
            if type(value) is not int or not 1 <= value <= 5:
                raise ValueError(f"voice_score_{key}_must_be_1_to_5")
            scores[key] = value
        evaluation = {
            "schema_version": EVALUATION_VERSION,
            "scores": scores,
            "reviewer": _text(data.get("reviewer"), "reviewer", 160),
            "sample_sha256": _sha256(data.get("sample_sha256"), "sample"),
            "text_sha256": _sha256(data.get("text_sha256"), "text"),
            "notes": str(data.get("notes", ""))[:2000],
            "reviewed_at": now(),
        }
        profile["evaluation"] = evaluation
        profile["evaluation_hash"] = digest(evaluation)
        profile["status"] = "under_evaluation"
        profile["approval"] = None
        profile["activation"] = None
        return self.store.put("voice_profile", profile_id, profile, profile["version"])

    def record_rights(self, profile_id: str, *, evidence_ref: str,
                      reviewer: str, confirmed: bool) -> dict:
        profile = self._get(profile_id)
        if confirmed is not True:
            raise ValueError("voice_rights_confirmation_required")
        profile["rights"] = {
            "confirmed": True,
            "evidence_ref": _text(evidence_ref, "rights_evidence", 1000),
            "reviewer": _text(reviewer, "rights_reviewer", 160),
            "reviewed_at": now(),
        }
        profile["approval"] = None
        profile["activation"] = None
        if profile["status"] in ("approved", "active"):
            profile["status"] = "under_evaluation"
        return self.store.put("voice_profile", profile_id, profile, profile["version"])

    def record_model_provenance(
        self, profile_id: str, *, model_sha256: str, config_sha256: str,
        source_ref: str, license_evidence_ref: str, reviewer: str,
        commercial_use_confirmed: bool,
    ) -> dict:
        """Bind local model/config bytes and commercial license evidence to a voice profile."""
        profile = self._get(profile_id)
        if profile["provider_kind"] != "local":
            raise ValueError("voice_model_file_provenance_requires_local_provider")
        if commercial_use_confirmed is not True:
            raise ValueError("voice_commercial_model_use_confirmation_required")
        provenance = {
            "model_sha256": _sha256(model_sha256, "model"),
            "config_sha256": _sha256(config_sha256, "config"),
            "source_ref": _text(source_ref, "model_source", 1000),
            "license_evidence_ref": _text(license_evidence_ref, "model_license_evidence", 1000),
            "commercial_use_confirmed": True,
            "reviewer": _text(reviewer, "model_provenance_reviewer", 160),
            "reviewed_at": now(),
        }
        profile["model_provenance"] = provenance
        profile["approval"] = None
        profile["activation"] = None
        if profile["status"] in ("approved", "active"):
            profile["status"] = "under_evaluation"
        return self.store.put("voice_profile", profile_id, profile, profile["version"])

    def acknowledge_data_processing(self, profile_id: str, *, service_tier: str,
                                    accepted_by: str, accepted: bool) -> dict:
        profile = self._get(profile_id)
        if profile["provider_kind"] != "remote":
            raise ValueError("voice_local_provider_has_no_remote_data_acknowledgment")
        if accepted is not True:
            raise ValueError("voice_data_processing_acknowledgment_required")
        profile["data_processing"] = {
            "required": True,
            "accepted": True,
            "service_tier": _text(service_tier, "service_tier", 80),
            "accepted_by": _text(accepted_by, "data_processing_reviewer", 160),
            "accepted_at": now(),
        }
        profile["approval"] = None
        profile["activation"] = None
        if profile["status"] in ("approved", "active"):
            profile["status"] = "under_evaluation"
        return self.store.put("voice_profile", profile_id, profile, profile["version"])

    def approve(self, profile_id: str, *, owner_authorized: bool) -> dict:
        if owner_authorized is not True:
            raise ValueError("voice_owner_approval_required")
        profile = self._get(profile_id)
        if profile["status"] != "under_evaluation":
            raise ValueError("voice_profile_not_ready_for_approval")
        evaluation = profile.get("evaluation")
        if (not isinstance(evaluation, dict)
                or digest(evaluation) != profile.get("evaluation_hash")
                or evaluation.get("schema_version") != EVALUATION_VERSION):
            raise ValueError("voice_evaluation_missing_or_tampered")
        if any(value < 4 for value in evaluation["scores"].values()):
            raise ValueError("voice_evaluation_below_approval_threshold")
        rights = profile.get("rights") or {}
        if (rights.get("confirmed") is not True or not rights.get("evidence_ref")
                or not rights.get("reviewer")):
            raise ValueError("voice_rights_evidence_required")
        if profile["provider_kind"] == "local":
            provenance = profile.get("model_provenance") or {}
            required_provenance = (
                provenance.get("model_sha256"),
                provenance.get("config_sha256"),
                provenance.get("source_ref"),
                provenance.get("license_evidence_ref"),
                provenance.get("reviewer"),
            )
            if (not all(required_provenance)
                    or provenance.get("commercial_use_confirmed") is not True):
                raise ValueError("voice_local_model_provenance_and_commercial_license_required")
        processing = profile.get("data_processing") or {}
        if profile["provider_kind"] == "remote" and (
            processing.get("required") is not True or processing.get("accepted") is not True
            or not processing.get("service_tier") or not processing.get("accepted_by")
            or not processing.get("accepted_at")
        ):
            raise ValueError("voice_data_processing_acknowledgment_required")
        approval_payload = {
            "profile_id": profile_id,
            "provider_id": profile["provider_id"],
            "model_id": profile["model_id"],
            "voice_id": profile["voice_id"],
            "evaluation_hash": profile["evaluation_hash"],
            "rights": rights,
            "model_provenance": profile.get("model_provenance"),
            "data_processing": processing,
        }
        profile["approval"] = {
            "decision": "approved",
            "actor": "owner",
            "approved_at": now(),
            "approval_hash": digest(approval_payload),
        }
        profile["activation"] = None
        profile["status"] = "approved"
        return self.store.put("voice_profile", profile_id, profile, profile["version"])

    def activate(self, profile_id: str, *, owner_authorized: bool) -> dict:
        if owner_authorized is not True:
            raise ValueError("voice_owner_activation_required")
        profile = self.checked(profile_id)
        if profile["status"] != "approved":
            raise ValueError("voice_profile_must_be_approved_before_activation")
        profile["activation"] = {"actor": "owner", "activated_at": now()}
        profile["status"] = "active"
        return self.store.put("voice_profile", profile_id, profile, profile["version"])

    def revoke(self, profile_id: str, *, owner_authorized: bool, reason: str) -> dict:
        if owner_authorized is not True:
            raise ValueError("voice_owner_revocation_required")
        profile = self._get(profile_id)
        if profile["status"] not in ("approved", "active"):
            raise ValueError("voice_profile_not_approved_or_active")
        profile["status"] = "revoked"
        profile["activation"] = None
        profile["revocation"] = {
            "actor": "owner", "reason": _text(reason, "revocation_reason", 1000),
            "revoked_at": now(),
        }
        return self.store.put("voice_profile", profile_id, profile, profile["version"])

    def checked(self, profile_id: str) -> dict:
        profile = self._get(profile_id)
        evaluation = profile.get("evaluation")
        if evaluation is not None and digest(evaluation) != profile.get("evaluation_hash"):
            raise ValueError("voice_evaluation_integrity_failed")
        if profile["status"] in ("approved", "active"):
            if not isinstance(profile.get("approval"), dict):
                raise ValueError("voice_approval_missing")
            approval = profile["approval"]
            payload = {
                "profile_id": profile_id,
                "provider_id": profile["provider_id"],
                "model_id": profile["model_id"],
                "voice_id": profile["voice_id"],
                "evaluation_hash": profile["evaluation_hash"],
                "rights": profile["rights"],
                "model_provenance": profile.get("model_provenance"),
                "data_processing": profile["data_processing"],
            }
            if (approval.get("decision") != "approved"
                    or approval.get("approval_hash") != digest(payload)):
                raise ValueError("voice_approval_integrity_failed")
            if profile["status"] == "active" and not isinstance(profile.get("activation"), dict):
                raise ValueError("voice_activation_missing")
        return profile

    def list(self, limit: int = 100) -> list[dict]:
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("voice_profile_limit_invalid")
        return sorted(self.store.list("voice_profile"),
                      key=lambda item: (item.get("created_at", ""), item["id"]))[:limit]

    def assignments(self) -> list[dict]:
        """Return current role assignments with integrity and eligibility state."""
        result = []
        for assignment in self.store.list("voice_assignment"):
            profile_id = assignment.get("profile_id")
            assignment_payload = {key: value for key, value in assignment.items()
                                  if key not in ("id", "version", "assignment_hash")}
            assignment_integrity = (
                assignment.get("schema_version") == "ics.voice-assignment.v1"
                and assignment.get("assignment_hash") == digest(assignment_payload)
            )
            try:
                profile = self.checked(profile_id)
                valid = (
                    assignment_integrity
                    and profile.get("status") == "active"
                    and profile.get("intended_role") == assignment.get("role")
                    and (profile.get("approval") or {}).get("approval_hash")
                    == assignment.get("profile_approval_hash")
                )
                state = "ACTIVE" if valid else "STALE_OR_INELIGIBLE"
            except (ValueError, TypeError):
                profile = None
                state = "STALE_OR_INELIGIBLE"
            result.append({
                **assignment,
                "assignment_state": state,
                "profile_status": profile.get("status") if profile else "UNAVAILABLE",
                "provider_id": profile.get("provider_id") if profile else None,
                "model_id": profile.get("model_id") if profile else None,
                "voice_id": profile.get("voice_id") if profile else None,
            })
        return sorted(result, key=lambda item: item["role"])

    def assign(self, role: str, profile_id: str, *, owner_authorized: bool,
               confirm: bool) -> dict:
        """Explicitly assign an active, integrity-checked profile to its exact role."""
        if owner_authorized is not True or confirm is not True:
            raise ValueError("voice_assignment_owner_confirmation_required")
        allowed_roles = {"seller", "presenter", "documentary_narrator"}
        if not isinstance(role, str) or role not in allowed_roles:
            raise ValueError("voice_assignment_role_invalid")
        profile = self.checked(profile_id)
        if profile.get("status") != "active":
            raise ValueError("voice_assignment_profile_must_be_active")
        if profile.get("intended_role") != role:
            raise ValueError("voice_assignment_role_mismatch")
        approval_hash = (profile.get("approval") or {}).get("approval_hash")
        if not approval_hash:
            raise ValueError("voice_assignment_approval_required")
        try:
            previous = self.store.get("voice_assignment", role)
            if (previous.get("profile_id") == profile_id
                    and previous.get("profile_approval_hash") == approval_hash):
                return previous
            expected_version = previous["version"]
        except ValueError:
            expected_version = 0
        assignment = {
            "schema_version": "ics.voice-assignment.v1",
            "role": role,
            "profile_id": profile_id,
            "profile_approval_hash": approval_hash,
            "actor": "owner",
            "selected_at": now(),
            "status": "assigned",
        }
        assignment["assignment_hash"] = digest(assignment)
        return self.store.put("voice_assignment", role, assignment, expected_version)

    def _get(self, profile_id: str) -> dict:
        if not isinstance(profile_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", profile_id):
            raise ValueError("voice_profile_id_invalid")
        profile = self.store.get("voice_profile", profile_id)
        if profile.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("voice_profile_schema_unsupported")
        return profile
