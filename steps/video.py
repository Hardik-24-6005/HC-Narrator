"""
steps/video.py
Programmatic video assembly using FFmpeg.
"""

import os
import math
import subprocess
import sys
import os
# Ensure the root directory is in the path for config imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def _run(cmd: list[str], label: str):
    """Run an FFmpeg command and raise on failure."""
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        err = result.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"FFmpeg failed [{label}]:\n{err}")

def _get_pan_direction(section_number: int) -> tuple[str, str]:
    """Alternates pan direction per section."""
    directions = [
        ("iw/2-(iw/zoom/2)+drift*(on/total_frames)", "ih/2-(ih/zoom/2)"),
        ("iw/2-(iw/zoom/2)+drift*(1-on/total_frames)", "ih/2-(ih/zoom/2)"),
        ("iw/2-(iw/zoom/2)+drift*(on/total_frames)", "ih/2-(ih/zoom/2)+drift*(on/total_frames)"),
        ("iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    ]
    return directions[(section_number - 1) % len(directions)]

def build_segment(section: dict, run_dir: str, width: int, height: int, bitrate: str) -> str:
    """Build a single video segment with smooth zooming and audio padding."""
    segments_dir = os.path.join(run_dir, config.SEGMENTS_SUBDIR)
    os.makedirs(segments_dir, exist_ok=True)

    n = section["section_number"]
    fps = config.VIDEO_FPS
    padding = config.SILENCE_PADDING
    
    # Original duration + padding for natural pauses
    audio_dur = float(section["audio_duration"])
    effective_dur = audio_dur + padding
    total_frames = math.ceil(effective_dur * fps)

    image_path = section.get("image_path")
    audio_path = section.get("audio_path")
    segment_path = os.path.join(segments_dir, f"segment_{n:02d}.mp4")

    if os.path.exists(segment_path):
        return segment_path

    # FALLBACK LOGIC: If image is missing, we use a black solid color
    use_fallback = not image_path or not os.path.exists(image_path)
    if use_fallback:
        print(f"  ⚠️  [segment {n}] Image missing or failed. Using black background fallback.")
        v_input = ["-f", "lavfi", "-i", f"color=color=black:size={width}x{height}:rate={fps}"]
    else:
        v_input = ["-loop", "1", "-i", image_path]

    print(f"  → [segment {n}] Rendering {effective_dur:.2f}s (with {padding}s pause)...")

    # High-quality Ken Burns zoompan
    # We upscale internally to 4x the width to make the zoom interpolation silky smooth
    internal_w, internal_h = width * 4, height * 4
    zoom_start, zoom_end = config.ZOOM_START, config.ZOOM_END
    
    # Smooth zoom expression using the new total frame count
    zoom_expr = f"zoom='{zoom_start}+({zoom_end}-{zoom_start})*on/{total_frames}'"
    drift = int(width * 0.05) # Increased drift for more dynamic feel
    x_tmpl, y_tmpl = _get_pan_direction(n)
    
    x_expr = x_tmpl.replace("drift", str(drift)).replace("total_frames", str(total_frames))
    y_expr = y_tmpl.replace("drift", str(drift)).replace("total_frames", str(total_frames))

    # Complex filter:
    # 1. Scale image to oversized internal buffer (4x final)
    # 2. zoompan on that high-res buffer to prevent stepping/aliasing
    # 3. Add silence to audio with apad and stop at specific duration
    # 4. Final scale to target resolution with higher-quality lanczos
    if use_fallback:
        # For fallback (video stream), we don't need zoompan on a solid color
        vf = f"scale={width}:{height},format=yuv420p"
    else:
        vf = (
            f"scale={internal_w}:{internal_h}:force_original_aspect_ratio=increase,crop={internal_w}:{internal_h},"
            f"zoompan={zoom_expr}:x='{x_expr}':y='{y_expr}':d={total_frames}:s={width}x{height}:fps={fps},"
            f"scale={width}:{height}:flags=lanczos,format=yuv420p"
        )

    cmd = [
        "ffmpeg", "-y"] + v_input + [
        "-i", audio_path,
        "-filter_complex",
        f"[0:v]{vf}[vout];[1:a]apad=pad_dur={padding}[aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{effective_dur:.3f}",
        "-c:v", "libx264", "-preset", "slow", # Slower preset for better compression/quality
        "-crf", "18", # High visual quality
        "-b:v", bitrate, "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", segment_path
    ]

    _run(cmd, f"segment {n}")
    return segment_path

def concatenate_with_transitions(segment_paths: list[str], output_path: str, width: int, height: int, bitrate: str) -> str:
    """Concatenate segments with crossfades."""
    if len(segment_paths) == 1:
        import shutil
        shutil.copy(segment_paths[0], output_path)
        return output_path

    durations = []
    for path in segment_paths:
        res = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
        durations.append(float(res.stdout.strip()))

    inputs = []
    for p in segment_paths: inputs += ["-i", p]

    td = config.TRANSITION_DURATION
    vfilter_parts, afilter_parts = [], []
    current_v, current_a = "[0:v]", "[0:a]"

    for i in range(1, len(segment_paths)):
        offset = sum(durations[:i]) - td * i
        next_v, next_a = f"[{i}:v]", f"[{i}:a]"
        out_v = f"[v{i}]" if i < len(segment_paths) - 1 else "[vout]"
        out_a = f"[a{i}]" if i < len(segment_paths) - 1 else "[aout]"
        vfilter_parts.append(f"{current_v}{next_v}xfade=transition=fade:duration={td}:offset={offset:.3f}{out_v}")
        afilter_parts.append(f"{current_a}{next_a}acrossfade=d={td}{out_a}")
        current_v, current_a = out_v, out_a

    full_filter = f"{';'.join(vfilter_parts)};{';'.join(afilter_parts)}"
    cmd = ["ffmpeg", "-y"] + inputs + ["-filter_complex", full_filter, "-map", "[vout]", "-map", "[aout]", 
          "-c:v", "libx264", "-preset", "medium", "-b:v", bitrate, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output_path]

    _run(cmd, "concat")
    return output_path

def build_video(sections: list[dict], run_dir: str, output_path: str, width: int = 1280, height: int = 720, bitrate: str = "3000k") -> str:
    """Entry point for building the final video."""
    print(f"\n[Step 5] Building video segments ({width}x{height})...")
    segment_paths = [build_segment(s, run_dir, width, height, bitrate) for s in sections]
    print(f"\n[Step 6] Final assembly...")
    return concatenate_with_transitions(segment_paths, output_path, width, height, bitrate)

if __name__ == "__main__":
    # Test video assembly independently
    # Mock some data (requires existing files to actually run)
    test_sections = [
        {"section_number": 1, "image_path": "test_output/images/image_01.png", "audio_path": "test_output/audio/audio_01.wav", "audio_duration": 4.5},
        {"section_number": 2, "image_path": "test_output/images/image_02.png", "audio_path": "test_output/audio/audio_02.wav", "audio_duration": 3.8}
    ]
    test_run_dir = "test_output"
    test_output_video = os.path.join(test_run_dir, "test_video.mp4")
    
    print(f"Testing Video Building for: {test_output_video}...")
    try:
        build_video(test_sections, test_run_dir, test_output_video)
        print(f"✓ Video created: {test_output_video}")
    except Exception as e:
        print(f"✗ Error: {e}")
