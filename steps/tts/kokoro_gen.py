import sys
import os
import requests
import soundfile as sf
import numpy as np

# Try to import kokoro-onnx
try:
    from kokoro_onnx import Kokoro
except ImportError:
    Kokoro = None

# Ensure root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import config

# --- Model & Voice Paths ---
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "models")
MODEL_FILE = os.path.join(MODEL_DIR, "kokoro-v1.0.onnx")
VOICES_FILE = os.path.join(MODEL_DIR, "voices-v1.0.bin")

# --- Primary URLs (GitHub) ---
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

# --- Mirror URLs (Hugging Face) ---
MIRROR_MODEL_URL  = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/model.onnx"
MIRROR_VOICES_URL = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/voices.bin"

# Global cache for the Kokoro instance
_kokoro_instance = None

def _download_file(url, path):
    """Download a file with progress reporting and timeout."""
    try:
        print(f"    → Starting download from {url[:50]}...")
        response = requests.get(url, stream=True, timeout=120, allow_redirects=True)
        response.raise_for_status()
        
        # Get total size if available
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        last_reported_pct = -10 # Report every 10%
        
        with open(path, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024): # 1MB chunks
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        pct = int((downloaded / total_size) * 100)
                        if pct >= last_reported_pct + 10:
                            print(f"      → Progress: {pct}% ({downloaded // (1024*1024)}MB / {total_size // (1024*1024)}MB)")
                            last_reported_pct = pct
                    elif downloaded % (5 * 1024 * 1024) == 0: # Every 5MB if no size info
                        print(f"      → Downloaded: {downloaded // (1024*1024)}MB...")
                        
        print(f"    ✓ Download complete: {os.path.basename(path)}")
        return True
    except Exception as e:
        print(f"    ✗ Download failed for {url}: {e}")
        if os.path.exists(path):
            try: os.remove(path) # Clean up partial
            except: pass
        return False

def _ensure_models():
    """Ensure the ONNX model and voices file are downloaded."""
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    # Swapped primary to Hugging Face because it's typically faster and more reliable
    primary_model = MIRROR_MODEL_URL
    backup_model  = MODEL_URL
    
    primary_voices = MIRROR_VOICES_URL
    backup_voices  = VOICES_URL

    # 1. Handle Model
    # We check for a minimum size (approx 100MB) to ensure it's not a tiny broken file
    if not os.path.exists(MODEL_FILE) or os.path.getsize(MODEL_FILE) < 50 * 1024 * 1024:
        print(f"  → Downloading Kokoro Model (this may take a few minutes)...")
        if not _download_file(primary_model, MODEL_FILE):
            print(f"  → Attempting backup model source...")
            if not _download_file(backup_model, MODEL_FILE):
                print("  ✗ ERROR: Failed to download model files. Check your internet connection.")
                return False
        print(f"    ✓ Model Ready.")
    else:
        # File exists and looks reasonable size
        pass

    # 2. Handle Voices
    if not os.path.exists(VOICES_FILE) or os.path.getsize(VOICES_FILE) < 10 * 1024 * 1024:
        print(f"  → Downloading Kokoro Voices...")
        if not _download_file(primary_voices, VOICES_FILE):
            print(f"  → Attempting backup voices source...")
            if not _download_file(backup_voices, VOICES_FILE):
                print("  ✗ ERROR: Failed to download voices files.")
                return False
        print(f"    ✓ Voices Ready.")
    else:
        # File exists and looks reasonable size
        pass
        
    return True

def generate(text: str, path: str, voice: str = "af_sarah", speed: float = 1.0) -> str:
    """Generate audio using Kokoro-ONNX TTS."""
    global _kokoro_instance
    
    if Kokoro is None:
        print("  ✗ kokoro-onnx library not found! Please run 'pip install kokoro-onnx soundfile onnxruntime'")
        return None
        
    try:
        # 1. Ensure models exist
        if not _ensure_models():
            return None
            
        # 2. Get or initialize the Kokoro instance
        if _kokoro_instance is None:
            print(f"  → Initializing Kokoro-ONNX engine...")
            _kokoro_instance = Kokoro(MODEL_FILE, VOICES_FILE)
            
        # 3. Generate audio samples
        # kokoro-onnx returns samples and sample_rate
        # Note: the voice logic in kokoro-onnx might need 'voices-v1.0.bin' specifically
        lang = config.KOKORO_LANGS.get(voice[:1], "en-us")
        samples, sample_rate = _kokoro_instance.create(text, voice=voice, speed=speed, lang=lang)
        
        if samples is None or len(samples) == 0:
            return None
            
        # 4. Save to file using soundfile
        sf.write(path, samples, sample_rate)
        
        return path
        
    except Exception as e:
        print(f"  ✗ Kokoro-ONNX TTS failed: {e}")
        import traceback; traceback.print_exc()
        return None
