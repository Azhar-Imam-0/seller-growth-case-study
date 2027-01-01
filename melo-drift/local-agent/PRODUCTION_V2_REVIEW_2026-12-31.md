# Melo Drift V2 — Fast technical review
Date: 2026-12-31
Branch: melo-drift/local-video-agent
Status: ANIMEGEN ANIMATION CANDIDATE FOUND; SPEAKING-CHARACTER ROUTE STILL UNVERIFIED

## Executive decision
The previous pipeline must remain disabled. It is not capable of the requested direct-to-camera character performance and anime action quality. A new render should not be started yet: the available open models are promising, but their hardware requirements exceed the user's Intel Iris Xe laptop and no verified free hosted endpoint with sufficient quota has been established.

## Candidate review

### 1. AnimeGen I2V — best visual-style candidate, not executable under current hardware
- Official model: https://huggingface.co/aidealab/AnimeGen-I2V
- Anime-specialized image-to-video, based on Wan 2.2 I2V A14B, Apache-2.0.
- Official card recommends RTX 4090 or higher. It also acknowledges identity drift, temporal flicker and complex-motion limitations.
- Verdict: retain as quality reference/candidate only. Do not attempt local inference on the user's Iris Xe laptop. Public demo availability is not a guarantee of quota, uptime or 40-second throughput.

#### 1A. Public AnimeGen I2V ZeroGPU Space — candidate for first motion test
- Space: https://huggingface.co/spaces/aidealab/AnimeGen-I2V
- The live Space page currently reports "Running on Zero". Its public app source uses `@spaces.GPU(duration=120)`, accepts an input image plus positive/negative prompts, and emits 49 frames at 16 fps (about 3.06 seconds).
- It preserves the uploaded image aspect ratio while resizing to a maximum pixel area of 832×480; a portrait source remains portrait, though the generated dimensions are substantially below 720×1280 and need portrait QA/upscaling.
- It uses AnimeGen I2V / Wan 2.2 I2V A14B with four inference steps and CPU offload. The model card itself warns about identity drift, flicker, and complex-motion limitations.
- Verdict: this is the first viable zero-cost hosted candidate for a *short image-conditioned anime motion proof*. It is not a full production pipeline and cannot create the required on-screen speaking dialogue. The public API and user's remaining quota must pass the new no-inference preflight before submitting.
- Source: official Space app.py and model card.

## 2. LongCat-Video-Avatar 1.6 — strongest speaking-avatar candidate, not full anime action
- Official code: https://github.com/meituan-longcat/LongCat-Video
- Model card: https://huggingface.co/meituan-longcat/LongCat-Video-Avatar-1.6
- MIT-licensed weights. Audio-driven image-to-video and improved speech mouth movement, facial expression and coordinated head/body motion.
- Official example uses multi-GPU torchrun. It is an avatar/speaking-character system, not a general anime scene/action generator. Anime-style face compatibility is unverified.
- Verdict: best candidate for a dedicated speaking-close-up proof, but no local run is feasible on current laptop; a free hosted GPU endpoint and quota must be verified before use.

### 3. LTX-2.5 — broad synchronized audio/video candidate, compute-heavy
- Official model: https://huggingface.co/Lightricks/LTX-2.5
- Supports image/text/video-to-video and synchronized audio/video; model weights are 22B. Community license is free for commercial/production use under $10M annual revenue, subject to its terms.
- Official LTX-Desktop reports minimum 9 GiB VRAM on supported Windows NVIDIA hardware and higher floors for other configurations; user's Iris Xe does not qualify.
- Verdict: promising for integrated audio/video, but not an executable free route on current hardware and not proven to meet the desired anime aesthetic.

### 4. MuseTalk — not selected as primary
- Open-source lip-sync component. Face crop is 256x256; project documents identity-detail loss and single-frame jitter.
- Anime stylized-face quality is unverified.
- Verdict: fallback experiment only, not a production solution by itself.

## Recommended architecture
1. Use fixed approved character designs and a vertical storyboard.
2. Generate motion only with reference-conditioned I2V; no independent text-only clips.
3. Use LongCat Avatar 1.6 for an isolated speaking-face test if a legitimate free hosted GPU route can be established. Otherwise test MuseTalk as a limited fallback.
4. Build suspense score and SFX independently; dialogue must remain diegetic and synchronized.
5. Composite all shots on a native 720x1280 timeline.
6. Run a 3–5 second proof clip first; visually inspect and listen before approving full render.

## Hard blockers
- No free hosted AnimeGen/LongCat/LTX endpoint with confirmed account access, quota and acceptable latency has been verified.
- Current HF Self-Forcing Space is the retired text-only workflow and is not an acceptable substitute.
- User has no local NVIDIA GPU; laptop has Intel Iris Xe and 16 GB system RAM.
- ₹0 budget excludes paid inference, credits, subscriptions and API usage.
- No PixVerse, TinyFish or image_gen.

## Immediate next step
Find a currently working, genuinely free hosted inference route for LongCat Avatar 1.6 (speaking close-up) and a separate anime I2V route. Verify public API/Space hardware, access, actual user quota, accepted portrait dimensions and artifact retrieval before submitting even one GPU job. If either is unavailable, report that as the blocker; do not fake a production start.

## Acceptance gate
A 3–5 second 9:16 MP4 must show the same Arjun design, coherent visible movement, synchronized Hindi dialogue from Arjun, a timed horror impact and audible suspense sound. Verify MP4 with ffprobe and inspect frames/audio. Full 40-second render is not approved until this proof passes.


## 2026-12-31 execution update
- Added `cloud/preflight_animegen_v2.py` and workflow `.github/workflows/melo-drift-v2-preflight.yml`.
- This workflow only checks Hugging Face authentication, Space runtime state, Gradio API schema and the user's ZeroGPU quota. It makes no GPU inference request.
- Commits: `41933718cfe191ac430c4220cdaa1574d4e6d230` (preflight script), `af9094f74ff77e0ec52c686d9584d6f2547c878a` (workflow).
- The GitHub connector has not yet returned a run for the workflow commit. Do not claim preflight passed until its logs are available.
- The V2 production workflow remains paused. No GPU quota was spent by this preflight setup.


## Verified preflight result — 2026-12-31
- GitHub Actions run: https://github.com/Azhar-Imam-0/seller-growth-case-study/actions/runs/53004505036
- Job completed successfully: authentication OK; AnimeGen Space stage RUNNING; hardware `zero-a10g`; Gradio 6.19.0; public `/generate_video` API discovered.
- User ZeroGPU quota at preflight: 195.345709 GPU-seconds; reset at 2027-01-01 16:17:34 UTC.
- No inference was submitted and no quota was consumed by the preflight.
- The discovered AnimeGen Space endpoint takes an image, prompt and negative prompt. Its source caps the generation at 49 frames / 16 fps (~3.06 seconds), with a 120-second GPU decorator. The input aspect ratio is preserved within a 832×480 pixel area.
- This confirms a usable anime-motion test endpoint, but does not solve character-reference creation or speaking lip-sync. A suitable first-frame source and independent visible-dialogue solution are still required before generation.


## Live inference failures — 2026-12-31
### AnimeGen I2V
- Two direct requests were accepted by the public Gradio API but the ZeroGPU worker returned errors before a video was produced.
- The first returned a generic `Exception`; the second returned `AuthenticationError`.
- Inspection of the public Space source shows its inference path calls `copyright_classifier.py`, which invokes the external OpenAI Responses API using `OPENAI_API_KEY` and `INST` Space secrets. This is an external dependency not controlled by this project and is a plausible cause of the server-side AuthenticationError. Do not spend more quota on this Space unless the owner fixes its secrets.
- The image upload and portrait reference preparation succeeded. No AnimeGen MP4 was returned.

### LongCat Avatar 1.5 public ZeroGPU Space
- Candidate: https://huggingface.co/spaces/prashantprakash28/LongCat-Video-Avatar-1.5-Demo
- Preflight passed: public `/generate_avatar` API found, `480p` supported, free-tier GPU reservation configured for 128 effective seconds.
- The male Hindi speech file was successfully generated with `hi-IN-MadhurNeural`; Arjun's portrait and WAV both uploaded; API returned an event ID.
- The Space emitted heartbeat events, then `event: error / data: null`. No MP4 was returned.
- Run: https://github.com/Azhar-Imam-0/seller-growth-case-study/actions/runs/53006379725
- Quota after failure: 117.110517 GPU-seconds. Reset reported for 2027-01-01 16:17:34 UTC.
- No more inference attempts are approved against this Space until a new route is independently verified. Do not interpret the workflow's initial acceptance or event ID as a successful render.

## Current decision
- No V2 animation or lip-sync proof has passed. The earlier 40-second landscape video remains rejected.
- Preserve the ₹0 constraint and the 9:16 / direct-to-camera / male Hindi speech requirements.
- Pause GPU inference until a new public endpoint is verified to return a test video with the current free quota and without undocumented external secrets.


## 2027-01-01 candidate review — official Wan2.2 S2V public Space
- Space: https://huggingface.co/spaces/Wan-AI/Wan2.2-S2V
- The Space is currently marked Running and its source exposes image + audio input and 480P/720P output. This directly targets the user's requirement that the on-screen character speaks the supplied Hindi audio.
- Important implementation finding: this is **not a free ZeroGPU inference worker**. Its app imports DashScope, reads `DASHSCOPE_API_KEY` from the Space owner's environment, uploads the image/audio to Alibaba OSS, and submits a `wan2.2-s2v` task to the DashScope video-synthesis API. The Space owner must have a working DashScope key and usable balance/quota. The public UI does not remove that dependency.
- The public interface offers no prompt control in the app's `predict` function; the style is fixed to `speech`. It is therefore a talking-character close-up candidate, not a cinematic anime action generator and not a full-scene horror route.
- It may be zero-cost to this user only while the Space operator's own API key and allowance remain available. There is no evidence yet that the operator's key is configured, that a public request succeeds, or that the output retains stylized anime identity.
- Decision: **not qualified for production or GPU submission yet**. Do not call the inference endpoint until a no-generation API/config check confirms the public Space is callable and the owner-side service is not obviously disabled. Even if it works, only a short speaking-close-up proof is in scope; final compositing remains separate.
- Source reviewed: https://huggingface.co/spaces/Wan-AI/Wan2.2-S2V/blob/main/app.py (lines 112-174, 204-248). The implementation dependency is DashScope, not the user's Hugging Face ZeroGPU quota.


## 2027-01-01 candidate review — Wan2.2 fast I2V ZeroGPU
- Space: https://huggingface.co/spaces/zerogpu-aoti/wan2-2-fp8da-aoti-faster
- Live Space status checked: Running on Zero.
- Source: Wan-AI/Wan2.2-I2V-A14B-Diffusers, FP8 quantization, AOTI compilation and Lightx2v I2V LoRA; supports 4–8 step fast generation.
- Source code accepts a reference image and motion prompt, outputs MP4 at 16 fps, and supports 8–80 frames. It preserves portrait aspect ratio within a maximum 480x832 image.
- The GPU decorator dynamically estimates reservation from image size, frame count and step count. For a 480x832 portrait, 3.5-second clip and 4 steps, source formula estimates about 34 GPU-seconds. This is a calculation from source, not a measured run.
- This is a new route, separate from the failed AnimeGen I2V Space. It is general Wan2.2 I2V, not anime-specialized and does not generate speech/lip-sync. It is suitable only for one short motion proof, not the full episode.
- No inference has been submitted.

### 2027-01-01 no-GPU preflight result
- Workflow: https://github.com/Azhar-Imam-0/seller-growth-case-study/actions/runs/53072222123
- The no-GPU preflight failed at Hugging Face authentication: `GET https://huggingface.co/api/whoami-v2` returned HTTP 401 Unauthorized.
- It did not reach the Space API/quota checks and did not submit any inference request.
- The Actions secret `AI_YOUTUBE_VIDEO_GENERATION` therefore currently does not provide a token accepted by Hugging Face (possibly expired, revoked, replaced, or misconfigured). Do not print or paste the token into chat.
- Next blocker removal: replace that GitHub Actions secret with a valid Hugging Face access token that has permission to read the account and use ZeroGPU, then rerun only the no-GPU preflight. Do not attempt inference until preflight confirms the live remaining quota is at least 54 seconds (estimated ~34s reservation plus 20s margin).
- The previous recorded 117.110517 GPU-seconds and reset timestamp are historical only; current quota is unknown until the token works.
