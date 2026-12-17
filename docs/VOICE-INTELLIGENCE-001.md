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
- separate rights evidence and remote data-processing acknowledgment;
- six human evaluation scores (1–5), reviewer and sample/text SHA-256;
- approval hash binding provider identity, review, rights and data-processing state;
- separate activation and revocation records.

Remote profiles cannot be approved without an explicit service-tier acknowledgment. Local profiles do not receive a remote-data acknowledgment. Both require independent rights evidence and a complete human evaluation. All six evaluation scores must be at least 4/5 for the current gate; this is a workflow threshold, not an automatic voice-quality determination.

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


## Owner decision — initial candidate and provider portability (2026-12-17)

The owner selected Piper `pt_BR-helena-medium` as the first experimental voice candidate only. Helena is NOT APPROVED and NOT ACTIVE for production. The earlier negative prosody observation remains part of the evaluation record; the selection means "test Helena first", not "accept Helena's quality". Exact model/config hashes, source and commercial-use license must be verified before a test.

The owner requires provider portability: Google Cloud TTS, Google Gemini TTS, Microsoft Azure Speech and ElevenLabs must be representable in the provider-neutral catalog, with explicit adapters added only after separate implementation, terms, cost and security review. Azure Speech is not yet in the current provider allowlist. Provider catalog entries do not imply that an adapter is implemented, free, eligible or approved.

The authenticated browser owner UI must eventually support voice selection per intended role (e.g. seller/presenter), candidate comparison, provider/model/voice changes, retained history and explicit rollback to a previously approved profile. Switching provider/model/voice/config must invalidate the affected approval and any audio derived from the previous identity. No automatic fallback is allowed.

No provider credentials, model/audio binaries, API calls, downloads, billing activation or synthesis are permitted by this decision. Incremental spend remains R$ 0. The owner must not be asked to run local commands or install local software.
