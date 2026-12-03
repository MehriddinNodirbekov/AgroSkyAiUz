"""AI agent (vision) integratsiyasi: rasmni tashqi AI modeliga yuborib, chuqurroq tahlil oladi.

Ikki provayder qo'llanadi (qo'shimcha kutubxona kerak emas, faqat standart urllib):
  anthropic - Claude (https://api.anthropic.com)
  openai    - OpenAI-mos har qanday server: OpenAI, Gemini (OpenAI-compat), OpenRouter, Ollama, vLLM,
              yoki o'zingizning agent serveringiz, masalan  http://192.168.1.50:8000/v1

Muhim: rasm tashqi serverga yuboriladi. Maxfiy dala ma'lumoti bo'lsa, lokal (o'z IP) serverdan foydalaning.
AI xatosi asosiy tahlilni hech qachon to'xtatmaydi: xato bo'lsa {"error": ...} qaytadi."""
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import cv2

PROVIDERS = ("anthropic", "openai")
DEFAULTS = {
    "anthropic": {"base_url": "https://api.anthropic.com", "model": "claude-sonnet-5-5"},
    "openai": {"base_url": "https://api.openai.com/v1", "model": "gpt-4o"},
}
ENV_KEYS = {"anthropic": ("AGROSKY_AI_KEY", "ANTHROPIC_API_KEY"), "openai": ("AGROSKY_AI_KEY", "OPENAI_API_KEY")}
KEYS = ("suvsizlik", "quruq_tuproq", "begona_ot", "muammosiz", "sifatsiz")  # problems.CATS bilan bir xil
LANG_NAME = {"uz": "Uzbek (Latin script)", "ru": "Russian", "en": "English"}


@dataclass
class AISettings:
    enabled: bool = False
    provider: str = "anthropic"
    base_url: str = ""          # bo'sh bo'lsa provayderning standart manzili
    api_key: str = ""           # bo'sh bo'lsa muhit o'zgaruvchisidan olinadi
    model: str = ""             # bo'sh bo'lsa standart model
    scope: str = "flagged"      # "flagged" - faqat muammo/shubhali kadrlar, "all" - hamma kadr
    max_frames: int = 30        # bitta ishga tushirishda AI ga yuboriladigan kadrlar chegarasi (xarajat nazorati)
    override: bool = False      # AI aniq ishonch bilan aytsa, saralashni AI hukmi bo'yicha qilish
    min_conf: float = 0.6       # override uchun minimal ishonch
    max_side: int = 1280        # AI ga yuboriladigan rasm o'lchami
    timeout: int = 60

    def resolved(self):
        p = self.provider if self.provider in PROVIDERS else "anthropic"
        key = self.api_key
        if not key:
            for name in ENV_KEYS[p]:
                key = os.environ.get(name, "")
                if key:
                    break
        return (p, (self.base_url or os.environ.get("AGROSKY_AI_URL") or DEFAULTS[p]["base_url"]).rstrip("/"),
                key, self.model or os.environ.get("AGROSKY_AI_MODEL") or DEFAULTS[p]["model"])

    def ready(self):
        p, url, key, _m = self.resolved()
        # o'z serveringiz (Ollama va h.k.) kalitsiz ishlashi mumkin, faqat rasmiy API kalit talab qiladi
        local = not url.startswith("https://api.")
        return bool(self.enabled and url and (key or local))


# ---------------------------------------------------------------- saqlash
def settings_path():
    return Path(os.environ.get("CROP_MONITOR_HOME", str(Path.home() / "AgroSkyAI"))) / "ai_settings.json"


def load_settings():
    s = AISettings()
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
        names = {f.name for f in fields(AISettings)}
        for k, v in data.items():
            if k in names:
                setattr(s, k, v)
    except Exception:
        pass
    return s


def save_settings(s: AISettings, keep_key=True):
    d = asdict(s)
    if not keep_key:
        d["api_key"] = ""
    p = settings_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")
    try:
        os.chmod(p, 0o600)  # kalit boshqa foydalanuvchilarga o'qilmasin (Windows'da e'tiborsiz qoldiriladi)
    except Exception:
        pass


# ---------------------------------------------------------------- so'rov
def _prompt(local, lang):
    ctx = ""
    if local:
        ctx = (f"\nA simple colour-based heuristic found: primary={local.get('primary')}, "
               f"water-stress {local.get('suvsizlik_pct')}%, dry-soil {local.get('quruq_tuproq_pct')}%, "
               f"weeds {local.get('begona_ot_pct')}%, green {local.get('green_pct')}%. "
               "It is often wrong (shadows, crop type, growth stage); judge the image yourself.")
    return (
        "You are an agronomy assistant analysing one aerial (drone/satellite) or field photo of crops."
        f"{ctx}\n\nReply with ONE JSON object and nothing else, with these keys:\n"
        f'  "primary": one of {list(KEYS)}  (suvsizlik = water stress / yellowing or wilting plants; '
        "quruq_tuproq = large areas of bare dry soil; begona_ot = weeds / non-crop vegetation patches; "
        "muammosiz = healthy; sifatsiz = image unusable: blurry, dark, no crop),\n"
        '  "confidence": number 0..1,\n'
        '  "crop": short crop name or "unknown",\n'
        '  "growth_stage": short text or "unknown",\n'
        '  "issues": list of up to 4 objects {"name": str, "severity": "low|mid|high", "evidence": str} '
        "(may include disease, pests, nutrient deficiency, lodging, flooding that the keys above do not cover),\n"
        '  "summary": 1-2 sentences,\n'
        '  "advice": 1-2 practical sentences for the farmer.\n'
        f"Write all text values in {LANG_NAME.get(lang, 'English')}. Be honest about uncertainty; "
        "do not invent problems you cannot see. A photo alone cannot confirm a disease: say 'possible'."
    )


def _encode(bgr, max_side):
    h, w = bgr.shape[:2]
    s = max_side / max(h, w)
    if s < 1:
        bgr = cv2.resize(bgr, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if not ok:
        raise ValueError("image encode failed")
    return base64.b64encode(buf.tobytes()).decode()


def _post(url, headers, body, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            last = RuntimeError(f"HTTP {e.code}: {detail}")
            if e.code not in (429, 500, 502, 503, 529):
                break
        except Exception as e:  # tarmoq xatosi, timeout
            last = e
        time.sleep(1.5 * (attempt + 1))
    raise last


def _call(s: AISettings, b64, prompt):
    p, url, key, model = s.resolved()
    if p == "anthropic":
        body = {"model": model, "max_tokens": 900, "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}},
            {"type": "text", "text": prompt}]}]}
        data = _post(f"{url}/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01"}, body, s.timeout)
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    body = {"model": model, "max_tokens": 900, "messages": [{"role": "user", "content": [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]}]}
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    data = _post(f"{url}/chat/completions", headers, body, s.timeout)
    return data["choices"][0]["message"]["content"] or ""


def parse_reply(text):
    """Model javobidan JSON ajratadi (```json bloklari yoki atrofdagi matn bo'lsa ham)."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise ValueError("AI javobida JSON topilmadi")
    d = json.loads(m.group(0))
    primary = d.get("primary") if d.get("primary") in KEYS else None
    try:
        conf = max(0.0, min(1.0, float(d.get("confidence", 0))))
    except (TypeError, ValueError):
        conf = 0.0
    issues = [{"name": str(i.get("name", ""))[:80], "severity": str(i.get("severity", ""))[:8],
               "evidence": str(i.get("evidence", ""))[:200]}
              for i in (d.get("issues") or []) if isinstance(i, dict)][:4]
    return {"primary": primary, "confidence": round(conf, 2), "crop": str(d.get("crop", ""))[:60],
            "growth_stage": str(d.get("growth_stage", ""))[:60], "issues": issues,
            "summary": str(d.get("summary", ""))[:500], "advice": str(d.get("advice", ""))[:500]}


def analyze_image(bgr, s: AISettings, local=None, lang="uz"):
    """Rasmni AI ga yuboradi. Muvaffaqiyatda parse_reply() natijasi, aks holda {"error": matn}."""
    try:
        return parse_reply(_call(s, _encode(bgr, s.max_side), _prompt(local, lang)))
    except Exception as e:
        return {"error": str(e)[:300]}


def test_connection(s: AISettings):
    """Ulanishni kichik sinov rasmi bilan tekshiradi. (ok, xabar)."""
    import numpy as np
    img = np.zeros((64, 64, 3), np.uint8)
    img[:, :] = (40, 160, 60)
    r = analyze_image(img, s, None, "en")
    if "error" in r:
        return False, r["error"]
    return True, f"OK ({s.resolved()[3]})"


def flatten(ai):
    """CSV/JSON qatori uchun tekis maydonlar (har doim bir xil kalitlar)."""
    ai = ai or {}
    return {"ai_primary": ai.get("primary") or "", "ai_confidence": ai.get("confidence", ""),
            "ai_crop": ai.get("crop", ""), "ai_stage": ai.get("growth_stage", ""),
            "ai_issues": "; ".join(f"{i['name']} ({i['severity']})" for i in ai.get("issues", [])),
            "ai_summary": ai.get("summary", ""), "ai_advice": ai.get("advice", ""),
            "ai_error": ai.get("error", "")}
