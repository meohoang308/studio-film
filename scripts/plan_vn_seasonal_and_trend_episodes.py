"""
Skill 01b — Vietnamese Seasonal, Holiday & Facebook Trend Episode Planner
(`scripts/plan_vn_seasonal_and_trend_episodes.py`).

Implements the Vietnamese DATES calendar (16 Solar + Lunar moments), Live Facebook Vietnam
4-Gate Trend-Jacking Evaluator (FIT -> SAFETY -> TIMING -> VISUAL/VOICE LOCK), locked-room
1-2 portable seasonal prop constraints, `content_dedup_ledger.json` room-rotation awareness,
and Skill 06b Facebook Reels caption + 3-hashtag linting for both `nhat-ky-bo-bim` and
`dai-chien-chung-cu`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.table import Table

from scripts.export_multiplatform_viral_pack import (
    FB_BANNED_SPAM_HASHTAGS,
    FB_ENGAGEMENT_BAIT_RE,
    _truncate_clean,
    lint_fb_reels_copy,
)
from scripts.media_utils import get_series_dir, load_studio_config

console = Console()

# Solar-mapped Vietnamese Lunar holiday dates (2026-2028)
LUNAR_DATE_TABLE: Dict[str, List[Tuple[int, int, int]]] = {
    "ong_cong_ong_tao": [(2026, 2, 10), (2027, 1, 30), (2028, 1, 19)],
    "tet_nguyen_dan": [(2026, 2, 17), (2027, 2, 6), (2028, 1, 26)],
    "gio_to_30_4_1_5": [(2026, 4, 30), (2027, 4, 30), (2028, 4, 30)],
    "trung_thu": [(2026, 9, 25), (2027, 9, 15), (2028, 10, 3)],
}

HOLIDAY_CATALOG: List[Dict[str, Any]] = [
    {
        "slug": "noel",
        "name_vi": "Noel / Giáng Sinh (24–25/12)",
        "tier": "S",
        "lead_days": 14,
        "solar_mmdd": (12, 25),
        "seasonal_hashtag": "#NoelCungBe",
        "insight_vi": "Đêm Noel đẩy xe dạo phố đèn lung linh chụp ảnh (hoặc hóa Ông già Noel ở nhà) -> bé tỉnh bơ giật râu giả/bờm tuần lộc bóc mẽ bố trong 1 giây.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_FESTIVE_PROMENADE", "night"), ("SET_LIVING_PLAYMAT", "night")],
            "cast": ["@BoMinh", "@BeDau", "@MeLinh"],
            "props": ["compact baby stroller parked along festive lit street promenade (or 45cm mini pine tree indoors)", "lightweight clip-on reindeer headband and fluffy cotton fake beard on dad"],
            "title_vi": "Đêm Noel Bố Hóa Ông Già Noel Dạo Phố Bị Con Giật Râu Bóc Mẽ",
            "hook_banner": "ĐÊM NOEL DẠO PHỐ ĐÈN LUNG LINH · BÉ GIẬT RÂU BÓC MẼ BỐ!",
            "caption_vi": "Đêm Noel hì hục đeo bờm tuần lộc râu bông dạo phố tạo bất ngờ, ai ngờ Bé Đậu giật phăng râu bố 🎄😂",
            "caption_line2": "Ông bố nào ở nhà cũng từng diễn sâu thế này 😅",
            "pinned_comment": "Đêm Noel nhà cô chú cho bé ra phố dạo chơi hay ở nhà ấm cúng giống nhà Bố Minh ạ? 🎄😂",
            "beats": [
                "SH01 (5s Hook): Dạo phố đi bộ đèn Noel lung linh (SET_OUTDOOR_FESTIVE_PROMENADE), @BoMinh cúi cạnh xe đẩy gắn râu bông thì thầm 'Hô hô, quà Noel của con đây!'; @BeDau nhìn chằm chằm nghi ngờ.",
                "SH02 (4s Silent): @BeDau ngồi trên xe đẩy chớp mắt chậm 0.5s, liếc từ bộ râu bông xuống bàn tay quen thuộc của bố đầy phán xét.",
                "SH03 (5s Confront): @BoMinh cười ngượng hạ giọng 'Ơ... ông già Noel thật mà!' cố giữ râu lại.",
                "SH04 (5s Payoff): @BeDau thò tay mũm mĩm giật thẳng bộ râu bông xuống rồi quay sang @MeLinh cười khoe 2 răng sữa siêu tỉnh; cắt dứt 0.5s!",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@MuopCam", "@CauVang", "@XamDaiCa"],
            "props": ["small 45cm tabletop Christmas tree near balcony door", "tiny red ribbon"],
            "title_vi": "Đại Chiến Cây Thông Noel Mini Căn Hộ 802",
            "caption_vi": "😂 Cây thông Noel 802 vừa dựng — Mướp Cam tự phong quý tộc bị Cậu Vàng khen như rau mùi!",
            "pinned_comment": "📌 Tập Noel căn hộ 802: bạn theo phe Mướp Cam sang chảnh hay Cậu Vàng thật thà?",
            "beats": [
                "Mướp Cam diện nơ đỏ đứng cạnh cây thông mini tuyên bố chuẩn quý tộc châu Âu.",
                "Cậu Vàng khen thật thà: 'Cây rau mùi này bác để dành nấu nồi canh rằm à?' làm Mướp Cam nghẹn họng.",
                "Xám Đại Ca đẩy kính râm trên kệ gỗ chốt điểm lạnh tanh trước khi Mướp Cam trượt chân làm rơi quả châu nhựa.",
            ],
        },
    },
    {
        "slug": "tet_duong",
        "name_vi": "Tết Dương Lịch (01/01)",
        "tier": "S",
        "lead_days": 10,
        "solar_mmdd": (1, 1),
        "seasonal_hashtag": "#TetDuongLich",
        "insight_vi": "Hô hào thức đón giao thừa lãng mạn -> mới 21h45 hai bố con đã sập nguồn ngủ gật đồng bộ.",
        "nkbb": {
            "rooms": [("SET_BEDROOM_CRIB", "night"), ("SET_LIVING_PLAYMAT", "night")],
            "cast": ["@BoMinh", "@BeDau", "@ThuCungMochi", "@MeLinh"],
            "props": ["small bedside digital clock showing 21:45", "tiny folded paper party hat on nightstand"],
            "title_vi": "Hẹn Thức Đón Năm Mới Và Pha Sập Nguồn Lúc 21h45",
            "hook_banner": "HẸN THỨC ĐÓN GIAO THỪA · 21H45 HAI BỐ CON SẬP NGUỒN!",
            "caption_vi": "Hẹn vợ thức đếm ngược giao thừa, mới 21h45 mở cửa thấy hai bố con ngáy đều 😂🎆",
            "caption_line2": "Nhà có con nhỏ đón năm mới toàn thế này 😅",
            "pinned_comment": "Tối Tết Dương nhà cô chú thức được tới mấy giờ hay 10 giờ đã ngủ khò giống hai bố con nhà Đậu ạ? 😂",
            "beats": [
                "SH01 (5s Hook): @MeLinh bước vào phòng ngủ thấy @BoMinh dựa thành giường ngủ gật, @BeDau trong cũi cũng nghiêng đầu y hệt góc 15 độ.",
                "SH02 (4s Silent): Cận mặt @BeDau má bánh bao tì nhẹ ngủ ngon lành bên @ThuCungMochi cũng cuộn tròn nhắm tịt mắt.",
                "SH03 (5s Confront): @MeLinh khẽ nói 'Bảo thức xem pháo hoa cơ mà?' làm @BoMinh giật mình mở nửa mắt.",
                "SH04 (5s Payoff): @BoMinh cố mở mắt 'Anh đang nhắm mắt nghe thời sự' rồi gục xuống tiếp cùng nhịp thở với @BeDau.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@MeVuong", "@XamDaiCa"],
            "props": ["small desk calendar on dining table", "folded receipt slip"],
            "title_vi": "Lời Thề Tiết Kiệm Đầu Năm Của Bố Còi",
            "caption_vi": "😂 Bố Còi thề đầu năm không giấu quỹ đen — Xám Đại Ca khui đúng hóa đơn gầm ghế!",
            "pinned_comment": "📌 Đầu năm mới bạn chấm độ thành khẩn của Bố Còi mấy điểm?",
            "beats": [
                "Bố Còi tuyên thệ năm mới minh bạch tài chính 100% trước Mẹ Vuông.",
                "Xám Đại Ca nhẹ nhàng đẩy tờ biên lai cọc ghế massage từ gầm sofa trượt ra giữa sàn gỗ.",
            ],
        },
    },
    {
        "slug": "ong_cong_ong_tao",
        "name_vi": "Ông Công Ông Táo (23 Tháng Chạp ÂL)",
        "tier": "S",
        "lead_days": 10,
        "lunar_key": "ong_cong_ong_tao",
        "seasonal_hashtag": "#OngCongOngTao",
        "insight_vi": "Mẹ dặn bố trông con tránh đụng đồ lễ -> bố lén ăn thử xôi/trái cây trước bị con chỉ điểm.",
        "nkbb": {
            "rooms": [("SET_KITCHEN_HIGHCHAIR", "day")],
            "cast": ["@BoMinh", "@BeDau", "@BaMai"],
            "props": ["small plate of red sticky rice (xôi gấc) on oak dining table", "tiny bowl of mandarin oranges"],
            "title_vi": "Bố Canh Bếp Ngày 23 Tháng Chạp Bị Cháu Báo Cáo Bà Nội",
            "hook_banner": "NHỜ BỐ CANH ĐĨA XÔI 23 THÁNG CHẠP · CON BÁO CÁO NGAY!",
            "caption_vi": "Nhờ bố trông bếp ngày Ông Táo, vừa bốc thử miếng xôi cái bị thanh niên 9 tháng tố ngay 😂🍊",
            "caption_line2": "Đồng minh nhí chưa bao giờ giữ bí mật quá 3 giây 😅",
            "pinned_comment": "Ngày 23 tháng Chạp nhà cô chú đã dọn bếp xong chưa hay cũng bận canh đồ lễ giống nhà Đậu ạ? 😂",
            "beats": [
                "SH01 (5s Hook): @BoMinh đứng cạnh ghế ăn dặm lén bốc một hạt xôi gấc dặn @BeDau 'Suỵt, bố thử xem dẻo chưa thôi.'",
                "SH02 (4s Silent): @BeDau ngồi ghế ăn dặm nhìn chằm chằm đầu ngón tay đỏ màu gấc của bố rồi chớp mắt nghiêm túc.",
                "SH03 (5s Confront): @BaMai bước vào bếp hỏi 'Ơ ai bốc mất góc đĩa xôi?' khiến @BoMinh giấu tay sau lưng.",
                "SH04 (5s Payoff): @BeDau giơ tay chỉ thẳng vào tay giấu sau lưng của bố rồi cười híp mắt khoe 2 răng sữa.",
            ],
        },
        "dccc": {
            "rooms": ["SET_KITCHEN"],
            "cast": ["@BaTron", "@MuopCam", "@CauVang"],
            "props": ["small fruit tray on oak dining table"],
            "title_vi": "Mướp Cam Kiểm Duyệt Mâm Cúng 23 Tháng Chạp",
            "caption_vi": "😂 Mướp Cam đòi kiểm duyệt mâm lễ 23 tháng Chạp — Cậu Vàng báo cáo nguyên văn cho Bà Tròn!",
            "pinned_comment": "📌 Táo Quân căn hộ 802 năm nay có ghi sổ Mướp Cam không cả nhà?",
            "beats": [
                "Mướp Cam rình đĩa hoa quả trên bàn ăn bảo là 'kiểm tra phong thủy cho Bà Tròn'.",
                "Cậu Vàng thật thà thuật lại đúng lúc Bà Tròn mở cửa bếp.",
            ],
        },
    },
    {
        "slug": "tet_nguyen_dan",
        "name_vi": "Tết Nguyên Đán (Du Xuân & Mùng 1–3 ÂL)",
        "tier": "S",
        "lead_days": 14,
        "lunar_key": "tet_nguyen_dan",
        "seasonal_hashtag": "#TetGiaDinh",
        "insight_vi": "Mùng 1 du xuân công viên nắng đẹp: bố gạ 'đưa bố giữ hộ tiền lì xì cho đỡ rơi' -> bé ôm chặt lì xì đưa thẳng cho mẹ.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_PARK_LAWN", "day"), ("SET_LIVING_PLAYMAT", "day"), ("SET_OUTDOOR_SUPERMARKET_CART", "day")],
            "cast": ["@BoMinh", "@BeDau", "@MeLinh", "@BaMai"],
            "props": ["3 bright red Vietnamese lucky money envelopes (bao lì xì)", "compact folding baby stroller beside park bench"],
            "title_vi": "Du Xuân Mùng 1: Bố Xin Giữ Hộ Lì Xì Và Pha Quay Xe Của Bé Đậu",
            "hook_banner": "DU XUÂN MÙNG 1 · BỐ XIN GIỮ HỘ LÌ XÌ BỊ BÉ TỪ CHỐI PHŨ!",
            "caption_vi": "Du xuân công viên Mùng 1, bố vừa gạ 'đưa bố giữ hộ lì xì' là Bé Đậu đưa thẳng cho mẹ luôn 🧧😂",
            "caption_line2": "Tết nhà ai cũng có màn thương lượng lì xì này 😅",
            "pinned_comment": "Mùng 1 năm nay cô chú cho bé đi du xuân ở đâu và có thuộc phe 'giữ hộ tiền lì xì' không ạ? 🧧😂",
            "beats": [
                "SH01 (5s Hook): Du xuân công viên nắng đẹp (SET_OUTDOOR_PARK_LAWN), @BaMai dúi bao lì xì đỏ cho @BeDau trên ghế đá; @BoMinh chìa tay 'Đưa bố giữ hộ cho đỡ rơi.'",
                "SH02 (4s Silent): @BeDau nhìn phong bao đỏ rồi ngước nhìn bố, chớp mắt chậm 0.5s đầy cảnh giác.",
                "SH03 (5s Confront): @BoMinh hạ giọng thuyết phục 'Bố cất hộ con thật mà!' với nụ cười cầu hòa.",
                "SH04 (5s Payoff): @BeDau ôm chặt bao lì xì né tay bố rồi vươn hai tay mũm mĩm đưa thẳng cho @MeLinh; @BoMinh đứng hình.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BaTron", "@MuopCam", "@CauVang", "@XamDaiCa"],
            "props": ["red lucky money envelopes", "small peach blossom branch"],
            "title_vi": "Du Xuân & Phát Lì Xì Mùng 1 Căn Hộ 802",
            "caption_vi": "😂 Mùng 1 du xuân nhà 802: Mướp Cam đòi đổi lì xì lấy 10 gói súp thưởng bị Xám Đại Ca chốt hạ!",
            "pinned_comment": "📌 Đầu xuân căn hộ 802: bạn chúc Cậu Vàng hay Mướp Cam nhiều lì xì hơn?",
            "beats": [
                "Bà Tròn mừng tuổi đầu năm cho cả đàn thú cưng trước khi xuống sân chung cư du xuân.",
                "Mướp Cam chê bao lì xì nhẹ, đòi đổi sang súp thưởng nhập khẩu.",
                "Cậu Vàng nâng niu bao lì xì đỏ làm Mướp Cam tự quê, Xám Đại Ca chấm điểm lạnh tanh.",
            ],
        },
    },
    {
        "slug": "valentine_co_con",
        "name_vi": "Valentine Nhà Có Con Nhỏ (14/02)",
        "tier": "B",
        "lead_days": 5,
        "solar_mmdd": (2, 14),
        "seasonal_hashtag": "#ValentineGiaDinh",
        "insight_vi": "Bố chuẩn bị hộp quà nhỏ lãng mạn cho vợ -> 2 chị em xông tới xí phần sạch trơn trong 3 giây.",
        "nkbb": {
            "rooms": [("SET_KITCHEN_HIGHCHAIR", "day"), ("SET_LIVING_PLAYMAT", "night")],
            "cast": ["@BoMinh", "@MeLinh", "@ChiKem", "@BeDau"],
            "props": ["single red rose stem", "small ribboned pastry gift box on oak dining table"],
            "title_vi": "Valentine Nhà Có Con Nhỏ: Quà Của Mẹ Thành Bữa Tiệc Của Con",
            "hook_banner": "VALENTINE TẶNG QUÀ VỢ · HAI ĐỨA CON XÍ PHẦN SẠCH TRƠN!",
            "caption_vi": "Bố bày trò lãng mạn 14/2 tặng mẹ, vừa đặt hộp bánh xuống thì hai nhóc chốt đơn trước 😂🌹",
            "caption_line2": "Lãng mạn phiên bản bỉm sữa chỉ kéo dài đúng 3 giây 😅",
            "pinned_comment": "14/2 nhà có con nhỏ của cô chú có thành 'tiệc gia đình' giống nhà Bố Minh không ạ? 😂",
            "beats": [
                "SH01 (5s Hook): @BoMinh đưa bông hồng và hộp bánh nhỏ cho @MeLinh nói khẽ 'Chúc mừng Valentine mẹ Đậu.'",
                "SH02 (4s Silent): @BeDau trong ghế ăn dặm khóa ánh mắt như tia laser thẳng vào hộp bánh nơ đỏ.",
                "SH03 (5s Confront): @ChiKem chống nạnh hỏi ngây thơ 'Ơ không có phần hai chị em à?'",
                "SH04 (5s Payoff): @MeLinh cười tít mắt mở hộp chia ngay cho hai con, @BoMinh đứng nhìn hộp trống trơn đầy bất lực.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@MeVuong", "@MuopCam"],
            "props": ["small wrapped flower stem with price sticker"],
            "title_vi": "Bông Hoa 14/2 Quên Bóc Tem Giá Của Bố Còi",
            "caption_vi": "😂 Bố Còi tặng hoa 14/2 lãng mạn cực mạnh — Mướp Cam soi ra ngay cái tem giá dưới cuống!",
            "pinned_comment": "📌 Pha tặng quà 14/2 của Bố Còi đáng thương hay đáng trách cả nhà?",
            "beats": [
                "Bố Còi tặng hoa Mẹ Vuông đầy tự hào, Mướp Cam nhảy tới ngửi rồi chỉ đúng tem giá giảm 50%.",
            ],
        },
    },
    {
        "slug": "mua_nom_mien_bac",
        "name_vi": "Mùa Nồm Ẩm Miền Bắc (Tháng 2–3)",
        "tier": "B",
        "lead_days": 4,
        "solar_mmdd": (2, 20),
        "seasonal_hashtag": "#MuaNomMienBac",
        "insight_vi": "Đặc sản nồm ẩm miền Bắc: quần áo phơi 5 ngày chưa khô, bố hì hục hong tất cho con còn con ném ngay sang góc khác.",
        "nkbb": {
            "rooms": [("SET_LIVING_PLAYMAT", "day"), ("SET_BEDROOM_CRIB", "day")],
            "cast": ["@BoMinh", "@BeDau", "@ThuCungMochi"],
            "props": ["pile of 6 tiny pastel baby socks", "small handheld unplugged hair dryer prop on playmat"],
            "title_vi": "Mùa Nồm Miền Bắc: Bố Sấy Tất 15 Phút, Con Ném Loạn Trong 2 Giây",
            "hook_banner": "TRỜI NỒM BỐ SẤY TỪNG ĐÔI TẤT · CON PHÁ ĐẢO TRONG 2 GIÂY!",
            "caption_vi": "Mùa nồm miền Bắc bố hì hục hong khô từng chiếc tất, vừa xếp gọn thì Bé Đậu dọn lại hộ 😂🧦",
            "caption_line2": "Miền Bắc mùa này nhà nào cũng chung cảnh ngộ 😅",
            "pinned_comment": "Chỗ cô chú đã tới mùa nồm phơi quần áo 4 ngày chưa khô giống nhà Bố Minh chưa ạ? 😂",
            "beats": [
                "SH01 (5s Hook): @BoMinh ngồi thảm xốp cẩn thận xếp từng chiếc tất em bé khô ráo nói 'Xong rồi, thơm tho khô ráo!'",
                "SH02 (4s Silent): @BeDau nhìn hàng tất ngay ngắn với đôi mắt tròn long lanh đầy ý đồ.",
                "SH03 (5s Confront): @BoMinh vội giơ tay 'Ấy khoan, bố sấy mãi mới khô!'",
                "SH04 (5s Payoff): @BeDau hất tung cả chồng tất bay lên lưng @ThuCungMochi đang nằm cam chịu rồi cười khoe 2 răng sữa.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@MuopCam", "@CauVang", "@XamDaiCa"],
            "props": ["folded micro-fiber floor towel near balcony glass door"],
            "title_vi": "Sàn Gỗ 802 Đổ Mồ Hôi Mùa Nồm",
            "caption_vi": "😂 Trời nồm sàn trơn — Mướp Cam đi dáng quý tộc trượt thẳng vào bát hạt của Cậu Vàng!",
            "pinned_comment": "📌 Mùa nồm miền Bắc ở chung cư 802 đúng là không chừa một ai!",
            "beats": [
                "Mướp Cam chê Cậu Vàng đi lạch bạch rồi tự trượt sàn nồm va trúng gối sofa.",
            ],
        },
    },
    {
        "slug": "quoc_te_phu_nu_8_3",
        "name_vi": "Quốc Tế Phụ Nữ 8/3 (08/03)",
        "tier": "A",
        "lead_days": 7,
        "solar_mmdd": (3, 8),
        "seasonal_hashtag": "#Mung8Thang3",
        "insight_vi": "Bố tuyên bố 8/3 lo hết việc chăm con cho mẹ nghỉ -> 3 phút sau hỏi 'khăn đâu em?' dù khăn nằm ngay trước mặt.",
        "nkbb": {
            "rooms": [("SET_BEDROOM_CRIB", "day"), ("SET_LIVING_PLAYMAT", "day")],
            "cast": ["@BoMinh", "@MeLinh", "@BeDau"],
            "props": ["folded white muslin cloth right next to dad's knee", "pastel baby wipes pack"],
            "title_vi": "8/3 Bố Nhận Trông Con Cho Mẹ Nghỉ Và Pha Tìm Đồ Cực Hài",
            "hook_banner": "8/3 BỐ LO HẾT CHO MẸ NGHỈ · 3 PHÚT SAU ĐÃ GỌI CẦU CỨU!",
            "caption_vi": "8/3 bố tuyên bố cân tất việc chăm con, 3 phút sau gọi vợ tìm khăn nằm ngay đầu gối 😂💐",
            "caption_line2": "Gửi nhẹ cho ông chồng hay hỏi 'đồ đâu rồi em?' 😅",
            "pinned_comment": "Chồng nhà các mẹ có bệnh 'nhìn bằng miệng' cứ hỏi vợ dù đồ ngay trước mặt giống Bố Minh không ạ? 😂",
            "beats": [
                "SH01 (5s Hook): @BoMinh vỗ ngực tự tin 'Hôm nay 8/3 em cứ nghỉ đi!' bên cũi @BeDau.",
                "SH02 (4s Silent): @BoMinh ngó trái ngó phải tìm khăn xô đầy căng thẳng trong khi chiếc khăn nằm lù lù sát đùi bố.",
                "SH03 (5s Confront): @BoMinh quay đầu gọi nhỏ 'Vợ ơi, khăn xô đâu rồi?'",
                "SH04 (5s Payoff): @BeDau mặt tỉnh bơ nhặt đúng chiếc khăn ngay sát đầu gối bố đưa lên; @MeLinh đứng tựa cửa che miệng nhịn cười.",
            ],
        },
        "dccc": {
            "rooms": ["SET_KITCHEN"],
            "cast": ["@BoCoi", "@MeVuong", "@BaTron"],
            "props": ["apron draped over chair", "small breakfast tray"],
            "title_vi": "Bữa Sáng 8/3 Đầy Bất Ngờ Của Bố Còi",
            "caption_vi": "😂 Bố Còi vào bếp 8/3 tri ân vợ và mẹ — cả 3 con thú cưng đồng loạt đứng hình nhìn lọ muối!",
            "pinned_comment": "📌 Bữa sáng 8/3 của Bố Còi được mấy điểm nỗ lực cả nhà ơi?",
            "beats": [
                "Bố Còi trổ tài nấu phở 8/3, suýt bỏ nhầm đường thay muối khiến Cậu Vàng phải ra hiệu cứu nguy.",
            ],
        },
    },
    {
        "slug": "gio_to_30_4_1_5",
        "name_vi": "Nghỉ Lễ 30/4 – 1/5 & Giỗ Tổ (Đi Chơi Ngoài Trời)",
        "tier": "A",
        "lead_days": 7,
        "lunar_key": "gio_to_30_4_1_5",
        "seasonal_hashtag": "#NghiLe30Thang4",
        "insight_vi": "Nghỉ lễ ra quán cà phê sân vườn xanh mát đổi gió -> bố định chụp 1 kiểu ảnh chill thì thành giá treo túi bỉm & bình sữa.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_CAFE_GARDEN", "day"), ("SET_OUTDOOR_PARK_LAWN", "day"), ("SET_LIVING_PLAYMAT", "day")],
            "cast": ["@BoMinh", "@MeLinh", "@ChiKem", "@BeDau"],
            "props": ["two condensation-beaded iced milk-coffee glasses on 68cm cafe table", "canvas diaper bag and sunglasses on dad"],
            "title_vi": "Nghỉ Lễ 30/4 Ra Quán Cà Phê Sân Vườn: Bố Thành Giá Treo Túi Bỉm",
            "hook_banner": "NGHỈ LỄ RA CÀ PHÊ SÂN VƯỜN · BỐ THÀNH GIÁ TREO ĐỒ BỈM SỮA!",
            "caption_vi": "Nghỉ lễ 30/4 ra quán cà phê sân vườn đổi gió, bố chưa kịp tạo dáng chill đã ôm kín túi bỉm 😂☕",
            "caption_line2": "Đi chơi lễ nhà có con nhỏ đúng chất vui hết nấc 😅",
            "pinned_comment": "Nghỉ lễ 30/4 nhà cô chú đi chơi xa hay lượn cà phê sân vườn công viên gần nhà giống nhà Đậu ạ? 😂☕",
            "beats": [
                "SH01 (5s Hook): Tại quán cà phê sân vườn xanh mát (SET_OUTDOOR_CAFE_GARDEN), @BoMinh đeo kính râm nhấp ngụm cà phê nói 'Cuối cùng cũng được thư giãn!'",
                "SH02 (4s Silent): @BeDau trên xe đẩy nhìn chằm chằm ly cà phê sữa đá lạnh rồi vươn tay đòi vồ.",
                "SH03 (5s Confront): @ChiKem nhanh tay đặt luôn bình sữa, mũ vải và túi bỉm lên tay bố bảo 'Bố cầm hộ hai chị em!'",
                "SH04 (5s Payoff): @BoMinh ngồi cứng đơ hai tay ôm kín đồ của con trong khi @MeLinh che miệng cười chụp ảnh kỷ niệm.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@GaNhon", "@CauVang", "@XamDaiCa"],
            "props": ["sunglasses on Ga Nhon", "instant noodle cup"],
            "title_vi": "Kỳ Nghỉ 5 Sao Phông Bạt Của Hàng Xóm 804",
            "caption_vi": "😂 Hàng xóm 804 khoe đi biển 30/4 — Cậu Vàng bắt gặp vẫn mang dép tổ ong đi dạo sân chung cư!",
            "pinned_comment": "📌 Nghỉ lễ dạo công viên gần nhà vẫn vui hơn kẹt xe ngoài đường!",
            "beats": [
                "Gã Nhọn check-in phông bạt biển xanh rồi bị Cậu Vàng bóc mẽ ngay ngoài sân chung cư.",
            ],
        },
    },
    {
        "slug": "quoc_te_thieu_nhi_1_6",
        "name_vi": "Quốc Tế Thiếu Nhi 1/6 (Đi Công Viên / Siêu Thị)",
        "tier": "A",
        "lead_days": 7,
        "solar_mmdd": (6, 1),
        "seasonal_hashtag": "#QuocTeThieuNhi",
        "insight_vi": "1/6 đưa con ra công viên bóc quà đồ chơi xịn -> con đẩy đồ chơi sang bên, chỉ mê mẩn đúng cái vỏ hộp giấy trên thảm cỏ.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_PARK_LAWN", "day"), ("SET_OUTDOOR_SUPERMARKET_CART", "day"), ("SET_LIVING_PLAYMAT", "day")],
            "cast": ["@BoMinh", "@BeDau", "@ChiKem"],
            "props": ["new colorful stacking toy set", "empty brown cardboard packaging box on checkered picnic mat"],
            "title_vi": "1/6 Đi Công Viên Bóc Quà Xịn: Con Chỉ Mê Đúng Vỏ Hộp Các-Tông",
            "hook_banner": "1/6 RA CÔNG VIÊN BÓC QUÀ XỊN · CON CHỈ MÊ ĐÚNG VỎ HỘP!",
            "caption_vi": "1/6 đưa hai chị em ra công viên bóc quà tiền trăm, cuối cùng lại tranh nhau đúng vỏ hộp giấy 😂📦",
            "caption_line2": "Đúng quy luật bất biến nhà có trẻ con 😅",
            "pinned_comment": "1/6 nhà cô chú đưa bé đi công viên, siêu thị hay khu vui chơi nào ạ? 😂",
            "beats": [
                "SH01 (5s Hook): Trên thảm picnic bãi cỏ công viên (SET_OUTDOOR_PARK_LAWN), @BoMinh bày bộ đồ chơi mới nói 'Quà 1/6 siêu xịn của con!'",
                "SH02 (4s Silent): @BeDau nhìn món đồ chơi 1 giây rồi quay ngoắt sang ngắm chiếc vỏ hộp các-tông rỗng đầy say mê.",
                "SH03 (5s Confront): @BoMinh cầm món đồ chơi lắc thử 'Ơ cái này đắt tiền hơn vỏ hộp mà!'",
                "SH04 (5s Payoff): @BeDau đẩy đồ chơi sang bên, vỗ tay thích thú gõ vỏ hộp cùng @ChiKem cười rạng rỡ giữa nắng công viên.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@MuopCam", "@CucBot", "@BaTron"],
            "props": ["cardboard toy box on floor"],
            "title_vi": "Chiếc Hộp Quà 1/6 Bị Mướp Cam Chiếm Đóng",
            "caption_vi": "😂 Bà Tròn tặng quà 1/6 cho Cục Bột — Mướp Cam nhảy tót vào đúng vỏ hộp tuyên bố chủ quyền!",
            "pinned_comment": "📌 Đúng bản chất loài mèo: đồ chơi cho em còn vỏ hộp là của Thái tử Mướp Cam!",
            "beats": [
                "Mướp Cam chiếm vỏ hộp quà 1/6 rồi kẹt đúng cái bụng quả lê không đứng dậy nổi.",
            ],
        },
    },
    {
        "slug": "nang_nong_mat_dien",
        "name_vi": "Đợt Nắng Nóng 40°C Mùa Hè (Tháng 6–7)",
        "tier": "B",
        "lead_days": 3,
        "solar_mmdd": (6, 20),
        "seasonal_hashtag": "#MuaHeBimSua",
        "insight_vi": "Trời nóng đỉnh điểm, bố quạt tay mướt mồ hôi cho con còn cún Mochi nằm chiếm trọn góc mát nhất.",
        "nkbb": {
            "rooms": [("SET_LIVING_PLAYMAT", "day"), ("SET_BEDROOM_CRIB", "day")],
            "cast": ["@BoMinh", "@BeDau", "@ThuCungMochi"],
            "props": ["traditional woven bamboo hand fan (quạt nan)", "small folded cool towel"],
            "title_vi": "Trời Nóng 40 Độ: Bố Quạt Mỏi Tay Còn Cún Chiếm Trọn Góc Mát",
            "hook_banner": "TRỜI NÓNG BỐ QUẠT MỎI TAY · BOSS CHIẾM LUÔN GÓC MÁT!",
            "caption_vi": "Trời nóng bố cầm quạt nan quạt hì hục cho con, nhìn xuống thấy Mochi hưởng ké cực chill 😂🐶",
            "caption_line2": "Vị trí VIP trong nhà chưa bao giờ thuộc về bố 😅",
            "pinned_comment": "Mùa nóng nhà cô chú ai là người chiếm góc mát nhất phòng giống cún Mochi ạ? 😂🐶",
            "beats": [
                "SH01 (5s Hook): @BoMinh ngồi trên thảm quạt tay đều đặn cho @BeDau nói 'Mát chưa ông tướng của bố?'",
                "SH02 (4s Silent): Máy lia xuống thấy @ThuCungMochi nằm ườn thẳng cẳng đúng hướng quạt nan của bố, mắt lim dim tận hưởng.",
                "SH03 (5s Confront): @BoMinh khẽ bảo 'Ơ Mochi ra chỗ khác cho em mát nào!'",
                "SH04 (5s Payoff): @BeDau gác nhẹ chân mũm mĩm lên lưng Mochi làm gối còn Mochi vẫn nằm im không nhúc nhích.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@MuopCam", "@CauVang", "@XamDaiCa"],
            "props": ["woven hand fan on coffee table"],
            "title_vi": "Cuộc Chiến Góc Quạt Mùa Nắng Nóng 802",
            "caption_vi": "😂 Trời 40 độ: Mướp Cam nằm chắn kín gió quạt khiến Cậu Vàng mở phiên tòa đòi công bằng!",
            "pinned_comment": "📌 Bạn đứng về phe Mướp Cam hay Cậu Vàng trong đợt nắng nóng này?",
            "beats": [
                "Mướp Cam nằm trải dài hết luồng gió mát, Xám Đại Ca phân chia lại lãnh thổ bằng 1 câu chốt.",
            ],
        },
    },
    {
        "slug": "ngay_gia_dinh_28_6",
        "name_vi": "Ngày Gia Đình Việt Nam (28/06)",
        "tier": "B",
        "lead_days": 5,
        "solar_mmdd": (6, 28),
        "seasonal_hashtag": "#NgayGiaDinhVietNam",
        "insight_vi": "Cả nhà 3 thế hệ cố chụp 1 tấm ảnh kỷ niệm đẹp đồng đều -> đúng giây 1-2-3 thì bé thò tay bốc miếng bánh.",
        "nkbb": {
            "rooms": [("SET_LIVING_PLAYMAT", "day")],
            "cast": ["@BaMai", "@BoMinh", "@MeLinh", "@ChiKem", "@BeDau"],
            "props": ["small fruit plate on table edge"],
            "title_vi": "Chụp 1 Tấm Ảnh Gia Đình Đủ Mặt Và Cái Kết Không Ai Nhìn Ống Kính",
            "hook_banner": "CẢ NHÀ CHỤP ẢNH KỶ NIỆM · ĐÚNG GIÂY BẤM MÁY BÉ QUAY XE!",
            "caption_vi": "Cả nhà 3 thế hệ hô 1-2-3 cười tươi, đúng lúc bấm máy thì Bé Đậu chỉ mải vồ miếng bánh 😂❤️",
            "caption_line2": "Ảnh gia đình đẹp nhất lúc nào cũng là ảnh lỗi nhịp 😅",
            "pinned_comment": "Album ảnh nhà cô chú có bao nhiêu tấm cả nhà cười mỗi bé quay đi giống nhà Đậu ạ? ❤️😂",
            "beats": [
                "SH01 (5s Hook): Cả nhà ngồi gọn trên thảm phòng khách; @MeLinh đếm 'Nào cả nhà cười tươi nhé, một hai...'",
                "SH02 (4s Silent): @BeDau ngồi giữa nhìn đĩa bánh gần mép thảm rồi chớp mắt quay ngoắt sang bên.",
                "SH03 (5s Confront): @BoMinh vội gọi nhẹ 'Đậu ơi nhìn máy ảnh bố bảo!'",
                "SH04 (5s Payoff): Cả nhà đồng loạt ngoái theo tay @BeDau đang cười tít mắt cầm miếng bánh; khoảnh khắc ấm áp đời thường.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BaTron", "@MeVuong", "@BoCoi", "@MuopCam", "@CauVang"],
            "props": ["small tripod prop on dining table edge"],
            "title_vi": "Bức Ảnh Gia Đình Đủ Mặt Căn Hộ 802",
            "caption_vi": "😂 Cả nhà 802 chụp ảnh Ngày Gia Đình — Mướp Cam chen giữa khung hình làm cả nhà cười nghiêng ngả!",
            "pinned_comment": "📌 Gia đình là nơi cãi nhau suốt ngày nhưng chụp ảnh vẫn dính sát nhau!",
            "beats": [
                "Mướp Cam cố chen trung tâm khung hình còn Cậu Vàng vô tình nghiêng tai che đúng mắt Mướp Cam.",
            ],
        },
    },
    {
        "slug": "quoc_khanh_2_9",
        "name_vi": "Quốc Khánh 2/9 (Dã Ngoại Công Viên Ngoài Trời)",
        "tier": "A",
        "lead_days": 7,
        "solar_mmdd": (9, 2),
        "seasonal_hashtag": "#NghiLe2Thang9",
        "insight_vi": "Nghỉ lễ 2/9 đưa con ra công viên picnic đổi gió: bố tay xách túi bỉm bình sữa như hành quân, trải thảm xong bố thở dốc còn con vỗ tay đòi đi tiếp!",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_PARK_LAWN", "day"), ("SET_LIVING_PLAYMAT", "day")],
            "cast": ["@BoMinh", "@ChiKem", "@BeDau", "@ThuCungMochi"],
            "props": ["checkered picnic mat spread on green park lawn", "compact baby stroller loaded with canvas diaper bag, thermos flask, and milk box"],
            "title_vi": "Nghỉ Lễ 2/9 Picnic Công Viên: Bố Hành Quân Xách Đồ Con Vẫn Sung Sức",
            "hook_banner": "NGHỈ LỄ 2/9 PICNIC CÔNG VIÊN · BỐ THỞ DỐC CON VẪN SUNG!",
            "caption_vi": "Nghỉ lễ 2/9 đưa con ra công viên dã ngoại, bố xách đồ bỉm sữa như hành quân còn Bé Đậu cười tít 😂🌿",
            "caption_line2": "Đi chơi lễ nhà có con nhỏ vui mà tốn sức lắm 😅",
            "pinned_comment": "Nghỉ lễ 2/9 nhà cô chú đưa bé ra công viên picnic hay đi du lịch xa ạ? 😂🌿",
            "beats": [
                "SH01 (5s Hook): Ngoài bãi cỏ công viên nắng đẹp (SET_OUTDOOR_PARK_LAWN), @BoMinh mồ hôi nhễ nhại đặt nốt túi bỉm và bình giữ nhiệt xuống thảm thở phào 'Cuối cùng cũng tới nơi!'",
                "SH02 (4s Silent): @BeDau ngồi trên thảm cỏ bên cạnh @ThuCungMochi đeo đai ngực vỗ tay hứng khởi chỉ tay ra phía hồ nước.",
                "SH03 (5s Confront): @ChiKem quay sang gọi giục 'Bố ơi đứng dậy đi chơi cầu trượt nữa đi!'",
                "SH04 (5s Payoff): @BoMinh nằm ngả lưng thở dốc trên thảm cỏ nhìn trời còn @BeDau bò tới vỗ nhẹ vai bố cười khoe 2 răng sữa.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@MeVuong", "@MuopCam", "@CauVang"],
            "props": ["open travel suitcase and pet carrier"],
            "title_vi": "Chuyến Dã Ngoại Nghỉ Lễ 2/9 Căn Hộ 802",
            "caption_vi": "😂 Nghỉ lễ 2/9 xuống công viên dã ngoại — hành lý súp thưởng của Mướp Cam nặng gấp đôi túi Bố Còi!",
            "pinned_comment": "📌 Nghỉ lễ 2/9 nhà 802 đi đâu cũng phải vác đủ bộ đồ nghề của Thái tử Mướp Cam!",
            "beats": [
                "Bố Còi kéo xe đồ ra công viên dưới tòa nhà vì Mướp Cam đòi mang theo đệm lông cừu và 20 gói súp thưởng.",
            ],
        },
    },
    {
        "slug": "khai_giang_5_9",
        "name_vi": "Khai Giảng / Tựu Trường (05/09)",
        "tier": "B",
        "lead_days": 5,
        "solar_mmdd": (9, 5),
        "seasonal_hashtag": "#KhaiGiangCungBe",
        "insight_vi": "Sáng khai giảng bố mẹ sướt mướt sợ con nhớ nhà -> chị gái 4 tuổi đeo balo vẫy tay đi cực ngầu, em Đậu vỗ tay cổ vũ.",
        "nkbb": {
            "rooms": [("SET_LIVING_PLAYMAT", "day")],
            "cast": ["@BoMinh", "@ChiKem", "@BeDau", "@MeLinh"],
            "props": ["tiny pastel preschool backpack worn by sister"],
            "title_vi": "Ngày Khai Giảng Bố Sợ Con Khóc, Ai Ngờ Chị Kem Đi Cực Ngầu",
            "hook_banner": "SÁNG KHAI GIẢNG BỐ LO CON KHÓC · CHỊ 4 TUỔI ĐI CỰC NGẦU!",
            "caption_vi": "Sáng 5/9 bố dặn dò sướt mướt sợ chị Kem nhớ nhà, chị quay lưng vẫy tay đi luôn không ngoái 😂🎒",
            "caption_line2": "Hóa ra người lưu luyến nhất ngày khai giảng lại là bố 😅",
            "pinned_comment": "Ngày đầu đi học bé nhà cô chú có 'ngầu' như Chị Kem hay bố mẹ mới là người rưng rưng ạ? 😂🎒",
            "beats": [
                "SH01 (5s Hook): @BoMinh quỳ chỉnh dây balo mầm non cho @ChiKem dặn khẽ 'Ở lớp nhớ bố thì bảo cô nhé.'",
                "SH02 (4s Silent): @ChiKem chớp mắt bình thản, chỉnh lại quai balo cực chuyên nghiệp như người lớn.",
                "SH03 (5s Confront): @ChiKem nói ngắn gọn 'Bố ở nhà trông em cẩn thận nhé!'",
                "SH04 (5s Payoff): @ChiKem vẫy tay bước đi cực ngầu, @BeDau ngồi trên thảm vỗ tay nhiệt tình còn @BoMinh đứng ngơ ngác.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@MeVuong", "@BaTron", "@CucBot"],
            "props": ["tiny yellow backpack on coffee table"],
            "title_vi": "Chiếc Balo Khai Giảng Nặng Trĩu Của Bà Tròn",
            "caption_vi": "😂 Sáng 5/9: Mẹ Vuông xếp balo tối giản — Bà Tròn lén nhét thêm hộp bánh to hơn cả Cục Bột!",
            "pinned_comment": "📌 Đi học có bà nội chuẩn bị đồ thì cả lớp ăn không hết!",
            "beats": [
                "Mẹ Vuông theo chuẩn khoa học 4.0 còn Bà Tròn nhét thêm đủ sữa và bánh vào balo Cục Bột.",
            ],
        },
    },
    {
        "slug": "trung_thu",
        "name_vi": "Tết Trung Thu (Rước Đèn Phố Đi Bộ Tối 15/8 ÂL)",
        "tier": "S",
        "lead_days": 14,
        "lunar_key": "trung_thu",
        "seasonal_hashtag": "#TrungThuChoBe",
        "insight_vi": "Tối Trung Thu đẩy xe đưa con ra phố đi bộ rước đèn ông sao -> bố cầm đèn mỏi tay quay xuống thấy con đã ngủ khò trên xe đẩy!",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_FESTIVE_PROMENADE", "night"), ("SET_KITCHEN_HIGHCHAIR", "day")],
            "cast": ["@BoMinh", "@BeDau", "@MeLinh", "@ChiKem"],
            "props": ["traditional lit plastic star lantern (đèn ông sao) held by dad", "compact baby stroller under festive promenade string lights"],
            "title_vi": "Đêm Trung Thu Rước Đèn Phố Đi Bộ: Bố Hào Hứng Còn Con Ngủ Khò",
            "hook_banner": "ĐÊM TRUNG THU RƯỚC ĐÈN PHỐ ĐI BỘ · QUAY XUỐNG CON NGỦ KHÒ!",
            "caption_vi": "Tối Trung Thu đẩy xe đưa con ra phố rước đèn ông sao rõ hăng, quay xuống thấy Bé Đậu ngủ khò 😂🏮",
            "caption_line2": "Trung Thu thực chất là đêm hội của các ông bố 😅",
            "pinned_comment": "Tối Trung Thu nhà cô chú đi rước đèn phố đi bộ bé có ngủ gục trên xe đẩy giống Bé Đậu không ạ? 🏮😂",
            "beats": [
                "SH01 (5s Hook): Trên phố đi bộ tối Trung Thu đèn rực rỡ (SET_OUTDOOR_FESTIVE_PROMENADE), @BoMinh giơ cao đèn ông sao hào hứng nói 'Đậu nhìn đèn ông sao đẹp chưa này!'",
                "SH02 (4s Silent): @MeLinh lia điện thoại xuống ghế xe đẩy thấy @BeDau đã nghiêng má bánh bao ngủ say tít mít, tay vẫn nắm nhẹ thanh chắn xe.",
                "SH03 (5s Confront): @MeLinh che miệng cười khẽ bảo 'Anh ơi, nhân vật chính sập nguồn rồi!'",
                "SH04 (5s Payoff): @BoMinh cúi xuống nhìn con ngủ gật rồi cười bất lực, quay sang đưa đèn ông sao cho @ChiKem đang đứng hớn hở bên cạnh.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BaTron", "@MuopCam", "@CauVang", "@XamDaiCa"],
            "props": ["small star lantern", "mooncake box"],
            "title_vi": "Đêm Phá Cỗ Trung Thu Căn Hộ 802",
            "caption_vi": "😂 Đêm phá cỗ 802: Mướp Cam tranh phần trứng muối ai ngờ vớ nhầm hộp bánh chay của Bà Tròn!",
            "pinned_comment": "📌 Trung Thu bạn thuộc team bánh nướng thập cẩm hay đậu xanh?",
            "beats": [
                "Mướp Cam lén chọn hộp bánh to nhất đòi trứng muối nhưng hóa ra là hộp bánh chay.",
            ],
        },
    },
    {
        "slug": "phu_nu_vn_20_10",
        "name_vi": "Phụ Nữ Việt Nam 20/10 (20/10)",
        "tier": "A",
        "lead_days": 7,
        "solar_mmdd": (10, 20),
        "seasonal_hashtag": "#Mung20Thang10",
        "insight_vi": "Bố rủ con giữ bí mật hộp quà 20/10 tặng mẹ -> mẹ vừa bước vào nhà, bé bò thẳng tới lật gối chỉ chỗ giấu quà.",
        "nkbb": {
            "rooms": [("SET_LIVING_PLAYMAT", "day"), ("SET_LIVING_PLAYMAT", "night")],
            "cast": ["@BoMinh", "@BeDau", "@MeLinh"],
            "props": ["small ribboned gift box tucked beside beige sofa cushion"],
            "title_vi": "Bố Giấu Quà 20/10 Tạo Bất Ngờ Bị Con Chỉ Điểm Trước Giờ G",
            "hook_banner": "GIẤU QUÀ 20/10 TẠO BẤT NGỜ · CON CHỈ THẲNG CHỖ CẤT!",
            "caption_vi": "Bố dặn giữ bí mật hộp quà 20/10 kỹ lắm, mẹ vừa mở cửa Bé Đậu bò thẳng tới lật gối chỉ luôn 😂🎁",
            "caption_line2": "Tuyển đồng phạm 9 tháng chưa bao giờ là quyết định an toàn 😅",
            "pinned_comment": "20/10 năm nay các bố đã chuẩn bị quà bất ngờ chưa hay cũng sợ bị con 'chỉ điểm' giống Bố Minh ạ? 😂🎁",
            "beats": [
                "SH01 (5s Hook): @BoMinh nhét hộp quà nhỏ sau gối sofa thì thầm với @BeDau 'Suỵt, quà 20/10 cho mẹ, cấm lộ nhé!'",
                "SH02 (4s Silent): @BeDau nhìn chằm chằm góc gối giấu hộp quà rồi gật đầu cực nghiêm túc.",
                "SH03 (5s Confront): @MeLinh bước vào phòng hỏi 'Hai bố con làm gì bí mật thế?'",
                "SH04 (5s Payoff): @BeDau lập tức vươn tay kéo chiếc gối lộ nguyên hộp quà rồi chỉ thẳng tay đầy tự hào; @BoMinh cười méo xệch.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@MeVuong", "@CauVang"],
            "props": ["small gift box behind foyer shoe rack"],
            "title_vi": "Phi Vụ Giấu Quà 20/10 Của Bố Còi",
            "caption_vi": "😂 Bố Còi giấu quà 20/10 sau tủ giày — Cậu Vàng đánh hơi tha ra sớm lộ luôn tờ hóa đơn!",
            "pinned_comment": "📌 Khen tấm lòng Bố Còi nhưng trừ điểm khâu giấu hóa đơn nhé!",
            "beats": [
                "Cậu Vàng tưởng món đồ mới bị rơi nên tha thẳng hộp quà ra nộp cho Mẹ Vuông sớm 1 ngày.",
            ],
        },
    },
    {
        "slug": "sale_doi_cuoi_nam",
        "name_vi": "Siêu Sale Đôi (11/11 · 12/12) & Bóng Đá VN",
        "tier": "B",
        "lead_days": 4,
        "solar_mmdd": (11, 11),
        "seasonal_hashtag": "#ChuyenNhaBimSua",
        "insight_vi": "Shipper giao hàng sale đôi đúng lúc vợ đứng cạnh -> bố chống chế 'đồ mua cho con đấy' nhưng mở ra đúng đồ của bố.",
        "nkbb": {
            "rooms": [("SET_LIVING_PLAYMAT", "day"), ("SET_KITCHEN_HIGHCHAIR", "day")],
            "cast": ["@BoMinh", "@MeLinh", "@ChiKem", "@BeDau"],
            "props": ["small taped cardboard delivery parcel box on playmat"],
            "title_vi": "Mùa Sale Đôi: Bố Khai Đơn Hàng Cho Con Bị Hai Nhóc Bóc Trần",
            "hook_banner": "ĐƠN SALE VỀ ĐÚNG LÚC VỢ Ở NHÀ · BỐ ĐỔ NGAY TẠI CON!",
            "caption_vi": "Shipper giao kiện hàng sale đôi, bố khẳng định mua cho Đậu nhưng bóc ra đúng đồ của bố 😂📦",
            "caption_line2": "Chiêu 'mua cho con' mùa sale ai cũng từng dùng ít nhất một lần 😅",
            "pinned_comment": "Mùa sale nhà cô chú có hay dùng chiêu 'đơn này mua cho con đấy' giống Bố Minh không ạ? 😂📦",
            "beats": [
                "SH01 (5s Hook): @BoMinh ôm hộp hàng nhỏ nhanh tay giấu cạnh bàn nói 'Đồ sale mua cho Đậu đấy em!'",
                "SH02 (4s Silent): @BeDau nhìn hộp hàng rồi liếc sang bố với ánh mắt phán xét không tin nổi.",
                "SH03 (5s Confront): @ChiKem nhanh tay mở nắp hộp hô to 'Ơ đây là tất thể thao của bố mà!'",
                "SH04 (5s Payoff): @MeLinh khoanh tay cười tinh nghịch, @BeDau gật gù đồng tình còn @BoMinh cười trừ gãi đầu.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@MeVuong", "@XamDaiCa"],
            "props": ["small brown delivery box on foyer floor"],
            "title_vi": "Kiện Hàng Sale Đôi Bí Ẩn Phòng 802",
            "caption_vi": "😂 Bố Còi khai kiện hàng 11/11 mua cho mèo — Xám Đại Ca bóc hộp ra toàn đồ câu cá!",
            "pinned_comment": "📌 Đổ tội cho mèo mùa sale là sai lầm lớn nhất của Bố Còi!",
            "beats": [
                "Bố Còi bảo mua cát mèo giảm giá nhưng Xám Đại Ca khui ra bộ cần câu mini.",
            ],
        },
    },
]

WEEKEND_OUTING_CATALOG: List[Dict[str, Any]] = [
    {
        "slug": "weekend_park_picnic",
        "name_vi": "Cuối Tuần Đi Công Viên Picnic Bãi Cỏ",
        "tier": "WEEKEND",
        "lead_days": 2,
        "seasonal_hashtag": "#CuoiTuanCungBe",
        "insight_vi": "Cuối tuần trải thảm picnic bãi cỏ công viên cho con hít thở khí trời -> bố vừa bày đĩa dâu tây quay đi rót nước thì Bé Đậu & Mochi phối hợp xử lý sạch đĩa.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_PARK_LAWN", "day")],
            "cast": ["@BoMinh", "@BeDau", "@ThuCungMochi", "@MeLinh"],
            "props": ["checkered cotton picnic mat on short green park grass", "small fruit container with sliced strawberries and baby puffs", "soft pastel chest harness on Pomeranian"],
            "title_vi": "Cuối Tuần Picnic Công Viên: Bé Đậu & Mochi Chia Nhau Hộp Bánh Quả",
            "hook_banner": "CUỐI TUẦN PICNIC BÃI CỎ · BÉ ĐẬU ĐÚT TRỘM CHO MOCHI!",
            "caption_vi": "Cuối tuần trải thảm picnic công viên, bố vừa quay đi rót nước thì Bé Đậu đã chia phần cho Mochi 😂🍓",
            "caption_line2": "Đôi bạn đồng minh ra ngoài trời càng ăn ý 😅",
            "pinned_comment": "Cuối tuần nhà cô chú hay cho bé ra công viên trải thảm picnic hay đi đâu đổi gió ạ? 🌿😂",
            "beats": [
                "SH01 (5s Hook): Ngoài công viên bãi cỏ xanh mát (SET_OUTDOOR_PARK_LAWN), @BoMinh đặt hộp dâu và bánh ăn dặm xuống thảm bảo 'Ngồi ngoan bố rót nước nhé!'",
                "SH02 (4s Silent): @BeDau liếc thấy bố quay lưng liền từ từ cầm miếng bánh đưa sang phía @ThuCungMochi đang ngồi nghiêm chỉnh đeo đai ngực.",
                "SH03 (5s Confront): @MeLinh cầm điện thoại cười khẽ 'Bố Minh ơi nhìn đồng minh của anh kìa!'",
                "SH04 (5s Payoff): @BoMinh quay lại thấy đĩa trống một nửa còn @BeDau cười khoe 2 răng sữa vỗ nhẹ lưng Mochi.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@CauVang", "@MuopCam", "@BaTron"],
            "props": ["picnic basket near balcony/park lawn"],
            "title_vi": "Cuối Tuần Xuống Công Viên Sân Chung Cư 802",
            "caption_vi": "😂 Cuối tuần xuống sân công viên hóng gió — Mướp Cam sợ giẫm cỏ đòi ngồi xe đẩy còn Cậu Vàng chạy hết ga!",
            "pinned_comment": "📌 Mèo phố lần đầu chạm cỏ công viên nhìn thương mà buồn cười quá cả nhà ơi!",
            "beats": [
                "Cả nhà 802 mang giỏ picnic xuống bãi cỏ sân chung cư; Mướp Cam đứng khựng không dám đặt chân xuống cỏ.",
            ],
        },
    },
    {
        "slug": "weekend_morning_cafe",
        "name_vi": "Sáng Chủ Nhật Đi Cà Phê Sân Vườn",
        "tier": "WEEKEND",
        "lead_days": 2,
        "seasonal_hashtag": "#CaPheCuoiTuan",
        "insight_vi": "Ảo tưởng sáng Chủ nhật uống cà phê sân vườn thư thái -> bố chưa kịp hút ngụm nào đã phải giơ ly cao quá đầu né tay vồ siêu tốc của con.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_CAFE_GARDEN", "day")],
            "cast": ["@BoMinh", "@BeDau", "@MeLinh"],
            "props": ["two condensation-beaded iced milk-coffee glasses on 68cm patio table", "compact folding baby stroller parked flush beside table"],
            "title_vi": "Sáng Chủ Nhật Đi Cà Phê Sân Vườn: Bố Chưa Kịp Uống Ngụm Nào",
            "hook_banner": "SÁNG CHỦ NHẬT CÀ PHÊ SÂN VƯỜN · BỐ PHẢI GIƠ LY QUÁ ĐẦU!",
            "caption_vi": "Tưởng sáng Chủ nhật ra quán cà phê sân vườn ngồi chill, ai ngờ bố phải giơ ly né tay Bé Đậu 😂☕",
            "caption_line2": "Đi cà phê có con nhỏ đúng nghĩa thể dục tay chân 😅",
            "pinned_comment": "Đi cà phê cuối tuần nhà cô chú có từng uống cà phê kiểu 'giấu ly quá đầu' giống Bố Minh không ạ? 😂☕",
            "beats": [
                "SH01 (5s Hook): Quán cà phê sân vườn sáng cuối tuần (SET_OUTDOOR_CAFE_GARDEN), @BoMinh vừa nâng ly cà phê sữa đá cười khoan khoái 'Sáng Chủ nhật quá tuyệt!'",
                "SH02 (4s Silent): @BeDau ngồi trên xe đẩy cạnh bàn lập tức khóa mắt vào ly đá lạnh lấp lánh rồi nhoài hai tay mũm mĩm vồ tới.",
                "SH03 (5s Confront): @BoMinh giật mình giơ thẳng ly cà phê lên cao quá đầu kêu 'Ấy khoan, của bố mà ông tướng!'",
                "SH04 (5s Payoff): @BeDau mếu nhẹ làm nũng rồi chuyển sang cười 2 răng sữa khi @MeLinh đưa đúng bình nước ống hút của bé.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@MeVuong", "@XamDaiCa"],
            "props": ["iced coffee cup on patio table"],
            "title_vi": "Sáng Chủ Nhật Cà Phê Tầng Trệt Chung Cư",
            "caption_vi": "😂 Sáng Chủ nhật xuống quán cà phê sân vườn tầng trệt — Xám Đại Ca đeo kính râm ngồi ngầu hơn cả Bố Còi!",
            "pinned_comment": "📌 Cuối tuần nhìn Xám Đại Ca đi cà phê mà tưởng tổng giám đốc!",
            "beats": [
                "Bố Còi mang cà phê xuống sân vườn gặp hàng xóm, Xám Đại Ca ngồi yên bất động thu hút hết ánh nhìn.",
            ],
        },
    },
    {
        "slug": "weekend_supermarket_run",
        "name_vi": "Cuối Tuần Hai Bố Con Đi Siêu Thị",
        "tier": "WEEKEND",
        "lead_days": 2,
        "seasonal_hashtag": "#DiSieuThiCungCon",
        "insight_vi": "Mẹ giao bố dẫn con đi siêu thị mua đúng 1 bịch bỉm -> ngồi ghế xe đẩy, hai chị em đi ngang quầy bánh quơ liên hoàn thả đầy giỏ.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_SUPERMARKET_CART", "day")],
            "cast": ["@BoMinh", "@BeDau", "@ChiKem"],
            "props": ["metal supermarket shopping cart with baby seated in 68cm child seat", "jumbo diaper pack and pastel puffed snack pouches in basket"],
            "title_vi": "Mẹ Nhờ Mua 1 Bịch Bỉm: Hai Chị Em Quơ Đầy Xe Đẩy Siêu Thị",
            "hook_banner": "ĐI SIÊU THỊ MUA ĐÚNG 1 BỊCH BỈM · XE ĐẨY ĐẦY ẮP BÁNH!",
            "caption_vi": "Mẹ dặn đi siêu thị mua đúng bịch bỉm, bố mải xem tờ giấy quay ra xe đẩy đã chất đầy bánh 😂🛒",
            "caption_line2": "Đi siêu thị cùng hai chị em chưa bao giờ về tay không 😅",
            "pinned_comment": "Ở nhà cô chú có dám giao bố với các bé tự đi siêu thị cuối tuần không ạ? 😂🛒",
            "beats": [
                "SH01 (5s Hook): Giữa lối đi siêu thị (SET_OUTDOOR_SUPERMARKET_CART), @BoMinh chăm chú đọc tờ giấy vợ ghi 'Một bịch bỉm, hết!' tay đẩy xe có @BeDau ngồi ghế trẻ em.",
                "SH02 (4s Silent): Xe lướt qua kệ bánh, @ChiKem rón rén chuyền gói bánh ăn dặm cho @BeDau thả gọn vào giỏ xe đầy ăn ý.",
                "SH03 (5s Confront): @BoMinh cúi xuống giỏ hàng trợn tròn mắt hỏi 'Ơ đống bánh này ở đâu chui vào đây?'",
                "SH04 (5s Payoff): @BeDau ngồi ghế xe đẩy cười tít mắt khoe 2 răng sữa ôm thêm gói bánh gạo mới; @ChiKem chỉ tay đầy ngây thơ.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@MuopCam", "@CauVang"],
            "props": ["supermarket reusable tote bag stuffed with pet treats"],
            "title_vi": "Chuyến Đi Siêu Thị Cuối Tuần Của Bố Còi",
            "caption_vi": "😂 Bố Còi đi siêu thị mini mua rau — mang về đúng 1 bó hành với 8 gói súp thưởng cho Mướp Cam!",
            "pinned_comment": "📌 Ra khỏi siêu thị mới nhận ra tiền đồ thú cưng gấp 5 tiền đồ ăn của bố!",
            "beats": [
                "Bố Còi đi siêu thị mini tầng trệt mua đồ nấu cơm nhưng bị Mướp Cam lén gửi danh sách súp thưởng.",
            ],
        },
    },
    {
        "slug": "weekend_stroller_nap_trap",
        "name_vi": "Đẩy Xe Đưa Con Ra Công Viên Ngắm Cây Và Cú Sập Nguồn",
        "tier": "WEEKEND",
        "lead_days": 2,
        "seasonal_hashtag": "#ChoConDiChoi",
        "insight_vi": "Chuẩn bị 30 phút đẩy xe đưa con ra công viên hóng gió -> vừa qua cổng 2 phút bé đã ngủ khò, bố ngồi ghế đá canh xe quạt tay.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_PARK_LAWN", "day")],
            "cast": ["@BoMinh", "@BeDau", "@MeLinh"],
            "props": ["parked beige-grey baby stroller beside wooden park bench", "folded woven hand fan in dad's hand"],
            "title_vi": "Chuẩn Bị 30 Phút Đưa Con Ra Công Viên: Ra Khỏi Cổng 2 Phút Ngủ Khò",
            "hook_banner": "ĐƯA CON RA CÔNG VIÊN NGẮM CÂY · VỪA QUA CỔNG ĐÃ NGỦ KHÒ!",
            "caption_vi": "Lên đồ 30 phút đẩy xe đưa con ra công viên chơi, đi được 2 phút quay xuống thấy Bé Đậu ngủ khò 😂🌳",
            "caption_line2": "Đi chơi công viên mà thành ra đổi chỗ ngủ trưa 😅",
            "pinned_comment": "Bé nhà cô chú có kiểu ở nhà khó ngủ mà cứ ngồi lên xe đẩy ra công viên là sập nguồn ngay không ạ? 😂🌳",
            "beats": [
                "SH01 (5s Hook): Dạo lối đi công viên rợp bóng cây (SET_OUTDOOR_PARK_LAWN), @BoMinh đẩy xe hào hứng chỉ hàng cây nói 'Đậu ơi nhìn chim kìa con!'",
                "SH02 (4s Silent): @MeLinh quay cận xuống ghế xe đẩy thấy @BeDau đã nghiêng má bánh bao ngủ say tít mít, môi chu nhẹ cực cưng.",
                "SH03 (5s Confront): @MeLinh che miệng cười khẽ bảo 'Chúc mừng bố, đổi chỗ ngủ trưa thành công!'",
                "SH04 (5s Payoff): @BoMinh ngồi xuống ghế đá công viên bên cạnh xe đẩy cầm quạt giấy quạt nhẹ cho con ngủ đầy cam chịu mà ấm áp.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BaTron", "@CucBot", "@CauVang"],
            "props": ["baby stroller parked beside park bench"],
            "title_vi": "Chiều Cuối Tuần Đẩy Xe Công Viên Của Bà Tròn",
            "caption_vi": "😂 Bà Tròn đẩy Cục Bột dạo công viên cuối tuần — cả Cục Bột lẫn Cậu Vàng đồng loạt ngủ gật dưới tán cây!",
            "pinned_comment": "📌 Gió công viên chiều cuối tuần đúng là thuốc ngủ tự nhiên!",
            "beats": [
                "Bà Tròn đẩy xe ra sân công viên kể chuyện, quay lại thấy cả cháu lẫn Cậu Vàng đều lim dim ngủ say.",
            ],
        },
    },
    {
        "slug": "weekend_evening_promenade",
        "name_vi": "Tối Cuối Tuần Dạo Phố Đi Bộ Hóng Gió",
        "tier": "WEEKEND",
        "lead_days": 2,
        "seasonal_hashtag": "#DaoPhoCuoiTuan",
        "insight_vi": "Tối cuối tuần dạo phố đi bộ -> bố mua chong chóng dỗ con chụp ảnh, cuối cùng bố thành giá treo túi bỉm còn hai chị em chỉ mải cười với cún Mochi.",
        "nkbb": {
            "rooms": [("SET_OUTDOOR_FESTIVE_PROMENADE", "night")],
            "cast": ["@BoMinh", "@ChiKem", "@BeDau", "@ThuCungMochi"],
            "props": ["colorful plastic pinwheel toy in dad's hand", "compact baby stroller under warm evening promenade lights", "soft pastel chest harness on Pomeranian"],
            "title_vi": "Tối Cuối Tuần Dạo Phố Đi Bộ: Bố Diễn Hết Mình Vẫn Bị Con Bơ Đẹp",
            "hook_banner": "DẠO PHỐ ĐI BỘ TỐI CUỐI TUẦN · BỐ LẮC CHONG CHÓNG BỊ BƠ ĐẸP!",
            "caption_vi": "Tối cuối tuần dạo phố đi bộ, bố lắc chong chóng hết mình dỗ chụp ảnh mà hai nhóc chỉ mê Mochi 😂✨",
            "caption_line2": "Đi chơi tối cuối tuần vai trò của bố vẫn là chân chạy việc 😅",
            "pinned_comment": "Tối cuối tuần cô chú hay cho bé ra phố đi bộ hóng gió hay đi trung tâm thương mại ạ? ✨😂",
            "beats": [
                "SH01 (5s Hook): Trên phố đi bộ tối cuối tuần đèn vàng ấm (SET_OUTDOOR_FESTIVE_PROMENADE), @BoMinh khoác túi bỉm lắc chiếc chong chóng gọi 'Nhìn chong chóng bố xoay nè!'",
                "SH02 (4s Silent): @BeDau ngồi trên xe đẩy liếc qua chong chóng đúng nửa giây rồi quay ngoắt sang vỗ tay nhìn @ThuCungMochi.",
                "SH03 (5s Confront): @ChiKem đứng bên xe đẩy cười khúc khích nói 'Mochi còn đẹp hơn chong chóng của bố!'",
                "SH04 (5s Payoff): @BoMinh đứng cầm chong chóng cười bất lực còn @BeDau cười khoe 2 răng sữa vẫy tay với Mochi giữa phố đêm.",
            ],
        },
        "dccc": {
            "rooms": ["SET_LIVING"],
            "cast": ["@BoCoi", "@CauVang", "@MuopCam"],
            "props": ["small pinwheel and evening street lantern glow"],
            "title_vi": "Tối Cuối Tuần Dạo Sân Chung Cư Hóng Gió",
            "caption_vi": "😂 Tối cuối tuần xuống sân hóng gió — Cậu Vàng kết bạn khắp khu còn Mướp Cam chỉ đòi về ăn súp!",
            "pinned_comment": "📌 Ra ngoài trời mới thấy rõ độ hướng ngoại của Cậu Vàng với độ hướng nội của Mướp Cam!",
            "beats": [
                "Cậu Vàng hớn hở vẫy đuôi chào mọi người ngoài sân tối còn Mướp Cam giữ nguyên mặt lạnh đòi về nhà.",
            ],
        },
    },
]

UNSAFE_TREND_PATTERNS = [
    r"tai\s+nạn",
    r"tang\s+lễ",
    r"chết|tử\s+vong",
    r"chính\s+trị|bầu\s+cử|biểu\s+tình",
    r"bạo\s+lực|đánh\s+đập",
    r"body\s*shaming|chê\s+béo|chê\s+xấu",
    r"nhạc\s+bản\s+quyền|capcut\s+template\s+music",
]
UNSAFE_TREND_RE = re.compile("(?i)(" + "|".join(UNSAFE_TREND_PATTERNS) + ")")

LOW_FIT_TREND_PATTERNS = [
    r"\bcrypto\b|\bbitcoin\b|\bchứng\s+khoán\b",
    r"\bshowbiz\b|\bscandal\s+ca\s+sĩ\b",
    r"\bb2b\b|\bsaas\b|\bstartup\b",
]
LOW_FIT_TREND_RE = re.compile("(?i)(" + "|".join(LOW_FIT_TREND_PATTERNS) + ")")


def _resolve_next_occurrence(item: Dict[str, Any], ref_date: dt.date) -> dt.date:
    if "lunar_key" in item:
        candidates = [dt.date(y, m, d) for y, m, d in LUNAR_DATE_TABLE[item["lunar_key"]]]
        future = [c for c in candidates if c >= ref_date]
        return future[0] if future else candidates[-1]
    mm, dd = item["solar_mmdd"]
    this_year = dt.date(ref_date.year, mm, dd)
    return this_year if this_year >= ref_date else dt.date(ref_date.year + 1, mm, dd)


def _recent_nkbb_rooms(series_slug: str, count: int = 4) -> List[str]:
    led_p = get_series_dir(series_slug) / ".harness" / "content_dedup_ledger.json"
    if not led_p.exists():
        return []
    try:
        led = json.loads(led_p.read_text(encoding="utf-8"))
        eps = led.get("episodes") or []
        return [str(e.get("room_lighting_key") or "") for e in eps[-count:]]
    except Exception:
        return []


def _needs_outdoor_freshness(series_slug: str) -> bool:
    if "bo-bim" not in series_slug:
        return False
    recent = _recent_nkbb_rooms(series_slug, count=3)
    return len(recent) >= 3 and all("OUTDOOR" not in r.upper() for r in recent)


def _choose_non_colliding_room(series_slug: str, candidates: List[Any], setting: str = "auto") -> str:
    if "bo-bim" not in series_slug:
        return str(candidates[0]) if candidates else "SET_LIVING"
    recent = _recent_nkbb_rooms(series_slug, count=3)
    blocked = recent[-1] if (len(recent) >= 2 and recent[-1] == recent[-2]) else ""

    ordered = list(candidates)
    outdoor_only = [c for c in ordered if str(c[0]).upper().startswith("SET_OUTDOOR_")]
    indoor_only = [c for c in ordered if not str(c[0]).upper().startswith("SET_OUTDOOR_")]

    if setting == "outdoor" and outdoor_only:
        ordered = outdoor_only + indoor_only
    elif setting == "indoor" and indoor_only:
        ordered = indoor_only + outdoor_only
    elif setting == "auto" and outdoor_only and _needs_outdoor_freshness(series_slug):
        ordered = outdoor_only + indoor_only

    for set_id, light in ordered:
        key = f"{set_id}:{light}"
        if key != blocked:
            return key
    # Fallback rotating room if all preferred candidates collide
    for fallback in ("SET_OUTDOOR_PARK_LAWN:day", "SET_KITCHEN_HIGHCHAIR:day", "SET_BEDROOM_CRIB:day", "SET_LIVING_PLAYMAT:night"):
        if fallback != blocked:
            return fallback
    return "SET_KITCHEN_HIGHCHAIR:day"


def build_holiday_brief(
    series_slug: str,
    item: Dict[str, Any],
    event_date: Optional[dt.date] = None,
    setting: str = "auto",
) -> Dict[str, Any]:
    is_nkbb = "bo-bim" in series_slug
    spec = item["nkbb"] if is_nkbb else item["dccc"]
    room_choice = _choose_non_colliding_room(series_slug, spec["rooms"], setting=setting)
    is_outdoor_pick = "OUTDOOR" in room_choice.upper()
    s_tag = item["seasonal_hashtag"]

    if is_nkbb:
        line1 = _truncate_clean(spec["caption_vi"], 110)
        line2 = spec.get("caption_line2", "")
        body = f"{line1}\n{line2}" if line2 and len(line1) + 1 + len(line2) <= 140 else line1
        tags = ["#NhatKyBoBim", "#BoTrongCon", s_tag]
        fb_caption = f"{body}\n\n{' '.join(tags)}"
    else:
        body = _truncate_clean(spec["caption_vi"], 140)
        tags = ["#DaiChienChungCu", "#HoatHinhDatSet", s_tag]
        fb_caption = f"{body}\n\n{' '.join(tags)}"

    pinned = spec["pinned_comment"]
    lint_errs = lint_fb_reels_copy(fb_caption, pinned)
    if lint_errs:
        raise ValueError(f"[01b->06b LINT FAIL] {item['slug']}: {lint_errs}")

    festive_slugs = {"noel", "tet_duong", "ong_cong_ong_tao", "tet_nguyen_dan", "quoc_khanh_2_9", "trung_thu"}
    nkbb_palette = (
        "festive_warm"
        if item["slug"] in festive_slugs
        else ("berry_butter", "sunshine_sky", "mint_peach")[sum(ord(ch) for ch in item["slug"]) % 3]
    )

    brief_out = {
        "series_slug": series_slug,
        "slug": item["slug"],
        "occasion_vi": item["name_vi"],
        "tier": item["tier"],
        "lead_days": item["lead_days"],
        "event_date": event_date.isoformat() if event_date else None,
        "environment_mode": "OUTDOOR" if is_outdoor_pick else "INDOOR",
        "recommended_room_locked": room_choice,
        "recommended_camera_rig": (
            "OUTDOOR_WALKING_HANDHELD_POV"
            if is_outdoor_pick
            else ("BABY_EYE_LEVEL_HANDHELD_POV" if is_nkbb else "MOM_HANDHELD_PHONE_POV")
        ),
        "cast": spec["cast"],
        "portable_seasonal_props": spec["props"],
        "title_vi": spec["title_vi"],
        "insight_vi": item["insight_vi"],
        "seasonal_occasion": item["slug"],
        "seasonal_hashtag": s_tag,
        "fb_caption_06b": fb_caption,
        "fb_pinned_comment": pinned,
        "fb_lint_status": "PASS",
        "beats": spec["beats"],
    }
    if is_nkbb:
        brief_out["recommended_color_palette_preset"] = nkbb_palette
        brief_out["visual_comedy_staging"] = (
            "nkbb-07: 3-Layer Vertical Depth (Foreground Culprit/Prop -> Midground Mochi/BeDau Secret Zone -> "
            "Background Amused Parents) + 50-60% Child Eye-Level Fill"
        )
    return brief_out


def evaluate_facebook_trend(series_slug: str, trend_text: str) -> Dict[str, Any]:
    """Runs the 4-Gate Live Facebook Vietnam Trend-Jacking Evaluator (FIT -> SAFETY -> TIMING -> STUDIO LOCK)."""
    is_nkbb = "bo-bim" in series_slug
    txt = (trend_text or "").strip()
    safety_hit = UNSAFE_TREND_RE.search(txt)
    fit_hit = LOW_FIT_TREND_RE.search(txt)

    gate_safety = "FAIL" if safety_hit else "PASS"
    gate_fit = "FAIL" if fit_hit else "PASS"
    gate_timing = "CHECK_LIVE (ưu tiên sóng Rising/Peak 3–10 ngày trên FB VN)"
    gate_studio_lock = "PASS (0 nhạc bản quyền trong Flow · chỉ mượn cơ chế hài vào phòng khóa cứng)"

    approved = (gate_safety == "PASS") and (gate_fit == "PASS")
    room_choice = _choose_non_colliding_room(
        series_slug,
        [("SET_LIVING_PLAYMAT", "day"), ("SET_KITCHEN_HIGHCHAIR", "day"), ("SET_BEDROOM_CRIB", "day")] if is_nkbb else ["SET_LIVING"],
    )

    if not approved:
        return {
            "trend_input": txt,
            "approved": False,
            "gates": {
                "1_FIT": gate_fit,
                "2_SAFETY": gate_safety,
                "3_TIMING": gate_timing,
                "4_STUDIO_LOCK": gate_studio_lock,
            },
            "reason": (
                f"Chặn tại SAFETY (từ nhạy cảm: '{safety_hit.group(0)}')" if safety_hit
                else f"Chặn tại FIT (lệch tệp gia đình: '{fit_hit.group(0)}')"
            ),
            "action": "BỎ QUA TREND NÀY (Im lặng đúng lúc còn hơn ồn ào sai chỗ — DATES/Trend-Jacking Rule).",
        }

    core_short = _truncate_clean(txt, 46)
    if is_nkbb:
        line1 = _truncate_clean(f"Đu trend '{core_short}' phiên bản nhà Bố Minh và cái kết bị Bé Đậu lật kèo 😂", 110)
        line2 = "Ông bố nào ở nhà cũng đứng hình y thế này 😅"
        body = f"{line1}\n{line2}" if len(line1) + 1 + len(line2) <= 140 else line1
        fb_caption = f"{body}\n\n#NhatKyBoBim #BoTrongCon #EmBeDangYeu"
        pinned = "Nhà cô chú áp dụng màn này với ông bố ở nhà thì kết quả có giống Bố Minh không ạ? 😂"
        beats = [
            f"SH01 (5s Hook): @BoMinh tự tin mở màn tình huống ăn theo cơ chế '{core_short}' trên bối cảnh khóa cứng {room_choice}, thoại Hà Nội <=10 âm tiết.",
            "SH02 (4s Silent): Cận mặt @BeDau chớp mắt chậm 0.5s, liếc xéo phán xét không nói lời nào (0 slang người lớn).",
            "SH03 (5s Confront): @MeLinh hoặc @ChiKem chen 1 câu bóc phốt đời thường ngắn gọn <=10 âm tiết.",
            "SH04 (5s Payoff): @BeDau chốt hạ bằng hành động vật lý (chỉ tay / đẩy đồ / cười 2 răng sữa) + cắt dứt 0.5s.",
        ]
    else:
        body = _truncate_clean(f"😂 Phiên bản căn hộ 802 đu trend '{core_short}' — Xám Đại Ca chốt điểm lạnh tanh!", 140)
        fb_caption = f"{body}\n\n#DaiChienChungCu #HoatHinhDatSet #XomDatSet"
        pinned = "📌 Phiên bản căn hộ 802 xử lý trend này quá gắt — bạn theo phe Mướp Cam hay Cậu Vàng?"
        beats = [
            f"Mở màn: Mướp Cam học đòi cơ chế '{core_short}' để lên mặt ở phòng khách 802.",
            "Cậu Vàng diễn giải theo kiểu thật thà thôn quê khiến Mướp Cam tự sập bẫy.",
            "Xám Đại Ca trên kệ gỗ sồi buông 1 câu chốt điểm chuẩn Hà Nội.",
        ]

    lint_errs = lint_fb_reels_copy(fb_caption, pinned)
    if lint_errs:
        raise ValueError(f"[01b TREND LINT FAIL] {lint_errs}")

    trend_out = {
        "series_slug": series_slug,
        "trend_input": txt,
        "approved": True,
        "gates": {
            "1_FIT": gate_fit,
            "2_SAFETY": gate_safety,
            "3_TIMING": gate_timing,
            "4_STUDIO_LOCK": gate_studio_lock,
        },
        "recommended_room_locked": room_choice,
        "fb_caption_06b": fb_caption,
        "fb_pinned_comment": pinned,
        "fb_lint_status": "PASS",
        "beats": beats,
    }
    if is_nkbb:
        trend_out["recommended_camera_rig"] = "BABY_EYE_LEVEL_HANDHELD_POV"
        trend_out["recommended_color_palette_preset"] = "berry_butter"
        trend_out["visual_comedy_staging"] = (
            "nkbb-07: 3-Layer Vertical Depth (Foreground Culprit/Prop -> Midground Mochi/BeDau Secret Zone -> "
            "Background Amused Parents) + 50-60% Child Eye-Level Fill"
        )
    return trend_out


def _print_brief(b: Dict[str, Any]) -> None:
    env_tag = f" | [magenta]{b['environment_mode']}[/magenta]" if b.get("environment_mode") else ""
    console.print(f"\n[bold yellow]★ {b.get('occasion_vi', b.get('trend_input'))}[/bold yellow] "
                  f"([cyan]{b.get('series_slug')}[/cyan]"
                  + (f" | {b['event_date']}" if b.get("event_date") else "")
                  + env_tag
                  + f" | Zone: [green]{b['recommended_room_locked']}[/green])")
    if b.get("title_vi"):
        console.print(f"  [bold]Tiêu đề:[/bold] {b['title_vi']}")
    if b.get("insight_vi"):
        console.print(f"  [bold]Insight Việt:[/bold] {b['insight_vi']}")
    if b.get("portable_seasonal_props"):
        console.print(f"  [bold]Đạo cụ / Đồ đi chơi:[/bold] {'; '.join(b['portable_seasonal_props'])}")
    if b.get("recommended_color_palette_preset") or b.get("recommended_camera_rig"):
        console.print(
            f"  [bold]Phong cách hình ảnh (nkbb-07):[/bold] "
            f"Rig=[cyan]{b.get('recommended_camera_rig', '')}[/cyan]"
            + (f" | Palette=[magenta]{b['recommended_color_palette_preset']}[/magenta]" if b.get("recommended_color_palette_preset") else "")
        )
    console.print("  [bold]Kịch bản khung:[/bold]")
    for line in b.get("beats", []):
        console.print(f"    - {line}")
    console.print(f"  [bold green]Caption FB 06b ({b['fb_lint_status']}):[/bold green]\n    " + b["fb_caption_06b"].replace("\n", "\n    "))
    console.print(f"  [bold]Bình luận ghim:[/bold] {b['fb_pinned_comment']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Skill 01b: Vietnamese Seasonal/Holiday, Weekend Outdoor Outing & FB Trend Planner")
    ap.add_argument("--series", default=None, help="Series slug (e.g. nhat-ky-bo-bim or dai-chien-chung-cu)")
    ap.add_argument("--date", default=None, help="Reference date YYYY-MM-DD (default: today)")
    ap.add_argument("--upcoming-days", type=int, default=45, help="Lookahead window in days for upcoming holidays")
    ap.add_argument("--holiday", default=None, help="Generate brief for one specific holiday or weekend slug")
    ap.add_argument("--weekend", nargs="?", const="next", default=None, help="Generate weekend outdoor outing briefs ('next', 'all', or specific weekend_* slug)")
    ap.add_argument("--setting", choices=["auto", "outdoor", "indoor"], default="auto", help="Prefer outdoor outing zones or indoor locked rooms")
    ap.add_argument("--list-holidays", action="store_true", help="List all 16 Vietnamese holidays + 5 weekend outdoor outing archetypes")
    ap.add_argument("--trend", default=None, help="Evaluate a live Facebook Vietnam trend through the 4 Gates & build remix brief")
    ap.add_argument("--export-json", default=None, help="Optional output JSON path for generated briefs")
    args = ap.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = args.series or cfg["active_series"]
    ref_date = dt.date.fromisoformat(args.date) if args.date else dt.date.today()

    if _needs_outdoor_freshness(series_slug):
        console.print(
            "[bold magenta]🌿 [OUTDOOR-FRESHNESS ALERT][/bold magenta] "
            f"3 tập gần nhất của '{series_slug}' đều quay TRONG NHÀ — nên ưu tiên tập ĐỔI GIÓ NGOÀI TRỜI "
            "(công viên / cà phê sân vườn / siêu thị / phố đi bộ) cho tập lễ Tết hoặc cuối tuần tiếp theo!"
        )

    if args.list_holidays:
        tbl = Table(title=f"16 Dịp Lễ Tết + 5 Kịch Bản Cuối Tuần Đi Chơi Ngoài Trời (Skill 01b | {series_slug})")
        tbl.add_column("Slug", style="cyan")
        tbl.add_column("Dịp Lễ / Cuối Tuần", style="bold")
        tbl.add_column("Tier")
        tbl.add_column("Mode")
        tbl.add_column("Next Date")
        tbl.add_column("Hashtag 06b", style="green")
        for it in HOLIDAY_CATALOG:
            nxt = _resolve_next_occurrence(it, ref_date)
            has_out = any(str(r[0]).startswith("SET_OUTDOOR_") for r in it["nkbb"]["rooms"])
            tbl.add_row(it["slug"], it["name_vi"], it["tier"], "OUTDOOR/INDOOR" if has_out else "INDOOR", nxt.isoformat(), it["seasonal_hashtag"])
        for wk in WEEKEND_OUTING_CATALOG:
            tbl.add_row(wk["slug"], wk["name_vi"], "WEEKEND", "OUTDOOR", "Sat/Sun", wk["seasonal_hashtag"])
        console.print(tbl)
        return

    payload: Any = None
    if args.trend:
        res = evaluate_facebook_trend(series_slug, args.trend)
        payload = res
        if not res["approved"]:
            console.print(f"[bold red]✘ TREND REJECTED:[/bold red] {res['reason']}\n  -> {res['action']}")
        else:
            console.print(f"[bold green]✔ TREND 4-GATE PASS[/bold green] ({res['gates']})")
            _print_brief(res)
    elif args.weekend is not None:
        wk_arg = str(args.weekend).strip().lower()
        if wk_arg == "all":
            briefs = [build_holiday_brief(series_slug, wk, setting="outdoor") for wk in WEEKEND_OUTING_CATALOG]
            console.print(f"[bold cyan]🌿 5 Kịch Bản Cuối Tuần Đi Chơi Ngoài Trời ({series_slug})[/bold cyan]")
            for b in briefs:
                _print_brief(b)
            payload = {"mode": "weekend_all", "briefs": briefs}
        elif wk_arg == "next":
            chosen = WEEKEND_OUTING_CATALOG[0]
            brief = build_holiday_brief(series_slug, chosen, setting="outdoor")
            _print_brief(brief)
            payload = brief
        else:
            match = next((w for w in WEEKEND_OUTING_CATALOG if w["slug"] == wk_arg), None)
            if not match:
                valid = ", ".join(w["slug"] for w in WEEKEND_OUTING_CATALOG)
                console.print(f"[bold red]✘ Unknown weekend slug '{wk_arg}'. Valid:[/bold red] all, next, {valid}")
                sys.exit(1)
            brief = build_holiday_brief(series_slug, match, setting="outdoor")
            _print_brief(brief)
            payload = brief
    elif args.holiday:
        all_items = HOLIDAY_CATALOG + WEEKEND_OUTING_CATALOG
        match = next((h for h in all_items if h["slug"] == args.holiday.strip().lower()), None)
        if not match:
            valid = ", ".join(h["slug"] for h in all_items)
            console.print(f"[bold red]✘ Unknown slug '{args.holiday}'. Valid:[/bold red] {valid}")
            sys.exit(1)
        nxt = _resolve_next_occurrence(match, ref_date) if match in HOLIDAY_CATALOG else None
        brief = build_holiday_brief(series_slug, match, nxt, setting=args.setting)
        payload = brief
        _print_brief(brief)
    else:
        upcoming: List[Tuple[int, dt.date, Dict[str, Any]]] = []
        for it in HOLIDAY_CATALOG:
            nxt = _resolve_next_occurrence(it, ref_date)
            delta = (nxt - ref_date).days
            if 0 <= delta <= args.upcoming_days:
                upcoming.append((delta, nxt, it))
        upcoming.sort(key=lambda x: x[0])
        briefs: List[Dict[str, Any]] = []
        console.print(
            f"[bold cyan]📅 Lịch Lễ Tết & Mùa Việt Nam sắp tới ({ref_date.isoformat()} +{args.upcoming_days}d | {series_slug} | setting={args.setting})[/bold cyan]"
        )
        if not upcoming:
            console.print("  (Không có dịp lễ lớn trong cửa sổ ngày này — tập trung 55% Trong nhà + 15% Cuối tuần đi chơi ngoài trời + 10% FB Trend!)")
        for delta, nxt, it in upcoming:
            b = build_holiday_brief(series_slug, it, nxt, setting=args.setting)
            b["days_until"] = delta
            briefs.append(b)
            _print_brief(b)
        payload = {"reference_date": ref_date.isoformat(), "upcoming_days": args.upcoming_days, "briefs": briefs}

    if args.export_json and payload is not None:
        out_p = Path(args.export_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        console.print(f"\n[bold green]✔ Exported brief JSON -> {out_p}[/bold green]")


if __name__ == "__main__":
    main()
