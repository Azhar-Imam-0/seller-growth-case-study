import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import httpx

SPACE_URL = "https://multimodalart-self-forcing.hf.space"
OUT = Path("output")
OUT.mkdir(exist_ok=True)
TARGET = OUT / "melo_drift_hf_test.mp4"
RAW = OUT / "melo_drift_stream.bin"

PROMPT_SPEC = {
    "project": "Melo Drift",
    "sequence": "The Lost Frequency — immediate jump-scare hook",
    "format": {
        "medium": "professional cinematic Japanese anime horror film",
        "shot_type": "one uninterrupted continuous shot, no cuts",
        "motion": "sudden violent scare at the opening, then controlled continuous camera movement",
        "frame_rate": 15,
        "quality": "premium theatrical anime, expressive faces, detailed backgrounds, clean linework, dramatic lighting"
    },
    "opening_hook": {
        "first_0_5_seconds": "OPEN ON A TERRIFYING EXTREME CLOSE-UP: a pale female face with wet black hair and unnaturally wide dim-red eyes suddenly SLAMS against the radio-booth glass directly beside Rohan's face. A sharp violent impact and instant visual shock. Rohan's eyes snap wide, pupils contract, mouth opens in a silent scream, and his whole upper body recoils hard in genuine terror. The apparition must be frightening immediately, not slowly revealed.",
        "next_1_5_seconds": "The camera jolts back with Rohan's recoil but remains in the same continuous shot. The apparition is suddenly gone from the glass. Rohan stares, shaking, then slowly notices the same face standing behind him in the reflection.",
        "retention_question": "Why is the thing now visible behind him when the booth door is still locked?"
    },
    "character_lock": {
        "protagonist": "Rohan, 23-year-old Indian male radio host, messy black hair, charcoal hoodie over grey T-shirt, matte black headphones. Identical face, hair, age, clothes and anatomy in every frame.",
        "apparition": "Tall thin female shadow, pale grey face, long wet black hair, dim red eyes, terrifying expression. Identical silhouette and proportions throughout."
    },
    "environment_lock": "One cramped late-night Indian radio booth: mixing desk, analogue radio receiver, glass partition, small red ON AIR sign, cool blue night lighting. Fixed room geometry and object positions.",
    "visual_prompt": "Professional hand-drawn Japanese anime horror. Start instantly with a horrifying jump scare: the pale wet-haired female apparition violently slams her face against the glass inches from Rohan. Her eyes are wide and unnatural. Rohan has an immediate, unmistakable shocked reaction: eyes wide, mouth open, shoulders jerk, body recoils in fear. The camera jolts with him, then steadies without cutting. The apparition vanishes from the glass; in the same reflection, she is now standing directly behind his chair. Rohan remains the same person and does not transform. Terrifying facial acting, strong silhouette, sharp impact composition, cold blue shadows, red ON AIR light, detailed anime backgrounds, fluid coherent movement.",
    "continuity_rules": [
        "Single continuous shot; no cuts, transitions or scene changes.",
        "The opening scare is sudden and visually shocking within the first half-second.",
        "Rohan's startled recoil is a clear physical reaction, not a facial morph.",
        "Preserve exact face, hair, clothes, body proportions and identity in every frame.",
        "Preserve booth geometry, lighting direction and object placement.",
        "Apparition remains a separate entity; never morph Rohan into her.",
        "No melting, warping, identity drift, duplicate limbs, flicker, jitter or style changes."
    ],
    "negative_prompt": "slow intro, gentle reveal, calm expression, weak reaction, morphing, face deformation, identity drift, changing clothes, changing hairstyle, body distortion, extra fingers, extra limbs, duplicate characters, flicker, jitter, frame glitches, camera cuts, scene transitions, inconsistent background, photorealism, 3D CGI, blurry, text, subtitles, watermark",
    "audio": "Visual generation only. Add a sharp glass impact, bass hit, radio static cut and Rohan's gasp in post-production."
}
PROMPT = json.dumps(PROMPT_SPEC, ensure_ascii=False, separators=(",", ":"))
(OUT / "melo_drift_prompt.json").write_text(json.dumps(PROMPT_SPEC, ensure_ascii=False, indent=2), encoding="utf-8")

def fail(message):
    print("ERROR:", message, flush=True)
    sys.exit(1)

def call_stream_endpoint():
    # Use Gradio's raw call/SSE API rather than gradio_client's file postprocessor.
    # The latter downloads the playlist but not its referenced HLS segments.
    with httpx.Client(timeout=httpx.Timeout(1800.0, connect=60.0), follow_redirects=True) as client:
        print("Submitting JSON prompt to the Space API...", flush=True)
        response = client.post(
            f"{SPACE_URL}/gradio_api/call/video_generation_handler_streaming",
            json={"data": [PROMPT, 42, 15]},
        )
        response.raise_for_status()
        event_id = response.json().get("event_id")
        if not event_id:
            fail(f"Gradio did not return an event_id: {response.text[:1000]}")
        print("Generation job accepted:", event_id, flush=True)

        event_name = None
        data_lines = []
        completed_payload = None
        with client.stream(
            "GET",
            f"{SPACE_URL}/gradio_api/call/video_generation_handler_streaming/{event_id}",
            headers={"Accept": "text/event-stream"},
        ) as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if not line:
                    if event_name == "complete" and data_lines:
                        completed_payload = json.loads("\n".join(data_lines))
                        break
                    if event_name == "error":
                        fail("Gradio generation event returned an error: " + "\n".join(data_lines)[:2000])
                    event_name, data_lines = None, []
                    continue
                if line.startswith("event:"):
                    event_name = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    data_lines.append(line.split(":", 1)[1].strip())
        if completed_payload is None:
            fail("The Gradio event stream ended without a complete event.")
        return completed_payload

def extract_stream_url(payload):
    if not isinstance(payload, list) or not payload:
        fail("Unexpected Gradio completion payload: " + repr(payload)[:2000])
    first = payload[0]
    media = first.get("video") if isinstance(first, dict) and isinstance(first.get("video"), dict) else first
    if not isinstance(media, dict):
        fail("No video metadata in completion payload: " + repr(first)[:2000])
    url = media.get("url")
    print("Raw video metadata keys:", sorted(media.keys()), flush=True)
    if not url:
        fail("Gradio returned no stream URL. Refusing to retry generation and waste GPU quota. Payload: " + repr(media)[:2000])
    return urljoin(SPACE_URL + "/", url)

def download_combined_stream(stream_url):
    # IMPORTANT: do not use Gradio's local playlist download or the
    # undocumented playlist-file route. Both caused missing-segment/500
    # failures. FFmpeg's HLS demuxer reads the remote playlist and fetches
    # every relative segment from the same live Gradio stream URL.
    print("Reading live HLS playlist directly with FFmpeg:", stream_url, flush=True)
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
        "-user_agent", "Mozilla/5.0 MeloDrift/1.0",
        "-protocol_whitelist", "file,http,https,tcp,tls,crypto,data",
        "-allowed_extensions", "ALL",
        "-i", stream_url,
        "-map", "0:v:0", "-map", "0:a?",
        "-c", "copy", "-bsf:a", "aac_adtstoasc",
        "-movflags", "+faststart", str(TARGET),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        print("Direct HLS remux failed:", (result.stderr or "")[-5000:], flush=True)
        # Fallback: let FFmpeg read the playlist as a normal HLS input and
        # re-encode video only; this also avoids relying on Gradio file routes.
        fallback = [
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
            "-user_agent", "Mozilla/5.0 MeloDrift/1.0",
            "-protocol_whitelist", "file,http,https,tcp,tls,crypto,data",
            "-allowed_extensions", "ALL",
            "-i", stream_url,
            "-map", "0:v:0", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac",
            "-movflags", "+faststart", str(TARGET),
        ]
        retry = subprocess.run(fallback, capture_output=True, text=True)
        if retry.returncode != 0:
            fail("FFmpeg could not fetch the remote HLS playlist and its segments: " + (retry.stderr or "")[-5000:])
    if not TARGET.is_file() or TARGET.stat().st_size < 10000:
        fail("Remote HLS fetch completed without a valid-size MP4.")

def make_mp4():
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
        "-i", str(RAW), "-map", "0:v:0", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
        str(TARGET),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        fail("FFmpeg could not convert the combined stream: " + (result.stderr or "")[-4000:])
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height", "-of", "json", str(TARGET)],
        capture_output=True, text=True,
    )
    if probe.returncode:
        fail("ffprobe could not read the generated MP4: " + probe.stderr[-2000:])
    metadata = json.loads(probe.stdout)
    duration = float(metadata.get("format", {}).get("duration", 0))
    if duration <= 0 or TARGET.stat().st_size < 10000:
        fail("MP4 validation failed: " + repr(metadata))
    print("VERIFIED_MP4", json.dumps(metadata), flush=True)
    print(f"SUCCESS: {TARGET} ({TARGET.stat().st_size} bytes)", flush=True)

started = time.time()
payload = call_stream_endpoint()
print(f"Generation and stream completion returned after {time.time() - started:.1f}s", flush=True)
stream_url = extract_stream_url(payload)
download_combined_stream(stream_url)
make_mp4()
