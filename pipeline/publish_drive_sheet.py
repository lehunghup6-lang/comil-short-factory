# -*- coding: utf-8 -*-
"""Cloud-ready Multi-Drive Pool Uploader + Google Sheet 'Comil Short' (11 columns A..K) + Telegram Notifier.

Works seamlessly in TWO environments:
1. GitHub Actions (Ubuntu Cloud): reads base64 secrets
   - `GDRIVE_TOKENS_B64`: base64 JSON dict `{"token.json": {...}, "token_drive2.json": {...}, ...}`
   - `GSHEETS_SERVICE_ACCOUNT_B64`: base64 JSON of Google Service Account
   - `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`
2. Local Windows Dev: falls back cleanly to `D:/AT/Tiktoktodropbox/` credentials & `~/.gemini/config/telegram/`.
"""
from __future__ import annotations

import base64
import json
import os
import tempfile
from pathlib import Path
from typing import Any

import gspread
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as UserCredentials
from google.oauth2.service_account import Credentials as SACredentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from .config import DRIVE_FOLDER_NAME, HEADER_ROW_11, SPREADSHEET_ID, WORKSHEET_NAME

DRIVE_SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/spreadsheets",
]
LOCAL_TIKTOK_DIR = Path(r"D:\AT\Tiktoktodropbox")


def _load_drive_token_payloads() -> list[tuple[str, dict[str, Any]]]:
    raw_b64 = os.environ.get("GDRIVE_TOKENS_B64", "").strip()
    if raw_b64:
        data = json.loads(base64.b64decode(raw_b64).decode("utf-8"))
        if isinstance(data, dict):
            return [(k, v) for k, v in data.items()]
        if isinstance(data, list):
            return [(f"drive_{i+1}.json", v) for i, v in enumerate(data)]

    # Local fallback
    found: list[tuple[str, dict[str, Any]]] = []
    if LOCAL_TIKTOK_DIR.exists():
        for name in ["token.json", "token_drive2.json", "token_drive3.json", "token_drive4.json"]:
            for base in (LOCAL_TIKTOK_DIR / "tokens", LOCAL_TIKTOK_DIR):
                p = base / name
                if p.exists() and not any(x[0] == name for x in found):
                    found.append((name, json.loads(p.read_text(encoding="utf-8"))))
    return found


def _get_or_create_folder(service: Any, folder_name: str) -> str:
    q = f"name = '{folder_name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    items = service.files().list(q=q, fields="files(id, name)").execute().get("files", [])
    if items:
        return items[0]["id"]
    folder = service.files().create(
        body={"name": folder_name, "mimeType": "application/vnd.google-apps.folder"},
        fields="id",
    ).execute()
    return folder["id"]


def upload_video_to_drive_pool(mp4_path: Path, folder_name: str = DRIVE_FOLDER_NAME) -> dict[str, str]:
    """Select an active Google Drive account with sufficient free space, upload MP4, and share publicly."""
    payloads = _load_drive_token_payloads()
    if not payloads:
        raise FileNotFoundError("Thiếu GDRIVE_TOKENS_B64 (GitHub Secret) và không tìm thấy token Google Drive local.")

    file_size_mb = mp4_path.stat().st_size / (1024.0 * 1024.0)
    selected_service = None
    selected_email = ""
    selected_name = ""

    for t_name, t_info in payloads:
        try:
            creds = UserCredentials.from_authorized_user_info(t_info, DRIVE_SCOPES)
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
            srv = build("drive", "v3", credentials=creds, cache_discovery=False)
            about = srv.about().get(fields="user, storageQuota").execute()
            email = about.get("user", {}).get("emailAddress", "unknown")
            q = about.get("storageQuota", {})
            limit = int(q.get("limit", 0))
            usage = int(q.get("usage", 0))
            free_mb = (limit - usage) / (1024.0 * 1024.0) if limit > 0 else 999999.0
            if free_mb > max(200.0, file_size_mb + 50.0):
                selected_service = srv
                selected_email = email
                selected_name = t_name
                print(f"[drive] Selected {t_name} ({email}) — {free_mb:.1f} MB free")
                break
            print(f"[drive] {t_name} ({email}) low space ({free_mb:.1f} MB), trying next...")
        except Exception as exc:
            print(f"[drive] skip {t_name}: {exc}")

    if selected_service is None:
        raise RuntimeError("Không có tài khoản Google Drive nào khả dụng hoặc đủ dung lượng trống!")

    folder_id = _get_or_create_folder(selected_service, folder_name)
    media = MediaFileUpload(str(mp4_path), mimetype="video/mp4", resumable=True)
    uploaded = (
        selected_service.files()
        .create(
            body={"name": mp4_path.name, "parents": [folder_id]},
            media_body=media,
            fields="id, name, webViewLink",
        )
        .execute()
    )
    fid = uploaded["id"]
    try:
        selected_service.permissions().create(fileId=fid, body={"role": "reader", "type": "anyone"}).execute()
    except Exception as exc:
        print(f"[drive] permission warn: {exc}")

    direct_link = f"https://drive.google.com/uc?export=download&id={fid}"
    view_link = uploaded.get("webViewLink") or f"https://drive.google.com/file/d/{fid}/view"
    print(f"[drive] Uploaded {mp4_path.name} -> {direct_link}")
    return {
        "file_id": fid,
        "direct_link": direct_link,
        "view_link": view_link,
        "account": f"{selected_name} ({selected_email})",
    }


def _open_comil_short_worksheet():
    sa_b64 = os.environ.get("GSHEETS_SERVICE_ACCOUNT_B64", "").strip()
    if sa_b64:
        info = json.loads(base64.b64decode(sa_b64).decode("utf-8"))
        creds = SACredentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    else:
        local_sa = LOCAL_TIKTOK_DIR / "credentials.json"
        if not local_sa.exists():
            raise FileNotFoundError("Thiếu GSHEETS_SERVICE_ACCOUNT_B64 và không thấy credentials.json local.")
        creds = SACredentials.from_service_account_file(str(local_sa), scopes=["https://www.googleapis.com/auth/spreadsheets"])

    gc = gspread.authorize(creds)
    ss = gc.open_by_key(SPREADSHEET_ID)
    try:
        ws = ss.worksheet(WORKSHEET_NAME)
        r1 = ws.row_values(1)
        if not r1 or len(r1) < 11 or r1[10].strip() != "Tiêu đề + Hashtag":
            ws.update(range_name="A1:K1", values=[HEADER_ROW_11], value_input_option="USER_ENTERED")
    except gspread.exceptions.WorksheetNotFound:
        ws = ss.add_worksheet(title=WORKSHEET_NAME, rows=500, cols=12)
        ws.update(range_name="A1:K1", values=[HEADER_ROW_11], value_input_option="USER_ENTERED")
        print(f"[sheet] Created worksheet '{WORKSHEET_NAME}' with 11 columns A1:K1")
    return ws


def record_row_to_comil_short_sheet(
    idea: dict[str, Any],
    drive_res: dict[str, str],
    duration_s: float,
    size_mb: float,
) -> int:
    """Append or update row across all 11 columns (A..J identical to legacy Comil + K 'Tiêu đề + Hashtag')."""
    ws = _open_comil_short_worksheet()
    existing = ws.get_all_values()

    caption_col_a = idea["fb_reels_caption"].strip()
    if "#reels" not in caption_col_a.lower():
        caption_col_a += " #reels"
    first_line = caption_col_a.splitlines()[0].strip()
    col_k_title_hashtag = idea["title_hashtag"].strip()

    over_90 = ">90MB" if size_mb > 90.0 else ""
    direct_link = "" if over_90 else drive_res["direct_link"]
    view_link = drive_res["view_link"]

    row_11 = [
        caption_col_a,        # A: Title (Caption bài viết chuẩn Make.com + #reels)
        direct_link,          # B: Link file (Direct Download Link)
        "",                   # C: thumbnail (giữ đúng format cũ)
        round(duration_s, 1), # D: length (giây)
        view_link,            # E: link youtube videos (Drive View Link)
        "",                   # F: Đã đăng
        "",                   # G: Đã xóa
        "",                   # H: Trống (hàng 1 là công thức COUNTIFS)
        "",                   # I: Link
        over_90,              # J: >90MB
        col_k_title_hashtag,  # K: Tiêu đề + Hashtag (CHỈ tiêu đề + hashtag <= 100 ký tự)
    ]

    matched_row = None
    for idx in range(2, len(existing) + 1):
        r = existing[idx - 1]
        ex_first = r[0].splitlines()[0].strip() if r and r[0] else ""
        ex_k = r[10].strip() if len(r) > 10 else ""
        da_dang = r[5].strip() if len(r) > 5 else ""
        if (ex_first == first_line or ex_k == col_k_title_hashtag) and not da_dang:
            matched_row = idx
            break

    if matched_row:
        ws.update(range_name=f"A{matched_row}:K{matched_row}", values=[row_11], value_input_option="USER_ENTERED")
        print(f"[sheet] Updated row {matched_row} on '{WORKSHEET_NAME}'")
        return matched_row

    ws.append_row(row_11, value_input_option="USER_ENTERED")
    new_row = len(existing) + 1
    print(f"[sheet] Appended row {new_row} on '{WORKSHEET_NAME}' | K ({len(col_k_title_hashtag)} chars): {col_k_title_hashtag}")
    return new_row


def send_telegram_report(message: str, files: list[Path] | None = None) -> bool:
    bot_tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not (bot_tok and chat_id):
        print("[telegram] Missing TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID — skipped.")
        return False
    try:
        requests.post(
            f"https://api.telegram.org/bot{bot_tok}/sendMessage",
            json={"chat_id": chat_id, "text": message, "disable_web_page_preview": True},
            timeout=20,
        )
        for fp in files or []:
            if not fp.exists() or fp.stat().st_size > 48 * 1024 * 1024:
                continue
            suf = fp.suffix.lower()
            if suf in {".png", ".jpg", ".jpeg"}:
                ep, field = "sendPhoto", "photo"
                data = {"chat_id": chat_id, "caption": fp.name}
            elif suf == ".mp4":
                ep, field = "sendVideo", "video"
                data = {
                    "chat_id": chat_id,
                    "caption": f"🎬 Video mẫu: {fp.name}",
                    "supports_streaming": "true",
                    "width": "1080",
                    "height": "1920",
                }
            else:
                ep, field = "sendDocument", "document"
                data = {"chat_id": chat_id, "caption": fp.name}
            with open(fp, "rb") as fh:
                requests.post(
                    f"https://api.telegram.org/bot{bot_tok}/{ep}",
                    data=data,
                    files={field: fh},
                    timeout=90,
                )
        print("[telegram] Delivered report & media cleanly.")
        return True
    except Exception as exc:
        print(f"[telegram] warn: {exc}")
        return False
