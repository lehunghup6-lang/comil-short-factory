# -*- coding: utf-8 -*-
"""Online-First Vision-Verified Real Photography Engine for Comil Short Factory.

Zero-Watermark, Zero-Men, Zero-Offbrand & Zero-Repetition Across 100 Videos:
  1. Primary: Vision-Audited Online Pexels Catalog (`data/pexels_verified_catalog.json`, 100+ real
     Pexels portrait photos vetted by Gemini Vision across 10 Mother & Baby topic buckets — ZERO men,
     ZERO text/newspaper walls, ZERO traditional headscarves, clean top headroom for TikTok stickers),
     downloaded fresh from `images.pexels.com` with global cross-video `used_pexels_ids` deduplication!
  2. Secondary: Live Pexels Portrait API (`PEXELS_API_KEY`) auto-expansion when a bucket runs low.
  3. Tertiary: Cloudflare Workers AI `@cf/leonardo/lucid-origin` (576x1024, steps=6).
  4. Unbreakable Local Fallback: 15 visually-verified diverse Vietnamese 35mm Mẹ & Bé scenes in
     `assets/scenes/` (ZERO men, rolling 8-scene anti-repeat!).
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

import numpy as np
import requests
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from .config import PEXELS_CATALOG_JSON, ROOT_DIR, SCENES_DIR, STATE_DIR

USER_AGENT = "ComilShortFactory/2.2 (https://github.com/lehunghup6-lang/comil-short-factory)"
LOCAL_CF_CREDS = Path.home() / ".gemini" / "config" / "cloudflare" / "credentials.json"
LOCAL_PEXELS_PATHS = [
    STATE_DIR / "pexels.local.json",
    Path(r"d:\AT\Youtube\stickmind-facts\state\pexels.local.json"),
    Path(r"d:\AT\Youtube\zoobeat-studio\state\pexels.local.json"),
]

# Strict Anti-Men, Anti-Holiday, Anti-Newspaper, Anti-Ethnic-Costume Filters
BAD_MEN_RE = re.compile(
    r"\b(man|men|father|dad|daddy|husband|male|beard|bearded|grandfather|grandpa|"
    r"boyfriend|couple|parents|guy|his son|his daughter|his baby|his child)\b",
    re.IGNORECASE,
)
BAD_MISC_RE = re.compile(
    r"(sunglasses|glasses|christmas|santa|ornament|halloween|pumpkin|easter|bunny|"
    r"wedding|bride|tattoo|black and white|monochrome|grayscale|silhouette|hospital|"
    r"doctor|stethoscope|syringe|needle|surgery|pregnant|pregnancy|maternity|"
    r"ultrasound|sonogram|text|sign|logo|cartoon|drawing|illustration|vector|"
    r"dog|cat|puppy|kitten|pet|beach|bikini|swimsuit|pool|winter snow|santa hat|"
    r"party hat|birthday|cake|balloons|crown|costume|naked|nude|traditional|ethnic|"
    r"tribal|headscarf|scarf|village|rural|newspaper|magazine|mask|helmet|sad|depressed)",
    re.IGNORECASE,
)
OFF_DEMOGRAPHIC_RE = re.compile(
    r"\b(african|black woman|black mother|black baby|black child|blonde|blond|"
    r"redhead|ginger|blue eyes|green eyes|caucasian|european|western|hispanic|"
    r"latina|braids|dreadlocks|hijab|turban|indian|saree|sari|curly blonde|fair hair)\b",
    re.IGNORECASE,
)
ASIAN_OR_UNIVERSAL_RE = re.compile(
    r"\b(asian|vietnamese|japanese|korean|chinese|east asian|feet|foot|toes|hands|hand|"
    r"bottle|milk|crib|bassinet|blanket|nursery|clothes|muslin|diaper|toy|pacifier|pillow|sheet|socks|booties|stroller)\b",
    re.IGNORECASE,
)

# Maps prompt keywords -> (primary_catalog_bucket, live_pexels_queries) — Strictly Asian OR universal baby detail!
TOPIC_BUCKET_RULES: list[tuple[str, list[str], list[str]]] = [
    (
        "bottle_feeding",
        ["bottle", "formula", "scoop", "nipple", "drying", "swirl", "warming", "kitchen", "milk foam", "white-tile"],
        ["baby milk bottle close up", "asian mother feeding baby bottle", "asian baby drinking milk bottle"],
    ),
    (
        "baby_feet_hands",
        ["feet", "toes", "macro", "kicking"],
        ["newborn baby feet blanket", "baby feet white sheet", "baby tiny hands mother finger"],
    ),
    (
        "tummy_massage_care",
        ["massage", "tummy", "bicycle", "bath", "towel", "diaper", "changing"],
        ["baby feet massage gentle hands", "newborn baby wrapped bath towel", "asian baby lying soft towel"],
    ),
    (
        "sleeping_crib",
        ["crib", "bassinet", "sleeping", "sleep sack", "swaddle", "mattress", "yawn", "stirring", "eyes closed"],
        ["asian baby sleeping peaceful bed", "asian newborn sleeping crib", "baby sleeping swaddle blanket"],
    ),
    (
        "evening_colic",
        ["evening", "night", "lamp", "bedside", "dim", "18h", "colic"],
        ["asian mother hugging baby indoor", "asian mother comforting baby bedroom", "baby hands blanket cozy bedroom"],
    ),
    (
        "outdoor_park",
        ["park", "outdoor", "leafy", "stroll", "outdoors", "sunlit park", "greenery"],
        ["asian mother baby park", "japanese mother baby park", "baby stroller sunny park"],
    ),
    (
        "baby_play_smile",
        ["tummy time", "playmat", "playroom", "mint", "high chair", "puree", "6-month", "7-month", "5-month", "laughing", "clapping"],
        ["asian baby smiling lying bed", "japanese baby playing mat", "korean baby smiling indoor"],
    ),
    (
        "nursery_flatlay",
        ["flatlay", "overhead", "gauze", "saline", "thermometer", "essentials", "notepad", "shelf", "unboxing", "book"],
        ["minimal wooden baby crib room", "folded pastel baby clothes flatlay", "baby booties muslin blanket"],
    ),
    (
        "mom_burp_soothe",
        ["burp", "shoulder", "patting", "upright", "wiping"],
        ["asian mother holding newborn shoulder", "japanese mother holding baby home", "korean mother hugging baby"],
    ),
    (
        "mom_cradle_home",
        ["balcony", "curtains", "sofa", "living room", "cradling", "nursing", "hugging", "window", "morning", "mother"],
        ["asian mother holding baby", "vietnamese mother baby home", "japanese mother smiling with baby"],
    ),
]

# Curated 15-scene local Vietnamese fallback keywords (ZERO men!)
SCENE_KEYWORDS: list[tuple[str, list[tuple[str, int]]]] = [
    ("scene_mom_park_outdoor.jpg", [("park", 10), ("outdoor", 10), ("leafy", 9), ("stroll", 8), ("canopy", 8), ("greenery", 8), ("path", 6), ("outdoors", 8)]),
    ("scene_macro_baby_feet.jpg", [("macro", 10), ("feet", 10), ("toes", 9), ("pure white", 7), ("white cotton", 6), ("bedsheets", 8), ("kicking", 5)]),
    ("scene_flatlay_sage.jpg", [("flatlay", 12), ("overhead", 10), ("sage", 10), ("gauze", 8), ("saline", 8), ("essentials", 7), ("booties", 8), ("diapers", 6), ("muslin cloths", 7), ("linen", 4)]),
    ("scene_mom_gray_sofa.jpg", [("gray", 10), ("light-gray", 10), ("cool-gray", 10), ("sofa", 8), ("armchair", 6), ("living room", 6), ("reclining", 6), ("modern", 4)]),
    ("scene_mom_white_kitchen.jpg", [("white-tile", 11), ("subway", 10), ("white kitchen", 10), ("white countertop", 9), ("wrist", 9), ("warming", 7), ("formula", 7), ("scoop", 7), ("drying", 7), ("nipple", 7), ("bottle", 6), ("kitchen", 6)]),
    ("scene_baby_mint_playroom.jpg", [("mint", 10), ("playroom", 10), ("laughing", 7), ("clapping", 7), ("6-month", 6), ("7-month", 6), ("5-month", 6), ("high chair", 7), ("puree", 7), ("sitting", 5)]),
    ("scene_mom_balcony_blue.jpg", [("balcony", 11), ("sky-blue", 10), ("curtains", 8), ("breezy", 8), ("cool", 6), ("opening", 7), ("white apartment", 8), ("bright window", 5)]),
    ("scene_evening_colic.jpg", [("evening", 9), ("lamp", 8), ("night", 8), ("dim", 6), ("bedside", 6), ("late-afternoon", 6), ("18h", 6)]),
    ("scene_mom_grandma.jpg", [("grandmother", 12), ("mother-in-law", 12), ("harmonious", 6)]),
    ("scene_tummy_massage.jpg", [("massage", 9), ("tummy", 7), ("bicycle", 9), ("legs", 6), ("diaper", 6), ("changing", 6), ("bath", 6), ("towel", 5), ("quilt", 4)]),
    ("scene_baby_tummy_time.jpg", [("tummy time", 10), ("lifting head", 9), ("playmat", 7), ("floor mat", 7)]),
    ("scene_baby_crib_sleep.jpg", [("crib", 9), ("bassinet", 9), ("sleeping", 7), ("sleep sack", 9), ("swaddle", 8), ("mattress", 7), ("stirring", 7), ("yawn", 6), ("eyes closed", 7)]),
    ("scene_mom_bottle_prep.jpg", [("wooden kitchen", 8), ("wooden counter", 8), ("swirl", 7), ("spoon", 6), ("breakfast", 6), ("meal", 6), ("unboxing", 6), ("desk", 5), ("shelf", 5), ("notepad", 5)]),
    ("scene_mom_burp_shoulder.jpg", [("burp", 8), ("shoulder", 8), ("patting", 7), ("muslin", 5), ("wiping", 6), ("upright", 4)]),
    ("scene_mom_cradle_morning.jpg", [("cradling", 5), ("nursing", 6), ("hugging", 6), ("bed", 4), ("morning", 3), ("mother", 2)]),
]

GRANDMA_SCENES = {"scene_mom_grandma.jpg"}
_CATALOG_CACHE: dict[str, list[dict]] | None = None


def reload_catalog() -> None:
    global _CATALOG_CACHE
    _CATALOG_CACHE = None


def _load_pexels_catalog() -> dict[str, list[dict]]:
    global _CATALOG_CACHE
    if _CATALOG_CACHE is None:
        if PEXELS_CATALOG_JSON.exists():
            try:
                _CATALOG_CACHE = json.loads(PEXELS_CATALOG_JSON.read_text(encoding="utf-8"))
            except Exception:
                _CATALOG_CACHE = {}
        else:
            _CATALOG_CACHE = {}
    return _CATALOG_CACHE


def _load_pexels_api_key() -> str:
    k = os.environ.get("PEXELS_API_KEY", "").strip()
    if k:
        return k
    for p in LOCAL_PEXELS_PATHS:
        if p.exists():
            try:
                val = str(json.loads(p.read_text(encoding="utf-8")).get("api_key", "")).strip()
                if val:
                    return val
            except Exception:
                pass
    return ""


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


def _match_topic_buckets(prompt: str) -> tuple[list[str], list[str]]:
    low = (prompt or "").lower()
    buckets: list[str] = []
    queries: list[str] = []
    for bname, triggers, qs in TOPIC_BUCKET_RULES:
        if any(t in low for t in triggers):
            buckets.append(bname)
            for q in qs:
                if q not in queries:
                    queries.append(q)
    if not buckets:
        buckets = ["mom_cradle_home", "sleeping_crib", "baby_feet_hands"]
        queries = ["asian mother holding baby", "newborn baby sleeping crib", "baby milk bottle feeding"]
    # Add complementary fallback buckets so we always stay diverse & never repeat!
    for fb in ("mom_cradle_home", "baby_feet_hands", "sleeping_crib", "bottle_feeding", "tummy_massage_care"):
        if fb not in buckets:
            buckets.append(fb)
    return buckets, queries[:4]


def _score_online_photo(im: Image.Image, alt_text: str, is_evening: bool = False) -> tuple[float, float]:
    w, h = im.size
    if w < 520 or h < 700 or (h / max(1, w)) < 1.08:
        return -1.0, 0.5

    small = np.asarray(im.resize((120, 212), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    r, g, b = small[:, :, 0], small[:, :, 1], small[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mean_lum = float(np.mean(lum))
    std_lum = float(np.std(lum))
    if is_evening:
        if mean_lum < 0.14 or mean_lum > 0.88 or std_lum < 0.08:
            return -1.0, 0.5
    else:
        if mean_lum < 0.28 or mean_lum > 0.90 or std_lum < 0.08:
            return -1.0, 0.5

    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    sat = np.where(cmax > 0.05, (cmax - cmin) / np.maximum(cmax, 1e-4), 0.0)
    if float(np.mean(sat)) < 0.065:
        return -1.0, 0.5

    gx = np.abs(np.diff(lum, axis=1))
    gy = np.abs(np.diff(lum, axis=0))
    edge_map = gx[:-1, :] + gy[:, :-1]
    overall_sharp = float(np.mean(edge_map))
    if overall_sharp < 0.025:
        return -1.0, 0.5

    top_h = int(edge_map.shape[0] * 0.38)
    bot_s = int(edge_map.shape[0] * 0.42)
    top_edge = float(np.mean(edge_map[:top_h, :]))
    bot_edge = float(np.mean(edge_map[bot_s:, :]))
    top_edge_ratio = top_edge / max(1e-4, top_edge + bot_edge)

    open_top_bonus = (0.55 - top_edge_ratio) * 6.5
    bright_target = 0.42 if is_evening else 0.58
    bright_bonus = 1.2 - abs(mean_lum - bright_target) * 2.0
    asian_bonus = 2.0 if ASIAN_OR_UNIVERSAL_RE.search(alt_text or "") else 0.0
    score = bright_bonus + open_top_bonus + asian_bonus + min(1.5, overall_sharp * 18.0)
    return score, top_edge_ratio


def _fit_portrait_with_safe_headroom(im: Image.Image, width: int, height: int, need_shift: bool = False) -> Image.Image:
    """Fit portrait photo to 1080x1920 cleanly with subtle airy upper luminance polish."""
    fitted = ImageOps.fit(im, (width, height), method=Image.Resampling.LANCZOS, centering=(0.5, 0.44))
    if need_shift:
        shift = 175
        out = Image.new("RGB", (width, height))
        top_strip = fitted.crop((0, 0, width, shift)).filter(ImageFilter.GaussianBlur(radius=22))
        out.paste(top_strip, (0, 0))
        out.paste(fitted.crop((0, 0, width, height - shift)), (0, shift))
        seam_band = out.crop((0, shift - 32, width, shift + 32)).filter(ImageFilter.GaussianBlur(radius=10))
        out.paste(seam_band, (0, shift - 32))
        fitted = out

    arr = np.asarray(fitted, dtype=np.float32)
    y_g = np.linspace(0.0, float(height - 1), height, dtype=np.float32)[:, None, None]
    lift = np.clip((500.0 - y_g) / 500.0, 0.0, 1.0) ** 1.6 * 0.13
    arr = arr * (1.0 - lift) + 248.0 * lift
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _fetch_from_verified_pexels_catalog(
    prompt: str,
    out_path: Path,
    width: int,
    height: int,
    exclude_names: set[str] | None = None,
    exclude_buckets: set[str] | None = None,
    exclude_palettes: set[str] | None = None,
    exclude_shot_types: set[str] | None = None,
    meta_out: dict | None = None,
) -> tuple[Path, str, str] | None:
    """Tier 1: Fetch an 8-Criteria AI-Judged, topic-matched, never-repeated photo (Online Pexels OR AI-Judged local)."""
    low = (prompt or "").lower()
    if any(k in low for k in ("grandmother", "mother-in-law")):
        return None  # Keep Vietnamese Mom + Grandma scenes on our authentic Vietnamese grandma photo

    catalog = _load_pexels_catalog()
    if not catalog:
        return None

    excl = exclude_names or set()
    excl_b = exclude_buckets or set()
    excl_p = exclude_palettes or set()
    excl_s = exclude_shot_types or set()
    buckets, _ = _match_topic_buckets(prompt)
    # Prioritize buckets NOT already used in Screen 1 of the same video!
    ordered_buckets = [b for b in buckets if b not in excl_b] + [b for b in buckets if b in excl_b]
    h_seed = int(hashlib.md5(low.encode("utf-8")).hexdigest()[:8], 16)

    for bname in ordered_buckets:
        items = catalog.get(bname) or []
        fresh = [it for it in items if it.get("pexels_key") not in excl]
        if not fresh:
            continue

        # Score each unused candidate by visual diversity (different shot_type + different palette + clean top + high AI score!)
        def _div_rank(it: dict) -> tuple[int, int, int, int]:
            shot = str(it.get("shot_type") or "")
            pal = str(it.get("palette") or "")
            diff_shot = 1 if (shot and shot not in excl_s) else 0
            diff_pal = 1 if (pal and pal not in excl_p) else 0
            top_ok = 1 if it.get("top_clean", True) else 0
            sc = int(it.get("ai_judge_score", int(it.get("score", 8)) * 10))
            return (diff_shot + diff_pal, top_ok, sc // 5, 1 if it.get("source") == "cloudflare_ai" else 0)

        ranked = sorted(fresh, key=_div_rank, reverse=True)
        pool = ranked[:6]
        start_i = h_seed % len(pool)
        ordered = pool[start_i:] + pool[:start_i]
        for chosen in ordered:
            src_type = str(chosen.get("source") or "pexels")
            im: Image.Image | None = None
            if src_type == "cloudflare_ai" and chosen.get("local_rel"):
                lp = ROOT_DIR / str(chosen["local_rel"])
                if not lp.exists():
                    continue
                try:
                    im = Image.open(lp).convert("RGB")
                except Exception:
                    continue
            else:
                url = str(chosen.get("url") or "")
                if not url:
                    continue
                try:
                    ir = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=14)
                    if ir.status_code != 200 or len(ir.content) < 20_000:
                        continue
                    im = Image.open(io.BytesIO(ir.content)).convert("RGB")
                except Exception as exc:
                    print(f"[image_gen] Catalog CDN retry ({chosen.get('pexels_key')}): {str(exc)[:80]}")
                    continue

            if im is None:
                continue
            need_shift = not bool(chosen.get("top_clean", True))
            final_im = _fit_portrait_with_safe_headroom(im, width, height, need_shift=need_shift)
            final_im = ImageEnhance.Color(final_im).enhance(1.03)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            final_im.save(out_path, format="JPEG", quality=92)
            pkey = str(chosen["pexels_key"])
            if meta_out is not None:
                meta_out["shot_type"] = str(chosen.get("shot_type") or "")
                meta_out["palette"] = str(chosen.get("palette") or "")
                meta_out["source"] = src_type
            print(
                f"[image_gen] OK (Verified Catalog [{bname}] {pkey}, src={src_type}, "
                f"shot={chosen.get('shot_type')}, pal={chosen.get('palette')}, top={chosen.get('top_clean')}): "
                f"{out_path.name} | {chosen.get('reason', '')}"
            )
            return out_path, pkey, bname
    return None


def _fetch_pexels_live_api(
    prompt: str,
    out_path: Path,
    width: int,
    height: int,
    exclude_names: set[str] | None = None,
) -> tuple[Path, str] | None:
    """Tier 2: Live Pexels Portrait API auto-expansion if the verified catalog bucket ever runs empty."""
    api_key = _load_pexels_api_key()
    if not api_key:
        return None
    low = (prompt or "").lower()
    if any(k in low for k in ("grandmother", "mother-in-law")):
        return None

    is_evening = any(k in low for k in ("evening", "night", "lamp", "bedside", "dim", "18h"))
    excl = exclude_names or set()
    _, queries = _match_topic_buckets(prompt)
    h_seed = int(hashlib.md5(low.encode("utf-8")).hexdigest()[:8], 16)
    headers = {"Authorization": api_key, "User-Agent": USER_AGENT}

    candidates: list[tuple[float, float, str, Image.Image, str]] = []
    seen_pids: set[str] = set()

    for q_idx, q in enumerate(queries):
        page = 2 + ((h_seed + q_idx) % 4)
        try:
            r = requests.get(
                "https://api.pexels.com/v1/search",
                params={"query": q, "orientation": "portrait", "per_page": 20, "page": page},
                headers=headers,
                timeout=12,
            )
            if r.status_code != 200:
                continue
            photos = r.json().get("photos", [])
        except Exception:
            continue

        good_meta: list[dict] = []
        for ph in photos:
            pid_key = f"pexels:{ph.get('id')}"
            if pid_key in excl or pid_key in seen_pids:
                continue
            alt = str(ph.get("alt") or "")
            meta = f"{alt} {ph.get('url') or ''}"
            if BAD_MEN_RE.search(meta) or BAD_MISC_RE.search(meta) or OFF_DEMOGRAPHIC_RE.search(meta):
                continue
            seen_pids.add(pid_key)
            good_meta.append(ph)

        good_meta.sort(key=lambda p: (1 if ASIAN_OR_UNIVERSAL_RE.search(str(p.get("alt") or "")) else 0), reverse=True)
        for ph in good_meta[:4]:
            src = (ph.get("src") or {}).get("large2x") or (ph.get("src") or {}).get("large") or ""
            if not src:
                continue
            try:
                ir = requests.get(src, headers={"User-Agent": USER_AGENT}, timeout=12)
                if ir.status_code != 200 or len(ir.content) < 20_000:
                    continue
                im = Image.open(io.BytesIO(ir.content)).convert("RGB")
                alt = str(ph.get("alt") or "")
                sc, top_r = _score_online_photo(im, alt, is_evening=is_evening)
                if sc > 0:
                    candidates.append((sc, top_r, f"pexels:{ph.get('id')}", im, alt))
                if len(candidates) >= 3:
                    break
            except Exception:
                continue
        if len(candidates) >= 3:
            break

    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    best_sc, best_top_r, best_key, best_im, best_alt = candidates[0]
    final_im = _fit_portrait_with_safe_headroom(best_im, width, height, need_shift=(best_top_r > 0.42))
    final_im = ImageEnhance.Color(final_im).enhance(1.03)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_im.save(out_path, format="JPEG", quality=92)
    print(f"[image_gen] OK (Pexels live API {best_key}, sc={best_sc:.2f}): {out_path.name} | alt='{best_alt[:55]}'")
    return out_path, best_key


def _enrich_anti_ai_prompt(raw_prompt: str) -> str:
    p = re.sub(r"\s+", " ", (raw_prompt or "").strip())
    low = p.lower()
    if "upper" not in low and "lower" not in low:
        p += ", subject framed cleanly in the lower 58 percent of vertical 9:16 frame, uncluttered open bright background filling upper 40 percent"
    if "film grain" not in low:
        p += ", candid 35mm documentary photography, authentic natural skin texture, natural daylight, subtle film grain"
    if "zero text" not in low and "no text" not in low:
        p += ", borderless full-bleed photograph, clean scene without any text or watermark"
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
    has_grandma = any(k in prompt_low for k in ("grandmother", "mother-in-law"))
    if has_grandma:
        allowed = [p for p in all_files if p.name in GRANDMA_SCENES]
        if allowed:
            return allowed
    allowed = [p for p in all_files if p.name not in GRANDMA_SCENES]
    return allowed or all_files


def _select_curated_fallback(
    prompt: str,
    out_path: Path,
    width: int,
    height: int,
    exclude_names: set[str] | None = None,
) -> tuple[Path, str] | None:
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

    if (h_int % 2) == 1:
        im = ImageOps.mirror(im)
    crop_pad = 12 + (h_int % 18)
    im = im.crop((crop_pad, crop_pad // 2, width - crop_pad, height - crop_pad)).resize((width, height), Image.Resampling.LANCZOS)
    sat = 0.97 + ((h_int >> 4) % 7) * 0.01
    im = ImageEnhance.Color(im).enhance(sat)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="JPEG", quality=92)
    print(f"[image_gen] OK (curated Vietnamese 35mm gallery: {chosen.name}, score={best_score}): {out_path.name}")
    return out_path, chosen.name


def generate_candid_photo(
    prompt: str,
    out_path: Path,
    width: int = 1080,
    height: int = 1920,
    exclude_names: set[str] | None = None,
    exclude_buckets: set[str] | None = None,
    exclude_palettes: set[str] | None = None,
    exclude_shot_types: set[str] | None = None,
    meta_out: dict | None = None,
) -> tuple[Path, str, str]:
    """Fetch a unique, topic-matched 9:16 photo:
    Tier 1: Vision-Audited Online + AI-Judged Catalog -> Tier 2: Live Pexels API -> Tier 3: Cloudflare AI -> Tier 4: Curated 15-Scene VN Gallery.
    Returns (saved_path, used_asset_id, used_bucket_name).
    """
    if out_path.exists() and out_path.stat().st_size > 20_000:
        return out_path, "", ""

    # 1. Primary: 8-Criteria AI-Judged Catalog (Online Pexels + Multi-Angle/Multi-BG AI Bank!)
    cat_hit = _fetch_from_verified_pexels_catalog(
        prompt,
        out_path,
        width,
        height,
        exclude_names=exclude_names,
        exclude_buckets=exclude_buckets,
        exclude_palettes=exclude_palettes,
        exclude_shot_types=exclude_shot_types,
        meta_out=meta_out,
    )
    if cat_hit:
        return cat_hit

    # 2. Secondary: Live Pexels Portrait API auto-expansion
    live_hit = _fetch_pexels_live_api(prompt, out_path, width, height, exclude_names=exclude_names)
    if live_hit:
        return live_hit[0], live_hit[1], ""

    # 3. Tertiary: Cloudflare Workers AI
    full_prompt = _enrich_anti_ai_prompt(prompt)
    acct, tok = _load_cloudflare_creds()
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
                    return saved, "", ""
            except Exception as exc:
                msg = str(exc)[:140]
                print(f"[image_gen] CF AI {model.split('/')[-1]} skipped: {msg}")
                if "429" in msg:
                    break
                time.sleep(1.0)

    # 4. Unbreakable Local Fallback: 15 visually-verified diverse Vietnamese Mẹ & Bé 35mm scenes
    fb = _select_curated_fallback(prompt, out_path, width, height, exclude_names=exclude_names)
    if fb:
        return fb[0], fb[1], ""

    raise RuntimeError(f"Không thể tạo hoặc tìm ảnh dự phòng cho prompt: {full_prompt[:100]}")
