# -*- coding: utf-8 -*-
"""Main Orchestrator for Comil Short Factory (GitHub Actions 24/7 + Local CLI).

Examples:
    python -m pipeline.run_factory --count 3
    python -m pipeline.run_factory --idea-id CS-001 --dry-run
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .config import IDEAS_JSON, JOBS_DIR, SPREADSHEET_ID, STATE_FILE, WORKSHEET_NAME
from .expand_photo_bank import count_unused_catalog_photos, expand_photo_bank
from .image_gen import reload_catalog
from .lint_ideas import lint_idea
from .photo_judge import load_gemini_vision_keys
from .publish_drive_sheet import (
    record_row_to_comil_short_sheet,
    send_telegram_report,
    upload_video_to_drive_pool,
)
from .qc_check import run_qc
from .render_short import render_idea_to_video

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

VN_TZ = timezone(timedelta(hours=7))


def load_state() -> dict[str, Any]:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"produced": {}, "total_produced": 0, "last_run_vn": ""}


def save_state(state: dict[str, Any]) -> None:
    state["total_produced"] = len(state.get("produced", {}))
    state["last_run_vn"] = datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S GMT+7")
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def pick_ideas(ideas: list[dict[str, Any]], state: dict[str, Any], count: int, idea_id: str = "") -> list[dict[str, Any]]:
    if idea_id:
        wanted = [t.strip().upper() for t in idea_id.split(",") if t.strip()]
        by_id = {x["id"].upper(): x for x in ideas}
        by_slug = {x["slug"].upper(): x for x in ideas}
        match = [by_id.get(w) or by_slug.get(w) for w in wanted]
        match = [x for x in match if x is not None]
        if not match:
            raise ValueError(f"Không tìm thấy idea '{idea_id}' trong {IDEAS_JSON.name}")
        return match

    produced = state.get("produced", {})
    pending = [x for x in ideas if x["id"] not in produced]
    return pending[:count]


def main() -> None:
    parser = argparse.ArgumentParser(description="Comil Short 10s Autonomous Cloud Factory")
    parser.add_argument("--count", type=int, default=2, help="Số video sản xuất mỗi lượt (mặc định 2)")
    parser.add_argument("--idea-id", type=str, default="", help="Chạy đích danh 1 mã idea (VD: CS-001)")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ render + QC, KHÔNG upload Drive/Sheet")
    parser.add_argument("--skip-telegram", action="store_true", help="Không gửi thông báo Telegram")
    args = parser.parse_args()

    ideas = json.loads(IDEAS_JSON.read_text(encoding="utf-8"))
    state = load_state()
    selected = pick_ideas(ideas, state, count=max(1, args.count), idea_id=args.idea_id.strip())

    if not selected:
        print("[factory] Tất cả 100/100 video trong kế hoạch đã được sản xuất hoàn tất!")
        return

    print(f"[factory] Starting batch: {len(selected)} video(s) | dry_run={args.dry_run} | done_so_far={len(state.get('produced', {}))}/{len(ideas)}")
    summary_lines: list[str] = []
    sample_mp4: Path | None = None
    failures = 0
    # Track up to 260 globally-used catalog IDs (pexels:* and ai:*) + rolling local scenes + rolling palette/shot diversity
    used_pexels: list[str] = list(state.get("used_pexels_ids", [])[-260:])
    recent_local: deque[str] = deque(state.get("last_used_scenes", [])[-8:], maxlen=8)
    recent_palettes: deque[str] = deque(state.get("last_palettes", [])[-2:], maxlen=2)
    recent_shots: deque[str] = deque(state.get("last_shot_types", [])[-2:], maxlen=2)

    # Auto-refill photo bank via 8-Criteria AI Vision Judge whenever unused catalog drops < 25!
    unused_cnt, total_cnt = count_unused_catalog_photos(set(used_pexels))
    print(f"[factory] Verified photo bank status: {unused_cnt} unused / {total_cnt} total")
    if not args.dry_run and unused_cnt < 25 and load_gemini_vision_keys():
        print(f"[factory] Real Pexels photo bank running low ({unused_cnt} < 25) -> Auto-expanding with 100% REAL Pexels photography...")
        try:
            expand_photo_bank(target_add=16, ai_count=0, source="pexels")
            reload_catalog()
        except Exception as exc:
            print(f"[factory] WARN: Auto photo bank refill skipped ({exc})")

    for idea in selected:
        iid = idea["id"]
        print(f"\n==================== {iid} ({idea['pillar']} | Comil={idea['include_comil']}) ====================")
        l_errs = lint_idea(idea)
        if l_errs:
            print(f"[factory] BLOCKED by Compliance Linter: {l_errs}")
            failures += 1
            continue

        job_dir = JOBS_DIR / f"{iid}_{idea['slug']}"
        try:
            excl_set = set(used_pexels) | set(recent_local)
            res = render_idea_to_video(
                idea,
                job_dir,
                exclude_scenes=excl_set,
                exclude_palettes=set(recent_palettes),
                exclude_shot_types=set(recent_shots),
            )
            for sc_name in res.get("used_scenes", []):
                if sc_name.startswith(("pexels:", "ai:", "vn:")):
                    if sc_name not in used_pexels:
                        used_pexels.append(sc_name)
                elif sc_name:
                    recent_local.append(sc_name)
            for pal in res.get("used_palettes", []):
                if pal:
                    recent_palettes.append(pal)
            for st in res.get("used_shot_types", []):
                if st:
                    recent_shots.append(st)
            mp4_path: Path = res["mp4_path"]
            cover_path: Path = res["cover_path"]
            qc_sheet = job_dir / f"qc_sheet_{iid}.png"
            qc = run_qc(mp4_path, qc_sheet)
            (job_dir / "qc_report.json").write_text(json.dumps(qc, ensure_ascii=False, indent=2), encoding="utf-8")

            if not qc["passed"]:
                print(f"[factory] BLOCKED by QC Gate: {qc['issues']}")
                failures += 1
                continue

            if args.dry_run:
                print(f"[factory] DRY-RUN OK: {mp4_path} | K='{idea['title_hashtag']}'")
                summary_lines.append(f"• {iid} [DRY-RUN]: {idea['title_hashtag']}")
                continue

            drive_res = upload_video_to_drive_pool(mp4_path)
            sheet_row = record_row_to_comil_short_sheet(
                idea=idea,
                drive_res=drive_res,
                duration_s=qc["duration_s"],
                size_mb=qc["size_mb"],
            )

            state.setdefault("produced", {})[iid] = {
                "slug": idea["slug"],
                "pillar": idea["pillar"],
                "include_comil": idea["include_comil"],
                "duration_s": qc["duration_s"],
                "size_mb": qc["size_mb"],
                "lufs": qc["lufs"],
                "drive_file_id": drive_res["file_id"],
                "drive_view_link": drive_res["view_link"],
                "sheet_row": sheet_row,
                "title_hashtag": idea["title_hashtag"],
                "produced_at_vn": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S GMT+7"),
            }
            state["used_pexels_ids"] = used_pexels[-280:]
            state["last_used_scenes"] = list(recent_local)
            state["last_palettes"] = list(recent_palettes)
            state["last_shot_types"] = list(recent_shots)
            save_state(state)

            summary_lines.append(f"• {iid} (#{sheet_row}): {idea['title_hashtag']}\n  🔗 {drive_res['view_link']}")
            if sample_mp4 is None and mp4_path.exists():
                sample_mp4 = mp4_path

        except Exception as exc:
            print(f"[factory] ERROR processing {iid}: {exc}")
            failures += 1

    print("\n=== FACTORY RUN SUMMARY ===")
    for ln in summary_lines:
        print(ln)

    # Send 1 concise batch summary + EXACTLY 1 playable sample MP4 video to Telegram (1 video -> send 1, 5 videos -> send 1 + summary!)
    if not args.dry_run and not args.skip_telegram and summary_lines:
        sheet_url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}"
        batch_msg = (
            f"✅ COMIL SHORT — Hoàn tất {len(summary_lines)}/{len(selected)} video "
            f"(Tổng tiến độ: {len(state.get('produced', {}))}/{len(ideas)})\n"
            f"📊 Sheet '{WORKSHEET_NAME}': {sheet_url}\n\n"
            + "\n".join(summary_lines[:15])
        )
        if failures > 0:
            batch_msg += f"\n\n⚠️ Lỗi bỏ qua: {failures} video"
        send_telegram_report(batch_msg, files=[sample_mp4] if sample_mp4 else None)

    if failures > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
