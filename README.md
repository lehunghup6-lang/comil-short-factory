# Comil Short 10s Factory (100% Cloud Automation trên GitHub Actions)

Dây chuyền sản xuất tự động **100 Video Ngắn ~10 giây (9:16, 1080×1920, 30fps CFR)** cho kênh **Comil & Mẹ Bé**, thiết kế theo chuẩn **Native CapCut / Anti-AI** (xóa sạch "mùi AI") và đồng bộ trực tiếp lên **Google Drive (Multi-Drive Pool)** + **Google Sheet tab `Comil Short`** + **Telegram**.

## 1. Phong Cách Video 10s Chuẩn Anti-AI (Đã Kiểm Chứng)
- **Bìa `0:00` (`0.40s`, 12 frames khóa cứng `1.0×`):** Phong cách Tạp Chí Ánh Sáng Ban Ngày (*Natural Daylight Editorial*), không phủ đen clickbait, không viền dày hay mũi tên neon, xoay vòng 3 bảng màu ấm.
- **Màn 1 (`~4.75s`):** **CHỈ đọc duy nhất câu hỏi mở đầu** (giọng nữ tự nhiên `+12%..+18%` qua bộ lọc *Podcast Warmth EQ* + lấy hơi `110ms`), đi kèm Sticker Trả Lời Bình Luận TikTok nghiêng nhẹ `±1.2°`, 3 dòng giải đáp CapCut highlight pastel và phụ đề trắng mềm.
- **Màn 2 (`~4.75s`):** **TẮT HOÀN TOÀN voice AI & bỏ sạch phụ đề đáy** — nhạc **Piano Acoustic mộc (CC BY 3.0)** tự nhả sidechain ngân dịu lên; hiển thị câu hỏi tiếp theo + 3 dòng giải đáp phía trên **hộp Comil thật đặt trên 6 mặt bàn gỗ nắng sáng đã hiệu chuẩn bóng tiếp xúc thật (`Contact Shadow`)** (với video có Comil) hoặc **ảnh chụp 35mm đời thực** (với video thuần TOFU).
- **Chất liệu máy quay thật:** Phủ hạt phim 35mm động `12fps` (`sigma=4.0`) + rung tay cầm phi tuần hoàn (`±3px`), chuẩn hóa âm thanh **`-14 LUFS / -1.5 dBTP`**, metadata sạch (`-map_metadata -1`).

## 2. Kế Hoạch 100 Video Bám Sát Thực Tế (`data/COMIL_100_VIDEO_PLAN.md`)
Toàn bộ **100 video (`CS-001` → `CS-100`)** đã qua bộ kiểm duyệt pháp lý & độ dài đa nền tảng (`python -m pipeline.lint_ideas` — **100/100 PASS**), xoay vòng xen kẽ **5 trụ cột × 20 video**:
1. **Nôn trớ & Ọc sữa** (`non_tro`)
2. **Khóc dạ đề (Colic) & Giấc ngủ** (`khoc_da_de`)
3. **Vỗ ợ hơi, Khớp ngậm & Kỹ thuật bú** (`vo_o_hoi`)
4. **Đầy hơi, Chướng bụng, Rặn xì hơi & Kháng sinh** (`day_hoi_tieu_hoa`)
5. **Giải đáp thực tế về Comil, Simethicone & Men nấm *S. boulardii*** (`comil_giai_phap`)

> Tỷ lệ cân bằng tự nhiên: **57 video lồng ghép giải pháp Comil đúng ngữ cảnh** + **43 video thuần kiến thức chăm bé (TOFU)** — tuyệt đối không rập khuôn, không spam quảng cáo.

## 3. Cấu Trúc Google Sheet Tab `Comil Short` (11 Cột `A:K`)
- **Cột `A` → `J`:** Giữ nguyên **100% chuẩn Make.com** như tab `Comil` cũ (`Title`, `Link file`, `thumbnail`, `length`, `link youtube videos`, `Đã đăng`, `Đã xóa`, `=COUNTIFS(...)`, `Link`, `>90MB`).
- **Cột `K` (`Tiêu đề + Hashtag` — MỚI):** **CHỈ gồm Tiêu đề ngắn cuốn hút + 3–4 Hashtag không dấu viết thường**, khóa cứng **`<= 100 ký tự`** để copy/đăng trực tiếp lên **YouTube Shorts, TikTok, Facebook Reels và Instagram Reels** không bị cắt chữ hay vi phạm chính sách.

## 4. Cách Vận Hành Trên GitHub Actions (`lehunghup6-lang/comil-short-factory`)
- **Lịch chạy tự động:** Mỗi sáng **08:30 giờ Việt Nam (`01:30 UTC`)** tự sản xuất **2 video kế tiếp** chưa làm trong danh sách 100 video → tự QC → tự upload Drive (`Comil Short`) → tự ghi vào Sheet `Comil Short` → gửi báo cáo + video sang Telegram → tự commit `state/produced_state.json`.
- **Chạy thủ công bất kỳ lúc nào:** Vào tab **Actions → Comil Short 10s Factory → Run workflow**, chọn `count` (`1..10`) hoặc điền `idea_id` cụ thể (VD `CS-005`).
- **Kích hoạt chính xác từng giây qua `cron-job.org` (tùy chọn):**
  - URL: `POST https://api.github.com/repos/lehunghup6-lang/comil-short-factory/actions/workflows/produce_comil_shorts.yml/dispatches`
  - Body: `{"ref":"main","inputs":{"count":"2","dry_run":"false"}}`

## 5. Danh Sách GitHub Secrets Bắt Buộc (Đã Cấu Hình Sẵn)
- `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` — sinh ảnh chụp 35mm đời thực miễn phí (`10.000 neurons/ngày`).
- `GDRIVE_TOKENS_B64` — bộ 4 tài khoản Multi-Drive Storage Pool (~54 GB trống).
- `GSHEETS_SERVICE_ACCOUNT_B64` — quyền ghi Google Sheet `Comil Short`.
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` — gửi video & báo cáo về điện thoại.
