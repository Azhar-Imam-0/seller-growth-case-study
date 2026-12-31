import json, os, sys
import httpx

TOKEN = os.environ.get("HF_TOKEN", "").strip()
SPACES = [
    ("aidealab/AnimeGen-I2V", "https://aidealab-animegen-i2v.hf.space"),
    ("Asahina2K/animagine-xl-3.1", "https://asahina2k-animagine-xl-3-1.hf.space"),
]

def main():
    if not TOKEN:
        raise SystemExit("BLOCKED: HF_TOKEN secret missing; no inference request sent.")
    headers = {"Authorization": f"Bearer {TOKEN}"}
    with httpx.Client(timeout=30, follow_redirects=True, headers=headers) as client:
        who = client.get("https://huggingface.co/api/whoami-v2")
        who.raise_for_status()
        print("HF_AUTH=OK")
        for space_id, base in SPACES:
            space = client.get(f"https://huggingface.co/api/spaces/{space_id}")
            space.raise_for_status()
            meta = space.json()
            runtime = meta.get("runtime", {})
            print("SPACE_ID=" + space_id)
            print("SPACE_RUNTIME=" + json.dumps({
                "stage": runtime.get("stage"),
                "hardware": runtime.get("hardware"),
                "gcTimeout": runtime.get("gcTimeout"),
                "sdk": meta.get("sdk"),
                "private": meta.get("private")
            }, sort_keys=True))
            config = client.get(base + "/config")
            config.raise_for_status()
            cfg = config.json()
            print("GRADIO_VERSION=" + str(cfg.get("version")))
            print("GRADIO_API_PREFIX=" + str(cfg.get("api_prefix")))
            info = client.get(base + "/gradio_api/info")
            if info.status_code == 404:
                info = client.get(base + "/info")
            info.raise_for_status()
            data = info.json()
            print("API_INFO_" + space_id.replace("/", "_") + "=" + json.dumps(data, ensure_ascii=False)[:12000])
        try:
            from huggingface_hub import HfApi
            quota = HfApi(token=TOKEN).get_zero_gpu_quota()
            print("ZERO_GPU_QUOTA=" + json.dumps({
                "remaining": getattr(quota, "remaining", None),
                "resets_at": str(getattr(quota, "resets_at", None))
            }))
        except Exception as exc:
            print("ZERO_GPU_QUOTA_UNAVAILABLE=" + repr(exc))
            raise SystemExit("BLOCKED: could not verify account quota; no GPU inference was submitted.")
        print("PREFLIGHT=PASS_NO_GPU_INFERENCE_SUBMITTED")

if __name__ == "__main__":
    main()
