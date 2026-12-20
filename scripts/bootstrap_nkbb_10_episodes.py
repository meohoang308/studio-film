"""
Bootstrap, Compile & Audit 10 New Zero-Duplication Episodes (`ep03` .. `ep12`)
for `series/nhat-ky-bo-bim/` (*"Nhật Ký Bố Bỉm"*).

Also writes:
  - `character_intro_ledger.json` updated with canonical_episode_order (`ep01..ep12`)
  - Per-episode `packaging_meta.json` (UTF-8 safe hook/payoff/thumbnail config)
  - Per-episode `post_package_epXX/02_BAI_DANG_VIDEO_EPXX_FB_YOUTUBE.md` & `.txt`
  - Master 12-day posting schedule `series/nhat-ky-bo-bim/LICH_DANG_12_TAP_VA_3_BAI_ANH.md` & `.txt`
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
SERIES_SLUG = "nhat-ky-bo-bim"
SERIES_DIR = WORKSPACE_ROOT / "series" / SERIES_SLUG


EPISODES_SPECS: List[Dict[str, Any]] = [
    # ------------------------------------------------------------------ EP03
    {
        "ep_num": 3,
        "episode_id": "ep03_nuoc_mat_ca_sau_tat_trong_1_giay",
        "title_vi": "Nước Mắt Cá Sấu Tắt Phụt Trong 0.2 Giây",
        "title_en": "Crocodile Tears Off-Switch in 0.2 Seconds",
        "viral_archetype": "fake_cry_instant_switch",
        "hero_prop_tag": "tv_remote_crib_rail",
        "payoff_gesture_tag": "fake_cry_instant_two_teeth_grin_grab",
        "social_caption_vi": "Đang mếu máo ăn vạ mà thấy đúng vật báu cái tắt phụt trong 0.2 giây 😂",
        "set_id": "SET_BEDROOM_CRIB",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 03",
            "hook_line1": "ĐANG MẾU MÁO ĂN VẠ ĐÒI BẾ",
            "hook_line2": "THẤY ĐÚNG VẬT BÁU TẮT PHỤT TRONG 0.2 GIÂY!",
            "payoff_caption": "Tắt chế độ khóc sang cười 2 răng sữa siêu tốc!",
            "thumb_line1": "NƯỚC MẮT CÁ SẤU TẮT PHỤT",
            "thumb_line2": "KHI THẤY ĐÚNG ĐIỀU KHIỂN TV!",
            "thumb_shot": "ep03_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Đang mếu máo ăn vạ mà thấy đúng vật báu cái tắt phụt trong 0.2 giây 😂📺\n\n"
                "Bố Minh dỗ bằng gấu bông rõ xinh thì lắc đầu mếu máo, vừa đặt cái điều khiển tivi lên thành cũi cái ông tướng bật chế độ cười hé 2 răng sữa vồ lấy nhanh hơn chớp luôn ạ!\n\n"
                "Các mẹ ở nhà có đang nuôi 'diễn viên nhí' chuyên khóc giả tạo thế này không?! 👇✨\n\n"
                "#NhatKyBoBim #BeDau #BoMinh #NuocMatCaSau #EmBeDangYeu #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Các cô chú chấm diễn xuất 'nước mắt cá sấu' của thanh niên Đậu mấy giải Oscar đây ạ? 😂👇",
            "yt_title_1": "Em bé đang khóc ăn vạ thấy điều khiển TV tắt phụt trong 0.2 giây 😂 #Shorts",
            "yt_title_2": "Nước mắt cá sấu của bé 9 tháng và pha quay xe siêu tốc 📺😂 #Shorts",
            "yt_desc": (
                "Bố Minh mang gấu bông dỗ mãi không nín, vừa đặt chiếc điều khiển TV lên thành cũi thì Bé Đậu 9 tháng lập tức tắt chế độ khóc ăn vạ, bật cười 2 răng sữa lao ra vồ lấy trong 0.2 giây! 😂📺\n\n"
                "👉 Bé nhà bạn mê món 'đồ chơi cấm' nào nhất trong nhà? Bình luận cho nhà Đậu biết nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm để xem chuyện vui gia đình mỗi tối 19:45!\n\n"
                "#Shorts #NhatKyBoBim #BeDau #BoMinh #EmBeDangYeu #HaiGiaDinh #BoBimSua"
            ),
            "yt_tags": "nhật ký bố bỉm, bé đậu, bố minh, nước mắt cá sấu, em bé giả vờ khóc, điều khiển tivi, em bé đáng yêu, hài gia đình, youtube shorts việt nam, chuyện nhà bố bỉm",
            "yt_pinned": "Chuyển cảnh từ mếu máo sang cười 2 răng sữa chỉ mất đúng 0.2 giây 😂 Bé nhà cô chú có thế không ạ?",
        },
        "shots": [
            {
                "shot_id": "ep03_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left seated on the edge of the rumpled light-grey queen bed leaning beside the wooden baby crib holding up a small beige plush bear",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Nín đi, gấu bông đây mà!",
                        "delivery_note": "gentle weary soothing warm everyday Hanoi young father tone",
                        "action_beat": "gently bounces the small plush bear beside the wooden crib rail trying patiently to cheer up the fussing baby",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right sitting upright inside the natural beechwood slatted baby crib (rail top 88cm) wearing his soft cream bear-ear snap romper with a dramatic dry fake-crying pouty lower lip",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits inside the wooden crib with zero real tears, dramatically scrunching his brows and jutting out his rosy lower lip in an exaggerated fake-crying pout while pushing the plush bear away with one chubby hand",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in bright natural morning daylight inside the locked master bedroom REF_SET_BEDROOM_CRIB (oak nightstand left with thermos and formula tin, rumpled grey queen bed center-left, natural beechwood slatted baby crib flush on right beside curtained window): on the left sits handsome 27yo @BoMinh (soft cream-white waffle-knit crewneck) on the bed edge holding up a soft plush bear; on the right inside the wooden slatted baby crib sits chubby 9-month @BeDau (cream bear-ear romper) with a comical dry fake-crying pouty lower lip and zero tears ignoring the bear.",
            },
            {
                "shot_id": "ep03_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight waist-up handheld frame inside the wooden slatted crib with only dad's cream sleeve and plush bear edge visible on far left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): holds his dramatic dry fake-cry pout; Beat 2 (1.2s-2.5s): pauses completely still for 0.5s, peeks cunningly sideways through one half-open sparkling eye checking dad's reaction; Beat 3 (2.5s-4.0s): spots the boring plush bear and deliberately sticks his rosy lower lip out even further with strictly closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld iPhone frame zoomed onto chubby 9-month @BeDau inside the natural beechwood slatted baby crib (nightstand and left half of bed completely cropped out off-frame left): rosy mochi cheeks, dry sparkling dark eyes peeking mischievously sideways mid-fake-pout, chubby fingers gripping the wooden crib rail, soft edge of @BoMinh's cream waffle-knit sleeve and plush bear visible on far left, curtained bedroom window cleanly legible in background right.",
            },
            {
                "shot_id": "ep03_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left-center tight waist-up framing sitting defeated on bed edge setting a black plastic TV remote control near the crib rail edge",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Thôi bố chịu thua ông tướng.",
                        "delivery_note": "amused defeated exhale sigh, casual warm Hanoi young father voice",
                        "action_beat": "lets out a gentle amused sigh, sets the plush bear down on the grey duvet, and casually pulls a black plastic TV remote out of his pocket resting it near the wooden crib rail while smiling helplessly",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right waist-up inside the wooden crib suddenly locking huge wide eyes onto the black TV remote",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "mid-pout freezes completely motionless the instant the black plastic TV remote appears in dad's hand, widening both dark boba eyes in stunned laser focus with lips closed",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up handheld two-shot across the wooden crib rail (far left nightstand cropped out): on the left-center sits @BoMinh (soft cream-white waffle-knit crewneck) looking amused and defeated as he pulls a black plastic TV remote near the crib rail; on the right inside the wooden slatted crib sits @BeDau frozen mid-pout with huge wide sparkling eyes locked straight onto the black TV remote.",
            },
            {
                "shot_id": "ep03_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left tight waist-up watching stunned in comic disbelief as baby transforms instantly",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth closed raising both eyebrows in hilarious stunned disbelief as the baby snatches the black TV remote from his fingers",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center tight chest-up inside the crib leaning eagerly forward grabbing the black TV remote with a huge beaming two-milk-teeth grin",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-0.8s): drops the fake pout in 0.2s flat; Beat 2 (0.8s-3.0s): bursts into an irresistibly radiant beaming baby smile showing two tiny lower milk teeth while lunging both chubby hands to snatch the black TV remote triumphantly; Beat 3 (3.0s-5.0s): hugs the TV remote proudly against his chest glancing triumphantly toward mom's phone lens",
                    },
                ],
                "still_composition_brief": "Tight stepped-in close two-shot right over the natural wooden crib rail filling 75% of the vertical 9:16 mobile frame: on the right-center chubby 9-month @BeDau (cream bear-ear romper) has completely abandoned fake crying and beams with a radiant joyful smile showing two tiny lower milk teeth grabbing the black plastic TV remote with both chubby hands; on the left @BoMinh watches with wide eyes and closed lips in hilarious disbelief.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP04
    {
        "ep_num": 4,
        "episode_id": "ep04_tieu_chuan_kep_cua_ba_noi",
        "title_vi": "Tiêu Chuẩn Kép Của Bà Khi Cháu Cưng Làm Đổ",
        "title_en": "Grandma Double Standard When Baby Flips the Snack Bowl",
        "viral_archetype": "grandma_double_standard",
        "hero_prop_tag": "plastic_snack_bowl_puffs",
        "payoff_gesture_tag": "baby_flips_bowl_grandma_claps_dad_frozen",
        "social_caption_vi": "Bố làm rơi một viên bị mắng, cháu cưng đổ nguyên bát lại được vỗ tay 🤣",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 04",
            "hook_line1": "BỐ ĐÁNH RƠI 1 VIÊN BÁNH BỊ MẮNG",
            "hook_line2": "CHÁU CƯNG ÚP NGUYÊN BÁT LẠI ĐƯỢC VỖ TAY!",
            "payoff_caption": "Vị trí của bố Minh trong nhà chính thức tụt xuống đáy!",
            "thumb_line1": "TIÊU CHUẨN KÉP CỦA BÀ",
            "thumb_line2": "CHÁU ĐỔ CẢ BÁT VẪN ĐƯỢC KHEN!",
            "thumb_shot": "ep04_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Bố làm rơi một viên bị mắng, cháu cưng đổ nguyên bát lại được vỗ tay 🤣👵\n\n"
                "Tập 04 chính thức chào đón Bà Mai lên sóng! Bố Minh vừa lỡ tay rơi đúng một hạt bánh ăn dặm đã bị bà mắng lớn tướng còn hậu đậu — quay sang thanh niên Bé Đậu úp thẳng cả bát xuống thảm thì bà vỗ tay khen 'cháu bà khỏe tay thế' luôn ạ 😅\n\n"
                "Có ông bố bà mẹ nào ở nhà cũng bị rớt hạng từ ngày có cháu giống Bố Minh không, điểm danh nhẹ cái ạ! 👇😂\n\n"
                "#NhatKyBoBim #BaMai #BeDau #BoMinh #TieuChuanKep #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Từ ngày Bé Đậu ra đời là vị trí của Bố Minh trong mắt Bà Mai tụt thẳng xuống hạng bét luôn rồi các bác ơi 😂👇",
            "yt_title_1": "Tiêu chuẩn kép của bà nội: bố rơi 1 viên bị mắng, cháu úp cả bát được khen 🤣 #Shorts",
            "yt_title_2": "Khi bà cưng cháu hết mực và cái kết cho ông bố trẻ 😂👵 #Shorts",
            "yt_desc": (
                "Cảnh tượng quen thuộc ở mọi gia đình Việt Nam: Bố Minh vừa lỡ rơi 1 hạt bánh ăn dặm đã bị Bà Mai lườm mắng, ngay sau đó Bé Đậu 9 tháng úp gọn cả bát bánh xuống thảm thì Bà Mai lại vỗ tay khen nức nở! 🤣👵\n\n"
                "👉 Gia đình bạn có 'tiêu chuẩn kép' đáng yêu thế này không? Bình luận chia sẻ cùng nhà Đậu nhé!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BaMai #BeDau #BoMinh #HaiGiaDinh #GiaDinhVietNam"
            ),
            "yt_tags": "nhật ký bố bỉm, bà mai, bé đậu, bố minh, tiêu chuẩn kép, bà nội cưng cháu, bà ngoại cưng cháu, hài gia đình, em bé đáng yêu, youtube shorts việt nam",
            "yt_pinned": "Chào đón Bà Mai chính thức lên sóng Tập 04! 🎉 Cô chú thấy ánh mắt tuyệt vọng của Bố Minh có thương không ạ? 😂👇",
        },
        "shots": [
            {
                "shot_id": "ep04_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_ba_mai",
                        "position_hint": "left seated on the edge of the light-beige fabric L-sofa wearing lightweight reading glasses and dusty-rose linen home blouse, wagging one playfully scolding finger toward dad",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Lớn tướng rồi còn đánh rơi!",
                        "delivery_note": "amused playful mock-scolding warm Hanoi grandmother tone",
                        "action_beat": "leans forward slightly on the beige sofa edge peering over her thin reading glasses and wagging her right index finger playfully at dad while pointing down at one tiny puff dropped on the playmat",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright on the interlocking cream-and-grey EVA foam playmat holding a pastel pink plastic bowl filled with puffed baby snacks",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits calmly in the center holding his pastel bowl of puffed snacks with both chubby hands, watching grandma scold dad with wide curious boba eyes and closed lips",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right sitting cross-legged on the EVA playmat hastily picking up one single tiny baby puff from the mat with a sheepish guilty expression",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth closed shrinking his shoulders sheepishly as he pinches one tiny fallen puff off the EVA playmat under grandma's mock-scolding gaze",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in bright afternoon daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (sheer balcony curtain back-left, beige L-sofa with white muslin cloth left-back, interlocking EVA playmat center floor, walnut TV console right): on the left sits cheerful 56yo @BaMai (thin metal reading glasses, short-waved dark hair with subtle silver highlights, dusty-rose linen home blouse) on the sofa edge wagging a playful scolding finger; in the center sits chubby 9-month @BeDau (cream bear-ear romper) holding a pastel plastic snack bowl full of puffs; on the right sits @BoMinh (cream waffle-knit crewneck) sheepishly picking up one single dropped puff off the mat.",
            },
            {
                "shot_id": "ep04_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight medium-close handheld frame on the EVA playmat gripping his pastel plastic snack bowl with both chubby hands",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): glances right at dad getting scolded and blinks once slowly; Beat 2 (1.2s-2.5s): looks down intently at his full pastel bowl of puffed snacks gripping both rims firmly; Beat 3 (2.5s-4.0s): lifts the snack bowl slightly higher with a mischievous calm baby stare and tightly closed lips ready to tip it over",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld iPhone shot centered on chubby 9-month @BeDau seated on the EVA playmat (outer edges of sofa and dad's body cropped cleanly off-frame): both chubby hands firmly hold the pastel plastic snack bowl filled with beige puffed snacks, sparkling dark eyes looking down mischievously at the bowl, soft edge of @BaMai's dusty-rose sleeve on far left and @BoMinh's cream sleeve edge on far right.",
            },
            {
                "shot_id": "ep04_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_ba_mai",
                        "position_hint": "left tight waist-up leaning happily toward baby clapping both hands warmly in pure delight",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Úi giời, cháu bà khỏe tay thế!",
                        "delivery_note": "warm doting delighted cheerful Hanoi grandmother voice",
                        "action_beat": "claps both hands enthusiastically with a huge warm crinkle-eye grandmother smile cheering as the baby flips the entire bowl of puffs onto the playmat",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center tight waist-up having just flipped the pastel plastic bowl completely upside-down scattering puffed snacks across the EVA mat",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "deliberately flips the pastel plastic bowl upside-down dumping all the puffed snacks across the EVA mat, then beams proudly at grandma with softly closed smiling lips",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring the left-center of the EVA playmat (right-side walnut TV console and dad cleanly cropped out off-frame right so zero character vanishes!): on the left beams 56yo @BaMai (thin reading glasses, dusty-rose linen blouse) clapping both hands in utter adoration; on the right-center sits chubby 9-month @BeDau having just flipped the pastel bowl completely upside-down surrounded by dozens of scattered puffed snacks on the mat.",
            },
            {
                "shot_id": "ep04_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 6,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_ba_mai",
                        "position_hint": "left tight waist-up clapping happily showering affection on the baby",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "continues clapping and smiling warmly with closed lips nodding affectionately at the baby",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated amid scattered puffs happily clapping his chubby little hands",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "claps both chubby hands proudly in the middle of the spilled puffs with a radiant two-milk-teeth baby grin",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right tight waist-up turning slowly straight toward mom's phone camera with an utterly deadpan betrayed stare",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth tightly closed, glances once down at the pile of spilled puffs and once at cheering grandma, then turns straight into mom's phone lens with a completely deadpan defeated stare and slow blink",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot closer on the EVA playmat filling 75% of the vertical 9:16 mobile frame: on the left @BaMai beams clapping fondly; in the center chubby @BeDau claps delightedly behind his overturned pastel bowl and scattered puffs; on the right handsome @BoMinh stares straight into the iPhone camera with closed lips and hilarious deadpan disbelief.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP05
    {
        "ep_num": 5,
        "episode_id": "ep05_goi_bo_khong_thua_nghe_tieng_boc_banh",
        "title_vi": "Gọi Bố Mười Lần Điếc Đặc, Nghe Tiếng Túi Bánh Quay Đầu Tia Chớp",
        "title_en": "Ignores Dad Ten Times Then Laser-Locks Onto Snack Bag Crinkle",
        "viral_archetype": "selective_keyword_hearing",
        "hero_prop_tag": "crinkly_snack_pouch_wrapper",
        "payoff_gesture_tag": "ignore_dad_180_laser_snap_to_snack_bag",
        "social_caption_vi": "Gọi bố mười câu điếc đặc mà nghe tiếng sột soạt túi bánh quay đầu tia chớp 😭",
        "set_id": "SET_KITCHEN_HIGHCHAIR",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 05",
            "hook_line1": "GỌI 'BỐ' MƯỜI LẦN LÀM NGƠ",
            "hook_line2": "MẸ VỪA BÓC TÚI BÁNH QUAY ĐẦU TỐC ĐỘ ÁNH SÁNG!",
            "payoff_caption": "Thính lực hệ chọn lọc chỉ bắt sóng đồ ăn!",
            "thumb_line1": "GỌI BỐ KHÔNG THÈM NHÌN",
            "thumb_line2": "NGHE TIẾNG TÚI BÁNH QUAY PHẮT!",
            "thumb_shot": "ep05_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Gọi bố mười câu điếc đặc mà nghe tiếng sột soạt túi bánh quay đầu tia chớp 😭🍪\n\n"
                "Bố Minh quỳ cạnh ghế ăn dặm năn nỉ gọi tiếng 'bố' muốn hụt hơi mà thanh niên Đậu mặt tỉnh bơ như không nghe thấy gì... Ấy thế mà Mẹ Linh vừa đứng góc bếp bóp nhẹ túi bánh dâu sột soạt một phát là quay ngoắt 90 độ giơ hai tay cầu cứu luôn ạ 😂\n\n"
                "Bé nhà các bác có sở hữu 'đôi tai chọn lọc' chỉ bắt sóng tiếng xé vỏ bánh thế này không?! 👇✨\n\n"
                "#NhatKyBoBim #MeLinh #BoMinh #BeDau #ThinhLucChonLoc #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Mẹ Linh chính thức lên sóng Tập 05 với chiêu 'sột soạt túi bánh' hạ gục Bố Minh trong 1 giây 😂👇",
            "yt_title_1": "Gọi bố 10 lần không thưa, nghe mẹ bóc túi bánh quay đầu tốc độ ánh sáng 😭 #Shorts",
            "yt_title_2": "Thính lực chọn lọc của em bé 9 tháng khiến bố cạn lời 😂🍪 #Shorts",
            "yt_desc": (
                "Bố Minh cố gắng dạy Bé Đậu gọi 'bố' nhưng nhận lại sự lạnh lùng tuyệt đối. Ngay khoảnh khắc Mẹ Linh bóp nhẹ túi bánh dâu sau quầy bếp, thanh niên 9 tháng lập tức quay phắt sang vươn tay cực nhanh! 😂🍪\n\n"
                "👉 'Từ khóa' nào khiến bé nhà bạn quay đầu nhanh nhất? Comment bên dưới nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #MeLinh #BeDau #BoMinh #EmBeDangYeu #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, mẹ linh, bố minh, bé đậu, gọi bố không thưa, bóc túi bánh, em bé đáng yêu, hài gia đình, youtube shorts việt nam, ghế ăn dặm",
            "yt_pinned": "Chào đón Mẹ Linh lên sóng Tập 05! 🎉 Cô chú thấy độ phũ của Bé Đậu với Bố Minh có đau lòng không ạ? 😂👇",
        },
        "shots": [
            {
                "shot_id": "ep05_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left crouching eagerly beside the white-and-beechwood baby feeding highchair pointing playfully to his own chest trying to get baby's attention",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Đậu ơi, gọi tiếng bố xem nào!",
                        "delivery_note": "cheerful doting hopeful Hanoi young father voice",
                        "action_beat": "crouches down to eye level beside the left side of the highchair pointing warmly at himself with an eager hopeful smile while coaxing the baby to look at him",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright in the white-and-beechwood highchair wearing his cream bear-ear romper, staring completely straight ahead ignoring dad on the left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits totally motionless staring blankly straight ahead ignoring dad's waving hand on the left with a dead-serious blank baby expression and closed lips",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right standing casually beside the oak dining table holding a sealed pastel-pink crinkly baby-biscuit snack pouch while watching amused",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "watches dad's failed attempt with an amused stifled closed-lip crescent smile holding a pastel crinkly snack pouch casually in both hands",
                    },
                ],
                "still_composition_brief": "Wide candid morning view inside the exact locked open kitchen and dining room REF_SET_KITCHEN_HIGHCHAIR (white refrigerator far left, white kitchen counter with kettle and bottle sterilizer behind, white-and-beechwood baby highchair center, oak dining table right): on the left crouches handsome 27yo @BoMinh (cream waffle-knit crewneck) eagerly pointing at himself; in the center sits chubby 9-month @BeDau (cream bear-ear romper) in the highchair staring blankly ahead ignoring dad; on the right stands pretty 25yo @MeLinh (blush-cream knit cardigan over white tee, chestnut-brown half-up claw-clip hair) smiling playfully holding a pastel-pink baby biscuit snack pouch.",
            },
            {
                "shot_id": "ep05_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight chest-up handheld frame inside the white highchair with only dad's pleading hand waving softly on far left edge",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.5s): sits utterly unbothered like a tiny Zen monk ignoring dad's hand waving on the far left; Beat 2 (1.5s-2.8s): executes one slow unhurried blink without moving his eyes toward dad; Beat 3 (2.8s-4.0s): tiny faint ear-perk pause with lips softly closed as a quiet wrapper crinkle sounds off-right",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld iPhone shot centered on chubby 9-month @BeDau seated in the white highchair (left fridge and right dining chairs cropped cleanly off-frame): unbothered deadpan baby face with rosy mochi cheeks staring calmly straight ahead, soft edge of @BoMinh's hand on far left edge, white kitchen backsplash softly legible behind.",
            },
            {
                "shot_id": "ep05_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "left-third waist-up edge in the highchair starting to perk up sharply toward mom",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "freezes for 0.4s at the crinkling sound, widening his huge dark boba eyes as his head begins turning sharply right toward mom with closed lips",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right-center tight waist-up smiling mischievously as she gently squeezes the pastel-pink crinkly baby-biscuit pouch between her fingers",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ai ăn bánh dâu thì quay lại.",
                        "delivery_note": "sweet playful teasing bright Hanoi young mother voice",
                        "action_beat": "crinkles the pastel-pink baby-biscuit pouch gently twice with a playful crescent-eye smile and tilts her head lightly toward the baby",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring the right-center of the dining zone (left floor where dad crouches is 100% cropped off-frame left!): on the left third sits @BeDau waist-up in his white highchair widening his eyes; dominating the right-center waist-up stands pretty 25yo @MeLinh (blush-cream knit cardigan over white tee, chestnut half-up claw-clip hair) playfully crinkling a pastel-pink strawberry baby-biscuit pouch beside the oak dining table.",
            },
            {
                "shot_id": "ep05_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left tight waist-up slumping his shoulders in comical heartbreak watching baby ignore him completely",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth closed letting both hands drop in dramatic comic defeat as baby turns his back completely to lunge toward mom's snack bag",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center waist-up in highchair twisting enthusiastically 90 degrees right with beaming two-teeth smile and both chubby arms outstretched toward mom's snack pouch",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "whips his head and torso enthusiastically toward @MeLinh on the right with huge sparkling eyes, a beaming joyful baby smile, and both chubby hands reaching eagerly for the biscuit pouch",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right tight waist-up laughing silently covering a bit of her grin while holding the biscuit pouch triumphantly",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "smiles victoriously with closed lips giving the baby a proud affectionate nod as she holds the snack pouch just within reach",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot across the highchair tray filling 75% of the vertical 9:16 mobile frame: on the left @BoMinh slumps heartbroken with closed lips; in the center chubby 9-month @BeDau twists eagerly 90 degrees right with sparkling eyes, beaming two-teeth grin, and both chubby arms reaching straight for the pastel biscuit pouch held by laughing @MeLinh on the right.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP06
    {
        "ep_num": 6,
        "episode_id": "ep06_cun_mochi_cam_chiu_lam_goi_om",
        "title_vi": "Phận Làm Boss Từ Ngày Nhà Có Em Bé 9 Tháng",
        "title_en": "Fluffy Pomeranian Resigned to Being Baby's Soft Pillow",
        "viral_archetype": "pet_babysitter_sacrifice",
        "hero_prop_tag": "plush_squeaky_bone_toy",
        "payoff_gesture_tag": "baby_rests_cheek_on_pomeranian_dog_sighs",
        "social_caption_vi": "Từ ngày có em bé chín tháng là cún cưng kiêm luôn chức gối bông chịu trận 🐶",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 06",
            "hook_line1": "NGÀY XƯA LÀ BOSS SANG CHẢNH",
            "hook_line2": "NAY KIÊM LUÔN CHỨC GỐI BÔNG CHO BÉ ĐẬU!",
            "payoff_caption": "Ánh mắt cầu cứu mẹ Linh của cún Mochi!",
            "thumb_line1": "PHẬN LÀM BOSS KHI NHÀ CÓ EM BÉ",
            "thumb_line2": "CÚN MOCHI CAM CHỊU LÀM GỐI BÔNG!",
            "thumb_shot": "ep06_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Từ ngày có em bé chín tháng là cún cưng kiêm luôn chức gối bông chịu trận 🐶☁️\n\n"
                "Chính thức cho cún Phốc Sóc Mochi lên sóng Tập 06! Đang nằm nghỉ trưa yên bình bên cục xương bông thì thấy thanh niên Đậu bò thẳng tới vỗ vỗ rồi tì nguyên cái má bánh bao lên lưng... Mochi nằm im chịu trận hiền khô xong ngước ánh mắt cầu cứu Mẹ Linh nhìn cưng muốn xỉu luôn ạ 🥺💛\n\n"
                "Nhà các bác có cặp 'em bé + thú cưng' tình cảm siêu cưng thế này không?! 👇✨\n\n"
                "#NhatKyBoBim #CunMochi #BeDau #MeLinh #Pomeranian #EmBeVaThuCung #ReelsVietNam"
            ),
            "fb_seeding": "Đôi mắt tròn xoe cầu cứu của cục bông Mochi cuối clip có ai nỡ không thương không các cô chú ơi 🥺🐶👇",
            "yt_title_1": "Phận làm Boss khi nhà có em bé 9 tháng: cún bông cam chịu làm gối ôm 🐶☁️ #Shorts",
            "yt_title_2": "Ánh mắt cầu cứu của cún Phốc Sóc khi bị Bé Đậu biến thành gối bông 🥺 #Shorts",
            "yt_desc": (
                "Cún Phốc Sóc kem trắng Mochi chính thức lên sóng Tập 06! Khi Bé Đậu 9 tháng bò tới vỗ nhẹ rồi tì má lên bộ lông trắng muốt như cục bông gòn, Mochi hiền khô nằm im chịu trận rồi liếc mắt cầu cứu Mẹ Linh siêu đáng yêu! 🐶💛\n\n"
                "👉 Bạn chấm độ dễ thương của cặp đôi Bé Đậu & cún Mochi mấy điểm? Bình luận nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #CunMochi #BeDau #Pomeranian #EmBeDangYeu #GiaDinhVietNam"
            ),
            "yt_tags": "nhật ký bố bỉm, cún mochi, bé đậu, phốc sóc pomeranian, em bé và chó cưng, chó làm gối cho bé, em bé đáng yêu, thú cưng đáng yêu, youtube shorts việt nam",
            "yt_pinned": "Chào đón cục bông Mochi ra mắt Tập 06! 🐶 Cô chú chấm độ hiền của Mochi mấy điểm trên thang 10 đây ạ? ❤️👇",
        },
        "shots": [
            {
                "shot_id": "ep06_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "left-center lying peacefully on all four real tucked dog paws on the EVA foam playmat beside a small beige plush bone toy (26cm compact size, strictly smaller than 43cm sofa seat)",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "lies calmly on all four tucked paws on the EVA playmat with dark button eyes widening slightly as the baby crawls closer",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center crawling happily on hands and knees across the EVA foam playmat heading straight toward the fluffy cream Pomeranian",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "crawls gently across the EVA mat grinning with bright sparkling dark boba eyes locked affectionately onto the fluffy cream dog",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right seated casually on the beige sofa cushion edge watching warmly with an amused smile",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Mochi toang rồi, khách quý tới kìa!",
                        "delivery_note": "warm playful affectionate bright Hanoi young mother voice",
                        "action_beat": "smiles warmly sitting on the beige sofa edge glancing affectionately between the crawling baby and the fluffy cream dog",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in bright afternoon daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (sheer balcony curtain back-left, beige L-sofa with white muslin cloth, EVA foam playmat center, walnut TV console right): on the left-center of the EVA mat lies tiny fluffy cream-white Pomeranian @ThuCungMochi (26cm, strictly real 4-legged house dog lying calmly on four tucked paws beside a small plush bone toy); in the center crawls chubby 9-month @BeDau (cream bear-ear romper) beaming happily toward the fluffy dog; on the right sits pretty 25yo @MeLinh (blush-cream knit cardigan over white tee, half-up claw-clip hair) watching amused from the sofa edge.",
            },
            {
                "shot_id": "ep06_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "left tight floor-level close shot lying patiently on four tucked paws on the EVA mat",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "stays completely patient and gentle on four tucked paws, blinking his round black button eyes calmly as baby pats his fluffy cream back",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight floor-level close shot kneeling/sitting beside Mochi gently patting the fluffy cream fur with one chubby hand",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.5s): pats the fluffy cream fur very gently twice with curious wide eyes; Beat 2 (1.5s-2.8s): pauses 0.5s smiling softly realizing how cloud-soft the fur feels; Beat 3 (2.8s-4.0s): leans gently closer toward Mochi with closed peaceful lips",
                    },
                ],
                "still_composition_brief": "Tight low floor-level handheld two-shot on the cream-and-grey EVA foam playmat (sofa top and mom on far right cleanly cropped out off-frame right): on the left lies compact 26cm fluffy cream-white Pomeranian @ThuCungMochi patiently on four tucked paws beside his plush bone; on the right sits chubby 9-month @BeDau (cream bear-ear romper) gently patting Mochi's fluffy cotton-ball fur with tiny chubby fingers.",
            },
            {
                "shot_id": "ep06_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "left-center lying gently on four tucked paws on the EVA playmat with baby resting cheek softly next to his fluffy side",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "stays completely still and gentle like a patient fluffy cloud while turning his dark button eyes slightly toward mom",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center lying on his tummy on the EVA mat resting one chubby rosy cheek gently against Mochi's soft fluffy flank",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "nestles his chubby mochi cheek comfortably against the fluffy cream fur closing his eyes halfway in pure bliss with relaxed closed lips",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right waist-up crouching near the mat smiling fondly watching the gentle duo",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Nằm im chịu trận luôn mới thương!",
                        "delivery_note": "soft tender amused Hanoi young mother voice",
                        "action_beat": "crouches warmly on the right resting her chin lightly on one hand smiling lovingly at how patient the little Pomeranian is",
                    },
                ],
                "still_composition_brief": "Stepped-in medium floor-level three-shot on the EVA playmat in natural daylight: left-center tiny fluffy 26cm cream Pomeranian @ThuCungMochi lies patiently on four tucked paws while chubby 9-month @BeDau in center nestles his rosy cheek gently beside Mochi's fluffy fur; on the right crouches pretty 25yo @MeLinh (blush-cream cardigan, claw clip) smiling tenderly at the pair.",
            },
            {
                "shot_id": "ep06_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "left-center close floor-level frame lying flat on four tucked paws letting out a tiny resigned puppy sigh staring straight at camera",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "lets out one adorable gentle resigned sigh resting his fluffy chin down on his front paws while locking huge round dark button eyes straight onto the phone lens in comical silent plea",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right close floor-level frame happily hugging Mochi's soft side patting gently with one chubby hand",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "smiles peacefully with eyes half-closed resting his rosy cheek beside Mochi's fluffy fur and giving one slow sleepy pat with his chubby hand",
                    },
                ],
                "still_composition_brief": "Tight floor-level close two-shot filling 75% of the vertical 9:16 mobile frame (mom on right cropped cleanly off-frame): on the left-center tiny fluffy cream Pomeranian @ThuCungMochi rests his chin resignedly on his front paws staring straight into the iPhone lens with hilarious helpless puppy eyes; on the right chubby 9-month @BeDau rests his rosy mochi cheek blissfully against Mochi's fluffy side.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP07
    {
        "ep_num": 7,
        "episode_id": "ep07_hai_bo_con_ngu_gat_dong_bo_100",
        "title_vi": "Gen Di Truyền Không Trượt Phát Nào Khi Hai Bố Con Cùng Sập Nguồn",
        "title_en": "100% Synchronized Dad and Baby Sleeping Pose Copycat",
        "viral_archetype": "copycat_dad_nap_sync",
        "hero_prop_tag": "open_picture_storybook",
        "payoff_gesture_tag": "synchronized_mirror_pose_roll_over",
        "social_caption_vi": "Nhờ chồng vào ru con ngủ rồi mở cửa thấy bản sao y đúc từng milimet 🌙",
        "set_id": "SET_BEDROOM_CRIB",
        "lighting_mode": "night",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 07",
            "hook_line1": "NHỜ BỐ VÀO ĐỌC TRUYỆN RU CON NGỦ",
            "hook_line2": "15 PHÚT SAU MỞ CỬA THẤY BẢN SAO Y ĐÚC!",
            "payoff_caption": "Nghiêng đầu cùng một nhịp không lệch nửa giây!",
            "thumb_line1": "GEN DI TRUYỀN KHÔNG TRƯỢT PHÁT NÀO",
            "thumb_line2": "HAI BỐ CON SẬP NGUỒN Y HỆT NHAU!",
            "thumb_shot": "ep07_sc01_sh02",
        },
        "social_post": {
            "fb_body": (
                "Nhờ chồng vào ru con ngủ rồi mở cửa thấy bản sao y đúc từng milimet 🌙😴\n\n"
                "Bố Minh xung phong cầm sách tranh vào đọc truyện ru Bé Đậu ngủ. Mẹ Linh rửa bát xong mở cửa phòng nhìn vào thì thấy hai bố con đã sập nguồn cùng một tư thế: cùng vắt tay trái lên trán, cùng tì má phúng phính và còn... quay đầu đồng bộ y hệt nhau luôn ạ 😂❤️\n\n"
                "Nhà các mẹ có 'bản photo thu nhỏ' của bố chuẩn 100% thế này không, tag chồng vào nhận hàng đi ạ! 👇✨\n\n"
                "#NhatKyBoBim #BoMinh #BeDau #MeLinh #GenDiTruyen #BanSaoCuaBo #ReelsVietNam"
            ),
            "fb_seeding": "Đúng kiểu mẹ mang nặng đẻ đau 9 tháng 10 ngày mà tướng ngủ sao chép 100% của ông bố luôn các mẹ ơi 😂👇",
            "yt_title_1": "Nhờ bố vào ru con ngủ và cái kết bản sao y đúc từng milimet 🌙😴 #Shorts",
            "yt_title_2": "Khi hai bố con ngủ gật đồng bộ 100% không lệch nửa giây 😂❤️ #Shorts",
            "yt_desc": (
                "Mẹ Linh nhờ Bố Minh đọc truyện ru Bé Đậu 9 tháng ngủ, 15 phút sau mở cửa phòng ngủ thấy cả hai bố con đã sập nguồn cùng một tư thế y hệt nhau từ cánh tay đến cái nghiêng đầu đồng bộ! 🌙😴\n\n"
                "👉 Bé nhà bạn ngủ có giống y đúc bố hay giống mẹ? Comment bên dưới cho vui nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #BeDau #MeLinh #GiaDinhVietNam #EmBeDangYeu"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, bé đậu, mẹ linh, hai bố con ngủ giống nhau, gen di truyền, bản sao của bố, em bé ngủ đáng yêu, youtube shorts việt nam",
            "yt_pinned": "Các mẹ điểm danh xem hội 'đẻ thuê' có ai giống Mẹ Linh không ạ? 😂👇",
        },
        "shots": [
            {
                "shot_id": "ep07_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "night",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left fast asleep on his back on the rumpled light-grey queen bed with his left arm bent up beside his head and an open board picture book resting on his chest",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sleeps peacefully motionless on the queen bed with eyes gently closed, left arm bent upward beside his pillow, and quiet slow breathing",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center fast asleep right next to dad on the queen bed in the exact same mirrored pose with his chubby left arm bent up beside his head",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sleeps deeply right beside dad mirroring dad's exact pose — eyes peacefully shut, rosy cheek squished softly, chubby left arm bent upward beside his head",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right standing softly beside the wooden baby crib edge peeking over the bed with an amused gentle whisper",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Bảo vào đọc truyện ru con ngủ...",
                        "delivery_note": "soft amused quiet nighttime whisper, sweet Hanoi young mother voice",
                        "action_beat": "stands softly on the right covering half a smile with her fingertips while shaking her head fondly at the two sleeping copycats",
                    },
                ],
                "still_composition_brief": "Quiet midnight handheld doorway capture inside the exact locked master bedroom REF_SET_BEDROOM_CRIB under warm 2800K plug-in nightstand lamp glow (oak nightstand left with thermos and formula tin, queen bed center, slatted beechwood baby crib right): on the left sleeps handsome 27yo @BoMinh (cream waffle-knit crewneck) with his left arm bent upward beside his head and an open colorful children's picture storybook resting on his torso; in the center sleeps chubby 9-month @BeDau (cream bear-ear romper) mirroring dad's exact raised-left-arm sleeping pose; on the right stands pretty 25yo @MeLinh (blush-cream cardigan, claw clip) smiling silently in amused disbelief.",
            },
            {
                "shot_id": "ep07_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "night",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left tight medium-close overhead-angled view sleeping deeply with cheek squished and left arm raised beside pillow",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "breathes slowly in deep peaceful sleep with eyes closed and cheek gently squished on pillow",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight medium-close overhead-angled view sleeping deeply right next to dad in 100% identical mirrored cheek-squish and raised-left-arm pose",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "breathes gently in deep sleep mirroring dad's exact squished cheek and raised chubby left arm in warm 2800K lamp light, lips softly closed",
                    },
                ],
                "still_composition_brief": "Tight stepped-in overhead-angled handheld two-shot directly over the pillows of the queen bed (mom on right and far bedroom walls cropped cleanly off-frame): left @BoMinh and right chubby 9-month @BeDau sleep side-by-side in an uncannily identical twin pose — both with eyes peacefully closed, plump cheeks slightly squished into the light-grey pillows, and both left arms bent upward beside their heads, open cardboard picture book resting near their elbows in soft warm 2800K nightlight.",
            },
            {
                "shot_id": "ep07_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "night",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "left-center tight bedside view sleeping peacefully beside the open picture book",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "stays deeply asleep breathing gently on the grey cotton duvet with closed eyes and rosy squished cheek",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right tight waist-up leaning gently over the bed carefully lifting the open cardboard picture storybook away without waking them",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Sao giống nhau từng milimet thế hả?",
                        "delivery_note": "hushed giggling tender nighttime whisper, sweet Hanoi young mother voice",
                        "action_beat": "gently lifts the open children's storybook off the duvet with slow tiptoe fingers while stifling an affectionate quiet laugh looking back at the sleeping pair",
                    },
                ],
                "still_composition_brief": "Tight stepped-in bedside medium two-shot under warm 2800K nightlight (left nightstand cropped out off-frame left): left-center sleeps chubby @BeDau peacefully on the grey duvet beside dad's arm edge; right leans pretty 25yo @MeLinh (blush-cream cardigan, claw-clip chestnut hair) carefully sliding the open children's storybook away while stifling an amused tender smile.",
            },
            {
                "shot_id": "ep07_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "night",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left tight close bedside frame sleeping deeply on pillow",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "still fast asleep, gently smacks his lips once at 1.8s and slowly tilts his head 20 degrees right onto the pillow in exact unison with the baby",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight close bedside frame sleeping deeply right beside dad",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "still fast asleep, at the exact same 1.8s beat gently smacks his tiny rosy lips once and slowly tilts his chubby head 20 degrees right in 100% synchronized mirror motion with dad, eyes staying peacefully closed",
                    },
                ],
                "still_composition_brief": "Tight intimate close two-shot over the queen bed pillows in soft warm 2800K nightlight filling 75% of the vertical 9:16 mobile frame (mom cleanly cropped off-frame): left @BoMinh and right chubby 9-month @BeDau fast asleep side-by-side with twin raised left arms and twin relaxed sleeping faces ready to tilt their heads simultaneously in perfect sync.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP08
    {
        "ep_num": 8,
        "episode_id": "ep08_tiem_lam_dep_bat_dac_di_cua_chi_kem",
        "title_vi": "Khi Giao Bố Đẹp Trai Cho Hai Chị Em Mở Tiệm Làm Tóc",
        "title_en": "Handsome Dad Becomes Hair Salon Customer for 4yo Sister and Baby",
        "viral_archetype": "dad_makeup_salon_victim",
        "hero_prop_tag": "pastel_flower_hairclips_comb",
        "payoff_gesture_tag": "baby_sticks_extra_clip_on_dad_nose_giggles",
        "social_caption_vi": "Giao bố đẹp trai cho hai chị em mở salon tóc tại gia hết đường cứu 🎀",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 08",
            "hook_line1": "GIAO BỐ ĐẸP TRAI CHO 2 CHỊ EM",
            "hook_line2": "VÀ MÀN BIẾN HÌNH SALON TÓC TẠI GIA!",
            "payoff_caption": "Bé Đậu dán thêm tem mặt cười chốt hạ giữa trán bố!",
            "thumb_line1": "SALON TÓC CỦA CHỊ KEM 4 TUỔI",
            "thumb_line2": "BỐ ĐẸP TRAI CẦU CỨU BẤT THÀNH!",
            "thumb_shot": "ep08_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Giao bố đẹp trai cho hai chị em mở salon tóc tại gia hết đường cứu 🎀😂\n\n"
                "Đầu tóc Bố Minh bị thợ chính Chị Kem kẹp kín kẹp hoa pastel, vừa mở miệng cầu cứu Mẹ Linh thì phụ tá Bé Đậu 9 tháng thản nhiên nhoài người dán thẳng thêm cái sticker mặt cười vàng chói vào giữa trán bố luôn ạ 🤦‍♂️💛\n\n"
                "Các ông bố có con gái ở đây đã từng làm 'khách VIP' của tiệm làm đẹp tại gia chưa, giơ tay điểm danh nào! 👇🤣\n\n"
                "#NhatKyBoBim #ChiKem #BoMinh #BeDau #BoCoConGai #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Các cô chú chấm tạo hình mới của 'khách VIP' Bố Minh mấy điểm đẹp trai đây ạ? 😂🎀👇",
            "yt_title_1": "Giao bố đẹp trai cho hai chị em mở salon tóc và pha chốt hạ của Bé Đậu 🎀😂 #Shorts",
            "yt_title_2": "Nỗi khổ của ông bố chiều con gái 4 tuổi làm thợ cắt tóc 😂👶 #Shorts",
            "yt_desc": (
                "Bố Minh ngoan ngoãn ngồi làm khách hàng VIP cho thợ chính Chị Kem 4 tuổi kẹp đầy kẹp hoa lên tóc, vừa cầu cứu Mẹ Linh thì Bé Đậu 9 tháng lập tức nhoài tới dán thêm chiếc sticker mặt cười vào giữa trán bố chốt hạ! 🎀😂\n\n"
                "👉 Ông bố nhà bạn có chịu ngồi yên cho con 'tạo kiểu' thế này không? Bình luận nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #ChiKem #BoMinh #BeDau #EmBeDangYeu #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, chị kem, bố minh, bé đậu, bố có con gái, kẹp tóc cho bố, tiệm làm đẹp tại gia, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Có ông bố nào chiều con gái tới mức ngồi im kẹp full đầu kẹp hoa giống Bố Minh không ạ? 😂🎀👇",
        },
        "shots": [
            {
                "shot_id": "ep08_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_chi_kem",
                        "position_hint": "left kneeling/standing beside dad on the EVA playmat holding a pastel pink toy comb and a small yellow flower hairclip with deep serious concentration",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Khách ngồi im để thợ kẹp nốt!",
                        "delivery_note": "bossy adorable serious little hair-stylist tone, crisp Hanoi 4-year-old voice",
                        "action_beat": "gently combs dad's front bangs with a small plastic comb and clips another pastel flower hairclip onto his dark hair like a serious tiny hair stylist",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "center seated cross-legged patiently on the EVA playmat wearing five colorful pastel flower hairclips clipped all across his dark bangs",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits completely rigid trying not to move with five colorful pastel flower hairclips poking out of his hair, flashing a resigned patient closed-lip half-smile",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right seated upright on the EVA playmat beside dad gripping a round yellow smiley sticker in his chubby fingers",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits right beside dad studying the colorful hairclips on dad's head with huge curious sparkling eyes while holding a round yellow smiley sticker",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in bright afternoon daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (balcony curtain back-left, beige L-sofa with white muslin cloth, EVA foam playmat center, walnut TV console right): on the left kneels 4yo @ChiKem (double Na-tra space buns, peach-cream pinafore dress) combing dad's hair like a serious hair stylist; in the center sits handsome 27yo @BoMinh (cream waffle-knit crewneck) cross-legged patiently with five colorful pastel flower hairclips clipped all over his dark hair; on the right sits chubby 9-month @BeDau (cream bear-ear romper) holding a bright yellow round smiley sticker.",
            },
            {
                "shot_id": "ep08_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight medium-close frame on the EVA playmat holding the bright yellow round smiley sticker in chubby fingers with dad's hairclip-covered shoulder visible on far left edge",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.3s): inspects the bright yellow round smiley sticker gripped clumsily in both chubby hands; Beat 2 (1.3s-2.6s): tilts his head 15 degrees left studying dad's decorated bangs with one slow blink; Beat 3 (2.6s-4.0s): raises his right chubby hand holding the yellow sticker with a determined serious baby expression and closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the EVA playmat (left sofa and @ChiKem cropped cleanly off-frame left): rosy mochi cheeks, huge sparkling curious dark eyes tilting his head 15 degrees toward dad's sleeve edge on far left while holding up a bright yellow round smiley sticker in chubby fingers, walnut TV console neatly legible behind right.",
            },
            {
                "shot_id": "ep08_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left-center tight waist-up with six colorful pastel flower hairclips perched all across his bangs looking warmly up toward mom's phone lens",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Em xem thợ phụ dán gì kìa!",
                        "delivery_note": "amused gentle playful everyday Hanoi young father tone",
                        "action_beat": "sits calmly keeping the colorful flower hairclips balanced neatly on his hair while smiling warmly toward mom's phone camera",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight waist-up leaning cheerfully closer holding out the yellow smiley sticker",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "stands cheerfully beside dad holding up the bright yellow smiley sticker proudly with a calm curious baby expression and closed lips",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring center-right on the EVA playmat (@ChiKem on far left cleanly cropped out off-frame left!): left-center sits @BoMinh (cream waffle-knit crewneck) waist-up with six colorful pastel flower hairclips clipped all across his dark hair looking pleadingly at mom's phone lens; on the right leans chubby 9-month @BeDau reaching his chubby hand with the yellow smiley sticker straight toward dad's forehead.",
            },
            {
                "shot_id": "ep08_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 6,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_chi_kem",
                        "position_hint": "left tight waist-up leaning in clapping happily approving baby's final touch",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "giggles silently covering her grin briefly then claps both little hands proud of her baby assistant",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "center tight waist-up sitting frozen with six pastel flower hairclips on his bangs AND a bright yellow smiley sticker stuck squarely in the middle of his forehead",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "freezes completely motionless with closed lips blinking twice in comic total surrender as the yellow smiley sticker sits squarely in the center of his forehead beneath six pastel flower clips",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight waist-up clapping both chubby hands laughing joyfully with two tiny milk teeth after slapping the sticker on dad's forehead",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "presses the yellow smiley sticker onto dad's forehead, pulls back delightedly, and claps both chubby hands beaming with a bright joyful two-milk-teeth smile",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot filling 75% of the vertical 9:16 mobile frame on the EVA playmat: center sits @BoMinh completely surrendered with closed lips, six pastel flower hairclips clipped across his hair, and a bright yellow smiley sticker stuck right in the middle of his forehead; left @ChiKem claps giggling proudly; right chubby @BeDau claps both chubby hands laughing brightly with two tiny milk teeth.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP09
    {
        "ep_num": 9,
        "episode_id": "ep09_lan_dau_nem_cam_chua_rung_minh",
        "title_vi": "Biểu Cảm Rùng Mình Kinh Điển Khi Lần Đầu Nếm Miếng Quýt Chua",
        "title_en": "Classic Baby Sour Tangerine Shudder Then Immediately Demands More",
        "viral_archetype": "taste_test_shudder_repeat",
        "hero_prop_tag": "fresh_tangerine_orange_wedge",
        "payoff_gesture_tag": "full_body_sour_squint_then_demand_more",
        "social_caption_vi": "Nếm miếng quýt chua rùng cả mình nhưng cất đi lại nhào tới đòi thêm 🍊",
        "set_id": "SET_KITCHEN_HIGHCHAIR",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 09",
            "hook_line1": "LẦN ĐẦU NẾM MIẾNG QUÝT CHUA",
            "hook_line2": "RÙNG MÌNH NHĂN MẶT NHƯNG CẤT ĐI LẠI ĐÒI THÊM!",
            "payoff_caption": "Chua thì chua thật nhưng vẫn thích ăn tiếp cơ!",
            "thumb_line1": "BIỂU CẢM RÙNG MÌNH CỰC CƯNG",
            "thumb_line2": "CHUA QUÁ NHƯNG VẪN ĐÒI THÊM!",
            "thumb_shot": "ep09_sc01_sh02",
        },
        "social_post": {
            "fb_body": (
                "Nếm miếng quýt chua rùng cả mình nhưng cất đi lại nhào tới đòi thêm 🍊😂\n\n"
                "Lần đầu Mẹ Linh cho Bé Đậu 9 tháng nếm thử tí nước quýt, thanh niên nhăn tít mắt rùng vai một cú rõ mạnh khiến Bố Minh tưởng chua quá định bảo cất đi... Ai ngờ vừa rút miếng quýt lại là ông con mở to mắt nhoài hai tay đòi ăn tiếp ngay lập tức luôn ạ 🤣💛\n\n"
                "Bé nhà các mẹ lần đầu nếm đồ chua biểu cảm có tấu hài cỡ này không?! 👇✨\n\n"
                "#NhatKyBoBim #BeDau #MeLinh #BoMinh #LanDauAnDam #EmBeDangYeu #ReelsVietNam"
            ),
            "fb_seeding": "Nhìn cú rùng mình nhăn tít mắt của Bé Đậu đoạn giữa clip mà xem đi xem lại cười không nhặt được mồm các bác ơi 😂🍊👇",
            "yt_title_1": "Lần đầu nếm quýt chua rùng cả mình nhưng cất đi lại nhào tới đòi thêm 🍊😂 #Shorts",
            "yt_title_2": "Biểu cảm ăn chua cực tấu hài của em bé 9 tháng khiến bố mẹ cười xỉu 🤣 #Shorts",
            "yt_desc": (
                "Mẹ Linh cho Bé Đậu 9 tháng thử một giọt quýt tươi lần đầu trên ghế ăn dặm: cú rùng vai nhăn tít mắt kinh điển tưởng đâu sẽ khóc, thế mà Bố Minh vừa bảo cất đi thì Bé Đậu lập tức vươn hai tay đòi nếm tiếp! 🍊😂\n\n"
                "👉 Bạn có thích ngắm biểu cảm ăn dặm lần đầu của các bé không? Comment nhé!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BeDau #MeLinh #BoMinh #AnDam #EmBeDangYeu"
            ),
            "yt_tags": "nhật ký bố bỉm, bé đậu, mẹ linh, bố minh, em bé ăn chua, lần đầu ăn quýt, ăn dặm, biểu cảm em bé, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Đoạn rùng mình rồi nhoài tới đòi ăn thêm có cưng xỉu không cô chú ơi? 😂🍊👇",
        },
        "shots": [
            {
                "shot_id": "ep09_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_me_linh",
                        "position_hint": "left seated beside the white-and-beechwood highchair holding a small peeled bright-orange tangerine wedge gently near baby's mouth",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Thử tí quýt ngọt xem sao nhé!",
                        "delivery_note": "sweet warm encouraging bright Hanoi young mother voice",
                        "action_beat": "holds a small peeled juicy tangerine wedge gently toward the baby's curious lips with an affectionate playful smile",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright in the white-and-beechwood highchair wearing a pastel silicone bib over cream bear-ear romper leaning curiously toward the orange slice",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "leans forward eagerly with huge curious dark eyes and chubby hands resting on the white plastic tray touching his tiny lips lightly to the tangerine wedge",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right seated on an oak dining chair beside the oak dining table leaning on one elbow watching with a warm amused dimpled grin",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "watches the baby's first citrus taste with a warm doting closed-lip smile ready for the funny reaction",
                    },
                ],
                "still_composition_brief": "Bright morning daylight inside the exact locked open kitchen and dining room REF_SET_KITCHEN_HIGHCHAIR (white refrigerator left, white kitchen counter with kettle and bottle sterilizer behind, white-and-beechwood baby highchair center, oak dining table right): on the left sits pretty 25yo @MeLinh (blush-cream knit cardigan, claw clip) holding a small peeled bright-orange tangerine slice gently near the baby; in the center sits chubby 9-month @BeDau (pastel silicone bib over cream bear-ear romper) leaning curiously forward; on the right sits handsome 27yo @BoMinh (cream waffle-knit crewneck) at the oak dining table watching with an amused dimpled smile.",
            },
            {
                "shot_id": "ep09_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight close-up in the white highchair right after tasting a tiny tangy drop of tangerine juice",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.0s): pauses completely motionless for 0.5s processing the tangy taste on his tongue with wide surprised eyes; Beat 2 (1.0s-2.6s): scrunches both eyes shut tightly, puckers his rosy lips into an adorable sour 'O', and executes one unmistakable funny full-shoulder shiver-shudder; Beat 3 (2.6s-4.0s): slowly opens his huge dark eyes looking stunned and intrigued with closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in close-up handheld shot filling 75% of the vertical 9:16 mobile frame on chubby 9-month @BeDau seated in the white highchair (wearing pastel silicone bib over cream bear-ear romper): rosy mochi cheeks puckered in a hilarious adorable sour squint mid-shudder with scrunched eyes and raised tiny shoulders, soft edge of @MeLinh's fingertips holding the small orange tangerine wedge visible on far left edge, kitchen counter softly legible behind.",
            },
            {
                "shot_id": "ep09_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "left-third waist-up in the highchair recovering from his sour shudder and locking huge determined eyes back onto the orange wedge",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "blinks rapidly shaking off the sour shiver, then immediately locks wide determined dark boba eyes back toward the tangerine slice off-left with closed lips",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right-center tight waist-up at the oak dining table chuckling warmly gesturing gently to put the sour fruit away",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Chua thế thôi cất đi cho con.",
                        "delivery_note": "warm chuckling protective everyday Hanoi young father voice",
                        "action_beat": "laughs softly with his dimpled smile waving one gentle hand toward mom suggesting putting the sour slice away with a fond gentle smile",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring center-right of the dining table (@MeLinh on far left cropped cleanly off-frame left!): left-third sits chubby @BeDau waist-up in his white highchair staring intently toward the fruit; right-center sits handsome 27yo @BoMinh (cream waffle-knit crewneck) at the oak dining table laughing warmly gesturing gently to put the fruit away.",
            },
            {
                "shot_id": "ep09_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_KITCHEN_HIGHCHAIR",
                "room_anchor_id": "SET_KITCHEN_HIGHCHAIR",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_me_linh",
                        "position_hint": "left tight waist-up pulling the tangerine slice gently back, bursting into an amused surprised smile as baby reaches desperately for it",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "starts pulling the tangerine wedge back toward a small plate, then widens her eyes laughing silently with closed lips as the baby reaches happily after it",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center waist-up in highchair leaning eagerly left with huge sparkling eyes and both chubby arms reaching straight for the tangerine slice",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "the instant mom pulls the fruit away, stretches both chubby arms eagerly leftward opening and closing his little fingers demanding another sour taste with an excited joyful baby face",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right tight waist-up bursting into a silent amused grin shaking his head in disbelief",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth closed breaking into a huge amused dimpled smile shaking his head at the fearless little foodie",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot across the white highchair tray filling 75% of the vertical 9:16 mobile frame: left @MeLinh holds the bright-orange tangerine slice pulling back in delighted surprise; center chubby 9-month @BeDau leans eagerly left with sparkling wide eyes and both chubby arms reaching straight out demanding more; right @BoMinh grins in amused disbelief with closed lips.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP10
    {
        "ep_num": 10,
        "episode_id": "ep10_phi_vu_trom_banh_cua_hai_chi_em",
        "title_vi": "Phi Vụ Đột Kích Hộp Bánh Khi Bố Ngủ Quên Trên Sofa",
        "title_en": "4yo Sister and Baby Biscuit Tin Heist While Dad Naps on Sofa",
        "viral_archetype": "sister_secret_ally_heist",
        "hero_prop_tag": "tin_cookie_jar_lid",
        "payoff_gesture_tag": "sister_blames_baby_baby_shakes_head_no",
        "social_caption_vi": "Đợi bố ngủ gật hai chị em rủ nhau khui hộp bánh rồi đổ hết tại em 🍪",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "night",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 10",
            "hook_line1": "ĐỢI BỐ NGỦ GẬT TRÊN SOFA",
            "hook_line2": "HAI CHỊ EM LÉN KHUI HỘP BÁNH VÀ PHA CHỐI TỘI!",
            "payoff_caption": "Bé Đậu lắc đầu nguầy nguậy không chịu gánh tội thay!",
            "thumb_line1": "PHI VỤ KHUI HỘP BÁNH ĐÊM KHUYA",
            "thumb_line2": "CHỊ ĐỔ TẠI EM VÀ CÁI LẮC ĐẦU CỰC GẮT!",
            "thumb_shot": "ep10_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Đợi bố ngủ gật hai chị em rủ nhau khui hộp bánh rồi đổ hết tại em 🍪😂\n\n"
                "Tranh thủ Bố Minh ngủ gật trên sofa, Chị Kem 4 tuổi rủ Bé Đậu đứng gác để lén mở hộp bánh quy. Bị Mẹ Linh quay trúng trận cái chị nhanh trí bảo 'Con mở nắp hộ em thôi ạ' — ai ngờ thanh niên 9 tháng lắc đầu nguầy nguậy phủi sạch trách nhiệm luôn ạ 🤣\n\n"
                "Nhà các bác hai chị em có hay hợp tác làm phi vụ xong tới phút chót mạnh ai nấy chạy thế này không?! 👇✨\n\n"
                "#NhatKyBoBim #ChiKem #BeDau #BoMinh #HaiChiEm #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Đúng là đồng minh chỉ bền vững khi chưa bị Mẹ Linh bắt gặp thôi các cô chú ơi 😂🍪👇",
            "yt_title_1": "Đợi bố ngủ gật hai chị em lén mở hộp bánh và pha chối tội cực gắt 🍪😂 #Shorts",
            "yt_title_2": "Chị gái 4 tuổi đổ tại em và cái lắc đầu đỉnh cao của Bé Đậu 🤣 #Shorts",
            "yt_desc": (
                "Thấy Bố Minh ngủ gật trên sofa phòng khách, Chị Kem 4 tuổi rủ Bé Đậu làm đồng minh canh chừng để lén khui hộp bánh quy. Vừa bị Mẹ Linh bắt tại trận, Chị Kem liền bảo chỉ mở nắp hộ em — và Bé Đậu lập tức lắc đầu phủi sạch cực hài! 🍪😂\n\n"
                "👉 Bạn là team Chị Kem lanh trí hay team Bé Đậu 'không gánh hộ'? Comment nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #ChiKem #BeDau #HaiChiEm #HaiGiaDinh #EmBeDangYeu"
            ),
            "yt_tags": "nhật ký bố bỉm, chị kem, bé đậu, bố minh, hai chị em ăn vụng, hộp bánh quy, lén ăn bánh, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Đúng chất anh em cây khế: ăn thì ăn chung, bị mẹ bắt thì em lắc đầu không quen chị nhé! 😂👇",
        },
        "shots": [
            {
                "shot_id": "ep10_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "night",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left sitting slumped back peacefully dozing asleep on the beige fabric L-sofa in the warm evening lamp light",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "dozes peacefully upright against the beige sofa cushion with eyes gently closed and relaxed closed lips",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "center crouching stealthily on the EVA foam playmat cradling a round pastel-blue metal biscuit tin in her lap while whispering conspiratorially to baby",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Suỵt, Đậu canh chừng giúp chị nhé!",
                        "delivery_note": "cute mischievous hushed conspirator whisper, bright Hanoi 4-year-old voice",
                        "action_beat": "puts one tiny index finger to her lips briefly while carefully prying at the lid of the pastel-blue round metal biscuit tin and glancing over at her baby brother",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right sitting upright on the EVA playmat wearing his cream bear-ear romper looking around solemnly like a serious tiny lookout",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits upright with wide serious sparkling boba eyes glancing left toward sleeping dad on the sofa like a dedicated tiny lookout, lips softly closed",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in warm evening indoor lighting inside the exact locked nighttime living room REF_SET_LIVING_NIGHT (dark balcony glass behind sheer curtain, glowing 3000K corner floor lamp, beige L-sofa with white muslin cloth, EVA playmat center, walnut TV console right): on the left dozes @BoMinh (cream waffle-knit crewneck) asleep against the beige sofa cushion; in the center crouches 4yo @ChiKem (double Na-tra space buns, peach-cream pinafore dress) holding a round pastel-blue metal biscuit tin whispering mischievously; on the right sits chubby 9-month @BeDau (cream bear-ear romper) playing serious lookout on the EVA mat.",
            },
            {
                "shot_id": "ep10_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "night",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight medium-close frame on the EVA playmat with the edge of @ChiKem's peach sleeve and pastel biscuit tin visible on far left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.3s): glances left checking on his sister prying the tin lid; Beat 2 (1.3s-2.6s): hears mom's quiet footsteps, freezes completely still for 0.5s and blinks once slowly; Beat 3 (2.6s-4.0s): locks huge round innocent dark eyes straight up onto mom's phone lens with totally sealed relaxed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot on chubby 9-month @BeDau seated on the EVA playmat in warm evening lighting (sleeping dad on far left sofa cleanly cropped off-frame left!): rosy mochi cheeks, huge innocent dark eyes staring straight up toward mom's phone lens, soft edge of @ChiKem's peach pinafore sleeve and pastel-blue biscuit tin edge visible on far left, walnut TV console neatly visible behind right.",
            },
            {
                "shot_id": "ep10_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "night",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_chi_kem",
                        "position_hint": "left-center tight waist-up kneeling on the EVA mat frozen red-handed clutching the round pastel biscuit tin offering an angelic wide-eyed alibi",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Con mở nắp hộ em thôi ạ!",
                        "delivery_note": "sweet angelic flustered innocent polite Hanoi 4-year-old voice",
                        "action_beat": "freezes mid-pry gripping the pastel-blue biscuit tin awkwardly, blinks wide innocent eyes up toward mom's phone camera, and tilts her head politely gesturing toward the baby beside her",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight waist-up sitting calmly beside his sister looking straight up at mom's phone lens with deadpan innocence",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits completely motionless with hands resting innocently in his lap staring unblinking straight at mom's phone camera with closed lips",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot on the EVA playmat in warm evening lighting (far-left sofa where dad naps is cleanly cropped out off-frame left!): left-center crouches 4yo @ChiKem (double Na-tra space buns, peach pinafore dress) caught red-handed clutching the round pastel-blue metal biscuit tin with an angelic innocent smile; right sits chubby 9-month @BeDau staring blankly up at mom's camera.",
            },
            {
                "shot_id": "ep10_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "night",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 6,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_chi_kem",
                        "position_hint": "left-center tight waist-up kneeling on the EVA playmat holding the round pastel-blue metal biscuit tin smiling sheepishly while glancing sideways at her baby brother",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth tightly closed with rosy cheeks and a cute sheepish surprised smile turning her wide eyes toward her little brother beside her",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight waist-up sitting cheerfully on the EVA playmat looking straight up toward mom's phone camera with wide sparkling dark eyes",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.5s): pauses 0.5s blinking innocently up toward mom's camera; Beat 2 (1.5s-3.8s): gently turns his chubby head left-right-left innocently and waves both empty chubby hands showing zero cookies with closed lips; Beat 3 (3.8s-6.0s): gives one cute calm blink straight at mom",
                    },
                ],
                "still_composition_brief": "Closer stepped-in tight medium-close two-shot on the EVA playmat in warm evening lighting: left-center 4yo @ChiKem holds the round pastel-blue metal biscuit tin with a cute sheepish smile; right chubby 9-month @BeDau sits beside her looking innocently up toward mom's phone camera.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP11
    {
        "ep_num": 11,
        "episode_id": "ep11_meo_trong_con_luoi_bieng_bi_boc_me",
        "title_vi": "Mẹo Trông Con Rảnh Tay Của Bố Sập Tiệm Sau Ba Giây",
        "title_en": "Dad's Lazy Striped Sock Toy Hack Exposed in Three Seconds",
        "viral_archetype": "lazy_dad_hack_backfire",
        "hero_prop_tag": "striped_hand_sock_decoy",
        "payoff_gesture_tag": "baby_pulls_off_sock_glares_at_lazy_dad",
        "social_caption_vi": "Phát minh mẹo đeo rối tất trông con rảnh tay bị bóc mẽ sau ba giây 🧦",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 11",
            "hook_line1": "MẸO ĐEO TẤT LƯỜI TRÔNG CON CỦA BỐ",
            "hook_line2": "BỊ BÉ ĐẬU & CÚN MOCHI BÓC MẼ SAU 3 GIÂY!",
            "payoff_caption": "Lột phăng chiếc tất kèm ánh mắt khinh bỉ gấp đôi!",
            "thumb_line1": "MẸO TRÔNG CON RẢNH TAY SẬP TIỆM",
            "thumb_line2": "BỊ CON LỘT TẤT LƯỜM CHÁY MẶT!",
            "thumb_shot": "ep11_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Phát minh mẹo đeo rối tất trông con rảnh tay bị bóc mẽ sau ba giây 🧦😂\n\n"
                "Bố Minh định nằm ườn dựa sofa đeo chiếc tất kẻ sọc lên tay giả làm thú bông nhảy múa dỗ Bé Đậu để được nằm nghỉ... Kết quả ông tướng 9 tháng nhìn một lượt từ chiếc tất lên mặt bố, thò tay lột phăng chiếc tất vứt xuống thảm rồi cùng cún Mochi lườm bố cháy mặt luôn ạ 🤣🐶\n\n"
                "Các ông bố có hay chế mấy chiêu 'trông con tiết kiệm sức' kiểu này không?! 👇✨\n\n"
                "#NhatKyBoBim #BoMinh #BeDau #CunMochi #MeoTrongCon #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Đỉnh cao là ánh mắt phán xét đồng bộ của cả Bé Đậu lẫn cục bông Mochi đoạn cuối clip luôn các bác ơi 😂🐶👇",
            "yt_title_1": "Mẹo đeo tất trông con rảnh tay của bố sập tiệm sau 3 giây 🧦😂 #Shorts",
            "yt_title_2": "Khi bố lười chế trò dỗ con và ánh mắt phán xét của Bé Đậu + cún Mochi 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh nằm tựa sofa đeo chiếc tất kẻ sọc lên tay làm trò dỗ Bé Đậu để được nằm nghỉ cho nhàn. Không ngờ thanh niên 9 tháng thò tay lột phăng chiếc tất ném xuống thảm rồi cùng cún Phốc Sóc Mochi lườm bố không trượt phát nào! 🧦😂\n\n"
                "👉 Các ông bố đã thử chiêu 'trông con rảnh tay' nào thất bại chưa? Kể nghe cho vui nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #BeDau #CunMochi #HaiGiaDinh #EmBeDangYeu"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, bé đậu, cún mochi, mẹo trông con của bố, bố lười trông con, em bé đáng yêu, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Định lừa em bé 9 tháng bằng chiếc tất mà quên mất thanh niên Đậu tỉnh táo lắm luôn 😂🧦👇",
        },
        "shots": [
            {
                "shot_id": "ep11_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left lounging lazily propped against the lower edge of the beige L-sofa wiggling a goofy blue-and-yellow striped cotton sock pulled over his raised right hand",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Trông kiểu này nhàn tênh luôn ấy!",
                        "delivery_note": "smug lazy relaxed playful everyday Hanoi young father tone",
                        "action_beat": "lounges lazily leaning back against the sofa cushion while lazily wiggling a blue-and-yellow striped cotton sock pulled over his right hand in front of the baby",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright on the EVA foam playmat staring completely unimpressed at dad's sock-covered hand",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits upright staring deadpan at the wiggling striped cotton sock with totally unamused wide dark boba eyes and closed lips",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "right sitting politely on all four real dog paws on the EVA foam playmat (26cm compact size) tilting his fluffy cream head skeptically at the sock",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits neatly on all four real paws tilting his tiny fluffy cream head slightly sideways watching dad's lazy sock trick with puzzled dark button eyes",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in bright afternoon daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (sheer balcony curtain back-left, beige L-sofa with white muslin cloth, EVA playmat center, walnut TV console right): on the left lounges handsome 27yo @BoMinh (cream waffle-knit crewneck) propped lazily against the sofa cushion holding up his right hand wearing a goofy blue-and-yellow striped cotton sock; in the center sits chubby 9-month @BeDau (cream bear-ear romper) staring totally unimpressed at the sock; on the right sits tiny 26cm fluffy cream-white Pomeranian @ThuCungMochi politely on all four real paws tilting his head skeptically.",
            },
            {
                "shot_id": "ep11_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight medium-close shot on the EVA playmat with the wiggling striped sock on dad's hand intruding slightly from far left edge",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.3s): stares deadpan at the wiggling striped sock on far left with zero smile; Beat 2 (1.3s-2.6s): pauses 0.5s executing one slow unhurried blink while slowly tracing his dark eyes up along dad's arm toward dad's face; Beat 3 (2.6s-4.0s): narrows his cute expression slightly reaching one chubby hand calmly toward the sock tip with closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the EVA playmat (right-side Pomeranian and far-left sofa cropped cleanly off-frame): rosy mochi cheeks, hilariously unimpressed deadpan baby stare looking at the blue-and-yellow striped cotton sock intruding on the far left edge, closed relaxed lips, walnut TV console legible softly behind right.",
            },
            {
                "shot_id": "ep11_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left tight waist-up leaning lazily against sofa cushion grinning proudly while bobbing his sock-covered right hand playfully",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ú òa, rối tất nhảy múa đây!",
                        "delivery_note": "goofy amused singsong playful everyday Hanoi young father tone",
                        "action_beat": "bobs his striped-sock-covered right hand clumsily up and down with a goofy proud grin totally unaware baby is about to pull it right off",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center tight waist-up leaning forward grabbing the toe end of the striped cotton sock firmly with his chubby fist",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "reaches forward calmly with a completely serious deadpan face and clamps his chubby right fist firmly onto the toe of the striped sock, lips tightly closed",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring the left-center of the EVA playmat (far-right Pomeranian cleanly cropped out off-frame right!): left lounges @BoMinh (cream waffle-knit crewneck) grinning goofily as he bobs his striped-sock-covered hand; right-center sits chubby 9-month @BeDau with a dead-serious face firmly clamping his chubby fingers onto the toe of dad's striped sock.",
            },
            {
                "shot_id": "ep11_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left tight waist-up holding up his bare exposed hand in stunned comic embarrassment",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth closed frozen awkwardly holding up his bare exposed right hand while glancing sheepishly down at the tossed sock",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight waist-up having yanked the striped sock cleanly off dad's hand dropping it on the mat and delivering a devastating cute judgmental side-eye",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "yanks the striped cotton sock smoothly off dad's hand dropping it onto the EVA mat in front of his knees, then turns straight into mom's phone camera with an unmistakable deadpan judgmental baby stare and closed lips",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "right tight floor-level close view sitting on four real paws staring straight into camera with matching unimpressed judgmental puppy eyes",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits straight on all four paws looking right into the phone lens alongside baby in twin unimpressed judgmental solidarity",
                    },
                ],
                "still_composition_brief": "Tight stepped-in floor-level three-shot filling 75% of the vertical 9:16 mobile frame on the EVA playmat: left @BoMinh holds up his bare exposed hand sheepishly with closed lips; center chubby 9-month @BeDau sits behind the discarded striped cotton sock staring straight at camera with hilarious deadpan judgment; right tiny 26cm cream Pomeranian @ThuCungMochi sits on four paws delivering a matching unimpressed stare.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP12
    {
        "ep_num": 12,
        "episode_id": "ep12_thu_thach_gia_vo_di_vang_cua_me",
        "title_vi": "Thử Thách Giả Vờ Đi Vắng Và Nụ Cười Tan Chảy Khi Thấy Mẹ Ló Đầu",
        "title_en": "Mom Fake-Leave Test Turns Baby Pout Into Radiant Sunshine Smile",
        "viral_archetype": "mom_fake_leave_test",
        "hero_prop_tag": "woven_tote_handbag_doorway",
        "payoff_gesture_tag": "pouty_lip_to_instant_sunshine_arm_reach_for_mom",
        "social_caption_vi": "Mẹ giả vờ xách túi đi vắng thử lòng và nụ cười tan chảy khi mẹ ló đầu ❤️",
        "set_id": "SET_BEDROOM_CRIB",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 12",
            "hook_line1": "MẸ GIẢ VỜ XÁCH TÚI ĐI VẮNG THỬ LÒNG",
            "hook_line2": "VÀ NỤ CƯỜI TAN CHẢY KHI MẸ LÓ ĐẦU QUAY LẠI!",
            "payoff_caption": "Môi đang mếu chuyển thẳng sang cười 2 răng sữa siêu cưng!",
            "thumb_line1": "THỬ THÁCH MẸ GIẢ VỜ ĐI VẮNG",
            "thumb_line2": "NỤ CƯỜI TAN CHẢY TRÁI TIM!",
            "thumb_shot": "ep12_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Mẹ giả vờ xách túi đi vắng thử lòng và nụ cười tan chảy khi mẹ ló đầu ❤️🥺\n\n"
                "Mẹ Linh thử đeo túi vẫy tay tạm biệt giao Bé Đậu cho Bà Mai trông — vừa thấy mẹ bước qua cửa cái môi dưới ông tướng rung rung mếu máo nhìn thương muốn xỉu! Tới lúc Mẹ Linh ló đầu cười quay lại thì lập tức bật cười 2 răng sữa nhoài cả người đòi mẹ bế luôn ạ 💛🍼\n\n"
                "Bao nhiêu mệt mỏi ngoài kia về nhà thấy nụ cười này là tan biến sạch đúng không các mẹ ơi? 👇❤️\n\n"
                "#NhatKyBoBim #MeLinh #BeDau #BaMai #KhoanhKhacGiaDinh #EmBeDangYeu #ReelsVietNam"
            ),
            "fb_seeding": "Xem đoạn môi dưới rung rung rồi bừng sáng cười tít mắt khi thấy mẹ mà tim tan chảy luôn cô chú ơi ❤️👇",
            "yt_title_1": "Mẹ giả vờ đi vắng thử lòng và nụ cười tan chảy khi mẹ ló đầu ❤️🥺 #Shorts",
            "yt_title_2": "Khoảnh khắc bé 9 tháng mếu máo rồi bật cười rạng rỡ khi thấy mẹ 💛 #Shorts",
            "yt_desc": (
                "Mẹ Linh giả vờ xách túi đi ra ngoài để thử phản ứng của Bé Đậu 9 tháng ở nhà với Bà Mai: vừa thấy mẹ vẫy tay, đôi môi nhỏ của Bé Đậu liền mếu máo siêu thương — nhưng chỉ cần Mẹ Linh ló đầu quay lại là nụ cười 2 răng sữa tỏa nắng tan chảy trái tim! ❤️🥺\n\n"
                "👉 Bé nhà bạn có bám mẹ siêu ngọt thế này không? Để lại một trái tim cho Bé Đậu nhé!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #MeLinh #BeDau #BaMai #EmBeDangYeu #GiaDinhVietNam"
            ),
            "yt_tags": "nhật ký bố bỉm, mẹ linh, bé đậu, bà mai, mẹ giả vờ đi vắng, em bé nhớ mẹ, nụ cười em bé, em bé đáng yêu, khoảnh khắc gia đình, youtube shorts việt nam",
            "yt_pinned": "Có ai xem khoảnh khắc này xong chỉ muốn chạy về ôm con thật chặt không ạ? ❤️👇",
        },
        "shots": [
            {
                "shot_id": "ep12_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_ba_mai",
                        "position_hint": "left seated affectionately on the sunlit queen bed holding baby's waist gently with a warm kind smile",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "supports the sitting baby safely on the grey cotton duvet smiling warmly with closed lips as mom playfully tests him",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright on the queen bed mattress wearing his cream bear-ear romper staring wide-eyed toward mom at the right",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits upright staring with huge wide sparkling dark eyes toward mom holding her handbag on the right, hands pausing mid-play with closed lips",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right standing near the bedroom doorway edge wearing a woven beige shoulder tote bag waving bye-bye gently with a teasing fond smile",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ở nhà ngoan với bà, mẹ đi nhé!",
                        "delivery_note": "gentle sweet teasing loving Hanoi young mother voice",
                        "action_beat": "adjusts her woven beige shoulder tote bag and waves goodbye softly taking one playful step back toward the doorway edge",
                    },
                ],
                "still_composition_brief": "Bright sunlit morning daylight inside the exact locked master bedroom REF_SET_BEDROOM_CRIB (oak nightstand left with thermos and formula tin, rumpled light-grey queen bed center, natural beechwood slatted baby crib behind right): on the left sits cheerful 56yo @BaMai (thin reading glasses, dusty-rose linen home blouse) supporting chubby 9-month @BeDau (center on the queen bed, cream bear-ear romper) who stares wide-eyed toward right where pretty 25yo @MeLinh (blush-cream knit cardigan over white tee, chestnut half-up claw-clip hair) stands with a woven beige shoulder tote bag waving bye-bye playfully.",
            },
            {
                "shot_id": "ep12_sc01_sh02",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "REACTION_CUTAWAY",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 4,
                "narrative_phase": "silent_escalation_side_eye",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight close-up seated on the sunlit queen bed staring toward the right doorway edge with grandma's comforting hand softly on his left shoulder",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): freezes completely still staring rightward toward where mom stepped out; Beat 2 (1.2s-2.6s): blinks slowly with huge shimmering dark boba eyes as his brows tilt upward tenderly; Beat 3 (2.6s-4.0s): his tiny rosy lips gently quiver into an adorable tender wistful baby expression, strictly closed lips and calm",
                    }
                ],
                "still_composition_brief": "Tight stepped-in close-up handheld shot centered on chubby 9-month @BeDau seated on the sunlit queen bed (mom on right and far bedroom edges cropped cleanly off-frame): rosy mochi cheeks, huge shimmering round dark eyes staring wistfully right with an adorable wistful rosy-cheeked expression and closed lips, soft edge of @BaMai's dusty-rose sleeve comforting his left side, warm sunlight streaming across the wooden crib slats behind.",
            },
            {
                "shot_id": "ep12_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_ba_mai",
                        "position_hint": "left tight waist-up smiling warmly patting the bed gently and pointing lovingly toward the right doorway edge",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Mẹ Linh nấp ngay sau cửa kìa!",
                        "delivery_note": "warm comforting affectionate cheerful Hanoi grandmother voice",
                        "action_beat": "smiles warmly with loving crinkle-eyes patting the baby's back gently while pointing playfully toward the right where mom is peeking back",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center tight waist-up seated on bed with a cute wistful expression following grandma's pointing finger rightward with widening hopeful eyes",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "follows grandma's gentle finger rightward, pauses 0.4s with a cute wistful expression as his eyes light up spotting mom peeking back, lips softly closed",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot on the sunlit queen bed favoring left-center (mom on far right cleanly cropped out off-frame right!): left sits warm 56yo @BaMai (thin reading glasses, dusty-rose linen blouse) smiling tenderly pointing right; right-center sits chubby 9-month @BeDau with adorable wistful rosy cheeks turning his widening hopeful dark boba eyes right.",
            },
            {
                "shot_id": "ep12_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_ba_mai",
                        "position_hint": "left tight waist-up beaming joyfully watching the sweet reunion",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "watches with a beaming warm crinkle-eye grandmother smile and closed lips gently steadying the excited baby",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight waist-up bursting from wistful expression into a radiant beaming two-milk-teeth sunshine giggle leaning excitedly forward with both chubby arms outstretched toward mom",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "instantly dissolves his wistful expression into a dazzling heart-melting sunshine laugh showing two tiny lower milk teeth while wobbling eagerly forward with both chubby arms stretched wide open for mom's hug",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right tight waist-up popping happily back beside the bed reaching both arms wide open to scoop up her smiling baby",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "beams with a radiant crescent-eye motherly smile and closed lips opening both arms wide stepping forward to scoop the laughing baby into a warm hug",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot on the sunlit queen bed filling 75% of the vertical 9:16 mobile frame: left beams @BaMai warmly; center chubby 9-month @BeDau bursts into a heart-melting radiant sunshine smile showing two tiny lower milk teeth with both chubby arms outstretched wide toward right; right pretty 25yo @MeLinh (blush-cream cardigan, claw clip) leans happily in with arms open wide to hug him.",
            },
        ],
    },
]


def write_episode_post_guides(spec: Dict[str, Any]) -> None:
    ep_num = spec["ep_num"]
    ep_short = f"ep{ep_num:02d}"
    ep_up = ep_short.upper()
    sp = spec["social_post"]
    total_sec = sum(int(s["duration_sec"]) for s in spec["shots"])
    room_vi = {
        ("SET_LIVING_PLAYMAT", "day"): "Phòng Khách Ban Ngày",
        ("SET_LIVING_PLAYMAT", "night"): "Phòng Khách Ban Đêm",
        ("SET_KITCHEN_HIGHCHAIR", "day"): "Phòng Bếp & Ghế Ăn Dặm Ban Ngày",
        ("SET_BEDROOM_CRIB", "day"): "Phòng Ngủ & Cũi Bé Ban Ngày",
        ("SET_BEDROOM_CRIB", "night"): "Phòng Ngủ Đèn Đêm 2800K",
    }.get((spec["set_id"], spec["lighting_mode"]), spec["set_id"])

    post_dir = SERIES_DIR / f"post_package_{ep_short}"
    post_dir.mkdir(parents=True, exist_ok=True)

    md = f"""# Bộ Nội Dung Đăng Video Tập {ep_num:02d} Lên Facebook Reels & YouTube Shorts

*Tập {ep_num:02d} series **Nhật Ký Bố Bỉm** — **"{spec['title_vi']}"** (`{total_sec} giây`, `1080×1920 Full HD`, bối cảnh `{room_vi}`, sạch 100% logo `✦`, giọng Hà Nội miền Bắc chuẩn, âm lượng `-14 LUFS`).*

## 0. Chọn File Video & Ảnh Bìa Tải Lên (`series/nhat-ky-bo-bim/post_package_{ep_short}/`)
- **Bản khuyên dùng đăng thẳng (có sẵn tiêu đề mở màn & phụ đề Việt):** `{ep_up}_CO_PHU_DE_9x16_1080p.mp4`
- **Bản sạch 100% gốc không chữ (`-c:v copy` màu gốc + `-14 LUFS`) + phụ đề rời:** `{ep_up}_CLEAN_MASTER_9x16_1080p.mp4` + `{ep_short}_subtitles_vi.srt`
- **Ảnh bìa dọc 9:16 (Cover Reels / Shorts `1080×1920`):** `THUMBNAIL_{ep_up}_9x16_1080x1920.png`

---

## 1. Nội Dung Đăng Facebook Reels / Facebook Page

### Caption Facebook (Copy-paste nguyên văn)
```text
{sp['fb_body']}
```

### Bình Luận Đầu Tiên Tự Ghim (Seeding kéo tương tác)
```text
{sp['fb_seeding']}
```

### Khung Giờ Đăng Khuyên Dùng
- Lên lịch **`19:45`** tối (tích *"Chia sẻ lên Bảng tin / Share to Feed"* và đặt ảnh bìa `THUMBNAIL_{ep_up}_9x16_1080x1920.png`).

---

## 2. Nội Dung Đăng YouTube Shorts

### Tiêu Đề Video (`< 70` ký tự)
- **Phương án 1 (Khuyên dùng):**
```text
{sp['yt_title_1']}
```
- **Phương án 2 (Dự phòng A/B):**
```text
{sp['yt_title_2']}
```

### Mô Tả Video (Description)
```text
{sp['yt_desc']}
```

### Thẻ Từ Khóa (YouTube Studio → Thẻ / Tags — dán 1 lần)
```text
{sp['yt_tags']}
```

### Bình Luận Ghim Trên YouTube Shorts
```text
{sp['yt_pinned']}
```

### Thiết Lập YouTube Studio
- **Danh mục:** **`Mọi người và Blog`** *(People & Blogs — Khuyên chọn số 1)*
- **Đối tượng người xem:** **`Không, đây không phải là nội dung dành cho trẻ em`**
- **Phụ đề:** Tải lên `{ep_short}_subtitles_vi.srt` (`Tiếng Việt`)
"""
    txt = f"""================================================================================
BỘ COPY-PASTE ĐĂNG VIDEO TẬP {ep_num:02d} — FACEBOOK REELS & YOUTUBE SHORTS
SERIES: NHẬT KÝ BỐ BỈM | TẬP {ep_num:02d}: {spec['title_vi']} ({total_sec} GIÂY)
================================================================================

0. FILE TẢI LÊN (series/nhat-ky-bo-bim/post_package_{ep_short}/)
- Video có phụ đề khuyên dùng : {ep_up}_CO_PHU_DE_9x16_1080p.mp4
- Video sạch + phụ đề rời     : {ep_up}_CLEAN_MASTER_9x16_1080p.mp4 + {ep_short}_subtitles_vi.srt
- Ảnh bìa 9:16                : THUMBNAIL_{ep_up}_9x16_1080x1920.png

1. FACEBOOK REELS / PAGE (Lịch khuyên dùng: 19:45 tối)
--------------------------------------------------------------------------------
[Caption Facebook]
{sp['fb_body']}

[Bình luận tự ghim]
{sp['fb_seeding']}

2. YOUTUBE SHORTS (Lịch khuyên dùng: 19:45 tối | Danh mục: Mọi người và Blog)
--------------------------------------------------------------------------------
[Tiêu đề 1 - Khuyên dùng]
{sp['yt_title_1']}

[Tiêu đề 2 - Dự phòng]
{sp['yt_title_2']}

[Mô tả Video]
{sp['yt_desc']}

[Thẻ Tags YouTube Studio]
{sp['yt_tags']}

[Bình luận ghim YouTube]
{sp['yt_pinned']}
================================================================================
"""
    (post_dir / f"02_BAI_DANG_VIDEO_{ep_up}_FB_YOUTUBE.md").write_text(md, encoding="utf-8")
    (post_dir / f"02_BAI_DANG_VIDEO_{ep_up}_FB_YOUTUBE.txt").write_text(txt, encoding="utf-8")


def write_master_12day_schedule() -> None:
    rows = [
        ("Ngày 01", "11:45 (FB Ảnh) + 19:45 (Video)", "Tập 01 + Bài ảnh 1", "Đồng Phạm Phản Bội Lúc 1 Giờ Sáng", "Phòng Khách Đêm", "post_package_ep01/EP01_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 02", "12:00 (FB Ảnh) + 19:45 (Video)", "Tập 02 + Bài ảnh 2", "Bà Cụ Non 4 Tuổi Bắt Quả Tang Bố Ăn Ké", "Bếp & Ghế Ăn Dặm", "post_package_ep02/EP02_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 03", "19:45 (Video) + 21:30 (FB Ảnh)", "Tập 03 + Bài ảnh 3", "Nước Mắt Cá Sấu Tắt Phụt Trong 0.2 Giây", "Phòng Ngủ Ban Ngày", "post_package_ep03/EP03_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 04", "19:45 tối (FB Reels + YT Shorts)", "Tập 04 (Ra mắt Bà Mai)", "Tiêu Chuẩn Kép Của Bà Khi Cháu Cưng Làm Đổ", "Phòng Khách Ngày", "post_package_ep04/EP04_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 05", "19:45 tối (FB Reels + YT Shorts)", "Tập 05 (Ra mắt Mẹ Linh)", "Gọi Bố Mười Lần Điếc Đặc, Nghe Túi Bánh Quay Đầu", "Bếp & Ghế Ăn Dặm", "post_package_ep05/EP05_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 06", "19:45 tối (FB Reels + YT Shorts)", "Tập 06 (Ra mắt cún Mochi)", "Phận Làm Boss Từ Ngày Nhà Có Em Bé 9 Tháng", "Phòng Khách Ngày", "post_package_ep06/EP06_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 07", "19:45 tối (FB Reels + YT Shorts)", "Tập 07", "Gen Di Truyền Không Trượt Phát Nào Khi Sập Nguồn", "Phòng Ngủ Đêm", "post_package_ep07/EP07_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 08", "19:45 tối (FB Reels + YT Shorts)", "Tập 08", "Khi Giao Bố Đẹp Trai Cho 2 Chị Em Mở Salon Tóc", "Phòng Khách Ngày", "post_package_ep08/EP08_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 09", "19:45 tối (FB Reels + YT Shorts)", "Tập 09", "Biểu Cảm Rùng Mình Khi Lần Đầu Nếm Miếng Quýt Chua", "Bếp & Ghế Ăn Dặm", "post_package_ep09/EP09_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 10", "19:45 tối (FB Reels + YT Shorts)", "Tập 10", "Phi Vụ Đột Kích Hộp Bánh Khi Bố Ngủ Quên Sofa", "Phòng Khách Đêm", "post_package_ep10/EP10_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 11", "19:45 tối (FB Reels + YT Shorts)", "Tập 11", "Mẹo Trông Con Rảnh Tay Của Bố Sập Tiệm Sau 3 Giây", "Phòng Khách Ngày", "post_package_ep11/EP11_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 12", "19:45 tối (FB Reels + YT Shorts)", "Tập 12", "Thử Thách Giả Vờ Đi Vắng Và Nụ Cười Tan Chảy", "Phòng Ngủ Ban Ngày", "post_package_ep12/EP12_CO_PHU_DE_9x16_1080p.mp4"),
    ]

    md_lines = [
        "# Lịch Đăng Liên Tục 12 Ngày (12 Tập Video + 3 Bài Ảnh) — **Nhật Ký Bố Bỉm**",
        "",
        "*Tất cả 12 tập đều đã qua cổng chống trùng `nkbb-05` (12 kịch bản khác nhau, 12 đạo cụ khác nhau, xoay vòng đủ 4 phòng & 6 nhân vật: Bố Minh, Mẹ Linh, Bé Đậu, Chị Kem, Bà Mai, cún Mochi). Khuyên hẹn lịch tự động trên **Meta Business Suite** & **YouTube Studio** cố định lúc **`19:45`** mỗi tối.*",
        "",
        "| Ngày | Khung giờ | Nội dung | Tiêu đề tập | Bối cảnh | File Video (bản có phụ đề) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    txt_lines = [
        "================================================================================",
        "LỊCH ĐĂNG LIÊN TỤC 12 NGÀY (12 TẬP VIDEO + 3 BÀI ẢNH) — NHẬT KÝ BỐ BỈM",
        "Khung giờ cố định khuyên dùng: 19:45 mỗi tối trên cả Facebook Reels & YouTube Shorts",
        "================================================================================",
    ]
    for day, time_s, tag, title, room, vpath in rows:
        md_lines.append(f"| **{day}** | {time_s} | **{tag}** | {title} | {room} | `{vpath}` |")
        txt_lines.append(f"{day} | {time_s} | {tag}: {title} [{room}] -> {vpath}")

    (SERIES_DIR / "LICH_DANG_12_TAP_VA_3_BAI_ANH.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    (SERIES_DIR / "LICH_DANG_12_TAP_VA_3_BAI_ANH.txt").write_text("\n".join(txt_lines) + "\n", encoding="utf-8")


def main() -> None:
    # 1. Update canonical_episode_order in character_intro_ledger.json
    ledger_path = SERIES_DIR / ".harness" / "character_intro_ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    all_ep_ids = [
        "ep01_dong_pham_phan_boi_2h_sang",
        "ep02_ba_cu_non_bat_qua_tang_bo",
        *[spec["episode_id"] for spec in EPISODES_SPECS],
    ]
    ledger["canonical_episode_order"] = all_ep_ids
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"✔ Updated character_intro_ledger.json with {len(all_ep_ids)} canonical episodes.")

    # 2. Write raw_script.json, packaging_meta.json, post guides, and compile each episode
    for spec in EPISODES_SPECS:
        ep_id = spec["episode_id"]
        ep_dir = SERIES_DIR / "episodes" / ep_id
        ep_dir.mkdir(parents=True, exist_ok=True)

        raw_script = {
            "series_slug": SERIES_SLUG,
            "episode_id": ep_id,
            "title_vi": spec["title_vi"],
            "title_en": spec["title_en"],
            "viral_archetype": spec["viral_archetype"],
            "hero_prop_tag": spec["hero_prop_tag"],
            "payoff_gesture_tag": spec["payoff_gesture_tag"],
            "social_caption_vi": spec["social_caption_vi"],
            "target_duration_sec": sum(int(s["duration_sec"]) for s in spec["shots"]),
            "master_anchor_shot_id": spec["shots"][0]["shot_id"],
            "shots": spec["shots"],
        }
        (ep_dir / "raw_script.json").write_text(json.dumps(raw_script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (ep_dir / "packaging_meta.json").write_text(
            json.dumps({"ep_num": spec["ep_num"], **spec["packaging"]}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        write_episode_post_guides(spec)

        # Compile & enforce Gate 1 + Gate 2 Anti-AI Firewall + 4-Layer Northern Voice + nkbb-05 Cross-Episode Dedup
        r = subprocess.run(
            [sys.executable, str(WORKSPACE_ROOT / "scripts" / "compile_candid_reels_series.py"), "--series", SERIES_SLUG, "--episode", ep_id],
            cwd=str(WORKSPACE_ROOT),
        )
        if r.returncode != 0:
            print(f"✘ FAILED compiling {ep_id} (code={r.returncode})")
            sys.exit(r.returncode)

    write_master_12day_schedule()
    print("✔ Bootstrapped, compiled & audited ALL 10 new episodes (ep03..ep12) + 12-day schedule!")


if __name__ == "__main__":
    main()
