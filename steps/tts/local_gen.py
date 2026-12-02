"""
steps/tts/local_gen.py
Handled local (system) TTS generation as legacy fallback.
"""
import sys
import os
import subprocess
import platform
import pyttsx3

# Ensure root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config

def generate_macos_native(text: str, path: str, rate: int = 165):
    """Fallback for macOS using the native 'say' command."""
    try:
        aiff_path = path.replace(".wav", ".aiff")
        cmd = ["say", "-r", str(rate), "-o", aiff_path, text]
        subprocess.run(cmd, check=True)
        if os.path.exists(aiff_path):
            return aiff_path
        return None
    except Exception as e:
        print(f"  ✗ macOS 'say' failed: {e}")
        return None

def generate_pyttsx3(text: str, path: str, rate: int = 165):
    """Cross-platform fallback using pyttsx3."""
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", rate)
        engine.save_to_file(text, path)
        engine.runAndWait()
        return path
    except Exception as e:
        print(f"  ✗ pyttsx3 failed: {e}")
        return None
