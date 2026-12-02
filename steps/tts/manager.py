"""
steps/tts/manager.py
Orchestrates audio generation across multiple methods.
"""
import os
import sys
import time
import platform
import subprocess

# Ensure root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config

from . import openai_gen
from . import kokoro_gen
from . import local_gen

def _get_audio_duration(path: str) -> float:
    """Uses ffprobe to get duration. Returns 0.0 if failed."""
    if not path or not os.path.exists(path):
        return 0.0
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        val = result.stdout.strip()
        if val == "N/A" or not val:
            return 0.0
        return float(val)
    except Exception:
        return 0.0

def generate_audio_batch(sections: list[dict], run_dir: str, voice_style: str = "Standard Narrative", 
                       method: str = None, kokoro_voice: str = None, speed: float = None) -> list[dict]:
    """Generate audio files with fallback for macOS and adaptive pacing."""
    
    method = method or config.TTS_METHOD
    audio_dir = os.path.join(run_dir, config.AUDIO_SUBDIR)
    os.makedirs(audio_dir, exist_ok=True)

    # 1. Fetch Profile Rate
    profile = config.VOICE_PROFILES.get(voice_style, config.VOICE_PROFILES["Standard Narrative"])
    tts_rate = profile["tts_rate"]
    openai_voice = profile.get("openai_voice", "alloy")
    # Speed mapping: if speed is not passed, use profile's speed, else config default
    final_speed = speed if speed is not None else profile.get("speed", config.KOKORO_DEFAULT_SPEED)
    final_kokoro_voice = kokoro_voice or config.KOKORO_DEFAULT_VOICE

    print(f"\n[Step 4] Producing audio with style: {voice_style}...")
    print(f"  → Engine: {method}, Voice: {final_kokoro_voice if method == 'kokoro' else openai_voice}, Speed: {final_speed}")

    is_macos = platform.system() == "Darwin"
    updated = []

    for section in sections:
        n = int(section.get("section_number", 0))
        audio_path = os.path.join(audio_dir, f"audio_{n:02d}.wav")

        print(f"  → [audio {n}] Generating...")
        
        final_path = None
        
        # 1. Kokoro TTS (Free/Local High Quality)
        if method == "kokoro":
            final_path = kokoro_gen.generate(section["narration"], audio_path, voice=final_kokoro_voice, speed=final_speed)
            if final_path:
                print(f"    ✓ Kokoro Local High Quality.")

        # 2. OpenAI TTS (Paid/Cloud)
        if not final_path and method == "openai":
            final_path = openai_gen.generate(section["narration"], audio_path, voice=openai_voice)
            if final_path:
                print(f"    ✓ OpenAI Cloud TTS.")

        # 3. macOS 'say' (System Fallback)
        if not final_path and is_macos:
            final_path = local_gen.generate_macos_native(section["narration"], audio_path, rate=tts_rate)
            if final_path:
                print(f"    ✓ macOS 'say' fallback.")
        
        # 4. pyttsx3 (Generic System Fallback)
        if not final_path:
            final_path = local_gen.generate_pyttsx3(section["narration"], audio_path, rate=tts_rate)
            if final_path:
                print(f"    ✓ pyttsx3 fallback.")

        # Final verification
        time.sleep(0.3)
        duration = 0.0
        if final_path and os.path.exists(final_path):
            duration = _get_audio_duration(final_path)
        
        if duration == 0:
            print(f"    ⚠️ Warning: [audio {n}] result is 0s or file missing.")
        else:
            print(f"    ✓ [audio {n}] {duration:.1f}s.")

        updated.append({
            **section,
            "audio_path": final_path or audio_path,
            "audio_duration": duration,
        })

    return updated

def generate_preview(text: str, method: str, voice: str, speed: float = 1.0) -> str:
    """Generate a single preview audio file for the UI."""
    import tempfile
    
    # Create a unique filename in the system's temp directory
    temp_dir = tempfile.gettempdir()
    preview_path = os.path.join(temp_dir, f"preview_{voice}_{int(time.time())}.wav")
    
    # We only support Kokoro for now as per previous requests for free generation
    # but we can easily extend this if they re-enable OpenAI
    if method == "kokoro":
        return kokoro_gen.generate(text, preview_path, voice=voice, speed=speed)
    elif method == "openai":
        return openai_gen.generate(text, preview_path, voice=voice)
    elif method == "local":
        return local_gen.generate_macos_native(text, preview_path)
        
    return None
