---
name: dccc-8th-floor-spatial-lore
description: Canonical 4-Wall 360° 3D spatial & Furniture-Horizon Scale-Cage rules for Unit 802 ('MASTER_APT_802') in 'Đại Chiến Chung Cư: Khi Chó Quê Lên Phố'. Prevents balcony-vs-entrance confusion, duplicate foyer sofa, elevator-axis error, and pet size inflation.
---

# Đại Chiến Chung Cư — Luật Kiến Trúc 360° (4 Hướng) & Tỷ Lệ Nội Thất Căn Hộ 802

## 1. Bản Đồ 4 Hướng Kiến Trúc Chuẩn (`4-Wall 360° Master Concept`)
Tuyệt đối KHÔNG bao giờ dùng nhầm tấm `SET_LIVING` (nhìn ra ban công) cho các cảnh mở cửa chính đón khách, và KHÔNG đặt thang máy đối diện trực tiếp cửa chính! Căn hộ 802 khóa cứng 4 tấm Concept gốc:
1. **`SET_LIVING.png` (Trục Bắc — Phòng khách nhìn ra Ban công tầng 8)**:
   - Hậu cảnh là **cửa kính lùa ra Ban công có lan can sắt & chậu cây**.
   - Bên **trái**: Sofa nỉ kem đặt **song song tường trái, mặt quay sang phải** (`nệm 45cm, lưng 80cm`, KHÔNG đặt ngang chắn khung!). **BỎ VĨNH VIỄN bàn trà thấp (`low table / coffee table`), ghế đẩu rời, gối rời (`pillow`), cũi gỗ (`crib`), và tấm thảm/đệm lông cừu trắng** ở `SET_LIVING` & `SET_BALCONY` (để sàn gỗ sồi mật ong trơn hoặc gạch ban công trơn chạy thẳng khớp `100%` `REF_SET_LIVING_V2.png`; mọi tình tiết cất giấu đồ nhỏ trong phòng khách dùng trực tiếp **hộc giữa kệ tivi gỗ sồi 54cm** đã có sẵn trên ảnh gốc!).
   - **`SET_BATHROOM` & `SET_BALCONY` — Cấm Rò Rỉ Chip Phòng Khác**: Tuyệt đối KHÔNG gắn `REF_SET_KITCHEN` vào `SET_BATHROOM` (tránh mọc bàn ăn gỗ trong nhà vệ sinh) và KHÔNG gắn `REF_SET_LIVING_V2` vào cảnh ngoài trời `SET_BALCONY` (tránh mọc sofa/bàn trà ngoài ban công).
   - Bên **phải**: Kệ TV gỗ sồi thấp `54cm` (sát góc giữa cửa kính ban công và vách bông gió) -> vách gạch bông gió -> tủ lạnh bạc `1.78m`.
   - **Tư thế `@BoCoi` (Bố Còi)**: luôn đứng thẳng lưng, cổ thẳng đứng, vai cân bằng (TUYỆT ĐỐI cấm cổ còng/gù lưng `C-curved` / `stooped`).
   - **Tỷ lệ thú cưng sàn cạnh người đứng (`mixed wide shots`)**: phóng to gọn **`~1.32x`** (đứng tiền cảnh `z >= -0.52`) để `@CauVang` / `@MuopCam` không bao giờ bị bé tí bên cạnh người lớn.
2. **`SET_KITCHEN.png` (Trục Đông-Bắc — Khu Bếp Mở)**:
   - Nối liền sàn gỗ sồi với phòng khách qua vách bông gió & tủ lạnh bạc; chính giữa là bàn ăn gỗ sồi `75cm`, 4 ghế ăn `45cm`, và ghế ăn dặm vàng pastel của Cục Bột.
3. **`SET_FOYER_ENTRANCE.png` (Trục Nam — Khu Tiền Sảnh Cửa Ra Vào Riêng Biệt)**:
   - Là khoang tiền sảnh trước khi bước vào khu sofa phòng khách: **TUYỆT ĐỐI KHÔNG CÓ SOFA, KHÔNG CÓ KỆ TV PHÒNG KHÁCH, KHÔNG CỬA SỔ/BAN CÔNG**.
   - Tường trái tiền sảnh đặt **tủ giày cửa chớp nan ngang khung kem `85cm`** (gầm hở xếp 2 đôi dép đi trong nhà, mặt trên có khay đựng chìa khóa, tường phía trên gắn thanh gỗ 3 móc treo áo/mũ — phân biệt 100% với kệ TV gỗ sồi ở phòng khách!).
   - Tường phải tiền sảnh thoáng sạch, chỉ đặt 1 ghế đẩu gỗ tròn thấp `38cm` sát chân tường để ngồi xỏ giày (và làm mốc khóa chiều cao thú cưng `< 38cm`).
   - Chính giữa là **cửa gỗ đặc căn hộ 802 + thảm chùi chân dệt màu kem**.
   - **LUẬT TRỤC HÀNH LANG KHI MỞ CỬA (`Perpendicular Elevator Law`)**: Vì ở `SET_HALLWAY_802.png` cửa 802 nằm bên tường hông còn thang máy nằm ở cuối hành lang vuông góc `90°`, nên khi mở cửa 802 nhìn thẳng từ trong nhà ra ngoài **CHỈ THẤY SÀN GẠCH KEM HÀNH LANG & BỨC TƯỜNG PHẲNG MÀU KEM ĐỐI DIỆN** — **TUYỆT ĐỐI KHÔNG THẤY CỬA THANG MÁY ĐỐI DIỆN CỬA RA VÀO**!
4. **`SET_HALLWAY_802.png` (Ngoài hành lang dài tầng 8 — Luật Khoảng Cách Đi Bộ `6–8m` Từ Thang Máy Tới Cửa `802`)**:
   - Hành lang chung cư tầng 8 có **chiều sâu phối cảnh dài `6–8 mét`** (sàn gạch kem bóng mờ, dãy đèn trần âm ấm `3500K` trải dọc chiều sâu):
   - **Cửa thang máy inox (`Elevator Lobby`) nằm ở TÍT XA CUỐI HÀNH LANG PHÍA HẬU CẢNH (`6–8m` phía xa, có đi ngang qua mảng tường/cửa căn `804` ở giữa)** — **TUYỆT ĐỐI KHÔNG đặt cửa thang máy sát ngay cạnh cửa `802`**!
   - **Cửa gỗ căn hộ `802` + bảng số `'802'` + nút chuông trắng** nằm ở **tường bên trái tiền cảnh/trung cảnh**, cách xa sảnh thang máy một đoạn hành lang dài để ở cảnh `#06` Bà Nội & Cậu Vàng bước từ thang máy đi bộ một quãng hành lang dài rồi sang cảnh `#07` mới tới đứng bấm chuông trước cửa `802` (lúc này nhìn lại phía sau thì cửa thang máy nằm tít xa cuối hành lang!).

## 2. Sàn Gỗ Sồi Liền Mạch (`SET_LIVING` <-> `SET_KITCHEN` <-> `SET_FOYER_ENTRANCE`) & Sàn Gạch Men Kem `SET_SPA`
- Toàn bộ không gian bên trong căn hộ 802 lát **100% ván sàn gỗ sồi màu mật ong ấm (`warm honey-oak wooden floor planks`)** — **CẤM TUYỆT ĐỐI** vẽ gạch men vuông trong nhà!
- **Ngoại lệ `SET_SPA` (Tiệm Pet Spa Tầng Trệt — `REF_SET_SPA.png`)**:
  - Sàn lát **gạch men vuông màu kem lì (`matte cream ceramic square spa floor tiles`)** — **TUYỆT ĐỐI CẤM** rò rỉ `honey-oak wooden floor planks` vào prompt ảnh/video hay texture 3D guide của `SET_SPA`!
  - **Luật Chênh Lệch Cao Độ Bàn Tỉa vs. Bồn Tắm (`SPA TABLE-VS-TUB VERTICAL SCALE LOCK`)**: Khi `Mướp Cam` đứng trên mặt **bàn tỉa hồng cao hơn (`y = 0.72m`, bên trái)** và `Cậu Vàng` ngồi **ngập ngang ngực bên TRONG bồn tắm thảo mộc inox thấp hơn (`y = 0.52m`, bên phải, chân & bụng dưới bị che khuất 100% sau thành bồn inox + lớp bọt trắng đục)**, đầu `Cậu Vàng` bắt buộc **nhỏ gọn và nằm THẤP HƠN rõ rệt so với đầu `Mướp Cam`** — cấm kéo `Cậu Vàng` ra đứng trên sàn, bay lơ lửng trước bồn, hoặc đứng cao vượt mặt `Mướp Cam`!

## 3. Khóa Trần Tỷ Lệ Bất Biến Giữa Thú Cưng – Ghế Đẩu `42cm` – Sofa `60cm` (`TRIPLE-TIER STOOL-HORIZON LAW`)
Để tránh lỗi lúc mèo/chó thấp hơn ghế đẩu (`#14`), lúc lại cao vọt hơn ghế đẩu (`#15`) hoặc ghế đẩu phình to hơn sofa:
1. **Bất Đẳng Thức Chiều Cao 3 Tầng Bắt Buộc Ở Mọi Cú Máy Phòng Khách**:
   `Đỉnh đầu + chóp tai Thú cưng (Mướp Cam 30cm / Cậu Vàng 38cm) < Mặt trên Ghế đẩu gỗ tròn (42cm) < Tay vịn Sofa kem (60cm)`
   - **Khóa Ghế đẩu vs. Sofa**: Mặt ghế đẩu gỗ tròn `42cm` bắt buộc **thấp hơn tay vịn sofa `60cm` khoảng `25–30%`** (cấm phóng to ghế đẩu cao bằng/hơn lưng sofa!).
   - **Khóa Thú cưng vs. Ghế đẩu (Cùng mặt phẳng chiều sâu)**: Khi quay cận cảnh thú cưng cạnh ghế đẩu, nhân vật **bắt buộc đứng ngang hàng cạnh chân phải của ghế đẩu (cấm đứng lùi về sát ống kính trước ghế đẩu!)**, sao cho **toàn bộ đỉnh đầu và cả chóp tai nhọn của `Cậu Vàng` lẫn tai ngang của `Mướp Cam` LUÔN NẰM THẤP HƠN mặt bàn ghế đẩu `42cm`**!
   - **Kỹ thuật Neo Khung Chuẩn (`Same-Setup Stool-Master Anchoring`)**: Trong chuỗi đối thoại cắt qua lại (`Shot-Reverse-Shot` như `#12-#18`), sau khi khóa được 1 tấm chuẩn tỷ lệ ghế đẩu cho `Mướp Cam` (`#14`) và 1 tấm chuẩn tỷ lệ ghế đẩu cho `Cậu Vàng` (`#12`), các cú cắt tiếp theo cùng góc (`#15, #16, #17, #18`) **bắt buộc gắn trực tiếp tấm Khung Chuẩn đó làm Ingredient Chip** thay vì sinh tự do từ `REF_<CHAR>` `16:9`!
   - **`MUOP_CAM` — Bắt Buộc Đứng/Ngồi Thẳng Bằng `2 Chân Ngắn` & Tỷ Lệ Quả Lê `1:3` (`STRICT BIPEDAL PEAR-CAT SILHOUETTE`)**:
     - Theo tờ thiết kế đất sét chuẩn `REF_MUOP_CAM.png`, `Mướp Cam` (`30cm`, cao `13.5%–17.5%` chiều dọc khung `9:16` theo Bảng Chuẩn `02b`) **100% mọi cảnh đều đứng/ngồi thẳng người bằng 2 chân sau ngắn cũn như tượng đất sét nặn tay** (`ALWAYS standing or sitting upright anthropomorphically on TWO short stubby hind legs with two short orange arms at his sides, flat horizontal airplane-wing ears, tiny solid matte-black clay bead eyes strictly without white sclera, NO white muzzle pads, wearing matte lime-green baby bib — STRICTLY NEVER walking, crouching, or lying flat on four legs like a real cat!`).
     - Đầu quýt tròn nhỏ xíu **nhỏ gấp `3 lần` bề ngang phần bụng/hông bí ngô sọc cam tròn xoe**, kể cả khi quay lưng lại máy quay (`#08`).
   - **`CAU_VANG` — Bắt Buộc Đứng Bằng `2 Chân Sau`, Đầu Hộp Giày & Cấm Dây Xích (`STRICT BIPEDAL & NO-LEASH LAW`)**:
     - `CAU_VANG` (`38cm`) **100% mọi cảnh đều đứng/đi bằng 2 chân sau như nhân vật hoạt hình** (`always stands and walks upright anthropomorphically on TWO short hind legs exposing his belly button beneath the shrunken red knitted vest, rectangular shoebox head, moderate jaw opening preserving single white snaggletooth shape, two front paws free at his sides like arms — STRICTLY NEVER standing, sitting, or walking on all four legs!`).
     - **TUYỆT ĐỐI CẤM DÂY DẮT / DÂY XÍCH CỔ (`STRICTLY NO LEASH, NO ROPE, NO TETHER`)** ở mọi cảnh đi cạnh Bà Tròn (`#06, #07, #09, #11`) — trên cổ chỉ đeo duy nhất túi bùa vải màu kem!
   - **Khóa Chống Phình To Người (`CHAIR-FIT & FRIDGE-WIDTH HUMAN ANTI-BLOAT LAW` — Cấm `"close-up / medium-wide / upper body from waist up"`)**:
     - Mọi cảnh có người (`BA_TRON`, `ME_VUONG`, `BO_COI`, `GA_NHON`) **BẮT BUỘC quay góc rộng toàn phòng / góc chéo đối thoại `3/4` giữ nguyên tỷ lệ phòng (`02b` + `03h`)**, nơi nhân vật người đứng cao **`24%–28%` chiều dọc khung `9:16`** (trần tối đa `<= 30.5%` ở `SET_LIVING`, `<= 34.5%` ở `SET_KITCHEN`/`SET_FOYER`), bề ngang vai bằng **đúng `1` lưng ghế ăn (`12%–14%` chiều ngang khung)**, đỉnh đầu/búi tóc **thấp hơn khung trên cửa gỗ ra vào và thấp hơn nóc tủ lạnh bạc**!
     - **CẤM TUYỆT ĐỐI** các cụm `"close-up"`, `"medium-wide"`, `"medium-full"`, `"upper body from waist up"` trong cả prompt ảnh lẫn prompt video của cảnh có người (gây lỗi phóng đại đầu/người Bà Nội & Con Dâu ở cửa `#07, #10` và bàn bếp `#20, #21`)!
3. **Dưới Gầm Bàn Ăn Gỗ Sồi `75cm` (`SET_KITCHEN`)**: Đỉnh đầu thú cưng **bắt buộc thấp hơn mặt ghế ăn `45cm` và chỉ cao `38–42%` chân bàn ăn `75cm`**.
4. **Trên Kệ TV Gỗ Sồi `54cm` (`XAM_DAI_CA` & Bình Gốm Men Rạn Cổ Thấp)**:
   - Tấm bối cảnh gốc `SET_LIVING.png` (`REF_SET_LIVING_V2.png`) khóa cứng **bình gốm men rạn bụng tròn thấp, cổ ngắn** (`REF_BINH_GOM_THAP.png`, cao `~22cm`, nguyên vẹn ở `Tập 1A–1B` và **đã vỡ/để trống kệ** từ `Tập 2A..Tập 10` theo trạng thái `02b-PROP-STATE-REGRESS` — tuyệt đối KHÔNG dùng bình cổ cao hoặc hồi sinh bình đã vỡ!).
   - Ở các cảnh sàn phòng khách không tương tác trực tiếp với bình (`sh09..sh16`), CHỈ gắn `REF_SET_LIVING_V2` + chip nhân vật (không gắn riêng chip đạo cụ `REF_BINH_GOM_THAP` để tránh AI nhân bản thêm 1 chiếc bình đặt dưới sàn); ở cảnh cận trên kệ TV (`sh20`), gắn tấm `REF_SH18_SHELF_MASTER` + `REF_BINH_GOM_THAP` để khóa 1:1 kích thước mèo – kệ – bình!
5. **Khóa 2 Chip Ở Pha Video (`STRICT START-FRAME & SCALE LOCK`)**: Khi tạo video trên Google Flow, **CHỈ đính kèm `["KF_<SID>", "VOICE_<SPEAKER>"]`** — tuyệt đối không đính kèm lại tấm `REF_<CHAR>` `16:9`!

## 4. Khóa Chuẩn Phase 1 & Tự Chữa Lỗi 3D Từ Tập 7A Trở Đi (`Phase-1 Solo 2K + 3D Sanity + REF_PETS_TRIO`)
1. **Mặc Định `--grid-mode solo` (`2K`) Cho Ảnh Phase 1**: `config/studio.config.json` (`grid_execution_mode: "solo"`) và `scripts/flow_browser_zero_token.mjs` mặc định chạy ảnh đơn `2K` để **100% cảnh đều đính kèm chip `GUIDE_<shot>` 3D riêng**, loại bỏ lỗi rơi chip 3D và lẹm viền của chế độ ghép lưới `2x2` (chạy trên tài khoản Ultra `0` credit, `auto_qc_and_reroll.py` tự nhận diện `ultra-only` khi truyền `--only-accounts acc_735`).
2. **Tự Kiểm Tra & Chữa Lỗi Vật Lý 3D Trong `scripts/render_3d_layout.mjs` (`[3D-SANITY]`)**:
   - **Chống nhân vật lơ lửng (`y > 0`)**: Tự hạ `y = 0` với độ cao thảm cũ `0.09m`, tự hạ `@XamDaiCa` (`0.54m`) xuống sàn `y = 0` trong các phòng không có kệ TV (`SET_NEIGHBOR`, `SET_BALCONY`, `SET_HALLWAY`, `SET_BATHROOM`), tự hạ `@CucBot` (`0.45m`) xuống sàn ngoài phòng bếp (riêng `SET_BATHROOM` khi đứng ghế bước sẽ tự dựng khối ghế bước màu vàng `0.22m` dưới chân), và vẫn giữ nguyên cảnh treo lan can có chủ đích ở `ep07b`.
   - **Phóng gọn cả 3 thú cưng sàn (`@CauVang`, `@MuopCam`, `@XamDaiCa`) trên mọi bối cảnh**: `1.34x` (`z >= -0.50`) ở đại cảnh đông `4+` nhân vật cạnh người lớn, `1.22x` ở cảnh `2–3` nhân vật có người lớn, và `1.24x` (`z >= -0.62`) ở đại cảnh chỉ có thú cưng.
   - **Chống che khuất vách bông gió (`SET_LIVING`)**: Kẹp `cx <= 0.44` cho người đứng phía phải (`z > -1.65`) để không bị vách gạch bông gió cắt đầu/vai.
3. **Gộp Chip Bộ 3 Thú Cưng (`REF_PETS_TRIO.png`) Cho Cảnh Đông `4–6` Nhân Vật**: `scripts/build_pets_trio_ref.py` tạo tấm `REF_PETS_TRIO.png` (`1920x1080` nền trắng sạch, 0 chữ, tỷ lệ chuẩn `Mướp 0.86 : Vàng 1.00 : Xám 0.84`). Khi tổng chip của 1 cảnh vượt trần `6` chip của Flow và có `>= 2` thú cưng, `scripts/export_flow_dom_macros.py` tự động gộp các chip thú lẻ thành `1` chip `REF_PETS_TRIO` duy nhất để giữ đủ chip cho cả người lớn lẫn thú cưng.
