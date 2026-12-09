# -*- coding: utf-8 -*-
"""Cross-platform configuration for Comil Short Factory (Windows + Ubuntu GitHub Actions)."""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
AUDIO_DIR = ASSETS_DIR / "audio"
SCENES_DIR = ASSETS_DIR / "scenes"
SCENES_AI_DIR = ASSETS_DIR / "scenes_ai"
COMIL_REAL_DIR = ASSETS_DIR / "comil_real"
DATA_DIR = ROOT_DIR / "data"
STATE_DIR = ROOT_DIR / "state"
JOBS_DIR = ROOT_DIR / "jobs"

for _d in (DATA_DIR, STATE_DIR, JOBS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

IDEAS_JSON = DATA_DIR / "comil_100_ideas.json"
IDEAS_CSV = DATA_DIR / "comil_100_ideas.csv"
IDEAS_MD = DATA_DIR / "COMIL_100_VIDEO_PLAN.md"
PEXELS_CATALOG_JSON = DATA_DIR / "pexels_verified_catalog.json"
STATE_FILE = STATE_DIR / "produced_state.json"

PIANO_BGM_PATH = AUDIO_DIR / "warm_acoustic_piano_bgm.wav"
BGM_DIR = AUDIO_DIR / "bgm"
COMIL_TRIO_ALPHA_PNG = COMIL_REAL_DIR / "comil_trio_alpha.png"
COMIL_STUDIO_PHOTOS = [
    COMIL_REAL_DIR / "comil_studio_clean_white.jpg",
    COMIL_REAL_DIR / "comil_studio_pink_blue.jpg",
]

# Google Drive & Google Sheet ("Comil Short") settings
SPREADSHEET_ID = os.environ.get("COMIL_SPREADSHEET_ID", "14tqKftTqlesnb0NqJZU-_f1EsWWywYqO36NiuDdmaTo")
WORKSHEET_NAME = os.environ.get("COMIL_WORKSHEET_NAME", "Comil Short")
DRIVE_FOLDER_NAME = os.environ.get("COMIL_DRIVE_FOLDER_NAME", "Comil Short")

# 10 columns identical to legacy "Comil" sheet + Column K "Tiêu đề + Hashtag"
HEADER_ROW_11 = [
    "Title",
    "Link file",
    "thumbnail",
    "length",
    "link youtube videos",
    "Đã đăng",
    "Đã xóa",
    '=COUNTIFS(B:B;"<>";F:F;"")',
    "Link",
    ">90MB",
    "Tiêu đề + Hashtag",
]

# Video / Audio Technical Specs (Native CapCut / Anti-AI 10s Standard)
W, H, FPS = 1080, 1920, 30
SAMPLE_RATE = 44100
COVER_DURATION_S = 0.40
COVER_FRAMES = int(round(COVER_DURATION_S * FPS))  # 12 crisp locked frames @ 0:00
TTS_VOICE = os.environ.get("COMIL_TTS_VOICE", "vi-VN-HoaiMyNeural")
GEMINI_TTS_VOICE = os.environ.get("COMIL_GEMINI_TTS_VOICE", "Leda")
GEMINI_TTS_STYLE_PROMPT = (
    "Speak casually, warmly, and naturally in everyday Northern Vietnamese (Hanoi accent), "
    "like a real young Vietnamese mother softly asking a close friend or pediatrician in daily conversation. "
    "Keep a natural conversational rhythm, soft genuine curiosity, light natural breath on commas, and relaxed human pacing—"
    "never sound like a formal announcer, news anchor, or robot. Read ONLY the Vietnamese sentence below:"
)

# Safe Zone geometry (1080x1920 TikTok / Reels / Shorts: right buttons >= X=910, bottom UI >= Y=1470)
SAFE_CX = 472
SUB_X = 67
SUB_W = 810
SUB_Y = 1356
SUB_H = 148

# 3 warm editorial cover accent palettes (rotated subtly across videos)
COVER_THEMES = [
    {
        "name": "rose_teal",
        "wash_rgb": (252, 247, 242),
        "hi_rgba": (255, 198, 218, 228),
        "l1_rgba": (34, 24, 38, 255),
        "l2_rgba": (200, 26, 86, 255),
        "l2_sh_rgba": (240, 206, 218, 220),
        "line_rgba": (22, 118, 128, 175),
        "pill_rgba": (22, 66, 82, 248),
        "pill_txt_rgba": (255, 249, 243, 255),
    },
    {
        "name": "teal_amber",
        "wash_rgb": (247, 250, 249),
        "hi_rgba": (176, 238, 242, 228),
        "l1_rgba": (22, 42, 52, 255),
        "l2_rgba": (12, 122, 134, 255),
        "l2_sh_rgba": (196, 232, 236, 220),
        "line_rgba": (200, 74, 112, 175),
        "pill_rgba": (168, 32, 78, 248),
        "pill_txt_rgba": (255, 250, 246, 255),
    },
    {
        "name": "warm_plum",
        "wash_rgb": (253, 248, 240),
        "hi_rgba": (255, 228, 158, 232),
        "l1_rgba": (42, 28, 34, 255),
        "l2_rgba": (174, 38, 88, 255),
        "l2_sh_rgba": (242, 216, 192, 220),
        "line_rgba": (96, 128, 118, 175),
        "pill_rgba": (46, 56, 72, 248),
        "pill_txt_rgba": (255, 250, 244, 255),
    },
]

PILLAR_META = {
    "non_tro": {"name": "Nôn trớ & Ọc sữa", "avatar_col": (236, 112, 146)},
    "khoc_da_de": {"name": "Khóc dạ đề & Giấc ngủ", "avatar_col": (166, 118, 204)},
    "vo_o_hoi": {"name": "Vỗ ợ hơi & Cho bú", "avatar_col": (72, 178, 188)},
    "day_hoi_tieu_hoa": {"name": "Đầy hơi & Tiêu hóa", "avatar_col": (224, 142, 76)},
    "comil_giai_phap": {"name": "Giải đáp Comil & Cơ chế", "avatar_col": (214, 72, 124)},
}
