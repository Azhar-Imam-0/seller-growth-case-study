import json, os, subprocess, tempfile, zipfile
from pathlib import Path
import requests
from gradio_client import Client, handle_file
from huggingface_hub import HfApi

REPO = "Azhar-Imam-0/seller-growth-case-study"
ARTIFACT_ID = "18343229276"
SPACE_ID = "aidealab/AnimeGen-I2V"
TOKEN = os.environ["HF_TOKEN"]
GH_TOKEN = os.environ["GITHUB_TOKEN"]
OUT = Path("proof")
print("V2_MOTION_PROOF_PIPELINE=portrait-reference-conditioned-single-shot", flush=True)
OUT.mkdir(exist_ok=True)

def run(cmd):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True)

def main():
    quota = HfApi(token=TOKEN).get_zero_gpu_quota()
    remaining = float(getattr(quota, "remaining", 0) or 0)
    print(f"ZERO_GPU_SECONDS_BEFORE={remaining:.2f}", flush=True)
    if remaining < 90:
        raise SystemExit("Not enough verified ZeroGPU quota for one controlled motion proof.")

    url = f"https://api.github.com/repos/{REPO}/actions/artifacts/{ARTIFACT_ID}/zip"
    r = requests.get(url, headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json"}, timeout=90)
    r.raise_for_status()
    zpath = OUT / "source_video.zip"
    zpath.write_bytes(r.content)
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if n.endswith(".mp4")]
        if not names:
            raise RuntimeError("Previous verified story artifact contains no MP4.")
        z.extract(names[0], OUT)
        source = OUT / names[0]
    ref = OUT / "arjun_portrait_reference.png"
    # Reuse the previous story's Arjun design, crop natively to portrait around his face and torso.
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
    client = Client(SPACE_ID, hf_token=TOKEN, verbose=True)
    result = client.predict(image=handle_file(str(ref)), prompt=prompt,
                            negative_prompt=negative, api_name="/generate_video")
    print("GRADIO_RESULT=" + repr(result), flush=True)
    if isinstance(result, dict):
        generated = result.get("path") or result.get("video")
    elif isinstance(result, (tuple, list)):
        generated = result[0]
    else:
        generated = result
    if not generated or not Path(str(generated)).exists():
        raise RuntimeError(f"Space returned no locally retrievable video: {result!r}")
    raw = Path(str(generated))
    final = OUT / "melo_drift_v2_motion_proof.mp4"
    run(["ffmpeg","-y","-i",str(raw),"-an","-vf","scale=576:1024:force_original_aspect_ratio=decrease,pad=576:1024:(ow-iw)/2:(oh-ih)/2,setsar=1",
         "-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(final)])
    probe = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_name,width,height","-of","json",str(final)],text=True)
    print("FFPROBE=" + probe, flush=True)
    data=json.loads(probe)
    v=next(s for s in data["streams"] if s.get("codec_name")=="h264")
    duration=float(data["format"]["duration"])
    if v.get("width") != 576 or v.get("height") != 1024 or duration < 1:
        raise RuntimeError("Motion proof failed MP4 validation.")
    print(f"PROOF_VALIDATED duration={duration:.3f}s size={v['width']}x{v['height']}", flush=True)
    after=HfApi(token=TOKEN).get_zero_gpu_quota()
    print("ZERO_GPU_SECONDS_AFTER=" + str(getattr(after,"remaining",None)), flush=True)

if __name__ == "__main__":
    main()
