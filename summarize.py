"""AI editor. Providers: gemini (free tier, testing) or claude (paid, production).
The AI only sees ids/titles/snippets; links, sources and images are attached by code,
so it cannot invent URLs."""
import json
import logging
import os
import re
import time

import requests

import config

log = logging.getLogger("summarize")

SYSTEM = """You are the editor of a daily energy-sector news briefing for energy professionals and the \
general public, covering the world with extra attention to Africa and Nigeria, and with a dedicated \
focus on ESG and sustainability.
Use ONLY the facts in the supplied articles. Do not invent numbers, names or quotes. Plain, factual, \
confident tone, no hype. Return ONLY valid JSON, no markdown fences."""

JSON_ATTEMPTS = 3


def _sections_shape():
    """Builds the JSON example for every section in config.CATEGORIES."""
    parts = []
    for i, c in enumerate(config.CATEGORIES):
        if i == 0:
            parts.append(f'    "{c}": [{{"id": 2, "summary": "1-2 sentences"}}]')
        else:
            parts.append(f'    "{c}": []')
    return ",\n".join(parts)


def build_prompt(articles):
    lines = [f'[{a["id"]}] ({a["source"]} | {a["region"]}) {a["title"]} :: {a["snippet"][:300]}'
             for a in articles]
    return f"""Here are today's articles:

{chr(10).join(lines)}

Return JSON with exactly this shape:
{{
  "overview": "3 sentences: the day's energy picture worldwide",
  "africa_overview": "2 sentences on Africa/Nigeria today (empty string if nothing notable)",
  "top_stories": [{{"id": 1, "headline": "rewritten, max 90 chars", "summary": "2 sentences", "why_it_matters": "1 sentence"}}],
  "sections": {{
{_sections_shape()}
  }}
}}
Rules: exactly {config.TOP_STORIES} top_stories (mix global and at least 1 Africa story if available). \
Each id may appear only once in the whole output. At most {config.MAX_PER_SECTION} items per section. \
Put Africa/Nigeria stories in "Africa" (not elsewhere), even if they are about ESG. \
Put non-African stories about ESG, sustainability, net zero, decarbonisation, carbon markets, \
climate disclosure or sustainable energy in "ESG & Sustainability". \
Skip irrelevant or duplicate items. \
Use only ids from the list. Output strictly valid JSON: double quotes only, no trailing commas, \
and escape any double quote inside a text value."""


def _extract_json(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise json.JSONDecodeError("No JSON object found", text, 0)
    body = text[start:end + 1]
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        # Common model slip: trailing commas before } or ]
        repaired = re.sub(r",\s*([}\]])", r"\1", body)
        return json.loads(repaired)


def _gemini(prompt):
    key, model = os.environ["GEMINI_API_KEY"], os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json",
                                 "maxOutputTokens": 8192}}
    for attempt in range(4):
        r = requests.post(url, headers={"x-goog-api-key": key}, json=body, timeout=120)
        if r.status_code in (429, 500, 503):
            wait = 15 * (attempt + 1)
            log.warning("Gemini %s, retrying in %ss", r.status_code, wait)
            time.sleep(wait)
            continue
        if not r.ok:
            raise RuntimeError(f"Gemini error {r.status_code}: {r.text[:400]}")
        return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
    raise RuntimeError("Gemini kept failing (rate limit?). Try again later or use another model.")


def _claude(prompt):
    import anthropic
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    msg = client.messages.create(model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"),
                                 max_tokens=8000, temperature=0.3, system=SYSTEM,
                                 messages=[{"role": "user", "content": prompt}])
    return "".join(b.text for b in msg.content if b.type == "text")


def list_gemini_models():
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                     params={"pageSize": 200}, timeout=30)
    r.raise_for_status()
    for m in r.json().get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            print(m["name"].replace("models/", ""))


def _ask_ai(articles):
    """Calls the chosen provider and returns parsed JSON, retrying if the JSON is invalid."""
    provider = _gemini if os.getenv("AI_PROVIDER", "gemini").lower() == "gemini" else _claude
    prompt = build_prompt(articles)
    last_error = None
    for attempt in range(1, JSON_ATTEMPTS + 1):
        raw = provider(prompt)
        try:
            return _extract_json(raw)
        except json.JSONDecodeError as e:
            last_error = e
            log.warning("AI returned invalid JSON (attempt %s/%s): %s", attempt, JSON_ATTEMPTS, e)
            time.sleep(3)
    raise RuntimeError(f"AI returned invalid JSON {JSON_ATTEMPTS} times: {last_error}")


def _demo(articles):
    """Offline stand-in so you can test layout + Teams cards with no API key."""
    buckets = {c: [] for c in config.CATEGORIES}
    for a in articles:
        t = a["title"].lower()
        c = ("Africa" if a["region"] == "africa" else
             "ESG & Sustainability" if any(k in t for k in config.ESG_KEYWORDS) else
             "Oil & Gas" if any(k in t for k in ("oil", "gas", "lng", "opec", "crude")) else
             "Power & Renewables" if any(k in t for k in ("solar", "wind", "grid", "power", "nuclear")) else
             "Policy & Markets")
        buckets[c].append(a)
    top = articles[: config.TOP_STORIES]
    used = {a["id"] for a in top}
    return {"overview": "Demo mode: no AI summary was generated.", "africa_overview": "",
            "top_stories": [{"id": a["id"], "headline": a["title"], "summary": a["snippet"][:200],
                             "why_it_matters": "Demo placeholder."} for a in top],
            "sections": {c: [{"id": a["id"], "summary": a["snippet"][:160]}
                             for a in items if a["id"] not in used][: config.MAX_PER_SECTION]
                         for c, items in buckets.items()}}


def summarize(articles, demo=False):
    data = _demo(articles) if demo else _ask_ai(articles)
    by_id = {a["id"]: a for a in articles}
    used = set()

    def attach(item):
        art = by_id.get(item.get("id"))
        if not art or art["id"] in used:
            return None
        used.add(art["id"])
        return {**item, "url": art["url"], "source": art["source"], "image": art.get("image"),
                "published": art["published"], "title": art["title"], "region": art["region"], "feed": art["feed"]}

    top = [x for x in (attach(i) for i in data.get("top_stories", [])) if x][: config.TOP_STORIES]
    sections = {}
    for cat in config.CATEGORIES:
        items = [x for x in (attach(i) for i in data.get("sections", {}).get(cat, [])) if x]
        if items:
            sections[cat] = items[: config.MAX_PER_SECTION]
    return {"overview": data.get("overview", ""), "africa_overview": data.get("africa_overview", ""),
            "top_stories": top, "sections": sections}, by_id