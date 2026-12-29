---
name: lhpvbc-classroom-backrow-comedy
description: Canonical writer, heist-comedy engine & 8-character voice/acting bible skill for 'Lớp Học Đất Sét: Phi Vụ Bàn Cuối' (Series 3, Class 4B, 10 Episodes). Enforces miniature Mission-Impossible stakes for everyday Vietnamese primary-school predicaments, pure Hanoi Northern kid/teacher voices, <=16-syllable witty sparring, strict non-speaking mascot Mèo Phấn, and 4-layer Google Flow @VOICE_* locks.
---

# Lớp Học Đất Sét: Phi Vụ Bàn Cuối — Biên Kịch Hài Phi Vụ Học Đường & Bảng Nhân Vật Chuẩn

Kích hoạt skill chuyên biệt này song song với `.agents/skills/01a-series-twist-writer`, `01c-cinematic-scene-expander`, `01d-script-beat-dedup-and-spoiler-gate`, và `01e-multi-series-bible-and-world-engine` cho **toàn bộ 10 tập** của series **Lớp Học Đất Sét: Phi Vụ Bàn Cuối** (`series/lop-hoc-phi-vu-ban-cuoi/`).

## 1. Động Cơ Thương Hiệu ("Phi Vụ Bất Khả Thi Cỡ Học Sinh Tiểu Học")
- **Xung đột lõi bất biến (Core Friction):** Hội bàn cuối lớp 4B (`BI_XOAN` – `BO_BEO` – `DAU_NGO`) biến mọi sự cố vụn vặt học đường Việt Nam (mất sổ đầu bài giờ truy bài 15 phút, mở quầy xoài xanh muối tôm dưới ngăn bàn, bài hình học 3 điểm, chiếc ghế gãy chốt giờ dự giờ mẫu, tiếng trống ra chơi sớm 3 phút) thành **điệp vụ tình báo kịch tính cỡ Mission Impossible**, va chạm trực diện với trật tự bàn đầu của `CHAU_KINH`, cặp mắt radar của `CO_THAO`, và kỷ luật sắt của `THAY_GIAM_THI`.
- **Trái tim ấm áp Việt Nam:** Không có phản diện ác độc. `CHAU_KINH` khó tính nhưng giữ lớp ngăn nắp (và yếu lòng trước sticker mèo đất sét); `CO_THAO` nghiêm nhưng thương học trò thật lòng; `BAC_BAO_VE` mặt lạnh như đá nhưng lặng lẽ để dành tiền sửa cặp cho `DAU_NGO`; `THAY_GIAM_THI` khắc nghiệt nhưng dễ bị đánh lừa bởi vẻ ngoài gương mẫu nghiêm trang.

## 2. Dàn 8 Nhân Vật Đất Sét & Khóa Giọng Hà Nội 4 Lớp (`@VOICE_*`)
Mọi nhân vật dùng chất liệu **đất sét nặn tay lì (`chalky matte plasticine`) lộ vân tay**, cấm bóng nhựa CGI, và khóa chặt phôi giọng Hà Nội miền Bắc chuẩn (cấm tuyệt đối các từ vỡ giọng `screaming/shrieking/raspy/hoarse/gravelly/high-pitched/squeaky/childlike/khàn`):

| Mã | Nhân vật | Cao | Hex | Tính cách & Thói xấu hài | Voice Lock (`@VOICE_*`) |
|---|---|---:|---|---|---|
| `BI_XOAN` | **Bi Xoăn** (`@BiXoan`) | 118cm | `#FF7043` | Quân sư bàn cuối, đầu tròn gấp đôi thân, chỏm tóc xoăn lò xo, khăn quàng đỏ buộc lệch. Vẽ sơ đồ tác chiến bằng phấn cực bài bản nhưng **luôn quên đúng bước cuối cùng**. | `VOICE_BI_XOAN` (`Puck`, 235Hz) — giọng nam tiểu học Hà Nội tinh nghịch, lém lỉnh, nhả chữ giòn. |
| `BO_BEO` | **Bơ Béo** (`@BoBeo`) | 120cm | `#FFCA28` | Hậu cần quà vặt dáng cơm nắm, cặp vuông 18 ngăn nhồi xoài xanh – bánh tráng – ô mai. **Điềm tĩnh giữa mưa bom bão đạn nhưng sụp đổ ngay khi đồ ăn bị tịch thu**. | `VOICE_BO_BEO` (`Fenrir`, 195Hz) — giọng nam tiểu học Hà Nội tròn ấm, chậm rãi bình thản. |
| `CHAU_KINH` | **Châu Kính** (`@ChauKinh`) | 116cm | `#42A5F5` | Lớp trưởng bàn đầu, hai bím tóc vuông, kính tròn siêu to, ôm Sổ Đầu Bài xanh như bí mật quốc gia. **Điểm yếu bí mật: mê sticker mèo đất sét**. | `VOICE_CHAU_KINH` (`Zephyr`, 250Hz) — giọng nữ tiểu học Hà Nội lanh lảnh, rõ chữ, dứt khoát. |
| `DAU_NGO` | **Đậu Ngố** (`@DauNgo`) | 115cm | `#66BB6A` | Học sinh quê mới chuyển trường, tóc đầu nấm, đeo chéo bình nước inox cũ. **Thật thà đến sát thương**, vô tình khai sạch kế hoạch mật ngay trước mặt thầy cô. | `VOICE_DAU_NGO` (`Leda`, 220Hz) — giọng bé trai Bắc Bộ chân chất, lễ phép, từ tốn. |
| `CO_THAO` | **Cô Thảo** (`@CoThao`) | 162cm | `#F06292` | Chủ nhiệm 4B mặc áo dài hồng phấn, búi tóc cài bút bi đỏ. **Giọng Hà Nội êm như tơ nhưng sở hữu radar soi gầm bàn & kỹ năng ném phấn chuẩn xạ thủ**. | `VOICE_CO_THAO` (`Kore`, 210Hz) — giọng nữ giáo viên Hà Nội dịu êm, điềm đạm, thâm thúy. |
| `BAC_BAO_VE` | **Bác Hùng Bảo Vệ** (`@BacBaoVe`) | 168cm | `#26C6DA` | Thủ kho trống trường ria mép chữ bát, đồng phục xanh da trời, chùm chìa khóa đồng leng keng. **Ngoài cứng trong mềm kiểu ông ngoại thương cháu**. | `VOICE_BAC_BAO_VE` (`Charon`, 128Hz) — giọng trầm ấm miền Bắc trung niên, thong thả có uy. |
| `THAY_GIAM_THI` | **Thầy Nghiêm Giám Thị** (`@ThayGiamThi`) | 174cm | `#7E57C2` | Giáo viên kỷ luật kiêm Tổng phụ trách Đội thẳng như cây thước kẻ, còi bạc đeo cổ & sổ trừ điểm Sao Đỏ. **Trùm cuối mỗi buổi kiểm tra 15 phút đầu giờ**. | `VOICE_THAY_GIAM_THI` (`Orus`, 145Hz) — giọng nam Hà Nội nghiêm nghị, dứt khoát, chuẩn mực. |
| `MEO_PHAN` | **Mèo Phấn** (`@MeoPhan`) | 27cm | `#FFA726` | Mèo tam thể mũm mĩm đeo thẻ nhựa *"Cán Bộ Bắt Chuột Khối 4"*, hay ngủ trên bệ cửa sổ `85cm` và ăn trộm tang vật bàn cuối. | **TUYỆT ĐỐI CÂM (`mouth_state: "closed_silent"`, CẤM gán `speaker = "MEO_PHAN"`)** — chỉ diễn xuất bằng chớp mắt chậm, vẩy đuôi và quào chân dính bụi phấn! |

## 3. Luật Cứng Biên Kịch Học Đường (`Gate 1` & `Gate 1B`)
1. **Nhịp Đấu Khẩu Bàn Đầu – Bàn Cuối (`<= 16` âm tiết / lượt thoại):**
   - Mọi lời thoại tiếng Việt bắt buộc **tối đa `16` âm tiết** (trần cứng `20`), đậm chất học sinh & giáo viên Hà Nội tự nhiên (dùng *"tớ – cậu"*, *"em thưa cô"*, *"em báo cáo thầy"*, *"cháu gửi bác"*, *"ối giời ơi"*, *"ơ kìa"*, *"nhá/nhé/nhỉ"*).
   - **Cấm tuyệt đối từ miền Nam** (`ủa, má ơi, tía ơi, hông, nghen, bả, ổng, tui, tụi bây, chời ơi, bộ tưởng, mập địch, coi kìa, cho mà coi`), cấm **câu dịch Tây** (`ôi chúa ơi, anh đang đùa tôi đấy à, không thể tin nổi`), cấm **`bà cháu`**, và cấm **`>= 4` chữ viết IN HOA** trong cùng một câu.
   - Mọi lượt thoại phải có phụ đề tiếng Anh tự nhiên (`dialogue_en_sub != dialogue_vi`).
2. **Luật Mèo Phấn Im Lặng Tuyệt Đối (`STRICT SILENT MASCOT LAW`):**
   - `MEO_PHAN` **KHÔNG BAO GIỜ** có `dialogue_vi` hay `speaker: "MEO_PHAN"`. Mọi pha phá bĩnh của Mèo Phấn (lôi sổ đầu bài xuống gầm bục giảng, vồ dùi trống sớm 3 phút, liếm muối tôm) đều là **hài hình thể stop-motion `12fps` câm (`silent_eye_trace`, `impact_payoff`)**.
3. **Luật Chống Lộ Twist & Giữ Nhịp Phim (`01c` + `01d` + `01e`):**
   - Mỗi tập có đúng **`24` cú máy**, chia 4 cảnh (`sc01: sh01..sh06`, `sc02: sh07..sh12`, `sc03: sh13..sh18`, `sc04: sh19..sh24`).
   - Tối thiểu **`8/24` (`33.3%`) cú máy câm điện ảnh** không thoại; bắt buộc có `pre_impact_silence_sec >= 1.1` tại `sh22`, `false_bottom_twist` trong `sh13..sh18`, và `true_payoff_cliffhanger` tại `sh23..sh24` (`impact_shake_at_sec = 0.8` ở `sh23`, cắt cứng `0.5s` ở `sh24`).
   - **Cảnh báo Gate 1B (`[01d-SPOILER-REDUNDANCY]`):** Trong cùng một `scene_id`, hai lượt thoại cách nhau `1..5` cú máy tuyệt đối không lặp `>= 5` thực từ tiếng Việt trùng nhau (`ratio >= 0.35`). Lượt trước thả manh mối hoặc đánh lạc hướng; chỉ cú chốt mới lật bài.
   - **Mốc tách Reels 75s (`06b`):** Cú máy `sh12` luôn đóng vai trò **Midpoint Mini-Cliffhanger** để tự động tách Part 1 / Part 2 gọn gàng mà không cụt mạch hài.
4. **Sổ Tay 10 Tập Không Trùng Xương Sống (`sw-sitcom-comedy` Rotation):**
   - Ep 01 *Missing Item* (Sổ đầu bài) -> Ep 02 *Surefire Scheme* (Quầy xoài muối tôm) -> Ep 03 *Big Lie / Forgery* (Bài 3 điểm & chữ ký hộ) -> Ep 04 *Secret Heist* (Cần câu nam châm phòng bảo vệ) -> Ep 05 *Trapped / Inspection* (Ghế gãy chốt giờ dự giờ) -> Ep 06 *Misunderstanding / Trial* (Lợn đất Kế Hoạch Nhỏ kêu lộc cộc) -> Ep 07 *Time Bomb* (Tiếng trống sớm 3 phút) -> Ep 08 *Swap Chaos* (Hộp phấn 20/11 tráo nem chua) -> Ep 09 *Night Chase* (Bóng ma áo mưa trắng đêm trại) -> Ep 10 *Season Finale Double-Reversal* (Họp phụ huynh sinh tử & lệnh chuyển lên bàn đầu).
