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

The Streamlit page is a developer/test compatibility surface only. It is not the approved owner workflow and must not be exposed as the production interface. The owner must manage voice profiles through the authenticated browser application under `docs/CLOUD-ONLY-OWNER-CONTRACT-001.md`. Cloud API and browser UI integration for voice governance remain NOT IMPLEMENTED. No local installation, CMD/PowerShell, local database, or local server is required or permitted as an owner operating step.

## Local model provenance gate (2026-12-17)

The registry now requires local-provider profiles to bind the exact model and configuration SHA-256 values, a verifiable source reference, commercial-license evidence, reviewer identity, and explicit commercial-use confirmation before approval. Updating this provenance invalidates any prior approval/activation. The Voice Intelligence page exposes the metadata-only form; it does not inspect files, calculate hashes, download models, or assert that a license is valid. Operators must independently calculate hashes and verify the cited license. No Piper/Kokoro candidate is approved by this change.
