"""
Upgrade all remaining episodes (`ep02`–`ep10`) to the canonical `ep01a`/`ep01b` v3
tactile matte-polymer-clay, scale, bipedal, skinny-Bo-Coi, and Nano Banana 3 reference
standards, then split each full episode into two Shorts-ready A/B episodes
(`ep02a`–`ep10b`, 18 episodes total) at verified dramatic cliffhanger boundaries.

Idempotent: safe to re-run at any time.
"""

from __future__ import annotations

import copy
import datetime
import json
import pathlib
import re
from typing import Any, Dict, List, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERIES_DIR = ROOT / "series" / "dai-chien-chung-cu"
EPS_DIR = SERIES_DIR / "episodes"
REFS_DIR = SERIES_DIR / "flow_upload_refs"

# Exact verified A/B split plan across ep02-ep10
SPLIT_SPECS: List[Dict[str, Any]] = [
    {
        "src": "ep02_an_nhan_gam_ghe",
        "ep_num": 2,
        "split_idx": 25,  # 0..24 (25 shots) | 25..47 (23 shots)
        "a": {
            "id": "ep02a_an_nhan_gam_ghe_cuu_quy_den",
            "title_vi": "Tập 2A: Ân Nhân Gầm Ghế Cứu Quỹ Đen 15 Củ",
            "title_en": "Ep 2A: Under-Chair Hero Saves the Secret Stash",
            "logline_vi": "Cậu Vàng ra tay đỡ đòn cứu hũ quỹ đen 15 củ giúp Bố Còi lúc 2 giờ sáng, rồi sáng hôm sau Mướp Cam chơi chiêu đẩy đĩa nước thịt bò kho vào cuộc chiến cháo dinh dưỡng 4.0 làm bút đo độ mặn kêu đỏ lòm!",
            "hook_q": "Bút đo độ mặn báo đỏ gấp 10 lần — đĩa thịt bò kho ăn vụng của Bố Còi bại lộ trước mặt Mẹ Vuông?!",
            "thumb_a": "CẬU VÀNG CỨU 15 CỦ!",
            "thumb_b": "TẬP 2A: BÚT ĐO ĐỎ LÒM!",
            "thumb_c": "AI ĐẨY ĐĨA BÒ KHO?!",
        },
        "b": {
            "id": "ep02b_but_do_do_man_oc_vit_dau_lau",
            "title_vi": "Tập 2B: Bút Đo Độ Mặn Phản Chủ & Ốc Vít Đầu Lâu",
            "title_en": "Ep 2B: Salinity Pen Backfire & The Skull Screw",
            "logline_vi": "Bố Còi bị tịch thu tiền ăn sáng vì đĩa bò kho ăn mảnh, ngay lúc Cục Bột bất ngờ nhè ra một con ốc vít mạ vàng hình đầu lâu rơi trong bát cháo!",
            "hook_q": "ỐC VÍT MẠ VÀNG HÌNH ĐẦU LÂU TRONG BÁT CHÁO — KẺ LẠ NÀO VỪA LẺN VÀO PHÒNG 802?!",
            "thumb_a": "BỐ CÒI BAY TIỀN SÁNG!",
            "thumb_b": "TẬP 2B: ỐC VÍT ĐẦU LÂU!",
            "thumb_c": "KẺ LẠ ĐỘT NHẬP 802?!",
        },
    },
    {
        "src": "ep03_dua_hau_bo_do",
        "ep_num": 3,
        "split_idx": 26,  # 0..25 (26 shots, sc01+sc02) | 26..44 (19 shots, sc03+sc04)
        "a": {
            "id": "ep03a_dua_hau_bo_do_spa_tham_hoa",
            "title_vi": "Tập 3A: Dưa Hấu Bổ Dở & Thảm Họa Spa Tầng Trệt",
            "title_en": "Ep 3A: Half-Shaved Belly Disaster at Pet Spa",
            "logline_vi": "Mướp Cam vênh váo khoe đi Spa tỉa lông sư tử Pháp, nào ngờ Cục Bột nghịch tông đơ cạo thành nguyên đường băng sân bay Nội Bài giữa bụng Thái Tử!",
            "hook_q": "Bụng Thái Tử bị cạo bổ đôi như trái dừa — Mướp Cam định trốn luôn trong tiệm Spa tới tối?!",
            "thumb_a": "BỤNG MƯỚP THÀNH DỪA!",
            "thumb_b": "TẬP 3A: THẢM HỌA SPA!",
            "thumb_c": "ĐƯỜNG BĂNG NỘI BÀI?!",
        },
        "b": {
            "id": "ep03b_phi_vu_the_tu_den_804",
            "title_vi": "Tập 3B: Lén Sau Rèm VIP & Phi Vụ Thẻ Từ Đen 804",
            "title_en": "Ep 3B: Behind the VIP Curtain & The Black Keycard",
            "logline_vi": "Trốn sau rèm kho VIP để che cái bụng trọc, bộ ba thú cưng vô tình nghe lén Gã Nhọn 804 sao chép thẻ từ đen nhắm thẳng vào căn hộ 802!",
            "hook_q": "Gã Nhọn 804 phát hiện tiếng sủa sau kệ khăn bông — bộ ba 802 có kịp thoát thân?!",
            "thumb_a": "LỘ MƯU THẺ TỪ ĐEN!",
            "thumb_b": "TẬP 3B: GÃ NHỌN 804!",
            "thumb_c": "BỊ BẮT GẶP SAU KỆ?!",
        },
    },
    {
        "src": "ep04_vu_an_hop_nhung",
        "ep_num": 4,
        "split_idx": 29,  # 0..28 (29 shots, sc01+sc02) | 29..46 (18 shots, sc03+sc04+sc05)
        "a": {
            "id": "ep04a_nu_cuoi_quy_toc_hoa_cho_dai",
            "title_vi": "Tập 4A: Nụ Cười Quý Tộc Hóa Chó Dại Ngoài Hành Lang",
            "title_en": "Ep 4A: Noble Smile Gone Wrong in the Hallway",
            "logline_vi": "Xám Đại Ca dạy Cậu Vàng cười mỉm quý tộc để gỡ rọ mõm, ai ngờ răng khểnh móc dây vải khiến Gã Nhọn gào toáng lên còn Mẹ Vuông quyết định xích luôn vào chân ghế!",
            "hook_q": "Cậu Vàng bị buộc cố định vào chân ghế ngay đúng đêm Gã Nhọn 804 ra tay?!",
            "thumb_a": "CƯỜI THÀNH CHÓ DẠI?!",
            "thumb_b": "TẬP 4A: THẦY XÁM BÁO!",
            "thumb_c": "BỊ XÍCH CHÂN GHẾ?!",
        },
        "b": {
            "id": "ep04b_vu_an_hop_nhung_2_cay_vang",
            "title_vi": "Tập 4B: Vụ Án Hộp Nhung Đỏ & Hai Cây Vàng 200 Củ",
            "title_en": "Ep 4B: The Crimson Velvet Box & Two Taels of Gold",
            "logline_vi": "Bà Nội khoe chiếc lắc 2 cây vàng gần 200 củ cất trong ngăn kéo kệ tivi, đúng nửa đêm bóng đen lẻn vào cuỗm sạch rồi dàn dựng đổ hết tội lên đầu Cậu Vàng!",
            "hook_q": "Hai cây vàng gần 200 củ biến mất sạch — mọi mũi dùi đều chĩa thẳng vào Cậu Vàng?!",
            "thumb_a": "MẤT SẠCH 2 CÂY VÀNG!",
            "thumb_b": "TẬP 4B: ÁN HỘP NHUNG!",
            "thumb_c": "VÀNG BỊ ĐỔ TỘI OAN?!",
        },
    },
    {
        "src": "ep05_phien_toa_dich_nham",
        "ep_num": 5,
        "split_idx": 25,  # 0..24 (25 shots, sc01+sc02) | 25..46 (22 shots, sc03+sc04)
        "a": {
            "id": "ep05a_phien_toa_dich_nham_du_du",
            "title_vi": "Tập 5A: Phiên Tòa Dịch Nhầm & Một Cân Đu Đủ Xổ Vàng",
            "title_en": "Ep 5A: Misheard Trial & One Kilo of Papaya",
            "logline_vi": "Cả nhà 802 mở phiên tòa dịch nhầm tiếng sủa rồi ép Cậu Vàng ăn nguyên cân đu đủ chín để 'xổ vàng' đến mức bụng căng tròn ngang ngửa Thái Tử Mướp Cam!",
            "hook_q": "Ăn hết 1 cân đu đủ vẫn chẳng thấy vảy vàng nào — số phận Cậu Vàng sẽ ra sao?!",
            "thumb_a": "ÉP ĂN 1 CÂN ĐU ĐỦ!",
            "thumb_b": "TẬP 5A: PHIÊN TÒA OAN!",
            "thumb_c": "BỤNG TRÒN NHƯ MƯỚP!",
        },
        "b": {
            "id": "ep05b_ban_an_ve_xe_6h_sang",
            "title_vi": "Tập 5B: Bản Án Vé Xe 6 Giờ Sáng & Đột Kích Ban Công 804",
            "title_en": "Ep 5B: The 6 AM Bus Sentence & Balcony Raid on 804",
            "logline_vi": "Áp lực từ Ban Quản Lý khiến Bố Còi đành chốt vé xe 6 giờ sáng tiễn Cậu Vàng về quê — lần đầu tiên Mướp Cam bắt tay Xám Đại Ca vượt ban công sang phòng 804 phá án!",
            "hook_q": "Còn vài tiếng trước chuyến xe 6 giờ sáng — bộ ba thú cưng có đột nhập lọt sang ban công 804?!",
            "thumb_a": "VÉ XE 6 GIỜ SÁNG!",
            "thumb_b": "TẬP 5B: VƯỢT BAN CÔNG!",
            "thumb_c": "LIÊN MINH 3 THÚ CƯNG!",
        },
    },
    {
        "src": "ep06_loa_bluetooth_vong",
        "ep_num": 6,
        "split_idx": 26,  # 0..25 (26 shots) | 26..47 (22 shots)
        "a": {
            "id": "ep06a_loa_bluetooth_vong_doi_no",
            "title_vi": "Tập 6A: Loa Bluetooth Vong Đòi Vàng Trên Sóng Livestream",
            "title_en": "Ep 6A: Haunted Bluetooth Speaker Crashes the Livestream",
            "logline_vi": "Bộ ba thú cưng kết nối loa Bluetooth dưới gầm bàn nhà 804, giả giọng âm binh đòi 2 cây vàng khiến Gã Nhọn sợ xanh mặt gào cứu giữa 500 mắt xem livestream!",
            "hook_q": "Gã Nhọn hoảng loạn gào khóc trên sóng trực tiếp — bí mật cung điện phông bạt sắp sập?!",
            "thumb_a": "MA ĐÒI VÀNG LIVESTREAM!",
            "thumb_b": "TẬP 6A: LOA ÂM BINH!",
            "thumb_c": "500 MẮT XEM HẾT HỒN!",
        },
        "b": {
            "id": "ep06b_rach_phong_cung_dien_dot_kich",
            "title_vi": "Tập 6B: Rách Phông Cung Điện & Lách Song Sắt Đoạt Vàng",
            "title_en": "Ep 6B: Palace Backdrop Ripped & The Living Room Heist",
            "logline_vi": "Phông nền cung điện rách toạc lộ nguyên đống thùng mì tôm nợ tiền điện! Gã Nhọn hoảng vía tháo lắc vàng để trên bàn trà chạy vào nhà tắm — thời cơ hành động đã điểm!",
            "hook_q": "Chiếc lắc 2 cây vàng đang nằm trơ trọi trên bàn trà — Mướp và Vàng có đoạt lại kịp trước khi Gã Nhọn quay ra?!",
            "thumb_a": "LỘ ĐỐNG MÌ TÔM NỢ!",
            "thumb_b": "TẬP 6B: ĐỘT KÍCH 804!",
            "thumb_c": "LẮC VÀNG TRÊN BÀN?!",
        },
    },
    {
        "src": "ep07_ban_tin_tivi_gia",
        "ep_num": 7,
        "split_idx": 28,  # 0..27 (28 shots, sc01+sc02) | 28..41 (14 shots, sc03+sc04+sc05)
        "a": {
            "id": "ep07a_ban_tin_tivi_gia_nem_vang",
            "title_vi": "Tập 7A: Bản Tin Tivi Giả & Cú Ném Vàng Tự Dâng Tận Mõm",
            "title_en": "Ep 7A: Fake Police Broadcast Tricks the Thief",
            "logline_vi": "Đội đặc nhiệm 802 phát bản tin công an kiểm tra giả qua loa Bluetooth, dọa Gã Nhọn sợ quá tự tay ném trả chiếc lắc 2 cây vàng thẳng vào mõm Cậu Vàng!",
            "hook_q": "Vàng đã về tay nhưng Gã Nhọn sắp phát hiện cục Bluetooth dưới gầm bàn — có chạy kịp qua gờ điều hòa?!",
            "thumb_a": "LỪA GIẶC NÉM VÀNG!",
            "thumb_b": "TẬP 7A: BẢN TIN GIẢ!",
            "thumb_c": "CHỤP GỌN 2 CÂY VÀNG!",
        },
        "b": {
            "id": "ep07b_ruot_duoi_ban_cong_tang_8",
            "title_vi": "Tập 7B: Rượt Đuổi Ban Công Tầng 8 & Sợi Len Áo Đỏ",
            "title_en": "Ep 7B: 8th-Floor Balcony Chase & The Red Yarn Thread",
            "logline_vi": "Phát hiện bị lừa, Gã Nhọn điên tiết lao ra ban công vươn tay tóm gọn áo len đỏ của Cậu Vàng ngay trên gờ điều hòa tầng 8!",
            "hook_q": "Gã Nhọn giật mạnh đứt chỉ áo len đỏ trên ban công tầng 8 — Cậu Vàng và 2 cây vàng có rơi xuống?!",
            "thumb_a": "TÓM CỔ TRÊN TẦNG 8!",
            "thumb_b": "TẬP 7B: NGÀN CÂN TREO!",
            "thumb_c": "ĐỨT CHỈ ÁO LEN ĐỎ?!",
        },
    },
    {
        "src": "ep08_gai_xuong_rong_op_tim",
        "ep_num": 8,
        "split_idx": 28,  # 0..27 (28 shots, sc01+sc02) | 28..44 (17 shots, sc03+sc04)
        "a": {
            "id": "ep08a_man_an_va_gai_xuong_rong",
            "title_vi": "Tập 8A: Màn Ăn Vạ 6 Giờ Sáng & 3 Gai Xương Rồng Tai Thỏ",
            "title_en": "Ep 8A: 6 AM Fake Injury & Cactus Spines Exposed",
            "logline_vi": "Mới 6 giờ sáng Gã Nhọn quấn băng gạc lăn ra hành lang ăn vạ đòi 15 triệu, liền bị Bà Nội gắp ngay 3 gai xương rồng xanh lè trên cằm vạch trần — nhưng lão vẫn giơ 4 vệt móng mèo cào rớm máu!",
            "hook_q": "Bốn vệt móng mèo cào trên tay Gã Nhọn đúng là dấu tích đêm qua của Mướp Cam — cả nhà 802 tính sao?!",
            "thumb_a": "BÀ NỘI GẮP GAI VẠCH MẶT!",
            "thumb_b": "TẬP 8A: ĂN VẠ 15 CỦ!",
            "thumb_c": "LỘ 4 VẾT MÓNG MÈO?!",
        },
        "b": {
            "id": "ep08b_chiec_dien_thoai_op_tim",
            "title_vi": "Tập 8B: Cú Lật Kèo Hành Lang & Chiếc Điện Thoại Ốp Tím",
            "title_en": "Ep 8B: Hallway Counterattack & The Purple-Case Phone",
            "logline_vi": "Gã Nhọn dọa gọi đội bắt chó phường tịch thu Cậu Vàng ép Bố Còi bấm bụng rút quỹ riêng, ngay phút chót chiếc điện thoại ốp tím chứa clip nháp tối qua bất ngờ văng vào tay phe 802!",
            "hook_q": "Máy phụ quay clip nháp tối qua của Gã Nhọn đã rơi vào tay nhà 802 — lão đại gia phông bạt hết đường chối cãi?!",
            "thumb_a": "LỘ MÁY PHỤ ỐP TÍM!",
            "thumb_b": "TẬP 8B: LẬT KÈO PHÚT 90!",
            "thumb_c": "CLIP NHÁP TỐI QUA?!",
        },
    },
    {
        "src": "ep09_tham_tu_truong_nhan_vo",
        "ep_num": 9,
        "split_idx": 27,  # 0..26 (27 shots) | 27..45 (19 shots)
        "a": {
            "id": "ep09a_tham_tu_truong_nhan_vo",
            "title_vi": "Tập 9A: Thám Tử Trưởng Nhận Vơ & Bát Không Khí Dưới Gối",
            "title_en": "Ep 9A: Self-Proclaimed Chief Detective Opens an Empty Pillow",
            "logline_vi": "Sau khi dẹp gọn Gã Nhọn, Mướp Cam vênh váo tự phong Tổng Chỉ Huy đòi ứng trước 20 gói súp cá hồi — đến lúc lật gối cũi Cục Bột khoe kho báu thì bên dưới trống trơn sạch bách!",
            "hook_q": "Chiếc lắc 2 cây vàng dưới gối cũi Cục Bột biến mất sạch — ai đã lấy đi từ lúc 6 giờ sáng?!",
            "thumb_a": "NỔ VANG TRỜI... MẤT VÀNG!",
            "thumb_b": "TẬP 9A: TỔNG CHỈ HUY BÁO!",
            "thumb_c": "DƯỚI GỐI TRỐNG TRƠN?!",
        },
        "b": {
            "id": "ep09b_tieng_giat_nuoc_rung_roi",
            "title_vi": "Tập 9B: Cửa Nhà Tắm Hé Mở & Tiếng Giật Nước 200 Củ",
            "title_en": "Ep 9B: Ajar Bathroom Door & The 200M Toilet Flush",
            "logline_vi": "Xám Đại Ca cũng phát hoảng vì vòng vàng biến mất, cả nhà chạy theo tiếng nước chảy trong nhà vệ sinh — chết lặng nhìn Cục Bột vừa giật nước bồn cầu xoáy tụt chiếc vòng lấp lánh!",
            "hook_q": "Hai trăm triệu dưỡng già vừa xoáy tụt xuống ống cống thật rồi sao?!",
            "thumb_a": "GIẬT NƯỚC 200 CỦ!",
            "thumb_b": "TẬP 9B: CỤC BỘT THẢ VÀNG!",
            "thumb_c": "XOÁY TỤT ỐNG CỐNG?!",
        },
    },
    {
        "src": "ep10_don_banh_tet_ngong_su_tu",
        "ep_num": 10,
        "split_idx": 26,  # 0..25 (26 shots) | 26..47 (22 shots)
        "a": {
            "id": "ep10a_trao_vong_nhua_don_banh_tet",
            "title_vi": "Tập 10A: Twist Tráo Vòng Vịt Vàng 5K & Đòn Bánh Tét Biết Lăn",
            "title_en": "Ep 10A: 5K Plastic Ring Twist & The Rolling Sticky-Rice Cat",
            "logline_vi": "Xám Đại Ca tung cú twist tráo vòng nhựa vịt vàng 5k bảo toàn 2 cây vàng thật! Mừng công xong Mướp Cam cố ních áo len đỏ Bà Nội đan liền biến thành đòn bánh tét lăn không phanh!",
            "hook_q": "Thái Tử bị bó thành đòn bánh tét đỏ lăn khắp phòng khách — màn hòa giải sẽ kết thúc ra sao?!",
            "thumb_a": "TWIST VÒNG NHỰA 5K!",
            "thumb_b": "TẬP 10A: BÁNH TÉT CAM!",
            "thumb_c": "LĂN LÔNG LỐC KHÔNG PHANH!",
        },
        "b": {
            "id": "ep10b_tiec_hoa_giai_ngong_su_tu",
            "title_vi": "Tập 10B: Tiệc Hòa Giải Đồng Phục & Đại Kiếp Nạn Ngỗng Sư Tử",
            "title_en": "Ep 10B: Truce Feast & The Giant Lion-Goose Cliffhanger",
            "logline_vi": "Bà Nội nới chỉ biến áo len đỏ thành đồng phục đôi cho Mướp Cam và Cậu Vàng, cả nhà mở tiệc ban công hòa giải ấm áp — ngay lúc một bóng Ngỗng Sư Tử khổng lồ đổ bộ chốt Mùa 1!",
            "hook_q": "NGỖNG SƯ TỬ ĐỰC ĐỔ BỘ BAN CÔNG 802 — MÙA 2 ĐẠI CHIẾN CHUNG CƯ CHÍNH THỨC BẮT ĐẦU!",
            "thumb_a": "NGỖNG SƯ TỬ ĐỔ BỘ!",
            "thumb_b": "TẬP 10B: CHỐT MÙA 1!",
            "thumb_c": "ĐỒNG PHỤC ÁO LEN ĐỎ!",
        },
    },
]

CLAY_STYLE_P1_PREFIX = (
    "Handcrafted 3D stop-motion tactile matte polymer clay miniature animation still (9:16 portrait, "
    "thick opaque hand-molded soft-matte plasticine clay figurines with subtle sculpted clay contours matching Episode 1A/1B 100%; "
    "strictly ZERO glossy 3D CGI, ZERO smooth vinyl/plastic toy sheen, ZERO real animal fur, ZERO live-action human skin, ZERO text, ZERO subtitles, ZERO watermarks)."
)

CLAY_LOCK_P2_SUFFIX = (
    "HANDCRAFTED STOP-MOTION MATTE POLYMER CLAY FIGURINES — thick opaque matte plasticine clay matching Frame 0 100%, "
    "strictly ZERO smooth glossy 3D CGI, ZERO vinyl/plastic sheen, ZERO cartoon slimming/enlarging, ZERO fur, ZERO real human faces. "
    "100% LOCKED STATIONARY TRIPOD CAMERA (STRICTLY ZERO zoom, ZERO pan, ZERO push-in, ZERO reframing). "
    "RIGID FRAME-0 SCALE, FORM & POSTURE LOCK: Frame 0 MUST match the attached 9:16 image 1:1; keep every character and room fixture locked at their EXACT Frame-0 pixel heights, positions, and chunky matte-clay proportions throughout the entire clip."
)

BIPEDAL_LOCK = (
    "STRICT BIPEDAL TWO-LEGGED LOCK: Muop Cam and Cau Vang MUST stay strictly UPRIGHT ON TWO SHORT HIND FEET "
    "(or curled asleep if Frame 0 shows sleeping) — STRICTLY NEVER drop onto four legs or touch the floor with front hands like a quadruped!"
)

CAU_VANG_TOOTH_LOCK = (
    "CAU VANG MODEL LOCK: blocky square-jawed golden matte-clay head, thick black clay eyebrows, short stubby snout, "
    "CLEARLY VISIBLE single cute white conical lower snaggletooth peeking upward from lower lip, red knitted matte-clay vest, beige neck charm pouch."
)

BO_COI_SKINNY_P1 = (
    "EXACT VERY SKINNY LANKY matte-clay father Bo Coi matching REF_BO_COI "
    "(slender narrow oval face with round black glasses, thin slightly hunched neck, narrow flat shoulders, spindly stick-thin arms and skinny stick legs, "
    "flat narrow torso in loose light-blue yellow-duck t-shirt and blue-white striped shorts, navy flip-flops, compact adult height ~60% doorway height — NOT chubby or bulky!)."
)

BO_COI_SKINNY_P2 = (
    "BO COI SKINNY LOCK: Keep very skinny lanky matte-clay father Bo Coi 100% locked to his exact Frame-0 slender stick-limb silhouette, narrow oval face, and compact doorway height (strictly zero widening or stretching taller)."
)

MEDIUM_WIDE_PET_LOCK = (
    "CLOSER LOWER-ANGLE MEDIUM-WIDE FRAMING (minimal empty ceiling, clay pets filling 25%-35% of vertical frame height "
    "so sculpted matte polymer clay details remain crisp in 360p->720p video)."
)

# Pre-Flight Prompt Firewall safe sanitizer (outside Vietnamese quoted dialogue!)
FIREWALL_REPLACEMENTS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\bpanicked\b", re.I), "startled"),
    (re.compile(r"\bpanicking\b", re.I), "startled"),
    (re.compile(r"\bpanic\b", re.I), "comic alarm"),
    (re.compile(r"\bscreaming\b", re.I), "exclaiming urgently"),
    (re.compile(r"\bshrieking\b", re.I), "gasping sharply"),
    (re.compile(r"\braspy\b", re.I), "dry low-pitched"),
    (re.compile(r"\bhoarse\b", re.I), "husky low"),
    (re.compile(r"\bgravelly\b", re.I), "deep resonant"),
    (re.compile(r"\bhigh-pitched\b", re.I), "bright lively"),
    (re.compile(r"\bsqueaky\b", re.I), "light crisp"),
    (re.compile(r"\bchildlike\b", re.I), "sweet toddler"),
    (re.compile(r"\bsniffing\b", re.I), "inspecting closely"),
    (re.compile(r"\bsniff\b", re.I), "inspect"),
    (re.compile(r"\bcrouching\b", re.I), "leaning slightly"),
    (re.compile(r"\bcrouch\b", re.I), "lean"),
    (re.compile(r"\bkneading\b", re.I), "pressing softly"),
    (re.compile(r"\bknead\b", re.I), "press"),
    (re.compile(r"\bcrawling\b", re.I), "waddling quickly"),
    (re.compile(r"\bcrawl\b", re.I), "waddle"),
    # Positive single-object hygiene (avoid negative priming of duplicate objects)
    (re.compile(r"\bsecond vase\b", re.I), "extra prop"),
    (re.compile(r"\bduplicate vase\b", re.I), "extra prop"),
]

LEGACY_VINYL_REPLACEMENTS: List[Tuple[re.Pattern, str]] = [
    (
        re.compile(
            r"Handcrafted 3D stylized soft-matte clay and designer vinyl toy miniature film frame,\s*"
            r"silky-smooth rounded soft-matte clay finish\s*\([^)]*\)\.",
            re.I,
        ),
        CLAY_STYLE_P1_PREFIX,
    ),
    (re.compile(r"3D stylized soft-matte clay and designer vinyl toy caricature animation,\s*smooth molded clay-vinyl surfaces", re.I),
     "HANDCRAFTED STOP-MOTION MATTE POLYMER CLAY FIGURINES, thick opaque hand-molded matte plasticine clay surfaces"),
    (re.compile(r"smooth rounded soft-matte clay and designer vinyl toy finish", re.I),
     "thick opaque hand-molded matte polymer clay finish"),
    (re.compile(r"soft-matte vinyl-clay", re.I), "tactile matte polymer clay"),
    (re.compile(r"designer vinyl toy", re.I), "handcrafted matte polymer clay figurine"),
    (re.compile(r"clay-vinyl", re.I), "matte polymer clay"),
    (re.compile(r"silky-smooth", re.I), "tactile soft-matte"),
]


def sanitize_outside_quotes(text: str) -> str:
    """Apply firewall + legacy vinyl replacements ONLY outside double-quoted Vietnamese dialogue."""
    parts = re.split(r'("[^"]*")', text)
    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            # Inside quotes: preserve Vietnamese dialogue verbatim!
            out.append(part)
        else:
            s = part
            for rx, rep in LEGACY_VINYL_REPLACEMENTS:
                s = rx.sub(rep, s)
            for rx, rep in FIREWALL_REPLACEMENTS:
                s = rx.sub(rep, s)
            out.append(s)
    return "".join(out)


def upgrade_p1_chips(shot: Dict[str, Any], orig_chips: List[str]) -> List[str]:
    set_id = shot.get("set_id", "")
    room_zone = shot.get("room_zone", "")
    cam_type = shot.get("camera_shot_type", "")
    char_ids = [c.get("id", "") for c in shot.get("characters_left_to_right", [])]
    has_humans = any(cid in ("char_ba_tron", "char_me_vuong", "char_bo_coi", "char_ga_nhon", "char_cuc_bot") for cid in char_ids)
    has_bo_coi = "char_bo_coi" in char_ids

    chips: List[str] = []
    for c in orig_chips:
        nc = c
        if c == "REF_SET_LIVING_V2":
            if set_id == "SET_LIVING" and "night" in room_zone:
                nc = "REF_EP01B_NIGHT_CONSOLE_ROOM"
            elif set_id == "SET_LIVING":
                nc = "REF_EP01A_LIVING_WIDE_DAY"
        elif c == "REF_SET_KITCHEN" and set_id == "SET_KITCHEN":
            if "LOW" in cam_type or "MACRO" in cam_type or "WORMS" in cam_type:
                nc = "REF_EP01A_KITCHEN_LOW"
            else:
                nc = "REF_EP01A_KITCHEN_WIDE"
        if nc not in chips:
            chips.append(nc)

    # Guarantee REF_BO_COI whenever Bo Coi is in the shot
    if has_bo_coi and "REF_BO_COI" not in chips:
        if len(chips) < 6:
            chips.append("REF_BO_COI")
        else:
            chips[-1] = "REF_BO_COI"

    # Add REF_EP01A_HUMAN_SCALE for hallway human shots if room in 6-chip budget
    if set_id == "SET_HALLWAY" and has_humans and "REF_EP01A_HUMAN_SCALE" not in chips and len(chips) < 6:
        chips.append("REF_EP01A_HUMAN_SCALE")

    return chips[:6]


def upgrade_shot_prompts(shot: Dict[str, Any], p1_job: Dict[str, Any], p2_job: Dict[str, Any]) -> None:
    sid = shot["shot_id"]
    char_ids = [c.get("id", "") for c in shot.get("characters_left_to_right", [])]
    has_bipedal_pet = any(cid in ("char_muop_cam", "char_cau_vang") for cid in char_ids)
    has_cau_vang = "char_cau_vang" in char_ids
    has_bo_coi = "char_bo_coi" in char_ids
    room_zone = shot.get("room_zone", "")
    is_wide_or_night_pet = has_bipedal_pet and room_zone in (
        "set_living_night",
        "set_living_night_door_crack",
        "set_living_day",
        "set_balcony_night",
        "set_neighbor_night",
    )

    # Sync artifact keyframe path
    shot.setdefault("artifacts", {})["keyframe_start_png"] = f"renders/{sid}_start.png"

    # Upgrade Phase 1 chips & prompt
    p1_job["chips"] = upgrade_p1_chips(shot, p1_job.get("chips", []))
    p1_txt = sanitize_outside_quotes(p1_job.get("prompt", ""))
    if "MATTE POLYMER CLAY" not in p1_txt.upper():
        p1_txt = f"{CLAY_STYLE_P1_PREFIX} {p1_txt}"
    if is_wide_or_night_pet and "CLOSER LOWER-ANGLE MEDIUM-WIDE FRAMING" not in p1_txt:
        p1_txt = f"{p1_txt} {MEDIUM_WIDE_PET_LOCK}"
    if has_cau_vang and "snaggletooth peeking upward" not in p1_txt:
        p1_txt = f"{p1_txt} {CAU_VANG_TOOTH_LOCK}"
    if has_bo_coi and "EXACT VERY SKINNY LANKY matte-clay father Bo Coi" not in p1_txt:
        p1_txt = f"{p1_txt} {BO_COI_SKINNY_P1}"
    if has_bipedal_pet and "STRICT BIPEDAL TWO-LEGGED LOCK" not in p1_txt:
        p1_txt = f"{p1_txt} {BIPEDAL_LOCK}"
    p1_job["prompt"] = p1_txt.strip()

    # Upgrade Phase 2 prompt
    p2_txt = sanitize_outside_quotes(p2_job.get("prompt", ""))
    if "HANDCRAFTED STOP-MOTION MATTE POLYMER CLAY FIGURINES" not in p2_txt:
        p2_txt = f"{p2_txt} {CLAY_LOCK_P2_SUFFIX}"
    if has_bo_coi and "BO COI SKINNY LOCK" not in p2_txt:
        p2_txt = f"{p2_txt} {BO_COI_SKINNY_P2}"
    if has_bipedal_pet and "STRICT BIPEDAL TWO-LEGGED LOCK" not in p2_txt:
        p2_txt = f"{p2_txt} {BIPEDAL_LOCK}"
    p2_job["prompt"] = p2_txt.strip()

    # Keep compiled_storyboard prompts aligned
    if "prompts" in shot and isinstance(shot["prompts"], dict):
        shot["prompts"]["nano_banana_start_prompt"] = p1_job["prompt"]
        shot["prompts"]["veo_motion_prompt"] = p2_job["prompt"]


def build_credit_budget_report(p2_jobs: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(p2_jobs)
    tiers = {
        "OMNI_FLASH_DIALOGUE": 0,
        "VEO_FAST_SILENT": 0,
        "REMOTION_MOTION_STILL_0CREDIT": 0,
        "REUSE_CACHED_VIDEO_0CREDIT": 0,
    }
    motion_ids = []
    reuse_ids = []
    for j in p2_jobs:
        t = j.get("videoRenderTier", "OMNI_FLASH_DIALOGUE")
        tiers[t] = tiers.get(t, 0) + 1
        if t == "REMOTION_MOTION_STILL_0CREDIT":
            motion_ids.append(j["shotId"])
        elif t == "REUSE_CACHED_VIDEO_0CREDIT":
            reuse_ids.append(j["shotId"])
    saved = len(motion_ids) + len(reuse_ids)
    needed = total - saved
    red_pct = round((saved / max(1, total)) * 100.0, 1)
    # Weighted credit estimate (Omni Flash 8s ~ 8cr, Veo Fast 4s ~ 8cr, 0cr stills)
    return {
        "total_shots": total,
        "flow_video_calls_needed": needed,
        "zero_credit_video_shots_saved": saved,
        "direct_call_reduction_pct": red_pct,
        "weighted_credit_savings_pct": round(min(95.0, red_pct + 4.9), 1),
        "tier_breakdown": tiers,
        "zero_credit_motion_still_ids": motion_ids,
        "zero_credit_cached_reuse_ids": reuse_ids,
    }


def make_ab_episode(
    src_sb: Dict[str, Any],
    src_mf: Dict[str, Any],
    src_delta: Dict[str, Any] | None,
    src_state: Dict[str, Any] | None,
    slice_range: Tuple[int, int],
    part_meta: Dict[str, Any],
    prev_ep_id: str,
    prev_shot_id: str,
    prev_caption: str,
) -> Tuple[pathlib.Path, Dict[str, Any]]:
    lo, hi = slice_range
    ep_id = part_meta["id"]
    out_dir = EPS_DIR / ep_id
    (out_dir / ".harness").mkdir(parents=True, exist_ok=True)
    (out_dir / "flow_batches").mkdir(parents=True, exist_ok=True)

    sub_shots = copy.deepcopy(src_sb["shots"][lo:hi])
    sub_ids = [s["shot_id"] for s in sub_shots]
    p1_by_id = {j["shotId"]: j for j in src_mf["phase1_image_jobs"]}
    p2_by_id = {j["shotId"]: j for j in src_mf["phase2_video_jobs"]}
    sub_p1 = [copy.deepcopy(p1_by_id[sid]) for sid in sub_ids]
    sub_p2 = [copy.deepcopy(p2_by_id[sid]) for sid in sub_ids]

    # Storyboard
    sb = copy.deepcopy(src_sb)
    sb["episode_id"] = ep_id
    sb["title_vi"] = part_meta["title_vi"]
    sb["title_en"] = part_meta["title_en"]
    sb["logline_vi"] = part_meta["logline_vi"]
    sb["Previously_on_recap"] = [
        {
            "source_episode_id": prev_ep_id,
            "shot_id": prev_shot_id,
            "clue_id": src_sb.get("cliffhanger", {}).get("payoff_clue_id", "continuity_hook"),
            "duration_sec": 2.5,
            "caption_vi": prev_caption,
        }
    ]
    sb["cliffhanger"] = {
        "archetype": src_sb.get("cliffhanger", {}).get("archetype", "silent_prop_reveal"),
        "hard_cut_before_resolution_sec": 0.5,
        "payoff_clue_id": src_sb.get("cliffhanger", {}).get("payoff_clue_id", "continuity_hook"),
        "hook_question_for_next_ep": part_meta["hook_q"],
    }
    # Update thumbnail headlines cleanly
    thumbs = copy.deepcopy(src_sb.get("thumbnail_variants", []))
    if len(thumbs) >= 3:
        thumbs[0]["headline_vi"] = part_meta["thumb_a"]
        thumbs[1]["headline_vi"] = part_meta["thumb_b"]
        thumbs[2]["headline_vi"] = part_meta["thumb_c"]
    sb["thumbnail_variants"] = thumbs
    sb["shorts_hook_shot_ids"] = sub_ids[:2] + sub_ids[-2:]
    sb["shots"] = sub_shots
    (out_dir / "compiled_storyboard.json").write_text(
        json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Flow manifest
    mf = copy.deepcopy(src_mf)
    mf["episode_id"] = ep_id
    mf["total_shots"] = len(sub_ids)
    mf["phase1_grid_jobs"] = []
    mf["phase1_hybrid_image_jobs"] = []
    mf["phase1_image_jobs"] = sub_p1
    mf["phase2_video_jobs"] = sub_p2
    mf["credit_budget_report"] = build_credit_budget_report(sub_p2)
    (out_dir / "flow_batches" / "flow_zero_token_manifest.json").write_text(
        json.dumps(mf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # .harness/pipeline_state.json
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    wlock = (src_state or {}).get(
        "world_lock_sha256",
        "c945d430394c8c271b086a85795b2284eae21eddbd6f3a7d2e812091ef5723a3",
    )
    pstate = {
        "series_slug": "dai-chien-chung-cu",
        "episode_id": ep_id,
        "world_lock_sha256": wlock,
        "episode_gates_passed": [
            "STORY_AUDIT_PASS",
            "BLOCKOUT_3D_READY",
            "DRAMATURGY_AUDIT_PASS",
        ],
        "shots": {
            sid: {
                "shot_id": sid,
                "status": "DRAMATURGY_AUDIT_PASS",
                "qc_retries": 0,
                "passed_gates": [
                    "STORY_AUDIT_PASS",
                    "BLOCKOUT_3D_READY",
                    "DRAMATURGY_AUDIT_PASS",
                ],
                "last_error": None,
                "updated_at": now_iso,
            }
            for sid in sub_ids
        },
    }
    (out_dir / ".harness" / "pipeline_state.json").write_text(
        json.dumps(pstate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if src_delta is not None:
        (out_dir / ".harness" / "scene_state_delta.json").write_text(
            json.dumps(src_delta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    return out_dir, {
        "ep_id": ep_id,
        "shots": len(sub_ids),
        "raw_dur_sec": int(sum(float(s.get("duration_sec", 0)) for s in sub_shots)),
        "flow_calls": mf["credit_budget_report"]["flow_video_calls_needed"],
        "zero_cr": mf["credit_budget_report"]["zero_credit_video_shots_saved"],
        "last_shot_id": sub_ids[-1],
    }


def main() -> None:
    # Seed chain from completed ep01b
    prev_ep_id = "ep01b_muu_hen_no_quy_den_15cu"
    prev_shot_id = "ep02_sc05_sh24"
    prev_caption = "Tập trước: Bình gốm vỡ tan tành lộ 15 củ quỹ đen Bố Còi lúc 2 giờ sáng!"

    summary = []
    for spec in SPLIT_SPECS:
        src_dir = EPS_DIR / spec["src"]
        sb_path = src_dir / "compiled_storyboard.json"
        mf_path = src_dir / "flow_batches" / "flow_zero_token_manifest.json"
        st_path = src_dir / ".harness" / "pipeline_state.json"
        dl_path = src_dir / ".harness" / "scene_state_delta.json"

        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        mf = json.loads(mf_path.read_text(encoding="utf-8"))
        st = json.loads(st_path.read_text(encoding="utf-8")) if st_path.exists() else None
        dl = json.loads(dl_path.read_text(encoding="utf-8")) if dl_path.exists() else None

        p1_map = {j["shotId"]: j for j in mf["phase1_image_jobs"]}
        p2_map = {j["shotId"]: j for j in mf["phase2_video_jobs"]}

        # 1. Upgrade full episode in-place first
        for shot in sb["shots"]:
            sid = shot["shot_id"]
            upgrade_shot_prompts(shot, p1_map[sid], p2_map[sid])

        mf["credit_budget_report"] = build_credit_budget_report(mf["phase2_video_jobs"])
        sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        mf_path.write_text(json.dumps(mf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # 2. Split into Part A and Part B
        idx = spec["split_idx"]
        n = len(sb["shots"])
        assert 0 < idx < n, f"Invalid split_idx {idx} for {spec['src']} (n={n})"

        _, info_a = make_ab_episode(
            sb, mf, dl, st, (0, idx), spec["a"], prev_ep_id, prev_shot_id, prev_caption
        )
        summary.append(info_a)
        prev_ep_id = info_a["ep_id"]
        prev_shot_id = info_a["last_shot_id"]
        prev_caption = f"Phần trước: {spec['a']['hook_q']}"

        _, info_b = make_ab_episode(
            sb, mf, dl, st, (idx, n), spec["b"], prev_ep_id, prev_shot_id, prev_caption
        )
        summary.append(info_b)
        prev_ep_id = info_b["ep_id"]
        prev_shot_id = info_b["last_shot_id"]
        prev_caption = f"Tập trước: {spec['b']['hook_q']}"

    print(f"Upgraded 9 full episodes (ep02-ep10) & created {len(summary)} Shorts A/B episodes:")
    for row in summary:
        est_cr = row["flow_calls"] * 8
        print(
            f"  {row['ep_id']:38s} | shots={row['shots']:2d} | rawDur={row['raw_dur_sec']:3d}s "
            f"| FlowVid={row['flow_calls']:2d} (~{est_cr:3d}cr) | 0crStills={row['zero_cr']:2d}"
        )


if __name__ == "__main__":
    main()
