# Voice Intelligence 001 — governance registry

**Status:** implementation candidate; no production voice/provider approved.
**Budget:** R$ 0 incremental.
**Scope:** persistent metadata, rights and review governance only. No synthesis, provider calls, credential storage, audio assets or publication.

## Reuse assessment — Biblr

Reviewed Biblr `Mayerikson/Biblr` at main commit `7d25245e09b1d386838735ad2d76100fa3972682`.

Useful patterns identified:
- provider/model/voice identity is explicit and version-bound;
- provider data-processing acknowledgment is separate from voice-use rights;
- human listening review and sample provenance are mandatory;
- configuration carries provider identity but API keys remain in environment;
- audio/reference hashes bind a review to exact bytes;
- revocation and external authority are separate from local profile metadata;
- TTS dispatch has bounded audio ingress and does not retry uncertain operations.

The ICS implementation reuses these governance concepts, not Biblr's runtime, voice cards, provider adapters, Charon-specific authority, credentials, model files or audio. Biblr's Gemini adapter exists in its voice module, but its configuration is disabled by default and its configured tariff is explicitly time-bounded. Its existence does not establish free usage, current price, account eligibility or permission to send ICS campaign text. No Gemini call or credential reuse is performed.

## Registry contract

Each profile is versioned in the existing append-only Store as `voice_profile` with:
- provider, model, voice, language and intended role;
- non-secret configuration only;
- status: candidate, under_evaluation, approved, active or revoked;
- separate voice-use rights evidence, local model/config SHA-256 provenance and commercial-license evidence, and remote data-processing acknowledgment;
- six human evaluation scores (1–5), reviewer and sample/text SHA-256;
- approval hash binding provider identity, review, rights and data-processing state;
- separate activation and revocation records.

Remote profiles cannot be approved without an explicit service-tier acknowledgment. Local profiles do not receive a remote-data acknowledgment. Both require independent rights evidence and a complete human evaluation. Local providers additionally require exact model/configuration hashes, a verifiable source, commercial-license evidence, and an explicit commercial-use confirmation before owner approval. All six evaluation scores must be at least 4/5 for the current gate; this is a workflow threshold, not an automatic voice-quality determination.

Any change to evaluation, rights or processing acknowledgment invalidates the prior approval and activation. Credentials are rejected from profile configuration. The registry never dispatches TTS.

## Release boundary

- A candidate record is not an approved voice.
- Approval is not activation.
- Activation does not itself authorize audio generation.
- Audio approval remains a separate future workflow.
- No provider, voice or model is selected by this PR.
- No campaign text leaves the application.
- No paid/free-tier assumption is made.

## Next gates

1. Pass exact-head Linux/Windows full baseline and Market Intelligence workflows.
2. Pass PostgreSQL Store contract and restore checks.
3. Streamlit operator page is now implemented locally: candidate registration, evaluation, rights evidence, remote data-processing acknowledgment, owner approval, activation and revocation. It is metadata-only and does not upload audio or invoke providers.
4. Continue the current Helena conversational audition or documentary research of Biblr's Gemini adapter; no generation until terms, current pricing, account eligibility and owner consent are independently verified.
5. Define a separate audio artifact store and review lifecycle before implementing TTS dispatch.


## Owner access boundary

The Streamlit page is a developer/test compatibility surface only. It is not the approved owner workflow and must not be exposed as the production interface. PR #133 and follow-up PRs #135/#137 implement the authenticated cloud API and browser owner workspace for voice governance. Deployment availability still depends on the identity-provider client issuing the dedicated voice scopes and on cloud deployment homologation. No local installation, CMD/PowerShell, local database, or local server is required or permitted as an owner operating step.

## Local model provenance gate (2026-12-17)

The registry now requires local-provider profiles to bind the exact model and configuration SHA-256 values, a verifiable source reference, commercial-license evidence, reviewer identity, and explicit commercial-use confirmation before approval. Updating this provenance invalidates any prior approval/activation. The Voice Intelligence page exposes the metadata-only form; it does not inspect files, calculate hashes, download models, or assert that a license is valid. Operators must independently calculate hashes and verify the cited license. No Piper/Kokoro candidate is approved by this change.


## Owner decision — Helena as the initial experimental candidate and provider portability (2026-12-17)

This owner decision supersedes the previous "next experiment" ordering above where it conflicts.

- **Initial candidate:** Piper `pt_BR-helena-medium`, for a controlled test only. This is not production approval, not an active production voice, and not authorization to synthesize, download model files, call an API, or incur a cost.
- The previously observed weakness remains recorded: the continuous narration sample sounded too much like a news journalist and lacked inviting seller/presenter energy. The owner has selected Helena to be the first candidate to evaluate further, not accepted its final quality.
- Exact model/configuration identity, source, SHA-256 values and applicable model/engine license must be independently verified before any test. No local command or workstation operation is part of the owner's operating workflow; any future test must run in an approved hosted environment or be performed by development/CI without asking the owner to operate a local runtime.
- If Helena fails the human quality gate, the owner must be able to select another voice profile without changing the Content Engine or downstream rendering contracts.


## Model artifact and commercial-rights review — Piper Helena (2026-12-17)

**Decision: remains an experimental candidate only. No approval, activation, download, synthesis or commercial use.**

Reviewed the current public repository for `brunodbarros/piper-tts-pt_BR-helena-medium`:
- Hugging Face repository metadata declares `license: mit`; the model card describes a pt-BR, medium, 22,050 Hz VITS/ONNX voice.
- The visible repository file list contains README, ONNX model, ONNX configuration and a sample WAV; it does not contain a Piper `MODEL_CARD`.
- The visible README does not identify the training dataset, dataset license, any fine-tuning base, speaker identity/consent, or a commercial voice-use grant.
- The MIT repository metadata is not, by itself, proof of the dataset's license, the speaker's consent, or the full training-chain rights.

The current Piper project documentation distinguishes the engine license from voice rights:
- The Piper engine is GPL-3.0-or-later.
- Piper grants no license over voice models; rights depend on training data and the person who trained the voice.
- The voice's `MODEL_CARD` identifies the dataset license and training lineage.
- The official Piper commercial-use list identifies `pt_BR-cadu-medium` and `pt_BR-faber-medium`, but does not list `pt_BR-helena-medium`. Absence from that list is not proof of infringement; it means the complete commercial training chain is not confirmed by that list.

Official evidence:
- Model repository and declared MIT metadata: https://huggingface.co/brunodbarros/piper-tts-pt_BR-helena-medium
- Piper voice licensing: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
- Piper commercial-use list: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md
- Piper engine repository/license: https://github.com/OHF-Voice/piper1-gpl

Required before any owner approval:
1. Obtain the exact training dataset URL and its license, plus the full fine-tuning/base-model lineage.
2. Obtain the model author's written confirmation of rights to the recordings and permission for commercial use of the resulting voice model; confirm speaker consent/authorization where applicable.
3. Obtain the matching `MODEL_CARD` or equivalent provenance record and retain it with the model.
4. Independently verify the exact model/configuration bytes and SHA-256 values, and the Piper engine version/license.
5. Complete a human audition and all six voice-quality scores; the registry's 4/5 threshold remains mandatory.

Until these gates are met, Helena remains `candidate`; the MIT tag must not be interpreted as commercial clearance. If evidence cannot be obtained, retain the candidate as ineligible and evaluate another voice through the existing provider-neutral profile workflow. No provider fallback or automatic activation is permitted.

### Provider portability

The architecture must be able to accommodate these provider families through explicit adapters:

| Provider | Catalog target | Current state |
|---|---|---|
| Piper local | `piper_local` | Experimental candidate only; exact model/license/runtime gates unresolved. |
| Google Cloud TTS | `google_cloud_tts` | Not integrated or approved. |
| Google Gemini TTS | `google_gemini_api` | Not integrated or approved; cost/entitlement must be verified. |
| Microsoft Azure Speech | `azure_speech` | Registry catalog candidate supported by PR #132; adapter is future work. |
| ElevenLabs | `elevenlabs` | Not integrated or approved; pricing, rights and data-processing terms unverified. |

Additional providers may be added through a reviewed adapter and explicit allowlist change. Listing a provider does not mean an adapter exists, or that it is free, eligible or approved. Provider credentials belong only in a server-side secret manager, never in profile metadata, browser payloads, manifests or logs.

The authenticated browser workspace must eventually let the owner register and compare candidates, select separate voices for roles such as seller and presenter, change provider/model/voice/configuration without modifying downstream content packages, retain history, deactivate a current choice and explicitly return to a previously approved profile. Changing provider, model revision, voice ID, locale or material synthesis parameters invalidates the affected approval and any audio artifact bound to the previous identity. No automatic fallback is allowed.

No Google, Azure or ElevenLabs API call, billing activation, credential provisioning, remote script transfer, audio synthesis, publication or commercial use is authorized. Incremental spend remains R$ 0.


## Cloud owner workspace and API (PR #133)

The authenticated Cloud owner workspace now exposes Voice Intelligence candidate registration, profile listing, human evaluation, rights evidence, local model/config provenance, remote data-processing acknowledgment, approval, activation and revocation. Cloud API routes are protected by the configured owner subject and dedicated OIDC scopes: `ics:voices:read`, `ics:voices:write`, `ics:voices:evaluate`, `ics:voices:approve`, and `ics:voices:activate`.

The implementation remains governance-only: no TTS dispatch, provider SDK, audio upload, script transfer, model download, synthesis, billing or publication. The browser's identity-provider client must be configured to issue the added voice scopes before these controls are available in a deployed environment. The local Streamlit view remains a developer interface, not the owner's operational workflow.


## Editorial role assignments (PR #135)

The registry supports explicit, versioned assignment of one active, integrity-checked voice profile to each canonical editorial role: `seller`, `presenter`, and `documentary_narrator`. The profile's declared role must exactly match the target role. Each assignment binds to the profile's approval hash; profile revocation, loss of active state, or approval drift marks the assignment stale/ineligible on read. Re-selecting the same profile with the same approval hash is idempotent. Reassignment is an explicit owner-confirmed action and creates a new revision. No automatic fallback, synthesis, provider dispatch or publication is performed.


## Candidate comparison workspace (PR #136)

The authenticated owner workspace includes a side-by-side metadata comparison for two distinct voice profiles. It displays provider/model/voice identity, locale and intended role, current state and rights confirmation, the six recorded human evaluation scores, a descriptive mean where all scores exist, reviewer, sample/text SHA-256 references and review timestamp. The mean is descriptive only and does not rank, approve, activate or select a profile. The comparison does not play audio, upload samples, call providers or transfer campaign text. Human listening and the owner's explicit governance decisions remain separate gates.


### Additional evidence surfaced in candidate comparison

The side-by-side view also surfaces rights evidence reference/reviewer/date, remote data-processing acknowledgment and service tier, and local model provenance (source, license evidence, commercial-use confirmation, model/config SHA-256). These are displayed as recorded metadata; the UI does not independently verify external licenses, rights documents or vendor terms. Missing evidence remains visibly unavailable and must be reviewed before owner approval.


### Comparison semantics clarification

Missing rights confirmation is rendered as “not informed”, an explicit negative confirmation as “not confirmed”, and a positive confirmation as “confirmed”. Local-model license provenance is marked pending when required metadata is absent; remote-provider profiles display the local model-file license field as not applicable rather than implying a local model artifact is missing. Provider/model/voice and locale/role identifiers omit absent components instead of rendering empty separators. These labels reflect registry metadata only and do not independently validate rights or vendor terms.
