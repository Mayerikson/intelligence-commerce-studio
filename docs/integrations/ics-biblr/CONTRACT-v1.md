# ICS ↔ Biblr Handoff Contract v1

**Status:** contract defined; ICS local request builder implemented on branch; Biblr ingestion NOT IMPLEMENTED.  
**Date:** 2026-12-16.  
**Scope:** hand off one immutable, commercially approved ICS ContentPackage to Biblr for audiovisual production. No publication.

## 1. Canonical ownership

- ICS is authoritative for product/offer identity, evidence, claims, affiliate disclosure, script, CTA, destination and commercial approval.
- Biblr is authoritative for media orchestration, voice, images, audio, subtitles, rendering, technical validation and media artifact provenance.
- No shared SQLite/PostgreSQL database. Exchange immutable JSON documents and artifact references.
- Never let Biblr regenerate or rewrite the approved script. A request is a content input, not a prompt to create a replacement script.

## 2. Evidence from current code

ICS `ContentPackage` is deterministic and includes `content_id`, `version`, `brief`, `hooks`, `script`, `scenes`, `caption`, `call_to_action`, `affiliate_disclosure`, `quality_gates`, `requires_human_review` and `status`. Each scene has `order`, `visual_direction`, `voice_over`, `on_screen_text`, `evidence_ids`. The `content_hash` is SHA-256 of canonical JSON serialization of the dataclass payload.

The persisted ICS record separately contains product, offer and Product Intelligence IDs/revisions and the commercial approval. Approval is only `approved_for_manual_export` and binds content hash and destination. It is not approval to publish.

Biblr's current `State.add_episode` accepts only `id`, `titulo`, `tema`, `referencias`, `personagens`. The current pipeline normally runs `stage_script` and `stage_storyboard`, then its own `approval.is_approved` gate, narration and rendering. The internal approval hash covers `roteiro.json` plus `storyboard.json`. A simple CSV/episode import would therefore regenerate the approved ICS script and is not an acceptable integration.

## 3. Request schema

Canonical JSON Schema: [request.schema.json](v1/request.schema.json).

Required semantics:
- `request_id` is a stable trace identifier.
- `idempotency_key` identifies the exact immutable request. Reuse with the same payload returns the same job; reuse with a different payload is a conflict.
- `source` preserves the ICS package and upstream commercial revision IDs.
- `content_package.payload` is the exact serialized package; `content_hash` must be recomputed and checked before any Biblr workspace is created.
- `commercial_approval` must be current and match both payload hash and intended destination.
- `production.publication_enabled` is always false. No API keys, tokens, customer data or provider credentials are included.
- Locale initially `pt-BR`; aspect ratio and profile must agree (9:16/short_vertical_v1, 1:1/square_v1, 16:9/landscape_v1).

## 4. Biblr ingestion requirements

The new Biblr entrypoint must be additive and opt-in. It must:
1. Validate schema version, field bounds, package hash, scene order/uniqueness, evidence references, current commercial approval and idempotency before writing files.
2. Reject duplicate request IDs with different content and reject stale/revoked approval.
3. Materialize the approved package as a distinct external-content source record in the episode workspace; preserve the exact source JSON and SHA-256.
4. Map approved scene `voice_over` to the narration text, `visual_direction` to visual direction, `on_screen_text` to overlay text and `evidence_ids` to provenance. It must not call the LLM to regenerate script/storyboard.
5. Create Biblr-native `roteiro.json` and `storyboard.json` deterministically, then compute Biblr's internal approval hash. Do not mark the Biblr media/editorial approval as approved merely because ICS commercial approval exists.
6. Require the existing Biblr human approval gate against the exact imported script/storyboard before image, TTS or render stages. A human may approve the imported package after reviewing it in Biblr.
7. Invoke the existing Pipeline stages and renderer registry; do not implement another TTS or FFmpeg engine.
8. Force publication off, regardless of request fields or local defaults. The result is a private media artifact set, not a post or draft in a social account.

**Important implementation gap:** the current Biblr script/storyboard validators and review summary are designed for Biblr's editorial schema. The ingestion adapter must provide a deterministic, tested mapping into those internal structures and make the external-package mode skip `stage_script` and `stage_storyboard` only after validating the imported content. This mapping is not implemented by this document.

## 5. Result schema

Canonical JSON Schema: [result.schema.json](v1/result.schema.json).

The result returns the exact source hash, job/run IDs, pipeline version, status, private relative artifact paths, SHA-256, byte size, media metadata and technical quality checks. It must not return public URLs or absolute host paths. A missing artifact is not `READY`.

Statuses:
- `QUEUED`, `RUNNING`: work not finished.
- `WAITING_MEDIA_REVIEW`: technical render completed; Biblr human media review pending.
- `READY`: technical checks passed and Biblr media review approved for manual export.
- `BLOCKED`, `FAILED`, `CANCELLED`: no export-ready result.

ICS must separately re-check that the current package revision and approval still match `source_content_hash` before presenting artifacts as usable. If the ICS package is revised or approval revoked, mark the linked media stale; never mutate or silently rebind the original Biblr job.

## 6. Idempotency and security

- Key derivation recommended: SHA-256 over canonical JSON containing ICS package ID, record version, content hash, destination, aspect ratio, output profile and requested voice profile revision.
- Store request payload hash separately from the idempotency key.
- Conflicting key/payload is HTTP 409 or equivalent typed conflict.
- All filesystem paths are generated by Biblr from validated opaque IDs; reject path separators, traversal, symlinks/reparse points and external output destinations.
- Persist state before/after execution so restart does not duplicate TTS calls. An uncertain paid attempt remains uncertain and must not be retried automatically.
- Credentials remain local to Biblr. No secrets in handoff JSON, logs or results.
- No external TTS provider is activated by this contract. Existing provider, rights, consent and cost gates remain mandatory.
- Keep the R$ 0 incremental budget. Local/offline validation first; any paid call or hosted resource needs new explicit approval.

## 7. Human gates

Two approvals remain distinct:
1. ICS commercial approval: truth of claims, product/offer evidence, affiliate disclosure, media rights declarations and destination.
2. Biblr media/editorial approval: exact imported script/storyboard and final audiovisual artifact, voice/asset rights, technical quality.

Neither approval substitutes for the other. The Biblr approval hash is over its native script/storyboard. Final media review must bind the output hashes and source ICS content hash.

## 8. Delivery plan and current status

| Deliverable | Status |
|---|---|
| Contract v1 semantics and JSON schemas | Defined; JSON syntax checked |
| ICS hash-bound request builder and deterministic JSON serializer | IMPLEMENTED on this branch; tests authored, NOT_RUN |
| Biblr external package ingestion and deterministic mapping | NOT_IMPLEMENTED |
| Biblr media approval bound to final artifact | NOT_IMPLEMENTED |
| Result exporter/private artifact handoff | NOT_IMPLEMENTED |
| End-to-end test with synthetic package, offline TTS and placeholder images | NOT_RUN |
| Windows native test | NOT_RUN |
| Real provider, paid rendering, deployment, publication | BLOCKED / NOT AUTHORIZED |

Next implementation order:
1. Validate the ICS request against the JSON Schema in CI and run the authored offline tests for content hash, stale approval, destination, timestamp and idempotency.
2. Add Biblr import-only domain function and deterministic mapping tests without running media providers.
3. Add an explicit `run imported` path that skips LLM script/storyboard regeneration, but still requires Biblr's human approval.
4. Add a result manifest with private relative paths and SHA-256.
5. Run synthetic offline end-to-end tests, then Linux/Windows CI. Do not activate paid providers or publication.


## 9. ICS implementation status — 2026-12-16

The branch now contains `src/affiliate_automation/integrations/biblr.py` with `build_biblr_request` and deterministic serialization. It loads the persisted package, checks the package SHA-256, exact approval decision/hash/destination, current product and offer revisions, current Product Intelligence shortlist, ordered scenes and evidence references. It derives a stable idempotency key from package identity/hash and production profile; publication is hard-coded false. It does not mutate the Store, write a file, contact Biblr or invoke a media provider.

Offline tests were added in `tests/python/test_biblr_integration.py` for request generation, no store mutation, stable idempotency, aspect-ratio/profile mismatch, stale offer revision, payload tampering and deterministic JSON. These tests have **NOT_RUN** because a checkout/CI execution was not available in this session. Do not report PASS until the repository test workflow runs them.
