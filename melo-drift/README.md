# Melo Drift

A dedicated workspace for the Melo Drift YouTube Shorts automation project.

This project lives in its own directory so the existing Seller Growth Case Study at the repository root remains unchanged.

## Production constraints
- Zero paid services or API plans.
- Pexels footage as the visual source.
- FFmpeg for video assembly.
- Supabase for job state, storage, and logs.
- YouTube publishing only after a rendered MP4 passes validation.
- Never mark a video as rendered or published until the corresponding operation is verified.

## Current production
Story: **The Lost Frequency**
Status: selected Pexels assets; footage download, rendering, narration, and upload are still pending.

The GitHub Actions render workflow is configured to run on project-file changes or manual dispatch. It creates a reviewable Pexels live-action MP4 artifact only; it does not publish to YouTube or claim anime visuals.

See [production status](PRODUCTION_STATUS.md) and the render script in `scripts/`.
