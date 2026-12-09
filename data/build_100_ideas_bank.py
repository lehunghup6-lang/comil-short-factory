# -*- coding: utf-8 -*-
"""Assemble, 3-TOFU:1-Comil interleave, lint, and export the Master 100 Comil Short Ideas Bank."""
from __future__ import annotations

import csv
import json
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.batch1_non_tro import IDEAS_P1_NON_TRO
from data.batch2_khoc_da_de import IDEAS_P2_KHOC_DA_DE
from data.batch3_vo_o_hoi import IDEAS_P3_VO_O_HOI
from data.batch4_day_hoi_tieu_hoa import IDEAS_P4_DAY_HOI_TIEU_HOA
from data.batch5_comil_giai_phap import IDEAS_P5_COMIL_GIAI_PHAP
from data.comil_enrichment import apply_comil_enrichment
from pipeline.config import IDEAS_CSV, IDEAS_JSON, IDEAS_MD, PILLAR_META
from pipeline.lint_ideas import lint_all

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def _interleave_3_tofu_1_comil(buckets: list[list[dict]]) -> list[dict]:
    """Build strict [TOFU, TOFU, TOFU, Comil] 4-slot cadence while rotating pillars cleanly."""
    tofu_queues = [deque(x for x in b if not x["include_comil"]) for b in buckets]
    comil_queues = [deque(x for x in b if x["include_comil"]) for b in buckets]

    total_tofu = sum(len(q) for q in tofu_queues)
    total_comil = sum(len(q) for q in comil_queues)
    assert total_tofu == 75 and total_comil == 25, f"Expected 75 TOFU / 25 Comil, got {total_tofu}/{total_comil}"

    # Build ordered 75-item TOFU stream rotating across the 5 pillars (largest remaining queue prioritized if tie-broken by rotation)
    tofu_stream: list[dict] = []
    t_ptr = 0
    while len(tofu_stream) < total_tofu:
        # Try rotating P1->P2->P3->P4->P5 naturally
        picked = None
        for step in range(len(tofu_queues)):
            idx = (t_ptr + step) % len(tofu_queues)
            if tofu_queues[idx]:
                picked = tofu_queues[idx].popleft()
                t_ptr = (idx + 1) % len(tofu_queues)
                break
        assert picked is not None
        tofu_stream.append(picked)

    # Build ordered 25-item Comil stream rotating P5 with P1/P2/P3/P4 (13 from P5, 3 each from P1..P4 -> exact alternating P5 / non-P5!)
    p5_comil = comil_queues[4]
    other_comil_queues = comil_queues[:4]
    other_comil: list[dict] = []
    o_ptr = 0
    while sum(len(q) for q in other_comil_queues) > 0:
        for step in range(4):
            idx = (o_ptr + step) % 4
            if other_comil_queues[idx]:
                other_comil.append(other_comil_queues[idx].popleft())
                o_ptr = (idx + 1) % 4
                break
    other_q = deque(other_comil)

    comil_stream: list[dict] = []
    for k in range(total_comil):
        if k % 2 == 0 and p5_comil:
            comil_stream.append(p5_comil.popleft())
        elif other_q:
            comil_stream.append(other_q.popleft())
        elif p5_comil:
            comil_stream.append(p5_comil.popleft())

    # Assemble 25 blocks of [TOFU, TOFU, TOFU, Comil] = 100 videos!
    merged: list[dict] = []
    t_i = 0
    for c_i in range(25):
        block = [tofu_stream[t_i], tofu_stream[t_i + 1], tofu_stream[t_i + 2], comil_stream[c_i]]
        t_i += 3
        for raw_item in block:
            item = dict(raw_item)
            seq = len(merged) + 1
            item["id"] = f"CS-{seq:03d}"
            item["order"] = seq
            item["cover_theme_idx"] = (seq - 1) % 3
            if item["include_comil"]:
                # Alternate strictly between the 2 official real Comil studio photos (0=CleanWhite, 1=PinkBlue)
                item["surface_id"] = c_i % 2
            merged.append(item)

    return merged


def main() -> None:
    buckets = [
        IDEAS_P1_NON_TRO,
        IDEAS_P2_KHOC_DA_DE,
        IDEAS_P3_VO_O_HOI,
        IDEAS_P4_DAY_HOI_TIEU_HOA,
        IDEAS_P5_COMIL_GIAI_PHAP,
    ]
    assert all(len(b) == 20 for b in buckets), [len(b) for b in buckets]

    merged = _interleave_3_tofu_1_comil(buckets)
    merged = apply_comil_enrichment(merged)
    IDEAS_JSON.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")

    # Export UTF-8 BOM CSV for Excel/Sheets review
    csv_cols = [
        "id", "order", "pillar", "include_comil", "comil_tier", "surface_id",
        "cover_l1", "cover_l2", "cover_l3", "q1_audio",
        "s1_comment_text", "comil_note", "title_hashtag", "title_hashtag_len", "slug",
    ]
    with open(IDEAS_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols)
        w.writeheader()
        for it in merged:
            row = {k: it.get(k, "") for k in csv_cols if k != "title_hashtag_len"}
            row["title_hashtag_len"] = len(it["title_hashtag"])
            w.writerow(row)

    # Export clean Markdown 100-video Master Roadmap
    comil_cnt = sum(1 for x in merged if x["include_comil"])
    soft_cnt = sum(1 for x in merged if (not x["include_comil"]) and bool(x.get("comil_note")))
    tofu_cnt = len(merged) - comil_cnt - soft_cnt
    md_lines = [
        "# KẾ HOẠCH 100 VIDEO NGẮN 10S KÊNH COMIL (NATIVE CAPCUT / ANTI-AI)",
        "",
        f"- **Tổng số video:** `{len(merged)}` video (`5` trụ cột, giữ nguyên cố định `CS-001`..`CS-021`, nâng cấp phễu 3 tầng từ `CS-022`..`CS-100`).",
        f"- **Phễu 3 tầng tự nhiên:** `{comil_cnt}` video **Chuyên giới thiệu Comil** (không bao giờ xếp 2 bài liên tiếp) + `{soft_cnt}` video **Kiến thức + 1 dòng nhỏ gợi ý Comil ở Màn 2** + `{tofu_cnt}` video **Thuần Kiến Thức Mẹ & Bé (TOFU)**.",
        "- **Quy chuẩn hình ảnh:** 100% hình Mẹ & Bé châu Á / góc chăm bé đa dạng màu sắc; **KHÔNG dùng ảnh đàn ông/bố bế bé**; video Chuyên Comil dùng **ảnh chụp studio hộp Comil Việt Nam chính hãng độ phân giải cao**.",
        "- **Định dạng chuẩn:** `~10–12s`, `9:16 (1080×1920)`, bìa `0:00` tạp chí sáng tự nhiên, **Màn 1 giọng Leda (`gemini-3.1-flash-tts-preview`) đọc duy nhất câu hỏi 1**, **Màn 2 tắt voice AI & bỏ phụ đề đáy** (thuần nhạc Piano nổi tiếng + đọc giải đáp & gợi ý Comil phần sau).",
        "- **Đồng bộ tự động:** Google Drive (`Comil Short`) + Google Sheet tab **`Comil Short`** (10 cột cũ + cột **K: `Tiêu đề + Hashtag`** chuẩn `<= 100 ký tự`).",
        "",
        "## Danh Sách Chi Tiết 100 Video (Phễu 3 Tầng Comil)",
        "",
        "| Mã | Trụ cột | Tầng | Câu hỏi mở đầu (Voice Màn 1) | Cột K: Tiêu đề + Hashtag (<= 100 ký tự) | Độ dài |",
        "| :---: | :--- | :---: | :--- | :--- | :---: |",
    ]
    for it in merged:
        p_name = PILLAR_META[it["pillar"]]["name"]
        badge = "Chuyên Comil" if it["include_comil"] else ("Gợi ý Comil M2" if it.get("comil_note") else "Thuần TOFU")
        th = it["title_hashtag"]
        md_lines.append(f"| `{it['id']}` | {p_name} | `{badge}` | {it['q1_audio']} | {th} | {len(th)} |")

    IDEAS_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"[OK] Built {len(merged)} ideas (Spotlight={comil_cnt}, SoftNote={soft_cnt}, PureTOFU={tofu_cnt})")
    print(f"  - JSON: {IDEAS_JSON}")
    print(f"  - CSV : {IDEAS_CSV}")
    print(f"  - MD  : {IDEAS_MD}")

    ok, errs = lint_all(IDEAS_JSON)
    if ok:
        print("[PASS] 100/100 IDEAS PASSED COMPLIANCE & MULTI-PLATFORM LINT!")
    else:
        print(f"[FAIL] {len(errs)} lint error(s):")
        for e in errs:
            print("  -", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
