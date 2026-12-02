"""
main.py — HC-Narrator — pipeline with smart reuse (topic → script → images → voice → video)
"""

import os
import json
import shutil
import datetime
import time

import config
from steps.content import generate_content
from steps.images_engine import generate_images
from steps.tts import generate_audio
from steps.video import build_video

def _voice_with_fit(sections, run_dir, target_duration, voice_style, tts_method, kokoro_voice, tts_speed, logger):
    """Generate the voiceover; if it overshoots the target length, re-read it faster (Kokoro only)."""
    sections = generate_audio(sections, run_dir, voice_style=voice_style,
                              method=tts_method, kokoro_voice=kokoro_voice, speed=tts_speed)
    method = tts_method or config.TTS_METHOD
    if not (config.FIT_TO_DURATION and method == "kokoro" and target_duration):
        return sections
    spoken = sum(float(s.get("audio_duration") or 0) for s in sections)
    pad = config.SILENCE_PADDING * len(sections)
    if spoken == 0 or spoken + pad <= target_duration * 1.08:
        return sections
    profile = config.VOICE_PROFILES.get(voice_style, config.VOICE_PROFILES["Standard Narrative"])
    base = tts_speed if tts_speed is not None else profile.get("speed", 1.0)
    new_speed = round(min(config.MAX_FIT_SPEED, base * spoken / max(1.0, target_duration - pad)), 2)
    if new_speed <= base + 0.02:
        return sections
    logger.log(f"⏱️ Voiceover is {spoken + pad:.0f}s (target {target_duration:.0f}s) — re-reading at speed {new_speed}...")
    for s in sections:
        if s.get("audio_path") and os.path.exists(s["audio_path"]):
            os.remove(s["audio_path"])
    return generate_audio(sections, run_dir, voice_style=voice_style,
                          method=tts_method, kokoro_voice=kokoro_voice, speed=new_speed)


def _script_language(tts_method, kokoro_voice) -> str:
    """A Hindi Kokoro voice gets a Hindi script, a Spanish voice a Spanish one, and so on."""
    if (tts_method or config.TTS_METHOD) != "kokoro":
        return "English"
    voice = kokoro_voice or config.KOKORO_DEFAULT_VOICE
    return config.SCRIPT_LANGUAGES.get(voice[:1], "English")


class JobLog:
    def __init__(self, callback=None):
        self.logs = []
        self.callback = callback
    
    def log(self, msg, progress_val=None):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        entry = f"[{ts}] {msg}"
        self.logs.append(entry)
        if self.callback and progress_val is not None:
            self.callback(progress_val, msg)
        print(entry)
        
    def get_full_log(self):
        return "\n".join(self.logs)

def slugify(text: str, max_len: int = 40) -> str:
    import re
    s = re.sub(r"[^\w\s-]", "", text.lower())
    s = re.sub(r"[\s_-]+", "_", s).strip("_")
    return s[:max_len]

def make_run_dir(topic: str, is_reuse: bool = False) -> str:
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    existing_folders = [f for f in os.listdir(config.OUTPUT_DIR) if os.path.isdir(os.path.join(config.OUTPUT_DIR, f))]
    indices = [int(f.split("_")[0]) for f in existing_folders if f.split("_")[0].isdigit()]
    next_index = max(indices, default=0) + 1
    timestamp = datetime.datetime.now().strftime("%H%M%S")
    prefix = "REUSE" if is_reuse else f"{next_index:03d}"
    folder_name = f"{prefix}_{timestamp}_{slugify(topic)}"
    run_dir = os.path.join(config.OUTPUT_DIR, folder_name)
    os.makedirs(run_dir, exist_ok=True)
    return run_dir

def save_metadata(sections: list[dict], run_dir: str, topic: str):
    meta = {"topic": topic, "sections": sections}
    path = os.path.join(run_dir, "metadata.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


def _load_source_project(reuse_dir: str):
    """Load metadata from an existing project folder."""
    source_dir = os.path.join(config.OUTPUT_DIR, reuse_dir)
    meta_path = os.path.join(source_dir, "metadata.json")
    if not os.path.exists(meta_path):
        raise FileNotFoundError(f"No metadata.json found in {source_dir}")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    return source_dir, meta


def _copy_images(source_dir: str, run_dir: str, sections: list[dict]) -> list[dict]:
    """Copy images from source project to new run directory and update paths."""
    src_images = os.path.join(source_dir, config.IMAGES_SUBDIR)
    dst_images = os.path.join(run_dir, config.IMAGES_SUBDIR)
    if os.path.exists(src_images):
        shutil.copytree(src_images, dst_images, dirs_exist_ok=True)
        for s in sections:
            if s.get("image_path"):
                s["image_path"] = os.path.join(dst_images, os.path.basename(s["image_path"]))
    return sections


def _copy_audio(source_dir: str, run_dir: str, sections: list[dict]) -> list[dict]:
    """Copy audio from source project to new run directory and update paths."""
    src_audio = os.path.join(source_dir, config.AUDIO_SUBDIR)
    dst_audio = os.path.join(run_dir, config.AUDIO_SUBDIR)
    if os.path.exists(src_audio):
        shutil.copytree(src_audio, dst_audio, dirs_exist_ok=True)
        for s in sections:
            if s.get("audio_path"):
                s["audio_path"] = os.path.join(dst_audio, os.path.basename(s["audio_path"]))
    return sections


def _copy_segments(source_dir: str, run_dir: str):
    """Copy rendered video segments to avoid redundant rendering."""
    src_segments = os.path.join(source_dir, config.SEGMENTS_SUBDIR)
    dst_segments = os.path.join(run_dir, config.SEGMENTS_SUBDIR)
    if os.path.exists(src_segments):
        print(f"  🎬 Re-using existing video segments from {src_segments}")
        shutil.copytree(src_segments, dst_segments, dirs_exist_ok=True)


def run(topic: str, target_duration: float = 60, resolution: str = "1080p", quality: str = "Balanced", 
        image_model: str = config.IMAGE_MODEL, format: str = "YouTube Video (16:9)", mode: str = "Video", 
        voice_style: str = "Standard Narrative", tts_method: str = None, kokoro_voice: str = None, 
        tts_speed: float = None, reuse_dir: str = None, progress_callback=None,
        script_provider: str = None):
    
    logger = JobLog(callback=progress_callback)
    
    # 1. Setup config mapping
    res_cfg = config.RESOLUTION_SCALES.get(resolution, {"long_side": 1920, "bitrate": "6000k"})
    fmt = config.FORMAT_MAPPING.get(format, config.FORMAT_MAPPING.get("YouTube Video (16:9)"))
    img_q = config.QUALITY_MAPPING.get(quality, config.QUALITY_MAPPING.get("Balanced"))
    
    long_side = res_cfg["long_side"]
    if fmt["aspect_ratio"] == "16:9":
        w, h = long_side, int(long_side * (9/16))
    elif fmt["aspect_ratio"] == "9:16":
        w, h = int(long_side * (9/16)), long_side
    else:
        w, h = long_side, long_side

    is_reuse = reuse_dir and reuse_dir != "✨ New Project"

    # ═══════════════════════════════════════
    # REUSE PATH — Smart cascading logic
    # ═══════════════════════════════════════
    if is_reuse:
        source_dir, meta = _load_source_project(reuse_dir)
        sections = meta["sections"]
        topic = meta.get("topic", topic)
        run_dir = make_run_dir(topic, is_reuse=True)

        logger.log(f"♻️ Re-using project: {reuse_dir}")
        logger.log(f"🎯 Mode: {mode} — Selection determines starting point of regeneration.")

        # ─── STEP 1: SCRIPT ───
        if mode == "Transcript":
            logger.log("📝 Generating FRESH script from topic...", 0.1)
            sections = generate_content(topic, target_duration, voice_style=voice_style, provider=script_provider,
                                 language=_script_language(tts_method, kokoro_voice))
        else:
            logger.log("📝 Re-using existing script from metadata.", 0.1)
        
        if mode == "Transcript":
            save_metadata(sections, run_dir, topic)

        # ─── STEP 2: IMAGES ───
        if mode == "Images" or mode == "Transcript":
            logger.log(f"🖼️ Generating FRESH visuals ({image_model})...", 0.25)
            # Pass the pure aspect_ratio instead of explicitly pulling hardcoded sizes from config
            aspect_ratio = fmt.get("aspect_ratio", "16:9")
            sections = generate_images(sections, run_dir, model=image_model, aspect_ratio=aspect_ratio, quality=img_q["quality"])
        else:
            logger.log("🖼️ Re-using existing visuals...", 0.25)
            sections = _copy_images(source_dir, run_dir, sections)

        # ─── STEP 3: AUDIO ───
        if mode == "Audio" or mode == "Images" or mode == "Transcript":
            logger.log("🔊 Generating FRESH voiceover...", 0.45)
            sections = _voice_with_fit(sections, run_dir, target_duration, voice_style,
                                       tts_method, kokoro_voice, tts_speed, logger)
        else:
            logger.log("🔊 Re-using existing audio...", 0.45)
            sections = _copy_audio(source_dir, run_dir, sections)

        # ─── STEP 3.5: SEGMENTS ───
        if mode == "Video":
            _copy_segments(source_dir, run_dir)

        save_metadata(sections, run_dir, topic)

        # ─── STEP 4: VIDEO (ASSEMBLY) ───
        if mode == "Transcript":
            return None, sections, run_dir, logger.get_full_log()
        if mode == "Images":
            return None, sections, run_dir, logger.get_full_log()
        if mode == "Audio":
            return None, sections, run_dir, logger.get_full_log()

        # If we got here, they selected "Video"
        logger.log(f"🎬 Assembling {w}x{h} MP4 from assets...", 0.70)
        output_video = os.path.join(run_dir, f"{slugify(topic)}.mp4")
        build_video(sections, run_dir, output_video, width=w, height=h, bitrate=res_cfg["bitrate"])
        logger.log(f"✅ Production finished: {output_video}", 1.0)
        return output_video, sections, run_dir, logger.get_full_log()

    # ═══════════════════════════════════════
    # NEW PROJECT PATH — Fresh generation
    # ═══════════════════════════════════════
    run_dir = make_run_dir(topic)
    
    # Step 1: Script
    logger.log(f"📝 Crafting {voice_style} script...", 0.1)
    sections = generate_content(topic, target_duration, voice_style=voice_style, provider=script_provider,
                                 language=_script_language(tts_method, kokoro_voice))
    
    if mode == "Transcript":
        save_metadata(sections, run_dir, topic)
        logger.log(f"✅ Transcript complete.", 1.0)
        return None, sections, run_dir, logger.get_full_log()

    # Step 2: Images
    logger.log(f"🖼️ Generating visuals ({image_model})...", 0.20)
    aspect_ratio = fmt.get("aspect_ratio", "16:9")
    sections = generate_images(sections, run_dir, model=image_model, aspect_ratio=aspect_ratio, quality=img_q["quality"])
    
    if mode == "Images":
        save_metadata(sections, run_dir, topic)
        logger.log(f"✅ Images complete.", 1.0)
        return None, sections, run_dir, logger.get_full_log()

    # Step 3: Audio
    logger.log(f"🔊 Producing {voice_style} voiceover...", 0.50)
    sections = _voice_with_fit(sections, run_dir, target_duration, voice_style,
                               tts_method, kokoro_voice, tts_speed, logger)
    save_metadata(sections, run_dir, topic)

    if mode == "Audio":
        logger.log(f"✅ Audio complete.", 1.0)
        return None, sections, run_dir, logger.get_full_log()

    # Step 4: Video
    logger.log(f"🎬 Assembling {w}x{h} MP4...", 0.70)
    output_video = os.path.join(run_dir, f"{slugify(topic)}.mp4")
    build_video(sections, run_dir, output_video, width=w, height=h, bitrate=res_cfg["bitrate"])
    logger.log(f"✅ Production Finished: {output_video}", 1.0)
    
    return output_video, sections, run_dir, logger.get_full_log()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="HC-Narrator — turn a topic into a narrated video (free).")
    ap.add_argument("topic", help='e.g. "The history of the pyramids"')
    ap.add_argument("--seconds", type=float, default=60, help="target length (default 60)")
    ap.add_argument("--format", default="YouTube Video (16:9)", choices=list(config.FORMAT_MAPPING.keys()))
    ap.add_argument("--resolution", default="1080p", choices=list(config.RESOLUTION_SCALES.keys()))
    ap.add_argument("--voice", default=config.KOKORO_DEFAULT_VOICE, help="Kokoro voice, e.g. am_michael")
    ap.add_argument("--images", default=config.IMAGE_MODEL, choices=config.IMAGE_MODELS)
    ap.add_argument("--script", default="auto", choices=["auto", "ollama", "pollinations", "openai"])
    a = ap.parse_args()
    video, *_ = run(a.topic, target_duration=a.seconds, resolution=a.resolution, format=a.format,
                    image_model=a.images, kokoro_voice=a.voice, tts_method="kokoro", script_provider=a.script)
    print(f"\n🎉 Done: {video}")
