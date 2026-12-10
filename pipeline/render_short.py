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
import base64
import io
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
import requests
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
    GEMINI_TTS_STYLE_PROMPT,
    GEMINI_TTS_VOICE,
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
from .photo_judge import load_gemini_vision_keys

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
            wt = 12.0
        elif "boulardii" in low:
            wt = 9.0
        elif "simethicone" in low:
            wt = 10.0
        elif "comil" in low or "colic" in low or "lactose" in low:
            wt = 6.0
        else:
            # Vietnamese monosyllabic words share fairly uniform duration + small vowel/length weight
            wt = 2.6 + min(3.4, len(re.sub(r"[^\w\u00C0-\u1EF9]", "", tok)) * 0.45)
        # Natural spoken pause after comma / semicolon / question mark!
        if tok.endswith((",", ";", ":")):
            wt += 2.2
        elif tok.endswith(("?", "!", ".")):
            wt += 1.0
        weights.append(wt)
    wsum = float(sum(weights))
    cur = sp_start
    aligned = []
    for tok, wt in zip(tokens, weights):
        d = span * (wt / wsum)
        aligned.append({"text": tok, "display_text": tok, "offset_s": round(cur, 3), "duration_s": round(d, 3)})
        cur += d
    return aligned


def _try_gemini_q1_tts(tts_input: str, raw_src_wav: Path, seed_int: int) -> tuple[str, Path] | None:
    """Primary TTS: Google AI Studio Gemini 3.1 Flash TTS (voice=Leda + natural Vietnamese mom style prompt),
    rotating across all 5 independent Free-Tier GEMINI_API_KEYS, with fallback to Gemini 3.8 Flash TTS!
    """
    keys = load_gemini_vision_keys()
    if not keys:
        return None
    voice = GEMINI_TTS_VOICE or "Leda"
    ordered_keys = keys[(max(1, seed_int) - 1) % len(keys) :] + keys[: (max(1, seed_int) - 1) % len(keys)]

    # (model_id, include_style_prompt)
    model_chain = [
        ("gemini-3.1-flash-tts-preview", True),
        ("gemini-3.8-flash-tts", False),
    ]
    for model_id, use_style in model_chain:
        prompt_text = f"{GEMINI_TTS_STYLE_PROMPT}\n{tts_input}" if use_style else tts_input
        payload = {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
            },
        }
        for kid, kval in ordered_keys:
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={kval}",
                    json=payload,
                    timeout=32,
                )
                if r.status_code != 200:
                    if r.status_code in (429, 503):
                        print(f"[tts:gemini] {model_id} ({kid}) HTTP {r.status_code} -> rotating key...")
                        time.sleep(0.5)
                        continue
                    print(f"[tts:gemini] {model_id} ({kid}) HTTP {r.status_code}: {r.text[:120]}")
                    continue

                part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                raw = base64.b64decode(part["data"])
                if len(raw) < 8_000:
                    continue

                if raw[:4] == b"RIFF":
                    raw_src_wav.write_bytes(raw)
                    with wave.open(io.BytesIO(raw), "rb") as wf:
                        est_dur = wf.getnframes() / float(max(1, wf.getframerate()))
                else:
                    with wave.open(str(raw_src_wav), "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(24000)
                        wf.writeframes(raw)
                    est_dur = len(raw) / 48000.0

                # Sanity guard: reject accidental prompt echo (> 8.5s) or empty clip (< 1.4s)
                if est_dur < 1.4 or est_dur > 8.5:
                    print(f"[tts:gemini] {model_id} ({kid}) duration out of bounds ({est_dur:.2f}s) -> retrying...")
                    continue

                print(f"[tts:gemini] OK ({model_id}, voice={voice}, key={kid}, raw_dur={est_dur:.2f}s)")
                return f"{model_id}:{voice}", raw_src_wav
            except Exception as exc:
                print(f"[tts:gemini] {model_id} ({kid}) err: {str(exc)[:100]}")
                time.sleep(0.4)
    return None


async def synthesize_q1_voice(q1_text: str, audio_dir: Path, seed_int: int = 1) -> dict[str, Any]:
    """Synthesize ONLY Question 1:
    1. Primary: Google AI Studio Gemini 3.1 Flash TTS (`Leda` + natural everyday Hanoi mom conversational prompt)
    2. Secondary: Gemini 3.8 Flash TTS (`Leda` pure text)
    3. Fallback: Microsoft Edge Neural TTS (`vi-VN-HoaiMyNeural`)
    """
    audio_dir.mkdir(parents=True, exist_ok=True)
    gemini_src_wav = audio_dir / "q1_gemini_src.wav"
    mp3_path = audio_dir / "q1.mp3"
    raw_wav = audio_dir / "q1_raw.wav"
    eq_wav = audio_dir / "q1_eq.wav"

    tts_input = normalize_comil_tts_text(q1_text)

    # 1. Try Google AI Studio Gemini 3.1 / 3.8 Flash TTS first (100% Free Tier, natural human voice!)
    gem_hit = _try_gemini_q1_tts(tts_input, gemini_src_wav, seed_int=seed_int)
    if gem_hit is not None:
        engine_lbl, src_path = gem_hit
        dur_s, _ = trim_tts_wav_cleanly(src_path, raw_wav)
        # Gentle crystal-clear vocal warmth (NO synthetic echo — Gemini Leda already has real human room air!)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(raw_wav),
                "-af", "highpass=f=75,equalizer=f=200:t=q:w=1.2:g=1.4,highshelf=f=9000:g=-1.5",
                "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
                str(eq_wav),
            ],
            check=True,
        )
        words = align_display_words([], q1_text, dur_s)
        print(f"[tts] Q1 ({engine_lbl}): {dur_s:.2f}s -> {q1_text}")
        return {"full_text": q1_text, "duration_s": dur_s, "words": words, "wav_path": eq_wav}

    # 2. Unbreakable fallback: Microsoft Edge TTS
    wc = len(q1_text.split())
    rate = "+12%" if wc <= 18 else ("+16%" if wc <= 23 else "+19%")
    pitch = "+2Hz"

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
    print(f"[tts] Q1 (edge-tts fallback {rate}, {pitch}): {dur_s:.2f}s -> {q1_text}")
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
    s1_pad = round(max(0.75, min(1.55, 5.15 - (lead_in_s + s1_speech_s))), 2)
    s1_dur = round(lead_in_s + s1_speech_s + s1_pad, 3)
    s2_dur = round(max(4.20, min(4.95, 10.25 - (COVER_DURATION_S + s1_dur))), 2)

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
        piano *= (0.098 / rms_p)

        win = int(0.28 * SAMPLE_RATE)
        env = np.convolve(np.abs(voice_track), np.ones(win, dtype=np.float32) / win, mode="same")
        duck = 1.0 - 0.68 * np.clip(env / 0.045, 0.0, 1.0)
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
# 3. BIG MOBILE TIKTOK COMMENT STICKER + BIG AUTO-WRAP ANSWERS + COMPACT PRO CORNER LOCKUPS
# ==============================================================================
def build_native_comment_sticker(meta_txt: str, comment_txt: str, avatar_col: tuple[int, int, int], tilt: float = -0.4) -> Image.Image:
    """EXTRA-LARGE mobile-first TikTok Q&A Sticker (842px wide, 45-46px Bold body) inside X=51..893 Safe Zone."""
    card_w = 842
    f_meta = load_font("BeVietnamPro_SemiBold.ttf", 26)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    # Pick largest crisp body font (46px -> 42px) so question wraps neatly in <= 3 clean lines
    chosen_body_sz = 46
    lines: list[str] = []
    max_tw = card_w - 140
    for sz in (46, 44, 42):
        f_try = load_font("BeVietnamPro_Bold.ttf", sz)
        words = comment_txt.split()
        cand_lines, cur = [], ""
        for w in words:
            cand = f"{cur} {w}".strip()
            if cur and dummy.textlength(cand, font=f_try) > max_tw:
                cand_lines.append(cur)
                cur = w
            else:
                cur = cand
        if cur:
            cand_lines.append(cur)
        chosen_body_sz = sz
        lines = cand_lines
        if len(cand_lines) <= 2:
            break
    lines = lines[:3]
    f_body = load_font("BeVietnamPro_Bold.ttf", chosen_body_sz)

    line_h = int(round(chosen_body_sz * 1.28))
    card_h = 62 + len(lines) * line_h + 22
    pad = 22
    im = Image.new("RGBA", (card_w + pad * 2, card_h + pad * 2), (0, 0, 0, 0))

    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 8, pad + card_w, pad + card_h + 8], radius=28, fill=(24, 20, 18, 98))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=12)))

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + card_w, pad + card_h], radius=28, fill=(255, 253, 250, 252))

    ax, ay, ar = pad + 54, pad + 52, 31
    d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=avatar_col + (255,))
    f_av = load_font("BeVietnamPro_Bold.ttf", 30)
    abb = d.textbbox((0, 0), "M", font=f_av)
    d.text((ax - (abb[2] - abb[0]) // 2 - abb[0], ay - (abb[3] - abb[1]) // 2 - abb[1]), "M", font=f_av, fill=(255, 255, 255, 255))

    d.text((pad + 102, pad + 18), meta_txt, font=f_meta, fill=(112, 108, 104, 255))
    ty = pad + 56
    for ln in lines:
        d.text((pad + 102, ty), ln, font=f_body, fill=(20, 18, 24, 255))
        ty += line_h

    if abs(tilt) > 0.05:
        return im.rotate(tilt, resample=Image.Resampling.BICUBIC, expand=True)
    return im


def build_capcut_answer_line(pre: str, hi: str, post: str, color_name: str) -> Image.Image:
    """EXTRA-LARGE mobile-first CapCut pastel-highlighted answer pill (37-47px Bold on 1 clean line — never stacks into a tall 6-line wall!).
    Strictly <= 848px wide so centered at SAFE_CX=472 it stays 100% inside X=48..896 (clear of TikTok right icons!).
    """
    hi_rgb = PASTEL_HIGHLIGHTS.get(color_name, PASTEL_HIGHLIGHTS["cyan"])
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    max_inner = 804  # +44px horizontal padding = 848px max pill width!

    # Prefer 1 BIG crisp line (47px down to 36px) so 3 answer pills NEVER cover baby's face or Comil studio box!
    chosen_sz = 0
    for sz in range(47, 35, -1):
        f_r = load_font("BeVietnamPro_SemiBold.ttf", sz)
        f_h = load_font("BeVietnamPro_Bold.ttf", sz + 1)
        tot = (
            (dummy.textlength(pre, font=f_r) if pre else 0)
            + (dummy.textlength(hi, font=f_h) if hi else 0)
            + (dummy.textlength(post, font=f_r) if post else 0)
        )
        if tot <= max_inner:
            chosen_sz = sz
            break

    if chosen_sz > 0:
        f_reg = load_font("BeVietnamPro_SemiBold.ttf", chosen_sz)
        f_hi = load_font("BeVietnamPro_Bold.ttf", chosen_sz + 1)
        w_pre = int(round(dummy.textlength(pre, font=f_reg))) if pre else 0
        w_hi = int(round(dummy.textlength(hi, font=f_hi))) if hi else 0
        w_post = int(round(dummy.textlength(post, font=f_reg))) if post else 0
        tot_w = w_pre + w_hi + w_post
        box_w = min(848, tot_w + 44)
        box_h = max(68, int(round(chosen_sz * 1.66)))
        pad = 13
        im = Image.new("RGBA", (box_w + pad * 2, box_h + pad * 2), (0, 0, 0, 0))

        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 5, pad + box_w, pad + box_h + 5], radius=18, fill=(24, 20, 18, 72))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=7)))

        d = ImageDraw.Draw(im)
        d.rounded_rectangle([pad, pad, pad + box_w, pad + box_h], radius=18, fill=(255, 253, 250, 244))

        cur_x = pad + (box_w - tot_w) // 2
        text_y = pad + (box_h - chosen_sz) // 2 - 4
        if pre:
            d.text((cur_x, text_y), pre, font=f_reg, fill=(34, 30, 36, 255))
            cur_x += w_pre
        if hi:
            d.rounded_rectangle([cur_x - 6, pad + 8, cur_x + w_hi + 6, pad + box_h - 8], radius=11, fill=hi_rgb + (246,))
            d.text((cur_x, text_y - 1), hi, font=f_hi, fill=(18, 16, 22, 255))
            cur_x += w_hi
        if post:
            d.text((cur_x, text_y), post, font=f_reg, fill=(34, 30, 36, 255))
        return im

    # Clean balanced 2-line auto-wrap at BIG 42px (so text stays HUGE & effortless on phone screens!)
    wrap_sz = 42
    f_reg = load_font("BeVietnamPro_SemiBold.ttf", wrap_sz)
    f_hi = load_font("BeVietnamPro_Bold.ttf", wrap_sz + 1)

    tokens: list[tuple[str, bool]] = []
    for seg_txt, is_h in ((pre, False), (hi, True), (post, False)):
        if not seg_txt:
            continue
        for tok in seg_txt.split():
            tokens.append((tok, is_h))

    sp_w = int(round(dummy.textlength(" ", font=f_reg)))
    tok_widths = [int(round(dummy.textlength(t, font=f_hi if h else f_reg))) for t, h in tokens]

    # Pick balanced 2-line split so line 1 & line 2 look visually harmonious (no orphan 1-word line 2!)
    best_split = None
    best_diff = 10**9
    for k in range(1, len(tokens)):
        w1 = sum(tok_widths[:k]) + sp_w * max(0, k - 1)
        w2 = sum(tok_widths[k:]) + sp_w * max(0, len(tokens) - k - 1)
        if w1 <= max_inner and w2 <= max_inner:
            diff = abs(w1 - w2) + (220 if (len(tokens) - k) == 1 else 0)
            if diff < best_diff:
                best_diff = diff
                best_split = k

    if best_split is not None:
        wrapped_lines = [
            [(tokens[i][0], tokens[i][1], tok_widths[i]) for i in range(best_split)],
            [(tokens[i][0], tokens[i][1], tok_widths[i]) for i in range(best_split, len(tokens))],
        ]
    else:
        wrapped_lines = []
        cur_line, cur_w = [], 0
        for (tok, is_h), tw in zip(tokens, tok_widths):
            add_w = tw + (sp_w if cur_line else 0)
            if cur_line and (cur_w + add_w) > max_inner:
                wrapped_lines.append(cur_line)
                cur_line, cur_w = [(tok, is_h, tw)], tw
            else:
                cur_line.append((tok, is_h, tw))
                cur_w += add_w
        if cur_line:
            wrapped_lines.append(cur_line)
        wrapped_lines = wrapped_lines[:2]

    line_widths = [sum(it[2] for it in ln) + sp_w * max(0, len(ln) - 1) for ln in wrapped_lines]
    box_w = min(840, max(line_widths) + 52)
    row_h = int(round(wrap_sz * 1.38))
    box_h = 20 + len(wrapped_lines) * row_h + 10
    pad = 13
    im = Image.new("RGBA", (box_w + pad * 2, box_h + pad * 2), (0, 0, 0, 0))

    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 5, pad + box_w, pad + box_h + 5], radius=18, fill=(24, 20, 18, 72))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=7)))

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + box_w, pad + box_h], radius=18, fill=(255, 253, 250, 244))

    for li, ln in enumerate(wrapped_lines):
        lw = line_widths[li]
        cx = pad + (box_w - lw) // 2
        ty = pad + 12 + li * row_h
        idx = 0
        while idx < len(ln):
            tok, is_h, tw = ln[idx]
            if is_h:
                j = idx
                span_w = 0
                span_toks = []
                while j < len(ln) and ln[j][1]:
                    span_toks.append(ln[j])
                    span_w += ln[j][2] + (sp_w if j > idx else 0)
                    j += 1
                d.rounded_rectangle([cx - 5, ty - 2, cx + span_w + 5, ty + wrap_sz + 10], radius=10, fill=hi_rgb + (246,))
                tx = cx
                for st_tok, _, st_w in span_toks:
                    d.text((tx, ty - 1), st_tok, font=f_hi, fill=(18, 16, 22, 255))
                    tx += st_w + sp_w
                cx += span_w + sp_w
                idx = j
            else:
                d.text((cx, ty), tok, font=f_reg, fill=(34, 30, 36, 255))
                cx += tw + sp_w
                idx += 1
    return im


def build_rich_answer_cards(rich_answers: list[dict[str, Any]]) -> list[Image.Image]:
    """Render 2 rich, complete, natural Vietnamese editorial note cards (left-aligned, BIG 34-38px font,
    inline pastel highlighter on key phrase, auto-capped total height <= 368px so faces & Comil boxes stay 100% clear!).
    """
    card_w = 842
    inner_w = card_w - 46  # 796px crisp readable text width
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    TAG_COLORS = {
        "pink": (196, 26, 86, 255),
        "cyan": (0, 118, 134, 255),
        "amber": (176, 98, 12, 255),
        "mint": (14, 124, 92, 255),
    }

    def _layout_block(blk: dict[str, Any], sz: int):
        tag = str(blk.get("tag", "")).strip()
        text = str(blk.get("text", "")).strip()
        hi = str(blk.get("hi", "")).strip()
        col_name = str(blk.get("color", "cyan")).strip()

        f_tag = load_font("BeVietnamPro_Black.ttf", sz)
        f_reg = load_font("BeVietnamPro_SemiBold.ttf", sz)
        f_hi = load_font("BeVietnamPro_Bold.ttf", sz)
        sp_w = int(round(dummy.textlength(" ", font=f_reg)))

        segs: list[tuple[str, str]] = []
        if tag:
            segs.append((tag, "tag"))
        idx_hi = text.lower().find(hi.lower()) if hi else -1
        if hi and idx_hi != -1:
            pre_s = text[:idx_hi]
            hi_s = text[idx_hi : idx_hi + len(hi)]
            post_s = text[idx_hi + len(hi) :]
            # Keep trailing punctuation cleanly attached without stray space!
            while post_s and post_s[0] in (",", ".", ":", ";", "!", "?", ")", "”", '"'):
                hi_s += post_s[0]
                post_s = post_s[1:]
            if pre_s.strip():
                segs.append((pre_s.strip(), "reg"))
            if hi_s.strip():
                segs.append((hi_s.strip(), "hi"))
            if post_s.strip():
                segs.append((post_s.strip(), "reg"))
        else:
            segs.append((text, "reg"))

        tokens: list[tuple[str, str, int]] = []
        for s_txt, kind in segs:
            fn = f_tag if kind == "tag" else (f_hi if kind == "hi" else f_reg)
            for tok in s_txt.split():
                tw = int(round(dummy.textlength(tok, font=fn)))
                tokens.append((tok, kind, tw))

        lines: list[list[tuple[str, str, int]]] = []
        cur_ln: list[tuple[str, str, int]] = []
        cur_w = 0
        for tok, kind, tw in tokens:
            add_w = tw + (sp_w if cur_ln else 0)
            if cur_ln and (cur_w + add_w) > inner_w:
                lines.append(cur_ln)
                cur_ln = [(tok, kind, tw)]
                cur_w = tw
            else:
                cur_ln.append((tok, kind, tw))
                cur_w += add_w
        if cur_ln:
            lines.append(cur_ln)
        return lines, sp_w, f_tag, f_reg, f_hi, col_name

    # Pick largest crisp mobile font (38px -> 34px) while keeping both cards cleanly above Y=785!
    chosen_sz = 35
    chosen_layouts = None
    for sz in range(38, 33, -1):
        layouts = [_layout_block(blk, sz) for blk in rich_answers]
        lh = int(round(sz * 1.34))
        tot_h = sum(30 + len(ly[0]) * lh for ly in layouts) + max(0, len(layouts) - 1) * 10
        chosen_sz = sz
        chosen_layouts = layouts
        if tot_h <= 408:
            break

    assert chosen_layouts is not None
    lh = int(round(chosen_sz * 1.34))
    pad = 13
    cards: list[Image.Image] = []

    for lines, sp_w, f_tag, f_reg, f_hi, col_name in chosen_layouts:
        hi_rgb = PASTEL_HIGHLIGHTS.get(col_name, PASTEL_HIGHLIGHTS["cyan"])
        tag_rgba = TAG_COLORS.get(col_name, TAG_COLORS["cyan"])
        box_h = 30 + len(lines) * lh
        im = Image.new("RGBA", (card_w + pad * 2, box_h + pad * 2), (0, 0, 0, 0))

        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 5, pad + card_w, pad + box_h + 5], radius=22, fill=(24, 20, 18, 74))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=8)))

        d = ImageDraw.Draw(im)
        d.rounded_rectangle([pad, pad, pad + card_w, pad + box_h], radius=22, fill=(255, 253, 250, 246))
        d.rounded_rectangle([pad + 9, pad + 13, pad + 15, pad + box_h - 13], radius=3, fill=tag_rgba)

        for li, ln in enumerate(lines):
            cx = pad + 26
            ty = pad + 14 + li * lh
            idx = 0
            while idx < len(ln):
                tok, kind, tw = ln[idx]
                if kind == "hi":
                    j = idx
                    span_w = 0
                    span_toks = []
                    while j < len(ln) and ln[j][1] == "hi":
                        span_toks.append(ln[j])
                        span_w += ln[j][2] + (sp_w if j > idx else 0)
                        j += 1
                    d.rounded_rectangle([cx - 5, ty - 2, cx + span_w + 5, ty + chosen_sz + 8], radius=9, fill=hi_rgb + (242,))
                    tx = cx
                    for st_tok, _, st_w in span_toks:
                        d.text((tx, ty - 1), st_tok, font=f_hi, fill=(18, 16, 22, 255))
                        tx += st_w + sp_w
                    cx += span_w + sp_w
                    idx = j
                elif kind == "tag":
                    d.text((cx, ty - 1), tok, font=f_tag, fill=tag_rgba)
                    cx += tw + sp_w
                    idx += 1
                else:
                    d.text((cx, ty), tok, font=f_reg, fill=(32, 28, 36, 255))
                    cx += tw + sp_w
                    idx += 1
        cards.append(im)
    return cards


def build_comil_soft_note_strip(note_text: str) -> Image.Image:
    """Build a slim, refined 1-2 line 'Gợi ý Comil:' strip revealed gently ONLY on Màn 2 ('phần sau').

    Matches Card 1/2 width (842px) and stays compact (~88-108px tall) right below Card 2 so ~450px+
    of unobstructed baby photography remains visible above the bottom Comil corner lockup!
    """
    card_w = 842
    inner_w = card_w - 50
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tag_txt = "Gợi ý Comil:"
    body_txt = note_text.strip()

    chosen_sz = 27
    chosen_lines = None
    chosen_fonts = None
    for sz in (30, 29, 28, 27, 26, 25):
        f_tag = load_font("BeVietnamPro_Black.ttf", sz)
        f_reg = load_font("BeVietnamPro_SemiBold.ttf", sz)
        sp_w = int(round(dummy.textlength(" ", font=f_reg)))

        tokens: list[tuple[str, str, int]] = []
        for tok in tag_txt.split():
            tokens.append((tok, "tag", int(round(dummy.textlength(tok, font=f_tag)))))
        for tok in body_txt.split():
            tokens.append((tok, "reg", int(round(dummy.textlength(tok, font=f_reg)))))

        lines: list[list[tuple[str, str, int]]] = []
        cur_ln: list[tuple[str, str, int]] = []
        cur_w = 0
        for tok, kind, tw in tokens:
            add_w = tw + (sp_w if cur_ln else 0)
            if cur_ln and (cur_w + add_w) > inner_w:
                lines.append(cur_ln)
                cur_ln = [(tok, kind, tw)]
                cur_w = tw
            else:
                cur_ln.append((tok, kind, tw))
                cur_w += add_w
        if cur_ln:
            lines.append(cur_ln)

        chosen_sz = sz
        chosen_lines = lines
        chosen_fonts = (f_tag, f_reg, sp_w)
        if len(lines) <= 2:
            break

    assert chosen_lines is not None and chosen_fonts is not None
    f_tag, f_reg, sp_w = chosen_fonts
    lh = int(round(chosen_sz * 1.32))
    pad = 13
    box_h = 24 + len(chosen_lines) * lh
    im = Image.new("RGBA", (card_w + pad * 2, box_h + pad * 2), (0, 0, 0, 0))

    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 4, pad + card_w, pad + box_h + 4], radius=18, fill=(28, 16, 22, 66))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=7)))

    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + card_w, pad + box_h], radius=18, fill=(255, 245, 248, 245), outline=(236, 178, 198, 220), width=2)
    d.rounded_rectangle([pad + 9, pad + 11, pad + 14, pad + box_h - 11], radius=3, fill=(204, 22, 86, 255))

    for li, ln in enumerate(chosen_lines):
        cx = pad + 26
        ty = pad + 12 + li * lh
        for tok, kind, tw in ln:
            if kind == "tag":
                d.text((cx, ty - 1), tok, font=f_tag, fill=(196, 22, 82, 255))
            else:
                d.text((cx, ty), tok, font=f_reg, fill=(36, 28, 38, 255))
            cx += tw + sp_w
    return im


def build_compact_comil_corner_lockup(
    s2_bg_rgb: Image.Image,
    style_idx: int,
    corner_idx: int,
    include_packshot: bool = True,
) -> tuple[Image.Image, int, int, str]:
    """Build a SMALL, pro agency-grade Comil corner lockup rotating across 3 luxury styles & 2 Safe Corners!

    ZERO smudgy oval blobs! ZERO amateur opaque white boxes!
    Styles (rotated cleanly per video):
      - style_idx 0 = Style A (Seamless Full-Bottom Dark TVC Gradient + crisp floating compact corner lockup)
      - style_idx 1 = Style B (True Frosted Apple Glassmorphism compact pill in safe corner — zero gradient)
      - style_idx 2 = Style C (Seamless Full-Bottom Pearl Magazine Veil + crisp floating compact corner lockup)

    Safe Corners on Màn 2 (strictly above Y=1470 TikTok bottom bar & strictly left of X=910 TikTok right buttons!):
      - corner_idx 0 = Safe Bottom-Left Corner  (X = 48 .. 518, Y = 1326 .. 1446)
      - corner_idx 1 = Safe Bottom-Right-Inner  (X = 418 .. 888, Y = 1326 .. 1446)

    Returns (rgba_overlay, paste_x, paste_y, label_desc).
    """
    style = int(style_idx) % 3
    corner = int(corner_idx) % 2
    style_names = ["A_CinemaDarkFade", "B_AppleGlass", "C_MagazinePearlVeil"]
    corner_names = ["BottomLeft", "BottomRightSafe"]

    # ── Case 1: Compact Text-Only Corner Lockup (for 25% Comil Full-Studio videos so we NEVER duplicate product box!)
    if not include_packshot or not COMIL_TRIO_ALPHA_PNG.exists():
        box_w, box_h = 408, 76
        pad = 16
        cw, ch = box_w + pad * 2, box_h + pad * 2
        paste_x = (48 - pad) if corner == 0 else (888 - box_w - pad)
        paste_y = 1444 - box_h - pad

        im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        if style == 0:
            # Sleek Dark Frosted Glass Text Pill (crisp dark glass, zero dirty smudge!)
            crop_x0 = max(0, min(W - cw, paste_x))
            crop_y0 = max(0, min(H - ch, paste_y))
            bg_crop = s2_bg_rgb.crop((crop_x0, crop_y0, crop_x0 + cw, crop_y0 + ch)).filter(ImageFilter.GaussianBlur(radius=16))
            glass_rgba = bg_crop.convert("RGBA")
            glass_rgba.alpha_composite(Image.new("RGBA", (cw, ch), (22, 24, 38, 196)))
            mask = Image.new("L", (cw, ch), 0)
            ImageDraw.Draw(mask).rounded_rectangle([pad, pad, pad + box_w, pad + box_h], radius=22, fill=255)
            sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 5, pad + box_w, pad + box_h + 5], radius=22, fill=(14, 16, 26, 75))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=8)))
            gm = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            gm.paste(glass_rgba, (0, 0), mask)
            im.alpha_composite(gm)
            ImageDraw.Draw(im).rounded_rectangle([pad, pad, pad + box_w, pad + box_h], radius=22, outline=(255, 255, 255, 90), width=1)
            brand_col, line_col = (255, 134, 176, 255), (252, 250, 248, 248)
        elif style == 1:
            # True Light Apple Glass Text Pill
            crop_x0 = max(0, min(W - cw, paste_x))
            crop_y0 = max(0, min(H - ch, paste_y))
            bg_crop = s2_bg_rgb.crop((crop_x0, crop_y0, crop_x0 + cw, crop_y0 + ch)).filter(ImageFilter.GaussianBlur(radius=18))
            bg_crop = ImageEnhance.Brightness(bg_crop).enhance(1.06)
            glass_rgba = bg_crop.convert("RGBA")
            glass_rgba.alpha_composite(Image.new("RGBA", (cw, ch), (255, 253, 252, 152)))
            mask = Image.new("L", (cw, ch), 0)
            ImageDraw.Draw(mask).rounded_rectangle([pad, pad, pad + box_w, pad + box_h], radius=22, fill=255)
            sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 5, pad + box_w, pad + box_h + 5], radius=22, fill=(18, 22, 34, 62))
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=8)))
            gm = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            gm.paste(glass_rgba, (0, 0), mask)
            im.alpha_composite(gm)
            ImageDraw.Draw(im).rounded_rectangle([pad, pad, pad + box_w, pad + box_h], radius=22, outline=(255, 255, 255, 228), width=2)
            brand_col, line_col = (204, 22, 86, 255), (28, 32, 44, 255)
        else:
            # Pure Floating Magazine Typography directly on clean studio surface (ZERO box, ZERO smudge!)
            brand_col, line_col = (204, 22, 86, 255), (30, 34, 46, 255)

        d = ImageDraw.Draw(im)
        f_br = load_font("BeVietnamPro_Black.ttf", 27)
        f_ln = load_font("BeVietnamPro_Bold.ttf", 18)
        tx = pad + 20
        d.text((tx, pad + 9), "COMIL", font=f_br, fill=brand_col)
        d.text((tx, pad + 42), "Hỗ trợ giảm nôn trớ, đầy hơi & khóc dạ đề", font=f_ln, fill=line_col)
        return im, paste_x, paste_y, f"{style_names[style]}@{corner_names[corner]}(TextOnly)"

    # Load compact official native-transparent Comil Trio PNG (refined ~114px tall — NEVER bulky!)
    prod = Image.open(COMIL_TRIO_ALPHA_PNG).convert("RGBA")
    target_h = 114
    target_w = int(round(prod.width * (target_h / float(prod.height))))
    prod_res = prod.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # ── Case 2B: Style B = True Frosted Apple Glassmorphism Compact Corner Pill (ZERO full-bottom gradient!)
    if style == 1:
        box_w, box_h = 466, 98
        top_pop = 20
        pad = 22
        cw, ch = box_w + pad * 2, box_h + top_pop + pad * 2
        paste_x = (48 - pad) if corner == 0 else (888 - box_w - pad)
        paste_y = 1446 - (box_h + top_pop) - pad
        cy = pad + top_pop

        im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        crop_x0 = max(0, min(W - cw, paste_x))
        crop_y0 = max(0, min(H - ch, paste_y))
        bg_crop = s2_bg_rgb.crop((crop_x0, crop_y0, crop_x0 + cw, crop_y0 + ch)).filter(ImageFilter.GaussianBlur(radius=20))
        bg_crop = ImageEnhance.Brightness(bg_crop).enhance(1.10)
        glass_rgba = bg_crop.convert("RGBA")
        glass_rgba.alpha_composite(Image.new("RGBA", (cw, ch), (255, 253, 252, 148)))

        mask = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(mask).rounded_rectangle([pad, cy, pad + box_w, cy + box_h], radius=24, fill=255)

        sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, cy + 7, pad + box_w, cy + box_h + 7], radius=24, fill=(18, 22, 34, 72))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=10)))

        glass_masked = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        glass_masked.paste(glass_rgba, (0, 0), mask)
        im.alpha_composite(glass_masked)

        d_rim = ImageDraw.Draw(im)
        d_rim.rounded_rectangle([pad, cy, pad + box_w, cy + box_h], radius=24, outline=(255, 255, 255, 232), width=2)
        d_rim.line([(pad + 26, cy + 2), (pad + box_w - 26, cy + 2)], fill=(255, 255, 255, 250), width=2)

        px = pad + 10
        py = cy + box_h - target_h - 4
        psh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(psh).ellipse([px + 10, py + target_h - 10, px + target_w - 8, py + target_h + 6], fill=(20, 16, 24, 78))
        im.alpha_composite(psh.filter(ImageFilter.GaussianBlur(radius=6)))
        im.alpha_composite(prod_res, (px, py))

        d = ImageDraw.Draw(im)
        tx = px + target_w + 14
        f_br = load_font("BeVietnamPro_Black.ttf", 30)
        f_ln = load_font("BeVietnamPro_Bold.ttf", 19)
        d.text((tx, cy + 9), "COMIL", font=f_br, fill=(204, 22, 86, 255))
        d.text((tx, cy + 45), "Hỗ trợ giảm nôn trớ,", font=f_ln, fill=(26, 30, 42, 255))
        d.text((tx, cy + 69), "đầy hơi & khóc dạ đề", font=f_ln, fill=(0, 114, 128, 255))
        return im, paste_x, paste_y, f"{style_names[style]}@{corner_names[corner]}"

    # ── Case 2A / 2C: Seamless Full-Width Bottom Band (W=1080, Y=960..1920) — ZERO localized blotch/smudge!
    # Smooth S-curve rises gently from 0% at Y=960 -> rich readable veil across Y=1320..1460 -> velvety bottom edge!
    band_y0 = 960
    band_h = H - band_y0  # 960px ultra-smooth edge-to-edge veil rising naturally from bottom of frame
    im = Image.new("RGBA", (W, band_h), (0, 0, 0, 0))

    y_pos = np.linspace(float(band_y0), float(H - 1), band_h, dtype=np.float32)[:, None]
    # Smoothstep from Y=980 (0.0) to Y=1540 (1.0), staying smooth & solid below Y=1540
    t_curve = np.clip((y_pos - 980.0) / 560.0, 0.0, 1.0)
    smooth = t_curve * t_curve * (3.0 - 2.0 * t_curve)

    if style == 0:
        # STYLE A: Seamless Full-Bottom Cinema Dark Gradient (smooth velvety charcoal fade — 100% readable, ZERO stain!)
        alpha_curve = np.clip(smooth * 198.0, 0.0, 198.0).astype(np.uint8)
        grad = np.zeros((band_h, W, 4), dtype=np.uint8)
        grad[:, :, 0], grad[:, :, 1], grad[:, :, 2] = 16, 14, 22
        grad[:, :, 3] = np.broadcast_to(alpha_curve, (band_h, W))
        im.alpha_composite(Image.fromarray(grad))
        brand_col = (255, 255, 255, 255)
        l1_col = (252, 250, 248, 252)
        l2_col = (164, 244, 236, 255)
        shadow_col = (8, 6, 12, 225)
    else:
        # STYLE C: Seamless Full-Bottom Pearl-White Magazine Veil (silky Vogue/Mustela fade — 100% readable over dark clothes!)
        alpha_curve = np.clip(smooth * 234.0, 0.0, 234.0).astype(np.uint8)
        grad = np.zeros((band_h, W, 4), dtype=np.uint8)
        grad[:, :, 0], grad[:, :, 1], grad[:, :, 2] = 255, 253, 250
        grad[:, :, 3] = np.broadcast_to(alpha_curve, (band_h, W))
        im.alpha_composite(Image.fromarray(grad))
        brand_col = (204, 22, 86, 255)
        l1_col = (22, 26, 38, 255)
        l2_col = (0, 110, 124, 255)
        shadow_col = None

    # Compact floating corner lockup positioned cleanly inside Safe Bottom-Left or Safe Bottom-Right-Inner!
    f_br = load_font("BeVietnamPro_Black.ttf", 32)
    f_ln = load_font("BeVietnamPro_Bold.ttf", 20)
    dummy_d = ImageDraw.Draw(im)
    text_block_w = int(round(max(
        dummy_d.textlength("COMIL", font=f_br),
        dummy_d.textlength("Hỗ trợ giảm nôn trớ,", font=f_ln),
        dummy_d.textlength("đầy hơi & khóc dạ đề", font=f_ln),
    )))
    total_lock_w = target_w + 16 + text_block_w
    px = 52 if corner == 0 else (886 - total_lock_w)
    py = (1444 - band_y0) - target_h  # Bottom of packshot sits cleanly at Y=1444 (strictly above Y=1470 TikTok UI!)

    # Realistic soft contact shadow ONLY underneath the packshot base
    psh = Image.new("RGBA", (W, band_h), (0, 0, 0, 0))
    sh_alpha = 110 if style == 0 else 68
    ImageDraw.Draw(psh).ellipse([px + 10, py + target_h - 10, px + target_w - 8, py + target_h + 7], fill=(16, 14, 20, sh_alpha))
    im.alpha_composite(psh.filter(ImageFilter.GaussianBlur(radius=7)))
    im.alpha_composite(prod_res, (px, py))

    # Ultra-clean editorial typography (NO cramped pill!)
    tx = px + target_w + 16
    ty = py + 12
    if shadow_col:
        sh_t = Image.new("RGBA", (W, band_h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh_t)
        sd.text((tx, ty + 2), "COMIL", font=f_br, fill=shadow_col)
        sd.text((tx, ty + 40), "Hỗ trợ giảm nôn trớ,", font=f_ln, fill=shadow_col)
        sd.text((tx, ty + 66), "đầy hơi & khóc dạ đề", font=f_ln, fill=shadow_col)
        im.alpha_composite(sh_t.filter(ImageFilter.GaussianBlur(radius=4)))

    d = ImageDraw.Draw(im)
    d.text((tx, ty), "COMIL", font=f_br, fill=brand_col)
    d.text((tx, ty + 38), "Hỗ trợ giảm nôn trớ,", font=f_ln, fill=l1_col)
    d.text((tx, ty + 64), "đầy hơi & khóc dạ đề", font=f_ln, fill=l2_col)
    return im, 0, band_y0, f"{style_names[style]}@{corner_names[corner]}"


def build_source_credit_badge(label: str = "Ảnh minh họa · Nguồn: Internet") -> Image.Image:
    """Build a crisp, subtle editorial credit pill strictly inside Safe Zone for internet-sourced background photos."""
    f = load_font("BeVietnamPro_SemiBold.ttf", 18)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = int(round(dummy.textlength(label, font=f)))
    px, py = 13, 6
    bw, bh = tw + px * 2, 32
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=16, fill=(18, 20, 28, 138), outline=(255, 255, 255, 76), width=1)
    d.text((px, py), label, font=f, fill=(252, 250, 248, 232))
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
    font = load_font("BeVietnamPro_Bold.ttf", 48)
    chunks = build_sub_chunks(words, font, max_w=SUB_W - 44)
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

    sp_w = 14
    line_h = 64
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
    exclude_palettes: set[str] | None = None,
    exclude_shot_types: set[str] | None = None,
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

    # 1. Voice Q1 ONLY (Google AI Studio Gemini 3.1 Flash TTS `Leda` + fallback) + Master Organic Audio
    q1_res = asyncio.run(synthesize_q1_voice(idea["q1_audio"], audio_dir, seed_int=seed_int))
    total_s, scenes_meta, norm_wav = build_organic_master_audio(q1_res, audio_dir, seed_int=seed_int)

    # 2. Fetch bespoke 35mm photo for Screen 1 & Screen 2 with palette + camera-angle anti-repetition
    excl_s1 = set(exclude_scenes or set())
    excl_p1 = set(exclude_palettes or set())
    excl_st1 = set(exclude_shot_types or set())
    s1_meta: dict[str, str] = {}
    s1_photo_path, s1_used_scene, s1_bucket = generate_candid_photo(
        idea["s1_photo_prompt"],
        visuals_dir / "s1_daylight.jpg",
        exclude_names=excl_s1,
        exclude_palettes=excl_p1,
        exclude_shot_types=excl_st1,
        meta_out=s1_meta,
    )
    cover_rgb = build_natural_editorial_cover(s1_photo_path, idea)
    cover_rgb.save(cover_path)

    over_s1 = prepare_oversized_rgb(Image.open(s1_photo_path).convert("RGB"), margin=1.06)
    used_scenes: list[str] = [s for s in (s1_used_scene,) if s]
    used_palettes: list[str] = [p for p in (s1_meta.get("palette"),) if p]
    used_shot_types: list[str] = [st for st in (s1_meta.get("shot_type"),) if st]
    if idea.get("include_comil"):
        s2_rgb, _ = load_real_comil_studio_stage(int(idea.get("surface_id", 0)))
    else:
        excl_s2 = set(excl_s1)
        if s1_used_scene:
            excl_s2.add(s1_used_scene)
        excl_b = {s1_bucket} if s1_bucket else None
        excl_p2 = set(excl_p1) | ({s1_meta["palette"]} if s1_meta.get("palette") else set())
        excl_st2 = set(excl_st1) | ({s1_meta["shot_type"]} if s1_meta.get("shot_type") else set())
        s2_meta: dict[str, str] = {}
        s2_photo_path, s2_used_scene, _ = generate_candid_photo(
            idea["s2_photo_prompt"],
            visuals_dir / "s2_daylight.jpg",
            exclude_names=excl_s2,
            exclude_buckets=excl_b,
            exclude_palettes=excl_p2,
            exclude_shot_types=excl_st2,
            meta_out=s2_meta,
        )
        if s2_used_scene:
            used_scenes.append(s2_used_scene)
        if s2_meta.get("palette"):
            used_palettes.append(s2_meta["palette"])
        if s2_meta.get("shot_type"):
            used_shot_types.append(s2_meta["shot_type"])
        s2_rgb = Image.open(s2_photo_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    over_s2 = prepare_oversized_rgb(s2_rgb, margin=1.06)

    # 3. Pre-build SINGLE BIG Question Sticker + SINGLE Unified Set of BIG Answer Lines (ZERO new text on Màn 2!)
    #    + Compact Pro Agency Comil Corner Lockup rotating across 3 Styles (A/B/C) & 2 Safe Corners!
    p_col = PILLAR_META.get(idea["pillar"], {}).get("avatar_col", (236, 112, 146))
    pinned_sticker = build_native_comment_sticker(idea["s1_comment_meta"], idea["s1_comment_text"], p_col, tilt=-0.4)
    if idea.get("rich_answers"):
        ans_lines_unified = build_rich_answer_cards(idea["rich_answers"])
        is_rich_cards = True
    else:
        ans_lines_unified = [build_capcut_answer_line(pre, hi, post, col) for pre, hi, post, col in idea["s1_answers"]]
        is_rich_cards = False
    comil_soft_note_im = (
        build_comil_soft_note_strip(idea["comil_note"])
        if (not idea.get("include_comil")) and bool((idea.get("comil_note") or "").strip())
        else None
    )
    style_idx = (seed_int - 1) % 3
    corner_idx = ((seed_int - 1) // 3) % 2
    comil_corner, corner_x, corner_y, corner_desc = build_compact_comil_corner_lockup(
        s2_rgb,
        style_idx=style_idx,
        corner_idx=corner_idx,
        include_packshot=not bool(idea.get("include_comil")),
    )
    print(f"[render] Lockup {iid}: {corner_desc} @ ({corner_x}, {corner_y}), size={comil_corner.size}")
    source_credit_badge = build_source_credit_badge("Ảnh minh họa · Nguồn: Internet")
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
        if s_idx > 0 and lt < 0.28:
            prev_st = handheld_camera_crop(over_s1, 1.0, gt, zoom_in=True)
            stage = Image.blend(prev_st, stage, lt / 0.28)

        g_idx = (f_idx // 3) % len(grain_pool)
        st_arr = np.clip(np.asarray(stage, dtype=np.int16) + grain_pool[g_idx], 0, 255).astype(np.uint8)
        canvas = Image.fromarray(st_arr).convert("RGBA")

        # Bottom scrim & CapCut subtitle ONLY on Màn 1 (Màn 2 keeps background bright & clean for Comil Corner Lockup!)
        if sc["res"] is not None:
            canvas.alpha_composite(bot_scrim)

        # SINGLE BIG Pinned Question Sticker stays steady across BOTH Màn 1 & Màn 2 (slides in once at Màn 1!)
        if s_idx == 0:
            p_st = ease_out_cubic(lt / 0.28)
            dy_st = int(round(-16 * (1.0 - p_st)))
        else:
            dy_st = 0
        canvas.alpha_composite(pinned_sticker, (SAFE_CX - pinned_sticker.width // 2, 194 + dy_st))

        # SINGLE Unified Editorial Answer Cards (fade in smoothly during Màn 1, stay 100% steady on Màn 2 — ZERO new text on Màn 2!)
        cur_ay = 194 + pinned_sticker.height + 6
        step_overlap = 14 if is_rich_cards else 18
        for ai, al_im in enumerate(ans_lines_unified):
            if s_idx == 0:
                t_on = (0.28 + ai * 0.85) if is_rich_cards else (0.26 + ai * 0.36)
                if lt < t_on:
                    cur_ay += al_im.height - step_overlap
                    continue
                p_a = ease_out_cubic((lt - t_on) / 0.28)
                dy_a = int(round(14 * (1.0 - p_a)))
            else:
                p_a = 1.0
                dy_a = 0
            ax = SAFE_CX - al_im.width // 2
            ay = cur_ay + dy_a
            if p_a < 0.99:
                faded = al_im.copy()
                faded.putalpha(faded.split()[3].point(lambda v: int(v * p_a)))
                canvas.alpha_composite(faded, (ax, ay))
            else:
                canvas.alpha_composite(al_im, (ax, ay))
            cur_ay += al_im.height - step_overlap

        # On Màn 2 ('phần sau'), gently reveal slim 1-2 line 'Gợi ý Comil:' strip below Card 2 on Tier-2 videos!
        if comil_soft_note_im is not None and s_idx == 1 and lt >= 0.24:
            p_sn = ease_out_cubic((lt - 0.24) / 0.34)
            dy_sn = int(round(12 * (1.0 - p_sn)))
            sx = SAFE_CX - comil_soft_note_im.width // 2
            sy = cur_ay + 2 + dy_sn
            if p_sn < 0.99:
                f_sn = comil_soft_note_im.copy()
                f_sn.putalpha(f_sn.split()[3].point(lambda v: int(v * p_sn)))
                canvas.alpha_composite(f_sn, (sx, sy))
            else:
                canvas.alpha_composite(comil_soft_note_im, (sx, sy))

        # On Màn 2, smoothly reveal SMALL Compact Pro Agency Comil Corner Lockup inside Safe Corner!
        if s_idx == 1 and lt >= 0.24:
            p_ft = ease_out_cubic((lt - 0.24) / 0.36)
            dy_ft = 0 if comil_corner.width >= W else int(round(16 * (1.0 - p_ft)))
            if p_ft < 0.99:
                ff = comil_corner.copy()
                ff.putalpha(ff.split()[3].point(lambda v: int(v * p_ft)))
                canvas.alpha_composite(ff, (corner_x, corner_y + dy_ft))
            else:
                canvas.alpha_composite(comil_corner, (corner_x, corner_y))

        # Subtle 'Ảnh minh họa · Nguồn: Internet' credit badge strictly at Bottom-Right (Safe) OR Top-Left!
        # - When Comil corner lockup is Bottom-Left (corner_idx == 0) -> place credit cleanly at Bottom-Right-Safe!
        # - When Comil corner lockup is Bottom-Right-Safe (corner_idx == 1) -> place credit cleanly at Top-Left (above Question Sticker)!
        # - On Màn 2 of Comil Studio videos (include_comil=True), hide it because Màn 2 is our own real Comil studio photo!
        show_credit = (s_idx == 0) or (not bool(idea.get("include_comil")))
        if show_credit:
            if corner_idx == 0:
                cr_x = 892 - source_credit_badge.width
                cr_y = 1310 if s_idx == 0 else (1444 - source_credit_badge.height)
            else:
                cr_x = 52
                cr_y = 168
            canvas.alpha_composite(source_credit_badge, (cr_x, cr_y))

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
        "used_palettes": used_palettes,
        "used_shot_types": used_shot_types,
    }
