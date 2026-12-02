"""
app.py — HC-Narrator — free AI video narrator dashboard (Gradio)
"""
import os
import json
import glob
import gradio as gr
from main import run
from steps.tts import generate_preview
import config

# ─────────────────────────────────────────
# Helper Functions
# ─────────────────────────────────────────

def get_existing_runs():
    """Get list of existing project folders."""
    if not os.path.exists(config.OUTPUT_DIR):
        return ["✨ New Project"]
    runs = [d for d in os.listdir(config.OUTPUT_DIR) 
            if os.path.isdir(os.path.join(config.OUTPUT_DIR, d)) and not d.startswith(".")]
    runs.sort(reverse=True)
    return ["✨ New Project"] + runs

def load_project_metadata(folder_name):
    """Load metadata.json from an existing project."""
    if not folder_name or folder_name == "✨ New Project":
        return None
    meta_path = os.path.join(config.OUTPUT_DIR, folder_name, "metadata.json")
    if not os.path.exists(meta_path):
        return None
    with open(meta_path, "r", encoding="utf-8") as f:
        return json.load(f)

def format_script_markdown(sections, topic=""):
    """Format sections into a beautiful markdown transcript."""
    total_words = sum(len(s.get("narration", "").split()) for s in sections)
    total_dur = sum(s.get("audio_duration", 0) for s in sections)
    
    md = f"## 📜 Project Transcript\n\n"
    md += f"**Topic:** {topic}\n\n"
    md += f"**Sections:** {len(sections)} &nbsp;|&nbsp; **Words:** {total_words}"
    if total_dur > 0:
        md += f" &nbsp;|&nbsp; **Duration:** {total_dur:.1f}s"
    md += "\n\n---\n\n"
    
    for s in sections:
        n = s.get("section_number", "?")
        title = s.get("title", "Untitled")
        narration = s.get("narration", "")
        words = len(narration.split())
        dur = s.get("audio_duration", 0)
        
        md += f"### Section {n}: {title}\n\n"
        md += f"{narration}\n\n"
        md += f"*{words} words"
        if dur > 0:
            md += f" · {dur:.1f}s"
        md += f"*\n\n---\n\n"
    
    return md

def on_project_selected(folder_name):
    """When user selects an existing project, load ALL data into tabs."""
    is_new = (folder_name == "✨ New Project")
    
    if is_new:
        return (
            gr.update(visible=True),    # topic_row visible
            gr.update(visible=False),   # project_preview hidden
            "",                          # topic_input cleared
            "Select an existing project or create a new one.",  # script_output
            [],                          # gallery
            None,                        # audio player
            [],                          # audio files
            None,                        # video
            "",                          # log
            gr.update(value="Video"),    # mode stays
            gr.update(value="⚡ System ready for new project creation"),  # status
        )
    
    meta = load_project_metadata(folder_name)
    if meta is None:
        return (
            gr.update(visible=True), gr.update(visible=False),
            "", "⚠️ No metadata found for this project.", [], None, [], None, "",
            gr.update(), gr.update(value="⚠️ Project metadata missing"),
        )
    
    topic = meta.get("topic", "Unknown Topic")
    sections = meta.get("sections", [])
    
    # Build script markdown
    script_md = format_script_markdown(sections, topic)
    
    # Collect images
    images = []
    for s in sections:
        ip = s.get("image_path", "")
        if ip and os.path.exists(ip):
            images.append(ip)
    
    # Collect audio
    audios = []
    for s in sections:
        ap = s.get("audio_path", "")
        if ap and os.path.exists(ap):
            audios.append(ap)
    primary_audio = audios[0] if audios else None
    
    # Find video
    project_dir = os.path.join(config.OUTPUT_DIR, folder_name)
    video_files = glob.glob(os.path.join(project_dir, "*.mp4"))
    video_path = video_files[0] if video_files else None
    
    # Build info
    preview_md = f"### 📂 Loaded: **{folder_name}**\n"
    preview_md += f"**Topic:** {topic}\n\n"
    preview_md += f"📝 {len(sections)} sections"
    if images:
        preview_md += f" &nbsp;·&nbsp; 🖼 {len(images)} images"
    if audios:
        preview_md += f" &nbsp;·&nbsp; 🔊 {len(audios)} audio clips"
    if video_path:
        preview_md += f" &nbsp;·&nbsp; 🎬 Video ready"
    preview_md += "\n\n> **Choose an Output Mode below** to create a new version from this project."
    
    # Build log summary
    log_text = f"[Project Loaded] {folder_name}\n"
    log_text += f"  Topic: {topic}\n"
    log_text += f"  Sections: {len(sections)}\n"
    log_text += f"  Images: {len(images)}\n"
    log_text += f"  Audio: {len(audios)}\n"
    log_text += f"  Video: {'Yes' if video_path else 'No'}\n"
    
    return (
        gr.update(visible=False),   # topic_row hidden
        gr.update(visible=True, value=preview_md),   # project_preview shown
        topic,                       # topic_input (hidden, but filled for reuse)
        script_md,                   # script
        images,                      # gallery
        primary_audio,               # audio player
        audios,                      # audio files
        video_path,                  # video
        log_text,                    # log
        gr.update(),                 # mode unchanged
        gr.update(value=f"✅ Project loaded: {folder_name}"),  # status
    )

def validate_settings(quality, fmt, image_model=""):
    """Validate image settings and explain costs."""
    if str(image_model).startswith("free"):
        return ""
    if quality == "Low Cost" and "Square" not in fmt:
        return f"⚠️ **Low Cost** (DALL-E 2) only generates square images. Your {fmt} video will use cropped images. Use **Balanced** or **Ultra HD** for native landscape/portrait."
    return ""

def generate_ui_handler(topic, duration_num, duration_unit, resolution, fmt, image_model, quality, mode, 
                         voice_style, tts_method, kokoro_voice, tts_speed, 
                         reuse_folder, script_provider, progress=gr.Progress()):
    """Main generation handler with smart reuse logic."""
    is_reuse = (reuse_folder != "✨ New Project")
    
    if (not topic or topic.strip() == "") and not is_reuse:
        raise gr.Error("Please enter a topic for a new generation!")

    def progress_callback(percent, message):
        progress(percent, desc=message)

    # Convert to seconds
    final_seconds = float(duration_num)
    if duration_unit == "Minutes":
        final_seconds *= 60

    try:
        video_path, sections, run_dir, log_text = run(
            topic=topic,
            target_duration=final_seconds,
            resolution=resolution,
            format=fmt,
            image_model=image_model,
            quality=quality,
            mode=mode,
            voice_style=voice_style,
            tts_method=tts_method,
            kokoro_voice=kokoro_voice,
            tts_speed=float(tts_speed),
            reuse_dir=reuse_folder if is_reuse else None,
            progress_callback=progress_callback,
            script_provider=config.SCRIPT_PROVIDERS.get(script_provider, "auto"),
        )
        
        loaded_topic = topic
        if sections:
            # Try to reconstruct topic from metadata
            meta_path = os.path.join(run_dir, "metadata.json")
            if os.path.exists(meta_path):
                with open(meta_path, "r") as f:
                    m = json.load(f)
                    loaded_topic = m.get("topic", topic)

        status = f"✅ {mode} complete → {os.path.basename(run_dir)}"
        images = [s["image_path"] for s in sections if s.get("image_path") and os.path.exists(s["image_path"])]
        audios = [s["audio_path"] for s in sections if s.get("audio_path") and os.path.exists(s["audio_path"])]
        
        script_md = format_script_markdown(sections, loaded_topic)
        v_out = video_path if mode == "Video" else None
        p_audio = audios[0] if audios else None

        return (
            script_md, images, p_audio, audios, v_out, log_text, status,
            gr.update(choices=get_existing_runs()),
        )

    except Exception as e:
        import traceback; traceback.print_exc()
        return (
            "❌ Error during generation", [], None, [], None,
            f"Error details:\n{str(e)}", f"❌ Error: {str(e)}",
            gr.update(),
        )


# ─────────────────────────────────────────
# Custom CSS — Premium Dark Theme
# ─────────────────────────────────────────

custom_css = """
/* ═══ Global Theme ═══ */
.gradio-container {
    background: linear-gradient(135deg, #0a0e1a 0%, #111827 40%, #0f172a 70%, #0a0e1a 100%) !important;
    min-height: 100vh;
    font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
    color: #f1f5f9 !important;
}

/* ═══ Animated Header ═══ */
.suite-header {
    text-align: center;
    padding: 2.5rem 1rem 1.5rem;
    position: relative;
    overflow: hidden;
}
.suite-header h1 {
    background: linear-gradient(135deg, #60a5fa, #a78bfa, #f472b6, #60a5fa);
    background-size: 300% 300%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    animation: gradient-shift 6s ease infinite;
    font-size: 2.8rem !important;
    font-weight: 900 !important;
    letter-spacing: -0.03em;
    margin: 0 !important;
    text-shadow: 0 10px 30px rgba(96, 165, 250, 0.2);
}
.suite-header p {
    color: #94a3b8 !important;
    font-size: 1rem;
    margin-top: 0.5rem;
    font-weight: 500;
}

@keyframes gradient-shift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

/* ═══ Glass Cards ═══ */
.glass-card {
    background: rgba(255, 255, 255, 0.04) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 20px !important;
    backdrop-filter: blur(16px);
    padding: 1.5rem !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.glass-card:hover {
    border-color: rgba(96, 165, 250, 0.3) !important;
    box-shadow: 0 0 40px rgba(96, 165, 250, 0.08);
}

/* ═══ Project Selector ═══ */
.project-selector {
    background: linear-gradient(135deg, rgba(96, 165, 250, 0.1), rgba(167, 139, 250, 0.1)) !important;
    border: 1px solid rgba(96, 165, 250, 0.25) !important;
    border-radius: 20px !important;
    padding: 1.5rem !important;
    margin-bottom: 1.5rem !important;
}

/* ═══ Preview Card ═══ */
.preview-card {
    background: linear-gradient(135deg, rgba(34, 197, 94, 0.12), rgba(96, 165, 250, 0.12)) !important;
    border: 1.5px solid rgba(34, 197, 94, 0.4) !important;
    border-radius: 18px !important;
    padding: 1.5rem !important;
    animation: fadeSlideIn 0.5s cubic-bezier(0.16, 1, 0.3, 1);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
    margin-bottom: 1rem;
}
.preview-card h3, .preview-card p, .preview-card strong, .preview-card span {
    color: #ffffff !important;
    text-shadow: 0 1px 3px rgba(0,0,0,0.4);
}

@keyframes fadeSlideIn {
    from { opacity: 0; transform: translateY(-15px); }
    to   { opacity: 1; transform: translateY(0); }
}

/* ═══ Execute Button ═══ */
.execute-btn {
    background: linear-gradient(135deg, #3b82f6, #8b5cf6, #ec4899) !important;
    background-size: 200% auto !important;
    border: none !important;
    border-radius: 14px !important;
    padding: 1rem 2rem !important;
    font-size: 1.15rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.03em;
    color: white !important;
    cursor: pointer;
    transition: all 0.4s ease !important;
    box-shadow: 0 4px 25px rgba(59, 130, 246, 0.4) !important;
    text-shadow: 0 1px 4px rgba(0,0,0,0.2);
}
.execute-btn:hover {
    transform: translateY(-3px) scale(1.01) !important;
    box-shadow: 0 10px 40px rgba(59, 130, 246, 0.6) !important;
    background-position: right center !important;
}

/* ═══ Refresh Button ═══ */
.refresh-btn {
    background: rgba(255, 255, 255, 0.08) !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    transition: all 0.2s ease !important;
    min-width: 50px !important;
    height: 50px !important;
}
.refresh-btn:hover {
    background: rgba(255, 255, 255, 0.12) !important;
    border-color: rgba(96, 165, 250, 0.6) !important;
    color: #60a5fa !important;
}

/* ═══ Status Bar ═══ */
.status-bar {
    background: rgba(255, 255, 255, 0.05) !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-radius: 14px !important;
    padding: 0.75rem 1.25rem !important;
    font-size: 0.95rem;
    font-weight: 500;
    color: #e2e8f0 !important;
    margin-top: 1rem;
}

/* ═══ Tab Styling ═══ */
.tabs {
    background: transparent !important;
}
.tab-nav button {
    background: #334155 !important; /* Solid Slate-700 */
    border: 1px solid rgba(255, 255, 255, 0.2) !important;
    border-radius: 12px 12px 0 0 !important;
    color: #f8fafc !important; /* Brighter Slate-50 */
    font-weight: 800 !important;
    font-size: 1rem !important;
    padding: 0.8rem 1.6rem !important;
    margin-right: 8px !important;
    cursor: pointer;
    box-shadow: none !important;
}
.tab-nav button.selected {
    background: #2563eb !important; /* Vibrant primary blue */
    color: #ffffff !important;
    border-color: #60a5fa !important;
    box-shadow: 0 -4px 20px rgba(37, 99, 235, 0.3) !important;
}
.tab-nav button:hover:not(.selected) {
    background: #475569 !important; /* Slate-600 */
    color: #ffffff !important;
}
/* Force text/icon color inside the button */
.tab-nav button * {
    color: inherit !important;
}
.tabitem {
    background: rgba(15, 23, 42, 0.6) !important;
    border: 1.5px solid rgba(255, 255, 255, 0.1) !important;
    border-top: none !important;
    border-radius: 0 0 20px 20px !important;
    padding: 1.8rem !important;
    box-shadow: inset 0 0 60px rgba(0,0,0,0.3);
}

/* ═══ Transcript Content Contrast Fix ═══ */
.tabitem h2, .tabitem h3 {
    color: #ffffff !important;
    margin-top: 1.5rem !important;
    margin-bottom: 0.8rem !important;
}
.tabitem p, .tabitem li {
    color: #cbd5e1 !important; /* Brighter paragraph text */
    font-size: 1.1rem;
    line-height: 1.8;
}
/* Specifically targeting the "Topic:", "Sections:", "Words:" spans */
.tabitem strong, .tabitem b {
    color: #ffffff !important;
}
/* Targeting the format_script_markdown generated labels */
.tabitem em, .tabitem span {
    color: #94a3b8 !important; /* Sub-labels */
}
/* For the "Sections: X | Words: Y" line */
.tabitem p strong {
    color: #60a5fa !important; /* Values in blue */
}

/* ═══ Gallery ═══ */
.gallery-container {
    border-radius: 16px !important;
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
}

/* ═══ Audio Player ═══ */
.gradio-container .audio-container {
    background: rgba(15, 23, 42, 0.5) !important;
    border-radius: 14px !important;
}


/* ═══ Responsive ═══ */
@media (max-width: 768px) {
    .suite-header h1 { font-size: 1.5rem !important; }
}
"""

# ─────────────────────────────────────────
# Mode descriptions for the hint area
# ─────────────────────────────────────────

MODE_HINTS = {
    "Transcript": "📝 **Full Re-Draft** — Generates a new script, images, and audio. Rebuilds the whole project from the same topic.",
    "Images": "🖼 **Regen Visuals** — Reuses the existing script but generates fresh AI images and voiceover.",
    "Audio": "🔊 **Regen Voiceover** — Reuses script & images, generates only a fresh voiceover and video.",
    "Video": "🎬 **Re-Render Only** — Reuses existing script, images, and audio. Only generates the final video file.",
}

MODE_HINTS_NEW = {
    "Transcript": "📝 **Script Only** — Generates an AI script from your topic.",
    "Images": "🖼 **Script + Images** — Generates script and visuals.",
    "Audio": "🔊 **Script + Images + Audio** — Full audio narration pipeline.",
    "Video": "🎬 **Full Video** — Complete cinematic video production.",
}

def get_mode_hint(mode, project):
    """Return contextual hint based on mode and whether reusing."""
    is_reuse = (project != "✨ New Project")
    hints = MODE_HINTS if is_reuse else MODE_HINTS_NEW
    return hints.get(mode, "")


# ─────────────────────────────────────────
# Build the Gradio UI
# ─────────────────────────────────────────

with gr.Blocks(title="HC-Narrator — Free AI Video Narrator") as demo:
    
    # ── Header ──
    gr.HTML("""
        <div class="suite-header">
            <h1>🎙️ HC-Narrator</h1>
            <p>Type a topic → get a narrated video with script, visuals &amp; voice. 100% free, runs on your computer.</p>
        </div>
    """)
    
    # ── Project Selector Row ──
    with gr.Row(elem_classes="project-selector"):
        with gr.Column(scale=8):
            reuse_input = gr.Dropdown(
                choices=get_existing_runs(), 
                value="✨ New Project",
                label="📂 Project Library",
                info="Select an existing project to preview & remix, or start fresh",
                interactive=True,
            )
        with gr.Column(scale=1, min_width=60):
            refresh_btn = gr.Button("🔄", size="sm", elem_classes="refresh-btn")
    
    # ── Main Layout ──
    with gr.Row():
        
        # ═══════════════════════════════
        # LEFT PANEL — Controls
        # ═══════════════════════════════
        with gr.Column(scale=4):
            
            # Project Preview (shown when existing project selected)
            project_preview = gr.Markdown(
                visible=False, 
                elem_classes="preview-card",
            )
            
            # Topic Input (shown for new projects)
            with gr.Group(visible=True, elem_classes="glass-card") as topic_row:
                topic_input = gr.Textbox(
                    label="✏️ Main Topic",
                    placeholder="Describe your video topic in detail...",
                    lines=3,
                    max_lines=6,
                )
            
            # ── Production Settings ──
            with gr.Group(elem_classes="glass-card"):
                gr.HTML('<div class="section-label">⚙️ Production Settings</div>')
                
                with gr.Row():
                    mode_input = gr.Dropdown(
                        choices=["Transcript", "Images", "Audio", "Video"],
                        value="Video",
                        label="Output Mode",
                    )
                    with gr.Row():
                        duration_num = gr.Number(
                            value=60,
                            label="Duration Value",
                            minimum=1,
                            precision=0,
                        )
                        duration_unit = gr.Dropdown(
                            choices=["Seconds", "Minutes"],
                            value="Seconds",
                            label="Unit",
                        )
                
                # Mode hint
                mode_hint = gr.Markdown(
                    value=MODE_HINTS_NEW["Video"],
                    elem_classes="mode-hint",
                )
                
                script_provider_input = gr.Dropdown(
                    choices=list(config.SCRIPT_PROVIDERS.keys()),
                    value=list(config.SCRIPT_PROVIDERS.keys())[0],
                    label="✍️ Script Writer (AI)",
                    info="Free options need no key. Ollama = fully offline.",
                )

                with gr.Row():
                    format_input = gr.Dropdown(
                        choices=list(config.FORMAT_MAPPING.keys()),
                        value="YouTube Video (16:9)",
                        label="Format",
                    )
                    image_model_input = gr.Dropdown(
                        choices=config.IMAGE_MODELS,
                        value=config.IMAGE_MODEL,
                        label="Image Source",
                    )
                    quality_input = gr.Dropdown(
                        choices=list(config.QUALITY_MAPPING.keys()),
                        value="Balanced",
                        label="Visual Quality (OpenAI only)",
                    )
                    resolution_input = gr.Dropdown(
                        choices=list(config.RESOLUTION_SCALES.keys()),
                        value="1080p",
                        label="Resolution",
                    )
                
                # Validation warning
                validation_msg = gr.Markdown(value="", elem_classes="validation-warn", visible=False)
            
            # ── Voice Settings ──
            with gr.Group(elem_classes="glass-card"):
                gr.HTML('<div class="section-label">🎙️ Voice & Narration</div>')
                
                with gr.Row():
                    voice_style_input = gr.Dropdown(
                        choices=list(config.VOICE_PROFILES.keys()),
                        value="Standard Narrative",
                        label="Voice Style",
                    )
                    tts_method_input = gr.Dropdown(
                        choices=["kokoro", "openai", "local"],
                        value=config.TTS_METHOD,
                        label="TTS Engine",
                    )
                
                with gr.Row():
                    with gr.Column(scale=4):
                        kokoro_voice_input = gr.Dropdown(
                            choices=config.KOKORO_VOICES,
                            value=config.KOKORO_DEFAULT_VOICE,
                            label="Voice (54 free voices · 9 languages)",
                            info="a/b = English · h = Hindi · e = Spanish · f = French · i = Italian · p = Portuguese · j = Japanese · z = Chinese. The script is written in the voice's language.",
                        )
                    with gr.Column(scale=1):
                        preview_voice_btn = gr.Button("▶️ Sample", elem_classes="refresh-btn")
                
                with gr.Row():
                    tts_speed_input = gr.Slider(
                        minimum=0.5, maximum=2.0, step=0.1,
                        value=config.KOKORO_DEFAULT_SPEED,
                        label="Speech Speed",
                    )
                
                # Hidden preview player
                voice_preview_player = gr.Audio(label="Voice Sample", interactive=False, visible=False)
            
            # ── Execute Button ──
            generate_btn = gr.Button(
                "🚀 EXECUTE PRODUCTION",
                variant="primary",
                elem_classes="execute-btn",
                size="lg",
            )
            
            # ── Status ──
            status_output = gr.Markdown(
                "⚡ System ready for new project creation",
                elem_classes="status-bar",
            )
        
        # ═══════════════════════════════
        # RIGHT PANEL — Output Tabs
        # ═══════════════════════════════
        with gr.Column(scale=6):
            with gr.Tabs(elem_classes="tabs") as main_tabs:
                
                with gr.TabItem("📝 Transcript"):
                    script_output = gr.Markdown(
                        "Select an existing project or create a new one.",
                    )
                
                with gr.TabItem("🖼 Visuals"):
                    gallery_output = gr.Gallery(
                        label="Generated Assets",
                        columns=3,
                        height=500,
                        object_fit="cover",
                    )
                
                with gr.TabItem("🔊 Audio"):
                    primary_audio_player = gr.Audio(label="Voiceover Preview")
                    audio_files_list = gr.File(
                        label="Individual Narrated Clips",
                        file_count="multiple",
                    )
                
                with gr.TabItem("🎬 Final Video"):
                    video_output = gr.Video(
                        label="Produced MP4",
                        height=500,
                    )
                
                with gr.TabItem("📋 Log"):
                    log_output = gr.Textbox(
                        label="Execution Log",
                        lines=22,
                        interactive=False,
                        elem_classes="log-box",
                    )
    
    # ─────────────────────────────────────────
    # Event Handlers
    # ─────────────────────────────────────────
    
    # Project selection → load data into all tabs
    reuse_input.change(
        fn=on_project_selected,
        inputs=[reuse_input],
        outputs=[
            topic_row, project_preview, topic_input,
            script_output, gallery_output, primary_audio_player,
            audio_files_list, video_output, log_output,
            mode_input, status_output,
        ],
    )
    
    # Refresh button
    refresh_btn.click(
        fn=lambda: gr.update(choices=get_existing_runs()),
        outputs=reuse_input,
    )
    
    # Voice style → speed sync
    def update_speed_from_profile(style):
        profile = config.VOICE_PROFILES.get(style, {"speed": 1.0})
        return profile.get("speed", 1.0)
    
    voice_style_input.change(
        fn=update_speed_from_profile,
        inputs=voice_style_input,
        outputs=tts_speed_input,
    )
    
    # Mode hint update
    mode_input.change(
        fn=get_mode_hint,
        inputs=[mode_input, reuse_input],
        outputs=mode_hint,
    )
    reuse_input.change(
        fn=get_mode_hint,
        inputs=[mode_input, reuse_input],
        outputs=mode_hint,
    )
    
    # Quality / Format validation
    def validate_and_show(quality, fmt, image_model):
        msg = validate_settings(quality, fmt, image_model)
        if msg:
            return gr.update(visible=True, value=msg)
        return gr.update(visible=False, value="")
    
    for comp in (quality_input, format_input, image_model_input):
        comp.change(fn=validate_and_show, inputs=[quality_input, format_input, image_model_input], outputs=validation_msg)
    
    # Voice Sample Preview
    def preview_voice_fn(method, kokoro, style, speed):
        profile = config.VOICE_PROFILES.get(style, {})
        voice_name = profile.get("openai_voice", "alloy") if method == "openai" else kokoro
        
        samples = {"h": "नमस्ते! यह मेरी आवाज़ का एक छोटा सा नमूना है।", "e": "Hola, esta es una muestra de mi voz.",
                   "f": "Bonjour, voici un aperçu de ma voix.", "i": "Ciao, questa è un'anteprima della mia voce.",
                   "p": "Olá, esta é uma prévia da minha voz.", "j": "こんにちは、これは私の声のサンプルです。",
                   "z": "你好，这是我的声音样本。"}
        sample_text = samples.get(str(kokoro)[:1], "This is a quick preview of my voice. How do I sound?") \
            if method == "kokoro" else "This is a quick preview of my voice. How do I sound?"
        try:
            path = generate_preview(sample_text, method, voice_name, speed)
            if path:
                return gr.update(value=path, visible=True, autoplay=True)
            return gr.update(visible=False)
        except Exception as e:
            print(f"Preview failed: {e}")
            return gr.update(visible=False)

    preview_voice_btn.click(
        fn=preview_voice_fn,
        inputs=[tts_method_input, kokoro_voice_input, voice_style_input, tts_speed_input],
        outputs=voice_preview_player
    )

    # Main execution
    generate_btn.click(
        fn=generate_ui_handler,
        inputs=[
            topic_input, duration_num, duration_unit, resolution_input, format_input,
            image_model_input, quality_input, mode_input, voice_style_input, tts_method_input,
            kokoro_voice_input, tts_speed_input, reuse_input, script_provider_input,
        ],
        outputs=[
            script_output, gallery_output, primary_audio_player,
            audio_files_list, video_output, log_output,
            status_output, reuse_input,
        ],
    )


# ─────────────────────────────────────────
# Launch
# ─────────────────────────────────────────

if __name__ == "__main__":
    demo.launch(
        server_name=os.getenv("HC_HOST", "127.0.0.1"),  # set HC_HOST=0.0.0.0 to open it on your LAN
        server_port=int(os.getenv("HC_PORT", "7860")),
        inbrowser=True,
        css=custom_css,
        theme=gr.themes.Base(
            primary_hue=gr.themes.colors.blue,
            secondary_hue=gr.themes.colors.purple,
            neutral_hue=gr.themes.colors.slate,
            font=gr.themes.GoogleFont("Inter"),
        ),
    )
