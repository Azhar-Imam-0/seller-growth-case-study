import json, os, subprocess, zipfile, traceback, urllib.parse
from pathlib import Path
import requests
import av
import imageio_ffmpeg
from huggingface_hub import HfApi

REPO = "Azhar-Imam-0/seller-growth-case-study"
ARTIFACT_ID = "18343229276"
SPACE_BASE = "https://aidealab-animegen-i2v.hf.space"
TOKEN = os.environ["HF_TOKEN"]
GH_TOKEN = os.environ["GITHUB_TOKEN"]
OUT = Path("proof")
OUT.mkdir(exist_ok=True)
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

def run(cmd):
    cmd = [FFMPEG if x == "ffmpeg" else x for x in cmd]
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True)

def quota_remaining():
    q = HfApi(token=TOKEN).get_zero_gpu_quota()
    return float(getattr(q, "remaining", 0) or 0)

def main():
    before = quota_remaining()
    print(f"ZERO_GPU_SECONDS_BEFORE={before:.2f}", flush=True)
    if before < 90:
        raise RuntimeError("Not enough verified ZeroGPU quota for one controlled motion proof.")

    url = f"https://api.github.com/repos/{REPO}/actions/artifacts/{ARTIFACT_ID}/zip"
    r = requests.get(url, headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json"}, timeout=90)
    r.raise_for_status()
    zpath = OUT / "source_video.zip"
    zpath.write_bytes(r.content)
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if n.endswith(".mp4")]
        if not names:
            raise RuntimeError("Previous story artifact contains no MP4.")
        z.extract(names[0], OUT)
        source = OUT / names[0]
    ref = OUT / "arjun_portrait_reference.png"
    run(["ffmpeg","-y","-ss","3","-i",str(source),"-frames:v","1","-vf",
         "crop=405:720:438:0,scale=576:1024:flags=lanczos",str(ref)])

    prompt = (
      "Japanese 2D anime horror animation, preserve the exact same young Indian male bus driver "
      "from the reference image: short black hair, dark olive green zip jacket, same face and proportions. "
      "Tight cinematic portrait close-up inside a night bus in heavy rain. He suddenly hears a wet whisper "
      "behind him; his eyes snap sharply toward the rear-view mirror, pupils contract, eyebrows lift with "
      "genuine terror, breath catches, jaw trembles, shoulders tense. A cold lightning flash briefly reveals "
      "a child-shaped silhouette reflected behind his shoulder, then darkness returns. Slow deliberate camera "
      "push-in, subtle natural head movement and blinking, rain crawling down glass, deep blue-black shadows, "
      "high-end hand-drawn Japanese anime film aesthetic, detailed expressive face, coherent continuous motion, "
      "stable identity, no cuts, no morphing, no flicker, no subtitles, no text."
    )
    negative = (
      "3d, cgi, photorealistic, different person, face change, identity drift, extra limbs, deformed hands, "
      "warped eyes, melted face, morphing, flicker, jitter, shaky camera, duplicate character, text, watermark, "
      "low detail, blurry face, chibi, cartoon comedy"
    )

    with ref.open("rb") as image:
        up = requests.post(SPACE_BASE + "/gradio_api/upload", headers=HEADERS,
                           files=[("files", ("arjun_reference.png", image, "image/png"))], timeout=60)
    up.raise_for_status()
    uploaded = up.json()
    print("UPLOAD_RESPONSE=" + json.dumps(uploaded), flush=True)
    file_path = uploaded[0] if isinstance(uploaded, list) else uploaded
    payload = {"data": [
        {"path": file_path, "meta": {"_type": "gradio.FileData"}},
        prompt, negative
    ]}
    start = requests.post(SPACE_BASE + "/gradio_api/call/generate_video",
                          headers={**HEADERS, "Content-Type":"application/json"},
                          json=payload, timeout=60)
    print("CALL_START_STATUS=" + str(start.status_code), "CALL_START_BODY=" + start.text[:4000], flush=True)
    start.raise_for_status()
    event_id = start.json()["event_id"]

    events_url = SPACE_BASE + "/gradio_api/call/generate_video/" + event_id
    outputs = []
    with requests.get(events_url, headers=HEADERS, stream=True, timeout=(30,240)) as stream:
        stream.raise_for_status()
        for raw in stream.iter_lines(decode_unicode=True):
            if not raw:
                continue
            line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
            print("SSE=" + line[:2000], flush=True)
            if line.startswith("data:"):
                value = line[5:].strip()
                try:
                    parsed = json.loads(value)
                except Exception:
                    continue
                outputs.append(parsed)
                if isinstance(parsed, dict) and parsed.get("error"):
                    raise RuntimeError("AnimeGen Space returned error: " + json.dumps(parsed))
                if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict) and parsed[0].get("error"):
                    raise RuntimeError("AnimeGen Space returned error: " + json.dumps(parsed))
    (OUT / "gradio_result.json").write_text(json.dumps(outputs, ensure_ascii=False, indent=2))
    if not outputs:
        raise RuntimeError("AnimeGen returned no SSE output events.")
    final_data = outputs[-1]
    if isinstance(final_data, list):
        final_data = final_data[0] if final_data else {}
    if not isinstance(final_data, dict):
        raise RuntimeError("Unexpected AnimeGen output: " + repr(final_data))
    video_url = final_data.get("url")
    remote_path = final_data.get("path")
    if video_url:
        download_url = video_url if video_url.startswith("http") else SPACE_BASE + video_url
    elif remote_path:
        download_url = SPACE_BASE + "/gradio_api/file=" + urllib.parse.quote(remote_path, safe="/")
    else:
        raise RuntimeError("AnimeGen output has no downloadable URL/path: " + repr(final_data))
    video = requests.get(download_url, headers=HEADERS, timeout=120)
    video.raise_for_status()
    raw_video = OUT / "animegen_raw.mp4"
    raw_video.write_bytes(video.content)
    final = OUT / "melo_drift_v2_motion_proof.mp4"
    run(["ffmpeg","-y","-i",str(raw_video),"-an","-vf",
         "scale=576:1024:force_original_aspect_ratio=decrease,pad=576:1024:(ow-iw)/2:(oh-ih)/2,setsar=1",
         "-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(final)])
    container = av.open(str(final))
    v = next(s for s in container.streams if s.type == "video")
    duration = float(container.duration / av.time_base) if container.duration else float(v.duration * v.time_base)
    details = {"codec": v.codec_context.name, "width": v.width, "height": v.height, "duration": duration}
    print("VIDEO_VALIDATION=" + json.dumps(details), flush=True)
    if v.width != 576 or v.height != 1024 or duration < 1 or v.codec_context.name != "h264":
        raise RuntimeError("Motion proof failed MP4 validation.")
    print(f"PROOF_VALIDATED duration={duration:.3f}s size={v.width}x{v.height}", flush=True)
    print("ZERO_GPU_SECONDS_AFTER=" + str(quota_remaining()), flush=True)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        (OUT / "failure_traceback.txt").write_text(traceback.format_exc())
        try:
            print("ZERO_GPU_SECONDS_ON_FAILURE=" + str(quota_remaining()), flush=True)
        except Exception as quota_error:
            print("QUOTA_CHECK_ON_FAILURE=" + repr(quota_error), flush=True)
        raise
