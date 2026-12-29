---
name: vqat-countryside-courtyard-spatial-lore
description: Canonical 4-Set 360° rural Northern Vietnamese Tết spatial & metric Furniture-Horizon Scale-Cage skill for 'Đại Chiến Về Quê Ăn Tết' (SET_COURTYARD_TET, SET_ANCESTRAL_HALL, SET_WOODFIRE_KITCHEN, SET_VILLAGE_GATE). Locks 35cm porch step, 65cm soy jars, 52cm bamboo tea table matching 52cm Ngỗng Sư Tử, 48cm carved mahogany sập gụ, 28cm low kitchen stool, and 50cm cast-iron bánh chưng pot.
---

# Đại Chiến Về Quê Ăn Tết — Luật Kiến Trúc 4 Bối Cảnh Quê 360° & Lồng Khóa Tỷ Lệ (`vqat-countryside-courtyard-spatial-lore`)

Áp dụng song song với `.agents/skills/02b-camera-rig-and-persistent-world-ledger`, `02c-clay-reference-surface-lock`, `02d-furniture-anchor-and-layout-lock`, và `01e-multi-series-bible-and-world-engine` cho toàn bộ 10 tập (`ep01..ep10`) của `series/dai-chien-ve-que-an-tet/`.

---

## 1. Bản Đồ 4 Bối Cảnh Quê Bắc Bộ Khóa Cứng (`4-Set Rural 360° Master Spec`)
**Cấm Rò Rỉ Sàn Chung Cư & Cấm Lẫn Chip Bối Cảnh**: Toàn bộ 4 bối cảnh đều thuộc nhà quê ba gian Bắc Bộ — **TUYỆT ĐỐI CẤM** rò rỉ sàn gỗ sồi mật ong (`honey-oak wooden planks`), sofa chung cư, tủ lạnh inox hay vách bông gió từ Chung Cư 802! Mỗi bối cảnh có tấm neo riêng (`REF_SET_*`) và không bao giờ đính kèm chéo chip phòng khác:

1. **`SET_COURTYARD_TET` (Sân Gạch Đỏ Nhà Ba Gian Ngày Tết — Trục Bắc-Nam)**:
   - **Sàn**: 100% gạch tàu đỏ đất nung Bắc Bộ (`matte red terracotta courtyard bricks` có mạch vữa nhạt & lốm đốm rêu nhẹ chân tường).
   - **Hậu cảnh**: Nhà gỗ ba gian mái ngói đỏ với câu đối giấy đỏ dán 2 cột hiên, bậc thềm xây gạch cao **`35cm`** (`bac_them_gach_35cm`), mái hiên cao **`215cm`** treo 2 đèn lồng đỏ.
   - **Trái sân**: Dãy **3 chum tương gốm sành men nâu cao `65cm`** (`chum_tuong_ban_65cm`) áp sát tường vôi vàng cổ — vừa là đài quan sát cố định của `XAM_DAI_CA` (`y = 0.65m`), vừa là khe gầm giấu chuông đồng (`Ep 01`).
   - **Giữa sân**: **Bộ bàn trà tre cao `52cm`** (`ban_tra_tre_52cm`) + 2 đôn tre thấp `30cm` — **mặt bàn cao đúng bằng đỉnh đầu `52cm` của `NGONG_SU_TU`**.
   - **Phải hiên**: **Cây đào cổ thế phượng hoàng** (`cay_dao_the_phuong_hoang`) trồng trong chậu gốm rồng `45cm`, tán hoa đào phai cao `175cm` (mục tiêu săn đuổi của Gã Nhọn ở `Ep 04`, `Ep 08`).
2. **`SET_ANCESTRAL_HALL` (Gian Giữa Nhà Ba Gian — Sập Gụ & Bàn Thờ Tết)**:
   - **Sàn**: Gạch tàu đỏ vuông bóng mờ `30cm x 30cm` (tuyệt đối không sàn gỗ).
   - **Trung tâm**: **Sập gụ tủ chè chạm khắc cao `48cm`** (`sap_gu_tu_che_48cm`, kích thước `2.20m x 1.60m x 0.48m`) phủ chiếu cói viền đỏ & khay trà sơn mài đỏ chứa 50 phong bao lì xì (`Ep 06–08`).
   - **Tường Bắc**: **Bàn thờ gia tiên gỗ mít sơn son thếp vàng cao `125cm`** (`ban_tho_gia_tien_125cm`) bày **mâm ngũ quả** (`Ep 05`), lư đồng, lọ đào phai.
   - **Góc Đông**: Bàn thư pháp gỗ gụ `76cm` của Ông Nội có nghiên mực, bút lông tre, thỏi sáp đỏ niêm phong và giấy dó rắc kim tuyến.
   - **Cửa Nam**: Hệ **cửa bức bàn gỗ lim 4 cánh** cho ánh sáng lạnh mùa đông `5600K` lùa vào giao thoa với đèn chùm vàng ấm `3000K`.
3. **`SET_WOODFIRE_KITCHEN` (Gian Bếp Củi Nồi Bánh Chưng Quê)**:
   - **Sàn**: Nền gạch nung thẫm màu tro bếp, tường gạch bám muội khói lì, chùm tỏi & ngô khô treo xà ngang `185cm`.
   - **Trung tâm bếp**: **Nồi bánh chưng gang/nhôm đúc dày cao `50cm`** (`noi_banh_chung_50cm`) kê trên kiềng gạch bếp củi `20cm` (tổng mép nồi **`70cm`**), than củi đỏ rực `2400K` tỏa làn khói trắng đất sét bông mềm.
   - **Tiền cảnh trái**: **Ghế đẩu gỗ bếp củi siêu thấp `28cm`** (`ghe_dau_bep_cui_28cm`) dùng để ngồi châm củi — mốc khóa tỷ lệ sàn cho bộ ba thú nhỏ.
   - **Tiền cảnh phải**: Chiếu cói trải **mẹt lá dong gói bánh chưng** (cao `42cm` khi xếp chồng lá & rổ gạo nếp đỗ xanh) — đấu trường giữa thước vuông 90° của Mẹ Vuông và tay trần của Bà Tròn (`Ep 02`).
   - **Góc cửa sổ hậu**: **Chum mật mía gốm `65cm`** cạnh khung cửa nan gỗ nhìn ra vườn tối — nơi ánh trăng `5800K` hắt bóng kính râm Gã Nhọn rình trộm đêm 28 Tết (`Ep 03`).
4. **`SET_VILLAGE_GATE` (Ngõ Tre Làng Cổ & Cổng Gạch Rêu Phong)**:
   - **Lối đi**: Ngõ gạch đỏ nghiêng lát xương cá rộng `2.4m`, hai bên là **mép gạch ranh giới cao `35cm`** (`cot_moc_ngo_tre_35cm`) ngăn cách ngõ sạch với rãnh bùn ruộng rau (nỗi kinh hoàng của Mướp Cam!).
   - **Hậu cảnh**: **Cổng làng gạch rêu phong mái ngói cong cao `230cm`** (`cong_lang_gach_reu_230cm`) vòm rộng `2.2m` có đôi trụ chữ Hán phai màu.
   - **Hai bên ngõ**: Lũy tre xanh uốn vòm cao `180cm` tạo đường hầm chiều sâu lý tưởng cho màn rượt đuổi **xe rùa thùng sắt cao `68cm`** (`xe_rua_lang_68cm`, `Ep 09`) và pha cốp xe ô tô về phố (`Ep 10`).

---

## 2. Lồng Khóa Tỷ Lệ 3 Tầng Theo Mốc Nội Thất Quê (`3-Tier Metric Furniture-Horizon Cage`)
Mọi cú máy `9:16` bắt buộc giữ bất đẳng thức chiều cao tuyệt đối giữa nhân vật đất sét và mốc nội thất thực trong cùng mặt phẳng chiều sâu:

| Tầng Tỷ Lệ | Nhân Vật & Chiều Cao Chuẩn | Mốc Nội Thất Khóa Tỷ Lệ Bắt Buộc | Quy Tắc Chống Phình / Teo Nhân Vật |
|---|---|---|---|
| **Tầng 1A — Thú Nhỏ (`28–38cm`)** | `XAM_DAI_CA` (`28cm`), `MUOP_CAM` (`30cm`), `CAU_VANG` (`38cm`) | `ghe_dau_bep_cui_28cm` (`28cm`), `bac_them_gach_35cm` (`35cm`), `sap_gu_tu_che_48cm` (`48cm`) | Ở `SET_COURTYARD_TET`: đỉnh đầu `MUOP_CAM` (`30cm`) luôn **thấp hơn bậc thềm `35cm`**, `CAU_VANG` (`38cm`) chỉ nhô quá bậc thềm `3cm`. Ở `SET_ANCESTRAL_HALL`: cả 3 thú đứng sàn luôn **thấp hơn mép sập gụ `48cm`**. Ở `SET_WOODFIRE_KITCHEN`: `XAM_DAI_CA` (`28cm`) bằng đúng mặt ghế đẩu `28cm`. |
| **Tầng 1B — Trùm Sân Gạch (`52cm`)** | `NGONG_SU_TU` (`52cm`) | `ban_tra_tre_52cm` (`52cm`), `sap_gu_tu_che_48cm` (`48cm`), `noi_banh_chung_50cm` (`50cm`) | Đỉnh u trán cam của `NGONG_SU_TU` **ngang bằng mặt bàn trà tre `52cm`** và **cao vọt hơn mép sập gụ `48cm` khoảng `4cm`** — luôn cao gấp `1.73x` Mướp Cam (`30cm`) để tạo áp lực thị giác ngay Frame 0! |
| **Tầng 2 — Trẻ Nhỏ & Chum (`65–72cm`)** | `CUC_BOT` (`72cm`) | `chum_tuong_ban_65cm` (`65cm`), mép nồi bánh trên bếp (`70cm`), `xe_rua_lang_68cm` (`68cm`) | `CUC_BOT` (`72cm`) đứng cạnh chum tương `65cm` chỉ cao hơn miệng chum `7cm` (vừa tầm thò tay bẻ chuối ở mép thấp, thấp hẳn dưới bàn thờ `125cm`). |
| **Tầng 3 — Người Lớn (`152–178cm`)** | `BA_TRON` (`152cm`), `ME_VUONG` (`160cm`), `ONG_NOI` (`164cm`), `GA_NHON` (`172cm`), `BO_COI` (`178cm`) | `ban_tho_gia_tien_125cm` (`125cm`), `cay_dao_175cm` (`175cm`), mái hiên `215cm`, cổng làng `230cm` | Mọi người lớn đứng **thấp hơn mái hiên `215cm` và cổng làng `230cm`**; `BO_COI` (`178cm`) đứng thẳng lưng cao nhất nhà, vai `ONG_NOI` (`164cm`) ngang tầm hoa đào thấp, `BA_TRON` (`152cm`) thấp tròn nhất nhóm người lớn. Chiều cao khung `9:16` cảnh rộng `24%–30%`. |

---

## 3. Luật Giải Phẫu Đất Sét Lì & Đạo Cụ Tết Bất Biến (`02c` Surface Lock)
1. **Bề mặt đất sét đồng nhất**: 100% nhân vật & bối cảnh dùng chất liệu **hand-sculpted chalky matte plasticine & modeling wax** có dấu vân tay nhẹ, mặt cắt đất sét lì, **TUYỆT ĐỐI CẤM** độ bóng nhựa vinyl/Pixar CGI mượt.
2. **Dáng Đứng 2 Chân Bất Biến Cho Thú Cưng**:
   - `MUOP_CAM`: Luôn đứng/ngồi thẳng bằng **2 chân sau ngắn cũn**, tỷ lệ đầu quýt : bụng bí ngô **`1:3`**, tai ngang cánh máy bay, mắt hạt cườm đen đặc không tròng trắng, mặc **áo gile nhung đỏ Tết khoác ngoài yếm xanh cốm** (giữ nhận diện Mùa 1 + tinh thần Tết Mùa 2).
   - `CAU_VANG`: Luôn đứng/đi bằng **2 chân sau**, mõm ngắn vuông, 1 răng nanh dưới trắng, tai trái cụp + tai phải dựng, áo len đỏ cộc hở rốn + túi bùa kem cổ — **TUYỆT ĐỐI KHÔNG DÂY XÍCH**.
   - `XAM_DAI_CA`: Thân hộp gạch xanh xám **BẮT BUỘC CÓ 2 TAY NGẮN MẬP 3 NGÓN** hai bên ngực, kính râm tròn đẩy phẳng trên trán, hay đậu vững trên miệng chum tương `65cm` hoặc góc sập gụ `48cm`.
   - `NGONG_SU_TU`: Ngỗng sư tử lông đất sét xám-trắng lì, **u trán tròn màu cam đất sét nổi rõ**, cổ cong uy nghi đeo **ruy-băng đỏ gắn chuông đồng nhỏ**, 2 cánh lớn xòe ngang tạo hình chữ T chặn lối, **mỏ cam luôn khép chặt im lặng** (hoặc hé ngắn khi phát SFX honk không lời).
   - `ONG_NOI`: Thân hình chữ nhật vững chãi, **áo the nâu đất sét khuy tết**, chòm râu dê trắng mảnh nặn tay, cặp kính gọng tròn thanh mảnh, tay hay cầm bút lông tre hoặc chén trà men ngọc.
   - `BO_COI`: Luôn **thẳng lưng, cổ thẳng đứng, vai cân bằng** (cấm gù lưng/cổ cong chữ C).

---

## 4. Ánh Sáng 2 Nhiệt Độ Màu Quê Tết & Kỷ Luật Máy Quay (`03c` + `03h` + `Gate 0`)
- **Tương phản 2 nhiệt độ màu thực tế**:
  - *Ban ngày sân gạch / cổng làng*: Nắng hanh mùa đông ấm **`3800K`** chiếu xiên góc trái kết hợp ánh trời sương xuân mát **`5600K`** phía mái ngói & lũy tre.
  - *Gian giữa nhà ba gian*: Đèn chùm vàng ấm **`3000K`** + nến bàn thờ ấm đối lập ánh sáng xanh mát **`5600K`** xuyên qua cửa bức bàn.
  - *Bếp củi ban đêm (`Ep 03`)*: Ánh lửa than hồng **`2400K`** hắt từ đáy nồi bánh chưng `50cm` đối lập ánh trăng lạnh **`5800K`** cắt chéo cửa sổ nan gỗ.
- **Kỷ luật quay & hậu kỳ**:
  - Tối đa **`<= 2` cú máy rộng liên tiếp (`max_consec_wide <= 2`)**, tối thiểu **`>= 65%` cú máy không rộng (`non_wide_pct`)** và **`>= 70%` góc máy động** (`OTS_LOW`, `WORMS_EYE_LOW`, `HIGH_ANGLE_PERCH`, `MACRO_INSERT`, `TOP_DOWN_INSERT`, `DOORWAY_BACKLIT`, `REACTION_CUTAWAY`, `TWO_TIER_ENSEMBLE`).
  - **Bảo toàn 100% màu gốc Google Veo**: Không dùng bất kỳ bộ lọc FFmpeg `eq`/`curves` hay CSS filter nào ở hậu kỳ.
