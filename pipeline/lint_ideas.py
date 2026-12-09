# -*- coding: utf-8 -*-
"""Automated Comil Medical Compliance + Multi-Platform Format Linter for all 100 Short ideas."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from .config import IDEAS_JSON

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RED_FLAG_EMOJIS = ["🚨", "⚠️", "❌", "🛑", "❗", "🆘"]

BANNED_PHRASES = [
    "thuốc",
    "hoạt chất",
    "dứt điểm",
    "chữa khỏi",
    "thần dược",
    "cam kết 100%",
    "hiệu quả ngay lập tức",
    "tốt nhất",
    "số 1",
    "hỗn dịch nhỏ giọt",
    "nhập khẩu từ ý",
    "từ ý",
    "vài giọt comil vị dâu",
    "biogaia",
]

PLASTIC_AI_TERMS = ["pixar", "blender", "3d render", "cyberpunk", "neon glow", "hyperrealistic 8k"]
BANNED_MEN_RE = re.compile(r"\b(father|dad|husband|man|male|grandpa|grandfather)\b", re.IGNORECASE)
GAS_TOPIC_RE = re.compile(
    r"ợ hơi|nấc|tích khí|đầy hơi|chướng bụng|bọt khí|khóc dạ đề|ọc sữa|nôn trớ|trào ngược|sôi bụng|xì hơi",
    re.IGNORECASE,
)
AUTO_RESOLVE_RE = re.compile(
    r"(?<!không\s)(?<!chẳng\s)(?<!chưa\s)(tự hết|tự giảm|tự khỏi|tự biến mất|tự tiêu)",
    re.IGNORECASE,
)
# Platform-sensitive medical/organ/graphic words that trigger TikTok/FB Reels/YT Shorts reach suppression (enforced CS-013+)
PLATFORM_SENSITIVE_RE = re.compile(
    r"(?<!\w)(máu|gan|thận|phổi|não|hậu môn|bào tử|clostridium|ngộ độc|tím tái|tiêu chảy|đi viện|bệnh viện|cấp cứu|"
    r"viêm tai|viêm mũi|viêm phổi|viêm ruột|viêm|chết|tiêu diệt|diệt|rách|trầy xước|bỏng|rút lõm|mất nước|axit|"
    r"nhiễm trùng|xuất huyết|co giật|tử vong|bệnh lý|điều trị|chữa bệnh)(?!\w)",
    re.IGNORECASE,
)
PLATFORM_SAFE_EXCEPTIONS_RE = re.compile(r"cẩn thận|não cá vàng", re.IGNORECASE)


def strip_accents(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def check_text_compliance(text: str, field_name: str, errors: list[str]) -> None:
    low = (text or "").lower()
    for bad in BANNED_PHRASES:
        if bad in low:
            errors.append(f"{field_name}: chứa từ cấm '{bad}'")
    for em in RED_FLAG_EMOJIS:
        if em in text:
            errors.append(f"{field_name}: chứa emoji cảnh báo đỏ '{em}'")
    if "**" in text or re.search(r"(^|\s)##+\s", text):
        errors.append(f"{field_name}: chứa ký tự Markdown (** hoặc ##)")
    if "pha vào bình sữa" in low or "nhỏ vào bình sữa" in low:
        if not any(neg in low for neg in ("không", "đừng", "tránh", "cấm", "có nên", "có được")):
            errors.append(f"{field_name}: nghi ngờ hướng dẫn pha Comil vào bình sữa")


def lint_idea(idea: dict) -> list[str]:
    errs: list[str] = []
    iid = idea.get("id", "UNKNOWN")

    required = [
        "id", "slug", "pillar", "include_comil", "surface_id",
        "cover_l1", "cover_l2", "cover_l3",
        "q1_audio", "s1_comment_meta", "s1_comment_text", "s1_answers",
        "s2_comment_meta", "s2_comment_text", "s2_answers",
        "s1_photo_prompt", "fb_reels_caption", "title_hashtag",
    ]
    for k in required:
        if k not in idea or (isinstance(idea[k], str) and not idea[k].strip()):
            errs.append(f"Thiếu trường bắt buộc: {k}")

    if errs:
        return [f"[{iid}] {e}" for e in errs]

    # 1. Cover lines length
    for ck in ("cover_l1", "cover_l2", "cover_l3"):
        val = idea[ck].strip()
        if len(val) > 26:
            errs.append(f"{ck} quá dài ({len(val)} > 26 chars): '{val}'")
        check_text_compliance(val, ck, errs)

    # 2. Q1 Audio (only Question 1 is voiced!)
    q1 = idea["q1_audio"].strip()
    wc = len(q1.split())
    if wc < 9 or wc > 28:
        errs.append(f"q1_audio số từ không tối ưu ({wc} từ, chuẩn 9-28): '{q1}'")
    check_text_compliance(q1, "q1_audio", errs)

    # 3. Screen 1 & 2 comment stickers + 3 airy CapCut answers
    for sc_k in ("s1", "s2"):
        c_txt = idea[f"{sc_k}_comment_text"].strip()
        if len(c_txt) > 68:
            errs.append(f"{sc_k}_comment_text quá dài ({len(c_txt)} > 68): '{c_txt}'")
        check_text_compliance(c_txt, f"{sc_k}_comment_text", errs)
        ans = idea[f"{sc_k}_answers"]
        if not isinstance(ans, list) or len(ans) != 3:
            errs.append(f"{sc_k}_answers phải có đúng 3 dòng")
        else:
            for ai, tup in enumerate(ans, 1):
                if not isinstance(tup, list) or len(tup) != 4:
                    errs.append(f"{sc_k}_answers[{ai}] phải là [pre, hi, post, color_name]")
                    continue
                full_line = f"{tup[0]}{tup[1]}{tup[2]}".strip()
                if len(full_line) > 56:
                    errs.append(f"{sc_k}_answers[{ai}] dài ({len(full_line)} > 56): '{full_line}'")
                check_text_compliance(full_line, f"{sc_k}_answers[{ai}]", errs)

    # 4. Photo prompts Anti-AI & Zero-Men check
    for pk in ("s1_photo_prompt", "s2_photo_prompt"):
        p_val = (idea.get(pk) or "").strip()
        if pk == "s2_photo_prompt" and idea.get("include_comil"):
            continue
        if len(p_val) < 40:
            errs.append(f"{pk} quá ngắn hoặc thiếu")
        low_p = p_val.lower()
        for bad_ai in PLASTIC_AI_TERMS:
            if bad_ai in low_p:
                errs.append(f"{pk} chứa từ khóa AI nhựa '{bad_ai}'")
        men_hits = BANNED_MEN_RE.findall(p_val)
        if men_hits:
            errs.append(f"{pk} chứa nhân vật nam/bố bị cấm ({men_hits})")

    # 4b. 3-Tier Comil Compliance Check (Spotlight vs Soft-Note Màn 2 vs Pure TOFU)
    has_soft_note = bool((idea.get("comil_note") or "").strip())
    if has_soft_note:
        cn_txt = idea["comil_note"].strip()
        if len(cn_txt) > 145:
            errs.append(f"comil_note quá dài ({len(cn_txt)} > 145 chars): '{cn_txt}'")
        check_text_compliance(cn_txt, "comil_note", errs)

    if not idea.get("include_comil"):
        if not has_soft_note and "comil" in idea.get("title_hashtag", "").lower():
            errs.append("include_comil=False (Pure TOFU) nhưng title_hashtag vẫn chứa 'comil'")
        for sc_chk in ("s1_answers", "s2_answers"):
            for ai, tup in enumerate(idea.get(sc_chk, []), 1):
                if "comil" in "".join(tup[:3]).lower():
                    errs.append(f"include_comil=False nhưng {sc_chk}[{ai}] vẫn nhắc 'comil'")
        for ri, blk in enumerate(idea.get("rich_answers", []), 1):
            if "comil" in f"{blk.get('tag','')} {blk.get('text','')}".lower():
                errs.append(f"include_comil=False nhưng rich_answers[{ri}] vẫn nhắc 'comil'")

    # 4c. Medical Gas Rule (CS-011+): Never say 'tự hết / tự giảm / tự khỏi' on gas/burp/hiccup/colic/spitup topics!
    if int(idea.get("order", 999)) >= 11:
        topic_blob = f"{idea.get('q1_audio','')} {idea.get('s1_comment_text','')} {idea.get('slug','')}"
        if GAS_TOPIC_RE.search(topic_blob):
            s1_blob = " ".join("".join(t[:3]) for t in idea.get("s1_answers", []))
            rich_blob = " ".join(f"{b.get('tag','')} {b.get('text','')}" for b in idea.get("rich_answers", []))
            for fld_name, fld_txt in (
                ("s1_answers", s1_blob),
                ("rich_answers", rich_blob),
                ("comil_note", idea.get("comil_note", "")),
                ("fb_reels_caption", idea.get("fb_reels_caption", "")),
            ):
                bad_auto = AUTO_RESOLVE_RE.findall(fld_txt)
                if bad_auto:
                    errs.append(
                        f"{fld_name}: chủ đề khí tích/ợ hơi/nấc cụt KHÔNG được nói '{bad_auto[0]}' — phải nhấn mạnh xử lý phần khí tích trong bụng!"
                    )

    # 4d. Platform Censorship Safety Rule (CS-013+): Ban sensitive organ/blood/graphic/clinical words (máu, gan, thận, não, viêm, chết, diệt...)
    if int(idea.get("order", 999)) >= 13:
        rich_blob = " ".join(f"{b.get('tag','')} {b.get('text','')}" for b in idea.get("rich_answers", []))
        for ri, blk in enumerate(idea.get("rich_answers", []), 1):
            check_text_compliance(f"{blk.get('tag','')} {blk.get('text','')}", f"rich_answers[{ri}]", errs)
        chk_fields = [
            ("cover", f"{idea.get('cover_l1','')} {idea.get('cover_l2','')} {idea.get('cover_l3','')}"),
            ("q1_audio", idea.get("q1_audio", "")),
            ("s1_comment_text", idea.get("s1_comment_text", "")),
            ("s1_answers", " ".join("".join(t[:3]) for t in idea.get("s1_answers", []))),
            ("s2_answers", " ".join("".join(t[:3]) for t in idea.get("s2_answers", []))),
            ("rich_answers", rich_blob),
            ("comil_note", idea.get("comil_note", "")),
            ("title_hashtag", idea.get("title_hashtag", "")),
            ("fb_reels_caption", idea.get("fb_reels_caption", "")),
        ]
        for fld_name, fld_txt in chk_fields:
            cleaned = PLATFORM_SAFE_EXCEPTIONS_RE.sub("", fld_txt or "")
            bad_sens = sorted(set(m.group(0).lower() for m in PLATFORM_SENSITIVE_RE.finditer(cleaned)))
            if bad_sens:
                errs.append(f"{fld_name}: chứa từ nhạy cảm dễ bóp tương tác TikTok/FB/YT {bad_sens}")

    # 5. Column A: fb_reels_caption (legacy Make.com format)
    cap = idea["fb_reels_caption"].strip()
    if len(cap) < 200 or len(cap) > 950:
        errs.append(f"fb_reels_caption độ dài ngoài chuẩn ({len(cap)} chars, chuẩn 200-950)")
    if "#reels" not in cap.lower():
        errs.append("fb_reels_caption thiếu #reels")
    check_text_compliance(cap, "fb_reels_caption", errs)

    # 6. Column K: title_hashtag (STRICTLY Title + Hashtags ONLY, <= 100 chars for YT Shorts / TikTok / Reels!)
    th = idea["title_hashtag"].strip()
    if "\n" in th:
        errs.append("title_hashtag không được xuống dòng (chỉ 1 dòng Tiêu đề + Hashtag)")
    if len(th) < 42 or len(th) > 100:
        errs.append(f"title_hashtag vi phạm độ dài nền tảng ({len(th)} chars, khóa cứng 42..100): '{th}'")
    tags = re.findall(r"#[A-Za-z0-9_]+", th)
    if len(tags) < 3 or len(tags) > 5:
        errs.append(f"title_hashtag cần 3-5 hashtag không dấu (hiện có {len(tags)}): '{th}'")
    for tg in tags:
        if tg != tg.lower():
            errs.append(f"Hashtag nên viết thường chuẩn đa nền tảng: '{tg}'")
    if re.search(r"#[^\s]*[^\x00-\x7F]", th):
        errs.append(f"title_hashtag có hashtag chứa dấu tiếng Việt: '{th}'")
    title_only = re.sub(r"\s*#[A-Za-z0-9_]+", "", th).strip()
    letters = [c for c in title_only if c.isalpha()]
    if letters and (sum(1 for c in letters if c.isupper()) / len(letters)) > 0.65:
        errs.append(f"title_hashtag không nên viết IN HOA toàn bộ (dễ giảm reach TikTok/Shorts): '{title_only}'")
    check_text_compliance(th, "title_hashtag", errs)

    return [f"[{iid}] {e}" for e in errs]


def lint_all(ideas_path: Path = IDEAS_JSON) -> tuple[bool, list[str]]:
    ideas = json.loads(ideas_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    seen_ids, seen_slugs, seen_titles = set(), set(), []

    for idea in ideas:
        errors.extend(lint_idea(idea))
        iid, slug = idea.get("id", ""), idea.get("slug", "")
        if iid in seen_ids:
            errors.append(f"[{iid}] Trùng ID")
        seen_ids.add(iid)
        if slug in seen_slugs:
            errors.append(f"[{iid}] Trùng slug '{slug}'")
        seen_slugs.add(slug)

        norm_q = strip_accents(idea.get("q1_audio", "")).lower()
        for prev_id, prev_q in seen_titles:
            if SequenceMatcher(None, norm_q, prev_q).ratio() >= 0.84:
                errors.append(f"[{iid}] Câu hỏi quá giống [{prev_id}]: '{idea.get('q1_audio')}'")
        seen_titles.append((iid, norm_q))

    # 7. Global cadence check: Dedicated Comil Spotlight <= 40% & ZERO consecutive full Comil videos!
    comil_indices = [idx for idx, it in enumerate(ideas) if it.get("include_comil")]
    if len(comil_indices) > 40:
        errors.append(f"[GLOBAL] Tỷ lệ video Chuyên Comil quá dày ({len(comil_indices)}/{len(ideas)}, tối đa 40%)")
    for a, b in zip(comil_indices, comil_indices[1:]):
        if (b - a) < 2:
            errors.append(
                f"[GLOBAL] Video Chuyên Comil đứng liền kề nhau ({ideas[a]['id']} và {ideas[b]['id']}, cần cách ít nhất 1 video khác)"
            )

    return (len(errors) == 0), errors


if __name__ == "__main__":
    ok, errs = lint_all()
    ideas = json.loads(IDEAS_JSON.read_text(encoding="utf-8"))
    comil_cnt = sum(1 for x in ideas if x.get("include_comil"))
    soft_cnt = sum(1 for x in ideas if (not x.get("include_comil")) and bool((x.get("comil_note") or "").strip()))
    print(f"Checked {len(ideas)} ideas (Spotlight={comil_cnt}, SoftNote={soft_cnt}, PureTOFU={len(ideas)-comil_cnt-soft_cnt})")
    if ok:
        print("ALL IDEAS PASSED 100% COMPLIANCE & MULTI-PLATFORM LINT!")
        sys.exit(0)
    else:
        print(f"FAILED with {len(errs)} error(s):")
        for e in errs[:40]:
            print("  -", e)
        sys.exit(1)
