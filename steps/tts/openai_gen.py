"""
steps/tts/openai_gen.py
Handled OpenAI TTS generation.
"""
import sys
import os
# Ensure root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config

def generate(text: str, path: str, voice: str) -> str:
    """Handled OpenAI TTS generation."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        response = client.audio.speech.create(
            model=config.TTS_MODEL,
            voice=voice,
            input=text
        )
        response.stream_to_file(path)
        return path
    except Exception as e:
        print(f"  ✗ OpenAI TTS failed: {e}")
        return None
