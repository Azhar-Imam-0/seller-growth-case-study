# Start here — Melo Drift local agent

## Windows

1. Install Python 3.10+ from https://www.python.org/downloads/ and enable "Add Python to PATH".
2. Install Ollama from https://ollama.com/download/windows.
3. Open PowerShell and download a model that fits your computer:

   ```powershell
   ollama pull qwen2.5:7b
   ```

4. Open PowerShell in this folder and run:

   ```powershell
   python agent.py doctor
   python agent.py plan --idea "A night-shift radio host receives a warning from tomorrow" --duration 55
   ```

If 7B is too large for your RAM/GPU, try a smaller model such as `qwen2.5:3b` and pass `--model qwen2.5:3b`.

## macOS / Linux

Install Python and Ollama, pull a suitable model, then run the same commands with `python3`.

## Privacy and cost

Inference runs on your computer through Ollama. The script does not call a paid model API, does not upload your prompts, and does not enable cloud billing. Ollama must be running locally.

## What is not included yet

This milestone creates and validates production plans only. It does not generate footage, operate Google Flow, publish to YouTube, or claim a finished video exists. Those stages will be added after checking the actual computer hardware and selecting a compatible local video model or the user's existing Flow-credit route.
