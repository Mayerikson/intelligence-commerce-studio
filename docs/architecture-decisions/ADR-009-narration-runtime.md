# ADR-009 — Narration Runtime and Voice-Model Governance

**Status: DECISION GATED — no voice or TTS provider is approved for ICS production. Local experiments only; production integration and narration export remain blocked.**  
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
| Piper TTS | Yes; local neural inference | Official voice catalog includes `pt_BR`; Cadu medium model card reports one speaker and 22,050 Hz | Current Piper engine is GPL-3.0-or-later. The official Piper `COMMERCIAL_USE.md` now lists `pt_BR-cadu-medium` as CC0 in the rdh fine-tuned group, and `pt_BR-faber-medium` as CC0 in the hifi_tts_92 group (which requires attribution to the CC BY 4.0 base dataset). The exact downloaded MODEL_CARD must still be checked because older same-named model files may have a different training chain. GPL obligations for the engine must be assessed separately. | Best technical candidate. Permit a local POC with the exact current Cadu model card and pinned hashes. Production integration remains blocked until GPL obligations and deployment/distribution model are reviewed. |
| pyttsx3 / OS voices | Local system synthesizer | Voice availability depends on installed Windows SAPI / Linux eSpeak voices; no guaranteed Brazilian Portuguese voice or quality in the target cloud image | Python wrapper is permissive, but actual voice and platform runtime terms still need review. Legacy documentation lists platform-specific tested drivers, not a portable cloud guarantee. | Optional local fallback only; not the default cloud solution. |
| Edge TTS | No; sends text to an online speech service | Brazilian Portuguese voice catalog is available through Microsoft's service | Third-party network processing, upstream service terms/availability, and text disclosure require separate approval. A no-key client library does not establish a free or contractually supported commercial API. | Not enabled by default; requires explicit owner approval and privacy/terms review. |

### Source material reviewed

- Piper project and Python API: https://github.com/OHF-Voice/piper1-gpl and https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md
- Piper current package release metadata: https://pypi.org/project/piper-tts/
- Piper official voice inventory: https://github.com/rhasspy/piper/blob/master/VOICES.md
- Official Piper voice licensing: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
- Official Piper commercial-use list: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md
- Brazilian Portuguese Cadu model card: https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_BR/cadu/medium/MODEL_CARD
- Piper 1.9.2 PyPI release and Windows x86-64 wheel: https://pypi.org/project/piper-tts/1.9.2/
- pyttsx3 supported synthesizers: https://pyttsx3.readthedocs.io/en/latest/support.html
- Edge TTS project (online service client): https://github.com/janosch7/EdgeTTS

## 3. Provisional technical direction

Piper is the selected candidate for a controlled offline local POC, not an approved production dependency.

Reasons:
1. Local neural synthesis avoids transmitting approved scripts to an external provider.
2. The upstream Python API supports loading a model and writing WAV output.
3. Official voice inventory includes Brazilian Portuguese.
4. The model can be stored separately from source code and pinned by immutable revision and SHA-256.

However:
- The Piper engine is GPL-3.0. Do not import or bundle it into the ICS process/package until the repository's distribution and licensing strategy explicitly accepts the obligations.
- The official Piper commercial-use list now includes `pt_BR-cadu-medium` as CC0 in the rdh group. This is materially stronger evidence than the earlier review, but the exact downloaded MODEL_CARD must confirm that its `Training` section names the rdh base and not the old Lessac base. Keep the card beside the model. The project states it is not legal advice.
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

**Decision:** select Piper 1.9.2 as the local POC engine and `pt_BR-cadu-medium` as the first voice candidate. The official commercial-use list identifies Cadu's training chain as CC0 through rdh; the exact model card and hashes must be captured before synthesis. The engine remains GPL-3.0-or-later. Do not add Piper to mandatory dependencies, bundle model files, or activate a cloud provider. Production deployment remains blocked pending GPL distribution review, audio quality, runtime, persistence and security gates.

**Superseding next task:** execute the Kaggle comparison in [KAGGLE-VOICE-BENCHMARK.md](../narration/KAGGLE-VOICE-BENCHMARK.md) with [ICS-Voice-Benchmark.ipynb](../../notebooks/kaggle/ICS-Voice-Benchmark.ipynb). This cloud GPU benchmark supersedes the operator-local Windows POC as the active path because the owner workstation has no dedicated GPU. Keep Piper's local test as historical evidence only. After benchmark results, choose a provider and separately implement the provider adapter and hash-bound audio artifact persistence. Kaggle is not production hosting.


## 8. Reassessment — 2026-12-16

The previous version of this ADR incorrectly treated the Cadu model's CC0 dataset entry as insufficient evidence for commercial evaluation. The current official Piper commercial-use page now explicitly lists `pt_BR-cadu-medium` under voices fine-tuned from the CC0 rdh base, and `pt_BR-faber-medium` under voices fine-tuned from the CC BY 4.0 hifi_tts_92 base. The latter requires attribution to the base dataset. This updates the candidate assessment; it does not waive the instruction to inspect the exact `MODEL_CARD` file because same-named models downloaded before the late-2026 retraining may still derive from Lessac.

PyPI published Piper `1.9.2` on 2026-12-15 and provides a Windows x86-64 CPython abi3 wheel. This makes a local Windows proof of concept practical without adding a dependency to ICS. The version is pinned for the POC only; it is not added to `pyproject.toml` or the application runtime.

**POC configuration:** Piper `1.9.2`, first voice `pt_BR-cadu-medium`, model file outside the repository, immutable upstream revision, saved MODEL_CARD, model/config SHA-256, and a generated WAV whose header and audio quality are checked. Compare Cadu with Faber only if the attribution notice can be retained. No model is downloaded by application startup or a Streamlit rerun.

The POC can establish local feasibility and voice quality. It cannot establish that Streamlit Community Cloud has enough memory, CPU time, persistent disk or request limits. A separate deployment decision is required for cloud execution.


## 9. Cloud-first evaluation decision — 2026-12-16

The owner approved moving model comparison off the Windows workstation. The workstation has Ryzen 5 2400G, 16 GB RAM and integrated Radeon Vega 11 only; it is not a suitable target for large-model inference. A Kaggle GPU notebook is selected for temporary benchmarking, subject to account quota and accelerator availability. No paid cloud GPU, inference endpoint or always-on VM is authorized.

The comparison covers VoxCPM2 2B Voice Design, Qwen3-TTS 1.7B VoiceDesign and Kokoro-82M baseline. The same pt-BR product script and three voice personas are used where text-driven voice design exists. Kokoro's pf_dora is a fixed female voice and only speed variants are compared; do not present those as distinct designed personas. Collect actual GPU/VRAM, runtime, audio duration, RTF, peak allocated VRAM, WAV integrity and human listening scores. No benchmark result is claimed until the notebook is executed.


## 10. Current authoritative voice decision — 2026-12-17

This section supersedes earlier provisional selections and benchmark instructions in sections 7–9 where they conflict. The earlier Cadu/Kaggle/VoxCPM2/Qwen3 direction is retained as historical evaluation context, not the current execution order.

### Current candidate state

| Candidate | Evidence actually available | Current decision |
|---|---|---|
| Kokoro-82M `pf_dora` | Local Portuguese generation succeeded after a local-only patch to installed Kokoro/Misaki. The operator rejected Dora's regionally marked accent for the ICS brand. Speed variants 0.95/1.00/1.05 were proposed, but a final comparison is not recorded. | NOT APPROVED. Do not treat Kaggle as the active next step. |
| Piper `pt_BR-helena-medium` | Local CPU pronunciation spot check scored 4/5 on one isolated test. A continuous commercial narration was then heard by the operator; pronunciation was acceptable, but prosody sounded like a news journalist and lacked the inviting energy required for a product presenter/seller. | TECHNICAL CANDIDATE ONLY; NOT APPROVED. Next experiment is a conversational script with short phrases, expressive punctuation and moderate speed adjustment, locally via CMD. |
| Piper Cadu/Faber | Earlier licensing/model-card research supports only model-specific conditional evaluation; no current human audition result for the ICS brand is recorded. | NOT THE ACTIVE TEST. Do not download or substitute these models without a new explicit decision and exact model-card/hash review. |
| Gemini TTS via Biblr reuse | A reuse opportunity was identified. The current Biblr adapter/preset, API model, voice catalogue, account eligibility, pricing and terms have not yet been verified in this project checkpoint. | RESEARCH ONLY. No API call, credential use, generation or cost is authorized by this ADR. |
| VoxCPM2 / Qwen3-TTS | Earlier roadmap candidates; VoxCPM2 previously OOMed on a 14.56 GB T4; no accepted comparative audio result. | DEFERRED. Do not spend Kaggle quota on these now. |

### Next controlled experiment

1. Use the existing local Piper Helena model files only if they are still present and their exact model/config hashes can be recorded; do not download automatically.
2. Keep the commercial test script's claims unchanged and use the same text across variants.
3. Create a conversational delivery variant using shorter phrases and expressive punctuation. This is a delivery-format experiment, not permission to add claims or invented product experience.
4. Compare a small, bounded set of moderate speed settings. Record Piper version, model/config SHA-256, generation time, WAV sample rate/channels/duration and file hash.
5. The owner must listen and score pronunciation, naturalness, prosody, warmth, authority, clarity, persuasive energy and willingness to continue listening. A 4/5 pronunciation spot check does not imply overall approval.
6. If prosody remains unsuitable, stop tuning Helena and research the existing Biblr Gemini TTS adapter and current official pricing/voice catalogue before any generation. Do not assume an API is free.

### Hard release gates

- No TTS provider or voice is approved for production today.
- No model weights, WAV files, API credentials or third-party package patches are committed.
- No automatic model download, external API call, billing, paid fallback, cloud GPU or persistent service is permitted.
- No audio generation from an unapproved or stale package. Any future request must bind the exact approved package hash and destination.
- Human listening approval of the audio is required separately from content-package approval.
- No video render, platform upload, publication or distribution is enabled by a successful voice test.

### Decision status

The current work is voice-governance reconciliation and a local, zero-cost quality experiment. It does not close narration production, audiovisual rendering or distribution. The production provider remains unselected.


## 11. Owner decision — Helena as the initial experimental candidate (2026-12-17)

This owner decision supersedes the previous "next experiment" ordering in section 10 where it conflicts.

- **Initial candidate:** Piper `pt_BR-helena-medium`, for a controlled test only. This is not a production approval, not an active production voice, and not authorization to synthesize, download model files, call an API, or incur a cost.
- The previously observed weakness remains recorded: the continuous narration sample sounded too much like a news journalist and lacked inviting seller/presenter energy. The owner has selected Helena to be the first candidate to evaluate further, not accepted its final quality.
- The exact model/configuration identity, source, SHA-256 values and applicable model/engine license must be independently verified before any test. No local command or workstation operation is part of the owner's operating workflow; any future test must run in an approved hosted environment or be performed by the development/CI process without asking the owner to operate a local runtime.
- If Helena fails the human quality gate, the owner must be able to select another voice profile without changing the Content Engine or downstream rendering contracts.

### Provider portability requirement

Voice selection is provider-neutral. The initial provider families the architecture must be able to accommodate are:

| Provider family | Catalog identity | Runtime status |
|---|---|---|
| Piper local | `piper_local` | Experimental candidate only; exact model/license/runtime gates remain open. |
| Google Cloud TTS | `google_cloud_tts` | Not integrated or approved. |
| Google Gemini TTS | `google_gemini_api` | Not integrated or approved; cost/entitlement must be verified before any use. |
| Microsoft Azure Speech | `azure_speech` | Not currently in the registry allowlist; adapter and governance support are future work. |
| ElevenLabs | `elevenlabs` | Not integrated or approved; pricing, rights and data-processing terms must be verified. |

Additional providers may be added through explicit, separately tested adapters. Listing a provider does not mean the adapter exists or that its free/paid eligibility is known.

A voice profile binds provider ID, model ID/revision, voice ID, locale, intended role, non-secret configuration, rights/license evidence, data-processing acknowledgment when remote, sample/text hashes, evaluation, owner approval and lifecycle history. Provider credentials are held only in a secret manager and never in the voice registry, browser payloads, manifests or logs.

### Browser owner controls

The authenticated browser workspace must eventually let the owner:
- register and compare candidates from supported providers;
- choose a voice independently for roles such as seller and presenter;
- change provider/model/voice/configuration without modifying downstream content packages;
- retain prior profiles and history, deactivate the current choice, and explicitly return to a previously approved profile;
- see provider status, price/zero-cost eligibility, license evidence and data-processing implications before selection.

Changing provider, model revision, voice ID, locale or synthesis configuration invalidates approval for the affected profile and any audio artifact bound to its prior identity. A fallback provider must never be selected automatically. Switching is an explicit owner action after rights, privacy, cost, provider adapter and audio review gates pass.

**No Google, Azure or ElevenLabs API call, billing activation, credential provisioning, remote script transfer, audio synthesis, publication or commercial use is authorized by this decision.** The current incremental-spend ceiling remains R$ 0.
