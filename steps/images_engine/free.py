"""
steps/images_engine/free.py
100% free visuals, no API key needed:
  1. Pollinations AI images  (free tier ≈ 1 image / 45 s per IP; unlimited with an optional key)
  2. Openverse photos        (openly licensed photos; credits saved to credits.txt)
  3. Styled title card       (generated locally with Pillow — never a black screen)
"""
import os
import time
import random
import threading
from urllib.parse import quote

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config

UA = {"User-Agent": "HC-Narrator/1.0 (+https://github.com/Hardik-24-6005/HC-Narrator)"}
_pollinations_lock = threading.Lock()
_last_pollinations_call = [0.0]


def _size_for(aspect_ratio: str) -> tuple[int, int]:
    return {"16:9": (1280, 720), "9:16": (720, 1280)}.get(aspect_ratio, (1024, 1024))


def _is_image(data: bytes) -> bool:
    return data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or data[8:12] == b"WEBP"


def _save_as_png(data: bytes, dest: str):
    import io
    Image.open(io.BytesIO(data)).convert("RGB").save(dest, "PNG")


# ── 1. Pollinations ─────────────────────────────────────────
def pollinations(prompt: str, dest: str, aspect_ratio: str, tries: int = 3) -> bool:
    w, h = _size_for(aspect_ratio)
    url = (f"{config.POLLINATIONS_IMAGE_URL}{quote(prompt[:900])}"
           f"?width={w}&height={h}&nologo=true&seed={random.randint(1, 10**6)}")
    headers = dict(UA)
    if config.POLLINATIONS_API_KEY:
        headers["Authorization"] = f"Bearer {config.POLLINATIONS_API_KEY}"
    for attempt in range(tries):
        with _pollinations_lock:  # free tier = one request at a time, spaced out
            if not config.POLLINATIONS_API_KEY:
                wait = config.POLLINATIONS_FREE_WAIT - (time.time() - _last_pollinations_call[0])
                if wait > 0:
                    print(f"    ⏳ Free image queue: waiting {wait:.0f}s (add POLLINATIONS_API_KEY to skip)")
                    time.sleep(wait)
            try:
                res = requests.get(url, headers=headers, timeout=180)
            except Exception as e:
                res = None
                print(f"    ⚠️ Pollinations error: {e}")
            _last_pollinations_call[0] = time.time()
        if res is not None and res.ok and _is_image(res.content):
            _save_as_png(res.content, dest)
            return True
        if res is not None:
            print(f"    ⚠️ Pollinations busy ({res.status_code}), attempt {attempt + 1}/{tries}")
    return False


# ── 2. Openverse photos ────────────────────────────────────
def openverse(query: str, dest: str, aspect_ratio: str, used: set) -> str | None:
    """Download a commercially usable openly licensed photo. Returns a credit line or None."""
    ar = {"16:9": "wide", "9:16": "tall"}.get(aspect_ratio, "square")
    for q, extra in ((query, f"&aspect_ratio={ar}"), (query, ""), (" ".join(query.split()[:2]), "")):
        try:
            res = requests.get(
                f"https://api.openverse.org/v1/images/?q={quote(q)}&page_size=12"
                f"&license_type=commercial&mature=false{extra}", headers=UA, timeout=30)
            results = res.json().get("results", []) if res.ok else []
        except Exception as e:
            print(f"    ⚠️ Openverse error: {e}")
            results = []
        for r in results:
            if r.get("url") in used:
                continue
            try:
                img = requests.get(r["url"], headers=UA, timeout=60)
                if img.ok and _is_image(img.content):
                    _save_as_png(img.content, dest)
                    used.add(r["url"])
                    lic = f"CC {r.get('license', '').upper()} {r.get('license_version') or ''}".strip()
                    if r.get("license") in ("cc0", "pdm"):
                        lic = r["license"].upper()
                    return (f"\"{r.get('title') or 'Untitled'}\" by {r.get('creator') or 'unknown'} "
                            f"— {lic} — {r.get('foreign_landing_url') or r['url']}")
            except Exception:
                continue
    return None


# ── 3. Title card ──────────────────────────────────────────
PALETTES = [((15, 23, 42), (124, 58, 237)), ((12, 74, 110), (34, 211, 238)),
            ((76, 5, 25), (244, 114, 182)), ((20, 83, 45), (163, 230, 53))]


def _font(size: int):
    for f in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            continue
    return ImageFont.load_default()


def title_card(text: str, dest: str, aspect_ratio: str, n: int):
    w, h = _size_for(aspect_ratio)
    c1, c2 = PALETTES[n % len(PALETTES)]
    img = Image.new("RGB", (w, h), c1)
    glow = Image.new("RGB", (w, h), c1)
    d = ImageDraw.Draw(glow)
    d.ellipse([w * 0.45, -h * 0.3, w * 1.3, h * 0.8], fill=c2)
    d.ellipse([-w * 0.3, h * 0.5, w * 0.5, h * 1.4], fill=tuple(int(v * 0.6) for v in c2))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(min(w, h) // 5)), 0.55)
    d = ImageDraw.Draw(img)
    font = _font(max(36, w // 16))
    words, lines, line = text.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if d.textlength(trial, font=font) > w * 0.8 and line:
            lines.append(line)
            line = word
        else:
            line = trial
    lines.append(line)
    lh = font.size * 1.25
    y = h / 2 - lh * len(lines) / 2
    for ln in lines[:5]:
        d.text((w / 2, y), ln, font=font, fill="white", anchor="ma")
        y += lh
    img.save(dest, "PNG")


class FreeImageModel:
    """Same interface as the OpenAI models: generate_and_save(section, output_dir, aspect_ratio)."""

    def __init__(self, model_name: str):
        self.model_name = model_name
        self.use_ai = "pollinations" in model_name
        self._used_photos: set = set()
        self._credits_lock = threading.Lock()

    def generate_and_save(self, section: dict, output_dir: str, aspect_ratio: str, **kwargs) -> dict:
        n = section["section_number"]
        img_path = os.path.join(output_dir, f"image_{n:02d}.png")
        if os.path.exists(img_path):
            print(f"  ✓ [image {n}] already exists.")
            return {**section, "image_path": img_path}

        prompt = config.IMAGE_STYLE_PREFIX + section.get("image_prompt", section.get("title", ""))
        if self.use_ai:
            print(f"  → [image {n}] Free AI image (Pollinations)...")
            if pollinations(prompt, img_path, aspect_ratio):
                print(f"  ✓ [image {n}] AI image saved.")
                return {**section, "image_path": img_path, "image_source": "pollinations"}

        query = section.get("photo_keywords") or section.get("title") or "abstract"
        print(f"  → [image {n}] Free photo search: '{query}' (Openverse)...")
        credit = openverse(query, img_path, aspect_ratio, self._used_photos)
        if credit:
            with self._credits_lock:
                with open(os.path.join(os.path.dirname(output_dir), "credits.txt"), "a", encoding="utf-8") as f:
                    f.write(f"image_{n:02d}: {credit}\n")
            print(f"  ✓ [image {n}] Photo saved (credit in credits.txt).")
            return {**section, "image_path": img_path, "image_source": "openverse", "credit": credit}

        print(f"  → [image {n}] Using a styled title card.")
        title_card(section.get("title", ""), img_path, aspect_ratio, n)
        return {**section, "image_path": img_path, "image_source": "title_card"}
