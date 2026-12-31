# Melo Drift production status

## Current short
**The Lost Frequency** — 55-second vertical horror edit.

## Verified source selections
The following official Pexels download endpoints are used by the render workflow:
- 11999579 — vintage radio tuning
- 38868674 — radio station broadcast studio
- 15019286 — person walking on a foggy night
- 15365457 — empty corridor with flickering lights
- 8319645 — red light / number-station visual

## Rendering workflow
Run the GitHub Actions workflow **Melo Drift — Render The Lost Frequency** manually. It downloads the selected Pexels clips, validates them with ffprobe, normalizes them to 1080x1920, creates an original procedural horror sound bed and Hindi synthetic narration with eSpeak NG, and exports an MP4 artifact.

## Important creative limitation
The selected Pexels sources are live-action footage. Colour grading and editing do not turn them into genuine Japanese anime animation. This workflow is explicitly labelled a **Pexels live-action cut**, not an anime episode. No image-generation provider is used.

## Not yet automated
- No verified zero-cost anime image/video generation provider is configured.
- YouTube upload has not been run or verified.
- The workflow does not publish automatically. It produces a reviewable MP4 artifact only.
- No paid API, subscription, or billing activation is used.
