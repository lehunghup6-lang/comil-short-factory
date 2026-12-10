# -*- coding: utf-8 -*-
"""8-Criteria AI Vision Quality Judge for Comil Short Photo Bank (Both AI-Generated & Online Stock).

Evaluates EVERY candidate photo (individually or in numbered grids) across 8 strict brand & visual criteria
using Gemini Multimodal Vision (`GEMINI_API_KEYS` pool with automatic key & model rotation):

  Hard-Fail Gates (ANY violation -> instant REJECT regardless of score!):
    1. `zero_men`         : Strictly ZERO men, fathers, husbands, beards, or male hands holding baby.
    2. `asian_or_no_face` : Strictly East/Southeast Asian people ONLY (Vietnamese/Japanese/Korean/Chinese) OR
                            faceless/universal baby & nursery detail shots (feet, hands, bottles, crib, flatlay,
                            back-of-head). ZERO Caucasian/Western/European/blonde/blue-eyed/African/Middle-Eastern faces!
    3. `anatomy_realism`  : Realistic human anatomy (5 fingers, natural eyes/faces, ZERO plastic/waxy AI look).
    4. `clean_props`      : ZERO text/words/newspapers/watermarks/logos, ZERO competitor formula tins,
                            ZERO sunglasses, holiday props (Christmas/Halloween), visible tattoos, hospital tubes.

  Scored Dimensions (Total 100 pts — MUST score >= 82/100 to enter catalog!):
    4. `top_safe_zone`         (20 pts): Upper 38% open/calm so TikTok Q&A sticker never covers eyes/face.
    5. `vn_cultural_fit`       (20 pts): Relatable modern Vietnamese/Asian home or universal baby/nursery vibe.
    6. `composition_diversity` (20 pts): Intentional framing & tags (`shot_type`, `palette`) for anti-repetition.
    7. `lighting_sharpness`    (20 pts): Crisp focus, balanced natural exposure, rich natural color (no B&W/blur).
    8. `emotional_warmth`      (20 pts): Tender, trustworthy, clean Mother & Baby editorial feeling.
"""
from __future__ import annotations

import base64
import io
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

from .config import FONTS_DIR

LOCAL_GEMINI_SCRIPTS = Path.home() / ".gemini" / "config" / "skills" / "gemini-api-keys" / "scripts"
LOCAL_KEY_IDS = ["key_10", "key_09", "key_03", "key_04", "key_02"]
VISION_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
]

VALID_SHOT_TYPES = {"macro_detail", "overhead_flatlay", "over_shoulder", "portrait_lower", "wide_room", "outdoor_candid"}
VALID_PALETTES = {"cool_white", "green_outdoor", "pastel_mint", "sage_linen", "gray_modern", "warm_daylight", "evening_lamp", "soft_pink"}

PASS_THRESHOLD_SCORE = 82


def load_gemini_vision_keys() -> list[tuple[str, str]]:
    """Load rotating Gemini API keys from GitHub Secrets (`GEMINI_API_KEYS`) or local global vault."""
    pairs: list[tuple[str, str]] = []
    raw_pool = os.environ.get("GEMINI_API_KEYS", "").strip()
    if raw_pool:
        for i, k in enumerate([x.strip() for x in raw_pool.split(",") if x.strip()], start=1):
            pairs.append((f"secret_{i}", k))
    single = os.environ.get("GEMINI_API_KEY", "").strip()
    if single and all(k != single for _, k in pairs):
        pairs.append(("env_single", single))

    if len(pairs) <= 1 and LOCAL_GEMINI_SCRIPTS.exists():
        if str(LOCAL_GEMINI_SCRIPTS) not in sys.path:
            sys.path.insert(0, str(LOCAL_GEMINI_SCRIPTS))
        try:
            from gemini_keys import get_key  # type: ignore

            for kid in LOCAL_KEY_IDS:
                try:
                    val = get_key(kid)
                    if val and all(k != val for _, k in pairs):
                        pairs.append((kid, val))
                except Exception:
                    continue
        except Exception:
            pass
    return pairs


def _prepare_single_audit_jpeg(im: Image.Image) -> bytes:
    """Resize to crisp 540x960 and draw a subtle red horizontal line at Y=36% so Vision sees exact sticker zone."""
    fit = ImageOps.fit(im.convert("RGB"), (540, 960), method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))
    d = ImageDraw.Draw(fit)
    gy = int(960 * 0.36)
    d.line([(0, gy), (540, gy)], fill=(255, 50, 80), width=2)
    buf = io.BytesIO()
    fit.save(buf, format="JPEG", quality=86)
    return buf.getvalue()


def _prepare_grid_audit_jpeg(images: list[Image.Image]) -> bytes:
    """Pack up to 6 photos into a clean numbered 3x2 grid (high-res enough to inspect hands/fingers/text!)."""
    cols = 3
    rows = (len(images) + cols - 1) // cols
    tw, th, pad = 320, 560, 14
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (236, 238, 242))
    d = ImageDraw.Draw(sheet)
    font_p = FONTS_DIR / "BeVietnamPro_Black.ttf"
    font = ImageFont.truetype(str(font_p), 30) if font_p.exists() else ImageFont.load_default()
    for idx, im in enumerate(images):
        rr, cc = idx // cols, idx % cols
        x = pad + cc * (tw + pad)
        y = pad + rr * (th + pad)
        fit = ImageOps.fit(im.convert("RGB"), (tw, th), method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))
        sheet.paste(fit, (x, y))
        gy = y + int(th * 0.36)
        d.line([(x, gy), (x + tw, gy)], fill=(255, 50, 80), width=2)
        d.rounded_rectangle([x + 8, y + 8, x + 76, y + 50], radius=9, fill=(20, 22, 28))
        d.text((x + 16, y + 10), f"#{idx+1}", fill=(255, 240, 110), font=font)
    buf = io.BytesIO()
    sheet.save(buf, format="JPEG", quality=86)
    return buf.getvalue()


def _call_gemini_vision_json(prompt: str, jpeg_bytes: bytes, key_offset: int = 0) -> Any | None:
    keys = load_gemini_vision_keys()
    if not keys:
        print("[photo_judge] WARN: Không có GEMINI_API_KEYS để chạy AI Vision Judge!")
        return None
    b64 = base64.b64encode(jpeg_bytes).decode("ascii")
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    ordered_keys = keys[key_offset % len(keys) :] + keys[: key_offset % len(keys)]
    for model in VISION_MODELS:
        for k_id, k_val in ordered_keys:
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={k_val}",
                    json=payload,
                    timeout=26,
                )
                if r.status_code == 200:
                    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return json.loads(txt)
                if r.status_code in (429, 503):
                    print(f"[photo_judge] {model} ({k_id}) HTTP {r.status_code} -> rotating...")
                    time.sleep(0.6)
                    continue
                print(f"[photo_judge] {model} ({k_id}) HTTP {r.status_code}: {r.text[:90]}")
            except Exception as exc:
                print(f"[photo_judge] {model} ({k_id}) err: {str(exc)[:80]}")
                time.sleep(0.5)
    return None


def _normalize_verdict(raw: dict[str, Any]) -> dict[str, Any]:
    """Enforce deterministic Python gate on top of Gemini Vision's 8-criteria scorecard."""
    zero_men = bool(raw.get("zero_men", False))
    asian_or_no_face = bool(raw.get("asian_or_no_face", False))
    fully_clothed = bool(raw.get("fully_clothed_child_safety", False))
    anatomy_ok = bool(raw.get("anatomy_realism", False))
    clean_props = bool(raw.get("clean_props", False))

    s_top = max(0, min(20, int(raw.get("top_safe_zone_score", 0))))
    s_vn = max(0, min(20, int(raw.get("vn_cultural_fit_score", 0))))
    s_div = max(0, min(20, int(raw.get("composition_diversity_score", 0))))
    s_lit = max(0, min(20, int(raw.get("lighting_sharpness_score", 0))))
    s_warm = max(0, min(20, int(raw.get("emotional_warmth_score", 0))))
    total = s_top + s_vn + s_div + s_lit + s_warm

    hard_fails: list[str] = []
    if not zero_men:
        hard_fails.append("has_man_or_dad")
    if not asian_or_no_face:
        hard_fails.append("non_asian_face")
    if not fully_clothed:
        hard_fails.append("bare_skin_child_safety")
    if not anatomy_ok:
        hard_fails.append("bad_anatomy_or_plastic_ai")
    if not clean_props:
        hard_fails.append("text_watermark_or_offbrand_prop")
    if s_top < 15:
        hard_fails.append("top_sticker_blocks_face")
    if s_vn < 15:
        hard_fails.append("low_asian_cultural_fit")
    if s_lit < 13:
        hard_fails.append("poor_lighting_or_blurry")

    passed = (len(hard_fails) == 0) and (total >= PASS_THRESHOLD_SCORE)
    shot = str(raw.get("shot_type", "portrait_lower")).strip().lower()
    if shot not in VALID_SHOT_TYPES:
        shot = "portrait_lower"
    pal = str(raw.get("palette", "warm_daylight")).strip().lower()
    if pal not in VALID_PALETTES:
        pal = "warm_daylight"

    return {
        "passed": passed,
        "total_score": total,
        "score_10": max(1, min(10, int(round(total / 10.0)))),
        "hard_fails": hard_fails,
        "top_clean": bool(raw.get("top_clean", s_top >= 16)),
        "shot_type": shot,
        "palette": pal,
        "scores": {
            "top_safe_zone": s_top,
            "vn_cultural_fit": s_vn,
            "composition_diversity": s_div,
            "lighting_sharpness": s_lit,
            "emotional_warmth": s_warm,
        },
        "reason": str(raw.get("reason", ""))[:90],
    }


def judge_single_photo(im: Image.Image, expected_topic: str = "", is_ai_generated: bool = False, key_offset: int = 0) -> dict[str, Any]:
    """Run full 8-criteria AI Vision evaluation on 1 candidate photo (ideal for freshly AI-generated images!)."""
    jpeg_bytes = _prepare_single_audit_jpeg(im)
    ai_note = (
        "This image was AI-GENERATED: be EXTRA strict on fingers (must be 5 natural fingers, no fused/extra digits), "
        "baby limbs, bottle geometry, and waxy/plastic skin!"
        if is_ai_generated
        else "This is an online stock photo: check strictly for men, text/newspapers, competitor cans, tattoos, or ethnic mismatch."
    )
    prompt = (
        f"You are a Strict Visual Quality Director for COMIL Vietnam (Mother & Baby 9:16 TikTok/Reels brand).\n"
        f"Topic context: '{expected_topic}'. {ai_note}\n"
        f"Note the red horizontal line at Y=36%: our white TikTok question sticker sits ABOVE this line.\n\n"
        f"Evaluate ALL strict gates & criteria honestly:\n"
        f"1. `zero_men` (bool): true ONLY if ZERO men, fathers, husbands, beards, or male arms appear.\n"
        f"2. `asian_or_no_face` (bool): STRICT! true ONLY IF: (a) ALL visible people/mothers/babies are clearly East or Southeast Asian (Vietnamese, Chinese, Japanese, Korean — dark/black hair, Asian facial features), OR (b) NO identifiable face is shown (clothed baby hands, baby socks/booties, milk bottle, nursery crib, folded baby clothes, plush toys). Set FALSE immediately if ANY Caucasian/White/European/Western/blonde/blue-eyed/Hispanic/African/South-Asian/Middle-Eastern face is visible!\n"
        f"3. `fully_clothed_child_safety` (bool): ZERO-TOLERANCE YOUTUBE CHILD-SAFETY GATE! Set FALSE immediately if ANY baby/child has bare feet, bare toes, bare soles, bare legs/thighs, diaper-only, shirtless torso, bare chest/belly/shoulders/back, bathing/tub, or towel-only skin exposure! true ONLY if every baby/child is 100% FULLY CLOTHED (long sleeves/pants/sweater/knitwear/dress/swaddled up to neck with socks or covered feet) OR image shows only safe non-skin props (crib, plush toys, milk bottle, knitted booties/socks, clothed hand).\n"
        f"4. `anatomy_realism` (bool): true ONLY if faces, eyes, hands/fingers, baby proportions look 100% real & natural (ZERO deformed hands, ZERO plastic AI look).\n"
        f"5. `clean_props` (bool): true ONLY if ZERO readable text/words/newspapers/watermarks/logos, ZERO competitor formula tins, ZERO sunglasses, ZERO Christmas/holiday/hospital tubes, ZERO visible tattoos.\n"
        f"5. `top_safe_zone_score` (0..20) & `top_clean` (bool): 17-20 & top_clean=true ONLY if NO mother/baby eyes or main face sit above the red 36% line (open airy wall/sky/sheets/bokeh above line).\n"
        f"6. `vn_cultural_fit_score` (0..20): 17-20 for East/SE Asian mom/baby or universal baby feet/hands/bottle/crib/nursery; <=10 if Western/non-Asian appearance or rural headscarf.\n"
        f"7. `composition_diversity_score` (0..20): 16-20 for fresh, editorial, intentional camera angle & framing.\n"
        f"8. `lighting_sharpness_score` (0..20): 16-20 for sharp natural daylight/warm lamp, clean color (reject B&W/blurry/dark).\n"
        f"9. `emotional_warmth_score` (0..20): 16-20 for authentic, clean, heartwarming Mother & Baby vibe.\n\n"
        f"Also classify:\n"
        f"- `shot_type`: one of ['macro_detail','overhead_flatlay','over_shoulder','portrait_lower','wide_room','outdoor_candid']\n"
        f"- `palette`: one of ['cool_white','green_outdoor','pastel_mint','sage_linen','gray_modern','warm_daylight','evening_lamp','soft_pink']\n"
        f"- `reason`: concise 5-10 word summary of strengths or exact defect.\n\n"
        f"Return STRICT JSON object with those exact keys."
    )
    res = _call_gemini_vision_json(prompt, jpeg_bytes, key_offset=key_offset)
    if isinstance(res, dict):
        return _normalize_verdict(res)
    return {
        "passed": False,
        "total_score": 0,
        "score_10": 0,
        "hard_fails": ["vision_api_unavailable"],
        "top_clean": False,
        "shot_type": "portrait_lower",
        "palette": "warm_daylight",
        "scores": {},
        "reason": "AI Vision API temporarily unavailable",
    }


def judge_photo_batch(
    images: list[Image.Image],
    bucket: str,
    is_ai_generated: bool = False,
    key_offset: int = 0,
) -> list[dict[str, Any]]:
    """Run 8-criteria AI Vision evaluation on up to 6 photos in 1 grid call (fast & quota-efficient!)."""
    if not images:
        return []
    jpeg_bytes = _prepare_grid_audit_jpeg(images)
    n = len(images)
    ai_note = (
        "These are AI-GENERATED images: reject ANY deformed fingers, extra limbs, distorted bottles, or waxy plastic skin!"
        if is_ai_generated
        else "These are online Pexels photos: reject ANY men/dads, text/newspapers, competitor milk cans, tattoos, sunglasses, holiday props, or ethnic-costume mismatch."
    )
    prompt = (
        f"You are a Strict Visual Quality Director for COMIL Vietnam (Mother & Baby 9:16 TikTok/Reels brand).\n"
        f"Inspect numbered photos #1 to #{n} (category: '{bucket}'). {ai_note}\n"
        f"Each tile has a red horizontal guide line at Y=36% (our white Q&A sticker sits ABOVE that red line).\n\n"
        f"For EACH photo #1..#{n}, evaluate ALL strict gates & criteria honestly:\n"
        f"1. `zero_men` (bool): true ONLY if ZERO men/fathers/husbands/beards visible.\n"
        f"2. `asian_or_no_face` (bool): ULTRA-STRICT! true ONLY IF: (a) ALL visible mothers/babies/faces are clearly East or Southeast Asian (Vietnamese, Chinese, Japanese, Korean — straight dark hair, East/SE Asian facial features), OR (b) NO identifiable face appears (clothed baby hands, baby socks/booties, milk bottle, nursery crib, folded baby clothes, plush toys). Set FALSE immediately if ANY Caucasian/White/Western/European/blonde/brown-haired Western/African/Indian/Middle-Eastern face is visible! When in doubt on ethnicity of a visible face, set FALSE!\n"
        f"3. `fully_clothed_child_safety` (bool): ZERO-TOLERANCE YOUTUBE CHILD-SAFETY GATE! Set FALSE immediately if ANY baby/child shows bare feet, bare toes, bare soles, bare legs/thighs, diaper-only, shirtless chest/belly/shoulders/back, bathing/tub, or towel-only skin! true ONLY if every baby/child is 100% FULLY CLOTHED (sleeves, pants/knitwear/dress/swaddle with covered feet/socks) OR pure safe props (nursery crib, plush toy, milk bottle, booties/socks, clothed hand).\n"
        f"4. `anatomy_realism` (bool): true ONLY if hands/fingers/faces/baby proportions look 100% realistic.\n"
        f"5. `clean_props` (bool): true ONLY if ZERO text/newspapers/watermarks/competitor milk tins/tattoos/sunglasses/holiday/hospital clutter.\n"
        f"6. `top_safe_zone_score` (0..20) & `top_clean` (bool): true & >=16 ONLY if NO face/eyes sit above the red 36% line.\n"
        f"7. `vn_cultural_fit_score` (0..20): >=17 for fully clothed East/SE Asian mom/baby or clean baby socks/hands/bottle/crib/nursery; <=10 if Western/non-Asian look.\n"
        f"8. `composition_diversity_score` (0..20): >=16 for clean editorial framing & distinct camera angle.\n"
        f"9. `lighting_sharpness_score` (0..20): >=16 for sharp, well-lit, natural color (reject dark/blurry/B&W).\n"
        f"10. `emotional_warmth_score` (0..20): >=16 for tender, clean, trustworthy Mother & Baby feeling.\n\n"
        f"Also classify accurately for EACH photo:\n"
        f"- `shot_type`: one of ['macro_detail','overhead_flatlay','over_shoulder','portrait_lower','wide_room','outdoor_candid']\n"
        f"- `palette`: one of ['cool_white','green_outdoor','pastel_mint','sage_linen','gray_modern','warm_daylight','evening_lamp','soft_pink']\n\n"
        f"Return STRICT JSON array of {n} objects with keys: "
        f"`idx` (1..{n}), `zero_men`, `asian_or_no_face`, `fully_clothed_child_safety`, `anatomy_realism`, `clean_props`, `top_clean`, "
        f"`top_safe_zone_score`, `vn_cultural_fit_score`, `composition_diversity_score`, "
        f"`lighting_sharpness_score`, `emotional_warmth_score`, `shot_type`, `palette`, `reason`."
    )
    res = _call_gemini_vision_json(prompt, jpeg_bytes, key_offset=key_offset)
    by_idx: dict[int, dict[str, Any]] = {}
    if isinstance(res, list):
        for item in res:
            if isinstance(item, dict) and "idx" in item:
                try:
                    by_idx[int(item["idx"])] = _normalize_verdict(item)
                except Exception:
                    continue
    out: list[dict[str, Any]] = []
    for i in range(1, n + 1):
        out.append(
            by_idx.get(
                i,
                {
                    "passed": False,
                    "total_score": 0,
                    "score_10": 0,
                    "hard_fails": ["missing_vision_verdict"],
                    "top_clean": False,
                    "shot_type": "portrait_lower",
                    "palette": "warm_daylight",
                    "scores": {},
                    "reason": "Skipped by Vision Judge",
                },
            )
        )
    return out
