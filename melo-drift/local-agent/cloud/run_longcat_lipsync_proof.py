import asyncio, json, os, subprocess, traceback, urllib.parse, zipfile
from pathlib import Path
import av
import edge_tts
import imageio_ffmpeg
import requests
from huggingface_hub import HfApi

REPO = "Azhar-Imam-0/seller-growth-case-study"
ARTIFACT_ID = "18343229276"
SPACE_BASE = "https://prashantprakash28-longcat-video-avatar-1-5-demo.hf.space"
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

async def make_voice(path):
    line = "पीछे... कौन है? जवाब दो!"
    tts = edge_tts.Communicate(line, "hi-IN-MadhurNeural", rate="-12%", pitch="-10Hz")
    await tts.save(str(path.with_suffix(".mp3")))
    run(["ffmpeg","-y","-i",str(path.with_suffix(".mp3")),"-ac","1","-ar","16000","-c:a","pcm_s16le",str(path)])

def upload(path, mime):
    with path.open("rb") as f:
        r=requests.post(SPACE_BASE+"/gradio_api/upload",headers=HEADERS,
                        files=[("files",(path.name,f,mime))],timeout=90)
    r.raise_for_status()
    data=r.json()
    result=data[0] if isinstance(data,list) else data
    print(f"UPLOADED_{path.name}="+str(result),flush=True)
    return result

def main():
    before=quota_remaining()
    print(f"ZERO_GPU_SECONDS_BEFORE={before:.2f}",flush=True)
    if before < 140:
        raise RuntimeError(f"LongCat needs up to 128 GPU seconds; remaining quota is only {before:.2f}.")
    zpath=OUT/"source_video.zip"
    r=requests.get(f"https://api.github.com/repos/{REPO}/actions/artifacts/{ARTIFACT_ID}/zip",
                   headers={"Authorization":f"Bearer {GH_TOKEN}","Accept":"application/vnd.github+json"},timeout=90)
    r.raise_for_status(); zpath.write_bytes(r.content)
    with zipfile.ZipFile(zpath) as z:
        names=[n for n in z.namelist() if n.endswith(".mp4")]
        if not names: raise RuntimeError("Previous story artifact has no MP4.")
        z.extract(names[0],OUT); source=OUT/names[0]
    image=OUT/"arjun_speaking_portrait.png"
    run(["ffmpeg","-y","-ss","3","-i",str(source),"-frames:v","1","-vf",
         "crop=405:720:438:0,scale=576:1024:flags=lanczos",str(image)])
    audio=OUT/"arjun_hindi_dialogue.wav"
    asyncio.run(make_voice(audio))
    image_path=upload(image,"image/png")
    audio_path=upload(audio,"audio/wav")
    payload={"data":[
        {"path":image_path,"meta":{"_type":"gradio.FileData"}},
        {"path":audio_path,"meta":{"_type":"gradio.FileData"}},
        "An Indian night-bus driver in a dark olive jacket speaking directly to the camera inside a dim bus at night. Preserve the exact anime character design and face from the reference image. He looks over his shoulder with controlled fear, eyebrows tense, eyes searching the darkness, mouth movements precisely following the supplied Hindi speech. Rain and faint cold reflections move behind him. Tight cinematic portrait framing, expressive natural facial performance, subtle head and shoulder movement, dark suspenseful atmosphere, stable face and clothing, no cuts, no morphing, no subtitles or text.",
        "480p",42.0,"Clean speech (fast)","DBCache faster"
    ]}
    start=requests.post(SPACE_BASE+"/gradio_api/call/generate_avatar",
                        headers={**HEADERS,"Content-Type":"application/json"},json=payload,timeout=90)
    print("CALL_START_STATUS="+str(start.status_code),"BODY="+start.text[:4000],flush=True)
    start.raise_for_status(); event_id=start.json()["event_id"]
    outputs=[]
    with requests.get(SPACE_BASE+"/gradio_api/call/generate_avatar/"+event_id,
                      headers=HEADERS,stream=True,timeout=(30,240)) as stream:
        stream.raise_for_status()
        for raw in stream.iter_lines(decode_unicode=True):
            if not raw: continue
            line=raw.decode("utf-8","replace") if isinstance(raw,bytes) else raw
            print("SSE="+line[:2500],flush=True)
            if line.startswith("data:"):
                try: parsed=json.loads(line[5:].strip())
                except Exception: continue
                outputs.append(parsed)
                if isinstance(parsed,dict) and parsed.get("error"):
                    raise RuntimeError("LongCat Space error: "+json.dumps(parsed))
                if isinstance(parsed,list) and parsed and isinstance(parsed[0],dict) and parsed[0].get("error"):
                    raise RuntimeError("LongCat Space error: "+json.dumps(parsed))
    (OUT/"longcat_result.json").write_text(json.dumps(outputs,ensure_ascii=False,indent=2))
    if not outputs: raise RuntimeError("LongCat returned no output events.")
    final_data=outputs[-1]
    if isinstance(final_data,list): final_data=final_data[0] if final_data else {}
    if not isinstance(final_data,dict): raise RuntimeError("Unexpected LongCat result: "+repr(final_data))
    url=final_data.get("url"); remote=final_data.get("path")
    if url: download_url=url if url.startswith("http") else SPACE_BASE+url
    elif remote: download_url=SPACE_BASE+"/gradio_api/file="+urllib.parse.quote(remote,safe="/")
    else: raise RuntimeError("LongCat output has no file URL/path: "+repr(final_data))
    video=requests.get(download_url,headers=HEADERS,timeout=120); video.raise_for_status()
    raw_video=OUT/"longcat_raw.mp4"; raw_video.write_bytes(video.content)
    container=av.open(str(raw_video)); v=next(s for s in container.streams if s.type=="video")
    duration=float(container.duration/av.time_base) if container.duration else float(v.duration*v.time_base)
    details={"codec":v.codec_context.name,"width":v.width,"height":v.height,"duration":duration}
    print("VIDEO_VALIDATION="+json.dumps(details),flush=True)
    if duration<4.5 or duration>5.5: raise RuntimeError("Unexpected LongCat duration.")
    if v.width>=v.height:
        final=OUT/"melo_drift_v2_lipsync_proof.mp4"
        run(["ffmpeg","-y","-i",str(raw_video),"-vf","crop='min(iw,ih*9/16)':ih,scale=576:1024:flags=lanczos,setsar=1",
             "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest",str(final)])
    else:
        final=OUT/"melo_drift_v2_lipsync_proof.mp4"
        run(["ffmpeg","-y","-i",str(raw_video),"-vf","scale=576:1024:force_original_aspect_ratio=decrease,pad=576:1024:(ow-iw)/2:(oh-ih)/2,setsar=1",
             "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest",str(final)])
    c=av.open(str(final)); vs=next(s for s in c.streams if s.type=="video"); aud=next((s for s in c.streams if s.type=="audio"),None)
    dur=float(c.duration/av.time_base) if c.duration else 0
    if vs.width!=576 or vs.height!=1024 or aud is None or dur<4.5: raise RuntimeError("Final portrait/audio validation failed.")
    print(f"PROOF_VALIDATED duration={dur:.3f}s size={vs.width}x{vs.height} audio={aud.codec_context.name}",flush=True)
    print("ZERO_GPU_SECONDS_AFTER="+str(quota_remaining()),flush=True)

if __name__=="__main__":
    try: main()
    except Exception:
        (OUT/"failure_traceback.txt").write_text(traceback.format_exc())
        try: print("ZERO_GPU_SECONDS_ON_FAILURE="+str(quota_remaining()),flush=True)
        except Exception as e: print("QUOTA_CHECK_ERROR="+repr(e),flush=True)
        raise
