# -*- coding: utf-8 -*-
"""Comil Native CapCut / Anti-AI 10s Renderer (100% Cross-Platform Linux GitHub Actions + Windows).

Key Rules Enforced:
- 0.40s locked 0:00 Natural Daylight Editorial cover (zero dark clickbait frames, zero neon arrows).
- Screen 1 (~4.75s): Voices ONLY Question 1 (Podcast Warmth EQ + subtle breath) + TikTok comment sticker + 3 pastel CapCut answer lines + soft CapCut bottom subtitle.
- Screen 2 (~4.75s): ZERO AI voice, ZERO dark bottom scrim, ZERO bottom subtitle! Real CC BY 3.0 solo acoustic piano swells softly while viewer reads Q2 + 3 answer lines above either calibrated sunlit real tabletop + authentic Comil Trio (2-layer Contact Shadow, zero Rim Glow) OR bespoke candid parenting photo (for Pure TOFU videos).
- Dynamic 12fps 35mm film grain (sigma=4.0) + organic non-periodic micro-handheld drift (±3px).
- Audio mastered to -14 LUFS / -1.5 dBTP, MP4 30fps CFR yuv420p +faststart -map_metadata -1.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from .config import (
    BGM_DIR,
    COMIL_STUDIO_PHOTOS,
    COMIL_TRIO_ALPHA_PNG,
    COVER_DURATION_S,
    COVER_FRAMES,
    COVER_THEMES,
    FONTS_DIR,
    FPS,
    H,
    PIANO_BGM_PATH,
    PILLAR_META,
    SAFE_CX,
    SAMPLE_RATE,
    SUB_H,
    SUB_W,
    SUB_X,
    SUB_Y,
    TTS_VOICE,
    W,
)
from .image_gen import generate_candid_photo

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PASTEL_HIGHLIGHTS = {
    "pink": (255, 198, 218),
    "cyan": (168, 238, 244),
    "amber": (255, 230, 150),
    "mint": (174, 242, 214),
}

COMPOUND_PAIRS = {
    ("mẹ", "ơi"), ("có", "phải"), ("sữa", "mẹ"), ("mẹ", "nóng"), ("ọc", "sữa"),
    ("không", "ạ"), ("làm", "sao"), ("đầy", "hơi"), ("bớt", "ọc"), ("vỗ", "ợ"),
    ("ợ", "hơi"), ("khóc", "dạ"), ("dạ", "đề"), ("trẻ", "sơ"), ("sơ", "sinh"),
    ("kháng", "sinh"), ("men", "vi"), ("vi", "sinh"), ("bọt", "khí"), ("nôn", "trớ"),
    ("dạ", "dày"), ("bình", "sữa"), ("táo", "bón"), ("vặn", "mình"), ("rặn", "đỏ"),
}


def load_font(fname: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONTS_DIR / fname
    if p.exists():
        return ImageFont.truetype(str(p), size)
    for fb in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
    ):
        if os.path.exists(fb):
            return ImageFont.truetype(fb, size)
    return ImageFont.load_default()


def ease_out_cubic(x: float) -> float:
    t = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - t) ** 3


def strip_punct(w: str) -> str:
    return w.strip(",.?!:;\"'()[]—–")


# ==============================================================================
# 1. VIETNAMESE TTS PRONUNCIATION NORMALIZATION & CLEAN NUMPY TRIMMING
# ==============================================================================
def normalize_comil_tts_text(text: str) -> str:
    s = text
    replacements = [
        (r"\bSaccharomyces\s+boulardii\b", "sắc ca rô mi xét bu lác đi"),
        (r"\bS\.\s*boulardii\b", "bu lác đi"),
        (r"\bSimethicone\b", "si mê thi côn"),
        (r"\bComil\b", "cô min"),
        (r"\bColic\b", "cô lích"),
        (r"\bLactose\b", "lắc tô dơ"),
        (r"\bD3K2\b", "đê ba ca hai"),
        (r"\b5S\b", "năm ét"),
        (r"\bWHO\b", "vê kép hát ô"),
        (r"\bI-L-U\b", "ai eo u"),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)
    return s


def trim_tts_wav_cleanly(mp3_path: Path, raw_wav: Path) -> tuple[float, float]:
    """Decode MP3 -> mono 44.1kHz PCM16 WAV & trim leading/trailing silence at -52.8 dBFS (preserves VN tones)."""
    tmp_wav = raw_wav.with_name(raw_wav.stem + "_tmp.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3_path), "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(tmp_wav)],
        check=True,
    )
    with wave.open(str(tmp_wav), "rb") as wf:
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).copy()
    try:
        tmp_wav.unlink()
    except OSError:
        pass

    if len(pcm) == 0:
        raise RuntimeError("Empty TTS PCM")

    nz = np.where(np.abs(pcm) > 75)[0]
    if len(nz) > 0:
        start = max(0, int(nz[0]) - int(0.035 * SAMPLE_RATE))
        end = min(len(pcm), int(nz[-1]) + int(0.095 * SAMPLE_RATE))
    else:
        start, end = 0, len(pcm)

    seg = pcm[start:end].astype(np.float32)
    fi = min(int(0.020 * SAMPLE_RATE), len(seg) // 3)
    fo = min(int(0.045 * SAMPLE_RATE), len(seg) // 3)
    if fi > 0:
        seg[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    if fo > 0:
        seg[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    out_i16 = np.clip(seg, -32767, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(out_i16.tobytes())

    return len(out_i16) / float(SAMPLE_RATE), start / float(SAMPLE_RATE)


def align_display_words(raw_words: list[dict[str, Any]], display_text: str, total_dur_s: float) -> list[dict[str, Any]]:
    """Map TTS WordBoundary timings cleanly onto exact display Vietnamese tokens with full punctuation."""
    tokens = [t for t in re.split(r"\s+", display_text.strip()) if t]
    if not tokens:
        return []
    if len(raw_words) == len(tokens):
        return [
            {
                "text": tok,
                "display_text": tok,
                "offset_s": round(max(0.0, rw["offset_s"]), 3),
                "duration_s": round(max(0.06, rw["duration_s"]), 3),
            }
            for tok, rw in zip(tokens, raw_words)
        ]

    # Weighted proportional alignment when multi-syllable brand mappings (e.g. Comil -> cô min) change word count
    sp_start = max(0.0, raw_words[0]["offset_s"]) if raw_words else 0.0
    sp_end = (
        min(total_dur_s, max(raw_words[-1]["offset_s"] + raw_words[-1]["duration_s"], sp_start + 0.35))
        if raw_words
        else total_dur_s
    )
    span = max(0.3, sp_end - sp_start)
    weights = []
    for tok in tokens:
        low = strip_punct(tok).lower()
        if "saccharomyces" in low:
            weights.append(12)
        elif "boulardii" in low:
            weights.append(9)
        elif "simethicone" in low:
            weights.append(10)
        elif "comil" in low or "colic" in low or "lactose" in low:
            weights.append(6)
        else:
            weights.append(max(2, len(re.sub(r"[^\w\u00C0-\u1EF9]", "", tok))))
    wsum = float(sum(weights))
    cur = sp_start
    aligned = []
    for tok, wt in zip(tokens, weights):
        d = span * (wt / wsum)
        aligned.append({"text": tok, "display_text": tok, "offset_s": round(cur, 3), "duration_s": round(d, 3)})
        cur += d
    return aligned


async def synthesize_q1_voice(q1_text: str, audio_dir: Path) -> dict[str, Any]:
    """Synthesize ONLY Question 1 with adaptive human cadence (+12%..+18%) + Podcast Warmth EQ."""
    audio_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = audio_dir / "q1.mp3"
    raw_wav = audio_dir / "q1_raw.wav"
    eq_wav = audio_dir / "q1_eq.wav"

    wc = len(q1_text.split())
    rate = "+12%" if wc <= 18 else ("+16%" if wc <= 23 else "+19%")
    pitch = "+2Hz"
    tts_input = normalize_comil_tts_text(q1_text)

    last_err: Exception | None = None
    raw_words: list[dict[str, Any]] = []
    for attempt in range(10):
        try:
            voice_try = TTS_VOICE if attempt < 7 else "vi-VN-HoaiMyNeural"
            boundary_try = "WordBoundary" if attempt < 6 else "SentenceBoundary"
            comm = edge_tts.Communicate(tts_input, voice_try, rate=rate, pitch=pitch, boundary=boundary_try)
            raw_words = []
            buf = bytearray()

            async def _fetch():
                async for ch in comm.stream():
                    if ch["type"] == "audio":
                        buf.extend(ch["data"])
                    elif ch["type"] == "WordBoundary":
                        raw_words.append(
                            {
                                "text": ch["text"],
                                "offset_s": ch["offset"] / 10_000_000.0,
                                "duration_s": ch["duration"] / 10_000_000.0,
                            }
                        )

            await asyncio.wait_for(_fetch(), timeout=18.0)
            if len(buf) < 600:
                raise RuntimeError("Empty TTS audio buffer")
            mp3_path.write_bytes(bytes(buf))
            break
        except Exception as exc:
            last_err = exc
            print(f"[tts] retry {attempt+1}: {exc}")
            await asyncio.sleep(1.2)
    else:
        raise RuntimeError(f"edge-tts failed after 10 attempts: {last_err}")

    dur_s, trim_start = trim_tts_wav_cleanly(mp3_path, raw_wav)
    for rw in raw_words:
        rw["offset_s"] = max(0.0, rw["offset_s"] - trim_start)

    # Podcast Warmth EQ + subtle bedroom reflection (removes synthetic TTS sibilance)
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(raw_wav),
            "-af", "highpass=f=85,equalizer=f=220:t=q:w=1.2:g=2.4,equalizer=f=3000:t=q:w=1.4:g=1.2,highshelf=f=8200:g=-4.0,aecho=0.85:0.88:18:0.07",
            "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
            str(eq_wav),
        ],
        check=True,
    )

    words = align_display_words(raw_words, q1_text, dur_s)
    print(f"[tts] Q1 ({rate}, {pitch}): {dur_s:.2f}s -> {q1_text}")
    return {"full_text": q1_text, "duration_s": dur_s, "words": words, "wav_path": eq_wav}


def read_wav_f32(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def load_audio_f32(path: Path) -> np.ndarray:
    """Load any .wav or .mp3 BGM cleanly as mono 44.1kHz float32 PCM."""
    if path.suffix.lower() == ".wav":
        return read_wav_f32(path)
    proc = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(path), "-ar", str(SAMPLE_RATE), "-ac", "1", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def select_rotating_bgm(seed_int: int) -> Path | None:
    """Rotate cleanly across all royalty-free BGM tracks in assets/audio/bgm/ (never repeats back-to-back)."""
    tracks: list[Path] = []
    if BGM_DIR.exists():
        tracks = sorted(
            p for p in BGM_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in (".mp3", ".wav") and p.stat().st_size > 20_000
        )
    if tracks:
        return tracks[(max(1, seed_int) - 1) % len(tracks)]
    return PIANO_BGM_PATH if PIANO_BGM_PATH.exists() else None


def build_organic_master_audio(q1_res: dict[str, Any], audio_dir: Path, seed_int: int) -> tuple[float, list[dict[str, Any]], Path]:
    """Mix Q1 voice (Màn 1) + real solo Acoustic Piano with smooth sidechain release into silent Màn 2 (-14 LUFS)."""
    raw_wav = audio_dir / "master_raw.wav"
    norm_wav = audio_dir / "master_norm.wav"

    lead_in_s = 0.10
    s1_speech_s = float(q1_res["duration_s"])
    s1_pad = round(max(1.05, min(1.65, 4.75 - (lead_in_s + s1_speech_s))), 2)
    s1_dur = round(lead_in_s + s1_speech_s + s1_pad, 3)
    s2_dur = round(max(4.40, min(4.95, 9.95 - (COVER_DURATION_S + s1_dur))), 2)

    timings = [
        {
            "idx": 0,
            "start_s": COVER_DURATION_S,
            "end_s": round(COVER_DURATION_S + s1_dur, 3),
            "dur_s": s1_dur,
            "speech_start_s": round(COVER_DURATION_S + lead_in_s, 3),
            "res": q1_res,
        },
        {
            "idx": 1,
            "start_s": round(COVER_DURATION_S + s1_dur, 3),
            "end_s": round(COVER_DURATION_S + s1_dur + s2_dur, 3),
            "dur_s": s2_dur,
            "speech_start_s": None,
            "res": None,  # Màn 2: ZERO AI voice, pure solo acoustic piano!
        },
    ]

    total_s = timings[-1]["end_s"]
    n_tot = int(round(total_s * SAMPLE_RATE))
    rng_a = np.random.default_rng(2026 + seed_int)

    voice_track = np.zeros(n_tot, dtype=np.float32)
    v = read_wav_f32(q1_res["wav_path"]) * 0.94
    i0 = int(round(timings[0]["speech_start_s"] * SAMPLE_RATE))
    i1 = min(n_tot, i0 + len(v))
    if i1 > i0:
        voice_track[i0:i1] += v[: i1 - i0]

    # Subtle 110ms natural breath before Q1 speech
    bl = int(0.11 * SAMPLE_RATE)
    tb = np.arange(bl, dtype=np.float32) / SAMPLE_RATE
    bk = np.hanning(25).astype(np.float32)
    bk /= bk.sum()
    breath = np.convolve(rng_a.standard_normal(bl).astype(np.float32), bk, mode="same") * np.sin(math.pi * tb / 0.11) * 0.011
    b0 = max(0, i0 - int(0.12 * SAMPLE_RATE))
    b1 = min(n_tot, b0 + bl)
    if b1 > b0:
        voice_track[b0:b1] += breath[: b1 - b0]

    # Rotating Royalty-Free BGM Pool (6 distinct TikTok-vibe Mẹ & Bé acoustic/lo-fi tracks, zero copyright risk!)
    bgm_path = select_rotating_bgm(seed_int)
    bgm_name = bgm_path.name if bgm_path else "none"
    if bgm_path and bgm_path.exists():
        piano_full = load_audio_f32(bgm_path)
        # Rotate musical phrase subtly across cycles so later videos using the same track start on a fresh phrase
        cycle_idx = (max(1, seed_int) - 1) // 6
        max_off = max(1, len(piano_full) - n_tot - 1)
        off = (cycle_idx * int(4.5 * SAMPLE_RATE)) % max_off if len(piano_full) > n_tot + SAMPLE_RATE else 0
        piano = piano_full[off : off + n_tot].copy()
        if len(piano) < n_tot:
            piano = np.tile(piano_full, (n_tot // len(piano_full)) + 2)[:n_tot].copy()
        rms_p = float(np.sqrt(np.mean(piano ** 2)) + 1e-6)
        piano *= (0.072 / rms_p)

        win = int(0.28 * SAMPLE_RATE)
        env = np.convolve(np.abs(voice_track), np.ones(win, dtype=np.float32) / win, mode="same")
        duck = 1.0 - 0.64 * np.clip(env / 0.045, 0.0, 1.0)
        piano *= duck
        fi = min(n_tot, int(0.35 * SAMPLE_RATE))
        fo = min(n_tot, int(0.75 * SAMPLE_RATE))
        piano[:fi] *= np.linspace(0.25, 1.0, fi, dtype=np.float32)
        piano[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    else:
        piano = np.zeros(n_tot, dtype=np.float32)

    # Analog room tone (-53 dBFS) + soft opening breeze
    rk = np.hanning(19).astype(np.float32)
    rk /= rk.sum()
    room_tone = np.convolve(rng_a.standard_normal(n_tot).astype(np.float32), rk, mode="same") * 0.0020

    sfx = np.zeros(n_tot, dtype=np.float32)
    wl = int(0.22 * SAMPLE_RATE)
    tw = np.arange(wl, dtype=np.float32) / SAMPLE_RATE
    wk = np.hanning(55).astype(np.float32)
    wk /= wk.sum()
    soft_sw = np.convolve(rng_a.standard_normal(wl).astype(np.float32), wk, mode="same") * np.sin(math.pi * tw / 0.22) * 0.052
    s0 = int(0.02 * SAMPLE_RATE)
    sfx[s0 : s0 + wl] += soft_sw

    mix = np.clip(voice_track + piano + room_tone + sfx, -0.95, 0.95)
    fo_m = min(n_tot, int(0.045 * SAMPLE_RATE))
    mix[-fo_m:] *= np.linspace(1.0, 0.0, fo_m, dtype=np.float32)
    pcm = (mix * 32767.0).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(raw_wav),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=8",
            "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
            str(norm_wav),
        ],
        check=True,
    )
    print(f"[audio] Mastered organic audio ({total_s:.2f}s, Q1 voice + Màn 2 BGM={bgm_name}): {norm_wav.name}")
    return total_s, timings, norm_wav


# ==============================================================================
# 2. NATURAL DAYLIGHT EDITORIAL 0:00 COVER + CALIBRATED COMIL TABLETOP STAGE
# ==============================================================================
def build_natural_editorial_cover(s1_photo_path: Path, idea: dict[str, Any]) -> Image.Image:
    theme = COVER_THEMES[int(idea.get("cover_theme_idx", 0)) % len(COVER_THEMES)]
    raw = Image.open(s1_photo_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)

    shift = 68
    base = Image.new("RGB", (W, H))
    base.paste(raw.crop((0, 0, W, shift)).filter(ImageFilter.GaussianBlur(radius=10)), (0, 0))
    base.paste(raw.crop((0, 0, W, H - shift)), (0, shift))
    base = ImageEnhance.Color(base).enhance(1.04)
    canvas = base.convert("RGBA")

    y_g = np.linspace(0.0, float(H - 1), H, dtype=np.float32)[:, None]
    top_wash = np.clip((845.0 - y_g) / 565.0, 0.0, 1.0) ** 1.45 * 0.74
    wash = np.zeros((H, W, 4), dtype=np.uint8)
    wr, wg, wb = theme["wash_rgb"]
    wash[:, :, 0] = wr
    wash[:, :, 1] = wg
    wash[:, :, 2] = wb
    wash[:, :, 3] = np.broadcast_to(np.clip(top_wash * 255.0, 0, 205).astype(np.uint8), (H, W))
    canvas.alpha_composite(Image.fromarray(wash))

    d = ImageDraw.Draw(canvas)
    # Line 1: Editorial Playfair Black Italic with pastel highlighter bar
    l1 = idea["cover_l1"].strip()
    f1 = load_font("Playfair_BlackItalic.ttf", 86)
    for sz in range(88, 52, -2):
        f1 = load_font("Playfair_BlackItalic.ttf", sz)
        b1 = d.textbbox((0, 0), l1, font=f1)
        if (b1[2] - b1[0]) <= 800:
            break
    bb1 = d.textbbox((0, 0), l1, font=f1)
    w1, h1 = bb1[2] - bb1[0], bb1[3] - bb1[1]
    x1 = (W - w1) // 2
    y1 = 306
    d.rounded_rectangle([x1 - 24, y1 + int(h1 * 0.44), x1 + w1 + 24, y1 + h1 + 10], radius=16, fill=theme["hi_rgba"])
    d.text((x1 - bb1[0], y1 - bb1[1]), l1, font=f1, fill=theme["l1_rgba"])

    # Line 2: Bold clean BeVietnamPro Black hook line
    l2 = idea["cover_l2"].strip()
    f2 = load_font("BeVietnamPro_Black.ttf", 92)
    for sz in range(94, 52, -2):
        f2 = load_font("BeVietnamPro_Black.ttf", sz)
        b2 = d.textbbox((0, 0), l2, font=f2)
        if (b2[2] - b2[0]) <= 840:
            break
    bb2 = d.textbbox((0, 0), l2, font=f2)
    w2, h2 = bb2[2] - bb2[0], bb2[3] - bb2[1]
    x2 = (W - w2) // 2
    y2 = y1 + h1 + 32
    d.text((x2 - bb2[0] + 4, y2 - bb2[1] + 6), l2, font=f2, fill=theme["l2_sh_rgba"])
    d.text((x2 - bb2[0], y2 - bb2[1]), l2, font=f2, fill=theme["l2_rgba"])

    # Line 3: Refined magazine pill with hairline rules
    l3 = idea["cover_l3"].strip()
    f3 = load_font("BeVietnamPro_Bold.ttf", 48)
    for sz in range(48, 32, -2):
        f3 = load_font("BeVietnamPro_Bold.ttf", sz)
        b3 = d.textbbox((0, 0), l3, font=f3)
        if (b3[2] - b3[0]) <= 730:
            break
    bb3 = d.textbbox((0, 0), l3, font=f3)
    w3, h3 = bb3[2] - bb3[0], bb3[3] - bb3[1]
    bw, bh = w3 + 64, h3 + 30
    bx = (W - bw) // 2
    by = y2 + h2 + 32
    if bx - 18 > 125:
        d.line([(125, by + bh // 2), (bx - 18, by + bh // 2)], fill=theme["line_rgba"], width=3)
        d.line([(bx + bw + 18, by + bh // 2), (W - 125, by + bh // 2)], fill=theme["line_rgba"], width=3)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2, fill=theme["pill_rgba"])
    d.text((bx + (bw - w3) // 2 - bb3[0], by + (bh - h3) // 2 - bb3[1]), l3, font=f3, fill=theme["pill_txt_rgba"])

    return canvas.convert("RGB")


def load_real_comil_studio_stage(surface_id: int) -> tuple[Image.Image, str]:
    """Load official high-resolution Vietnamese-box Comil studio photography (ZERO floodfill cutout!).
    Shifts product gently upward ~125px so the box & dropper sit cleanly ABOVE the compact bottom tagline pill
    and well above TikTok's Y=1470 bottom UI Safe Zone!
    """
    existing = [p for p in COMIL_STUDIO_PHOTOS if p.exists()]
    if not existing:
        raise FileNotFoundError(f"Thiếu ảnh studio Comil chính hãng trong {COMIL_STUDIO_PHOTOS}")
    chosen = existing[int(surface_id) % len(existing)]
    raw = Image.open(chosen).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    # Shift up 125px and seamlessly extend the clean solid studio tabletop surface at bottom
    shift_up = 125
    out = Image.new("RGB", (W, H))
    out.paste(raw.crop((0, shift_up, W, H)), (0, 0))
    bot_strip = raw.crop((0, H - 140, W, H)).resize((W, shift_up), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=6))
    out.paste(bot_strip, (0, H - shift_up))
    print(f"[render] Using official Comil studio photo (ZERO cutout, safe-lifted): {chosen.name}")
    return out, chosen.name


# ==============================================================================
# 3. NATIVE TIKTOK COMMENT STICKER + AUTO-FIT CAPCUT ANSWER LINES + SUBTITLES
# ==============================================================================
def build_native_comment_sticker(meta_txt: str, comment_txt: str, avatar_col: tuple[int, int, int], tilt: float) -> Image.Image:
    card_w = 680
    f_meta = load_font("BeVietnamPro_Medium.ttf", 22)
    f_body = load_font("BeVietnamPro_Bold.ttf", 30)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    words = comment_txt.split()
    lines, cur = [], ""
    max_tw = card_w - 116
    for w in words:
        cand = f"{cur} {w}".strip()
        if cur and dummy.textlength(cand, font=f_body) > max_tw:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    lines = lines[:3]

    line_h = 40
    card_h = 54 + len(lines) * line_h + 18
    pad = 26
    im = Image.new("RGBA", (card_w + pad * 2, card_h + pad * 2), (0, 0, 0, 0))

    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 8, pad + card_w, pad + card_h + 8], radius=24, fill=(28, 22, 18, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=12)))

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + card_w, pad + card_h], radius=24, fill=(255, 253, 250, 248))

    ax, ay, ar = pad + 44, pad + 44, 24
    d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=avatar_col + (255,))
    f_av = load_font("BeVietnamPro_Bold.ttf", 24)
    abb = d.textbbox((0, 0), "M", font=f_av)
    d.text((ax - (abb[2] - abb[0]) // 2 - abb[0], ay - (abb[3] - abb[1]) // 2 - abb[1]), "M", font=f_av, fill=(255, 255, 255, 255))

    d.text((pad + 82, pad + 19), meta_txt, font=f_meta, fill=(118, 114, 110, 255))
    ty = pad + 50
    for ln in lines:
        d.text((pad + 82, ty), ln, font=f_body, fill=(28, 26, 30, 255))
        ty += line_h

    return im.rotate(tilt, resample=Image.Resampling.BICUBIC, expand=True)


def build_capcut_answer_line(pre: str, hi: str, post: str, color_name: str) -> Image.Image:
    """Auto-fit CapCut pastel-highlighted note line guaranteed <= 780px wide (100% Safe Zone)."""
    hi_rgb = PASTEL_HIGHLIGHTS.get(color_name, PASTEL_HIGHLIGHTS["cyan"])
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    # Dynamic shrink-to-fit font so long Vietnamese lines never clip or enter right TikTok buttons!
    chosen_sz = 31
    for sz in range(32, 23, -1):
        f_r = load_font("BeVietnamPro_SemiBold.ttf", sz)
        f_h = load_font("BeVietnamPro_Bold.ttf", sz + 1)
        tot = (
            (dummy.textlength(pre, font=f_r) if pre else 0)
            + (dummy.textlength(hi, font=f_h) if hi else 0)
            + (dummy.textlength(post, font=f_r) if post else 0)
        )
        if tot + 46 <= 776:
            chosen_sz = sz
            break

    f_reg = load_font("BeVietnamPro_SemiBold.ttf", chosen_sz)
    f_hi = load_font("BeVietnamPro_Bold.ttf", chosen_sz + 1)

    w_pre = int(round(dummy.textlength(pre, font=f_reg))) if pre else 0
    w_hi = int(round(dummy.textlength(hi, font=f_hi))) if hi else 0
    w_post = int(round(dummy.textlength(post, font=f_reg))) if post else 0
    tot_w = w_pre + w_hi + w_post
    box_w = tot_w + 44
    box_h = max(50, int(chosen_sz * 1.75))
    pad = 14
    im = Image.new("RGBA", (box_w + pad * 2, box_h + pad * 2), (0, 0, 0, 0))

    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 4, pad + box_w, pad + box_h + 4], radius=14, fill=(32, 24, 18, 56))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=6)))

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + box_w, pad + box_h], radius=14, fill=(255, 252, 248, 230))

    cur_x = pad + 22
    text_y = pad + (box_h - chosen_sz) // 2 - 2
    if pre:
        d.text((cur_x, text_y), pre, font=f_reg, fill=(44, 40, 44, 255))
        cur_x += w_pre
    if hi:
        d.rounded_rectangle([cur_x - 6, pad + 7, cur_x + w_hi + 6, pad + box_h - 7], radius=9, fill=hi_rgb + (236,))
        d.text((cur_x, text_y - 1), hi, font=f_hi, fill=(24, 20, 26, 255))
        cur_x += w_hi
    if post:
        d.text((cur_x, text_y), post, font=f_reg, fill=(44, 40, 44, 255))
    return im


def build_m2_section_badge(meta_txt: str) -> Image.Image:
    """Subtle pastel pill header separating Màn 1 (Cause) -> Màn 2 (Action) under the SAME pinned Question Sticker."""
    raw = (meta_txt or "").strip()
    low = raw.lower()
    if "chọn comil" in low:
        txt = "Lý do mẹ tin chọn Comil"
    elif (not raw) or ("?" in raw) or any(q in low for q in ("sao", "khi nào", "làm gì", "thế nào", "được không", "nên không")):
        txt = "Cách mẹ xử lý & lưu ý"
    else:
        txt = raw.rstrip("?:.")
    if len(txt) > 30:
        txt = "Cách mẹ xử lý & lưu ý"

    f_b = load_font("BeVietnamPro_Bold.ttf", 23)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = int(round(dummy.textlength(txt, font=f_b)))
    bw, bh = tw + 56, 42
    pad = 8
    im = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 3, pad + bw, pad + bh + 3], radius=bh // 2, fill=(18, 36, 46, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=4)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + bw, pad + bh], radius=bh // 2, fill=(18, 92, 104, 242))
    # Pure drawn mint dot (zero missing-glyph tofu box risk across Windows/Linux fonts!)
    cx, cy_d = pad + 21, pad + bh // 2
    d.ellipse([cx - 5, cy_d - 5, cx + 5, cy_d + 5], fill=(154, 244, 214, 255))
    d.text((pad + 34, pad + 7), txt, font=f_b, fill=(255, 252, 246, 255))
    return im


def build_comil_brand_footer(include_packshot: bool = True) -> Image.Image:
    """Sleek Safe-Zone Comil Brand Footer Card for Màn 2 (sits cleanly at Y=1265..1435, X=56..884).

    - On TOFU videos (`include_packshot=True`): Frosted pearl-white card with official native-transparent
      Comil Trio PNG (`comil_trio_alpha.png`) popping cleanly on left + 'COMIL · Hỗ trợ giảm nôn trớ, đầy hơi & khóc dạ đề'.
    - On Comil Studio videos (`include_packshot=False`, full studio photo already behind): Compact text-only
      frosted pill so we NEVER stack two product boxes on top of each other!
    """
    if not include_packshot or not COMIL_TRIO_ALPHA_PNG.exists():
        # Compact frosted brand tagline pill (for 25% Comil full-studio videos)
        pill_w, pill_h = 776, 66
        pad = 16
        im = Image.new("RGBA", (pill_w + pad * 2, pill_h + pad * 2), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 5, pad + pill_w, pad + pill_h + 5], radius=33, fill=(22, 18, 28, 72))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=8)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([pad, pad, pad + pill_w, pad + pill_h], radius=33, fill=(255, 252, 250, 240), outline=(233, 30, 99, 75), width=2)
        f_brand = load_font("BeVietnamPro_Black.ttf", 28)
        f_sub = load_font("BeVietnamPro_Bold.ttf", 24)
        b_txt = "COMIL"
        s_txt = "  •  Hỗ trợ giảm nôn trớ, đầy hơi & khóc dạ đề"
        wb = int(round(d.textlength(b_txt, font=f_brand)))
        ws = int(round(d.textlength(s_txt, font=f_sub)))
        sx = pad + (pill_w - (wb + ws)) // 2
        d.text((sx, pad + 17), b_txt, font=f_brand, fill=(202, 24, 86, 255))
        d.text((sx + wb, pad + 20), s_txt, font=f_sub, fill=(32, 36, 46, 255))
        return im

    # Full Frosted Brand Footer Card with Official Native-Transparent Comil Trio PNG (for 75% TOFU videos!)
    card_w, card_h = 824, 146
    top_pop = 38  # Packshot rises 38px cleanly above the card top border for crisp 3D editorial pop!
    pad = 18
    im = Image.new("RGBA", (card_w + pad * 2, card_h + top_pop + pad * 2), (0, 0, 0, 0))

    cy = pad + top_pop
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, cy + 7, pad + card_w, cy + card_h + 7], radius=26, fill=(24, 20, 30, 92))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=11)))

    d = ImageDraw.Draw(im)
    # Frosted pearl-white card with subtle rose-pink left accent & crisp border
    d.rounded_rectangle([pad, cy, pad + card_w, cy + card_h], radius=26, fill=(255, 253, 251, 242), outline=(232, 224, 228, 255), width=2)
    # Subtle soft pastel-teal wash strip on bottom edge
    d.rounded_rectangle([pad + 2, cy + card_h - 8, pad + card_w - 2, cy + card_h - 1], radius=4, fill=(0, 168, 181, 165))

    # Load native-transparent Comil Trio PNG (ZERO floodfill!)
    prod = Image.open(COMIL_TRIO_ALPHA_PNG).convert("RGBA")
    target_h = 166
    target_w = int(round(prod.width * (target_h / float(prod.height))))
    prod_res = prod.resize((target_w, target_h), Image.Resampling.LANCZOS)

    px = pad + 18
    py = cy + card_h - target_h - 10

    # Soft grounded shadow under the packshot inside the card
    psh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(psh).ellipse([px + 12, py + target_h - 14, px + target_w - 8, py + target_h + 6], fill=(32, 24, 28, 72))
    im.alpha_composite(psh.filter(ImageFilter.GaussianBlur(radius=7)))
    im.alpha_composite(prod_res, (px, py))

    # Right text column (auto-fit safely inside remaining card width)
    tx = px + target_w + 18
    avail_w = (pad + card_w - 20) - tx

    f_brand = load_font("BeVietnamPro_Black.ttf", 36)
    f_tag = load_font("BeVietnamPro_Bold.ttf", 19)
    d.text((tx, cy + 20), "COMIL", font=f_brand, fill=(202, 24, 86, 255))
    bw_brand = int(round(d.textlength("COMIL", font=f_brand)))

    # Small clean capsule pill beside COMIL
    pill_txt = "Từ 0 tháng tuổi"
    pw = int(round(d.textlength(pill_txt, font=f_tag))) + 24
    pill_x = tx + bw_brand + 14
    pill_y = cy + 27
    if pill_x + pw <= pad + card_w - 18:
        d.rounded_rectangle([pill_x, pill_y, pill_x + pw, pill_y + 30], radius=15, fill=(0, 152, 168, 242))
        d.text((pill_x + 12, pill_y + 4), pill_txt, font=f_tag, fill=(255, 255, 255, 255))

    # 2 clean lines of benefit copy (100% compliant with comil_global_rules!)
    line1 = "Hỗ trợ giảm nôn trớ, đầy hơi"
    line2 = "& khóc dạ đề cho bé êm bụng"
    f_l1 = load_font("BeVietnamPro_Bold.ttf", 27)
    for sz in range(28, 21, -1):
        f_l1 = load_font("BeVietnamPro_Bold.ttf", sz)
        if d.textlength(line1, font=f_l1) <= avail_w and d.textlength(line2, font=f_l1) <= avail_w:
            break
    d.text((tx, cy + 68), line1, font=f_l1, fill=(28, 32, 42, 255))
    d.text((tx, cy + 102), line2, font=f_l1, fill=(0, 124, 138, 255))
    return im


def build_subtle_bottom_scrim() -> Image.Image:
    y_g = np.linspace(0.0, float(H - 1), H, dtype=np.float32)[:, None]
    bot_v = np.clip((y_g - 1250.0) / 670.0, 0.0, 1.0) ** 1.65 * 0.68
    ov = np.zeros((H, W, 4), dtype=np.uint8)
    ov[:, :, 0] = 24
    ov[:, :, 1] = 20
    ov[:, :, 2] = 18
    ov[:, :, 3] = np.broadcast_to(np.clip(bot_v * 255.0, 0, 175).astype(np.uint8), (H, W))
    return Image.fromarray(ov)


def build_sub_chunks(words: list[dict[str, Any]], font: ImageFont.FreeTypeFont, max_w: int = 740):
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    sp_w = 13

    def lw(items):
        return sum(it[3] for it in items) + sp_w * max(0, len(items) - 1)

    def bad_split(l_l, r_l):
        if len(l_l) < 2 or len(r_l) < 2:
            return True
        return (strip_punct(l_l[-1][2]).lower(), strip_punct(r_l[0][2]).lower()) in COMPOUND_PAIRS

    def split_cl(cl):
        n = len(cl)
        if n <= 5 and lw(cl) <= max_w:
            return [[cl]]
        if n <= 10:
            best, best_sc = None, 10**9
            for k in range(2, n - 1):
                l1, l2 = cl[:k], cl[k:]
                w1, w2 = lw(l1), lw(l2)
                if w1 <= max_w and w2 <= max_w:
                    sc = abs(w1 - w2) + (5000 if bad_split(l1, l2) else 0)
                    if sc < best_sc:
                        best_sc, best = sc, [l1, l2]
            if best:
                return [best]
        mid = n // 2
        if bad_split(cl[:mid], cl[mid:]) and mid + 1 < n:
            mid += 1
        return split_cl(cl[:mid]) + split_cl(cl[mid:])

    clauses, cur = [], []
    for idx, w in enumerate(words):
        disp = w.get("display_text", w["text"])
        bb = dummy.textbbox((0, 0), disp, font=font)
        cur.append((idx, w, disp, bb[2] - bb[0]))
        if disp.endswith((",", ";", ":")) and len(cur) >= 2:
            clauses.append(cur)
            cur = []
    if cur:
        clauses.append(cur)
    out = []
    for cl in clauses:
        out.extend(split_cl(cl))
    return out


def render_capcut_natural_subtitle(words: list[dict[str, Any]], active_idx: int) -> Image.Image:
    layer = Image.new("RGBA", (SUB_W, SUB_H), (0, 0, 0, 0))
    if not words:
        return layer
    font = load_font("BeVietnamPro_Bold.ttf", 43)
    chunks = build_sub_chunks(words, font, max_w=SUB_W - 60)
    if not chunks:
        return layer

    t_idx = max(0, active_idx)
    active_ch = chunks[0]
    for ch in chunks:
        if ch[0][0][0] <= t_idx <= ch[-1][-1][0]:
            active_ch = ch
            break
        elif t_idx > ch[-1][-1][0]:
            active_ch = ch

    sp_w = 13
    line_h = 60
    tot_h = len(active_ch) * line_h
    start_y = max(10, (SUB_H - tot_h) // 2)

    sh = Image.new("RGBA", (SUB_W, SUB_H), (0, 0, 0, 0))
    sh_d = ImageDraw.Draw(sh)
    positions = []
    for li, line in enumerate(active_ch):
        line_w = sum(it[3] for it in line) + sp_w * max(0, len(line) - 1)
        x = (SUB_W - line_w) // 2
        y = start_y + li * line_h
        for idx, w, disp, ww in line:
            positions.append((idx, disp, x, y))
            sh_d.text((x, y + 3), disp, font=font, fill=(18, 14, 12, 225), stroke_width=4, stroke_fill=(18, 14, 12, 225))
            x += ww + sp_w

    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=5)))
    fg_d = ImageDraw.Draw(layer)
    for idx, disp, x, y in positions:
        col = (255, 236, 130, 255) if idx == active_idx else (255, 253, 250, 248)
        fg_d.text((x, y), disp, font=font, fill=col, stroke_width=2, stroke_fill=(24, 20, 18, 210))
    return layer


# ==============================================================================
# 4. CAMERA ORGANIC TEXTURE (12FPS 35MM FILM GRAIN + MICRO-HANDHELD DRIFT)
# ==============================================================================
def precompute_film_grain_pool(seed: int, n_patterns: int = 12, sigma: float = 4.0) -> list[np.ndarray]:
    rng_g = np.random.default_rng(seed)
    pool = []
    for _ in range(n_patterns):
        g_half = rng_g.normal(0.0, sigma, (H // 2, W // 2, 1)).astype(np.int16)
        pool.append(np.repeat(np.repeat(g_half, 2, axis=0), 2, axis=1))
    return pool


def prepare_oversized_rgb(im_rgb: Image.Image, margin: float = 1.06) -> Image.Image:
    tw, th = int(round(W * margin)), int(round(H * margin))
    s = max(tw / float(im_rgb.width), th / float(im_rgb.height))
    rw, rh = int(round(im_rgb.width * s)), int(round(im_rgb.height * s))
    res = im_rgb.resize((rw, rh), Image.Resampling.LANCZOS)
    return res.crop(((rw - tw) // 2, (rh - th) // 2, (rw + tw) // 2, (rh + th) // 2))


def handheld_camera_crop(over_im: Image.Image, prog: float, global_t: float, zoom_in: bool = True) -> Image.Image:
    ow, oh = over_im.size
    t = ease_out_cubic(prog) if zoom_in else (1.0 - ease_out_cubic(prog))
    frac = 1.0 - 0.045 * t
    cw = max(W, int(round(ow * frac)))
    ch = max(H, int(round(oh * frac)))
    drift_x = int(round(3.5 * math.sin(global_t * 1.13 + 0.4) + 2.0 * math.cos(global_t * 1.87)))
    drift_y = int(round(3.0 * math.cos(global_t * 0.91 + 1.1) + 1.5 * math.sin(global_t * 1.63)))
    x0 = max(0, min(ow - cw, (ow - cw) // 2 + drift_x))
    y0 = max(0, min(oh - ch, (oh - ch) // 2 + drift_y))
    return over_im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)


# ==============================================================================
# 5. MAIN ENTRYPOINT FOR RENDERING 1 IDEA TO MP4 + 0:00 COVER
# ==============================================================================
def render_idea_to_video(
    idea: dict[str, Any],
    job_dir: Path,
    exclude_scenes: set[str] | None = None,
) -> dict[str, Any]:
    job_dir.mkdir(parents=True, exist_ok=True)
    audio_dir = job_dir / "audio"
    visuals_dir = job_dir / "visuals"
    visuals_dir.mkdir(parents=True, exist_ok=True)

    iid = idea["id"]
    slug = idea["slug"]
    seed_int = int(idea.get("order", 1))
    mp4_path = job_dir / f"{iid}_{slug}.mp4"
    cover_path = job_dir / f"{iid}_{slug}_cover.png"

    # 1. Voice Q1 ONLY + Master Organic Audio (Màn 2 pure solo acoustic piano)
    q1_res = asyncio.run(synthesize_q1_voice(idea["q1_audio"], audio_dir))
    total_s, scenes_meta, norm_wav = build_organic_master_audio(q1_res, audio_dir, seed_int=seed_int)

    # 2. Generate bespoke candid 35mm daylight photo for Screen 1 (and Screen 2 if Pure TOFU)
    excl_s1 = set(exclude_scenes or set())
    s1_photo_path, s1_used_scene, s1_bucket = generate_candid_photo(
        idea["s1_photo_prompt"], visuals_dir / "s1_daylight.jpg", exclude_names=excl_s1
    )
    cover_rgb = build_natural_editorial_cover(s1_photo_path, idea)
    cover_rgb.save(cover_path)

    over_s1 = prepare_oversized_rgb(Image.open(s1_photo_path).convert("RGB"), margin=1.06)
    used_scenes: list[str] = [s for s in (s1_used_scene,) if s]
    if idea.get("include_comil"):
        s2_rgb, _ = load_real_comil_studio_stage(int(idea.get("surface_id", 0)))
    else:
        excl_s2 = set(excl_s1)
        if s1_used_scene:
            excl_s2.add(s1_used_scene)
        excl_b = {s1_bucket} if s1_bucket else None
        s2_photo_path, s2_used_scene, _ = generate_candid_photo(
            idea["s2_photo_prompt"],
            visuals_dir / "s2_daylight.jpg",
            exclude_names=excl_s2,
            exclude_buckets=excl_b,
        )
        if s2_used_scene:
            used_scenes.append(s2_used_scene)
        s2_rgb = Image.open(s2_photo_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    over_s2 = prepare_oversized_rgb(s2_rgb, margin=1.06)

    # 3. Pre-build SINGLE Pinned Question Sticker + Màn-2 Section Badge + Auto-fit Answer Lines + Comil Brand Footer
    p_col = PILLAR_META.get(idea["pillar"], {}).get("avatar_col", (236, 112, 146))
    pinned_sticker = build_native_comment_sticker(idea["s1_comment_meta"], idea["s1_comment_text"], p_col, tilt=-1.0)
    m2_badge = build_m2_section_badge(idea.get("s2_comment_meta", "Cách xử lý cho mẹ"))
    comil_footer = build_comil_brand_footer(include_packshot=not bool(idea.get("include_comil")))
    ans_lines = [
        [build_capcut_answer_line(pre, hi, post, col) for pre, hi, post, col in idea["s1_answers"]],
        [build_capcut_answer_line(pre, hi, post, col) for pre, hi, post, col in idea["s2_answers"]],
    ]
    bot_scrim = build_subtle_bottom_scrim()
    grain_pool = precompute_film_grain_pool(seed=2026 + seed_int, n_patterns=12, sigma=4.0)

    total_frames = int(round(total_s * FPS))
    sub_cache: dict[int, Image.Image] = {}

    def get_sub(active_idx: int) -> Image.Image:
        if active_idx not in sub_cache:
            sub_cache[active_idx] = render_capcut_natural_subtitle(scenes_meta[0]["res"]["words"], active_idx)
        return sub_cache[active_idx]

    def render_frame(f_idx: int) -> Image.Image:
        if f_idx < COVER_FRAMES:
            return cover_rgb

        gt = f_idx / float(FPS)
        sc = scenes_meta[0] if gt < scenes_meta[0]["end_s"] else scenes_meta[1]
        s_idx = sc["idx"]
        lt = gt - sc["start_s"]
        prog = max(0.0, min(1.0, lt / max(0.1, sc["dur_s"])))

        stage = handheld_camera_crop(over_s1 if s_idx == 0 else over_s2, prog, gt, zoom_in=(s_idx == 0))
        if s_idx > 0 and lt < 0.25:
            prev_st = handheld_camera_crop(over_s1, 1.0, gt, zoom_in=True)
            stage = Image.blend(prev_st, stage, lt / 0.25)

        g_idx = (f_idx // 3) % len(grain_pool)
        st_arr = np.clip(np.asarray(stage, dtype=np.int16) + grain_pool[g_idx], 0, 255).astype(np.uint8)
        canvas = Image.fromarray(st_arr).convert("RGBA")

        # Bottom scrim & CapCut subtitle ONLY on Màn 1 (Màn 2 keeps background bright & clean for Comil Footer!)
        if sc["res"] is not None:
            canvas.alpha_composite(bot_scrim)

        # SINGLE Pinned TikTok Question Sticker stays steady across BOTH Màn 1 & Màn 2 (slides in once at Màn 1!)
        if s_idx == 0:
            p_st = ease_out_cubic(lt / 0.28)
            dy_st = int(round(-16 * (1.0 - p_st)))
        else:
            dy_st = 0
        canvas.alpha_composite(pinned_sticker, (SAFE_CX - pinned_sticker.width // 2, 198 + dy_st))

        # On Màn 2, show crisp section transition pill ('✦ Cách làm chuẩn' / '✦ Lưu ý cho mẹ') under the same question
        base_ay = 198 + pinned_sticker.height + 14
        if s_idx == 1:
            p_b = ease_out_cubic(lt / 0.22)
            bx = SAFE_CX - m2_badge.width // 2
            by = base_ay + int(round(8 * (1.0 - p_b)))
            if p_b < 0.99:
                fb = m2_badge.copy()
                fb.putalpha(fb.split()[3].point(lambda v: int(v * p_b)))
                canvas.alpha_composite(fb, (bx, by))
            else:
                canvas.alpha_composite(m2_badge, (bx, by))
            base_ay += m2_badge.height + 6

        # 3 airy CapCut pastel-highlighted answer notes fading in smoothly
        step_ay = 68
        for ai, al_im in enumerate(ans_lines[s_idx]):
            t_on = (0.28 if s_idx == 0 else 0.18) + ai * 0.36
            if lt < t_on:
                continue
            p_a = ease_out_cubic((lt - t_on) / 0.26)
            dy_a = int(round(14 * (1.0 - p_a)))
            ax = SAFE_CX - al_im.width // 2
            ay = base_ay + ai * step_ay + dy_a
            if p_a < 0.99:
                faded = al_im.copy()
                faded.putalpha(faded.split()[3].point(lambda v: int(v * p_a)))
                canvas.alpha_composite(faded, (ax, ay))
            else:
                canvas.alpha_composite(al_im, (ax, ay))

        # On Màn 2, glide in sleek Comil Brand Footer Card inside lower Safe Zone (strictly above Y=1460!)
        if s_idx == 1 and lt >= 0.30:
            p_ft = ease_out_cubic((lt - 0.30) / 0.35)
            dy_ft = int(round(22 * (1.0 - p_ft)))
            fx = SAFE_CX - comil_footer.width // 2
            # Align bottom edge cleanly at Y=1456 (above TikTok's Y=1470 safe line!)
            fy = 1456 - comil_footer.height + dy_ft
            if p_ft < 0.99:
                ff = comil_footer.copy()
                ff.putalpha(ff.split()[3].point(lambda v: int(v * p_ft)))
                canvas.alpha_composite(ff, (fx, fy))
            else:
                canvas.alpha_composite(comil_footer, (fx, fy))

        if sc["res"] is not None:
            speech_t = lt - 0.10
            words = sc["res"]["words"]
            active_idx = 0
            if words and speech_t >= 0.0:
                found = -1
                for wi, w in enumerate(words):
                    ws = w["offset_s"]
                    we = words[wi + 1]["offset_s"] if wi + 1 < len(words) else (w["offset_s"] + max(w["duration_s"], 0.20) + 2.5)
                    if ws - 0.02 <= speech_t < we:
                        found = wi
                        break
                active_idx = found if found != -1 else len(words) - 1
            canvas.alpha_composite(get_sub(active_idx), (SUB_X, SUB_Y))

        return canvas.convert("RGB")

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(norm_wav),
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-map_metadata", "-1",
        "-shortest", "-movflags", "+faststart",
        str(mp4_path),
    ]

    t0 = time.time()
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None and proc.stderr is not None
    for fi in range(total_frames):
        proc.stdin.write(render_frame(fi).tobytes())
    proc.stdin.close()
    err_txt = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg render failed ({rc}): {err_txt[-600:]}")

    # Save accompanying post caption & Column K Title+Hashtag into job_dir
    (job_dir / "caption_fb_reels.txt").write_text(idea["fb_reels_caption"], encoding="utf-8")
    (job_dir / "title_hashtag.txt").write_text(idea["title_hashtag"], encoding="utf-8")

    print(f"[render] DONE {iid} ({total_s:.2f}s, {total_frames} frames) in {time.time()-t0:.1f}s -> {mp4_path.name}")
    return {
        "id": iid,
        "slug": slug,
        "mp4_path": mp4_path,
        "cover_path": cover_path,
        "duration_s": round(total_s, 1),
        "used_scenes": used_scenes,
    }
