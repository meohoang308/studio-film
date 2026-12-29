---
name: vqat-rural-tet-comedy
description: Canonical writer & character bible skill for Season 2 'Đại Chiến Về Quê Ăn Tết: Khi Mèo Phố Về Làng' (10 Episodes, Northern Rural Courtyard). Enforces city-vs-village status reversal, 10-character roster with 4-layer Hanoi @VOICE_* locks, strictly non-speaking boss Ngỗng Sư Tử, Northern Tết sparring ('ăn miếng trả miếng'), and 10 Chekhov 3-touch clues.
---

# Đại Chiến Về Quê Ăn Tết: Khi Mèo Phố Về Làng — Biên Kịch Hài Tết Bắc Bộ (`vqat-rural-tet-comedy`)

Use this series-dedicated skill alongside `.agents/skills/01a-series-twist-writer`, `01b-vn-seasonal-trend-and-family-comedy`, `01c-cinematic-scene-expander`, `01d-script-beat-dedup-and-spoiler-gate`, and `01e-multi-series-bible-and-world-engine` for ALL 10 episodes (`ep01..ep10`) of **Đại Chiến Về Quê Ăn Tết: Khi Mèo Phố Về Làng** (`series/dai-chien-ve-que-an-tet/`).

---

## 1. Động Cơ Đảo Ngược Vị Thế (`City Snob vs. Village Turf Status Reversal`)
Khác với Mùa 1 ở Chung Cư 802 nơi Mướp Cam làm vua còn Cậu Vàng là "chó quê bỡ ngỡ", Mùa 2 **lật ngược hoàn toàn cán cân quyền lực** khi cả nhà về ăn Tết nhà Ông Nội ở vùng quê đồng bằng Bắc Bộ (từ 27 Tết đến Mùng 3 Hóa Vàng):
1. **`MUOP_CAM` (Thái Tử Mèo Phố Mất Ngai — Cá Lên Cạn)**: Mặc thêm chiếc áo gile nhung đỏ Tết trùm ngoài yếm xanh cốm, cực kỳ sợ bùn đất, khói bếp củi ám lông, gà gáy 5 giờ sáng và đặc biệt khiếp vía **Ngỗng Sư Tử cao 52cm**. Sĩ diện phố vẫn ngút trời nên càng cố ra oai lại càng tự chui vào rọ.
2. **`CAU_VANG` (Idol Thôn Quê — Thật Thà Nắm Luật Rừng)**: Trở về sân gạch đỏ quen thuộc với áo len đỏ cộc và túi bùa cổ, Cậu Vàng được cả làng lẫn Ngỗng Sư Tử nể trọng. Cậu không bao giờ châm chọc ác ý — chỉ giải thích luật quê cực kỳ chân thật khiến Mướp Cam vừa quê vừa tắc họng.
3. **`XAM_DAI_CA` (Thám Tử Viên Gạch — Đài Quan Sát Trên Chum Tương 65cm)**: Chuyển từ nóc kệ TV lên đỉnh chum tương Bần `65cm` hoặc bậc hiên gỗ, mắt lim dim kính râm đẩy trán, chuyên soi manh mối (vết mật mía, sáp niêm phong, hạt ớt trên chén trà) và thả đúng 1 câu giọng trầm chấm điểm lạnh tanh.
4. **`NGONG_SU_TU` (Bá Chủ Sân Gạch `52cm` — TUYỆT ĐỐI KHÔNG THOẠI)**: Con ngỗng sư tử đầu u cam đất sét cao gấp gần đôi Mướp Cam, cổ đeo chuông đồng nhỏ trên ruy-băng đỏ. **KHÔNG BAO GIỜ CÓ THOẠI (`mouth_state: "closed_silent"` 100% mọi cú máy)** — thống trị sân bằng động tác vươn cổ ngang mặt bàn trà `52cm`, dang cánh chặn ngõ tre, húc ngực chết lặng và âm thanh `Kẹc! / Leng keng!`.
5. **`ONG_NOI` (Ông Đồ Về Hưu Khâm Phục Tĩnh Tại) vs. `GA_NHON` (Kẻ Sống Ảo Giả Danh "Nhà Đầu Tư Đào Bonsai 4.0")**: Gã Nhọn mò về tận làng nhằm ép mua rẻ cây đào cổ thế phượng hoàng của Ông Nội và rình tráo phong bao lì xì chứa 1 chỉ vàng. Ông Nội không hề quát mắng — chỉ dùng trà mơ, bút lông chữ "Tâm" và trí khôn trầm tĩnh làm Gã Nhọn tự lộ mặt.
6. **`ME_VUONG` (Quy Chuẩn 4.0 — Thước Vuông 90° Gói Bánh Chưng) vs. `BA_TRON` (Tay Gói Trần Gia Truyền) & `BO_COI` (Ông Bố Que Diêm Ham Thể Hiện Canh Nồi Bánh)**: Mâu thuẫn hài hước giữa công nghệ phố và nếp Tết quê nhưng ấm áp tình thân; cuối mùa giải hóa giải bằng chiếc bánh chưng gấc buộc lạt đỏ.

---

## 2. Dàn Nhân Vật 10 Người/Thú & Khóa 4 Lớp Giọng Hà Nội (`character_roster.json`)
Giới hạn cứng **tối đa 5 nhân vật/cú máy (`<= 5 chars/shot`)** để đảm bảo trần 6 chip Google Flow. Toàn bộ 8 nhân vật từ Chung Cư 802 giữ nguyên phôi giọng Hà Nội bất biến; bổ sung 2 nhân vật quê mới (`ONG_NOI`, `NGONG_SU_TU`):

| Mã | Handle | Cao | Dummy Hex | Voice Ingredient | Giọng & Sắc Thái Bất Biến (`immutable_vocal_anchor`) | Vai Trò Hài Tết |
|---|---|---:|---|---|---|---|
| `MUOP_CAM` | `@MuopCam` | 30cm | `#FF6D00` | `VOICE_MUOP_CAM` (`Puck`) | `playful young Northern Vietnamese male cartoon voice, bright medium-high pitch, crisp energetic articulation` | Mèo phố mặc gile nhung đỏ + yếm xanh cốm, sợ bùn/khói/ngỗng |
| `CAU_VANG` | `@CauVang` | 38cm | `#FFD600` | `VOICE_CAU_VANG` (`Fenrir`) | `honest young Northern rural Vietnamese male voice, warm medium resonant pitch, clear steady articulation` | Idol thôn quê mặc áo len đỏ cộc & túi bùa, thật thà nắm luật làng |
| `XAM_DAI_CA` | `@XamDaiCa` | 28cm | `#00E5FF` | `VOICE_XAM_DAI_CA` (`Charon`) | `calm mature Northern Vietnamese baritone voice, steady low-medium resonant pitch, dry unhurried articulation` | Thám tử viên gạch trên chum tương `65cm`, phán 1 câu chí mạng |
| `BA_TRON` | `@BaTron` | 152cm | `#CE93D8` | `VOICE_BA_TRON` (`Kore`) | `warm loving 70-year-old Northern Vietnamese grandmother voice, gentle mellow female pitch, clear affectionate articulation` | Bà nội ấm áp áo tím hoa cà, cao thủ gói bánh chưng gấc tay trần |
| `ME_VUONG` | `@MeVuong` | 160cm | `#FF007F` | `VOICE_ME_VUONG` (`Zephyr`) | `crisp modern young Hanoi mother Vietnamese voice, clear bright female pitch, brisk decisive articulation` | Mẹ 4.0 búi tóc củ tỏi, mang thước vuông 90° đo từng lá dong |
| `BO_COI` | `@BoCoi` | 178cm | `#4FC3F7` | `VOICE_BO_COI` (`Orus`) | `gentle young Hanoi father Vietnamese voice, light medium pitch, polite conversational articulation` | Bố que diêm thẳng lưng thích ra oai canh bếp củi & giấu chuối nhựa |
| `CUC_BOT` | `@CucBot` | 72cm | `#FFEE58` | `VOICE_CUC_BOT` (`Leda`) | `adorable tiny cartoon chibi toddler Vietnamese voice, ultra-sweet soft bell-like high pitch, cheerful baby-talk articulation` | Em bé tóc dấu hỏi mặc gile Tết vàng, chuyên "vô tình" bóc phốt |
| `GA_NHON` | `@GaNhon` | 172cm | `#AB47BC` | `VOICE_GA_NHON` (`Algenib`) | `flashy middle-aged Northern Vietnamese male voice, sharp bright medium-high pitch, slick theatrical articulation` | Gã tóc sầu riêng giả danh "nhà đầu tư đào bonsai" rình 1 chỉ vàng |
| `ONG_NOI` | `@OngNoi` | 164cm | `#8D6E63` | `VOICE_ONG_NOI` (`Schedar`) | `calm wise 72-year-old Northern rural Vietnamese grandfather voice, steady warm baritone pitch, unhurried dry-humored articulation` | Ông đồ hưu áo the nâu, râu dê trắng, kính tròn, thâm trầm dí dỏm |
| `NGONG_SU_TU` | `@NgongSuTu` | 52cm | `#ECEFF1` | `SFX_HONK_ONLY` (`NON_SPEAKING`) | **CẤM THOẠI 100%** — chỉ dùng `mouth_state: "closed_silent"`, SFX `sfx_goose_honk.wav` & `sfx_brass_bell_clink.wav` | Bá chủ sân gạch `52cm`, u trán cam, chuông đồng, vệ sĩ của Ông Nội |

---

## 3. Luật Thoại Hà Nội Thuần Chủng, Xưng Hô & Chống Lộ Twist (`Gate 1` + `Gate 1B`)
1. **Nhịp Thoại Ngắn Sắc (`<= 16` âm tiết, trần cứng `20`)**: Viết khẩu ngữ miền Bắc Tết tự nhiên (*"Ối giời ơi"*, *"Ơ kìa"*, *"Gớm chưa"*, *"Khéo lại"*, *"Thôi xong"*, *"Nhìn kỹ đi"*).
2. **Cấm Tuyệt Đối**:
   - Từ địa phương miền Nam (`má ơi`, `tía ơi`, `ủa`, `nghen`, `hông`, `dữ vậy`, `dữ thần`, `bả`, `ổng`, `tui`, `tụi bây`, `chời ơi`, `bộ tưởng`, `mập địch`, `coi kìa`, `cho mà coi`).
   - Dịch ngữ phương Tây (`ôi chúa ơi`, `anh đang đùa tôi đấy à`, `chết tiệt thật`, `bình tĩnh nào anh bạn`, `không thể tin nổi`, `chúng ta cần nói chuyện`).
   - **Cấm cụm `"bà cháu"`** ở mọi cảnh (để không vi phạm luật xưng hô mẹ chồng – nàng dâu).
   - **Cấm viết IN HOA `>= 4` chữ** trong một câu thoại (tránh vỡ phôi giọng Omni 1.2).
   - **Cấm từ gây vỡ giọng** trong prompt (`screaming`, `shrieking`, `raspy`, `hoarse`, `gravelly`, `high-pitched`, `squeaky`, `khàn`).
3. **Bảng Xưng Hô Nhà Ông Nội**:
   - `Ông Nội <-> Bà Tròn`: vợ chồng ông bà nội (`ông nó / bà nó / mình`).
   - `Bà Tròn <-> Mẹ Vuông`: **mẹ chồng – nàng dâu** (`mẹ / con`).
   - `Ông Nội / Bà Tròn <-> Bố Còi`: **bố mẹ – con trai** (`bố / mẹ / con`).
   - `Ông Nội / Bà Tròn <-> Cục Bột`: **ông bà nội – cháu đích tôn** (`ông / bà / cháu`).
   - `Thú cưng`: Cậu Vàng gọi Mướp Cam là *"anh Mướp"*, gọi Xám Đại Ca là *"đại ca"*; Mướp Cam gọi Cậu Vàng là *"Vàng"* hoặc *"chú em"*; Xám Đại Ca xưng *"tôi / chú mày"*.
4. **Chống Lộ Twist Nội Bộ Cảnh (`Gate 1B / 01d`)**: Hai câu thoại cách nhau `1..5` shot trong cùng một `scene_id` tuyệt đối không trùng `>= 5` thực từ với tỷ lệ `>= 0.35`. Nửa đầu cảnh gieo chi tiết vật lý & đánh lạc hướng; chỉ shot payoff mới lật bài.
5. **Quy Tắc Câm Điện Ảnh & Tách Part 1/2 (`01c` + `06b`)**:
   - Mỗi tập đúng **24 shot** (`sc01: sh01–06`, `sc02: sh07–12`, `sc03: sh13–18`, `sc04: sh19–24`).
   - Tối thiểu **8 shot câm (`33.3%`)** mỗi tập; bắt buộc `sh22` có `pre_impact_silence_sec: 1.1` (im lặng tiền cao trào); `sh13..sh18` mang `narrative_phase: "false_bottom_twist"`; `sh23` (`impact_shake_at_sec: 0.8`) và `sh24` (`0.5s` hard-cut cliffhanger) mang `narrative_phase: "true_payoff_cliffhanger"`.
   - `sh12` đóng vai trò **Midpoint Mini-Cliffhanger** để tự động tách Part 1 / Part 2 Reels (`<= 75s`) sạch đẹp.

---

## 4. Lộ Trình 10 Tập & 10 Manh Mối Chekhov Xuyên Mùa (`27 Tết -> Mùng 3`)
1. **`ep01_thai_tu_meo_pho_dung_ngong_su_tu`** *(Rocks the Boat — 27 Tết)*: Mướp Cam chê sân gạch đỏ, đụng Ngỗng Sư Tử `52cm`; chuông đồng rớt lăn vào gầm chum tương `65cm` (`CLUE_01_BRASS_BELL`).
2. **`ep02_tham_hoa_goi_banh_chung_vuong_40`** *(Surefire Scheme — 28 Tết)*: Thước vuông 90° của Mẹ Vuông đấu tay trần Bà Tròn; Mướp Cam nhét trộm thịt ba chỉ tạo bánh hình quả bóng bầu dục (`CLUE_02_RULER_PORK_CAKE`).
3. **`ep03_dem_canh_noi_banh_bong_ma_bep_cui`** *(Trapped in a Space — Đêm 28 Tết)*: Bố Còi ngủ gật cháy xém tay áo; bộ ba thú soi thấy bóng kính râm rình chum mật mía để lại dấu giày tím — Gã Nhọn (`CLUE_03_MOLASSES_SHOEPRINT`).
4. **`ep04_cay_dao_the_phuong_hoang_gay_canh`** *(Big Lie — 29 Tết)*: Gã Nhọn ép giá cây đào cổ; Mướp Cam đuổi ong vò vẽ làm gãy cành phượng hoàng rồi dán tạm bằng cơm nguội nếp (`CLUE_04_COLD_RICE_SPLINT`).
5. **`ep05_mam_ngu_qua_va_chuoi_nhua_5_nghin`** *(Rock and a Hard Place — Chiều 30 Tết)*: Cục Bột bẻ nải chuối thắp hương; Bố Còi nhét quả chuối nhựa đồ chơi 5 nghìn lên bàn thờ đúng lúc các cụ họ hàng tới (`CLUE_05_PLASTIC_BANANA_TAG`).
6. **`ep06_vu_an_50_phong_bao_li_xi_chi_vang`** *(Misunderstanding / Swap Chaos — Giao Thừa)*: Ông Nội niêm sáp 1 chỉ vàng vào phong bao chữ Phúc nổi; Mướp Cam húc khay sơn mài làm trộn tung 50 phong bao đỏ giống hệt nhau trên sập gụ (`CLUE_06_WAX_SEAL_PHUC_ENVELOPE`).
7. **`ep07_chien_dich_soi_li_xi_sang_mung_1`** *(Time Bomb — Sáng Mùng 1)*: Gã Nhọn lôi "em họ rởm" sang rút lì xì săn chỉ vàng; thú cưng + Ngỗng Sư Tử mở chiến dịch soi đèn pin gầm sập gụ (`CLUE_07_UV_TORCH_WATERMARK`).
8. **`ep08_khach_quy_chuc_tet_chen_tra_ngam_ot`** *(Big Secret / Counter-Trap — Trưa Mùng 1)*: Gã Nhọn nhỏ nước ớt vào chén trà mơ của Ông Nội để ép ký giấy mua đào; Cậu Vàng & Xám Đại Ca xoay khay sơn mài trả ngược chén cay cho chính hắn (`CLUE_08_CHILI_BRINE_CUP`).
9. **`ep09_cuoc_dua_xe_rua_ngo_tre_doat_bao_do`** *(Heist / Chase — Mùng 2)*: Gió bấc thổi phong bao niêm sáp rơi trúng xe đẩy làng của Gã Nhọn; cuộc rượt đuổi xe rùa dọc ngõ tre bị chặn đứng bởi đội hình Ngỗng Sư Tử (`CLUE_09_BAMBOO_CART_BELL`).
10. **`ep10_co_tet_doan_vien_bi_mat_banh_chung_gac`** *(Season Finale Double-Reversal — Mùng 3 Hóa Vàng)*: Gã Nhọn xé phong bao cướp được chỉ thấy tờ chữ "Tâm" Ông Nội viết tay, còn 1 chỉ vàng nằm an toàn trong chiếc bánh chưng gấc buộc lạt đỏ tặng Mẹ Vuông & Bà Tròn (`CLUE_10_GAC_BANH_CHUNG_TAM`); stinger `0.5s`: Ngỗng Sư Tử nhảy tót vào cốp xe đòi lên Chung Cư 802 ở cùng!
