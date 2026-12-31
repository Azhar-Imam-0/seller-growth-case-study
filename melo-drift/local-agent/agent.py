#!/usr/bin/env python3
"""Melo Drift local video-production agent. Uses only Python stdlib + local Ollama."""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT / "workspace"
PROJECTS = WORKSPACE / "projects"
DB_PATH = WORKSPACE / "agent-memory.sqlite3"
DEFAULT_OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("MELO_MODEL", "qwen2.5:7b")

SYSTEM_PROMPT = """You are the showrunner, horror screenwriter, anime director and production planner for Melo Drift, a short-form cinematic horror channel.

Your job is to create a visually coherent, frightening, understandable short video. Do not write vague mood montages. Every shot must advance the same story and show an identifiable event. The viewer must understand who the protagonist is, what they want, what goes wrong, what changes, and what the final reveal means.

Creative rules:
- The first 1-3 seconds must create a specific curiosity gap or immediate threat.
- Use a clear cause-and-effect chain. Every scene must connect to the previous one.
- Keep character identity, clothing, age, hair, proportions and props consistent.
- Specify what is visible on screen, subject movement, camera movement, lighting and composition.
- Make dialogue short, natural and necessary. Do not narrate what the image already clearly shows.
- Build tension in stages; include a meaningful escalation and a memorable final sting.
- Avoid generic stock-footage descriptions, random unrelated imagery and unexplained symbolism.
- For anime horror, describe an original 2D/2.5D anime visual language, not a copy of a known franchise or artist.
- Do not claim any video or image has been generated. You are creating a production plan only.
- Respect the requested total duration. Scene durations must add up exactly to it.
- Return only valid JSON matching the schema requested by the user prompt. No Markdown fences or commentary.

JSON shape:
{
  "title": "string",
  "logline": "string",
  "hook": "string",
  "visual_style": "string",
  "character_bible": [{"name":"string","appearance":"string","continuity_rules":["string"]}],
  "world_bible": ["string"],
  "scenes": [{
    "scene_number": 1,
    "duration_seconds": 5,
    "story_purpose": "string",
    "visual_action": "string",
    "shot_and_camera": "string",
    "lighting_and_color": "string",
    "dialogue_or_voiceover": "string",
    "sound_design": "string",
    "transition": "string",
    "generation_prompt": "string",
    "negative_prompt": "string"
  }],
  "continuity_checks": ["string"],
  "edit_notes": ["string"],
  "quality_gate": ["string"]
}
"""

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def init_db() -> None:
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    PROJECTS.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS agent_runs (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                idea TEXT NOT NULL,
                model TEXT NOT NULL,
                status TEXT NOT NULL,
                plan_path TEXT,
                error TEXT
            )
        """)
        con.commit()

def http_json(url: str, payload: dict[str, Any] | None = None, timeout: int = 300) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def ollama_tags(host: str) -> list[str]:
    result = http_json(f"{host}/api/tags", timeout=8)
    return [m.get("name", "") for m in result.get("models", [])]

def extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^\`\`\`(?:json)?\s*", "", text)
        text = re.sub(r"\s*\`\`\`$", "", text)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Model did not return a JSON object.")
        value = json.loads(text[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("Model output must be a JSON object.")
    return value

def validate_plan(plan: dict[str, Any], duration: int) -> None:
    required = ["title", "logline", "hook", "visual_style", "character_bible", "world_bible", "scenes"]
    missing = [key for key in required if key not in plan]
    if missing:
        raise ValueError("Missing required plan fields: " + ", ".join(missing))
    scenes = plan["scenes"]
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Plan must contain at least one scene.")
    total = 0
    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            raise ValueError(f"Scene {index} is not an object.")
        for key in ["visual_action", "shot_and_camera", "generation_prompt", "sound_design"]:
            if not str(scene.get(key, "")).strip():
                raise ValueError(f"Scene {index} is missing {key}.")
        seconds = scene.get("duration_seconds")
        if not isinstance(seconds, int) or seconds <= 0:
            raise ValueError(f"Scene {index} has an invalid duration_seconds.")
        total += seconds
    if total != duration:
        raise ValueError(f"Scene durations total {total}s, but requested duration is {duration}s.")
    if not str(plan.get("hook", "")).strip():
        raise ValueError("The hook cannot be empty.")

def create_plan(idea: str, duration: int, model: str, host: str, style: str) -> Path:
    init_db()
    run_id = uuid.uuid4().hex[:12]
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO agent_runs(id,created_at,idea,model,status) VALUES(?,?,?,?,?)",
            (run_id, now_iso(), idea, model, "planning")
        )
        con.commit()

    user_prompt = f"""Create a complete production plan for this video idea:
IDEA: {idea}
TARGET DURATION: exactly {duration} seconds
VISUAL DIRECTION: {style}
FORMAT: vertical 9:16 short-form video.

Make enough scenes to tell a complete story. Scene durations must add up to exactly {duration}. For each scene provide a generation_prompt that can stand alone but repeats the relevant character and location continuity details. Make the story understandable even with sound off, while keeping dialogue and sound design valuable. Return the required JSON object only."""

    try:
        response = http_json(
            f"{host}/api/chat",
            {
                "model": model,
                "stream": False,
                "format": "json",
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                "options": {"temperature": 0.75}
            },
            timeout=600
        )
        plan = extract_json(response.get("message", {}).get("content", ""))
        validate_plan(plan, duration)
        project_dir = PROJECTS / run_id
        project_dir.mkdir(parents=True, exist_ok=True)
        plan_path = project_dir / "production-plan.json"
        plan["project_id"] = run_id
        plan["created_at"] = now_iso()
        plan["requested_duration_seconds"] = duration
        plan["model"] = model
        plan["status"] = "plan_created_video_not_generated"
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with sqlite3.connect(DB_PATH) as con:
            con.execute(
                "UPDATE agent_runs SET status=?,plan_path=? WHERE id=?",
                ("plan_created_video_not_generated", str(plan_path), run_id)
            )
            con.commit()
        return plan_path
    except Exception as exc:
        with sqlite3.connect(DB_PATH) as con:
            con.execute("UPDATE agent_runs SET status=?,error=? WHERE id=?", ("failed", str(exc), run_id))
            con.commit()
        raise

def doctor(host: str, model: str) -> int:
    print("Melo Drift local agent — system check")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Workspace: {WORKSPACE}")
    try:
        tags = ollama_tags(host)
        print(f"Ollama: reachable at {host}")
        if model in tags or any(t.split(":")[0] == model.split(":")[0] for t in tags):
            print(f"Model: {model} (available)")
        else:
            print(f"Model: {model} (not downloaded; run: ollama pull {model})")
            print("Available models:", ", ".join(tags) if tags else "(none)")
    except Exception as exc:
        print(f"Ollama: unavailable ({exc})")
        print("Install/start Ollama, then pull a local model.")
    import shutil
    print(f"FFmpeg: {shutil.which('ffmpeg') or 'not found (needed for editing stage)'}")
    print("Cloud/API billing: not used by this agent.")
    return 0

def main() -> int:
    parser = argparse.ArgumentParser(description="Melo Drift local video-production agent")
    parser.add_argument("--host", default=DEFAULT_OLLAMA, help="Local Ollama server URL")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("doctor", help="Check local prerequisites")
    check.add_argument("--model", default=DEFAULT_MODEL)
    plan = sub.add_parser("plan", help="Create a structured video production plan")
    plan.add_argument("--idea", required=True)
    plan.add_argument("--duration", type=int, default=55)
    plan.add_argument("--model", default=DEFAULT_MODEL)
    plan.add_argument("--style", default="Original cinematic anime horror; expressive character acting, dramatic framing, coherent geography, detailed 2D/2.5D backgrounds, restrained color palette.")
    args = parser.parse_args()
    if args.command == "doctor":
        return doctor(args.host, args.model)
    if args.duration < 10 or args.duration > 180:
        parser.error("--duration must be between 10 and 180 seconds")
    try:
        path = create_plan(args.idea, args.duration, args.model, args.host, args.style)
        print(f"PLAN_CREATED={path}")
        print("STATUS=plan_created_video_not_generated")
        return 0
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"ERROR: Could not reach local Ollama: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3

if __name__ == "__main__":
    raise SystemExit(main())
