# ADR-010 — Audio Artifact Lifecycle and Storage Contract

**Status:** PROPOSED CONTRACT — documentation only; no provider, synthesis, binary storage, or export is implemented or enabled.
**Date:** 2026-12-17
**Depends on:** `ics.narration-request.v1` and ADR-009.
**Budget:** R$ 0 incremental. No hosted storage, paid TTS, GPU rental, or recurring service.

## 1. Context and scope

The current mainline can prepare a deterministic narration request from a currently approved Content Engine package. It binds the exact voice-over text to the package hash, approval hash, package/store versions, and destination. It deliberately does not select a provider or generate audio.

This ADR defines the provider-neutral lifecycle for a future audio binary and its manifest. It does not select a TTS engine and does not authorize synthesis. The intent is to prevent future provider work from inventing incompatible metadata, bypassing editorial approval, or storing audio in the generic JSON entity store.

## 2. Invariants

1. A generated audio artifact MUST reference one valid `NarrationRequest` and its current approval chain.
2. The request MUST be revalidated immediately before synthesis. A stale, revoked, altered, or superseded package MUST block generation.
3. The exact approved narration text MUST be synthesized. A provider MUST NOT rewrite, summarize, translate, or expand claims.
4. Provider, engine, voice, model revision, model/config hashes, and synthesis parameters MUST be explicit and reproducible.
5. Audio bytes MUST be stored separately from JSON metadata. Never persist WAV/base64 payloads in the generic revision/event store.
6. The artifact MUST be content-addressed by SHA-256. The digest MUST be recomputed from the bytes on write and read.
7. Generation success is not editorial approval. A human must listen to the exact immutable artifact and record a separate decision.
8. No artifact can be exported if the source package, offer, product, destination, approval, or rights state has become stale or revoked.
9. No implicit provider fallback, model download, API call, cloud upload, or paid resource creation.
10. No provider is approved by this contract. ADR-009 remains authoritative for provider/voice gates.

## 3. Lifecycle

| State | Meaning | Permitted transition |
|---|---|---|
| `NOT_GENERATED` | Current preflight only; no bytes exist. | `GENERATING` after provider and cost gates are explicitly satisfied. |
| `GENERATING` | One idempotent generation attempt is reserved. | `PENDING_REVIEW` or `GENERATION_FAILED`. |
| `GENERATION_FAILED` | Attempt failed; no approved artifact exists. | A new explicit attempt after diagnosis and quota checks. |
| `PENDING_REVIEW` | WAV and immutable manifest passed structural checks. | `APPROVED` or `REJECTED`. |
| `APPROVED` | A human approved this exact audio hash. | `INVALIDATED` if any upstream approval/provenance changes. |
| `REJECTED` | A human rejected this exact audio hash. | New explicit generation request only; never mutate/overwrite the rejected bytes. |
| `INVALIDATED` | Upstream package, approval, destination, product/offer evidence or rights changed/revoked. | Terminal for this artifact. Generate a new artifact from a new valid request. |
| `QUARANTINED` | Hash, format, metadata, path, or integrity check failed. | Terminal pending explicit forensic handling; never export. |

State changes MUST be append-only audit events. A new attempt or revised audio creates a new artifact identity; it does not overwrite previous bytes or approvals.

## 4. Manifest contract

The future manifest is versioned independently from the narration request. Minimum fields:

| Field | Requirement |
|---|---|
| `schema_version` | Fixed version string, e.g. `ics.audio-artifact.v1`. |
| `artifact_id` | Stable opaque identifier; unique per generated binary. |
| `request_id` | Existing narration request ID. |
| `request_hash` | SHA-256 of the canonical, checked narration request. |
| `content_package_id`, `content_package_version` | Exact source package identity. |
| `content_hash`, `approval_hash`, `destination` | Exact upstream approval and distribution binding. |
| `voice_over_sha256` | SHA-256 of the exact UTF-8 narration text. |
| `provider_id`, `engine_name`, `engine_version` | Explicit provider and runtime identity; no implicit defaults. |
| `model_id`, `model_revision` | Exact model identifier and immutable revision. |
| `model_sha256`, `config_sha256` | Hashes of exact model and configuration bytes where applicable. |
| `voice_id`, `language` | Explicit voice and language/locale. |
| `parameters` | Canonical allowlisted synthesis settings; secrets and credentials forbidden. |
| `audio_sha256` | SHA-256 of the stored audio bytes. |
| `audio_format`, `codec`, `sample_rate_hz`, `channels`, `duration_ms`, `size_bytes` | Measured from the actual output, never trusted solely from provider metadata. |
| `storage_key` | Opaque storage key, not a user-controlled filesystem path or public URL. |
| `status`, `created_at` | Lifecycle state and UTC timestamp. |
| `review` | Separate reviewer identity, decision, timestamp, notes, and reviewed audio hash; absent until review. |

The manifest MUST NOT contain API keys, bearer tokens, signed URLs, raw model weights, or base64 audio.

## 5. Binary validation

Before a manifest can enter `PENDING_REVIEW`, the implementation MUST:

- enforce a configured maximum byte size and duration before accepting the artifact;
- validate RIFF/WAVE structure and supported codec/PCM encoding;
- parse sample rate, channel count, bit depth, frame count, and duration from the binary;
- reject empty, truncated, malformed, non-finite, or zero-frame output;
- reject unsupported sample rates, channel layouts, or encodings rather than silently transcoding;
- recompute SHA-256 after the final write and compare it with the manifest;
- read the stored bytes back and verify the same digest;
- ensure temporary files are removed after failed atomic writes;
- ensure paths cannot escape the configured artifact root (path traversal, symlink and overwrite protections);
- quarantine any mismatch and prevent preview/export.

No claim of audio quality or intelligibility can be inferred from a valid WAV header. Human listening remains mandatory.

## 6. Storage boundary

The generic Store remains the source of structured metadata and audit events, not binary audio.

A future storage port should expose only bounded operations such as:

- `put_new(artifact_id, bytes, expected_sha256)` — create-only, no overwrite;
- `read(artifact_id)` — return bytes for hash verification;
- `delete_quarantined(artifact_id, explicit_owner_action)` — only after retention/legal review.

The first implementation candidate is a local filesystem directory outside the repository and outside the web root, with restrictive owner-only permissions and a documented backup/restore procedure. This is a proposal, not a validated production store. Ephemeral cloud/container disks are not durable and MUST NOT be treated as such.

A future remote object store requires a separate ADR covering account ownership, access controls, encryption, region, lifecycle, backup/restore, egress, cost ceiling, deletion, and incident recovery. No remote bucket or account should be provisioned under this ADR.

## 7. Idempotency and concurrency

- The generation identity must bind request hash + provider/engine/model/voice identity + model/config hashes + canonical synthesis parameters.
- A unique constraint or atomic reservation must prevent concurrent workers from generating the same identity twice.
- A retry after an ambiguous provider timeout must not automatically reissue a potentially billable request.
- If the provider outcome is unknown, mark the attempt for reconciliation; do not assume no charge or no audio was produced.
- A new voice, model revision, parameter set, or text hash is a distinct artifact.
- The same artifact ID may never point to different bytes.

## 8. Human review and downstream eligibility

The reviewer must listen to the exact stored audio and record a decision against `audio_sha256`. The review should score pronunciation, naturalness, prosody, intelligibility, clipping/artifacts, pacing, brand suitability, and disclosure pronunciation.

Approval of the content package does not approve the voice or audio. Approval of an audio artifact does not authorize video rendering, platform upload, publication, or affiliate distribution. Those remain separate gates.

Before downstream use, the service must revalidate the current narration request, package approval, offer/product evidence, rights, destination, artifact digest, and audio review. Any upstream invalidation makes the artifact ineligible.

## 9. Operational and cost gates

Before implementation or provider activation, require:

1. ADR-009 provider/voice approval, including exact model/engine license and commercial-use basis.
2. A documented zero-cost path or explicit revised budget approval. The current R$ 0 constraint rules out billed TTS.
3. A validated target runtime and durable storage/backup strategy.
4. A human-reviewed audio benchmark using the same approved script across candidates.
5. Bounded request size, output duration, retries, concurrency, storage quota, and retention.
6. Tests for hash mismatch, malformed WAV, path traversal, symlinks, duplicate attempts, concurrent reservation, stale approvals, revoked rights, failed writes, and backup/restore.
7. An explicit owner action to generate audio. Never synthesize on page render or package generation.

## 10. Explicit non-goals

- No TTS provider or voice selection.
- No audio synthesis or model downloads.
- No model/API credentials or external network calls.
- No audio storage implementation or binary files in Git/SQLite JSON.
- No paid API, billing enablement, GPU rental, hosted endpoint, or recurring service.
- No voice cloning.
- No video rendering, subtitle timing, platform upload, publication, or distribution.

## 11. Decision

Adopt this document as the proposed provider-neutral contract for future audio artifacts. Keep the implementation blocked until ADR-009 provider, licensing, cost, runtime, and human voice-quality gates are satisfied. The existing narration preflight remains the only active narration capability.
