import json, math, os, random, subprocess, sys, time, wave
from pathlib import Path
import httpx

SPACE_URL = "https://multimodalart-self-forcing.hf.space"
ROOT = Path("output/melo_drift_last_passenger")
SHOTS = ROOT / "shots"
ROOT.mkdir(parents=True, exist_ok=True)
SHOTS.mkdir(parents=True, exist_ok=True)
FPS = 15
HF_TOKEN = os.environ.get("HF_TOKEN", "").strip()
SHOT_SECONDS = 5
SHOT_COUNT = 8
TARGET_SECONDS = 40
CHARACTER = ("Arjun, a 28-year-old Indian night-bus driver, short black hair, faint scar through left eyebrow, "
             "dark olive driver jacket. Keep his exact face, hair, clothes, age and proportions identical in every shot. ")
BUS = ("The same old blue-and-cream Indian intercity bus, same driver's cabin and passenger aisle, "
       "rain-lashed rural highway at 2:17 AM, dense fog, cold blue moonlight and practical amber dashboard lights. ")
ENTITY = ("The same supernatural child: small child in a soaked yellow raincoat, pale grey face, long wet black hair, "
          "unnaturally dark eyes, disturbing stillness. Keep design and proportions identical. ")
STYLE = ("Premium theatrical hand-drawn Japanese anime horror, detailed painted backgrounds, expressive cinematic facial acting, "
         "smooth coherent motion, dramatic composition, controlled camera movement, high contrast lighting, vertical 9:16 portrait framing, keep all important faces and action centered in the narrow central safe area, close and medium shots, avoid wide establishing compositions. "
         "No morphing, no face drift, no extra limbs, no duplicate people, no flicker, no jitter, no melting, no style shifts, "
         "no random location changes, no gore, no text, no subtitles, no watermark. ")

SCENES = [
("HOOK — A terrifying pale child face with soaked black hair and pitch-dark eyes suddenly SLAMS against the outside of the moving bus windshield, inches from Arjun's face. Arjun jerks violently backward, eyes wide, mouth open, one hand wrenching the steering wheel. Violent camera jolt, lightning flash, instant shock in the first frame. The child is outside the glass, not fused with Arjun."),
("Arjun slams the brakes. Wide exterior view: the same bus sits alone on a deserted rain-soaked highway. Headlights carve through dense fog. The windshield is empty; the child has vanished. Wipers scrape slowly. Camera pushes toward the driver's window as Arjun scans the road, shaking."),
("Inside the cabin, Arjun stares into the rear-view mirror. In the mirror only, six soaked passengers sit perfectly still in the rear seats, all facing backwards with their heads turned away. The actual aisle behind Arjun is empty. Slow push toward the mirror; keep the reflection and real cabin spatially consistent."),
("Arjun whips around toward the passenger aisle. Every seat is empty. He turns back to the mirror: the six passengers are now much closer in the reflection, their heads still turned backwards. Arjun's breathing quickens; his hand trembles on the wheel. Same bus geometry and lighting."),
("The old mechanical ticket machine beside the driver rattles by itself and prints a long wet ticket. Close-up of Arjun's trembling fingers lifting it. The ticket reads only: LAST PASSENGER. Water drips from the paper onto the dashboard. The radio crackles in the background."),
("The bus PA speaker crackles. At the far end of the aisle, the child in the yellow raincoat stands motionless, back turned. Arjun looks up and freezes. He blinks; the child is suddenly several seats closer, still facing away. Slow controlled camera track, no cuts."),
("Arjun slams the door control. The doors close. Tiny wet footprints appear one by one along the aisle, moving toward the driver's seat although nobody is visible. Arjun watches in the mirror; the empty footprints stop directly behind his chair. Build tension with a slow camera creep."),
("FINAL SHOCK — Extreme close-up from behind Arjun's shoulder: the yellow-raincoat child is suddenly inches from his ear, wet black hair hanging over a pale face, black eyes fixed directly on camera. Arjun is frozen, unable to move. In the rear-view mirror, the driver's seat reflection is empty although Arjun is visibly sitting there. Violent camera snap, abrupt blackout.")
]

def run(cmd, label):
    p = subprocess.run(cmd, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(f"{label} failed:\n{(p.stderr or '')[-5000:]}")
    return p

def generate_one_once(index, scene):
    prompt = STYLE + CHARACTER + BUS + ENTITY + f" Story shot {index+1} of 8, part of one continuous 40-second horror short titled THE LAST PASSENGER. " + scene
    with httpx.Client(timeout=httpx.Timeout(900, connect=45), follow_redirects=True) as client:
        print(f"SHOT {index+1}/{SHOT_COUNT}: submitting generation", flush=True)
        headers = {"Authorization": f"Bearer {HF_TOKEN}"} if HF_TOKEN else {}
        r = client.post(f"{SPACE_URL}/gradio_api/call/video_generation_handler_streaming",
                        json={"data": [prompt, 20261231 + index * 97, FPS]}, headers=headers)
        r.raise_for_status()
        event_id = r.json().get("event_id")
        if not event_id:
            raise RuntimeError("Hugging Face returned no event_id: " + r.text[:1000])
        completed = None
        event_name, data_lines = None, []
        with client.stream("GET", f"{SPACE_URL}/gradio_api/call/video_generation_handler_streaming/{event_id}",
                           headers={**headers, "Accept":"text/event-stream"}) as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if not line:
                    if event_name == "complete" and data_lines:
                        completed = json.loads("\n".join(data_lines)); break
                    if event_name == "error":
                        payload = "\n".join(data_lines)[:4000]
                        print(f"HF SSE ERROR shot={index+1} event_id={event_id} payload={payload!r}", file=sys.stderr, flush=True)
                        low = payload.lower()
                        if any(term in low for term in ("quota", "exceeded", "unauthenticated", "sign in", "unauthorized", "401", "403")):
                            raise RuntimeError(f"HF_AUTH_OR_QUOTA_ERROR shot={index+1} event_id={event_id}: {payload}")
                        if payload.strip() == "null" and HF_TOKEN:
                            try:
                                from huggingface_hub import HfApi
                                q = HfApi(token=HF_TOKEN).get_zero_gpu_quota()
                                left = getattr(q, "remaining", None)
                                reset = getattr(q, "resets_at", None)
                                print(f"Quota check after opaque HF error: remaining={left}; resets_at={reset}", flush=True)
                                if left is not None and left < 60:
                                    raise RuntimeError(f"HF_AUTH_OR_QUOTA_ERROR: quota below 60 GPU-seconds ({left} left; resets at {reset}).")
                            except RuntimeError:
                                raise
                            except Exception as quota_exc:
                                print(f"Could not classify opaque HF error from quota endpoint: {quota_exc}", file=sys.stderr, flush=True)
                        raise RuntimeError(f"HF_TRANSIENT_GENERATION_ERROR shot={index+1} event_id={event_id}: {payload}")
                    event_name, data_lines = None, []
                    continue
                if line.startswith("event:"): event_name = line.split(":",1)[1].strip()
                elif line.startswith("data:"): data_lines.append(line.split(":",1)[1].strip())
        if not completed or not isinstance(completed, list) or not completed:
            raise RuntimeError("No completed video payload returned.")
        first = completed[0]
        media = first.get("video") if isinstance(first,dict) and isinstance(first.get("video"),dict) else first
        url = media.get("url") if isinstance(media,dict) else None
        if not url: raise RuntimeError("No HLS URL in generated payload: " + repr(first)[:1200])
        stream_url = httpx.URL(SPACE_URL).join(url)
    out = SHOTS / f"shot_{index+1:02d}.mp4"
    cmd = ["ffmpeg","-hide_banner","-loglevel","error","-y","-user_agent","Mozilla/5.0 MeloDrift/1.0",
           "-protocol_whitelist","file,http,https,tcp,tls,crypto,data","-allowed_extensions","ALL",
           "-i",str(stream_url),"-t",str(SHOT_SECONDS),"-an","-vf","scale=1280:2276:force_original_aspect_ratio=increase,crop=1280:2276,scale=720:1280",
           "-r",str(FPS),"-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-an",str(out)]
    run(cmd, f"download/encode shot {index+1}")
    print(f"SHOT {index+1} SAVED: {out.stat().st_size} bytes", flush=True)
    return out


def valid_shot(path):
    if not path.exists() or path.stat().st_size < 100_000:
        return False
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type", "-of", "json", str(path)],
                       text=True, capture_output=True)
    if p.returncode:
        return False
    try:
        meta = json.loads(p.stdout)
        duration = float(meta.get("format", {}).get("duration", 0))
        return 4.5 <= duration <= 5.5 and any(x.get("codec_type") == "video" for x in meta.get("streams", []))
    except Exception:
        return False

def generate_one(index, scene):
    out = SHOTS / f"shot_{index+1:02d}.mp4"
    if valid_shot(out):
        print(f"SHOT {index+1}/{SHOT_COUNT}: reusing validated cached clip ({out.stat().st_size} bytes)", flush=True)
        return out
    if out.exists():
        out.unlink()
    delays = (10, 20, 40)
    for attempt, delay in enumerate(delays, start=1):
        try:
            print(f"SHOT {index+1}/{SHOT_COUNT}: attempt {attempt}/{len(delays)}", flush=True)
            return generate_one_once(index, scene)
        except Exception as exc:
            message = str(exc)
            print(f"SHOT {index+1} ATTEMPT {attempt} FAILED: {message}", file=sys.stderr, flush=True)
            if "HF_AUTH_OR_QUOTA_ERROR" in message:
                raise
            if attempt == len(delays):
                raise RuntimeError(f"Shot {index+1} failed after {len(delays)} attempts. Last error: {message}") from exc
            print(f"Retrying shot {index+1} after {delay}s; previously completed clips will be retained.", flush=True)
            time.sleep(delay)

def check_hf_access():
    if not HF_TOKEN:
        raise RuntimeError(
            "HF_TOKEN secret is missing. Add a Hugging Face User Access Token as a GitHub Actions "
            "repository secret named HF_TOKEN, then rerun. No anonymous/shared GPU request was sent."
        )
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    with httpx.Client(timeout=30, follow_redirects=True, headers=headers) as client:
        who = client.get("https://huggingface.co/api/whoami-v2")
        if who.status_code in (401, 403):
            raise RuntimeError(f"HF_TOKEN authentication failed ({who.status_code}). Create a valid read token.")
        who.raise_for_status()
    print("Hugging Face token authentication: OK", flush=True)
    try:
        from huggingface_hub import HfApi
        quota = HfApi(token=HF_TOKEN).get_zero_gpu_quota()
        remaining = getattr(quota, "remaining", None)
        resets = getattr(quota, "resets_at", None)
        print(f"ZeroGPU quota preflight: remaining={remaining} GPU-seconds; resets_at={resets}", flush=True)
        if remaining is not None and remaining < 60:
            raise RuntimeError(f"HF_AUTH_OR_QUOTA_ERROR: only {remaining} ZeroGPU seconds remain; wait until {resets}.")
    except RuntimeError:
        raise
    except Exception as exc:
        print(f"ZeroGPU quota endpoint unavailable for this token (continuing with authenticated requests): {exc}", file=sys.stderr, flush=True)

def make_audio():
    # Build original 40s horror score and event SFX with deterministic synthesis.
    import array
    sr, n = 48000, 40 * 48000
    score, sfx = array.array("h"), array.array("h")
    rng = random.Random(4017)
    for i in range(n):
        t = i / sr
        # low cinematic drone with dissonant upper partials and slow breathing modulation
        mod = 0.65 + 0.35 * math.sin(2 * math.pi * 0.075 * t)
        drone = (0.19 * math.sin(2*math.pi*42*t) +
                 0.11 * math.sin(2*math.pi*43.7*t) +
                 0.055 * math.sin(2*math.pi*86*t + 0.4*math.sin(2*math.pi*0.13*t))) * mod
        pulse_env = max(0.0, 1.0 - ((t % 1.05) / 0.28))
        heartbeat = 0.14 * pulse_env * math.sin(2*math.pi*58*t) if t > 8 else 0.0
        rising = 0.0
        for start in (2.2, 12.0, 22.0, 31.0, 37.0):
            d=t-start
            if 0 <= d < 2.2:
                rising += 0.10 * (d/2.2) * math.sin(2*math.pi*(90+90*d)*t)
        val = max(-0.8,min(0.8,drone+heartbeat+rising))
        score.append(int(val*21000))
        # impact/static/metallic knocks at selected moments
        fx=0.0
        for start,dur,amp,freq in ((0.08,.65,.75,48),(9.5,.28,.30,130),(19.8,.35,.42,72),(29.8,.25,.35,95),(37.4,.75,.95,38)):
            d=t-start
            if 0 <= d < dur:
                env=math.exp(-d*(8 if freq<60 else 16))
                noise=(rng.random()*2-1)*0.35
                fx += amp*env*(0.65*math.sin(2*math.pi*freq*d)+0.35*noise)
        # radio static bursts
        for start in (5.8,15.2,25.4,34.2):
            d=t-start
            if 0 <= d < .45:
                fx += .16*(rng.random()*2-1)*math.exp(-d*3)
        sfx.append(int(max(-.95,min(.95,fx))*25000))
    with wave.open(str(ROOT/"score.wav"),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(score.tobytes())
    with wave.open(str(ROOT/"sfx.wav"),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(sfx.tobytes())

def make_voice():
    # Free neural Hindi TTS; no API key. If unavailable, fail rather than silently omit dialogue.
    text = ("रात के दो बजकर सत्रह मिनट थे। अरुण की बस में सिर्फ़ एक यात्री होना चाहिए था। "
            "लेकिन आईने में छह लोग बैठे थे। सबकी गर्दन उल्टी तरफ़ मुड़ी हुई थी। "
            "टिकट मशीन ने अपने आप एक पर्ची निकाली। उस पर लिखा था—आख़िरी यात्री। "
            "तभी पीछे से किसी बच्चे ने फुसफुसाया... ड्राइवर साहब, मेरी सीट तो आपके पीछे है। "
            "अरुण ने आईने में देखा। ड्राइवर की सीट खाली थी। लेकिन वह खुद वहीं बैठा था।")
    run([sys.executable,"-m","pip","install","-q","edge-tts"],"install Hindi voice")
    run([sys.executable,"-m","edge_tts","--voice","hi-IN-MadhurNeural","--rate=-18%","--pitch=-12Hz","--text",text,
         "--write-media",str(ROOT/"narration.mp3")],"Hindi neural narration")

def assemble(shots):
    concat = ROOT/"concat.txt"
    concat.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in shots),encoding="utf-8")
    silent = ROOT/"picture.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(concat),
         "-t","40","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
         "-vf","scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280",
         "-r",str(FPS),"-movflags","+faststart",str(silent)],"join visual shots")
    voice = ROOT/"narration.mp3"
    score = ROOT/"score.wav"
    sfx = ROOT/"sfx.wav"
    final = Path("output/melo_drift_last_passenger_40s.mp4")
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(silent),"-i",str(voice),"-i",str(score),"-i",str(sfx),
         "-filter_complex","[1:a]volume=1.35,adelay=500|500[v];[2:a]volume=0.72[m];[3:a]volume=0.95[f];[v][m][f]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.92[a]",
         "-map","0:v:0","-map","[a]","-t","40","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(final)],
        "mix narration, score and SFX")
    probe = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,codec_name,width,height","-of","json",str(final)],
                           text=True,capture_output=True)
    if probe.returncode: raise RuntimeError("Final ffprobe failed: "+probe.stderr)
    meta=json.loads(probe.stdout)
    streams=meta.get("streams",[])
    if abs(float(meta.get("format",{}).get("duration",0))-40)>0.25: raise RuntimeError("Final video is not 40 seconds: "+str(meta))
    if not any(x.get("codec_type")=="audio" for x in streams): raise RuntimeError("Final MP4 has no audio stream.")
    video = next((x for x in streams if x.get("codec_type")=="video"), {})
    if (video.get("width"), video.get("height")) != (720,1280): raise RuntimeError("Final video is not portrait 9:16: "+str(video))
    (ROOT/"validation.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    print("FINAL VERIFIED:",json.dumps(meta),flush=True)
    print("OUTPUT:",final,final.stat().st_size,"bytes",flush=True)

def main():
    check_hf_access()
    shots=[]
    for i,scene in enumerate(SCENES):
        shots.append(generate_one(i,scene))
        time.sleep(3)
    make_audio()
    make_voice()
    assemble(shots)

if __name__=="__main__":
    try: main()
    except Exception as e:
        print("PRODUCTION FAILED:",repr(e),file=sys.stderr,flush=True)
        raise
