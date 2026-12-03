# 🎬 Antigravity 3D Claymation YouTube Studio Harness

Hệ thống **3D-Anchored Closed-Loop Video Harness** sản xuất phim hoạt hình đất sét 3D nhiều tập trên YouTube, thiết kế chuyên biệt cho **Google Antigravity IDE**.

## 1. Cấu hình Trung tâm (`config/studio.config.json`)
Mọi lựa chọn engine mặc định & số luồng xử lý song song đều nằm tại `config/studio.config.json`:
- **Series đang kích hoạt (`active_series`)**: `"dai-chien-chung-cu"`
- **Cổng sinh Ảnh/Video chính (`providers.video_image.default`)**: `"google-flow-cdp"` (kết nối Chrome cổng `9222` chạy Nano Banana Pro + Veo 3.1 First & Last Frame; tự động fallback sang `gemini-api` hoặc `animatic-3d` khi test offline 0 credit).
- **Cổng Giọng nói chính (`providers.tts.default`)**: `"gemini-tts"` (Gemini Native Audio TTS `gemini-2.5-flash-preview-tts`; fallback sang `elevenlabs` -> `edge-tts`).
- **Tối ưu Đa luồng (`concurrency`)**: Xử lý đồng thời TTS (`8` async workers), Three.js (`6` WebGL tabs), Google Flow CDP (`2` tabs có giãn nhịp chống đụng modal), OpenCV LAB Color Match (`6` threads), và kết xuất Remotion song song cả 3 định dạng (`16:9 Master`, `9:16 Shorts`, `3x Thumbnails A/B/C`).

## 2. Kiến trúc Đa Series & Tách biệt Skills
- **Skills dùng chung cho mọi bộ phim**: `.agents/skills/` (`01a` đến `07-kaizen-bug-to-skill`).
- **Thư mục riêng từng Series**: `series/<series-slug>/` (ví dụ `series/dai-chien-chung-cu/`), chứa thế giới 3D, nhân vật, tập phim và **Skills đặc thù riêng của series đó** tại `series/<series-slug>/.agents/skills/`.
- Tạo series mới hoặc chuyển series:
  ```powershell
  uv run python scripts/studio_ctl.py new-series khu-pho-ma-quai --title "Khu Phố Ma Quái"
  uv run python scripts/studio_ctl.py switch-series dai-chien-chung-cu
  ```

## 3. Lệnh Chạy Dây Chuyền Toàn Tập (Đa luồng Khép kín)
```powershell
# Kiểm tra trạng thái cấu hình, skills và khóa SHA-256 thế giới 3D
uv run python scripts/studio_ctl.py status

# Chạy toàn bộ 7 chặng xuất bản Tập 1 (tự động dùng google-flow-cdp nếu Chrome 9222 đang mở, hoặc xuất bản nháp 3D Animatic 0-credit)
uv run python scripts/run_episode_pipeline.py --series dai-chien-chung-cu --episode ep01_chiec_dep_to_ong

# Mở giao diện trực quan Remotion Studio để xem/tinh chỉnh timeline
npx.cmd remotion studio remotion/index.ts
```

## 4. Tự Tiến Hóa Đóng Gói Lỗi Thành Skill (`07-kaizen-bug-to-skill`)
Mỗi khi khắc phục được một lỗi kỹ thuật hoặc lỗi prompt lặp lại, đóng gói ngay thành Skill dùng chung (`--scope shared`) hoặc Skill riêng của series (`--scope series`):
```powershell
uv run python scripts/studio_ctl.py crystallize-skill --scope series --series dai-chien-chung-cu --name kinh-to-truong --description "..." --symptom "..." --root-cause "..." --fix-steps "Bước 1||Bước 2"
```
