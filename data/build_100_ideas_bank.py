# -*- coding: utf-8 -*-
"""Assemble, round-robin interleave, lint, and export the Master 100 Comil Short Ideas Bank."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.batch1_non_tro import IDEAS_P1_NON_TRO
from data.batch2_khoc_da_de import IDEAS_P2_KHOC_DA_DE
from data.batch3_vo_o_hoi import IDEAS_P3_VO_O_HOI
from data.batch4_day_hoi_tieu_hoa import IDEAS_P4_DAY_HOI_TIEU_HOA
from data.batch5_comil_giai_phap import IDEAS_P5_COMIL_GIAI_PHAP
from pipeline.config import IDEAS_CSV, IDEAS_JSON, IDEAS_MD, PILLAR_META
from pipeline.lint_ideas import lint_all

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    buckets = [
        IDEAS_P1_NON_TRO,
        IDEAS_P2_KHOC_DA_DE,
        IDEAS_P3_VO_O_HOI,
        IDEAS_P4_DAY_HOI_TIEU_HOA,
        IDEAS_P5_COMIL_GIAI_PHAP,
    ]
    assert all(len(b) == 20 for b in buckets), [len(b) for b in buckets]

    # Round-robin interleave across all 5 pillars so consecutive videos stay fresh & diverse!
    merged: list[dict] = []
    seq = 1
    for i in range(20):
        for b in buckets:
            item = dict(b[i])
            item["id"] = f"CS-{seq:03d}"
            item["order"] = seq
            item["cover_theme_idx"] = (seq - 1) % 3
            merged.append(item)
            seq += 1

    IDEAS_JSON.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")

    # Export UTF-8 BOM CSV for Excel/Sheets review
    csv_cols = [
        "id", "order", "pillar", "include_comil", "surface_id",
        "cover_l1", "cover_l2", "cover_l3", "q1_audio",
        "s1_comment_text", "s2_comment_text", "title_hashtag", "title_hashtag_len", "slug",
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
    tofu_cnt = len(merged) - comil_cnt
    md_lines = [
        "# KẾ HOẠCH 100 VIDEO NGẮN 10S KÊNH COMIL (NATIVE CAPCUT / ANTI-AI)",
        "",
        f"- **Tổng số video:** `{len(merged)}` video (`5` trụ cột × `20` video, xoay vòng xen kẽ không lặp chủ đề).",
        f"- **Tỷ lệ cân bằng tự nhiên:** `{comil_cnt}` video lồng ghép giải pháp **Comil** đúng ngữ cảnh + `{tofu_cnt}` video **Thuần Kiến Thức Mẹ & Bé (TOFU)**.",
        "- **Định dạng chuẩn:** `~9.9s`, `9:16 (1080×1920)`, bìa `0:00` tạp chí sáng tự nhiên, **Màn 1 chỉ đọc duy nhất câu hỏi 1**, **Màn 2 tắt voice AI & bỏ phụ đề đáy** (thuần nhạc Piano Acoustic mộc + đọc giải đáp trên màn hình).",
        "- **Đồng bộ tự động:** Google Drive (`Comil Short`) + Google Sheet tab **`Comil Short`** (10 cột cũ + cột **K: `Tiêu đề + Hashtag`** chuẩn `<= 100 ký tự` cho YouTube Shorts / TikTok / FB Reels / IG Reels).",
        "",
        "## Danh Sách Chi Tiết 100 Video (Xoay Vòng 5 Trụ Cột)",
        "",
        "| Mã | Trụ cột | Loại | Câu hỏi mở đầu (Voice Màn 1) | Cột K: Tiêu đề + Hashtag (<= 100 ký tự) | Độ dài |",
        "| :---: | :--- | :---: | :--- | :--- | :---: |",
    ]
    for it in merged:
        p_name = PILLAR_META[it["pillar"]]["name"]
        badge = "Comil" if it["include_comil"] else "TOFU"
        th = it["title_hashtag"]
        md_lines.append(f"| `{it['id']}` | {p_name} | `{badge}` | {it['q1_audio']} | {th} | {len(th)} |")

    IDEAS_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"[OK] Built {len(merged)} ideas (Comil={comil_cnt}, TOFU={tofu_cnt})")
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
