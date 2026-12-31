# Melo Drift Cloud Video Runner

This folder contains the first short-shot GPU render test. GitHub is the code/control centre; Kaggle performs inference on its hosted GPU. The laptop is used only for review.

## Automated submission

The dedicated branch `melo-drift/local-video-agent` has a GitHub Actions workflow at `.github/workflows/melo-drift-kaggle.yml`. When code in this agent folder changes, it validates the notebook, submits it with the Kaggle CLI, monitors the kernel, and stores returned files as a GitHub Actions artifact.

One-time authorization is required because Kaggle must know which account is allowed to run the notebook:

1. In Kaggle, create an API token from your account settings.
2. In this GitHub repository, open **Settings → Secrets and variables → Actions**.
3. Add two repository secrets: `KAGGLE_USERNAME` (your Kaggle username) and `KAGGLE_KEY` (the API key value).
4. Never paste the API key into a chat, notebook, source file, or commit.

If those secrets are absent, the workflow exits cleanly without submitting anything. Once configured, the next push to this dedicated branch will start the render. The workflow can also be started from the Actions tab.

## First test

- Notebook: `kaggle_wan21_test.ipynb`
- Model: Wan2.1 T2V-1.3B via Diffusers
- Output: one 33-frame, 480p test shot
- GPU and internet are requested in `kernel-metadata.json`.

The notebook checks CUDA and reports the assigned GPU/VRAM before loading the model. Kaggle controls free GPU availability, quotas and session limits; success is not guaranteed. The model download and inference may take a while. The first render is only a compatibility and visual-quality test, not a completed episode.

## Boundaries

- No paid generation API, billing setup, or recurring service is introduced.
- No automatic publishing is enabled. The clip must be reviewed and approved first.
- No PixVerse, TinyFish, stock-video montage, or paid third-party generation service is used.
- Outputs are retained as a GitHub Actions artifact for seven days; download/review them before expiry.
