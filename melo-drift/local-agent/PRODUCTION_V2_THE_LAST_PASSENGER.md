# Melo Drift V2 — The Last Passenger
## Production restart specification

Status: PRE-PRODUCTION / GPU GENERATION BLOCKED UNTIL PIPELINE GATES PASS
Branch: melo-drift/local-video-agent
Budget: ₹0
Target: 40 seconds, native 9:16, 720x1280, H.264 + AAC

## Non-negotiable creative target
A cinematic Japanese-anime horror short with the visual ambition of premium action anime (dynamic camera language, expressive character acting, controlled impact frames, atmospheric compositing). This is an original story and must not copy protected characters, footage, designs, or music from Solo Leveling, Demon Slayer, or Black Clover.

## Failures explicitly retired
- Do not reuse the old eight independent text-to-video shots as the production method.
- Do not add an unrelated narrator over silent character footage.
- Do not crop landscape video to portrait and call it native 9:16.
- Do not treat male TTS selection as on-screen dialogue or lip-sync.
- Do not launch GPU work until all stages and their interfaces are validated.
- Do not use PixVerse, TinyFish, paid services, or image_gen.
- Keep the existing failed MP4 as a failed test; do not overwrite it.

## Story continuity bible
Arjun: 28-year-old Indian night-bus driver; short black hair; small scar through left eyebrow; dark olive driver jacket. Preserve face, age, hair, scar, clothing and body proportions.
Bus: same old blue-and-cream intercity bus; same cabin, dashboard, mirror, aisle and seat layout.
Child: small supernatural child; soaked yellow raincoat; pale grey face; long wet black hair; unnaturally dark eyes. Preserve silhouette and proportions.
Location/time: deserted rural highway, heavy rain, fog, 2:17 AM; cold blue moonlight plus amber dashboard practicals.

## Shot and dialogue plan
All frames must be composed vertically from the start, with faces/action in the central safe area.

1. 0.0–3.0s — Immediate jump scare. Child's face slams against the windshield. Arjun recoils and visibly shouts: “कौन है वहाँ?!” The mouth movement must match the spoken line. No title card or setup.
2. 3.0–7.0s — Arjun brakes and scans the empty road. He whispers on camera: “अभी... अभी कोई था।”
3. 7.0–12.0s — Rear-view mirror reveals six motionless passengers. Arjun turns to check; the aisle is empty. He says: “बस में... ये लोग कौन हैं?”
4. 12.0–17.0s — Ticket machine prints “LAST PASSENGER”. Arjun reads it aloud, visibly: “आख़िरी यात्री?”
5. 17.0–23.0s — Child appears at the far end of the aisle, back turned. Child whispers: “ड्राइवर साहब...”
6. 23.0–29.0s — Wet footprints approach the driver's seat. Arjun, visibly trembling: “पीछे कौन है?”
7. 29.0–35.0s — Child appears closer with no visible walk cycle. The PA crackles; the child whispers: “मैं तो यहीं बैठा हूँ।”
8. 35.0–40.0s — Final reveal: child inches from Arjun's ear; mirror shows the driver's seat empty while Arjun is visibly there. Abrupt blackout and sound cut.

## Sound direction
- Dialogue must be diegetic/on-screen, assigned to Arjun or the child, with visible synchronized mouth movement whenever the face is visible.
- No omniscient narrator and no unrelated voice-over.
- Original continuous horror score: low dissonant drone, slow pulse, rising metallic tension, sharp impact stinger at the opening, restrained silence before the final reveal.
- Layer rain, wipers, engine rumble, breathing, radio static, wet footsteps, bus PA crackle and windshield impact.
- Dialogue intelligibility takes priority; music ducks under every spoken line. Final mix must be loudness-checked and listened to, not just file-validated.

## Required pipeline stages
1. Character design/reference approval: fixed front, 3/4, profile and expression views for Arjun and the child. These are production assets, not generated video frames.
2. Vertical storyboard and animatic: shot timings, camera path, action beats, dialogue timing, sound cue timing.
3. Image/keyframe generation: each shot starts from a deliberate vertical keyframe using the same identity references and scene geometry.
4. Motion generation: use a reference-conditioned image-to-video or pose/motion-controlled method; reject independent text-only shots if identity/action continuity is not controllable.
5. Character dialogue: create separate clean Hindi dialogue stems; use an audio-driven face/lip-sync model only after confirming it works on the chosen anime-style character and face size.
6. Compositing/editing: motion continuity, camera moves, rain/fog/lightning, impact frames, transitions and 9:16 framing.
7. Audio post: dialogue, ambience, original score and timed SFX with ducking and final loudness check.
8. QA: inspect the full video visually and listen to it. Verify 40.0s, 720x1280, 9:16, H.264/AAC, audio presence, dialogue sync and no missing/corrupt frames.

## Release gate
No GPU render starts until:
- The chosen free GPU/model route is confirmed available within the user's actual quota.
- A short vertical proof-of-concept demonstrates stable Arjun identity and coherent motion.
- An anime-style speaking-face test demonstrates acceptable Hindi lip-sync.
- The proof clip is visually inspected and its audio is listened to.
If any gate fails, stop and report the exact blocker rather than spending quota on the full episode.

## Technical feasibility notes
- AnimeGen I2V is a promising anime-specialized image-to-video model, but its model card is based on Wan2.2-I2V-A14B and recommends a high-end GPU. It is not assumed feasible on the user's laptop or free quota.
- MuseTalk is a lip-sync component, not an anime action generator; test stylized-face compatibility before adoption.
- The old Self-Forcing text-to-video path is not approved as the final animation path.
