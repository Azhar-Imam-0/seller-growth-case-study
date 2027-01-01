import json, os, sys
import httpx

TOKEN = os.environ.get("HF_TOKEN", "").strip()
SPACE_ID = "zerogpu-aoti/wan2-2-fp8da-aoti-faster"
BASE = "https://zerogpu-aoti-wan2-2-fp8da-aoti-faster.hf.space"
# Planned proof: portrait 480x832, 3.5 seconds, 4 steps.
# Source decorator estimates ~34 GPU seconds; require 20 seconds safety margin.
MIN_REQUIRED_QUOTA = 54.0

def main():
    if not TOKEN:
        raise SystemExit("BLOCKED: HF_TOKEN secret missing; no inference request sent.")
    headers = {"Authorization": f"Bearer {TOKEN}"}
    with httpx.Client(timeout=30, follow_redirects=True, headers=headers) as client:
        who = client.get("https://huggingface.co/api/whoami-v2")
        who.raise_for_status()
        print("HF_AUTH=OK")

        space = client.get(f"https://huggingface.co/api/spaces/{SPACE_ID}")
        space.raise_for_status()
        meta = space.json()
        runtime = meta.get("runtime", {})
        state = {
            "stage": runtime.get("stage"),
            "hardware": runtime.get("hardware"),
            "sdk": meta.get("sdk"),
            "private": meta.get("private"),
        }
        print("SPACE_RUNTIME=" + json.dumps(state, sort_keys=True))
        if runtime.get("stage") not in ("RUNNING", "RUNNING_BUILDING"):
            raise SystemExit("BLOCKED: Space is not in a usable running state; no inference sent.")

        config = client.get(BASE + "/config")
        config.raise_for_status()
        cfg = config.json()
        print("GRADIO_VERSION=" + str(cfg.get("version")))
        info = client.get(BASE + "/gradio_api/info")
        if info.status_code == 404:
            info = client.get(BASE + "/info")
        info.raise_for_status()
        api = info.json()
        print("GRADIO_API_INFO=" + json.dumps(api, ensure_ascii=False)[:10000])

        # Confirm the expected generate_video endpoint is present before considering any job.
        api_text = json.dumps(api)
        if "generate_video" not in api_text:
            raise SystemExit("BLOCKED: expected generate_video API not found; no inference sent.")

        from huggingface_hub import HfApi
        quota = HfApi(token=TOKEN).get_zero_gpu_quota()
        remaining = getattr(quota, "remaining", None)
        resets_at = getattr(quota, "resets_at", None)
        print("ZERO_GPU_QUOTA=" + json.dumps({
            "remaining": remaining,
            "resets_at": str(resets_at)
        }))
        if remaining is None or float(remaining) < MIN_REQUIRED_QUOTA:
            raise SystemExit(
                f"BLOCKED: need at least {MIN_REQUIRED_QUOTA}s quota for a ~34s proof plus margin; "
                "no GPU inference was submitted."
            )
        print("PREFLIGHT=PASS_NO_GPU_INFERENCE_SUBMITTED")
        print("NEXT_JOB=ONE_3.5S_PORTRAIT_PROOF_AT_4_STEPS_ONLY")

if __name__ == "__main__":
    main()
