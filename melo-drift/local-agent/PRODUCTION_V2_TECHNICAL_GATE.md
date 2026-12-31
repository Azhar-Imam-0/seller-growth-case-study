# Melo Drift V2 — Technical feasibility and execution gate

Date: 2026-12-31
Branch: melo-drift/local-video-agent
Budget ceiling: ₹0
Creative target: 40-second original vertical anime horror, 720x1280, direct on-screen Hindi dialogue, male voice, opening scare <= 3 seconds.

## Decision

Do not run the retired Self-Forcing text-to-video workflow. The workflow currently has `if: false` and the production script still generates independent text-only clips, then adds a separate audio track. That is not the requested production method.

No full render is authorized by this document. First deliver a validated 3–5 second proof-of-concept with:
1. Native 9:16 composition (not a landscape crop).
2. Stable Arjun design across frames.
3. Deliberate, coherent character and camera motion.
4. A visible speaking character with Hindi mouth movement synchronized to the exact dialogue.
5. An audible, mixed suspense bed and a timed impact.
6. A playable MP4 that passes ffprobe and is visually reviewed.

## Model and infrastructure findings

### AnimeGen I2V
- Model: AIdeaLab/AnimeGen-I2V, Apache-2.0.
- Base: Wan 2.2 I2V A14B; explicitly trained toward Japanese anime motion and visual consistency.
- The model card describes a high-end inference setup; related AnimeGen T2V guidance recommends RTX 4090-class hardware.
- The user's laptop (Intel Iris Xe, 16 GB system RAM) cannot run this locally at useful speed.
- A free hosted demo is not a dependable production guarantee. Do not assume it can process a full episode within a free quota.

### Hugging Face ZeroGPU
- Current public documentation describes 5 minutes of daily GPU time for free accounts; it is GPU execution time, not output-video duration.
- Queue availability and per-model execution time are variable.
- This is suitable only for a carefully scoped proof-of-concept after confirming the actual account quota and an endpoint that supports the required model. It is not a basis for promising a 40-second final render.
- Never spend quota on repeated speculative model calls.

### MuseTalk
- Open-source audio-driven lip-sync component; it is not a full-scene anime animation generator.
- Its documented face crop is 256x256. The project documents identity-detail loss and frame jitter as limitations.
- Anime-stylized faces are an unverified compatibility case. It must pass a short speaking-face test before adoption.
- It cannot be presented as a solution to full-body action or cinematic scene animation.

## Proposed architecture (not yet implemented or validated)

1. **Design pack:** create approved character turnaround/expression references and fixed bus layout. Keep source images and prompts versioned.
2. **Vertical animatic:** build an exact 40-second edit map, 8 shots, dialogue timings, camera path, SFX and score cues.
3. **Motion proof:** use a reference-conditioned image-to-video route that supports image conditioning and portrait output. Reject text-only independent shots.
4. **Dialogue proof:** record/generate a clean male Hindi stem; test audio-driven lip-sync on a large, front-facing anime close-up. If stylized lip-sync fails, use drawn mouth-shape animation keyed to phonemes rather than claiming MuseTalk works.
5. **Compositing:** maintain vertical canvas throughout; use controlled camera moves, rain/fog/lightning layers and impact frames.
6. **Sound:** original score, rain/engine/wipers, breath, radio static, footsteps and impacts. Duck score under dialogue. Listen to the final mix.
7. **QA:** inspect every shot and full cut; verify exact duration, portrait dimensions, H.264/AAC, audible audio, lip-sync, identity continuity, no corrupt frames.

## Immediate execution sequence

- Keep the old workflow paused.
- Do not change its `if: false` guard or run the old generator.
- Validate the exact free image-to-video endpoint and account quota before any GPU call.
- Validate the lip-sync path independently using a single close-up.
- Only after both pass, connect the two and render the 3–5 second vertical proof.
- Full production begins only after the proof is approved internally against the acceptance checklist. If a gate fails, stop and report the specific blocker.

## Acceptance checklist

- [ ] First horror event occurs by 00:03.
- [ ] 9:16 native composition, 720x1280.
- [ ] Arjun identity and clothing stable.
- [ ] Character performs visible action; no slideshow/pan-only substitute.
- [ ] Arjun's Hindi line is visibly spoken with synchronized mouth movement.
- [ ] No unrelated narrator or voice-over.
- [ ] Suspense music and designed SFX are present and balanced.
- [ ] 3–5 second proof visually reviewed and audio listened to.
- [ ] MP4 metadata verified with ffprobe.
- [ ] No paid service, no PixVerse, no TinyFish, no image_gen, no publishing.

## Honest quality boundary

A free workflow cannot currently be guaranteed to match the frame-by-frame craftsmanship of Solo Leveling, Demon Slayer, or Black Clover. Those shows are quality references, not achievable promises. The production should aim for original cinematic anime horror and must not be described as equivalent unless the actual output supports that claim.
