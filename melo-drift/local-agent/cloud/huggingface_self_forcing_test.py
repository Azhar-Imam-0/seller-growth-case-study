import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from gradio_client import Client

SPACE = "multimodalart/self-forcing"
OUT = Path("output")
OUT.mkdir(exist_ok=True)
TARGET = OUT / "melo_drift_hf_test.mp4"

# The endpoint accepts a text prompt. We send a JSON-formatted creative brief
# containing a natural-language visual prompt plus explicit continuity rules.
PROMPT_SPEC = {
    "project": "Melo Drift",
    "sequence": "The Lost Frequency — radio booth apparition reveal",
    "format": {
        "medium": "professional cinematic Japanese anime",
        "shot_type": "one uninterrupted continuous shot",
        "motion": "slow controlled camera push-in; subtle natural character movement",
        "frame_rate": 15,
        "target_visual_quality": "polished anime film look, clean linework, detailed backgrounds, coherent lighting"
    },
    "character_lock": {
        "protagonist": "Rohan, a 23-year-old Indian male radio host; messy black hair; charcoal hoodie over a grey T-shirt; matte black over-ear headphones. Keep the exact same face, hairstyle, age, clothes, body proportions and headphones in every frame.",
        "apparition": "A tall, thin female-shaped shadow with a pale grey face, long wet black hair and faint dim red eyes. Keep the same silhouette, face, hair length and proportions throughout."
    },
    "environment_lock": "The same cramped late-night Indian radio booth throughout: mixing desk, analogue radio receiver, glass partition, small red ON AIR sign and cool blue night lighting. Do not change room layout or object positions.",
    "visual_prompt": (
        "Cinematic hand-drawn Japanese anime horror film scene inside a cramped late-night "
        "radio booth in India. Rohan, a 23-year-old Indian male radio host with messy black "
        "hair, charcoal hoodie over a grey T-shirt and matte black headphones, sits frozen "
        "at the mixing desk. The analogue radio dial slowly turns by itself. Rohan slowly "
        "turns his eyes and then his head toward the glass partition. In the glass reflection, "
        "the same tall, thin female-shaped shadow with long wet black hair and faint red eyes "
        "gradually becomes visible behind him. The apparition remains in the reflection; "
        "Rohan stays physically consistent and does not transform. Slow smooth camera push-in, "
        "subtle breathing and eye movement, restrained suspense, cold blue moonlit shadows, "
        "small red ON AIR sign, detailed painted background, clean anime linework, controlled "
        "cinematic composition, consistent character design, natural fluid motion."
    ),
    "continuity_rules": [
        "One continuous shot with no cuts, no transitions and no scene changes.",
        "Preserve identical character identity, face, hair, clothing, anatomy and proportions in every frame.",
        "Preserve the same booth geometry, lighting direction and object placement in every frame.",
        "Motion must be gradual and physically plausible; no sudden pose jumps.",
        "The apparition only emerges in the glass reflection; do not morph Rohan into the apparition.",
        "No face swapping, melting, warping, duplicate limbs, flicker, jitter or style changes."
    ],
    "negative_prompt": (
        "morphing, face deformation, identity drift, changing clothes, changing hairstyle, "
        "body distortion, extra fingers, extra limbs, duplicate characters, flicker, jitter, "
        "frame glitches, sudden camera cuts, scene transitions, inconsistent background, "
        "photorealism, 3D CGI, low resolution, blurry, text, captions, subtitles, watermark"
    ),
    "audio": "Generate visuals only; sound design and voiceover will be added in post-production."
}

PROMPT = json.dumps(PROMPT_SPEC, ensure_ascii=False, separators=(",", ":"))
(OUT / "melo_drift_prompt.json").write_text(
    json.dumps(PROMPT_SPEC, ensure_ascii=False, indent=2), encoding="utf-8"
)

def fail(message: str, code: int = 1) -> None:
    print(f"ERROR: {message}", flush=True)
    sys.exit(code)

def get_video_source(result):
    # Endpoint schema is (live_stream, generation_status). Never inspect the
    # HTML status string as if it were a filepath.
    if not isinstance(result, (tuple, list)) or len(result) < 1:
        fail(f"Unexpected endpoint result shape: {type(result).__name__}")
    video_data = result[0]
    print("Video output payload:", repr(video_data)[:2000], flush=True)

    if isinstance(video_data, dict):
        candidate = video_data.get("path") or video_data.get("video") or video_data.get("url")
    elif isinstance(video_data, str):
        candidate = video_data
    else:
        candidate = getattr(video_data, "path", None)

    if not isinstance(candidate, str) or not candidate.strip():
        fail("The Space completed but returned no usable video path.")
    candidate = candidate.strip()

    parsed = urlparse(candidate)
    if parsed.scheme in ("http", "https"):
        return candidate

    path = Path(candidate)
    if not path.is_file():
        fail(f"Video playlist/file was not downloaded by Gradio Client: {candidate}")
    return path

def convert_to_mp4(source):
    if isinstance(source, str) and source.startswith(("http://", "https://")):
        input_arg = source
    else:
        input_arg = str(source)

    # The Space currently returns a Gradio streaming playlist (playlist.m3u8).
    # FFmpeg remuxes its H.264 transport-stream segments into a normal MP4.
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
        "-protocol_whitelist", "file,http,https,tcp,tls,crypto,data",
        "-allowed_extensions", "ALL",
        "-i", input_arg,
        "-map", "0:v:0", "-map", "0:a?",
        "-c", "copy", "-movflags", "+faststart",
        str(TARGET),
    ]
    print("Assembling returned video stream into MP4 with FFmpeg...", flush=True)
    completed = subprocess.run(command, text=True, capture_output=True)
    if completed.returncode != 0:
        print("FFmpeg remux failed; trying H.264 re-encode.", flush=True)
        fallback = [
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
            "-protocol_whitelist", "file,http,https,tcp,tls,crypto,data",
            "-allowed_extensions", "ALL",
            "-i", input_arg,
            "-map", "0:v:0", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac",
            "-movflags", "+faststart", str(TARGET),
        ]
        retry = subprocess.run(fallback, text=True, capture_output=True)
        if retry.returncode != 0:
            print("FFmpeg stderr:", (retry.stderr or completed.stderr)[-5000:], flush=True)
            fail("Could not assemble the Gradio stream into MP4.")

print(f"Connecting to Hugging Face Space: {SPACE}", flush=True)
client = Client(SPACE, verbose=True)
print("Checking live API schema...", flush=True)
client.view_api()

started = time.time()
print("Submitting one short continuous anime-horror test...", flush=True)
result = client.predict(PROMPT, 42, 15, api_name="/video_generation_handler_streaming")
print(f"Generation call returned after {time.time() - started:.1f}s", flush=True)
print("Generation status:", str(result[1])[:1000] if isinstance(result, (tuple, list)) and len(result) > 1 else "not provided", flush=True)

source = get_video_source(result)
print(f"Returned video source: {source}", flush=True)

if isinstance(source, Path) and source.suffix.lower() in (".mp4", ".m4v"):
    shutil.copy2(source, TARGET)
else:
    convert_to_mp4(source)

if not TARGET.is_file() or TARGET.stat().st_size < 10000:
    fail("MP4 missing or unexpectedly small; refusing to mark the test successful.")

probe = subprocess.run(
    [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_name,width,height",
        "-of", "json", str(TARGET),
    ],
    check=True, capture_output=True, text=True,
)
metadata = json.loads(probe.stdout)
duration = float(metadata.get("format", {}).get("duration", 0))
if duration <= 0:
    fail("ffprobe could not confirm a positive video duration.")

print("VERIFIED_MP4", json.dumps(metadata), flush=True)
print(f"SUCCESS: {TARGET} ({TARGET.stat().st_size} bytes)", flush=True)
