---
name: nnpha-street-food-rivalry-comedy
description: Canonical writer & character bible skill for 'Ngõ Nhỏ Đất Sét: Đại Chiến Phố Hàng Ăn' (10 Episodes, Hanoi 3.2m Brick Alley 36). Enforces traditional 12-hour Phở vs Gen-Z 4.0 Snack Cart rivalry comedy, witty Hanoi Northern 'ăn miếng trả miếng' dialogue (<=16 syllables), tactile clay street-food gags, 10 Chekhov clues, and 4-layer Google Flow @VOICE_* locks.
---

# Ngõ Nhỏ Đất Sét: Đại Chiến Phố Hàng Ăn — Biên Kịch & Hồ Sơ Nhân Vật (`nnpha`)

Use this series-dedicated skill alongside `.agents/skills/01a-series-twist-writer` and `.agents/skills/01e-multi-series-bible-and-world-engine` for ALL episodes (`ep01`..`ep10`) of **Ngõ Nhỏ Đất Sét: Đại Chiến Phố Hàng Ăn** (`series/ngo-nho-pho-hang-an/`).

---

## 1. Động Cơ Xung Đột Cốt Lõi (Franchise Engine — Ngõ 36 Phố Hàng Ăn)
Toàn bộ 10 tập xoay quanh cuộc đối đầu truyền kiếp nhưng đầy tình làng nghĩa xóm trong **con ngõ gạch cổ Hà Nội rộng đúng `3.2m`** (không ai có thể bước đi khỏi nhau mà không chạm khuỷu tay):
1. **Phở Gia Truyền 12 Tiếng (`BA_COM`) vs. Xe Ăn Vặt & Trà Chanh 4.0 (`TIT_BEO`)**:
   - *Bà Cốm* tôn thờ nước dùng xương ống ninh 12 tiếng, hành chẻ tay, túi vải gấm đỏ 7 vị thảo quả — mắng xối xả bất kỳ thứ gì có "bột nêm công nghiệp" hay "đèn LED nhấp nháy", nhưng hễ thấy sinh viên đói bụng lại lén múc thêm gầu giòn không tính tiền.
   - *Tít Béo* sống bằng trend TikTok, nhạc giã chanh bass giật, topping dị biệt (*phở phô mai kéo sợi*, *trà chanh giã tay 100 nhịp*) — sĩ diện không chịu nhận thua nhưng nửa đêm vẫn thèm húp trộm nước dùng xương nhà Bà Cốm.
2. **Điệp Viên Hai Mang & Trọng Tài Ngõ (`NA_CHANH` — `ONG_PHAP_SU` — `BA_LOA_PHUONG`)**:
   - *Na Chanh* (cháu gái Bà Cốm): sáng thái hành phụ cô ruột, tối lén quay clip TikTok cho Tít Béo — liên tục đỡ đòn ngoại giao giữa hai đầu chiến tuyến bằng những câu châm chọc sắc như dao thái bò.
   - *Ông Pháp Sư*: nhà phê bình ẩm thực khu phố về hưu, cầm sổ điểm bìa đen và bút máy chấm từng cọng hành, độ trong nước dùng theo thang 10.00 lạnh tanh.
   - *Bà Loa Phường*: tổ trưởng dân phố kiêm chủ tiệm tạp hóa đầu ngõ, tay trái thước dây thép vàng, tay phải loa phường mini đỏ, bảo vệ vạch sơn vàng lấn chiếm vỉa hè tới từng milimet để giữ cờ *"Ngõ Ẩm Thực Văn Minh Tổ 36"*.
3. **Phản Diện Chuỗi Phở Công Nghiệp (`GA_BONG_MO`)**:
   - Chủ chuỗi *"Phở Công Nghiệp Bóng Mỡ"* ngoài mặt phố lớn, tóc chải sáp bóng rãnh, chuyên dùng hương liệu bò hóa học và thuê reviewer ảo nhằm bôi nhọ Phở Bà Cốm, ăn cắp túi thảo quả gia truyền và thâu tóm mặt bằng Ngõ 36.
4. **Cặp Thú Cưng Ngõ Nhỏ Biết Nói (`MEO_MUC` & `CUN_BO`)**:
   - *Mèo Mực* (`29cm`, mèo đen tuxedo đi tất trắng, đội mũ giấy đầu bếp nghiêng, tạp dề dính bột mì): bộ ria radar ngửi ra mì chính cách 3 mét, thả câu cà khịa giọng Hà Nội khô lạnh.
   - *Cún Bơ* (`32cm`, Corgi chân ngắn 3cm đội mũ bảo hiểm vàng gắn chong chóng tre, đeo túi giao hàng trước ngực): tự phong "Cảnh sát giao thông & An toàn thực phẩm Ngõ 36", chạy nhanh hơn chân mình nên hay vấp ngã nhưng lại vô tình vạch mặt mọi âm mưu!

---

## 2. Dàn 8 Nhân Vật & Khóa Phôi Giọng 4 Tầng (`@VOICE_*` Hà Nội Chuẩn)
Tuyệt đối khóa cứng 8 `default_dummy_hex`, chiều cao chuẩn, và `immutable_vocal_anchor` (CẤM tuyệt đối từ làm vỡ giọng: `screaming, shrieking, raspy, hoarse, gravelly, high-pitched, squeaky, childlike, khàn`):

| Mã | Handle | Cao | Hex | Voice Lock (`Flow` / `Gemini`) | Bản Sắc Hài & Nhịp Thoại |
|---|---|---:|---|---|---|
| `BA_COM` | `@BaCom` | 154cm | `#D84315` | `VOICE_BA_COM` (`Aoede`) | Nhanh gọn, đanh đá kiểu bà chủ phở phố cổ, ẩn sâu là lòng thương người. |
| `TIT_BEO` | `@TitBeo` | 170cm | `#29B6F6` | `VOICE_TIT_BEO` (`Puck`) | Năng động, hay chêm thuật ngữ công nghệ/trend ngắn gọn, hay tự vả miệng. |
| `NA_CHANH` | `@NaChanh` | 158cm | `#EC407A` | `VOICE_NA_CHANH` (`Zephyr`) | Sắc sảo, tung câu chốt tỉnh bơ dập cả cô ruột lẫn Tít Béo. |
| `ONG_PHAP_SU` | `@OngPhapSu` | 166cm | `#8D6E63` | `VOICE_ONG_PHAP_SU` (`Charon`) | Trầm tĩnh, chấm điểm ẩm thực như tuyên án tòa án tối cao. |
| `BA_LOA_PHUONG` | `@BaLoaPhuong` | 156cm | `#7E57C2` | `VOICE_BA_LOA_PHUONG` (`Kore`) | Đanh thép kiểu loa phát thanh tổ dân phố, đo đạc từng centimet. |
| `GA_BONG_MO` | `@GaBongMo` | 175cm | `#26A69A` | `VOICE_GA_BONG_MO` (`Fenrir`) | Mượt mà, tự mãn kiểu chủ chuỗi công nghiệp, cuống quýt khi lộ tẩy. |
| `MEO_MUC` | `@MeoMuc` | 29cm | `#37474F` | `VOICE_MEO_MUC` (`Orus`) | Khô lạnh, trầm ấm, phán xét ẩm thực phũ phàng bằng bộ ria radar. |
| `CUN_BO` | `@CunBo` | 32cm | `#FFB300` | `VOICE_CUN_BO` (`Sadachbia`) | Nhiệt tình, thật thà, báo cáo như đội trưởng tuần tra ngõ nhỏ. |

---

## 3. Luật Viết Thoại Hà Nội Phố Cổ & Ẩm Thực Đất Sét Tactile
1. **Đấu khẩu `Ăn Miếng Trả Miếng` ngắn gọn (`<= 16` âm tiết, trần cứng `20` âm tiết)**:
   - Mỗi câu thoại tối đa `1` vế công kích hoặc phản đòn gọn gàng; không giải thích trò cười, không lặp nội dung trong cùng 1 `scene_id` (**Gate 1B Anti-Spoiler**: cấm 2 câu thoại cách nhau 1–5 cú máy dùng trùng `>= 5` thực từ với tỷ lệ `>= 0.35`).
   - Tuyệt đối giữ **100% khẩu ngữ Hà Nội thuần**: dùng `Ơ kìa`, `Ối giời ơi`, `Thôi xin ông`, `Đừng có mà`, `Nào nhìn kỹ xem`. **CẤM TUYỆT ĐỐI** từ miền Nam (`má ơi, tía ơi, ủa, nghen, hông, dữ vậy, dữ thần, bả, ổng, tui, tụi bây, chời ơi, bộ tưởng, mập địch, coi kìa, cho mà coi`), **CẤM** cụm `"bà cháu"` (quan hệ Bà Cốm – Na Chanh luôn xưng **`cô – cháu`** hoặc **`bác – cháu`**), **CẤM** `>= 4` từ viết IN HOA trong một câu, và **CẤM** văn dịch sitcom phương Tây.
2. **Chất Liệu Ẩm Thực Đất Sét Thủ Công (Tactile Clay Food Gags)**:
   - Mọi màn hài hình thể phải bám sát vật lý đất sét nặn tay: sợi bánh phở đất sét mềm kéo dẻo, lát thịt gầu có vân mỡ nặn lớp, làn khói bông-đất sét lơ lửng trên nồi phở `75cm`, tương ớt đặc sệt đổ chậm kiểu stop-motion 12fps, sợi phô mai kéo dài đàn hồi như dây cao su đất sét, đá viên thạch trong mờ nặn góc cạnh, bụi quế/ớt bột mịn phủ trắng mũi Mèo Mực.
3. **Cấu Trúc 10 Tập Không Trùng Lặp (`sw-sitcom-comedy` Rotation) & 10 Manh Mối Chekhov**:
   - **Tập 01 (`Rocks the Boat`)**: Vạch sơn vàng & cuộc chiến ghế nhựa — `CLUE_01_YELLOW_CURB_CHILI`.
   - **Tập 02 (`Surefire Scheme`)**: Phở gia truyền đấu trà chanh giã tay — `CLUE_02_KUMQUAT_ONION_BASKET`.
   - **Tập 03 (`Big Lie`)**: Food reviewer ảo & sợi dây cước đen — `CLUE_03_BLACK_FISHING_SPOOL`.
   - **Tập 04 (`Secret Experiment`)**: Thảm họa phở phô mai kéo sợi nửa đêm — `CLUE_04_STRETCHY_CLAY_CHEESE`.
   - **Tập 05 (`Trapped in a Space / Blackout`)**: Mất điện cả ngõ & nồi nước bồ kết — `CLUE_05_SOAPBERRY_POT_LID`.
   - **Tập 06 (`Misunderstanding / Swap Chaos`)**: Hội thi ẩm thực tổ 36 & hũ muối ớt — `CLUE_06_POMADE_GREASE_JAR`.
   - **Tập 07 (`Time Bomb`)**: Vụ án mất túi thảo quả gia truyền — `CLUE_07_RED_CARDAMOM_POUCH`.
   - **Tập 08 (`Rock and a Hard Place / Infiltration`)**: Đột nhập kho hương liệu đầu phố — `CLUE_08_MSG_CHEMICAL_JUG`.
   - **Tập 09 (`Live Broadcast Reversal`)**: Bẫy livestream & loa phường phản công — `CLUE_09_BLUETOOTH_MEGAPHONE_REC`.
   - **Tập 10 (`Season Finale Double-Reversal`)**: Đại tiệc combo ngõ nhỏ & biển bán nhà — `CLUE_10_LANDLORD_FOR_SALE_SIGN`.
4. **Nhịp Điện Ảnh 24 Cú Máy Chuẩn Dual-Cut (`01c` + `06b`)**:
   - Tối thiểu `8/24` (`>= 33%`) cú máy câm điện ảnh (nhấn mạnh biểu cảm ria mèo, cánh chong chóng tre quay tít, giọt tương ớt trượt miệng bát).
   - Mốc `sh12` chốt Mini-Cliffhanger giữa tập để tách sạch **Part 1 / Part 2 Reels (`<= 75s`)**.
   - Cú `sh22` bắt buộc có **`pre_impact_silence_sec = 1.1`**, `sh23` có **`impact_shake_at_sec = 0.8`** + `phase = "true_payoff_cliffhanger"`, và `sh24` cắt cứng `0.5s` trước độ phân giải để kéo người xem sang tập kế tiếp!
