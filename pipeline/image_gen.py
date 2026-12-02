# -*- coding: utf-8 -*-
"""Cloud-ready Candid 35mm Daylight 9:16 Photography Generator.

Zero-Watermark & Zero-Plastic-AI Guarantee:
  1. Primary: Cloudflare Workers AI `@cf/leonardo/lucid-origin` (576x1024, steps=6 — neuron-efficient, zero watermark, authentic 35mm look) -> fallback `@cf/black-forest-labs/flux-1-schnell` (steps=4).
  2. Unbreakable Offline/Quota-Safe Fallback: Visually-verified curated gallery of real-style 35mm candid Vietnamese Mẹ & Bé home photographs bundled in `assets/scenes/`, smartly matched to topic keywords with subtle organic crop/framing variation (NEVER uses watermarked Pollinations!).
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

from .config import ASSETS_DIR

LOCAL_CF_CREDS = Path.home() / ".gemini" / "config" / "cloudflare" / "credentials.json"
SCENES_DIR = ASSETS_DIR / "scenes"

SCENE_KEYWORDS: list[tuple[str, list[tuple[str, int]]]] = [
    ("scene_evening_colic.jpg", [("evening", 5), ("lamp", 5), ("night", 5), ("dim", 4), ("bedside", 4), ("late-afternoon", 4), ("18h", 4)]),
    ("scene_dad_bottle_feed.jpg", [("father", 4), ("dad", 4), ("husband", 4), ("bottle", 4), ("45-degree", 5), ("armchair", 3)]),
    ("scene_dad_cradle.jpg", [("father", 5), ("dad", 5), ("husband", 5), ("upright", 2), ("cradling", 2)]),
    ("scene_mom_bottle_prep.jpg", [("bottle", 5), ("formula", 5), ("kitchen", 5), ("counter", 4), ("swirl", 4), ("scoop", 4), ("drying", 4), ("nipple", 4), ("spoon", 4), ("breakfast", 4), ("meal", 4)]),
    ("scene_tummy_massage.jpg", [("massage", 5), ("tummy", 4), ("bicycle", 5), ("legs", 4), ("kicking", 4), ("diaper", 4), ("changing", 4), ("bath", 4), ("towel", 3), ("quilt", 2)]),
    ("scene_mom_grandma.jpg", [("grandmother", 6), ("mother-in-law", 6), ("family", 4), ("harmonious", 4)]),
    ("scene_baby_tummy_time.jpg", [("tummy time", 6), ("playmat", 5), ("lifting head", 5), ("high chair", 5), ("puree", 5), ("clapping", 4), ("7-month", 4), ("6-month", 3)]),
    ("scene_baby_crib_sleep.jpg", [("crib", 5), ("bassinet", 5), ("sleeping", 4), ("sleep sack", 5), ("swaddle", 5), ("mattress", 4), ("stirring", 4), ("yawn", 4), ("eyes closed", 4)]),
    ("scene_mom_burp_shoulder.jpg", [("burp", 5), ("shoulder", 5), ("patting", 4), ("muslin", 4), ("gauze", 4), ("back", 2), ("wiping", 4)]),
    ("scene_mom_cradle_morning.jpg", [("cradling", 1), ("nursing", 2), ("hugging", 2), ("sofa", 1)]),
]


def _load_cloudflare_creds() -> tuple[str, str]:
    acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if acct and tok:
        return acct, tok
    if LOCAL_CF_CREDS.exists():
        try:
            cfg = json.loads(LOCAL_CF_CREDS.read_text(encoding="utf-8"))
            return cfg.get("account_id", "").strip(), cfg.get("api_token", "").strip()
        except Exception:
            pass
    return "", ""


def _enrich_anti_ai_prompt(raw_prompt: str) -> str:
    p = re.sub(r"\s+", " ", (raw_prompt or "").strip())
    if "lower" not in p.lower():
        p += ", subject positioned cleanly in the lower 58 percent of the vertical frame, completely clean empty pale cream plaster wall filling the entire upper 42 percent of frame"
    if "film grain" not in p.lower():
        p += ", candid 35mm documentary photography, authentic natural skin texture, natural daylight, subtle film grain"
    if "zero text" not in p.lower() and "no text" not in p.lower():
        p += ", borderless full-bleed photograph, strictly zero text, no words, no letters, no watermark"
    return p[:720]


def _validate_and_save(raw_bytes: bytes, out_path: Path, width: int, height: int) -> Path | None:
    try:
        im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        if im.width < 320 or im.height < 320:
            return None
        if all(lo == hi for lo, hi in im.getextrema()):
            return None
        if im.size != (width, height):
            im = ImageOps.fit(im, (width, height), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        im.save(out_path, format="JPEG", quality=92)
        return out_path
    except Exception:
        return None


def _select_curated_fallback(
    prompt: str,
    out_path: Path,
    width: int,
    height: int,
    exclude_names: set[str] | None = None,
) -> tuple[Path, str] | None:
    """Pick the best topic-matched verified candid Vietnamese 35mm photo from assets/scenes/ (zero watermark!)."""
    if not SCENES_DIR.exists():
        return None
    excl = exclude_names or set()
    available = sorted(p for p in SCENES_DIR.glob("*.jpg") if p.stat().st_size > 15_000 and p.name not in excl)
    if not available:
        available = sorted(p for p in SCENES_DIR.glob("*.jpg") if p.stat().st_size > 15_000)
    if not available:
        return None

    low = (prompt or "").lower()
    h_int = int(hashlib.md5(low.encode("utf-8")).hexdigest()[:8], 16)
    avail_map = {p.name: p for p in available}

    best_score = -1
    candidates: list[Path] = []
    for fname, kw_weights in SCENE_KEYWORDS:
        if fname not in avail_map:
            continue
        sc = sum(wt for kw, wt in kw_weights if kw in low)
        if sc > best_score:
            best_score = sc
            candidates = [avail_map[fname]]
        elif sc == best_score:
            candidates.append(avail_map[fname])

    chosen = candidates[h_int % len(candidates)] if candidates and best_score > 0 else available[h_int % len(available)]
    im = Image.open(chosen).convert("RGB").resize((width, height), Image.Resampling.LANCZOS)

    # Subtle deterministic framing/color-warmth nuance so fallback shots still feel unique per video
    if (h_int % 2) == 1:
        im = ImageOps.mirror(im)
    crop_pad = 16 + (h_int % 22)
    im = im.crop((crop_pad, crop_pad // 2, width - crop_pad, height - crop_pad)).resize((width, height), Image.Resampling.LANCZOS)
    sat = 0.96 + ((h_int >> 4) % 9) * 0.01
    im = ImageEnhance.Color(im).enhance(sat)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="JPEG", quality=92)
    print(f"[image_gen] OK (curated 35mm gallery: {chosen.name}, score={best_score}): {out_path.name}")
    return out_path, chosen.name


def generate_candid_photo(
    prompt: str,
    out_path: Path,
    width: int = 1080,
    height: int = 1920,
    exclude_names: set[str] | None = None,
) -> tuple[Path, str]:
    """Generate a vertical 9:16 candid 35mm daylight Vietnamese home photo (Cloudflare AI -> Verified Gallery)."""
    if out_path.exists() and out_path.stat().st_size > 20_000:
        return out_path, ""

    full_prompt = _enrich_anti_ai_prompt(prompt)
    acct, tok = _load_cloudflare_creds()

    # 1. Primary: Cloudflare Workers AI (neuron-efficient 576x1024 steps=6 -> zero watermark, ultra-real 35mm!)
    if acct and tok:
        cf_models = [
            ("@cf/leonardo/lucid-origin", {"prompt": full_prompt, "width": 576, "height": 1024, "steps": 6}),
            ("@cf/black-forest-labs/flux-1-schnell", {"prompt": full_prompt, "steps": 4}),
        ]
        for model, payload in cf_models:
            try:
                url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{model}"
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=55) as resp:
                    ctype = resp.headers.get("Content-Type", "")
                    raw = resp.read()
                if "json" in ctype:
                    j = json.loads(raw.decode("utf-8"))
                    b64 = (j.get("result") or {}).get("image")
                    raw = base64.b64decode(b64) if b64 else b""
                saved = _validate_and_save(raw, out_path, width, height)
                if saved:
                    print(f"[image_gen] OK (Cloudflare {model.split('/')[-1]}): {out_path.name}")
                    return saved, ""
            except Exception as exc:
                msg = str(exc)[:140]
                print(f"[image_gen] CF AI {model.split('/')[-1]} skipped: {msg}")
                if "429" in msg:
                    break  # Daily free neurons exhausted -> jump directly to curated 35mm gallery!
                time.sleep(1.0)

    # 2. Unbreakable Watermark-Free Fallback: Verified Curated 35mm Vietnamese Mẹ & Bé Gallery
    fb = _select_curated_fallback(prompt, out_path, width, height, exclude_names=exclude_names)
    if fb:
        return fb

    raise RuntimeError(f"Không thể tạo hoặc tìm ảnh dự phòng cho prompt: {full_prompt[:100]}")
