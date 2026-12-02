"""
test_kokoro.py — Standalone script for testing the Kokoro TTS engine.
Usage: python tools/test_voice.py
"""
import os
import sys

# Ensure the root directory and the steps directory are in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from steps.tts import kokoro_gen

def test_generation():
    # 1. Configuration
    content        = "Kokoro is an open-weight TTS model with 82 million parameters. It's high quality, fast, and completely free."
    voice          = "af_sarah"  # American Female
    speed          = 1.0
    output_filename = "kokoro_test_output.wav"

    print(f"--- [Kokoro Test Script] ---")
    print(f"Content: '{content}'")
    print(f"Voice  : {voice}")
    print(f"Speed  : {speed}")
    print(f"Output : {output_filename}")
    print("----------------------------")

    # 2. Execute Generation
    try:
        # We call the generator directly
        print("  → Initializing Kokoro...")
        result = kokoro_gen.generate(
            text=content,
            path=output_filename,
            voice=voice,
            speed=speed
        )
        
        if result and os.path.exists(result):
            print(f"\n✅ Success! Audio file saved to: {os.path.abspath(result)}")
            print(f"You can now play this file with your system's media player.")
        else:
            print("\n❌ Failed: No audio file was produced. See logs above.")
            
    except Exception as e:
        print(f"\n❌ Error during execution: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Ensure dependencies are installed message
    try:
        import kokoro_onnx
        import soundfile
        import onnxruntime
    except ImportError:
        print("⚠️ Dependencies missing!")
        print("Please run: pip install kokoro-onnx soundfile onnxruntime")
        sys.exit(1)

    test_generation()
