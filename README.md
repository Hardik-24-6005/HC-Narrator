<div align="center">

<img src="assets/banner.svg" alt="HC-Narrator — type a topic, get a narrated video" width="100%"/>

# 🎙️ HC-Narrator

### Type a topic. Get a fully narrated video. **₹0 / $0. Forever.**

AI writes the script → creates the visuals → speaks the voiceover → edits the video.
All on **your own computer**, with **no API key and no subscription**.

[![License: MIT](https://img.shields.io/badge/License-MIT-22D3EE.svg?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%E2%80%933.13-818CF8.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Cost](https://img.shields.io/badge/Cost-100%25%20Free-22C55E.svg?style=for-the-badge)](#-is-it-really-free)
[![Offline](https://img.shields.io/badge/Works-Offline-F472B6.svg?style=for-the-badge)](#-fully-offline-mode-optional)
[![Stars](https://img.shields.io/github/stars/Hardik-24-6005/HC-Narrator?style=for-the-badge&color=FACC15)](https://github.com/Hardik-24-6005/HC-Narrator/stargazers)

**[🚀 Quick start](#-quick-start-3-commands)** · **[✨ Features](#-features)** · **[🎬 Reels & Shorts](#-make-instagram-reels--youtube-shorts)** · **[❓ FAQ](#-faq)**

</div>

---

## 🤔 Why HC-Narrator?

Faceless YouTube channels and Instagram pages run on narrated videos. The usual tool stack costs a monthly fee **per tool**:

| You need… | Usual way | HC-Narrator |
|---|---|---|
| ✍️ A script that fits 30 s / 60 s / 10 min | Chatbot subscription | **Ollama (offline) or Pollinations: free** |
| 🖼️ A visual for every scene | Image-AI or stock-site plan | **Pollinations AI images + Openverse photos: free** |
| 🎙️ A human-like voiceover | Paid text-to-speech plan | **Kokoro: 54 voices, 9 languages, free & offline** |
| 🎬 Editing, zooms, transitions | Video editor + hours of work | **FFmpeg, automatic** |
| **Monthly cost** | **💸💸💸** | **🟢 ₹0** |

> One topic in, one MP4 out. Ready for **YouTube, YouTube Shorts, Instagram Reels and TikTok**.

---

## ✨ Features

- 🧠 **AI script writer:** researches the topic on the web (DuckDuckGo), then writes a script sized to your length (10 s → 10+ min).
- 🖼️ **Free visuals:** AI images from Pollinations. If that's busy, it switches to openly licensed photos (Openverse), then to a styled title card. You never get a black screen.
- 🎙️ **54 natural voices in 9 languages:** English (US/UK), **Hindi**, Spanish, French, Italian, Portuguese, Japanese, Chinese. Pick a Hindi voice and the script is **written in Hindi**.
- ⏱️ **Fits your length:** if the voiceover runs long, it is re-read slightly faster to get close to your target time.
- 🎬 **Cinematic edit:** smooth Ken-Burns zoom and pan on every scene, crossfades and natural pauses.
- 📐 **Every format:** 16:9 YouTube · **9:16 Reels / Shorts / TikTok** · 1:1 square, in 720p, 1080p or **4K**.
- ♻️ **Smart remix:** reuse a project and regenerate *only* the voice, *only* the images or *only* the script.
- 🖥️ **Beautiful dashboard** in your browser, plus a **one-line command** for automation.
- 🔒 **Private:** runs on `127.0.0.1`; your projects stay on your disk.
- 💎 **Optional premium:** add an OpenAI key any time for GPT-4o scripts, DALL·E images or OpenAI voices. Never required.

---

## ⚙️ How it works

```mermaid
flowchart LR
    A[✏️ Your topic] --> B[🔍 Web research]
    B --> C[🧠 Script writer<br/>Ollama · Pollinations]
    C --> D[🖼️ Visuals<br/>Pollinations · Openverse]
    C --> E[🎙️ Voiceover<br/>Kokoro · 54 voices]
    D --> F[🎬 FFmpeg<br/>zoom · pan · crossfade]
    E --> F
    F --> G[📼 your_video.mp4]
```

<div align="center">
<img src="assets/dashboard.png" alt="HC-Narrator dashboard" width="70%"/>
<br/><br/>
<img src="assets/showcase.jpg" alt="Frames from videos made by HC-Narrator" width="90%"/>
</div>

---

## 🚀 Quick start (3 commands)

**You need:** [Python 3.10–3.13](https://www.python.org/downloads/) and [FFmpeg](https://ffmpeg.org/download.html)
(`brew install ffmpeg` on macOS · `sudo apt install ffmpeg` on Ubuntu · `winget install Gyan.FFmpeg` on Windows).

```bash
git clone https://github.com/Hardik-24-6005/HC-Narrator.git
cd HC-Narrator
./run.sh            # Windows: double-click run.bat
```

That's it. The dashboard opens at **http://127.0.0.1:7860**. Type a topic, press **🚀 EXECUTE PRODUCTION**, and grab a coffee ☕.

> On the first run it installs everything into `.venv/` and downloads the free Kokoro voice model (~340 MB, once).

<details>
<summary><b>Manual install (if you prefer)</b></summary>

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
</details>

---

## 🧠 Fully offline mode (optional)

Without Ollama, scripts are written by the free **Pollinations** cloud (no account needed).
Want **100 % offline and private** script writing? Install [Ollama](https://ollama.com) and pull a model once:

```bash
ollama pull llama3.2:3b      # small & fast (2 GB)
# better facts and better Hindi: ollama pull qwen2.5:7b, then set OLLAMA_MODEL=qwen2.5:7b in .env
```

HC-Narrator detects Ollama automatically (the "Free · Auto" script writer). If one free writer is down, Auto switches to the other.

> 🌏 **Hindi & other languages:** small offline models write poor Hindi, so for non-English voices Auto asks Pollinations first.
> For offline Hindi, use a bigger multilingual model such as `qwen2.5:7b`.

---

## ⌨️ Command line

```bash
# 60-second YouTube video
.venv/bin/python main.py "The history of the pyramids"

# 30-second Instagram Reel / YouTube Short with a deep male voice
.venv/bin/python main.py "5 facts about black holes" --seconds 30 \
    --format "YouTube Shorts / TikTok (9:16)" --voice am_michael

# Hindi narration (the script is written in Hindi automatically)
.venv/bin/python main.py "How honey bees make honey" --seconds 45 --voice hm_omega
```

Options: `--seconds` · `--format` · `--resolution 720s|1080p|4K` · `--voice` (see `python tools/list_voices.py`) · `--images` · `--script auto|ollama|pollinations|openai`

---

## 🎬 Make Instagram Reels & YouTube Shorts

1. **Format** → `YouTube Shorts / TikTok (9:16)` (works for Reels too)
2. **Duration** → `30` seconds
3. **Voice style** → `Fast & Energetic` for hooks, `Slow & Dramatic` for stories
4. **Output Mode** → `Transcript` first, read the script, then remix it with `Video`
5. Upload the MP4 from `output/<project>/`

💡 **Tips:** open with a question or a surprising fact in the first 2 seconds, keep it under 35 s, and add music quietly in the Instagram/YouTube app.

---

## 🎛️ All the settings

| Setting | Choices |
|---|---|
| ✍️ Script writer | Free · Auto · Free · Ollama (offline) · Free · Pollinations · Paid · OpenAI GPT-4o |
| 🖼️ Image source | `free (pollinations → photos)` · `free (photos only)` · `dall-e-3` · `dall-e-2` · `gpt-image-*` |
| 📐 Format | YouTube 16:9 · Shorts / Reels / TikTok 9:16 · Square 1:1 |
| 📺 Resolution | 720p (fast draft) · 1080p · 4K |
| 🎙️ Voice | 54 Kokoro voices: `am_michael`, `af_heart`, `bm_george`, `hm_omega`, `hf_alpha`, … |
| 🎚️ Style | Slow & Dramatic · Standard Narrative · Fast & Energetic (+ speed slider) |
| ♻️ Output mode | Transcript · Images · Audio · Video |

Advanced options live in [`config.py`](config.py) and [`.env.example`](.env.example).

---

## 💚 Is it really free?

**Yes.** Every default component is free:

| Part | Free engine | Good to know |
|---|---|---|
| Script | [Ollama](https://ollama.com) (local) or [Pollinations](https://pollinations.ai) | Pollinations needs internet; Ollama works offline |
| Images | [Pollinations](https://pollinations.ai) → [Openverse](https://openverse.org) → title card | The free Pollinations tier makes **about 1 image every 45 s** and adds a small *pollinations.ai* mark. A free key from [enter.pollinations.ai](https://enter.pollinations.ai) in `.env` removes the wait |
| Voice | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via kokoro-onnx | Runs on your CPU, no internet after the first download |
| Video | [FFmpeg](https://ffmpeg.org) | Local |

📸 Openverse photos are openly licensed. Their credits are saved in `output/<project>/credits.txt`; paste them into your video description.

---

## 📂 Project structure

```
HC-Narrator/
├── app.py                 # 🖥️  Dashboard (Gradio)
├── main.py                # ⚙️  Pipeline + command line
├── config.py              # 🎛️  All settings
├── run.sh / run.bat       # 🚀 One-command start
├── steps/
│   ├── content.py         # 🧠 Research + script writer
│   ├── images_engine/     # 🖼️  free.py (Pollinations / Openverse / title card), dalle.py, …
│   ├── tts/               # 🎙️  Kokoro, OpenAI, system voices
│   └── video.py           # 🎬 FFmpeg zoom/pan + crossfades
└── output/
    └── 001_<time>_<topic>/
        ├── <topic>.mp4    # ← your video
        ├── images/  audio/  segments/
        ├── metadata.json  # the full script
        └── credits.txt    # photo credits (if any)
```

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `ffmpeg: command not found` | Install FFmpeg (see Quick start) and reopen the terminal |
| `Address already in use` (port 7860) | `HC_PORT=7870 ./run.sh` |
| "Ollama is not running" | Start the Ollama app, or choose **Free · Pollinations** |
| Images take a while | That's the free 45 s queue. Add a free `POLLINATIONS_API_KEY`, or choose `free (photos only)` |
| Video is longer than asked | Lengths are approximate; pick **Fast & Energetic** or raise the speed slider |
| Facts look wrong | Small offline models can make things up. Use **Transcript** mode to read the script first, or a bigger model (`qwen2.5:7b`) |

---

## ❓ FAQ

**Do I need a GPU?** No. Everything runs on a normal laptop CPU (Apple Silicon is quick).

**Can I use the videos commercially?** The code is MIT-licensed. For the media, follow the licence of any Openverse photo (see `credits.txt`) and the Pollinations terms.

**Hindi channels?** Yes. Choose a Hindi voice (`hm_omega`, `hm_psi`, `hf_alpha`, `hf_beta`) and the script is written in Hindi.

**Windows / Linux?** Yes: `run.bat` on Windows, `./run.sh` on Linux and macOS.

---

## 🤝 Contributing

Ideas, bug reports and pull requests are welcome! Open an [issue](https://github.com/Hardik-24-6005/HC-Narrator/issues).
If HC-Narrator saved you money, **please ⭐ star the repo**. It helps other creators find it.

## 🙏 Built on

[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) & [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) (Apache-2.0) ·
[Ollama](https://ollama.com) · [Pollinations](https://pollinations.ai) · [Openverse](https://openverse.org) ·
[FFmpeg](https://ffmpeg.org) · [Gradio](https://gradio.app)

## 📄 License

[MIT](LICENSE) © 2026 Hardik Chitroda

<div align="center">

**Made with ❤️ for creators who'd rather spend money on coffee than on subscriptions.**

</div>
