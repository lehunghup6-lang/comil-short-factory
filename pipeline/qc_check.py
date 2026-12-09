# -*- coding: utf-8 -*-
"""Automated Broadcast Technical QC + 3x3 Safe-Zone Contact Sheet Generator (Linux + Windows)."""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw


def _ffprobe_info(mp4_path: Path) -> dict[str, Any]:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)],
        capture_output=True, text=True, check=True, timeout=20,
    )
    return json.loads(res.stdout)


def _measure_loudness(mp4_path: Path) -> tuple[float, float]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(mp4_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, timeout=30,
    )
    txt = res.stderr
    i_matches = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", txt)
    p_matches = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", txt)
    lufs = float(i_matches[-1]) if i_matches else -99.0
    peak = float(p_matches[-1]) if p_matches else 0.0
    return lufs, peak


def _build_3x3_contact_sheet(mp4_path: Path, dur_s: float, out_png: Path) -> Path:
    timestamps = [0.12] + [round(0.45 + i * ((dur_s - 0.65) / 7.0), 2) for i in range(8)]
    tw, th = 360, 640
    sheet = Image.new("RGB", (tw * 3 + 40, th * 3 + 120), (16, 20, 28))
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), f"QC 3x3 • {mp4_path.name} ({dur_s:.2f}s) — Red/Orange = Safe Zone", fill=(255, 224, 120))

    with tempfile.TemporaryDirectory(prefix="qc_frames_") as tmp:
        for idx, ts in enumerate(timestamps[:9]):
            fp = Path(tmp) / f"f_{idx}.png"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(ts), "-i", str(mp4_path), "-frames:v", "1", str(fp)],
                check=True, timeout=15,
            )
            im = Image.open(fp).convert("RGBA").resize((tw, th), Image.Resampling.LANCZOS)
            ov = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            # Top red zone (0..215), Bottom red zone (1470..1920), Right UI orange zone (910..1080)
            od.rectangle([0, 0, tw, int(215 * th / 1920)], fill=(255, 50, 50, 52))
            od.rectangle([0, int(1470 * th / 1920), tw, th], fill=(255, 50, 50, 52))
            od.rectangle([int(910 * tw / 1080), int(750 * th / 1920), tw, int(1470 * th / 1920)], fill=(255, 175, 40, 58))
            im = Image.alpha_composite(im, ov).convert("RGB")

            col, row = idx % 3, idx // 3
            ox = 10 + col * (tw + 10)
            oy = 40 + row * (th + 24)
            sheet.paste(im, (ox, oy))
            lbl = f"#{idx+1} t={ts:.2f}s" + (" (COVER)" if idx == 0 else "")
            d.text((ox + 4, oy + th + 4), lbl, fill=(225, 232, 240))

    sheet.save(out_png)
    return out_png


def run_qc(mp4_path: Path, out_sheet: Path) -> dict[str, Any]:
    info = _ffprobe_info(mp4_path)
    v_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)

    issues: list[str] = []
    if not v_stream:
        issues.append("Missing video stream")
    if not a_stream:
        issues.append("Missing audio stream")

    dur_s = float(info.get("format", {}).get("duration", 0.0))
    size_mb = mp4_path.stat().st_size / (1024.0 * 1024.0)
    w = int(v_stream.get("width", 0)) if v_stream else 0
    h = int(v_stream.get("height", 0)) if v_stream else 0
    pix_fmt = v_stream.get("pix_fmt", "") if v_stream else ""
    fps_str = v_stream.get("r_frame_rate", "0/1") if v_stream else "0/1"
    num, den = (int(x) for x in fps_str.split("/")) if "/" in fps_str else (0, 1)
    fps = round(num / max(1, den), 2)

    lufs, peak = _measure_loudness(mp4_path)

    if (w, h) != (1080, 1920):
        issues.append(f"Wrong resolution: {w}x{h} != 1080x1920")
    if pix_fmt != "yuv420p":
        issues.append(f"Wrong pix_fmt: {pix_fmt}")
    if abs(fps - 30.0) > 0.5:
        issues.append(f"Wrong FPS: {fps}")
    if not (8.0 <= dur_s <= 13.5):
        issues.append(f"Duration out of short band (8-13.5s): {dur_s:.2f}s")
    if not (-16.8 <= lufs <= -12.0):
        issues.append(f"Loudness out of range: {lufs:.1f} LUFS")
    if peak > -0.5:
        issues.append(f"True peak too hot: {peak:.1f} dBFS")
    if size_mb > 85.0:
        issues.append(f"File too large (>85MB): {size_mb:.1f} MB")

    _build_3x3_contact_sheet(mp4_path, dur_s, out_sheet)

    report = {
        "passed": len(issues) == 0,
        "duration_s": round(dur_s, 2),
        "size_mb": round(size_mb, 2),
        "width": w,
        "height": h,
        "fps": fps,
        "pix_fmt": pix_fmt,
        "lufs": lufs,
        "peak_dbfs": peak,
        "issues": issues,
        "qc_sheet": str(out_sheet),
    }
    status = "PASSED" if report["passed"] else f"FAILED ({issues})"
    print(f"[qc] {mp4_path.name}: {dur_s:.2f}s | {size_mb:.2f}MB | {lufs:.1f} LUFS | Peak {peak:.1f} dBFS -> {status}")
    return report
