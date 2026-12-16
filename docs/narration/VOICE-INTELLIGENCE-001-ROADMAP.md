# Voice Intelligence 001 — governed narration roadmap

**Status:** planned; benchmark evidence and production voice selection are not yet complete.  
**Priority:** P1 supporting capability. ICS-AFFILIATE-001 remains the sole principal P0 workstream.  
**Budget:** R$ 0 incremental.  
**Canonical benchmark:** [Kaggle Voice Benchmark operator guide](KAGGLE-VOICE-BENCHMARK.md) and [notebook](../../notebooks/kaggle/ICS-Voice-Benchmark.ipynb).

## 1. Current evidence boundary

As of 2026-12-16, PRs #75–#79 are merged. The repository contains narration governance, a corrected Piper licensing assessment and a reproducible benchmark notebook. This is implementation/documentation evidence, not proof that benchmark execution or listening evaluation has occurred.

The current operator guide establishes this order:

1. Kokoro-82M, Brazilian Portuguese `pf_dora`, three speed settings, in Kaggle.
2. Piper pt_BR-helena-medium as a separate local CPU comparison using the same sample.
3. VoxCPM2 deferred after a Tesla T4 out-of-memory result.
4. Qwen3-TTS VoiceDesign deferred until suitable compute/quota is available.

No production voice is approved by this roadmap. The actual benchmark CSV, WAVs and human listening scores are required before selection. WAVs and model weights must remain outside Git.

## 2. Product definition

Voice Intelligence is the governed narration capability for ICS. It converts an already approved, evidence-backed ContentPackage into a narration artifact. It does not own product facts, claims, scripts, campaign approval or publication.

The existing ContentEngine remains the source of truth for script and scene-plan content. Voice Intelligence consumes a specific immutable package revision and returns a separately reviewable audio artifact.

## 3. Voice registry

Each voice profile must be versioned and contain:

- Stable profile ID and revision.
- Locale/language and intended use.
- Engine/provider name and exact version.
- Immutable model revision and model/weights SHA-256.
- Model card, training-data/provenance reference and source URL.
- Engine, model-weight and dependency licenses; attribution obligations.
- Supported runtime/device, resource requirements and limitations.
- Human listening scores: Brazilian Portuguese accent, naturalness, intelligibility, authority/trust, warmth, expressiveness and listening comfort.
- Benchmark evidence reference, evaluator/date and approval state.

Missing license, model revision, provenance or quality evidence remains `UNKNOWN`; it must not be inferred from a model name or repository label.

## 4. Narration request and artifact contract

A narration request must bind to:

- ContentPackage ID, version and SHA-256.
- Approved script text hash.
- Voice profile ID and exact revision.
- Locale, output format and bounded generation settings.
- Idempotency key and request state.

The returned artifact record must include:

- Private storage key (never a public URL by default).
- Audio SHA-256, codec, sample rate, channels, duration and byte size.
- Engine/model revision and generation timestamp.
- Validation outcome and sanitized diagnostics.
- Link to the originating content and narration request.

Audio must be validated for non-empty payload, finite samples, supported format, bounded duration/size and expected sample rate. Persistence must support restart, backup and restore. Model files and generated audio are not committed to the repository.

## 5. Human review and safety gates

Narration generation does not approve the audio. A human must listen and approve/reject the exact artifact. Approval binds the content hash, voice profile revision and destination. Any material change invalidates approval.

Provider execution is disabled by default. No customer/private data may be sent to external inference. No autonomous posting, scheduling, DMs or account changes are part of this capability.

## 6. Delivery sequence

| Stage | Deliverable | Exit condition |
|---|---|---|
| A | Kokoro and Piper benchmark evidence | Actual CSV/WAVs and completed listening scores |
| B | Voice selection record | Owner-approved voice with pinned model and license evidence |
| C | Versioned voice registry | Schema, persistence and audit tests |
| D | Provider-neutral narration adapter | Contract tests, bounded execution, idempotency and disabled default |
| E | Private audio artifact storage | Hash/metadata validation and backup/restore |
| F | Human audio approval | Hash/version/destination-bound approval and invalidation tests |
| G | ContentEngine integration | End-to-end tests and Linux/Windows CI pass |

Stages C–G may be designed and implemented behind disabled feature gates where no benchmark result is required. Do not choose a production voice or enable a provider before Stage B.

## 7. Constraints

- R$ 0 incremental spend; no paid API, GPU rental, hosting or subscription without new explicit approval.
- No credentials, private data, model weights or WAV artifacts in Git.
- No model/provider activation in production based solely on benchmark throughput.
- Review engine license, model license, attribution, model card and immutable revision separately.
- Preserve the existing ContentEngine, content approval and publication gates.
- Voice Intelligence remains a supporting P1 capability; it must not interrupt the P0 affiliate delivery.

## 8. Immediate operator dependency

Run the existing Kaggle notebook for Kokoro and provide the generated metrics CSV and WAV samples for listening evaluation. Compare Piper Helena locally with the same sample. Until those artifacts and scores are reviewed, report voice selection as `NOT_DECIDED` and benchmark completion as `NOT_RUN`.
