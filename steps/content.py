"""
steps/content.py
Researches the topic and writes a duration-optimized script.
LLM: Ollama (free, local) → Pollinations (free, cloud) → OpenAI (optional, paid).
"""

import json
import re
import sys
import os
# Ensure the root directory is in the path for config imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
import time
import requests
import bs4
from urllib.parse import quote_plus

def research_topic(topic: str) -> str:
    """Search DuckDuckGo via HTML for the latest info on the topic."""
    print(f"  🔍 Researching live info for: {topic}...")
    try:
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(topic)}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        }
        res = requests.get(url, headers=headers, timeout=10)
        soup = bs4.BeautifulSoup(res.text, 'html.parser')
        
        snippets = soup.find_all('a', class_='result__snippet')
        if not snippets:
            return "No current online information found. Rely on general knowledge."
            
        research_data = []
        for i, snippet in enumerate(snippets[:5]): # Take top 5
            research_data.append(f"Result {i+1}: {snippet.text}")
            
        return "\n\n---\n\n".join(research_data)
    except Exception as e:
        print(f"  ⚠️ Research failed: {e}")
        return "Search failed. Rely on general knowledge."


# ─────────────────────────────────────────
# LLM providers
# ─────────────────────────────────────────

def _ollama_running() -> bool:
    try:
        return requests.get(f"{config.OLLAMA_BASE_URL}/api/tags", timeout=2).ok
    except Exception:
        return False


def _provider_order(provider: str | None, language: str = "English") -> list[str]:
    """Providers to try, in order. "auto" tries both free ones, so one being down never stops you."""
    provider = (provider or config.SCRIPT_PROVIDER or "auto")
    provider = config.SCRIPT_PROVIDERS.get(provider, provider).lower()  # accept UI labels too
    if provider != "auto":
        return [provider]
    local = ["ollama"] if _ollama_running() else []
    # small local models write poor Hindi/Spanish/...; the cloud model is much better at other languages
    return local + ["pollinations"] if language == "English" else ["pollinations"] + local


def _chat_json(system_prompt: str, user_prompt: str, provider: str | None = None, language: str = "English") -> str:
    """Try each provider in turn and return the first raw reply (expected to be JSON)."""
    order = _provider_order(provider, language)
    last_err = None
    for p in order:
        try:
            return _chat_once(system_prompt, user_prompt, p)
        except Exception as e:
            last_err = e
            if len(order) > 1:
                print(f"    ⚠️ {p} failed ({e}) — trying the next free script writer...")
    raise last_err


def _chat_once(system_prompt: str, user_prompt: str, provider: str) -> str:
    messages = [{"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}]
    print(f"  ✍️  Writing script with: {provider}")

    if provider == "ollama":
        if not _ollama_running():
            raise RuntimeError(
                "Ollama is not running. Install it from https://ollama.com, then run:\n"
                f"  ollama pull {config.OLLAMA_MODEL}\n"
                "…or pick the 'Pollinations' script writer (no install needed).")
        res = requests.post(f"{config.OLLAMA_BASE_URL}/v1/chat/completions", timeout=600, json={
            "model": config.OLLAMA_MODEL, "messages": messages, "temperature": 0.7,
            "response_format": {"type": "json_object"}})
        if res.status_code == 404:
            raise RuntimeError(f"Ollama model '{config.OLLAMA_MODEL}' not found. Run: ollama pull {config.OLLAMA_MODEL}")
        res.raise_for_status()
        return res.json()["choices"][0]["message"]["content"]

    if provider == "pollinations":
        headers = {"Content-Type": "application/json"}
        if config.POLLINATIONS_API_KEY:
            headers["Authorization"] = f"Bearer {config.POLLINATIONS_API_KEY}"
        last_err = None
        for attempt in range(4):
            try:
                res = requests.post(config.POLLINATIONS_TEXT_URL, headers=headers, timeout=180, json={
                    "model": config.POLLINATIONS_TEXT_MODEL, "messages": messages,
                    "response_format": {"type": "json_object"}})
                if res.status_code in (402, 429, 503):
                    raise RuntimeError(f"busy ({res.status_code})")
                res.raise_for_status()
                return res.json()["choices"][0]["message"]["content"]
            except Exception as e:
                last_err = e
                print(f"    ⏳ Pollinations {e} — retrying in {15 * (attempt + 1)}s...")
                time.sleep(15 * (attempt + 1))
        raise RuntimeError(f"Pollinations text failed: {last_err}. Try again, or install Ollama for offline use.")

    if provider == "openai":
        if not config.OPENAI_API_KEY:
            raise RuntimeError("OpenAI selected but OPENAI_API_KEY is empty in .env — or pick a Free script writer.")
        import openai
        client = openai.OpenAI(api_key=config.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=config.CONTENT_MODEL, messages=messages, temperature=0.7,
            response_format={"type": "json_object"})
        return response.choices[0].message.content

    raise ValueError(f"Unknown script provider: {provider}")


def _parse_json(raw: str) -> dict:
    """Parse JSON even when a small model wraps it in ``` fences or extra words."""
    raw = (raw or "").strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end > start:
            return json.loads(raw[start:end + 1])
        raise ValueError(f"The AI did not return valid JSON. First 200 chars: {raw[:200]}")


def generate_content(topic: str, target_duration_seconds: float = 60, voice_style: str = "Standard Narrative",
                     provider: str | None = None, language: str = "English") -> list[dict]:
    """
    Ask OpenAI to create a video script that fits a target duration and voice style.
    Calculates exact word counts to ensure the speech fills the time.
    """
    
    # 1. Fetch Pacing Profile
    profile = config.VOICE_PROFILES.get(voice_style, config.VOICE_PROFILES["Standard Narrative"])
    wpm = profile["wpm"]
    
    # 2. Perform Web Research (Search for latest facts)
    research_context = research_topic(topic) if config.WEB_RESEARCH else "Rely on general knowledge."
    
    # 3. Precise Word Count Calculation
    # total_words = (seconds / 60) * wpm
    total_words_target = int((target_duration_seconds / 60) * wpm)
    
    # 4. Calculate recommended section count
    # Aim for roughly one section every 15-20 seconds to keep visuals dynamic
    rec_sections = max(1, min(20, int(target_duration_seconds / 15)))
    if rec_sections < 3 and target_duration_seconds >= 30:
        rec_sections = 3

    system_prompt = f"""You are an expert educational video scriptwriter.
Your task is to analyze a topic and produce a structured video outline that fits exactly into a target duration.

SEARCH RESULTS (REAL-TIME CONTEXT):
{research_context}

STRICT INSTRUCTIONS: 
You MUST use the REAL-TIME CONTEXT provided above to ensure your script is accurate and contains specific facts (model names, dates, specs, prices). 
If the topic is about a 'latest' event or future date like 2026, use the context to avoid generic filler.

TARGET TOTAL DURATION: {target_duration_seconds} seconds.
TOTAL WORD COUNT REQUIREMENT: Exactly ~{total_words_target} words across ALL sections combined.
IMAGE QUALITY: High Detail.

STRICT RULES:
1. WORD COUNT: If you provide too few words, the video will have awkward silences. You MUST ensure the combined 'narration' text is approximately {total_words_target} words total.
2. SECTIONS: 
   - You MUST generate exactly {rec_sections} sections for this {target_duration_seconds}s duration.
   - Each section must have a 'narration' block.
3. OUTPUT FORMAT: Response MUST be valid JSON only.

Structure:
{{
  "sections": [
    {{
      "section_number": 1,
      "title": "...",
      "narration": "...", 
      "image_prompt": "...",
      "photo_keywords": "2-4 simple words for a stock photo search, e.g. 'pyramids desert'",
      "estimated_words": 15
    }}
  ]
}}

The tone should match the style: {voice_style}.
LANGUAGE: Write every 'narration' and 'title' in {language}{" (use the native script, e.g. Devanagari for Hindi)" if language != "English" else ""}. Keep 'image_prompt' and 'photo_keywords' in English.
"""

    user_prompt = (
        f"Topic: {topic}\n\n"
        f"Generate a {target_duration_seconds} second video outline based on the Research Results provided in the system prompt. "
        f"Ensure the summed 'narration' word count is at least {total_words_target} words."
    )

    raw = _chat_json(system_prompt, user_prompt, provider, language)
    data = _parse_json(raw)

    sections = data.get("sections", [])
    if not sections:
        if "section_number" in data: sections = [data]
        else: raise ValueError("Invalid GPT response format.")

    clean = []
    for i, sec in enumerate(sections, start=1):
        if not isinstance(sec, dict) or not str(sec.get("narration", "")).strip():
            continue
        sec["section_number"] = i
        sec.setdefault("title", f"Part {i}")
        sec.setdefault("image_prompt", f"{topic}, {sec['title']}")
        sec.setdefault("photo_keywords", topic)
        clean.append(sec)
    if not clean:
        raise ValueError("The AI returned no usable sections. Please try again.")
    sections = clean

    actual_words = sum(len(s.get("narration", "").split()) for s in sections)  # approx. for CJK
    print(f"  ✓ Produced {len(sections)} sections ({actual_words} words total).")
    
    return sections

if __name__ == "__main__":
    # Test script generation independently
    try:
        results = generate_content("The history of AI in 60 seconds", target_duration_seconds=30)
        import json
        print(json.dumps(results, indent=2))
    except Exception as e:
        print(f"Error generating content: {e}")