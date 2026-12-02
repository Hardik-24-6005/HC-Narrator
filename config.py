"""
config.py — Central configuration for HC-Narrator.

Everything works 100% FREE out of the box:
  • Script  → Ollama (local LLM)  ·  falls back to Pollinations (free cloud, no key)
  • Images  → Pollinations (free, no key)  ·  falls back to Openverse photos  ·  then a styled title card
  • Voice   → Kokoro (local, 54 voices)
  • Video   → FFmpeg (local)
OpenAI (GPT / DALL-E / TTS) is OPTIONAL — only used if you pick it and add a key in .env.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────
# API Keys
# ─────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")          # optional
POLLINATIONS_API_KEY = os.getenv("POLLINATIONS_API_KEY", "")  # optional — removes the free rate limit

# ─────────────────────────────────────────
# Script writer (LLM)
# options: "auto" (Ollama if running, else Pollinations), "ollama", "pollinations", "openai"
# ─────────────────────────────────────────
SCRIPT_PROVIDER = os.getenv("SCRIPT_PROVIDER", "auto")
SCRIPT_PROVIDERS = {
    "Free · Auto (Ollama → Pollinations)": "auto",
    "Free · Ollama (offline, on your PC)": "ollama",
    "Free · Pollinations (cloud, no key)": "pollinations",
    "Paid · OpenAI GPT-4o (needs key)": "openai",
}
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
POLLINATIONS_TEXT_URL = "https://text.pollinations.ai/openai"
POLLINATIONS_TEXT_MODEL = os.getenv("POLLINATIONS_TEXT_MODEL", "openai")
WEB_RESEARCH = os.getenv("WEB_RESEARCH", "1") != "0"   # DuckDuckGo snippets for fresh facts

# ─────────────────────────────────────────
# Models & Concurrency
# ─────────────────────────────────────────
CONTENT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
IMAGE_CONCURRENT = 3

# ─────────────────────────────────────────
# Voice & Pacing Profiles (Words Per Minute)
# ─────────────────────────────────────────
# wpm = words the script writer aims for per minute (measured with Kokoro: ~120 wpm at speed 1.0)
VOICE_PROFILES = {
    "Slow & Dramatic": {"wpm": 100, "tts_rate": 140, "openai_voice": "onyx", "speed": 0.85},
    "Standard Narrative": {"wpm": 120, "tts_rate": 170, "openai_voice": "alloy", "speed": 1.0},
    "Fast & Energetic": {"wpm": 150, "tts_rate": 200, "openai_voice": "shimmer", "speed": 1.25}
}
# If the voiceover runs longer than the target, Kokoro re-reads it faster (up to this speed)
FIT_TO_DURATION = True
MAX_FIT_SPEED = 1.3

# ─────────────────────────────────────────
# TTS Method Selection
# options: "kokoro" (Free/Local), "openai" (Paid/Cloud), "local" (System Legacy: say/pyttsx3)
# ─────────────────────────────────────────
TTS_METHOD = "kokoro" 
TTS_MODEL  = "tts-1"

# ─────────────────────────────────────────
# Kokoro TTS (Free Local High-Quality Model)
# ─────────────────────────────────────────
KOKORO_VOICES = [
    # American English (20)
    "af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", "af_kore", "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky",
    "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa",
    # British English (8)
    "bf_alice", "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable", "bm_george", "bm_lewis",
    # Hindi (4)
    "hf_alpha", "hf_beta", "hm_omega", "hm_psi",
    # Spanish (3)
    "ef_dora", "em_alex", "em_santa",
    # French (1)
    "ff_siwis",
    # Italian (2)
    "if_sara", "im_nicola",
    # Brazilian Portuguese (3)
    "pf_dora", "pm_alex", "pm_santa",
    # Japanese (5)
    "jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo",
    # Mandarin (8)
    "zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang",
]
# Language Kokoro should read the text in, by voice prefix (a=American, b=British, h=Hindi, ...)
KOKORO_LANGS = {"a": "en-us", "b": "en-gb", "h": "hi", "e": "es", "f": "fr-fr", "i": "it", "p": "pt-br", "j": "ja", "z": "cmn"}
# Language the script is written in when you pick a voice of that language
SCRIPT_LANGUAGES = {"a": "English", "b": "English", "h": "Hindi", "e": "Spanish", "f": "French",
                    "i": "Italian", "p": "Brazilian Portuguese", "j": "Japanese", "z": "Mandarin Chinese"}
KOKORO_DEFAULT_VOICE = "af_sarah"
KOKORO_DEFAULT_SPEED = 1.0

# ─────────────────────────────────────────
# Quality Mapping
# ─────────────────────────────────────────
QUALITY_MAPPING = {
    "Low Cost": {"model": "dall-e-2", "quality": "standard"},
    "Balanced": {"model": "dall-e-3", "quality": "standard"},
    "Ultra HD": {"model": "dall-e-3", "quality": "hd"}
}

# ─────────────────────────────────────────
# Video Format Mapping
# ─────────────────────────────────────────
FORMAT_MAPPING = {
    "YouTube Video (16:9)": {"aspect_ratio": "16:9", "dalle_size": "1792x1024", "dalle_2_size": "1024x1024"},
    "YouTube Shorts / TikTok (9:16)": {"aspect_ratio": "9:16", "dalle_size": "1024x1792", "dalle_2_size": "1024x1024"},
    "Instagram Square (1:1)": {"aspect_ratio": "1:1", "dalle_size": "1024x1024", "dalle_2_size": "1024x1024"}
}

# ─────────────────────────────────────────
# Resolution Scale
# ─────────────────────────────────────────
RESOLUTION_SCALES = {
    "720s": {"long_side": 1280, "bitrate": "2500k"},
    "1080p": {"long_side": 1920, "bitrate": "6000k"},
    "4K": {"long_side": 3840, "bitrate": "15000k"}
}

# ─────────────────────────────────────────
# Visual Styling
# ─────────────────────────────────────────
IMAGE_STYLE_PREFIX = "Cinematic, photorealistic, precise composition, professional lighting, ultra-detailed. "
IMAGE_STYLE = "vivid"

# ─────────────────────────────────────────
# Image Generation Settings
# ─────────────────────────────────────────

FREE_IMAGE_MODEL = "free (pollinations → photos)"
IMAGE_MODELS = [
    FREE_IMAGE_MODEL,
    "free (photos only)",
    "dall-e-3",
    "dall-e-2",
    "gpt-image-1.5",
    "gpt-image-1",
    "gpt-image-1-mini"
]

# Provide fallback defaults in case UI doesn't pass something
IMAGE_MODEL = FREE_IMAGE_MODEL
POLLINATIONS_IMAGE_URL = "https://image.pollinations.ai/prompt/"
POLLINATIONS_FREE_WAIT = 46   # free tier: ~1 image / 45 s per IP (no wait with a key)
IMAGE_QUALITY = "standard" 
IMAGE_SIZE = "1024x1024"

# ─────────────────────────────────────────
# Animation & Transition
# ─────────────────────────────────────────
ZOOM_START = 1.0
ZOOM_END   = 1.15  # Increased for more noticeable motion
TRANSITION_DURATION = 0.5
SILENCE_PADDING = 0.6  # Added gap between segments for realistic pacing
VIDEO_FPS = 30         # Higher FPS for smoother zooming

# ─────────────────────────────────────────
# Output paths
# ─────────────────────────────────────────
OUTPUT_DIR      = "output"
IMAGES_SUBDIR   = "images"
AUDIO_SUBDIR    = "audio"
SEGMENTS_SUBDIR = "segments"

