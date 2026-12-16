---
name: dccc-vn-apartment-comedy
description: Canonical writer & character bible skill for 'Đại Chiến Chung Cư: Khi Chó Quê Lên Phố' (10 Episodes, Unit 802). Enforces slow-burn pacing, witty Northern Vietnamese back-and-forth sparring ('ăn miếng trả miếng'), 9 Chekhov clues, and 4-layer Google Flow @VOICE_* locks.
---

# Đại Chiến Chung Cư: Khi Chó Quê Lên Phố — Biên Kịch Đấu Khẩu Từ Tốn & Chi Tiết

Use this series-dedicated skill alongside `.agents/skills/01a-series-twist-writer` for ALL episodes (`Tập 1 .. Tập 10`) of **Đại Chiến Chung Cư: Khi Chó Quê Lên Phố** (`series/dai-chien-chung-cu/`).

## 1. Thế Đối Lập Phản Sai Cảm (`LangGPT Kẻ Tung – Người Hứng`)
1. **`MUOP_CAM` (Mèo Phố Hình Quả Lê — Kẻ Tung Sĩ Diện)** vs. **`CAU_VANG` (Chó Quê Củ Lạc — Thật Thà Đâm Thấu Tim)** vs. **`XAM_DAI_CA` (Mèo Anh Viên Gạch — Trọng Tài Phũ Phàng)**:
   - *Mướp Cam* luôn tự nhận là "Thái tử nhà 80m²", khoe súp thưởng, đệm lông cừu, spa kiểu Pháp.
   - *Cậu Vàng* không bao giờ chửi lại — cậu dùng sự chất phác thôn quê để khen thật hoặc so sánh ngây thơ (*"Quả bí ngô to cỡ bác ở quê Bà Nội để dành nấu chè rằm"*, *"Hạt ba trăm nghìn giòn y hệt ngói vỡ sân đình"*), làm Mướp Cam tự nghẹn họng!
   - *Xám Đại Ca* ngồi bất động trên nóc kệ gỗ sồi, mắt lim dim kính râm đẩy trên trán phẳng, buông đúng 1 câu ngắn chấm điểm lạnh tanh.
2. **`ME_VUONG` (Mẹ Bỉm Khoa Học 4.0)** vs. **`BA_TRON` (Bà Nội Truyền Thống Ấm Áp)** vs. **`BO_COI` (Ông Bố Sợ Vợ Giấu Quỹ Đen Mua Ghế Massage)** vs. **`GA_NHON` (Hàng Xóm 804 Phông Bạt Đạo Lý)**:
   - Mâu thuẫn hai thế hệ nuôi con/nuôi thú nhưng thương nhau thật lòng, đối lập hoàn toàn với gã hàng xóm sống ảo úp mì tôm sau phông bạt dát vàng `2m²`.

## 2. Ba Nguyên Tắc Nâng Cấp Truyện ("Ăn Miếng Trả Miếng + Chậm Rãi + Chi Tiết")
1. **Đối đáp ăn miếng trả miếng theo chuỗi 5–7 nhịp**: Tuyệt đối không nhảy cóc từ câu chào sang cãi lộn. Luôn đi đủ vòng: *Khoe mẽ / Thăm dò -> Đỡ đòn nhẹ tênh -> Nói móc nâng quan điểm -> Khen đểu thật thà -> Bình luận chốt điểm của Xám Đại Ca -> Khoảng lặng đứng hình*.
2. **Diễn biến chậm rãi có nhịp thở (`0.85s` Eye-Lead + `>= 1.65s` Linger + `15–20%` Cảnh Không Thoại)**:
   - Giữa các màn đấu khẩu phải có cú máy thiết lập không gian, cú máy nhân vật lặng lẽ quan sát đạo cụ, và cú máy `ENSEMBLE_REACTION` (*Đại Tam Nguyên* `3.5s–4.0s` ngậm chặt môi, chớp mắt lệch pha `0.4s / 1.1s / 1.8s`).
3. **Mô tả Vi Diễn Xuất & Vật Lý Đất Sét Siêu Chi Tiết**:
   - Mọi cảnh bắt buộc mô tả rõ: hướng liếc mắt trước khi quay đầu, độ cụp/dựng của đôi tai lệch trên đầu `CAU_VANG`, nhịp vỗ cái bụng bí ngô tỉ lệ `1:3` của `MUOP_CAM`, chất gỗ sồi mật ong phản chiếu ánh nắng ấm `3800K` hay ánh đèn phòng ngủ vàng cắt chéo nền đêm xanh thẫm `#0F1E36` (`NIGHT_DOOR_CRACK`).
   - Khóa cứng 8 phôi giọng `@VOICE_MUOP_CAM` (`Sadachbia`), `@VOICE_XAM_DAI_CA` (`Charon`), `@VOICE_CAU_VANG` (`Fenrir`), `@VOICE_BO_COI` (`Orus`), `@VOICE_ME_VUONG` (`Zephyr`), `@VOICE_CUC_BOT` (`Achernar`), `@VOICE_BA_TRON` (`Aoede` — cấm từ `"khàn"`), `@VOICE_GA_NHON` (`Fenrir` cao giọng).
   - **Khóa Ngôn Ngữ 100% Giọng Hà Nội (Cấm Lai Miền Nam & Cấm IN HOA Gào Thét)**:
     - Tuyệt đối KHÔNG dùng từ địa phương miền Nam trong thoại (`má ơi`, `tía ơi`, `ủa`, `anh xám coi`, `coi kìa`, `nghen`, `hông`, `dữ vậy`, `bả`, `ổng`, `tui`, `chời ơi`, `bộ tưởng`) — vì Google Omni 1.2 sẽ tự động nhảy sang giọng Sài Gòn ở các cảnh cuối! Luôn dùng khẩu ngữ miền Bắc thuần (`Ối mẹ ơi`, `Ối giời ơi`, `Ơ kìa`, `Ơ sao`, `Anh Xám nhìn này`).
     - Tuyệt đối KHÔNG viết **IN HOA CẢ CÂU** (`>= 4` chữ viết hoa liên tiếp) và cấm các tính từ gào thét (`frantic`, `panicked`, `hyped`, `screaming`, `yelling`) khiến AI vỡ phôi giọng; viết chữ thường chuẩn chính tả kèm dấu `!` và sắc thái `"sounding startled, urgent, and expressive"` để giữ nguyên giọng Hà Nội đồng nhất từ đầu đến cuối tập.

## 3. Khóa Logic Kịch Bản & Bảng Xưng Hô Gia Đình 802
- **Bảng quan hệ chuẩn căn hộ 802** (cấm dùng nhầm trong thoại & phụ đề):
  - `Bà Tròn <-> Mẹ Vuông` = **mẹ chồng – nàng dâu** (**CẤM** gọi cuộc cãi vã giữa hai người là `"bà cháu"`).
  - `Bà Tròn <-> Cục Bột` = **bà nội – cháu trai** (`"bà cháu"` CHỈ dùng khi nói về Bà Tròn và Cục Bột).
  - `Bà Tròn <-> Bố Còi` = **mẹ – con trai**.
  - `Mẹ Vuông <-> Bố Còi` = **vợ – chồng**.
- **Luật động cơ & đạo cụ tách biệt**:
  - Mọi pha Mướp Cam phá đám bắt buộc có **mục tiêu rõ ràng** (đòi lại đệm cừu, đuổi phe Bà Tròn/Cậu Vàng, đổ tội để giữ suất súp thưởng) — cấm viết `"cãi nhau chơi"`.
  - Khi bàn ăn có nhiều món song song (ví dụ **bát cháo trắng** của Cục Bột vs **đĩa bò kho** sau bình trà của Bố Còi), thoại phải gọi đích danh món riêng — cấm dùng từ mơ hồ như `"chấm ké"`, và cảnh cắm nhầm phải mô tả rõ người cầm bút đang quay mặt cãi nhau chứ không nhìn thẳng xuống bát.
