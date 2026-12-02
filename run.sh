#!/usr/bin/env bash
# HC-Narrator — one-command setup & launch (macOS / Linux)
set -e
cd "$(dirname "$0")"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "❌ FFmpeg is missing. Install it first:"
  echo "   macOS:  brew install ffmpeg      Ubuntu/Debian:  sudo apt install ffmpeg"
  exit 1
fi

if [ ! -d .venv ]; then
  PY=""
  for c in python3.12 python3.11 python3.13 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
  done
  [ -z "$PY" ] && { echo "❌ Python 3.10+ is required: https://www.python.org/downloads/"; exit 1; }
  echo "📦 Creating virtual environment with $PY ..."
  "$PY" -m venv .venv
  .venv/bin/python -m pip install --upgrade pip -q
  echo "📦 Installing dependencies (first run only, ~2 min) ..."
  .venv/bin/python -m pip install -r requirements.txt -q
fi

if command -v ollama >/dev/null 2>&1; then
  echo "🧠 Ollama found — scripts are written fully offline."
else
  echo "ℹ️  Ollama not found — scripts will use the free Pollinations cloud (no key needed)."
  echo "   For offline scripts install Ollama (https://ollama.com) and run: ollama pull llama3.2:3b"
fi

echo "🎙️  Starting HC-Narrator at http://127.0.0.1:${HC_PORT:-7860}"
exec .venv/bin/python app.py
