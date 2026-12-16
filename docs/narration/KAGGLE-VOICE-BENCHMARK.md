# Kaggle Voice Benchmark — operator guide

**Status:** notebook prepared; execution not yet performed.
**Budget:** R$ 0 incremental. No paid API, endpoint, GPU VM or hosted service is activated.
**Purpose:** compare expressive Brazilian Portuguese TTS candidates in temporary Kaggle GPU sessions before choosing an ICS narration provider.

## Deliverable

Notebook: [ICS-Voice-Benchmark.ipynb](../../notebooks/kaggle/ICS-Voice-Benchmark.ipynb)

It uses one fixed commercial sample text and three voice descriptions: sweet and trustworthy; energetic digital presenter; friendly, lightly robotic digital assistant.

## Engines

- **VoxCPM2:** 2B voice-design model. Official project documents 30 languages including Portuguese, natural-language voice design, Apache-2.0 code/weights and approximately 8 GB VRAM in the project's comparison. Kaggle GPU suitability must be established by an actual run.
- **Qwen3-TTS 1.7B VoiceDesign:** supports Portuguese and instruction-based voice design; official repo/model card identifies Apache-2.0. Notebook uses FP16 + SDPA rather than assuming BF16/FlashAttention2 compatibility.
- **Kokoro-82M:** lightweight Apache-2.0 baseline. Brazilian Portuguese female pf_dora is a fixed voice; it does not provide equivalent natural-language VoiceDesign. The notebook varies speed only, clearly marked as a baseline rather than three different characters.

## How to run in Kaggle

1. Sign in to https://www.kaggle.com/code.
2. Choose New Notebook.
3. Import the repository notebook, or download the .ipynb file from GitHub and upload it through Kaggle's notebook import.
4. In Notebook Settings, set Accelerator = GPU and enable Internet for package/model downloads.
5. Run the hardware diagnostic cell first. Record the actual GPU model and VRAM shown; do not assume P100 or T4.
6. Set ENGINE to exactly one of voxcpm2, qwen3, or kokoro.
7. Run the notebook from top to bottom. Use a fresh Kaggle session when changing engines, to avoid dependency conflicts.
8. If a model fails to load due to VRAM or dependency constraints, record the full error and stop that engine. Do not switch to paid inference or external API.
9. Listen to the generated WAVs. Download WAVs and the metrics CSV from /kaggle/working/ics_voice_benchmark before ending the session.
10. Repeat in a fresh session for the other engines. Consolidate the three CSVs and listening scores.

Kaggle documents free GPU notebook access and a weekly quota that is commonly 30 hours but may vary with demand/resources. Sessions and accelerator availability are limited; Kaggle is a benchmark environment, not an always-on production server. Stop sessions when finished.

## What the notebook measures

- exact GPU name and VRAM;
- Python and PyTorch versions;
- generation wall time;
- audio duration and real-time factor (generation seconds / audio seconds);
- peak allocated GPU memory;
- WAV sample rate, size and file path.

The operator must add human scores (1–5) for Brazilian Portuguese pronunciation, naturalness, authority, warmth, expressiveness and overall preference. A higher speed or a model-generated audio metric is not proof of commercial persuasion.

## Safety and cost controls

- No paid API, inference endpoint, VM, cloud GPU rental or billing setup.
- Kaggle quota is used only when a GPU session is started.
- No customer data, personal data or unpublished campaign content in the test prompt.
- Keep notebook private; do not publish WAVs or notebook outputs publicly without review.
- No model files or WAV artifacts are committed to the ICS repository.
- Benchmark success does not approve production deployment or publication.
- Any later always-on cloud inference design requires a separate cost/availability decision and explicit owner approval.

## Technical caveats

- VoxCPM2 official quick start currently requires Python >=3.10 and <3.13, PyTorch >=2.5 and CUDA >=12.0. Its published comparison reports ~8 GB VRAM; real peak usage depends on runtime and settings.
- Qwen3-TTS official examples use CUDA, dtype and attention options; Kaggle GPU type may not support BF16 or FlashAttention2 equally. The notebook uses FP16 and PyTorch SDPA; this is a compatibility attempt, not a guarantee.
- Kokoro official API auto-selects CUDA when available; this notebook explicitly requests device=cuda.
- Kaggle's actual environment, accelerator allocation, quotas, package availability and session lifetime can change. Treat runtime observations as the source of truth.

## Official references

- Kaggle GPU usage: https://www.kaggle.com/docs/efficient-gpu-usage
- Kaggle GPU setup: https://docs.nvidia.com/datascience/deployment/26.12/platforms/kaggle/
- VoxCPM2: https://github.com/OpenBMB/VoxCPM
- Qwen3-TTS: https://github.com/QwenLM/Qwen3-TTS
- Qwen3-TTS 1.7B VoiceDesign model card: https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
- Kokoro: https://huggingface.co/hexgrad/Kokoro-82M
- Kokoro API: https://github.com/hexgrad/kokoro
