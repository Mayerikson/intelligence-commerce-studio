# Piper pt_BR — isolated local proof-of-concept plan

**Status:** READY FOR LOCAL OPERATOR TEST; not a production integration.  
**Date:** 2026-12-16  
**Budget:** R$ 0 incremental.  
**Target:** Windows x64, isolated Python environment, CPU inference, Brazilian Portuguese.

## 1. Exact candidate and licensing evidence

- Engine: `piper-tts==1.9.2`. PyPI published 1.9.2 on 2026-12-15 and provides a Windows x86-64 CPython abi3 wheel. PyPI declares GPL-3.0-or-later.
- First voice: `pt_BR-cadu-medium`. The current official Piper `COMMERCIAL_USE.md` lists it in the rdh fine-tuned group with CC0 dataset licensing.
- Alternate voice: `pt_BR-faber-medium`. The official list includes it in the hifi_tts_92 group; that group requires attribution to the CC BY 4.0 Hi-Fi TTS base dataset.
- The exact voice files must be downloaded from a pinned immutable Hugging Face repository revision. Keep the matching `MODEL_CARD` beside the model and verify its `Training` section identifies the expected base. Reject a copy whose card says it was fine-tuned from U.S. English Lessac.
- Save SHA-256 hashes for the ONNX model and JSON config. Never trust a mutable `main` branch or just the voice filename.
- The engine's GPL license is separate from the voice dataset/model license. This local POC does not decide whether ICS may redistribute or bundle the engine. Production distribution/deployment requires a separate review.

Official references:
- Engine and license: https://pypi.org/project/piper-tts/1.9.2/
- Official commercial voice list: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md
- Voice licensing explanation: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
- Official CLI: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md
- Official Python API: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md
- Voice repository: https://huggingface.co/rhasspy/piper-voices

## 2. Isolation rules

- Do not modify the ICS `.venv`, `pyproject.toml`, requirements, CI or deployment.
- Do not place model files in Git, the repository, or the operational Store.
- Do not use cloud TTS or transmit scripts.
- Do not install Piper globally.
- Use a dedicated folder such as `%USERPROFILE%\ics-piper-poc`.
- The POC uses a short, synthetic sample script only; do not use customer, private, or unpublished campaign data.
- Model acquisition is a separate explicit action. Do not let the app download models at runtime.

## 3. Windows CMD setup

Run in **Command Prompt (CMD)**, not PowerShell:

```bat
mkdir "%USERPROFILE%\ics-piper-poc"
cd /d "%USERPROFILE%\ics-piper-poc"
py -3.13 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install "piper-tts==1.9.2" "huggingface_hub[cli]"
python -m pip show piper-tts
python -m piper_tts --help
```

Do not proceed if the installed version is not exactly 1.9.2 or if pip resolves a source build instead of the expected Windows x86-64 wheel without a deliberate review.

## 4. Pin and acquire the voice

1. Open the official model repository and identify the current commit SHA for the Cadu directory.
2. Inspect `pt/pt_BR/cadu/medium/MODEL_CARD` at that exact commit. Confirm:
   - the card identifies the Cadu voice and Brazilian Portuguese;
   - dataset license is CC0;
   - training chain says the CC0 rdh base, not Lessac;
   - the card and model are from the same immutable commit.
3. Record the full commit SHA in the POC evidence.
4. Download only from that pinned revision. Example (replace the placeholder only with the verified 40-character SHA):

```bat
hf download rhasspy/piper-voices --revision <VERIFIED_COMMIT_SHA> --include "pt/pt_BR/cadu/medium/*" --local-dir models
```

5. Preserve the downloaded MODEL_CARD and source URL. Calculate file hashes:

```bat
certutil -hashfile "models\pt\pt_BR\cadu\medium\pt_BR-cadu-medium.onnx" SHA256
certutil -hashfile "models\pt\pt_BR\cadu\medium\pt_BR-cadu-medium.onnx.json" SHA256
```

If filenames or paths differ, inspect the downloaded directory; do not rename files blindly. If the card is absent, training base is ambiguous, or SHA/revision cannot be pinned, stop.

## 5. First synthesis

After verifying the exact files, use the official CLI syntax (adjust the model path only to match the verified download):

```bat
python -m piper_tts -m "models\pt\pt_BR\cadu\medium\pt_BR-cadu-medium.onnx" -f "output\poc-cadu.wav" -- "Olá! Este é um teste de narração em português brasileiro. Confira as características, as condições e as informações disponíveis antes de decidir."
```

Create the `output` directory first. This is a one-off command; for repeated synthesis, evaluate the Python API or a long-lived isolated process only after the quality gate.

## 6. Automated file checks

Use Python's standard library to inspect the output:

```bat
python -c "import wave; p=r'output\poc-cadu.wav'; w=wave.open(p,'rb'); print({'channels':w.getnchannels(),'sample_width':w.getsampwidth(),'sample_rate':w.getframerate(),'frames':w.getnframes(),'seconds':round(w.getnframes()/w.getframerate(),2),'compression':w.getcomptype()}); w.close()"
certutil -hashfile "output\poc-cadu.wav" SHA256
```

Acceptance:
- valid RIFF/WAVE file;
- PCM, one or two channels, non-zero frames;
- expected sample rate from the model config (record actual value; do not hardcode a guess);
- duration is plausible for the text and no empty/truncated output;
- stable successful execution on repeated runs;
- no outbound network connection during synthesis after model acquisition;
- no crash, runaway memory use or unacceptable latency on CPU.

## 7. Human listening evaluation

Listen to the WAV and score each dimension from 1 to 5:

| Dimension | What to inspect |
|---|---|
| Brazilian Portuguese pronunciation | vowels, consonants, common words, product names and numbers |
| Naturalness | prosody, rhythm, emphasis and sentence transitions |
| Intelligibility | clarity at normal phone-speaker volume |
| Artifacts | clicks, clipping, metallic sound, mispronunciation, abrupt cuts |
| Long-form stability | consistency across a 60–90 second script |
| Suitability for commercial short-form content | credible, clear, not excessively robotic |

Test a fixed, non-sensitive script containing punctuation, currency, percentages, acronyms, URLs spoken as words, and common Brazilian names. Do not put unverifiable claims in the test text. Compare Cadu and Faber only if the latter's attribution can be preserved with the artifact.

Suggested local gate: no critical pronunciation or clipping issue; intelligibility and commercial suitability at least 4/5; owner listening approval recorded. The scores are a proposed test threshold, not measured results.

## 8. Evidence to return

Record:
- Windows edition/build and CPU/RAM;
- Python version and architecture;
- exact Piper version and wheel filename;
- immutable voice repository commit;
- exact MODEL_CARD contents or archived copy;
- engine license and model/dataset license notes;
- model/config SHA-256;
- WAV SHA-256, size, duration, sample rate and channels;
- synthesis elapsed time and peak memory if measured;
- human listening scores and observations;
- network-isolation result;
- whether a second run produced valid audio.

## 9. Exit decision

- **POC PASS:** local synthesis and audio quality pass. Proceed to a separate provider-adapter design, still isolated from the ICS runtime.
- **POC FAIL:** keep voice generation blocked and compare another permissively licensed local engine/model.
- **Cloud:** remains NOT TESTED. Windows local success does not establish Streamlit Community Cloud viability, persistent storage, memory headroom or audio delivery after restart.
- **Production:** remains BLOCKED until package-hash binding, explicit human approval, durable artifact storage/backup, provider isolation, license/distribution review, Linux/cloud runtime tests and regression CI are implemented and pass.

No automatic publication, video rendering, OpenPost integration, paid service or production data access is part of this POC.
