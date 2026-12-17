# ADR-011 — Provider-Neutral Voice Selection and Adapter Boundary

**Status:** PROPOSED — owner decision recorded; cloud routes, browser controls and provider adapters are not implemented by this ADR.
**Date:** 2026-12-17
**Depends on:** ADR-009, ADR-010, Voice Intelligence registry and cloud-only owner contract.
**Budget:** R$ 0 incremental.

## 1. Decision

The ICS narration pipeline MUST consume one provider-neutral voice-generation contract. Provider-specific SDKs, credentials, request formats and response formats MUST remain behind explicit adapters. The Content Engine, approved narration request, audio artifact lifecycle and distribution pipeline MUST NOT depend on Google, Azure, ElevenLabs, Piper or any provider-specific SDK.

The owner selected Piper `pt_BR-helena-medium` as the initial experimental candidate only. Helena is not approved or active for production. The prior negative prosody observation remains a known evaluation concern. Exact model/config bytes, hashes, source and commercial-use license must be verified before any test. No model download, local owner operation, provider call, synthesis or cost is authorized here.

## 2. Provider catalog

| Provider ID | Product | Current implementation state |
|---|---|---|
| `piper_local` | Piper local runtime | Candidate only; runtime/license gate unresolved. |
| `google_cloud_tts` | Google Cloud Text-to-Speech | Catalog target; adapter not implemented. |
| `google_gemini_api` | Google Gemini TTS | Catalog target; adapter not implemented; cost/entitlement unverified. |
| `azure_speech` | Microsoft Azure Speech | Registry catalog candidate supported by PR #132; provider adapter not implemented. |
| `elevenlabs` | ElevenLabs | Catalog target; adapter not implemented; pricing/terms unverified. |

The catalog is not a statement of vendor endorsement, account eligibility, availability, free usage or production approval. Additional providers may be added through a reviewed adapter and explicit allowlist change. Credentials MUST be stored only in a server-side secret manager and never in profile metadata, browser payloads, logs, source code or artifact manifests.

## 3. Stable internal contract

The future provider port accepts only a checked immutable narration request and an explicitly selected approved voice profile. Required inputs include request ID/hash; content package ID/version/hash; approval hash and destination; exact approved voice-over text and SHA-256; provider/model/model-revision/voice/locale identity; canonical allowlisted synthesis parameters; bounded output constraints; and an idempotency key.

The provider-neutral result contains an immutable audio artifact reference, measured format/duration/size, safe provider operation reference where applicable, and exact provider/model/voice/config provenance. Binary storage and lifecycle are governed by ADR-010. Provider-specific response JSON MUST NOT leak into the Content Engine contract.

Adapters MUST NOT rewrite/translate/summarize script text, choose another provider automatically, retry ambiguous potentially billable requests, fetch model weights implicitly, publish audio, or store credentials/audio in the generic JSON Store.

## 4. Voice profile identity and roles

Each profile binds provider ID, model ID and immutable revision where available, voice ID, locale, intended role, non-secret configuration, model/config hashes where applicable, source/license evidence, remote data-processing acknowledgment where applicable, sample/text hashes, human evaluation and approval history.

The owner may register separate profiles for roles such as `seller`, `presenter`, `documentary_narrator` and future roles. A role label does not imply approval. Each assignment is explicit and independently approved.

The authenticated browser owner interface now provides candidate registration, metadata comparison, explicit role assignment, evaluation, rights/provenance records, approval, activation and revocation. Provider selection, deactivation/rollback semantics, audio audition and synthesis remain separate future workflows; current controls do not dispatch to providers.

Changing provider, model revision, voice ID, locale, role-specific configuration or material synthesis parameters invalidates approval for the affected profile. Audio bound to the previous identity becomes ineligible until separately reviewed. No silent fallback is permitted.

## 5. Owner authorization and cloud-only operation

All owner controls MUST use the authenticated private browser application and scoped cloud API. No local CMD/PowerShell, local server, local database or owner-side package installation may be required.

Cloud endpoints must enforce exact owner subject, narrow OIDC scopes, request size limits, allowlisted fields and append-only audit events. Suggested scopes:
- `ics:voices:read`
- `ics:voices:write`
- `ics:voices:evaluate`
- `ics:voices:approve`
- `ics:voices:activate`

Approval, activation and rollback are separate owner-confirmed actions. A catalog candidate is not eligible for synthesis until all gates pass.

## 6. Cost, privacy and licensing gates

Before any remote provider can be activated:
1. Verify current official pricing and account-specific free entitlement.
2. Verify commercial-use terms, voice rights, retention and data-processing conditions.
3. Obtain explicit owner acknowledgment before script text leaves ICS.
4. Verify eligibility within the R$ 0 incremental-spend ceiling; otherwise keep disabled.
5. Store credentials only in a secret manager and verify egress/logging protections.
6. Run bounded tests and human listening review before approval.

For local providers, verify exact model card/license, engine license, model/config hashes, runtime limits and deployment/distribution obligations. A free model is not automatically a free or compliant hosting path.

No billing enablement, API call, credential creation, model download, GPU rental, cloud provisioning or external text transfer is authorized.

## 7. Test requirements

Test provider allowlisting and unsupported providers; catalog-only versus implemented adapters; OIDC owner and scopes; role isolation; secret rejection; exact narration text/hash; stale/revoked approval blocking; approval invalidation after provider/model/voice/config change; explicit selection and no fallback; ambiguous outcomes without automatic retry; idempotency/concurrency; cost/privacy blocking; and rollback to a previously approved profile without mutating history.

## 8. Non-goals and release status

This ADR does not implement or approve any provider adapter, Piper Helena synthesis/commercial use, Google/Azure/ElevenLabs account connection, credentials/billing, audio generation/storage, rendering or publication.

The VoiceRegistry remains metadata-only. PR #133 introduces owner-scoped cloud routes and browser governance controls for profile registration, evaluation, rights, provenance, remote data acknowledgment, approval, activation and revocation. PR #135 adds versioned editorial role assignments; PR #137 adds side-by-side candidate metadata comparison. These controls do not dispatch to a provider. The authenticated browser workspace requests the narrow voice scopes defined above. ADR-009 and ADR-010 continue to govern voice approval and audio artifact lifecycle. Production narration remains blocked until all gates are independently passed.
