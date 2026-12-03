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
    ("scene_evening_colic.jpg", [("evening", 8), ("lamp", 7), ("night", 7), ("dim", 5), ("bedside", 5), ("late-afternoon", 5), ("18h", 5)]),
    ("scene_dad_bottle_feed.jpg", [("father", 6), ("dad", 6), ("husband", 6), ("bottle", 5), ("45-degree", 6), ("armchair", 4)]),
    ("scene_dad_cradle.jpg", [("father", 8), ("dad", 8), ("husband", 8), ("burp", 2), ("upright", 2)]),
    ("scene_mom_bottle_prep.jpg", [("bottle", 7), ("formula", 7), ("kitchen", 7), ("counter", 6), ("swirl", 6), ("scoop", 6), ("drying", 6), ("nipple", 6), ("spoon", 5), ("breakfast", 5), ("meal", 5), ("unboxing", 5), ("desk", 4), ("shelf", 4), ("notepad", 4)]),
    ("scene_tummy_massage.jpg", [("massage", 8), ("tummy", 6), ("bicycle", 8), ("legs", 6), ("kicking", 6), ("diaper", 6), ("changing", 6), ("bath", 6), ("towel", 4), ("quilt", 3)]),
    ("scene_mom_grandma.jpg", [("grandmother", 10), ("mother-in-law", 10), ("harmonious", 5)]),
    ("scene_baby_tummy_time.jpg", [("tummy time", 9), ("playmat", 8), ("lifting head", 8), ("high chair", 8), ("puree", 8), ("clapping", 6), ("7-month", 5), ("6-month", 4)]),
    ("scene_baby_crib_sleep.jpg", [("crib", 8), ("bassinet", 8), ("sleeping", 6), ("sleep sack", 8), ("swaddle", 7), ("mattress", 6), ("stirring", 6), ("yawn", 5), ("eyes closed", 6)]),
    ("scene_mom_burp_shoulder.jpg", [("burp", 7), ("shoulder", 7), ("patting", 6), ("muslin", 5), ("gauze", 5), ("wiping", 6), ("upright", 4), ("chest", 3)]),
    ("scene_mom_cradle_morning.jpg", [("mother", 3), ("cradling", 5), ("nursing", 6), ("hugging", 6), ("sofa", 4), ("bed", 3), ("morning", 2), ("window", 2)]),
]

DAD_SCENES = {"scene_dad_cradle.jpg", "scene_dad_bottle_feed.jpg"}
GRANDMA_SCENES = {"scene_mom_grandma.jpg"}
SOLO_BABY_SCENES = {"scene_baby_crib_sleep.jpg", "scene_baby_tummy_time.jpg"}
MOM_SCENES = {
    "scene_mom_cradle_morning.jpg",
    "scene_mom_burp_shoulder.jpg",
    "scene_evening_colic.jpg",
    "scene_mom_bottle_prep.jpg",
    "scene_tummy_massage.jpg",
}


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


def _filter_allowed_scenes(prompt_low: str, all_files: list[Path]) -> list[Path]:
    """Hard Role Gate: NEVER assign a father photo to a mother/breastfeeding prompt or vice versa!"""
    has_dad = any(k in prompt_low for k in ("father", "dad", "husband"))
    has_mom = any(k in prompt_low for k in ("mother", "mom", "wife"))
    has_grandma = any(k in prompt_low for k in ("grandmother", "mother-in-law"))

    if has_grandma:
        allowed = [p for p in all_files if p.name in GRANDMA_SCENES]
        if allowed:
            return allowed
    if has_dad and not has_mom:
        allowed = [p for p in all_files if p.name in DAD_SCENES]
        if allowed:
            return allowed
    if has_mom and not has_dad:
        # Strict: forbid dad & grandma photos for mother-only prompts!
        allowed = [p for p in all_files if p.name not in DAD_SCENES and p.name not in GRANDMA_SCENES]
        if allowed:
            return allowed
    if not has_dad:
        # Solo baby / nursery object prompts must NEVER randomly fall back to dad or grandma!
        allowed = [p for p in all_files if p.name not in DAD_SCENES and p.name not in GRANDMA_SCENES]
        if allowed:
            return allowed
    return all_files


def _select_curated_fallback(
    prompt: str,
    out_path: Path,
    width: int,
    height: int,
    exclude_names: set[str] | None = None,
) -> tuple[Path, str] | None:
    """Pick the best topic-matched & role-verified candid Vietnamese 35mm photo from assets/scenes/."""
    if not SCENES_DIR.exists():
        return None
    excl = exclude_names or set()
    all_files = sorted(p for p in SCENES_DIR.glob("*.jpg") if p.stat().st_size > 15_000)
    if not all_files:
        return None

    low = (prompt or "").lower()
    role_ok = _filter_allowed_scenes(low, all_files)
    available = [p for p in role_ok if p.name not in excl] or role_ok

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
