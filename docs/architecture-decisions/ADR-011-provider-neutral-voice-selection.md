# ADR-011 — Provider-Neutral Voice Selection and Adapter Boundary

**Status:** PROPOSED — architecture and owner decision recorded; cloud routes, browser controls and provider adapters are not implemented by this ADR.
**Date:** 2026-12-17
**Depends on:** ADR-009, ADR-010, Voice Intelligence registry, cloud-only owner contract.
**Budget:** R$ 0 incremental.

## 1. Decision

The ICS narration pipeline MUST consume one provider-neutral voice-generation contract. Provider-specific SDKs, credentials, request formats and response formats MUST remain behind explicit adapters. The Content Engine, approved narration request, audio artifact lifecycle and distribution pipeline MUST NOT depend on Google, Azure, ElevenLabs, Piper or any provider-specific SDK.

The owner selected Piper `pt_BR-helena-medium` as the initial experimental candidate only. Helena is not approved or active for production. The prior negative prosody observation remains a known evaluation concern. The exact model/config bytes, hashes, source and commercial-use license must be verified before any test. No model download, local owner operation, provider call, synthesis or cost is authorized here.

## 2. Provider catalog

The provider-neutral catalog must be able to represent these families:

| Provider ID | Product | Current implementation state |
|---|---|---|
| `piper_local` | Piper local runtime | Candidate only; runtime/license gate unresolved. |
| `google_cloud_tts` | Google Cloud Text-to-Speech | Catalog target; adapter not implemented. |
| `google_gemini_api` | Google Gemini TTS | Catalog target; adapter not implemented; cost/entitlement unverified for this budget. |
| `azure_speech` | Microsoft Azure Speech | Catalog target; not yet in registry allowlist; adapter not implemented. |
| `elevenlabs` | ElevenLabs | Catalog target; adapter not implemented; pricing/terms unverified. |

The catalog is not a statement of vendor endorsement, account eligibility, availability, free usage or production approval. Additional providers may be added through a reviewed adapter and explicit allowlist change. Provider credentials MUST be stored only in a server-side secret manager and never in profile metadata, browser payloads, logs, source code or artifact manifests.

## 3. Stable internal contract

The future provider port should accept only a checked immutable narration request and an explicitly selected approved voice profile:

- `request_id`, `request_hash`;
- `content_package_id`, `content_package_version`, `content_hash`, `approval_hash`, `destination`;
- `voice_over_text` and its SHA-256 (the exact approved text; adapters cannot rewrite it);
- provider/model/model-revision/voice/locale identity;
- canonical allowlisted synthesis parameters;
- bounded output constraints and an idempotency key.

The port returns a provider-neutral result containing an immutable audio byte stream reference, measured format/duration/size, provider operation reference where safe, and the exact provider/model/voice/config provenance. The artifact store and lifecycle are governed by ADR-010. Provider-specific response JSON MUST NOT leak into the Content Engine contract.

The adapter MUST NOT:
- generate, translate, summarize or rewrite script text;
- choose another provider or voice automatically;
- retry an ambiguous potentially billable request;
- fetch or update model weights implicitly;
- publish, upload or distribute audio;
- store credentials or raw audio in the generic JSON Store.

## 4. Voice profile identity and roles

Each voice profile must bind provider ID, model ID and immutable revision where available, voice ID, locale, intended role, non-secret configuration, model/config hashes where applicable, source/license evidence, remote data-processing acknowledgment where applicable, sample/text hashes, human evaluation and approval history.

The owner may register separate profiles for roles such as `seller`, `presenter`, `documentary_narrator`, and future roles. Role names are metadata; they do not imply that a profile is approved for that role. Each role assignment is explicit and independently approved.

The browser owner interface must provide:
- provider and voice candidate catalog with implementation/approval/cost status clearly distinguished;
- registration and evaluation of candidates;
- comparison of exact reviewed samples;
- explicit role assignment;
- explicit selection, deactivation and rollback to a previously approved profile;
- retained history and an audit trail.

Changing provider, model revision, voice ID, locale, role-specific configuration or material synthesis parameters invalidates approval for the affected profile. Any existing audio artifact bound to the previous identity becomes ineligible until separately reviewed under ADR-010. No silent fallback is permitted.

## 5. Owner authorization and cloud-only operation

All owner controls MUST be delivered through the authenticated private browser application and scoped cloud API, consistent with `CLOUD-ONLY-OWNER-CONTRACT-001`. No local CMD/PowerShell, local server, local database or owner-side package installation may be required.

Cloud endpoints must enforce exact owner subject, narrow OIDC scopes, request size limits, allowlisted fields and append-only audit events. Suggested scopes:

- `ics:voices:read`
- `ics:voices:write`
- `ics:voices:evaluate`
- `ics:voices:approve`
- `ics:voices:activate`

Approval, activation and rollback are separate owner-confirmed actions. A provider being visible or selectable as a candidate does not permit synthesis.

## 6. Cost, privacy and licensing gates

Before any remote provider can be activated:
1. Verify current official pricing and account-specific free entitlement; never infer free use from a client library or a catalog entry.
2. Verify the provider's commercial-use terms, voice rights, model terms, retention and data-processing conditions.
3. Obtain explicit owner acknowledgment before any script text leaves the ICS environment.
4. Verify the selected tier can operate within the R$ 0 incremental-spend ceiling. If not, keep it disabled.
5. Store credentials only in a secret manager and verify network egress and logging protections.
6. Execute bounded tests and human listening review before production approval.

For local providers, verify the exact model card/license, engine license, model/config hashes, runtime limits and deployment/distribution obligations. A free model is not automatically a free or compliant hosting/runtime path.

No billing enablement, API call, credential creation, model download, GPU rental, cloud resource provisioning or external text transfer is authorized by this ADR.

## 7. Test requirements

The implementation must test:
- provider allowlist and unsupported provider rejection;
- missing adapter vs. catalog-only provider distinction;
- owner authentication and exact subject checks;
- insufficient scopes and role isolation;
- credentials rejected from profile/configuration;
- exact narration text and request hash preserved;
- stale/revoked package or approval blocks dispatch;
- provider/model/voice/config change invalidates approval and prior artifact eligibility;
- explicit selection required; no fallback on timeout or quota;
- ambiguous provider outcome is reconciled, not retried automatically;
- idempotency and concurrent generation reservation;
- cost/privacy gates block providers without verified eligibility;
- rollback selects a prior approved profile without mutating its history.

## 8. Non-goals

This ADR does not implement or approve:
- any provider adapter;
- Piper Helena synthesis or commercial use;
- Google, Azure or ElevenLabs account connection;
- API credentials or billing;
- audio generation, artifact storage or video rendering;
- social upload, publication or affiliate distribution.

## 9. Release status

This ADR is a design contract. The current VoiceRegistry remains metadata-only. The cloud Voice Intelligence API and authenticated browser UI are not yet implemented. ADR-009 and ADR-010 continue to govern provider/voice approval and audio artifact lifecycle. Production narration remains blocked until all gates are independently passed.
