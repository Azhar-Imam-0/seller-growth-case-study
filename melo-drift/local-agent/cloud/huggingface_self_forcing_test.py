import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from gradio_client import Client

SPACE = "multimodalart/self-forcing"
PROMPT = (
    "Cinematic Japanese anime horror, one continuous shot inside a cramped late-night "
    "radio booth in India. Rohan, a 23-year-old Indian male radio host with messy black "
    "hair, charcoal hoodie over a grey T-shirt and matte black headphones, sits frozen "
    "at the mixing desk. An old analogue radio dial turns by itself. Rohan slowly turns "
    "toward the glass partition; in its reflection a tall, thin female-shaped shadow "
    "with wet black hair and faint red eyes appears behind him. Cold blue moonlit shadows, "
    "small red ON AIR sign, subtle film grain, slow camera push-in, expressive hand-drawn "
    "anime horror, coherent character design, fluid natural motion, no text, no subtitles."
)
OUT = Path("output")
OUT.mkdir(exist_ok=True)

print(f"Connecting to Hugging Face Space: {SPACE}", flush=True)
client = Client(SPACE, verbose=True)
print("Discovering live API schema before submitting GPU work...", flush=True)
client.view_api()

started = time.time()
print("Submitting one short test generation (seed=42, fps=15)...", flush=True)
result = client.predict(PROMPT, 42, 15, api_name="/video_generation_handler_streaming")
print(f"Generation call returned after {time.time()-started:.1f}s", flush=True)
print("Result type:", type(result).__name__, flush=True)
print("Result:", repr(result)[:4000], flush=True)

def candidates(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key in ("path", "video", "name", "url"):
            if key in value:
                yield from candidates(value[key])
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from candidates(item)

found = []
for candidate in candidates(result):
    p = Path(candidate)
    if p.is_file():
        found.append(p)

if not found:
    print("NO_LOCAL_VIDEO_FILE_RETURNED", flush=True)
    sys.exit(3)

source = max(found, key=lambda p: p.stat().st_size)
print(f"Returned file: {source} ({source.stat().st_size} bytes)", flush=True)
target = OUT / "melo_drift_hf_test.mp4"
if source.suffix.lower() == ".mp4":
    shutil.copy2(source, target)
else:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(source), "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(target)],
        check=True,
    )

if not target.exists() or target.stat().st_size < 10000:
    raise RuntimeError("MP4 missing or unexpectedly small; refusing to mark test successful.")

probe = subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
     "-of", "json", str(target)],
    check=True, capture_output=True, text=True,
)
metadata = json.loads(probe.stdout)
print("VERIFIED_MP4", json.dumps(metadata), flush=True)
