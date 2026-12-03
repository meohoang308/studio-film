# SOP Khóa Gương Mặt Nhân Vật & Chạy 100% Cảnh Veo Cho Phim 30–45 Phút Trên Google Flow

1. **Một Project Google Flow Duy Nhất Cho Cả Bộ Phim 30–45 Phút:**
   - Đặt tên Project trên Google Flow trùng với `project_slug` (ví dụ: `01_chuyen_cong_so_ban_can_bat_lang`).
   - Toàn bộ ảnh chân dung gốc của các nhân vật (`Vai Tung`, `Vai Hứng`, `Nữ Chính`, `Sếp`) nằm cố định trong mục **`Nhân vật`** của Project đó -> đảm bảo từ Cảnh `001` đến Cảnh `240` khuôn mặt, kiểu tóc, nốt ruồi, kính mắt của diễn viên giống nhau 99%!
2. **Sản Xuất Cuốn Chiếu Theo Lô 3 Tập / Lần (`Batch-of-3 Episodes`):**
   - Phim 35 phút (~210 cảnh Veo = `1.050 Flow credits` với `Veo 3.1 - Lite`).
   - Chia làm 6–7 đợt, mỗi đợt sinh & dựng trọn vẹn **3 Tập (~30 cảnh Veo)** -> vừa có ngay 3 Tập đăng TikTok/Reels hàng ngày giữ nhiệt kênh, vừa tích lũy sẵn các mảnh ghép Lossless để tới Tập cuối chỉ mất **15 giây** ghép thành **Bản Full Movie 35–45 phút** đăng YouTube!
3. **Đồng Bộ Nâng Nét Xuyên 2 Máy (`Máy bàn GTX 1080 Ti` <-> `Dell Precision 7760 RTX A4000`):**
   - Trên Dell 7760 (`RTX A4000`): `veo-ingest --upscale fast` tự động chạy phần cứng `NVEncC64 ngx-vsr` (~1s/clip).
   - Trên Máy bàn (`GTX 1080 Ti`): `veo-ingest --upscale fast` tự động chạy `NVEncC64 NIS` giữ da mặt diễn viên tự nhiên (~1s/clip), hoặc `--upscale deep` qua `Video2X v6 Real-ESRGAN` khi xuất bản `4K`.
