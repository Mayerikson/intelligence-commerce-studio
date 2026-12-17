# ICS Voice Lab — checkpoint 2026-12-15

Status: experimental local TTS validation; not integrated into the ICS application.

## Objective

Find a commercially suitable Brazilian Portuguese female voice for faceless affiliate videos. Target voice profile:

- adult feminine voice;
- Brazilian Portuguese with low regional marking (not literally accentless);
- clean, broadcast/journalistic diction;
- medium, soft/velvety timbre;
- controlled, credible, expressive commercial delivery;
- natural pauses and consistent identity across scripts.

The local Kokoro voice Dora is a technical baseline only. The operator explicitly reported that its accent sounds too regionally marked and did not approve it as the final ICS voice.

## Work completed locally

Environment on Windows 10:
- Project folder: `%USERPROFILE%\\ics-kokoro`
- Python virtual environment: `.venv312` (Python 3.12)
- Kokoro: 0.7.16
- Misaki: 0.9.4
- NumPy: 1.26.4
- SoundFile installed and importable
- eSpeak NG executable present at `C:\\Program Files\\eSpeak NG\\espeak-ng.exe`, version 1.49.2
- eSpeak NG was added to PATH for the current CMD session.

### Portuguese generation defect and local workaround

Initial Portuguese inference returned only 6,000 samples (0.25 seconds) despite receiving the full text. English generation worked (150,600 samples / 6.28 seconds).

Inspection showed:
- Misaki `EspeakG2P.__call__` returns a tuple `(phonemes, None)`.
- Installed Kokoro `KPipeline.__call__` non-English branch assigned the entire tuple to `ps` instead of unpacking it.
- A local edit was made in `.venv312\\Lib\\site-packages\\kokoro\\pipeline.py`: changed `ps = self.g2p(graphemes)` to `ps, _ = self.g2p(graphemes)`.

After this local patch:
- Portuguese diagnostic: 166,800 samples / 6.95 seconds.
- English diagnostic: 150,600 samples / 6.28 seconds.
- Commercial script benchmark: 12.32 seconds of WAV audio; generation took 10.14 seconds on CPU; 24 kHz, PCM_16; output `outputs/TESTE_COMPLETO.wav`.
- The user supplied the generated WAV and confirmed listening/continued evaluation.

Important: this patch exists only in the local virtual environment's installed third-party package. It has NOT been committed, packaged, or integrated into ICS. Do not silently vendor or ship this patch. Before production use, reproduce the issue in a clean environment, verify upstream compatibility/version behavior, and implement a maintained adapter or dependency pin with tests if justified.

## Voice evaluation

- Kokoro `pf_dora` generated valid Portuguese audio after the local workaround.
- The user did not approve Dora's regional accent for the target brand voice.
- Speed variants 0.95 / 1.00 / 1.05 were proposed; a final comparative listening evaluation is not recorded as completed.
- No final voice is approved. No production TTS provider is selected.

## Reuse opportunity: Biblr / Google Gemini TTS

The Biblr project previously used a Google Gemini TTS voice profile named Charon, with the documentary preset `m-documentario-charon` / `charon-documentary-v1` (historical project context; verify against Biblr's current source before reuse).

Decision for ICS:
- Investigate reuse of the existing Gemini TTS provider integration and voice-selection mechanism, rather than building a separate inference stack or requiring local GPU.
- Test female voice candidates against the same commercial script and the defined journalist-like profile.
- Verify the current API model, supported voice names, Portuguese quality, usage pricing, account/key availability, and licensing/terms before generation.
- Never copy API keys into source control or this checkpoint.
- Do not assume Gemini API generation is free.
- Keep Biblr unchanged; reuse should be through a documented/shared provider capability only if architecture and licensing permit.

Qwen3-TTS VoiceDesign and VoxCPM2 remain roadmap candidates for a cloud GPU experiment. Earlier VoxCPM2 attempt failed with CUDA out-of-memory on a 14.56 GiB GPU; no successful voice generation was established. Do not repeat on constrained hardware.

## Next actions

1. Inspect the Biblr repository's current Gemini TTS adapter/configuration and confirm the Charon preset and authentication flow.
2. Inspect the official current Gemini TTS API voice catalogue and pricing.
3. Create an isolated ICS Voice Lab CMD client that reads the API key from an environment variable, never from a committed file.
4. Generate the same 10–15 second commercial script with a small, verified set of female voice candidates.
5. Compare naturalness, regional accent, journalistic diction, warmth, authority, persuasion, latency, and measured API cost.
6. Select a voice only after human listening approval. Until then, keep Dora as an unapproved local baseline.
7. Integrate into ICS only after provider, licensing, cost ceiling, error handling, and tests are approved.

## Explicit non-completions

- No TTS provider integrated into the ICS product.
- No cloud deployment or GPU rental created.
- No Gemini API request or charge confirmed in this experiment.
- No female Gemini voice auditioned or approved yet.
- No video generated or published.
- No affiliate sales/conversion result established.
- No Biblr source files changed as part of this Voice Lab checkpoint.

## Reproducibility / evidence

The local test scripts and WAVs remain on the operator's Windows machine under `%USERPROFILE%\\ics-kokoro`. They are not present in this repository branch. The WAV `TESTE_COMPLETO.wav` was user-provided in the conversation; it is not being committed here.

Reported successful commands:
- `python diagnostico_idioma.py` — English 6.28 s; Portuguese 6.95 s after patch.
- `python benchmark.py` — 12.32 s output; 10.14 s generation; audio saved successfully.

This checkpoint records the state and next decisions; it does not claim production readiness.


## Atualização do operador — Piper Helena (16/12/2026)

### Pronúncia pontual
- O operador avaliou a pronúncia em português brasileiro em **4/5** num teste isolado.
- A palavra “prático”, anteriormente percebida como “praticó”, saiu corretamente na repetição com frases curtas e controladas.
- Esse resultado confirma somente a pronúncia do trecho testado; não comprova prosódia, naturalidade comercial ou aprovação final.

### Narração comercial contínua
- O operador ouviu uma narração comercial gerada pelo Piper Helena.
- A articulação foi aceitável, mas a entonação soou como locução jornalística.
- A entrega não transmitiu a energia convidativa de apresentadora/vendedora exigida para o conteúdo de afiliados.
- **Decisão: Helena permanece candidata técnica, mas não está aprovada para uso comercial.**

### Próxima ação autorizada
- Testar localmente via CMD um roteiro mais conversacional, com frases curtas, pontuação expressiva e ajuste moderado de velocidade.
- Não usar Kaggle nesta etapa.
- Não integrar, publicar ou tratar a voz como aprovada antes de nova avaliação humana.
- Se a prosódia continuar inadequada, encerrar a afinação de Helena e pesquisar o adaptador Gemini TTS já existente no Biblr, verificando modelo, catálogo de vozes, preço, elegibilidade e termos antes de qualquer chamada.
- Não assumir que Gemini TTS é gratuito e não realizar chamadas de API sem verificação e aprovação específica.

### Estado consolidado
- Kokoro Dora: **não aprovada** pelo sotaque regional percebido.
- Piper Helena: **candidata técnica / não aprovada** por prosódia comercial.
- Nenhuma voz TTS está aprovada para produção no ICS.
- Nenhum provider TTS está integrado ao produto.
- Nenhuma chamada Gemini, custo, publicação ou implantação foi realizada nesta etapa.
