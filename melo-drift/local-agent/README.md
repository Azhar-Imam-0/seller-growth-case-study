# Melo Drift Local Video Agent

A zero-paid-API local agent foundation for planning and managing short-form video production.

## What this first build does

- Runs its language model locally through Ollama.
- Converts a video idea into a structured, scene-by-scene production plan.
- Enforces a hook, coherent cause-and-effect story, character continuity, shot direction, dialogue, sound design and editing notes.
- Saves plans and run history in a local SQLite database.
- Checks local prerequisites without sending project data to an external service.

It does **not yet** automate Google Flow or generate video files. That requires a compatible local machine and a verified browser session / local video model. Those modules are deliberately kept separate so the agent does not claim a video exists when it has only written a plan.

## Requirements

- Python 3.10+
- Ollama: https://ollama.com/
- A local model. Start with `qwen2.5:7b` if your hardware can run it; use a smaller model on limited RAM.
- FFmpeg is recommended for the later editing stage.

No Python packages are required for the core agent.

## Quick start

1. Install Ollama and start the Ollama service.
2. Pull a local model, for example:

   ```bash
   ollama pull qwen2.5:7b
   ```

3. From this directory, run:

   ```bash
   python agent.py doctor
   python agent.py plan --idea "A late-night radio host hears tomorrow's emergency broadcast" --duration 55
   ```

4. The generated plan is saved under `workspace/projects/<project-id>/production-plan.json`. Run history is stored in `workspace/agent-memory.sqlite3`.

If the model is too large for your computer, choose a smaller model already supported by Ollama and pass `--model MODEL_NAME`.

## Commands

- `python agent.py doctor` — checks Python, Ollama, model availability and FFmpeg.
- `python agent.py plan --idea "..." --duration 55` — creates a production plan.
- `python agent.py plan --idea "..." --duration 55 --model qwen2.5:3b` — uses another local model.

## Zero-cost boundary

The agent software and local inference do not require a paid API. Your computer still uses electricity and needs enough RAM / GPU memory. Do not enable cloud GPU billing or add paid API keys. Video generation and browser operation are not included in this first milestone.

## Next milestones

1. Confirm the user's hardware and select a model that actually runs.
2. Add local visual generation through a compatible open model / ComfyUI, if hardware permits.
3. Add a Playwright-based browser operator for Google Flow only after the user explicitly chooses that route and signs in.
4. Add FFmpeg editing, audio, subtitles and automated quality checks.
5. Add a local dashboard and approval gate before any upload.

The existing Pexels renderer and existing GitHub Actions workflow are not modified by this agent foundation.
