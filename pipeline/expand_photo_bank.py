# -*- coding: utf-8 -*-
"""Self-Expanding Multi-Angle / Multi-Background Photo Bank gated by 8-Criteria AI Vision Judge.

Combines TWO high-diversity sources into `data/pexels_verified_catalog.json` (+ `assets/scenes_ai/`):
  1. Online Pexels Portrait API (deep pages 2..7 across 10 Mother & Baby topic buckets)
  2. Cloudflare Workers AI (`@cf/leonardo/lucid-origin`) using a Multi-Angle x Multi-Background
     x Multi-Palette editorial photography matrix (strictly ZERO men, ZERO text, open top 38%).

EVERY candidate photo (online OR AI-generated) MUST pass `pipeline.photo_judge` (all 8 criteria,
0 hard-fail violations, total_score >= 82/100) before being added to the catalog!

Usage:
    python -m pipeline.expand_photo_bank --target 18 --ai-count 4 --source hybrid
    python -m pipeline.expand_photo_bank --target 10 --ai-count 0 --source pexels
    python -m pipeline.expand_photo_bank --target 4 --ai-count 4 --source ai
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import random
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageOps

from .config import PEXELS_CATALOG_JSON, ROOT_DIR, SCENES_AI_DIR
from .image_gen import (
    ASIAN_OR_UNIVERSAL_RE,
    BAD_MEN_RE,
    BAD_MISC_RE,
    OFF_DEMOGRAPHIC_RE,
    USER_AGENT,
    _load_cloudflare_creds,
    _load_pexels_api_key,
    _score_online_photo,
)
from .photo_judge import judge_photo_batch, judge_single_photo

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Deep diverse Pexels queries across all 10 buckets:
# STRICTLY funny/cute East/Southeast Asian babies + ultra-cute/funny universal baby parts (chubby feet, tiny hands, kicking legs, hooded towel, yawning, laughing, chubby cheeks) — ZERO Western faces, ZERO men!
EXPAND_PEXELS_QUERIES: dict[str, list[str]] = {
    "bottle_feeding": [
        "baby milk bottle close up",
        "asian baby drinking milk bottle cute",
        "asian mother feeding baby bottle",
        "cute baby holding milk bottle hands",
        "clear baby bottle warm milk nursery",
        "baby bottle pastel towel table",
    ],
    "baby_feet_hands": [
        "chubby newborn baby feet close up cute",
        "tiny baby hand gripping mother finger cute",
        "funny baby feet kicking blanket",
        "baby toes cotton bedsheet macro cute",
        "chubby baby legs kicking white bed",
        "newborn tiny feet hands macro",
        "baby feet knitted socks close up cute",
        "baby tiny fist hand blanket close up",
    ],
    "tummy_massage_care": [
        "cute baby wrapped animal hooded bath towel",
        "funny baby bath towel hood cute",
        "chubby baby legs massage gentle hands",
        "asian baby bath towel smiling cute",
        "newborn baby wrapped soft towel cozy",
        "baby tummy massage gentle hands blanket",
    ],
    "sleeping_crib": [
        "cute asian baby sleeping funny pose bed",
        "asian newborn sleeping chubby cheeks crib",
        "cute baby yawning sleepy bed",
        "japanese baby sleeping white sheet",
        "korean newborn baby sleeping cozy",
        "baby sleeping swaddle cute tiny hands",
    ],
    "evening_colic": [
        "asian mother hugging baby indoor",
        "asian baby sleepy yawning bedroom",
        "asian mother comforting baby bedroom",
        "baby hands blanket cozy bedroom light",
        "japanese mother holding baby home",
    ],
    "outdoor_park": [
        "cute asian baby laughing outdoor park",
        "asian mother baby green park outdoor",
        "japanese mother baby sunny park",
        "vietnamese mother baby garden outdoor",
        "baby feet stroller sunny park",
    ],
    "baby_play_smile": [
        "funny asian baby laughing big smile bed",
        "cute asian baby chubby cheeks smiling",
        "funny cute asian baby surprised expression",
        "cute asian baby peekaboo blanket",
        "japanese cute baby laughing mat room",
        "korean baby funny cute face indoor",
        "asian chubby baby crawling smiling bed",
    ],
    "nursery_flatlay": [
        "cute tiny baby shoes booties flatlay",
        "folded pastel baby clothes flatlay",
        "minimal wooden baby crib sunlit room",
        "baby booties muslin blanket nursery",
        "baby socks pacifier blanket minimal",
    ],
    "mom_burp_soothe": [
        "asian mother holding newborn shoulder",
        "cute baby resting mother shoulder back",
        "japanese mother holding baby home",
        "korean mother hugging baby indoor",
        "asian mother soothing newborn bedroom",
    ],
    "mom_cradle_home": [
        "asian mother kissing cute baby feet hands",
        "asian mother cradling newborn home",
        "vietnamese mother baby home light",
        "japanese mother smiling with baby",
        "korean mother holding baby window",
    ],
}

# Diverse AI Matrix: (bucket, shot_type, palette, prompt)
# Strictly ZERO men, varied camera angles & backgrounds, open calm upper 38% for TikTok stickers!
AI_DIVERSE_MATRIX: list[tuple[str, str, str, str]] = [
    (
        "baby_feet_hands",
        "macro_detail",
        "cool_white",
        "Candid 35mm macro photograph of tiny Vietnamese newborn baby feet resting softly in a mother's gentle hands over crisp cool-white linen sheets, soft natural blue-tinted morning daylight, vast clean uncluttered white bedsheet negative space in upper 42 percent of vertical 9:16 frame, natural skin texture, shallow depth of field, zero text, zero men",
    ),
    (
        "nursery_flatlay",
        "overhead_flatlay",
        "sage_linen",
        "Editorial overhead top-down 35mm flatlay photograph of folded sage-green organic muslin swaddle cloth, soft beige cotton baby booties, and clean glass baby milk bottle arranged neatly in lower 52 percent of a pale sage linen surface, completely open clean calm sage linen negative space filling upper 45 percent of vertical 9:16 frame, crisp daylight, zero text, zero logos",
    ),
    (
        "outdoor_park",
        "outdoor_candid",
        "green_outdoor",
        "Candid 35mm outdoor documentary photograph of a smiling young Vietnamese mother in a crisp white cotton shirt gently cradling her baby while strolling in a sunlit leafy green city park, framed in lower 56 percent of vertical 9:16 frame, airy soft bokeh sunlit green tree canopy and pale sky filling upper 42 percent, natural Asian features, zero men, zero text",
    ),
    (
        "mom_burp_soothe",
        "over_shoulder",
        "gray_modern",
        "Candid 35mm over-the-shoulder lifestyle photograph of a young Vietnamese mother in a soft lavender knit top gently patting her newborn baby upright on her shoulder with a clean white muslin burp cloth, sitting by a modern cool-gray sofa, clean uncluttered pale gray apartment wall filling upper 42 percent of vertical 9:16 frame, soft window light, zero men, zero text",
    ),
    (
        "baby_play_smile",
        "wide_room",
        "pastel_mint",
        "Candid 35mm natural daylight photograph of a cheerful 4-month-old Vietnamese baby doing tummy time on a clean soft pastel-mint foam playmat in a bright minimalist nursery, framed in lower 54 percent of vertical 9:16 frame, smooth uncluttered pastel-mint and white wall filling upper 44 percent, crisp natural lighting, zero text, zero toys with letters",
    ),
    (
        "bottle_feeding",
        "portrait_lower",
        "cool_white",
        "Candid 35mm lifestyle photograph of a gentle young Vietnamese mother in a light blue shirt sitting by a bright white-tiled modern kitchen counter, checking warm milk temperature from a plain unbranded clear baby bottle on her inner wrist, framed in lower 56 percent of vertical 9:16 frame, uncluttered bright white subway tiles filling upper 42 percent, natural daylight, zero text, zero logos, zero men",
    ),
    (
        "sleeping_crib",
        "overhead_flatlay",
        "soft_pink",
        "Candid 35mm high-angle natural daylight photograph of a peaceful Vietnamese newborn baby sleeping on their back in a light birch wooden crib on soft blush-pink and cream cotton sheets, baby positioned in lower 55 percent of vertical 9:16 frame, calm open cream cotton crib sheet negative space filling upper 42 percent, authentic natural skin, zero text",
    ),
    (
        "evening_colic",
        "portrait_lower",
        "evening_lamp",
        "Candid 35mm intimate evening documentary photograph of a serene Vietnamese mother in soft cream cotton loungewear cradling her calm newborn baby near a gentle warm amber bedside lamp, mother and baby framed cleanly in lower 56 percent of vertical 9:16 frame, calm smooth warm taupe bedroom wall filling upper 42 percent, soft natural grain, zero men, zero text",
    ),
    (
        "tummy_massage_care",
        "macro_detail",
        "warm_daylight",
        "Candid 35mm close-up documentary photograph of a Vietnamese mother's gentle hands softly massaging her newborn baby's tummy on a clean cream cotton changing pad after a bath, framed in lower 56 percent of vertical 9:16 frame, soft sunlit airy sheer white curtain bokeh filling upper 42 percent, natural skin tone, zero men, zero text",
    ),
    (
        "mom_cradle_home",
        "wide_room",
        "cool_white",
        "Candid 35mm bright morning daylight photograph of a young Vietnamese mother in a pale mint cotton dress gently rocking her newborn baby beside airy white sheer balcony curtains in a modern apartment, framed in lower 56 percent of vertical 9:16 frame, open sunlit white curtains and pale ceiling filling upper 42 percent, authentic documentary style, zero men, zero text",
    ),
    (
        "bottle_feeding",
        "macro_detail",
        "warm_daylight",
        "Candid 35mm close-up lifestyle photograph of a plain clear unbranded glass baby milk bottle and folded soft white cotton burp cloth resting on a light oak nursery table beside morning window sunlight, objects framed in lower 52 percent of vertical 9:16 frame, calm airy sunlit cream plaster wall filling upper 46 percent, natural film grain, zero text, zero logos",
    ),
    (
        "mom_cradle_home",
        "portrait_lower",
        "soft_pink",
        "Candid 35mm natural daylight photograph of a warm smiling young Vietnamese mother in a dusty-rose cotton blouse holding her newborn baby against her chest near a sunny window, framed in lower 56 percent of vertical 9:16 frame, smooth uncluttered soft cream wall filling upper 42 percent, natural skin texture, zero men, zero text",
    ),
]


def _load_catalog() -> dict[str, list[dict[str, Any]]]:
    if PEXELS_CATALOG_JSON.exists():
        try:
            return json.loads(PEXELS_CATALOG_JSON.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {b: [] for b in EXPAND_PEXELS_QUERIES}


def _save_catalog(catalog: dict[str, list[dict[str, Any]]]) -> None:
    PEXELS_CATALOG_JSON.parent.mkdir(parents=True, exist_ok=True)
    PEXELS_CATALOG_JSON.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")


def _infer_tags_from_meta(item: dict[str, Any], bucket: str) -> tuple[str, str]:
    """Infer reasonable default shot_type & palette for legacy items missing explicit AI Vision tags."""
    blob = f"{item.get('alt', '')} {item.get('reason', '')} {bucket}".lower()
    # Shot type
    if any(k in blob for k in ("feet", "foot", "toes", "hand", "finger", "close-up", "macro")):
        shot = "macro_detail"
    elif any(k in blob for k in ("flatlay", "overhead", "folded", "clothes", "crib", "nursery")):
        shot = "overhead_flatlay" if "flatlay" in blob or "folded" in blob else "wide_room"
    elif any(k in blob for k in ("park", "outdoor", "garden", "stroller", "trees")):
        shot = "outdoor_candid"
    elif any(k in blob for k in ("shoulder", "burp", "patting", "back")):
        shot = "over_shoulder"
    else:
        shot = "portrait_lower"

    # Palette
    if any(k in blob for k in ("park", "green", "garden", "leafy", "tree")):
        pal = "green_outdoor"
    elif any(k in blob for k in ("night", "evening", "lamp", "dim", "dark")):
        pal = "evening_lamp"
    elif any(k in blob for k in ("mint", "pastel")):
        pal = "pastel_mint"
    elif any(k in blob for k in ("sage", "linen")):
        pal = "sage_linen"
    elif any(k in blob for k in ("gray", "grey", "modern")):
        pal = "gray_modern"
    elif any(k in blob for k in ("pink", "rose", "blush")):
        pal = "soft_pink"
    elif any(k in blob for k in ("white", "bright", "bed", "sheet", "light")):
        pal = "cool_white"
    else:
        pal = "warm_daylight"
    return shot, pal


def ensure_catalog_diversity_tags(catalog: dict[str, list[dict[str, Any]]]) -> int:
    """Backfill missing `shot_type`, `palette`, `source` fields cleanly on existing catalog entries."""
    updated = 0
    for bname, items in catalog.items():
        for it in items:
            changed = False
            shot, pal = _infer_tags_from_meta(it, bname)
            if not it.get("shot_type"):
                it["shot_type"] = shot
                changed = True
            if not it.get("palette"):
                it["palette"] = pal
                changed = True
            if not it.get("source"):
                it["source"] = "pexels"
                changed = True
            if changed:
                updated += 1
    return updated


def count_unused_catalog_photos(used_keys: set[str]) -> tuple[int, int]:
    """Return (unused_count, total_count) across all buckets in the verified catalog."""
    cat = _load_catalog()
    total = 0
    unused = 0
    for items in cat.values():
        for it in items:
            total += 1
            if str(it.get("pexels_key") or "") not in used_keys:
                unused += 1
    return unused, total


def _generate_cf_ai_image(prompt: str) -> Image.Image | None:
    acct, tok = _load_cloudflare_creds()
    if not acct or not tok:
        return None
    cf_models = [
        ("@cf/leonardo/lucid-origin", {"prompt": prompt, "width": 576, "height": 1024, "steps": 6}),
        ("@cf/black-forest-labs/flux-1-schnell", {"prompt": prompt, "steps": 4}),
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
            with urllib.request.urlopen(req, timeout=60) as resp:
                ctype = resp.headers.get("Content-Type", "")
                raw = resp.read()
            if "json" in ctype:
                j = json.loads(raw.decode("utf-8"))
                b64 = (j.get("result") or {}).get("image")
                raw = base64.b64decode(b64) if b64 else b""
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            if im.width >= 380 and im.height >= 500:
                return im
        except Exception as exc:
            print(f"[expand] CF AI ({model.split('/')[-1]}) skipped: {str(exc)[:110]}")
            if "429" in str(exc):
                break
            time.sleep(1.0)
    return None


def _expand_ai_photos(
    catalog: dict[str, list[dict[str, Any]]],
    existing_keys: set[str],
    ai_target: int,
) -> tuple[int, int]:
    """Generate multi-angle/multi-BG AI photos via Cloudflare AI & gate EVERY photo via 8-Criteria AI Judge."""
    if ai_target <= 0:
        return 0, 0
    acct, tok = _load_cloudflare_creds()
    if not acct or not tok:
        print("[expand] Skip AI generation: thiếu CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN")
        return 0, 0

    SCENES_AI_DIR.mkdir(parents=True, exist_ok=True)
    added = 0
    rejected = 0

    # Shuffle matrix deterministically by current date/hour so each scheduled run explores fresh angles/palettes
    rng = random.Random(int(time.time() // 60))
    candidates = list(AI_DIVERSE_MATRIX)
    rng.shuffle(candidates)

    max_attempts = min(len(candidates), ai_target * 3)
    consecutive_none = 0
    for idx, (bucket, exp_shot, exp_pal, prompt) in enumerate(candidates[:max_attempts]):
        if added >= ai_target:
            break
        # Add subtle lighting/wardrobe variation seed so repeated slots never look identical
        var_suffix = rng.choice([
            ", soft morning breeze through window",
            ", subtle gentle candid smile, relaxed posture",
            ", crisp clean editorial composition, airy light",
            ", warm authentic home detail, 35mm Kodak Portra tone",
        ])
        full_prompt = prompt + var_suffix
        print(f"[expand:ai] Generating #{idx+1} [{bucket} | {exp_shot} | {exp_pal}]...")
        im = _generate_cf_ai_image(full_prompt)
        if im is None:
            consecutive_none += 1
            if consecutive_none >= 2:
                print("[expand:ai] Cloudflare AI rate-limited/unavailable right now -> switching cleanly to Pexels online!")
                break
            continue
        consecutive_none = 0

        # MANDATORY 8-CRITERIA AI VISION QUALITY JUDGE (strict AI anatomy/hands/zero-men/zero-text check!)
        verdict = judge_single_photo(
            im,
            expected_topic=f"{bucket} ({exp_shot}, {exp_pal})",
            is_ai_generated=True,
            key_offset=idx,
        )
        print(
            f"[expand:ai] Judge verdict: passed={verdict['passed']} score={verdict['total_score']}/100 "
            f"fails={verdict['hard_fails']} shot={verdict['shot_type']} pal={verdict['palette']} | {verdict['reason']}"
        )
        if not verdict["passed"]:
            rejected += 1
            continue

        # Resize cleanly to crisp 720x1280 JPEG (~100KB) so repo stays lightweight & fast
        fit = ImageOps.fit(im, (720, 1280), method=Image.Resampling.LANCZOS, centering=(0.5, 0.46))
        buf = io.BytesIO()
        fit.save(buf, format="JPEG", quality=90)
        digest = hashlib.md5(buf.getvalue()).hexdigest()[:10]
        fname = f"ai_{bucket}_{verdict['shot_type']}_{digest}.jpg"
        akey = f"ai:{fname}"
        if akey in existing_keys:
            continue

        out_file = SCENES_AI_DIR / fname
        out_file.write_bytes(buf.getvalue())
        existing_keys.add(akey)

        entry = {
            "id": f"ai_{digest}",
            "pexels_key": akey,
            "source": "cloudflare_ai",
            "local_rel": f"assets/scenes_ai/{fname}",
            "url": "",
            "alt": f"AI-judged {bucket} {verdict['shot_type']} {verdict['palette']}",
            "top_clean": bool(verdict["top_clean"]),
            "score": int(verdict["score_10"]),
            "ai_judge_score": int(verdict["total_score"]),
            "shot_type": verdict["shot_type"],
            "palette": verdict["palette"],
            "reason": verdict["reason"],
            "bucket": bucket,
            "added_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        }
        catalog.setdefault(bucket, []).append(entry)
        added += 1
        time.sleep(0.8)

    return added, rejected


def _expand_pexels_photos(
    catalog: dict[str, list[dict[str, Any]]],
    existing_keys: set[str],
    pexels_target: int,
) -> tuple[int, int]:
    """Fetch fresh deep-page Pexels portrait candidates & gate EVERY batch via 8-Criteria AI Vision Judge."""
    if pexels_target <= 0:
        return 0, 0
    api_key = _load_pexels_api_key()
    if not api_key:
        print("[expand] Skip Pexels online expansion: thiếu PEXELS_API_KEY")
        return 0, 0

    headers = {"Authorization": api_key, "User-Agent": USER_AGENT}
    # Prioritize buckets with fewest photos first!
    buckets_ordered = sorted(EXPAND_PEXELS_QUERIES.keys(), key=lambda b: len(catalog.get(b, [])))
    rng = random.Random(int(time.time() // 60) + 17)
    added = 0
    rejected = 0
    call_idx = 0

    for bname in buckets_ordered:
        if added >= pexels_target:
            break
        queries = list(EXPAND_PEXELS_QUERIES[bname])
        rng.shuffle(queries)
        is_evening = bname == "evening_colic"

        batch_imgs: list[Image.Image] = []
        batch_meta: list[dict[str, Any]] = []

        for q in queries:
            if len(batch_imgs) >= 6:
                break
            page = rng.randint(1, 5)
            try:
                r = requests.get(
                    "https://api.pexels.com/v1/search",
                    params={"query": q, "orientation": "portrait", "per_page": 25, "page": page},
                    headers=headers,
                    timeout=14,
                )
                if r.status_code != 200:
                    continue
                photos = r.json().get("photos", [])
            except Exception as exc:
                print(f"[expand:pexels] Query '{q}' err: {str(exc)[:80]}")
                continue

            good_ph = []
            for ph in photos:
                pkey = f"pexels:{ph.get('id')}"
                if pkey in existing_keys:
                    continue
                alt = str(ph.get("alt") or "")
                meta_txt = f"{alt} {ph.get('url') or ''}"
                if BAD_MEN_RE.search(meta_txt) or BAD_MISC_RE.search(meta_txt) or OFF_DEMOGRAPHIC_RE.search(meta_txt):
                    continue
                good_ph.append(ph)

            good_ph.sort(key=lambda p: (1 if ASIAN_OR_UNIVERSAL_RE.search(str(p.get("alt") or "")) else 0), reverse=True)
            for ph in good_ph:
                if len(batch_imgs) >= 6:
                    break
                pkey = f"pexels:{ph.get('id')}"
                if pkey in existing_keys:
                    continue
                src = (ph.get("src") or {}).get("large2x") or (ph.get("src") or {}).get("large") or ""
                if not src:
                    continue
                try:
                    ir = requests.get(src, headers={"User-Agent": USER_AGENT}, timeout=14)
                    if ir.status_code != 200 or len(ir.content) < 20_000:
                        continue
                    im = Image.open(io.BytesIO(ir.content)).convert("RGB")
                    sc, _ = _score_online_photo(im, str(ph.get("alt") or ""), is_evening=is_evening)
                    if sc <= 0:
                        continue
                    existing_keys.add(pkey)  # avoid duplicating inside same run
                    batch_imgs.append(im)
                    batch_meta.append({"id": ph.get("id"), "pexels_key": pkey, "url": src, "alt": str(ph.get("alt") or "")})
                except Exception:
                    continue

        if not batch_imgs:
            continue

        print(f"[expand:pexels] Judging {len(batch_imgs)} online candidates for bucket [{bname}] via 8-Criteria AI Judge...")
        verdicts = judge_photo_batch(batch_imgs, bucket=bname, is_ai_generated=False, key_offset=call_idx)
        call_idx += 1

        # Sort highest-scoring verdicts first so a 95/100 photo ALWAYS wins over an 82/100 photo!
        paired = sorted(zip(batch_meta, verdicts), key=lambda pair: int(pair[1].get("total_score", 0)), reverse=True)
        for meta, v in paired:
            if v["passed"] and added < pexels_target:
                entry = {
                    "id": meta["id"],
                    "pexels_key": meta["pexels_key"],
                    "source": "pexels",
                    "url": meta["url"],
                    "alt": meta["alt"],
                    "top_clean": bool(v["top_clean"]),
                    "score": int(v["score_10"]),
                    "ai_judge_score": int(v["total_score"]),
                    "shot_type": v["shot_type"],
                    "palette": v["palette"],
                    "reason": v["reason"],
                    "bucket": bname,
                    "added_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                }
                catalog.setdefault(bname, []).append(entry)
                added += 1
                print(
                    f"  [PASS] {meta['pexels_key']} ({v['total_score']}/100, {v['shot_type']}, {v['palette']}) -> {v['reason']}"
                )
            else:
                rejected += 1
                print(
                    f"  [REJECT] {meta['pexels_key']} ({v['total_score']}/100, fails={v['hard_fails']}) -> {v['reason']}"
                )
        time.sleep(0.8)

    return added, rejected


def expand_photo_bank(target_add: int = 16, ai_count: int = 0, source: str = "pexels") -> dict[str, int]:
    """Expand & AI-judge the Comil photo bank cleanly. Returns summary stats dict."""
    catalog = _load_catalog()
    tagged_legacy = ensure_catalog_diversity_tags(catalog)

    existing_keys: set[str] = set()
    for items in catalog.values():
        for it in items:
            if it.get("pexels_key"):
                existing_keys.add(str(it["pexels_key"]))

    before_total = sum(len(v) for v in catalog.values())
    ai_added = ai_rej = px_added = px_rej = 0

    if source in ("hybrid", "ai"):
        actual_ai = min(target_add, max(0, ai_count)) if source == "hybrid" else target_add
        ai_added, ai_rej = _expand_ai_photos(catalog, existing_keys, actual_ai)

    if source in ("hybrid", "pexels"):
        rem_px = max(0, target_add - ai_added)
        px_added, px_rej = _expand_pexels_photos(catalog, existing_keys, rem_px)

    # Sort every bucket by (top_clean desc, ai_judge_score/score desc)
    for bname, items in catalog.items():
        items.sort(
            key=lambda x: (1 if x.get("top_clean") else 0, int(x.get("ai_judge_score", int(x.get("score", 8)) * 10))),
            reverse=True,
        )

    after_total = sum(len(v) for v in catalog.values())
    if ai_added > 0 or px_added > 0 or tagged_legacy > 0:
        _save_catalog(catalog)

    summary = {
        "before_total": before_total,
        "after_total": after_total,
        "tagged_legacy": tagged_legacy,
        "ai_added": ai_added,
        "ai_rejected": ai_rej,
        "pexels_added": px_added,
        "pexels_rejected": px_rej,
    }
    print(
        f"[expand] DONE: catalog {before_total} -> {after_total} "
        f"(+{px_added} Pexels [rej {px_rej}], +{ai_added} AI [rej {ai_rej}], legacy_tagged={tagged_legacy})"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Expand Comil Short Photo Bank via 100% Real Pexels Photography + 8-Criteria Gemini Vision Judge")
    parser.add_argument("--target", type=int, default=16, help="Tổng số ảnh ĐẠT CHUẨN cần bổ sung thêm")
    parser.add_argument("--ai-count", type=int, default=0, help="Số ảnh AI (mặc định 0 để 100% ảnh chụp thật)")
    parser.add_argument("--source", choices=["pexels", "hybrid", "ai"], default="pexels", help="Nguồn bổ sung ảnh (mặc định pexels)")
    args = parser.parse_args()
    expand_photo_bank(target_add=max(1, args.target), ai_count=max(0, args.ai_count), source=args.source)


if __name__ == "__main__":
    main()
