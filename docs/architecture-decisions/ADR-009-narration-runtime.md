# ADR-009 — Narration Runtime and Voice-Model Governance

**Status: PROPOSED — research complete; implementation and provider activation not authorized by this ADR.**  
**Date:** 2026-12-16  
**Depends on:** PR #73 (persisted, evidence-first ContentEngine)  
**Budget:** R$ 0 incremental  
**Scope:** local/offline narration for an already approved ContentEngine package; no video rendering or distribution.

## 1. Context

PR #73 now persists deterministic scripts and scene-level voice-over text. The next missing capability is producing a narration audio artifact without losing the evidence and approval chain.

The runtime must:
- accept only a currently approved package and bind output metadata to its exact SHA-256 and destination;
- synthesize Brazilian Portuguese (`pt_BR`) without sending script text to a third party by default;
- operate without paid APIs or recurring hosting;
- support the target runtime and deliver a downloadable WAV artifact;
- record engine version, voice/model ID, model revision and SHA-256, synthesis parameters, output SHA-256, sample rate, channels and duration;
- fail closed when a voice model's commercial-use license or package approval is unknown;
- never rewrite the approved script or infer missing product claims.

The current target architecture is browser-first Streamlit Community Cloud. A provider that only works on the developer's workstation is not sufficient for cloud readiness. No cloud deployment is assumed by this decision.

## 2. Candidate evaluation

| Candidate | Offline | pt_BR evidence | License / governance | Decision |
|---|---|---|---|---|
| Piper TTS | Yes; local neural inference | Official voice catalog includes `pt_BR`; Cadu medium model card reports one speaker and 22,050 Hz | Current Piper engine repository is GPL-3.0. The Cadu model card identifies its training dataset as CC0 but does not itself provide a sufficiently explicit standalone commercial license grant for the model weights. Each model card must be checked separately. | Best technical candidate for an isolated evaluation, but BLOCKED for product integration until GPL obligations and exact model-weight rights are accepted and documented. |
| pyttsx3 / OS voices | Local system synthesizer | Voice availability depends on installed Windows SAPI / Linux eSpeak voices; no guaranteed Brazilian Portuguese voice or quality in the target cloud image | Python wrapper is permissive, but actual voice and platform runtime terms still need review. Legacy documentation lists platform-specific tested drivers, not a portable cloud guarantee. | Optional local fallback only; not the default cloud solution. |
| Edge TTS | No; sends text to an online speech service | Brazilian Portuguese voice catalog is available through Microsoft's service | Third-party network processing, upstream service terms/availability, and text disclosure require separate approval. A no-key client library does not establish a free or contractually supported commercial API. | Not enabled by default; requires explicit owner approval and privacy/terms review. |

### Source material reviewed

- Piper project and Python API: https://github.com/OHF-Voice/piper1-gpl and https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md
- Piper current package release metadata: https://pypi.org/project/piper-tts/
- Piper official voice inventory: https://github.com/rhasspy/piper/blob/master/VOICES.md
- Brazilian Portuguese Cadu model card: https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_BR/cadu/medium/MODEL_CARD
- pyttsx3 supported synthesizers: https://pyttsx3.readthedocs.io/en/latest/support.html
- Edge TTS project (online service client): https://github.com/janosch7/EdgeTTS

## 3. Provisional technical direction

Piper is the strongest candidate for a controlled offline quality evaluation, not an approved production dependency.

Reasons:
1. Local neural synthesis avoids transmitting approved scripts to an external provider.
2. The upstream Python API supports loading a model and writing WAV output.
3. Official voice inventory includes Brazilian Portuguese.
4. The model can be stored separately from source code and pinned by immutable revision and SHA-256.

However:
- The Piper engine is GPL-3.0. Do not import or bundle it into the ICS process/package until the repository's distribution and licensing strategy explicitly accepts the obligations.
- The Cadu model card states dataset license CC0, but that alone is not a clear grant for the resulting model weights. Do not infer model commercial-use rights from dataset licensing or the repository's top-level metadata.
- Model weights are approximately 63 MB for the Cadu medium model in the reviewed voice catalog; the engine wheel is also a substantial runtime dependency. Do not download either automatically at application startup.
- The free Streamlit hosting environment has not been validated for persistent model storage, memory, CPU throughput or long-form audio generation.
- A separately operated Piper process may reduce code-coupling, but it does not remove the need to comply with the engine and model licenses.

## 4. Required architecture if the gates are resolved

```text
Approved ContentPackage
  └─ exact content_hash + destination + approval record
       └─ NarrationRequest (immutable)
            └─ NarrationProviderPort
                 └─ separately configured local Piper runtime
                      └─ WAV artifact
                           └─ metadata + output SHA-256
```

- NarrationRequest must reference the approved package ID/version/hash and destination.
- Provider configuration must pin the engine release, model revision, model/config file hashes, voice ID, language, sample rate, speed and synthesis settings.
- Model files live outside Git and are never fetched implicitly by a Streamlit rerun.
- Synthesis runs as an explicit owner action, not during page render, background polling or package generation.
- The output is a WAV file with validated RIFF header, PCM format, sample rate, channel count, non-zero frames and bounded size/duration.
- Metadata records input package hash, approval record, provider/model identity, all parameters, generated timestamp, output hash and artifact size.
- A package edit, new package version, changed product/offer/PI version, changed destination or revoked approval makes the narration artifact ineligible for downstream use.
- No model may rewrite, summarize or expand the approved voice-over text during synthesis.
- No automatic upload to OpenPost, social platforms or external storage.

## 5. Gates before implementation

1. **License gate:** obtain a clear, documented commercial-use basis for the exact pt_BR model weights and record required attribution; explicitly assess GPL-3.0 obligations for the selected Piper deployment/distribution model.
2. **Runtime gate:** demonstrate that the target zero-cost runtime can install/run the pinned engine, load the pinned model, synthesize long scripts within memory/time limits, and retain or deliver WAV files reliably after restart.
3. **Quality gate:** compare approved sample text for pronunciation, prosody, clipping, silence, intelligibility and long-form consistency. Human listening review is mandatory; model metadata is not a quality score.
4. **Security/privacy gate:** prove no outbound network calls occur during synthesis; model acquisition is a separate, explicit, hash-verified setup action.
5. **Persistence gate:** define durable artifact storage and backup/restore behavior. Do not store large base64 WAV blobs in the generic JSON Store or rely on ephemeral container disk.
6. **Approval gate:** require current package approval and exact content hash before synthesis; require separate human review of the resulting audio before video/export.

## 6. Explicit non-goals

- No paid cloud TTS, API subscription, hosted endpoint or recurring cost.
- No Edge TTS activation or script transmission to Microsoft.
- No automatic download of voice models or binaries.
- No voice cloning or imitation of a real person.
- No automatic video rendering, subtitles timing claims, OpenPost draft creation or publication.
- No change to the existing Product Intelligence, commercial-v1 scoring, content package or human approval gates.

## 7. Decision and next action

**Decision:** keep narration provider selection in PROPOSED/BLOCKED state. Piper is the first candidate for a local, isolated proof of concept, subject to exact model licensing and GPL compliance. Do not add Piper to mandatory dependencies, do not bundle model files, and do not activate any external provider.

**Next engineering task:** prepare a reproducible local proof-of-concept plan with pinned engine/model revisions and a licensing checklist. Only after the licensing and runtime gates pass should a separate implementation PR add a provider adapter and hash-bound audio artifact persistence.
