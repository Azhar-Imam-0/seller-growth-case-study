# Melo Drift Cloud Video Runner

This folder adds a cloud-render path to the local agent. The laptop is only the control/review device; model inference runs in a hosted notebook GPU.

## Free-tier reality

- Kaggle documents free GPU notebook access, with quotas and availability limits. The currently published documentation describes up to 30 GPU hours per week (may vary), and notebook sessions have a maximum runtime. A GPU may be queued or unavailable.
- Google Colab free GPU access is not guaranteed; limits, GPU type and runtime duration vary dynamically.
- Hugging Face ZeroGPU free quota is only minutes per day, so it is not a practical renderer for full episodes.
- Therefore this design uses Kaggle as the first test backend. It is **not** an always-on or guaranteed free GPU server.

## First test

1. Open the notebook in this folder on GitHub and download it, or upload it to Kaggle Notebooks.
2. In Kaggle, open Notebook Settings and set **Accelerator = GPU**. Internet must be enabled for the first model download.
3. Run all cells. The notebook reports the assigned GPU and attempts one 33-frame, 480p Wan2.1 T2V-1.3B test shot.
4. Download `melo_drift_test.mp4` from the notebook Output panel and review it before building a multi-shot episode.

The notebook uses Wan2.1 T2V-1.3B via Diffusers with CPU offload. The model card reports 8.19 GB VRAM for the 1.3B model, but actual memory/runtime depends on the assigned GPU, library versions and settings. If the Kaggle GPU is incompatible or runs out of memory, stop; do not switch to paid compute.

## Important boundaries

- No billing or paid API is required by these files.
- No automatic publishing is enabled.
- No PixVerse, TinyFish, stock-video montage, or third-party paid generation API is used.
- Kaggle may change free-tier limits and availability. A stopped session may need to be restarted; save outputs before the session ends.
- The first notebook is a compatibility and quality test, not a completed production pipeline. Multi-shot continuity, narration, sound design, subtitles, editing and cloud persistence are subsequent stages.
