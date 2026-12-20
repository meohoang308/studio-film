"""
Bootstrap, Compile & Cross-Episode Dedup-Audit 10 Brand-New Episodes (`ep13` .. `ep22`)
for `series/nhat-ky-bo-bim/` ("Nhật Ký Bố Bỉm").

Enforces:
  - 6 Locked Characters (Bé A @BeDau, Bố A @BoMinh, Mẹ A @MeLinh, Chị A @ChiKem, Bà B @BaMai, Pet B @ThuCungMochi)
  - 4 Locked Apartment Rooms (REF_SET_LIVING_PLAYMAT, REF_SET_LIVING_NIGHT, REF_SET_KITCHEN_HIGHCHAIR, REF_SET_BEDROOM_CRIB)
  - Zero consecutive same (room, lighting) pairs across ep13..ep22
  - 100% policy-safe warm Vietnamese family comedy phrasing (zero distress/pout/cry/rescue keywords)
  - True Direct-Zoom sub-group framing (off-group cast cleanly cropped out on tight shots)
  - 4-Layer Pure Hanoi Northern Vietnamese Voice Lock + Anti-AI/Anti-Clay Firewall
  - nkbb-05 Cross-Episode Anti-Duplication Gate across all 22 episodes (ep01..ep22)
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
    # ------------------------------------------------------------------ EP13
    {
        "ep_num": 13,
        "episode_id": "ep13_bo_ngao_2h_sang_ru_nham_goi",
        "title_vi": "Bố Buồn Ngủ Ôm Nhầm Gối Ru Ngủ Còn Con Ngồi Trong Cũi Nhìn",
        "title_en": "Sleepy Dad Tenderly Rocks a Folded Pillow While Baby Watches Wide Awake From Crib",
        "viral_archetype": "midnight_autopilot_pillow_rock",
        "hero_prop_tag": "folded_cream_throw_pillow_swaddle",
        "payoff_gesture_tag": "baby_waves_from_crib_dad_drops_pillow_laughing",
        "social_caption_vi": "Bố buồn ngủ ríu mắt ôm gối vỗ về còn con ngồi trong cũi xem kịch 😂🌙",
        "set_id": "SET_BEDROOM_CRIB",
        "lighting_mode": "night",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 13",
            "hook_line1": "BỐ BUỒN NGỦ ÔM NHẦM GỐI RU NGỦ",
            "hook_line2": "CÒN BÉ ĐẬU NGỒI TRONG CŨI XEM KỊCH!",
            "payoff_caption": "Mẹ gọi mới giật mình phát hiện ôm nhầm chiếc gối!",
            "thumb_line1": "BỐ ÔM NHẦM GỐI RU NGỦ LÚC ĐÊM",
            "thumb_line2": "CÒN CON NGỒI TRONG CŨI TỈNH BƠ!",
            "thumb_shot": "ep13_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Bố buồn ngủ ríu mắt ôm gối vỗ về còn con ngồi trong cũi xem kịch 😂🌙\n\n"
                "Nửa đêm Bố Minh xung phong trông con cho Mẹ Linh nghỉ sớm, kết quả buồn ngủ quá ngồi trên mép giường ôm khư khư cái gối cuộn chăn vỗ nhịp đều tăm tắp: 'Ngủ ngoan nào, bố thương'... Trong khi nhân vật chính Bé Đậu thì đang ngồi thẳng lưng trong cũi gỗ nhìn bố không chớp mắt luôn ạ 🤣🍼\n\n"
                "Các ông bố bỉm đã từng rơi vào cảnh buồn ngủ 'lú lẫn' kiểu này chưa?! 👇😂\n\n"
                "#NhatKyBoBim #BoMinh #BeDau #MeLinh #BoBimSua #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Tới đoạn Mẹ Linh hỏi nhẹ một câu mà mặt Bố Minh đứng hình luôn các bác ơi 😂🌙👇",
            "yt_title_1": "Bố buồn ngủ ôm nhầm gối ru ngủ còn con ngồi trong cũi xem kịch 😂🌙 #Shorts",
            "yt_title_2": "Pha trông con nửa đêm đi vào lòng đất của ông bố bỉm buồn ngủ 🤣🍼 #Shorts",
            "yt_desc": (
                "Nửa đêm buồn ngủ quá mức, Bố Minh ngồi ôm chặt chiếc gối bông cuộn chăn vỗ lưng ru ngủ siêu tình cảm, không hề hay biết Bé Đậu 9 tháng đang ngồi tỉnh táo 100% trong cũi gỗ nhìn bố chằm chằm! 😂🌙\n\n"
                "👉 Gia đình bạn từng có pha trông con đêm nào hài hước như này chưa? Bình luận nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #BeDau #MeLinh #BoBimSua #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, bé đậu, mẹ linh, trông con đêm, bố ru nhầm gối, bố bỉm sữa, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Có ông bố nào chăm con đêm mà mắt nhắm mắt mở ôm nhầm gối giống Bố Minh chưa ạ? 😂🌙👇",
        },
        "shots": [
            {
                "shot_id": "ep13_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "night",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left seated drowsily on the edge of the rumpled queen bed cradling a folded cream bed pillow wrapped in a light muslin blanket gently patting it with eyes half-closed",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ngủ ngoan nào, bố thương.",
                        "delivery_note": "sleepy gentle affectionate hushed midnight Hanoi young father murmur",
                        "action_beat": "sways drowsily side-to-side with eyes gently closed cradling the folded cream bed pillow wrapped in a light cotton blanket and patting it tenderly",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right sitting completely wide-awake and upright inside the natural beechwood slatted baby crib gripping the wooden rail watching dad calmly",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits upright inside the wooden slatted crib with huge bright wide-awake sparkling dark eyes staring left at dad rocking a pillow, lips calmly closed",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in dim warm 2800K midnight nightlight inside the exact locked master bedroom REF_SET_BEDROOM_CRIB (oak nightstand left with glowing warm 2800K nightlight, thermos and formula tin; low wooden queen bed center; natural beechwood slatted baby crib right): on the left sits sleepy 27yo @BoMinh (cream waffle-knit crewneck) on the bed edge with closed eyes tenderly cradling and patting a folded cream throw pillow wrapped in a white muslin cloth; on the right sits wide-awake chubby 9-month @BeDau (cream bear-ear romper) upright inside the wooden crib gripping the rail watching dad solemnly.",
            },
            {
                "shot_id": "ep13_sc01_sh02",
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
                        "id": "char_be_dau",
                        "position_hint": "center tight medium-close shot inside the wooden slatted crib gripping the beechwood rail in warm 2800K nightlight with edge of dad's cream sleeve swaying on far left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): watches dad's swaying elbow on the far left with huge curious dark eyes; Beat 2 (1.2s-2.6s): tilts his chubby head 15 degrees sideways and executes one slow calm blink; Beat 3 (2.6s-4.0s): shifts his sparkling dark eyes up toward mom's phone lens with totally relaxed closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on wide-awake chubby 9-month @BeDau seated upright inside the natural beechwood crib in warm 2800K nightlight (left side of queen bed and nightstand cleanly cropped off-frame left!): rosy mochi cheeks, huge bright curious dark eyes gripping the wooden crib rail looking left toward the soft edge of @BoMinh's cream sleeve swaying on far left, curtained bedroom window behind right.",
            },
            {
                "shot_id": "ep13_sc01_sh03",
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
                        "id": "char_me_linh",
                        "position_hint": "left tight waist-up leaning beside the bedroom doorway edge smiling amused with hand softly near her cheek watching dad",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Anh ru cái gối đấy à?",
                        "delivery_note": "amused gentle teasing hushed midnight Hanoi young mother whisper",
                        "action_beat": "tilts her head with crescent-smiling amused eyes and gestures gently toward the pillow cradled in dad's arms",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right-center tight waist-up sitting frozen on the bed holding the folded cream pillow blinking drowsily awake",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "opens his eyes slowly, freezes mid-pat staring down at the cream pillow in his lap with hilariously startled wide eyes and closed lips",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring the left-center of the bedroom in warm 2800K nightlight (wooden baby crib on far right cleanly cropped out off-frame right!): left stands pretty 25yo @MeLinh (blush-cream knit cardigan, claw clip) smiling amusedly teasing dad; right-center sits @BoMinh (cream waffle-knit crewneck) on the bed edge frozen mid-pat staring down in startled surprise at the folded cream pillow in his arms.",
            },
            {
                "shot_id": "ep13_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_BEDROOM_CRIB",
                "room_anchor_id": "SET_BEDROOM_CRIB",
                "lighting_mode": "night",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left tight waist-up setting the pillow down on the bed laughing sheepishly while tapping his own forehead with his palm",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sets the folded cream pillow down on the duvet, turns right toward the crib spotting his wide-awake son, and breaks into an embarrassed dimpled silent laugh tapping his forehead",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight waist-up inside the wooden crib beaming joyfully with two tiny milk teeth happily waving one chubby hand at dad",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "beams brightly showing two tiny lower milk teeth bouncing happily on his knees inside the wooden crib waving one chubby hand cheerfully at dad",
                    },
                ],
                "still_composition_brief": "Stepped-in medium family two-shot across the queen bed right edge and beechwood baby crib in warm 2800K nightlight: on the left @BoMinh sits with the discarded cream pillow beside his knee laughing sheepishly with one palm on his forehead; on the right chubby 9-month @BeDau beams joyfully inside the wooden crib showing two tiny milk teeth waving one chubby hand happily.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP14
    {
        "ep_num": 14,
        "episode_id": "ep14_thu_thach_guong_soi_ban_than",
        "title_vi": "Lần Đầu Soi Gương Bé Đậu Chia Bánh Cho 'Bạn Hàng Xóm'",
        "title_en": "Baby Meets Mirror Reflection Tries Sharing Cracker Then Peeks Behind Frame",
        "viral_archetype": "mirror_twin_discovery",
        "hero_prop_tag": "wooden_framed_floor_play_mirror",
        "payoff_gesture_tag": "baby_offers_cracker_to_mirror_peeks_behind_with_dog",
        "social_caption_vi": "Lần đầu soi gương tưởng gặp bạn mới, Bé Đậu nhiệt tình đút bánh luôn 🪞🍪",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 14",
            "hook_line1": "LẦN ĐẦU SOI GƯƠNG TƯỞNG BẠN MỚI",
            "hook_line2": "BÉ ĐẬU ĐÚT BÁNH RỒI NGÓ RA SAU TÌM!",
            "payoff_caption": "Cả Bé Đậu lẫn cún Mochi cùng ngó ra sau gương tìm bạn!",
            "thumb_line1": "SOI GƯƠNG TƯỞNG GẶP BẠN HÀNG XÓM",
            "thumb_line2": "NHIỆT TÌNH CHIA BÁNH SIÊU CƯNG!",
            "thumb_shot": "ep14_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Lần đầu soi gương tưởng gặp bạn mới, Bé Đậu nhiệt tình đút bánh luôn 🪞🍪\n\n"
                "Mẹ Linh đặt chiếc gương khung gỗ lên thảm cho Bé Đậu 9 tháng chơi, ông con mắt tròn xoe tưởng gặp 'bạn hàng xóm' má bánh bao giống hệt mình liền chìa ngay miếng bánh gạo mời ăn! Thấy bạn không cầm, cả Bé Đậu lẫn cún Mochi cùng ló đầu ngó ra phía sau gương tìm bạn luôn mới cưng xỉu ạ 🤣🐶\n\n"
                "Bé nhà các mẹ lần đầu nhìn thấy mình trong gương phản ứng ra sao?! 👇💛\n\n"
                "#NhatKyBoBim #BeDau #MeLinh #CunMochi #EmBeDangYeu #KhoanhKhacGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Đoạn cả Bé Đậu lẫn cục bông Mochi thò đầu ngó sau gương tìm 'bạn mới' xem cưng muốn xỉu luôn cô chú ơi 😂🪞👇",
            "yt_title_1": "Lần đầu soi gương tưởng bạn mới, Bé Đậu chia bánh rồi ngó sau tìm 🪞🍪 #Shorts",
            "yt_title_2": "Cả Bé Đậu và cún Mochi cùng tìm 'bạn trong gương' siêu đáng yêu 🐶💛 #Shorts",
            "yt_desc": (
                "Mẹ Linh đặt chiếc gương gỗ nhỏ trên thảm chơi cho Bé Đậu 9 tháng: vừa nhìn thấy bản sao má bánh bao trong gương, Bé Đậu lập tức chìa miếng bánh gạo mời bạn rồi cùng cún Phốc Sóc Mochi ngó ra sau khung gương tìm bạn cực đáng yêu! 🪞🍪\n\n"
                "👉 Bé nhà bạn có thích tự ngắm mình trong gương không? Kể nghe nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BeDau #MeLinh #CunMochi #EmBeDangYeu #GiaDinhVietNam"
            ),
            "yt_tags": "nhật ký bố bỉm, bé đậu, mẹ linh, cún mochi, em bé soi gương, chia bánh cho bạn trong gương, em bé đáng yêu, cún phốc sóc, youtube shorts việt nam",
            "yt_pinned": "Hai thanh niên Đậu và Mochi đi tìm 'bạn trong gương' có đáng yêu quá mức không ạ? 😂🪞👇",
        },
        "shots": [
            {
                "shot_id": "ep14_sc01_sh01",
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
                        "id": "char_me_linh",
                        "position_hint": "left sitting cross-legged on the EVA foam playmat gently steadying a small round-cornered wooden-framed tabletop play mirror propped upright on the mat",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Đậu nhìn xem bạn nào kìa!",
                        "delivery_note": "sweet warm bright cheerful Hanoi young mother voice",
                        "action_beat": "holds the wooden-framed tabletop mirror steady on the EVA playmat smiling warmly as baby spots his own reflection",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright on the EVA foam playmat gripping a plain white baby rice cracker gazing wide-eyed straight into the wooden-framed mirror",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "leans forward fascinated staring at his own reflection in the wooden mirror while holding a plain white baby rice cracker in his chubby right hand, lips softly closed",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "right sitting politely on all four real dog paws on the EVA foam playmat (26cm compact size) tilting his fluffy cream head curiously toward the wooden mirror",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits neatly on all four paws with ears perked curiously studying the wooden mirror frame beside baby",
                    },
                ],
                "still_composition_brief": "Bright morning apartment daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (sheer balcony curtain back-left, beige L-sofa with white muslin cloth, EVA playmat center, walnut TV console right): on the left sits pretty 25yo @MeLinh (blush-cream knit cardigan, claw clip) steadying a small wooden-framed child-safe floor mirror propped on the mat; in the center sits chubby 9-month @BeDau (cream bear-ear romper) holding a white baby rice cracker staring fascinated at the wooden mirror; on the right sits tiny 26cm fluffy cream Pomeranian @ThuCungMochi politely on four real paws tilting his head curiously.",
            },
            {
                "shot_id": "ep14_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot seated on the EVA playmat gently pressing his white baby rice cracker forward toward the wooden mirror edge on far left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.3s): gazes warmly at the wooden mirror on far left with sparkling boba eyes; Beat 2 (1.3s-2.6s): adorably extends his chubby hand tapping the white rice cracker gently against the smooth mirror glass offering to share; Beat 3 (2.6s-4.0s): pulls his hand back slightly tilting his head 15 degrees in adorable puzzled wonder with closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the EVA playmat (far-left @MeLinh and far-right Pomeranian cropped cleanly off-frame!): rosy mochi cheeks, huge sparkling curious dark eyes reaching his chubby hand forward offering a white baby rice cracker gently against the edge of the wooden mirror on left, walnut TV console neatly legible behind right.",
            },
            {
                "shot_id": "ep14_sc01_sh03",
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
                        "id": "char_me_linh",
                        "position_hint": "left-center tight waist-up giggling warmly beside the wooden mirror watching baby's generous snack offer",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Bạn ấy cười giống Đậu chưa!",
                        "delivery_note": "warm delighted affectionate chuckling Hanoi young mother voice",
                        "action_beat": "giggles warmly with bright crescent-smiling eyes lightly touching the top edge of the wooden mirror watching her son share his cracker",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center tight waist-up beaming brightly then leaning sideways to peek behind the edge of the wooden mirror",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "flashes a delighted two-milk-teeth smile, then leans eagerly sideways craning his chubby neck to peek behind the wooden mirror frame looking for the other baby",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring left-center on the EVA playmat (far-right Pomeranian cropped cleanly off-frame right!): left-center sits pretty 25yo @MeLinh (blush-cream cardigan, claw clip) giggling tenderly beside the wooden mirror; right-center sits chubby 9-month @BeDau leaning sideways with sparkling eyes trying to peek behind the wooden mirror edge.",
            },
            {
                "shot_id": "ep14_sc01_sh04",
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
                        "id": "char_be_dau",
                        "position_hint": "left-center tight floor-level close shot peeking adorably behind the side edge of the wooden mirror frame holding his rice cracker",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "peeks playfully around the back edge of the wooden mirror frame finding nobody there, then turns straight toward camera beaming with a funny surprised two-milk-teeth grin",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "right tight floor-level close shot on all four real dog paws poking his fluffy cream nose around the opposite side of the wooden mirror in twin curiosity",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "trots gently on all four paws poking his fluffy cream nose around the back of the wooden mirror alongside baby, then tilts his head puzzled straight toward camera",
                    },
                ],
                "still_composition_brief": "Tight stepped-in floor-level two-shot on the EVA playmat (@MeLinh on far left cleanly cropped out off-frame left!): left-center chubby 9-month @BeDau peeks adorably around the side of the wooden mirror frame holding his rice cracker with a cute surprised smile; right tiny 26cm fluffy cream Pomeranian @ThuCungMochi on four real paws pokes his nose behind the mirror edge in hilarious synchronized curiosity.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP15
    {
        "ep_num": 15,
        "episode_id": "ep15_camera_bat_qua_tang_bo_an_vung_banh_gao",
        "title_vi": "Camera Phòng Bếp Bắt Quả Tang Bố Ăn Vụng Bánh Ăn Dặm Của Con",
        "title_en": "Kitchen Cam Catches Dad Munching Baby Puff Canister While Baby Stares From Highchair",
        "viral_archetype": "caught_on_babycam_snack_tax",
        "hero_prop_tag": "tall_yellow_baby_puff_canister",
        "payoff_gesture_tag": "baby_slaps_highchair_tray_dad_pours_puffs_sheepishly",
        "social_caption_vi": "Đứng cạnh ghế ăn dặm chén sạch hộp bánh gạo của con và cái kết bị đòi nợ 🍿",
        "set_id": "SET_KITCHEN_HIGHCHAIR",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 15",
            "hook_line1": "BỐ ĐỨNG CHÉN SẠCH HỘP BÁNH CỦA CON",
            "hook_line2": "BÉ ĐẬU NGỒI GHẾ ĂN DẶM CHỐT ĐƠN ĐÒI NỢ!",
            "payoff_caption": "Vỗ bàn cái bốp đòi lại hộp bánh, Bố Minh đổ vội cả mớ!",
            "thumb_line1": "BỐ ĂN VỤNG BÁNH GẠO CỦA CON",
            "thumb_line2": "BỊ CHỦ NHÂN VỖ BÀN ĐÒI NỢ!",
            "thumb_shot": "ep15_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Đứng cạnh ghế ăn dặm chén sạch hộp bánh gạo của con và cái kết bị đòi nợ 🍿😂\n\n"
                "Mua hộp bánh gạo ăn dặm cho Bé Đậu 9 tháng mà Bố Minh cứ đứng cạnh ghế nếm thử một miếng, hai miếng... rồi ăn nhiệt tình hơn cả con luôn! Mẹ Linh vừa lên tiếng nhắc nhẹ, Bé Đậu lập tức vỗ hai bàn tay mũm mĩm lên khay ghế ăn dặm nhìn thẳng vào hộp bánh đòi lại chủ quyền khiến Bố Minh phải đổ vội cả nắm trả lại 🤣💛\n\n"
                "Nhà các mẹ đồ ăn dặm của con ai là người ăn nhiều nhất?! Khai thật đi ạ 👇😂\n\n"
                "#NhatKyBoBim #BoMinh #BeDau #MeLinh #AnDam #BoBimSua #ReelsVietNam"
            ),
            "fb_seeding": "Công nhận bánh ăn dặm của các bé giòn giòn nhạt nhạt mà cuốn cực, bố nào thử một miếng là ăn nửa hộp luôn 😂🍿👇",
            "yt_title_1": "Bố đứng chén hộp bánh ăn dặm của con và pha vỗ bàn đòi nợ cực gắt 🍿😂 #Shorts",
            "yt_title_2": "Mua bánh gạo cho con 9 tháng mà ông bố ăn nhiệt tình hơn cả con 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh đứng cạnh ghế ăn dặm vô tư mở hộp bánh gạo vàng của Bé Đậu 9 tháng ăn ngon lành. Vừa bị Mẹ Linh nhắc nhẹ, Bé Đậu lập tức vỗ hai bàn tay lên khay ghế đòi lại hộp bánh khiến Bố Minh cười trừ vội đổ bánh trả lại cho 'chủ nhân'! 🍿😂\n\n"
                "👉 Ở nhà bạn ai hay ăn ké đồ ăn dặm của bé nhất? Comment bên dưới nhé!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #BeDau #MeLinh #AnDam #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, bé đậu, mẹ linh, ăn vụng bánh của con, bánh gạo ăn dặm, ghế ăn dặm, bố bỉm sữa, youtube shorts việt nam",
            "yt_pinned": "Có bố mẹ nào mua bánh ăn dặm về cho con nhưng cuối cùng bố mẹ ăn hết nửa hộp không ạ? 😂🍿👇",
        },
        "shots": [
            {
                "shot_id": "ep15_sc01_sh01",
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
                        "id": "char_be_dau",
                        "position_hint": "left-center seated upright in the white-and-beechwood baby highchair wearing a pastel silicone bib watching dad intently across his empty white tray",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits upright resting both chubby hands on his empty white highchair tray staring intently rightward at dad munching straight from his tall yellow puff canister, lips calmly closed",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "center seated casually on an oak dining chair beside the highchair holding a tall yellow cylindrical baby-puff snack canister popping a star puff into his own mouth",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Bánh ăn dặm giòn phết Đậu nhỉ!",
                        "delivery_note": "casual delighted cheerful everyday Hanoi young father voice",
                        "action_beat": "shakes a tiny handful of star puffs out of the tall yellow canister into his palm and nods appreciatively with a dimpled grin while baby watches",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right standing beside the oak dining table holding a folded kitchen towel watching dad with an amused raised-eyebrow smile",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "stands relaxed resting one hand on the dining chair watching dad eat the baby snacks with a playful amused closed-lip smile",
                    },
                ],
                "still_composition_brief": "Bright natural daylight inside the exact locked open kitchen and dining room REF_SET_KITCHEN_HIGHCHAIR (white refrigerator left, white kitchen counter with kettle and bottle sterilizer behind, white-and-beechwood baby highchair left-center, oak dining table right): left-center sits chubby 9-month @BeDau (pastel silicone bib over cream bear-ear romper) in the highchair with an empty tray watching intently; center sits handsome 27yo @BoMinh (cream waffle-knit crewneck) casually snacking from a tall yellow cylindrical baby-puff canister; right stands pretty 25yo @MeLinh (blush-cream knit cardigan, claw clip) smiling amusedly.",
            },
            {
                "shot_id": "ep15_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot in the white highchair staring intently rightward toward the tall yellow puff canister held near the far right edge",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): tracks the tall yellow canister on far right with serious wide dark boba eyes; Beat 2 (1.2s-2.6s): looks down briefly at his totally empty white highchair tray and executes one slow deliberate blink; Beat 3 (2.6s-4.0s): lifts both chubby hands slightly above the tray ready to tap for his share, lips softly closed",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated in the white highchair (wearing pastel silicone bib over cream bear-ear romper; @MeLinh on right cleanly cropped off-frame!): rosy mochi cheeks, hilariously serious wide dark eyes staring toward the soft edge of @BoMinh's cream sleeve and tall yellow puff canister on far right, totally empty white highchair tray visible in foreground, white kitchen counter legible behind.",
            },
            {
                "shot_id": "ep15_sc01_sh03",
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
                        "id": "char_bo_minh",
                        "position_hint": "left-center tight waist-up seated at the oak dining table pausing awkwardly mid-snack holding the tall yellow baby-puff canister",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "freezes mid-handful holding the tall yellow canister close to his chest giving a sheepish dimpled closed-lip smile toward mom",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right tight waist-up leaning gently on the oak dining table smiling mischievously pointing at the yellow puff canister",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Hộp bánh của con sắp hết rồi!",
                        "delivery_note": "amused playful teasing warm Hanoi young mother voice",
                        "action_beat": "smiles brightly gesturing playfully at the tall yellow puff canister in dad's hand with raised amused eyebrows",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring the right side of the oak dining table (baby highchair on far left cleanly cropped out off-frame left!): left-center sits @BoMinh (cream waffle-knit crewneck) pausing sheepishly clutching the tall yellow baby-puff canister; right leans pretty 25yo @MeLinh (blush-cream cardigan, claw clip) pointing playfully at the canister with a bright teasing smile.",
            },
            {
                "shot_id": "ep15_sc01_sh04",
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
                        "id": "char_be_dau",
                        "position_hint": "left-center tight waist-up in the highchair joyfully patting his white tray beaming with two tiny milk teeth as star puffs tumble onto his tray",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "pats both chubby palms eagerly on the white highchair tray demanding his share, then beams into a triumphant two-milk-teeth smile scooping up the poured star puffs",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right-center tight waist-up leaning over sheepishly pouring a generous pile of star puffs from the tall yellow canister onto baby's tray",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "smiles sheepishly with closed lips tilting the tall yellow canister to pour a generous pile of tiny star puffs onto the baby's highchair tray in total comic surrender",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot across the white highchair tray (@MeLinh on far right cleanly cropped off-frame right!): left-center chubby 9-month @BeDau beams triumphantly with two tiny milk teeth patting his white tray; right-center @BoMinh leans in sheepishly grinning with closed lips tilting the tall yellow canister to pour star puffs generously onto baby's tray.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP16
    {
        "ep_num": 16,
        "episode_id": "ep16_ai_dan_hinh_len_mat_bo",
        "title_vi": "Bố Tỉnh Dậy Với Đầy Hình Dán Ngôi Sao Và Màn Đổ Tội Cho Cún Mochi",
        "title_en": "Dad Wakes Up Covered in Star Stickers While Sister and Baby Both Point at Innocent Dog",
        "viral_archetype": "who_drew_on_face",
        "hero_prop_tag": "colorful_star_sticker_sheet",
        "payoff_gesture_tag": "sister_and_baby_both_point_at_innocent_pomeranian",
        "social_caption_vi": "Bố ngủ quên tỉnh dậy mặt đầy hình dán ngôi sao, hai chị em đồng thanh chỉ cún Mochi ⭐🐶",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 16",
            "hook_line1": "BỐ NGỦ DẬY MẶT ĐẦY HÌNH DÁN SAO",
            "hook_line2": "HAI CHỊ EM ĐỒNG THANH ĐỔ TỘI CHO CÚN MOCHI!",
            "payoff_caption": "Mochi ngồi ngay ngắn: Ủa tự nhiên sao tới lượt tôi?!",
            "thumb_line1": "MẶT BỐ ĐẦY HÌNH DÁN NGÔI SAO",
            "thumb_line2": "HAI CHỊ EM CHỈ THẲNG CÚN MOCHI!",
            "thumb_shot": "ep16_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Bố ngủ quên tỉnh dậy mặt đầy hình dán ngôi sao, hai chị em đồng thanh chỉ cún Mochi ⭐🐶😂\n\n"
                "Bố Minh vừa chợp mắt 10 phút trên sofa tỉnh dậy thấy má trái, má phải, chóp mũi dán kín hình ngôi sao lấp lánh! Vừa quay xuống hỏi thủ phạm là ai thì Chị Kem 4 tuổi giấu vội vỉ hình dán ra sau lưng rồi cùng Bé Đậu đồng loạt giơ tay chỉ thẳng sang cún Mochi đang ngồi ngơ ngác không hiểu chuyện gì xảy ra luôn ạ 🤣✨\n\n"
                "Khổ thân cục bông Mochi làm nhân vật gánh mọi lỗi lầm trong nhà! 😂👇\n\n"
                "#NhatKyBoBim #BoMinh #ChiKem #BeDau #CunMochi #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Nhìn ánh mắt ngơ ngác vô tội của cục bông Mochi khi bị hai chị em chỉ thẳng mặt mà thương không chịu nổi 😂🐶👇",
            "yt_title_1": "Bố ngủ dậy mặt đầy hình dán sao, hai chị em đồng thanh đổ tội cún Mochi ⭐🐶 #Shorts",
            "yt_title_2": "Nỗi oan của cún Mochi khi hai chị em phối hợp đổ tội cực ăn ý 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh tỉnh dậy trên sofa với đầy hình dán ngôi sao nhiều màu khắp hai má và mũi! Vừa hỏi nhẹ 'Ai dán đầy mặt bố đây?', Chị Kem 4 tuổi liền chỉ sang cún Phốc Sóc Mochi — và Bé Đậu 9 tháng cũng giơ ngón tay mũm mĩm chỉ theo y chang! ⭐🐶😂\n\n"
                "👉 Thú cưng nhà bạn có hay bị các bé đổ tội oan như Mochi không? Bình luận nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #ChiKem #BeDau #CunMochi #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, chị kem, bé đậu, cún mochi, dán hình lên mặt bố, đổ tội cho cún, cún phốc sóc, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Trên tay Bé Đậu còn dính đúng một ngôi sao hồng mà vẫn tỉnh bơ chỉ sang Mochi luôn cô chú ơi 😂⭐👇",
        },
        "shots": [
            {
                "shot_id": "ep16_sc01_sh01",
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
                        "position_hint": "left sitting upright on the beige L-sofa waking up with five colorful pastel star stickers stuck across his cheeks and nose touching his cheek amused",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ai dán đầy mặt bố đây?",
                        "delivery_note": "amused cheerful mock-surprised everyday Hanoi young father voice",
                        "action_beat": "touches one pastel star sticker on his cheek smiling amusedly while looking down at the kids and puppy on the playmat",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "left-center sitting cross-legged on the EVA playmat casually tucking a half-peeled colorful star sticker sheet behind her back with an angelic smile",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "smoothly tucks the half-used star sticker sheet behind her back and blinks wide angelic eyes up at dad with closed lips",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center sitting upright on the EVA playmat with one stray pastel pink star sticker stuck visibly on his chubby wrist looking innocent",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits totally calm with one pink star sticker visibly stuck on his chubby wrist staring innocently up at dad, lips closed",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "far-right sitting politely on all four real dog paws on the EVA playmat (26cm compact size) looking happily up at everyone",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits neatly on all four paws blinking bright button eyes calmly unaware he is about to be blamed",
                    },
                ],
                "still_composition_brief": "Bright afternoon daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (sheer balcony curtain back-left, beige L-sofa with white muslin cloth, EVA playmat center, walnut TV console right): on the left sits handsome 27yo @BoMinh (cream waffle-knit crewneck) on the beige sofa waking up with five bright pastel star stickers stuck on his cheeks and nose touching his cheek amused; left-center on the EVA playmat sits 4yo @ChiKem (double Na-tra space buns, peach pinafore dress) tucking a colorful star sticker sheet behind her back; right-center sits chubby 9-month @BeDau (cream bear-ear romper) with one pink star sticker stuck on his wrist; far-right sits tiny 26cm cream Pomeranian @ThuCungMochi politely on four real paws.",
            },
            {
                "shot_id": "ep16_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot seated on the EVA playmat lifting his chubby wrist that clearly has a pink star sticker stuck on it",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.3s): glances down at the pink star sticker stuck on his own chubby wrist; Beat 2 (1.3s-2.6s): pauses 0.5s calmly tucking his wrist neatly onto his lap and blinks once slowly; Beat 3 (2.6s-4.0s): looks straight up into mom's phone lens with wide sparkling innocent boba eyes and totally sealed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the EVA playmat (far-left sofa, @ChiKem, and far-right Pomeranian cropped cleanly off-frame!): rosy mochi cheeks, huge innocent sparkling dark eyes, one bright pink star sticker visibly stuck on his chubby right wrist resting near his lap, closed calm lips, walnut TV console softly legible behind right.",
            },
            {
                "shot_id": "ep16_sc01_sh03",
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
                        "id": "char_chi_kem",
                        "position_hint": "left-center tight waist-up kneeling on the EVA mat blinking sweetly while pointing one small hand confidently off-right toward the puppy",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Anh Mochi dán đấy bố ạ!",
                        "delivery_note": "sweet angelic earnest confident Hanoi 4-year-old little girl voice",
                        "action_beat": "blinks wide angelic eyes earnestly and points one little finger confidently rightward toward the puppy off-frame while keeping her other hand neatly behind her back",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight waist-up sitting calmly beside his sister watching her pointing hand with bright attentive eyes",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "watches his big sister point rightward, pauses half a second nodding slightly, and raises his own chubby right hand getting ready to point right too, lips closed",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring center of the EVA playmat (far-left sofa and far-right Pomeranian cleanly cropped out off-frame!): left-center kneels 4yo @ChiKem (double Na-tra space buns, peach pinafore dress) pointing earnestly rightward with an angelic expression; right sits chubby 9-month @BeDau raising his own chubby right hand attentively with closed lips.",
            },
            {
                "shot_id": "ep16_sc01_sh04",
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
                        "position_hint": "left tight waist-up pointing straight right at Mochi with a proud solemn nod",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "holds her little pointing finger steadily aimed right at Mochi nodding solemnly with rosy cheeks and closed lips",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight waist-up pointing his chubby index finger straight right at Mochi in perfect unison with his big sister",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "extends his chubby right index finger pointing squarely at Mochi in hilarious unison with his sister, flashing a proud little closed-lip blink toward dad",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "right tight floor-level close shot sitting squarely on all four real dog paws tilting his fluffy cream head sideways in hilarious bewildered puppy innocence",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "looks left at both pointing fingers aimed right at him, then turns straight into camera executing a slow comical bewildered head-tilt on all four real paws",
                    },
                ],
                "still_composition_brief": "Tight stepped-in floor-level three-shot on the EVA playmat (far-left sofa with dad cleanly cropped off-frame left!): left 4yo @ChiKem and center chubby 9-month @BeDau BOTH point simultaneously straight right with serious innocent faces; right sits tiny 26cm fluffy cream Pomeranian @ThuCungMochi on all four real paws tilting his head sideways staring straight into camera in hilarious bewildered innocence.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP17
    {
        "ep_num": 17,
        "episode_id": "ep17_ba_noi_len_dui_banh_cho_hai_chau",
        "title_vi": "Bà Nội Lén Dúi Bánh Bông Lan Buổi Tối Và Pha Chỉ Điểm Của Cháu Cưng",
        "title_en": "Grandma Secretly Sneaks Evening Sponge Cake to Kids Until Baby Cheerfully Points Behind Sofa",
        "viral_archetype": "grandma_secret_treat_ally",
        "hero_prop_tag": "small_plate_sponge_cake_fork",
        "payoff_gesture_tag": "grandma_hides_cake_plate_baby_claps_pointing_behind_cushion",
        "social_caption_vi": "Bà Nội vừa giấu vội đĩa bánh sau lưng thì cháu cưng vui vẻ chỉ thẳng chỗ cất 🍰👵",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "night",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 17",
            "hook_line1": "BÀ NỘI LÉN DÚI BÁNH BÔNG LAN TỐI",
            "hook_line2": "VỪA GIẤU ĐĨA BÁNH THÌ BÉ ĐẬU CHỈ THẲNG CHỖ CẤT!",
            "payoff_caption": "Mặt bà cười trừ bất lực vì 'đồng minh' quá thật thà!",
            "thumb_line1": "BÀ NỘI LÉN DÚI BÁNH CHO HAI CHÁU",
            "thumb_line2": "CHÁU CƯNG CHỈ THẲNG CHỖ GIẤU!",
            "thumb_shot": "ep17_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Bà Nội vừa giấu vội đĩa bánh sau lưng thì cháu cưng vui vẻ chỉ thẳng chỗ cất 🍰👵😂\n\n"
                "Buổi tối Mẹ Linh dặn không ăn ngọt muộn, thế mà Bà Mai thương cháu vẫn lén cắt đĩa bánh bông lan mềm dúi cho Chị Kem với Bé Đậu ngồi nhâm nhi trên thảm! Vừa nghe tiếng chân mẹ bước ra, Bà Mai nhanh tay giấu vội đĩa bánh ra sau gối sofa cười tươi bảo 'Bà cháu ngồi chơi ngoan lắm' — ai ngờ Bé Đậu vỗ tay cười tít mắt chỉ thẳng tay ra đúng sau lưng bà luôn ạ 🤣💛\n\n"
                "Nhà các mẹ có bà nội/bà ngoại lúc nào cũng âm thầm 'tuồn' đồ ngon cho cháu thế này không?! 👇🥰\n\n"
                "#NhatKyBoBim #BaMai #ChiKem #BeDau #BaNoiCungChau #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Đúng kiểu đồng minh 9 tháng siêu thật thà, bà mới cất đĩa bánh được 2 giây đã chỉ thẳng vị trí luôn 😂🍰👇",
            "yt_title_1": "Bà Nội lén dúi bánh bông lan tối và pha chỉ điểm cực gắt của Bé Đậu 🍰👵 #Shorts",
            "yt_title_2": "Bà vừa giấu đĩa bánh sau gối thì cháu cưng 9 tháng vui vẻ chỉ thẳng chỗ cất 🤣 #Shorts",
            "yt_desc": (
                "Buổi tối Bà Mai thương cháu lén đem đĩa bánh bông lan vàng ươm ra chiêu đãi Chị Kem 4 tuổi và Bé Đậu 9 tháng. Nghe tiếng Mẹ Linh bước tới, bà nhanh trí giấu đĩa bánh sau gối sofa — nhưng Bé Đậu lại hào hứng vỗ tay chỉ thẳng ra chỗ giấu khiến cả nhà bật cười! 🍰👵😂\n\n"
                "👉 Bà nội/bà ngoại nhà bạn có hay lén dúi quà vặt cho cháu không? Bình luận nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BaMai #ChiKem #BeDau #GiaDinhVietNam #EmBeDangYeu"
            ),
            "yt_tags": "nhật ký bố bỉm, bà mai, chị kem, bé đậu, bà nội cưng cháu, bà lén cho bánh, hài gia đình, em bé đáng yêu, youtube shorts việt nam",
            "yt_pinned": "Đoạn Bé Đậu cười 2 răng sữa chỉ thẳng sau lưng Bà Mai cưng xỉu luôn cô chú ơi 😂🍰👇",
        },
        "shots": [
            {
                "shot_id": "ep17_sc01_sh01",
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
                        "id": "char_ba_mai",
                        "position_hint": "left sitting warmly on the beige L-sofa leaning forward holding a small white ceramic plate with soft yellow sponge cake squares whispering warmly",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ăn nhanh kẻo mẹ Linh thấy!",
                        "delivery_note": "warm playful hushed conspirator chuckle, loving Hanoi grandmother voice",
                        "action_beat": "leans down affectionately from the beige sofa offering the small plate of soft yellow sponge cake squares toward the two grandkids with a playful crinkled-eye wink",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "center kneeling eagerly on the EVA playmat holding a tiny pastel plastic fork smiling delightedly at the yellow sponge cake",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "giggles happily cupping one hand near her mouth nodding eagerly at grandma's evening treat",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right sitting excitedly upright on the EVA playmat wearing his cream bear-ear romper eyeing the yellow sponge cake plate with huge sparkling boba eyes",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "bounces softly on the playmat reaching both chubby hands eagerly toward the yellow sponge cake plate with huge bright eyes and closed lips",
                    },
                ],
                "still_composition_brief": "Caught in-medias-res in dim warm evening lamp light inside the exact locked nighttime living room REF_SET_LIVING_NIGHT (dark balcony glass behind sheer curtain, warm 3000K corner floor lamp, beige L-sofa with white muslin cloth, EVA playmat center, walnut TV console right): on the left sits cheerful 56yo @BaMai (thin reading glasses, dusty-rose linen blouse) leaning forward from the beige sofa holding a small white plate of soft yellow sponge cake squares; center kneels 4yo @ChiKem (double Na-tra space buns, peach pinafore dress) beaming happily; right sits chubby 9-month @BeDau (cream bear-ear romper) looking excitedly at the cake plate.",
            },
            {
                "shot_id": "ep17_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot seated on the EVA playmat in warm evening lamp light tracking the cake plate moving up behind the sofa on far left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): tracks the yellow cake plate moving leftward up onto the sofa with wide fascinated eyes; Beat 2 (1.2s-2.6s): blinks slowly keeping his dark eyes locked squarely on the exact spot behind the sofa cushion; Beat 3 (2.6s-4.0s): breaks into an excited bright baby grin raising one chubby arm toward that exact hiding spot, lips closed",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the EVA playmat in warm evening lighting (far-left sofa seat and @ChiKem cropped cleanly off-frame!): rosy mochi cheeks, huge sparkling dark eyes staring intently leftward tracking where the treat went, soft edge of @BaMai's dusty-rose sleeve moving on far left edge, walnut TV console legible behind right.",
            },
            {
                "shot_id": "ep17_sc01_sh03",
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
                        "id": "char_ba_mai",
                        "position_hint": "left-center tight waist-up seated upright on the beige L-sofa casually tucking the white sponge cake plate behind a throw pillow behind her elbow while smiling warmly at mom's camera",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Bà cháu ngồi chơi ngoan lắm!",
                        "delivery_note": "cheerful innocent warm amused Hanoi grandmother voice",
                        "action_beat": "neatly tucks the small white cake plate right behind the cream sofa pillow beside her elbow, folds her hands innocently in her lap, and beams warmly toward mom's phone camera",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "right tight waist-up sitting calmly on the playmat folding both hands neatly on her knees nodding angelically",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "folds both little hands neatly on her knees nodding solemnly like a model angel with closed lips",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring the left beige L-sofa and center playmat in warm evening lamp light (far-right area where @BeDau sits cleanly cropped off-frame right!): left-center sits cheerful 56yo @BaMai (reading glasses, dusty-rose linen blouse) smiling warmly with the edge of the white cake plate barely peeking behind a sofa throw pillow behind her elbow; right sits 4yo @ChiKem folding her hands neatly on her knees nodding innocently.",
            },
            {
                "shot_id": "ep17_sc01_sh04",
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
                        "id": "char_ba_mai",
                        "position_hint": "left seated on the beige L-sofa bursting into a warm sheepish crinkled-eye laugh covering her cheek as the hidden cake plate peeks right behind her elbow",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "raises her hand lightly to her cheek bursting into a warm sheepish grandmother laugh with closed lips as baby exposes the hidden cake plate behind the sofa cushion",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "center kneeling on the EVA playmat giggling behind both hands glancing affectionately at her little brother",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "cups both hands over her rosy cheeks giggling warmly at her super honest little brother",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right sitting brightly on the EVA playmat clapping happily then pointing one chubby index finger straight at the cake plate peeking behind grandma's sofa pillow",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "claps both chubby hands excitedly, then points his chubby right index finger straight at the white sponge cake plate peeking behind grandma's pillow beaming brightly with two tiny milk teeth",
                    },
                ],
                "still_composition_brief": "Stepped-in medium family three-shot in warm evening lamp light inside REF_SET_LIVING_NIGHT: left sits 56yo @BaMai on the beige sofa laughing sheepishly with the small white sponge cake plate peeking clearly behind the throw pillow next to her elbow; center kneels 4yo @ChiKem giggling behind her hands; right sits chubby 9-month @BeDau beaming proudly with two tiny milk teeth pointing his chubby finger straight at the hidden cake plate.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP18
    {
        "ep_num": 18,
        "episode_id": "ep18_bo_mac_ao_nguoc_cho_con_bi_chi_kem_chan_chinh",
        "title_vi": "Bố Cài Khuy Áo Lệch Cho Em Bị Bà Cụ Non 4 Tuổi Chỉnh Đốn",
        "title_en": "Dad Buttons Baby Cardigan Crooked and 4yo Mini-Mom Sister Steps In to Fix It",
        "viral_archetype": "sister_mini_mom_lecture",
        "hero_prop_tag": "pastel_knit_baby_cardigan_buttons",
        "payoff_gesture_tag": "sister_rebuttons_cardigan_neatly_baby_claps_proudly",
        "social_caption_vi": "Giao bố mặc áo cho em và cái kết bị bà cụ non 4 tuổi chỉnh đốn ngay tại trận 🧥👧",
        "set_id": "SET_BEDROOM_CRIB",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 18",
            "hook_line1": "BỐ CÀI KHUY ÁO LỆCH HẾT CHO EM",
            "hook_line2": "BÀ CỤ NON 4 TUỔI CHỐNG NẠNH CHỈNH ĐỐN!",
            "payoff_caption": "Chị Kem tự tay cài lại gọn gàng, Bé Đậu vỗ tay khen chị!",
            "thumb_line1": "BỐ MẶC ÁO LỆCH CHO BÉ ĐẬU",
            "thumb_line2": "BỊ CHỊ KEM 4 TUỔI CHỈNH ĐỐN!",
            "thumb_shot": "ep18_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Giao bố mặc áo cho em và cái kết bị bà cụ non 4 tuổi chỉnh đốn ngay tại trận 🧥👧😂\n\n"
                "Trời se lạnh Mẹ Linh nhờ Bố Minh mặc hộ chiếc áo khoác len xanh cho Bé Đậu 9 tháng — bố tự hào cài xong xuôi mà hai bên vạt áo lệch nhau cả một gang tay! Chị Kem 4 tuổi đi qua nhìn thấy liền chống nạnh nghiêm túc nhắc nhở rồi tự tay cài lại từng chiếc khuy gọn gàng cho em, Bé Đậu thích chí vỗ tay rào rào luôn ạ 🤣💛\n\n"
                "Các ông bố ở đây mặc quần áo cho con có hay bị lệch khuy hay mặc ngược không?! 👇😂\n\n"
                "#NhatKyBoBim #ChiKem #BoMinh #BeDau #BaCuNon #BoBimSua #ReelsVietNam"
            ),
            "fb_seeding": "Đúng là có con gái đầu lòng như có thêm 'phó giám đốc' trong nhà, bố vụng tí là bị chỉnh ngay 😂👧👇",
            "yt_title_1": "Bố cài khuy áo lệch cho em bị bà cụ non 4 tuổi chống nạnh chỉnh đốn 🧥👧 #Shorts",
            "yt_title_2": "Pha mặc áo cho con của bố bỉm và màn ra tay cực đảm của Chị Kem 4 tuổi 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh hì hụi mặc áo len xanh pastel cho Bé Đậu 9 tháng nhưng cài khuy lệch hẳn một hàng. Chị Kem 4 tuổi vừa nhìn thấy liền chống nạnh nghiêm túc chỉnh bố rồi tự tay cài lại cổ áo gọn gàng cho em trai siêu đáng yêu! 🧥👧😂\n\n"
                "👉 Bé lớn nhà bạn có hay phụ bố mẹ chăm em đảm đang như Chị Kem không? Comment nhé!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #ChiKem #BoMinh #BeDau #BaCuNon #GiaDinhVietNam"
            ),
            "yt_tags": "nhật ký bố bỉm, chị kem, bố minh, bé đậu, bố mặc áo cho con, bà cụ non 4 tuổi, chị gái chăm em, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Chị Kem 4 tuổi cài khuy chuẩn hơn cả Bố Minh 27 tuổi luôn các bác ạ 😂🧥👇",
        },
        "shots": [
            {
                "shot_id": "ep18_sc01_sh01",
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
                        "id": "char_chi_kem",
                        "position_hint": "left standing beside the sunlit queen bed with both little hands firmly on her hips inspecting baby's crooked cardigan like a tiny mom",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Bố cài khuy lệch hết rồi!",
                        "delivery_note": "adorable bossy serious mini-mom tone, crisp Hanoi 4-year-old voice",
                        "action_beat": "puts both little hands on her hips leaning slightly forward shaking her double-bun head with serious mini-mom authority pointing at the crooked cardigan buttons",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright on the sunlit queen bed wearing a soft pastel-blue knit baby cardigan over his cream bear-ear romper buttoned hilariously crooked so one collar sits much higher than the other",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits upright looking down curiously at his lopsided pastel-blue cardigan hem with wide innocent boba eyes and closed lips",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right sitting casually on the queen bed beside baby holding up a proud clumsy thumbs-up totally oblivious to the crooked buttons",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "beams proudly with a clueless dimpled smile looking down at his cardigan handiwork, then blinks realizing the collar is lopsided",
                    },
                ],
                "still_composition_brief": "Bright sunlit morning daylight inside the exact locked master bedroom REF_SET_BEDROOM_CRIB (oak nightstand left with thermos and formula tin, low wooden queen bed center with rumpled light-grey duvet, natural beechwood slatted baby crib right): on the left stands 4yo @ChiKem (double Na-tra space buns, peach pinafore dress) with hands on hips lecturing dad seriously; in the center sits chubby 9-month @BeDau wearing a soft pastel-blue knitted cardigan over his cream bear-ear romper buttoned visibly crooked with one collar noticeably higher; on the right sits handsome 27yo @BoMinh (cream waffle-knit crewneck) looking sheepishly surprised.",
            },
            {
                "shot_id": "ep18_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot seated on the sunlit queen bed tugging gently at the crooked lopsided collar of his pastel-blue knit cardigan",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.3s): looks down touching one misaligned button on his pastel-blue cardigan with curious chubby fingers; Beat 2 (1.3s-2.6s): tilts his head 15 degrees right glancing calmly at dad with one slow blink; Beat 3 (2.6s-4.0s): turns his sparkling dark eyes straight into mom's phone lens with cute amused skepticism and closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the sunlit queen bed (@ChiKem on left and @BoMinh on right cleanly cropped off-frame!): rosy mochi cheeks, huge curious dark eyes looking down touching the visibly crooked button on his pastel-blue knit baby cardigan over his cream romper, wooden crib slats softly legible behind right.",
            },
            {
                "shot_id": "ep18_sc01_sh03",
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
                        "id": "char_be_dau",
                        "position_hint": "left-center tight waist-up seated calmly on the bed wearing the crooked pastel-blue cardigan staring steadily at dad",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits patiently watching dad's lame fashion excuse with wide calm dark eyes and relaxed closed lips",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right tight waist-up sitting on the bed scratching the back of his neck with a cheeky amused dimpled grin",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Mốt thời trang mới đấy chị Kem!",
                        "delivery_note": "playful cheeky amused sheepish everyday Hanoi young father voice",
                        "action_beat": "scratches the back of his neck flashing a cheeky playful dimpled smile trying to pass off the crooked cardigan as high fashion",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring center-right on the sunlit queen bed (@ChiKem on far left cleanly cropped out off-frame left!): left-center sits chubby 9-month @BeDau in his crooked pastel-blue knit cardigan watching calmly; right sits handsome 27yo @BoMinh (cream waffle-knit crewneck) scratching his neck grinning cheekily defending his styling.",
            },
            {
                "shot_id": "ep18_sc01_sh04",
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
                        "id": "char_chi_kem",
                        "position_hint": "left tight waist-up leaning gently over the bed smoothing baby's now-perfectly-buttoned pastel-blue cardigan collar with a proud loving big-sister smile",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "smooths down her baby brother's neatly straightened pastel-blue cardigan collar with careful proud big-sister tenderness and a beaming closed-lip smile",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight waist-up wearing his neatly straightened pastel-blue cardigan clapping both chubby hands beaming happily with two tiny milk teeth",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "claps both chubby hands joyfully beaming with two tiny lower milk teeth admiring his neat cardigan and loving big sister",
                    },
                    {
                        "id": "char_bo_minh",
                        "position_hint": "right tight waist-up applauding softly with an amused proud sheepish dimpled grin watching his 4yo daughter outshine him",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "gives a gentle proud amused smile nodding admiringly with closed lips as his 4-year-old daughter saves the day",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot on the sunlit queen bed: left 4yo @ChiKem proudly smooths baby's neatly aligned pastel-blue cardigan collar with a sweet beaming smile; center chubby 9-month @BeDau claps both chubby hands beaming joyfully with two tiny milk teeth; right @BoMinh grins warmly and sheepishly watching them.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP19
    {
        "ep_num": 19,
        "episode_id": "ep19_thu_thach_chon_bo_hay_me",
        "title_vi": "Thử Thách Chọn Bố Hay Mẹ Và Cú Quay Xe Thẳng Tới Chùm Chìa Khóa",
        "title_en": "Pick Dad or Mom Challenge Ends With Baby Crawling Straight Past Both for Shiny Keys",
        "viral_archetype": "pick_dad_or_mom_plot_twist",
        "hero_prop_tag": "shiny_household_keychain_bundle",
        "payoff_gesture_tag": "baby_bypasses_both_parents_grabs_shiny_keys_triumphantly",
        "social_caption_vi": "Thử thách chọn bố hay mẹ và cú quay xe đi thẳng tới 'chân ái' của Bé Đậu 🔑😂",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 19",
            "hook_line1": "THỬ THÁCH CHỌN BỐ HAY CHỌN MẸ",
            "hook_line2": "BÉ ĐẬU BỎ QUA CẢ HAI LAO THẲNG TỚI 'CHÂN ÁI'!",
            "payoff_caption": "Bố mẹ dang tay mỏi nhừ, con chỉ mê chùm chìa khóa!",
            "thumb_line1": "CHỌN BỐ HAY CHỌN MẸ ĐÂY?!",
            "thumb_line2": "BÉ ĐẬU QUAY XE CHỌN CHÌA KHÓA!",
            "thumb_shot": "ep19_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Thử thách chọn bố hay mẹ và cú quay xe đi thẳng tới 'chân ái' của Bé Đậu 🔑😂\n\n"
                "Bố Minh với Mẹ Linh hăm hở quỳ hai bên thảm dang rộng vòng tay thi xem Bé Đậu 9 tháng yêu ai hơn... Thanh niên ngồi giữa nhìn trái, nhìn phải đầy cân nhắc rồi quyết định bò thẳng qua giữa hai bố mẹ, vồ ngay chùm chìa khóa sáng loáng nằm phía trước ngồi cười tít mắt khoe 2 răng sữa luôn ạ 🤣💛\n\n"
                "Bố mẹ nhà các bác thử trò này bao giờ chưa? Có bị con 'bơ đẹp' để chọn điều khiển hay chìa khóa không?! 👇😂\n\n"
                "#NhatKyBoBim #BoMinh #MeLinh #BeDau #ThuThachChonBoHayMe #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Cả Bố Minh lẫn Mẹ Linh đều thua trắng tay trước chùm chìa khóa xe nhà luôn các bác ơi 😂🔑👇",
            "yt_title_1": "Thử thách chọn bố hay mẹ và cú quay xe thẳng tới chùm chìa khóa 🔑😂 #Shorts",
            "yt_title_2": "Bố mẹ dang tay mỏi nhừ nhưng Bé Đậu 9 tháng lại chọn 'chân ái' khác 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh và Mẹ Linh cùng dang tay gọi Bé Đậu 9 tháng để thử xem con thương ai hơn. Sau 3 giây suy nghĩ siêu nghiêm túc, Bé Đậu liền bò thẳng qua giữa hai bố mẹ lao tới tóm gọn chùm chìa khóa sáng bóng cực hài hước! 🔑😂\n\n"
                "👉 Bé nhà bạn có mê chìa khóa hơn cả bố mẹ thế này không? Bình luận nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #MeLinh #BeDau #EmBeDangYeu #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, mẹ linh, bé đậu, thử thách chọn bố hay mẹ, em bé bò, em bé thích chìa khóa, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Đoạn Bố Minh và Mẹ Linh nhìn nhau cười bất lực khi con ôm chùm chìa khóa cưng xỉu 😂🔑👇",
        },
        "shots": [
            {
                "shot_id": "ep19_sc01_sh01",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "STANDARD_WIDE",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "hook_in_medias_res",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left kneeling eagerly on the left edge of the EVA playmat opening both arms wide calling baby with a huge dimpled smile",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Đậu lại đây ôm bố nào!",
                        "delivery_note": "cheerful enthusiastic encouraging bright Hanoi young father voice",
                        "action_beat": "kneels leaning forward opening both arms wide beckoning happily toward the baby in center",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright right in the middle of the EVA playmat glancing between dad on left and mom on right, with a shiny silver metal keychain resting visibly on the front-center mat edge",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits squarely in the center glancing left toward dad then right toward mom while noticing a shiny household keychain resting right on the front mat edge",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right kneeling eagerly on the right edge of the EVA playmat opening both arms wide smiling sweetly waiting for baby",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "kneels smiling sweetly with crescent eyes opening both arms wide beckoning gently with closed lips",
                    },
                ],
                "still_composition_brief": "Bright afternoon daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (sheer balcony curtain back-left, beige L-sofa with white muslin cloth, EVA playmat center, walnut TV console right): on the left kneels handsome 27yo @BoMinh (cream waffle-knit crewneck) opening both arms wide calling eagerly; in the center sits chubby 9-month @BeDau (cream bear-ear romper) squarely between them with a shiny silver household keychain with a small pastel silicone tag resting on the front-center EVA mat; on the right kneels pretty 25yo @MeLinh (blush-cream knit cardigan, claw clip) opening both arms wide smiling warmly.",
            },
            {
                "shot_id": "ep19_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot seated on the EVA playmat looking left, then right, then locking huge sparkling eyes down onto the shiny metal keychain in front of him",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): glances politely left then right weighing his options with cute serious cheeks; Beat 2 (1.2s-2.5s): eyes suddenly lock down onto the shiny silver metal keychain sitting in front of his knees and sparkle wide open; Beat 3 (2.5s-4.0s): leans forward onto his chubby hands eagerly heading straight toward the keys with closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau on the EVA playmat (@BoMinh on far left and @MeLinh on far right cleanly cropped off-frame!): rosy mochi cheeks, huge delighted sparkling dark eyes locking straight down onto the shiny silver household keychain resting on the front mat right in front of his knees, beige L-sofa cleanly visible behind.",
            },
            {
                "shot_id": "ep19_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 5,
                "narrative_phase": "confrontation_excuse",
                "characters_left_to_right": [
                    {
                        "id": "char_be_dau",
                        "position_hint": "left-center tight floor-level shot crawling happily straight forward right past mom's waiting hands toward the front-center keychain",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "crawls briskly straight forward across the EVA foam mat completely ignoring both sides with laser focus on the shiny metal keys ahead",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right tight waist-up kneeling smiling confidently clapping softly trying to win baby over",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Đậu về đội mẹ nhé con!",
                        "delivery_note": "sweet cheerful encouraging playful Hanoi young mother voice",
                        "action_beat": "claps both hands gently with a confident radiant smile leaning closer trying to coax baby rightward",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring center-right of the EVA playmat (@BoMinh on far left cleanly cropped out off-frame left!): left-center chubby 9-month @BeDau crawls eagerly forward straight toward the shiny silver keychain near the front mat edge; right kneels pretty 25yo @MeLinh (blush-cream knit cardigan, claw clip) clapping warmly inviting him to her side.",
            },
            {
                "shot_id": "ep19_sc01_sh04",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "day",
                "camera_shot_type": "MACRO_INSERT",
                "camera_rig": "HOME_BABYCAM_WIDE_CORNER",
                "duration_sec": 6,
                "narrative_phase": "true_payoff_cliffhanger",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left kneeling on the EVA mat lowering his empty outstretched arms exchanging a hilarious stunned amused glance across at mom",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "lowers his empty outstretched arms shrugging playfully and shares an amused stunned grin across at mom with closed lips",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center foreground sitting up triumphantly right in front of both parents holding up the shiny silver metal keychain beaming with two tiny milk teeth",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits up proudly in front-center jingling the shiny metal household keychain happily in both chubby hands beaming with a radiant two-milk-teeth smile",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right kneeling on the EVA mat lowering her empty arms laughing silently shaking her head in amused disbelief",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "lowers both empty outstretched hands and breaks into a bright amused crescent-eye laugh shaking her head softly with closed lips",
                    },
                ],
                "still_composition_brief": "Stepped-in medium family three-shot on the EVA playmat: foreground-center sits chubby 9-month @BeDau beaming victoriously with two tiny milk teeth holding up the shiny silver household keychain; behind-left kneels @BoMinh shrugging playfully with empty arms; behind-right kneels @MeLinh laughing amusedly shaking her head with empty arms.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP20
    {
        "ep_num": 20,
        "episode_id": "ep20_thuc_don_an_dam_bo_nau_vs_me_nau",
        "title_vi": "Phản Ứng Trái Ngược Khi Nếm Cháo Bố Nấu Và Cháo Mẹ Nấu",
        "title_en": "Baby Politely Guides Away Dad's Porridge Spoon Then Beams Wide for Mom's Bowl",
        "viral_archetype": "taste_test_shudder_repeat",
        "hero_prop_tag": "ceramic_blue_and_pink_porridge_bowls",
        "payoff_gesture_tag": "baby_steers_dad_spoon_away_claps_for_mom_spoon_dad_tastes_surprised",
        "social_caption_vi": "Màn chấm điểm ẩm thực không nể nang của giám khảo 9 tháng tuổi 🥣😂",
        "set_id": "SET_KITCHEN_HIGHCHAIR",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 20",
            "hook_line1": "CHÁO BÍ ĐỎ BỐ NẤU VS CHÁO MẸ NẤU",
            "hook_line2": "GIÁM KHẢO 9 THÁNG CHẤM ĐIỂM CỰC PHŨ!",
            "payoff_caption": "Bố tự nếm thử bát mình nấu mới hiểu tại sao con đẩy ra!",
            "thumb_line1": "CHÁO BỐ NẤU VS CHÁO MẸ NẤU",
            "thumb_line2": "GIÁM KHẢO 9 THÁNG CHẤM CỰC PHŨ!",
            "thumb_shot": "ep20_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Màn chấm điểm ẩm thực không nể nang của giám khảo 9 tháng tuổi 🥣😂\n\n"
                "Bố Minh hì hụi cả sáng hầm bát cháo bí đỏ màu xanh tự tin mời Bé Đậu thưởng thức — ông con nếm đúng một chấm, đứng hình 2 giây rồi nhẹ nhàng lấy tay đẩy thìa bố sang một bên! Tới lượt bát cháo hồng của Mẹ Linh đưa sang thì mắt sáng rực nhoài người cười tít mắt đòi ăn tiếp, Bố Minh tự nếm thử bát mình mới giật mình cười trừ 🤣💛\n\n"
                "Ở nhà các mẹ ai là đầu bếp 'ruột' được các bé chấm 10 điểm tuyệt đối?! 👇🍲\n\n"
                "#NhatKyBoBim #BoMinh #MeLinh #BeDau #AnDam #BoVaoBep #ReelsVietNam"
            ),
            "fb_seeding": "Giám khảo Đậu đẩy thìa nhẹ nhàng cực lịch sự mà lòng Bố Minh tan nát luôn các bác ơi 😂🥣👇",
            "yt_title_1": "Phản ứng trái ngược khi nếm cháo bố nấu và cháo mẹ nấu 🥣😂 #Shorts",
            "yt_title_2": "Bố tự tin vào bếp hầm cháo cho con và cái kết giám khảo 9 tháng chấm điểm phũ 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh tự hào vào bếp hầm bát cháo bí đỏ mời Bé Đậu 9 tháng ăn dặm, kết quả bé nếm một chút rồi lịch sự đẩy thìa bố ra, còn đưa bát cháo Mẹ Linh nấu sang thì cười tít mắt ăn ngon lành! Đoạn cuối Bố Minh tự nếm thử mới ngã ngửa! 🥣😂\n\n"
                "👉 Ông bố nhà bạn vào bếp nấu ăn dặm cho con kết quả thế nào? Kể nghe nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #MeLinh #BeDau #AnDam #BoVaoBep"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, mẹ linh, bé đậu, cháo ăn dặm, bố vào bếp, mẹ nấu ăn, em bé ăn dặm, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Chắc Bố Minh hầm cháo bí đỏ quên xem công thức rồi, tự nếm xong cười trừ luôn 😂🥣👇",
        },
        "shots": [
            {
                "shot_id": "ep20_sc01_sh01",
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
                        "position_hint": "left standing beside the white highchair proudly holding a small pastel-blue ceramic bowl of pumpkin porridge and extending a silicone baby spoon toward baby",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Cháo bí đỏ bố hầm chuẩn vị!",
                        "delivery_note": "proud confident cheerful everyday Hanoi young father voice",
                        "action_beat": "holds up his small pastel-blue ceramic porridge bowl proudly offering a tiny spoonful toward baby with a beaming confident smile",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright in the white-and-beechwood highchair wearing a pastel silicone bib eyeing dad's silicone spoon curiously",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "leans forward slightly sniffing dad's spoon with huge curious dark eyes and closed lips",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right seated on an oak dining chair beside the oak dining table holding a matching small pastel-pink ceramic porridge bowl smiling amused",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "holds her small pastel-pink ceramic porridge bowl calmly smiling with amused knowing crescent eyes and closed lips",
                    },
                ],
                "still_composition_brief": "Bright natural morning daylight inside the exact locked open kitchen and dining room REF_SET_KITCHEN_HIGHCHAIR (white refrigerator left, white kitchen counter with kettle and bottle sterilizer behind, white-and-beechwood baby highchair center, oak dining table right): left stands handsome 27yo @BoMinh (cream waffle-knit crewneck) proudly offering a silicone baby spoon from a small pastel-blue ceramic bowl; center sits chubby 9-month @BeDau (pastel silicone bib over cream bear-ear romper) in the highchair eyeing the spoon; right sits pretty 25yo @MeLinh (blush-cream cardigan, claw clip) at the oak dining table holding a small pastel-pink ceramic bowl smiling amused.",
            },
            {
                "shot_id": "ep20_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot in the white highchair gently guiding dad's silicone spoon sideways with one polite chubby palm",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): pauses totally motionless for 0.5s evaluating the taste with hilariously serious food-critic dark eyes; Beat 2 (1.2s-2.6s): blinks slowly once, raises one chubby hand, and gently steers dad's spoon off-left out of the way with utmost baby politeness; Beat 3 (2.6s-4.0s): turns his bright hopeful eyes right toward mom's bowl with closed lips",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated in the white highchair (wearing pastel silicone bib; @BoMinh on far left and @MeLinh on far right cleanly cropped off-frame!): rosy mochi cheeks, hilarious polite deadpan food-critic eyes gently raising one chubby palm steering the tip of a silicone spoon away on far left edge, kitchen cabinets cleanly legible behind.",
            },
            {
                "shot_id": "ep20_sc01_sh03",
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
                        "position_hint": "left-center tight waist-up in the highchair lighting up with huge eager sparkling eyes leaning right toward mom's spoon",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "eyes sparkle wide open the moment mom lifts her pink bowl, leaning eagerly rightward bouncing excitedly in his highchair",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right tight waist-up at the oak dining table chuckling tenderly holding up a baby spoon from her small pastel-pink ceramic bowl",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Thử muỗng cháo mẹ nấu xem!",
                        "delivery_note": "warm affectionate playful amused Hanoi young mother voice",
                        "action_beat": "giggles softly holding her small pastel-pink ceramic porridge bowl and extending a neat silicone spoonful warmly toward the eager baby",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring center-right of the dining table (@BoMinh on far left cleanly cropped out off-frame left!): left-center sits chubby 9-month @BeDau in his white highchair leaning excitedly right with huge joyful eyes; right sits pretty 25yo @MeLinh (blush-cream cardigan, claw clip) smiling warmly holding her small pastel-pink porridge bowl and spoon.",
            },
            {
                "shot_id": "ep20_sc01_sh04",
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
                        "position_hint": "left tight waist-up taking a taste from his own pastel-blue bowl and widening his eyes in hilarious comical realization",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "takes a curious taste from his own pastel-blue bowl, freezes widening both eyes in funny sheepish realization, and smiles awkwardly with closed lips",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight waist-up in the highchair clapping both chubby hands beaming happily with two tiny milk teeth after tasting mom's spoon",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "claps both chubby hands delightedly beaming a radiant two-milk-teeth smile leaning happily toward mom's pink bowl",
                    },
                    {
                        "id": "char_me_linh",
                        "position_hint": "right tight waist-up laughing warmly with bright crescent eyes watching dad's surprised expression",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "laughs softly behind her free hand with sparkling crescent eyes watching dad finally taste his own porridge",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot across the white highchair tray: left @BoMinh tastes a spoonful from his own pastel-blue bowl widening his eyes in comical surprised realization; center chubby 9-month @BeDau claps both chubby hands beaming joyfully with two tiny milk teeth; right @MeLinh laughs warmly holding her pastel-pink bowl.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP21
    {
        "ep_num": 21,
        "episode_id": "ep21_cun_mochi_giam_sat_bo_gap_do",
        "title_vi": "Bố Tự Hào Gấp Quần Áo Gọn Gàng Và Đội Phá Đảo 9 Tháng Tuổi",
        "title_en": "Dad Proudly Folds Neat Stack of Baby Onesies While Baby Unfolds It Under Dog Supervision",
        "viral_archetype": "pet_inspector_quality_control",
        "hero_prop_tag": "neatly_folded_pastel_baby_onesie_stack",
        "payoff_gesture_tag": "baby_scatters_folded_onesies_pomeranian_gives_solemn_inspector_look",
        "social_caption_vi": "Gấp quần áo 20 phút cho con và tốc độ tháo dỡ trong đúng 3 giây của Bé Đậu 👕🐶",
        "set_id": "SET_BEDROOM_CRIB",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 21",
            "hook_line1": "BỐ GẤP QUẦN ÁO 20 PHÚT GỌN NHƯ TỦ SHOP",
            "hook_line2": "BÉ ĐẬU 'KIỂM TRA CHẤT LƯỢNG' TRONG ĐÚNG 3 GIÂY!",
            "payoff_caption": "Mochi ngồi cạnh gật gù như thanh tra nghiệm thu công trình!",
            "thumb_line1": "GẤP ĐỒ 20 PHÚT, THÁO DỠ 3 GIÂY",
            "thumb_line2": "BỐ ĐỨNG HÌNH, MOCHI LÀM THANH TRA!",
            "thumb_shot": "ep21_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Gấp quần áo 20 phút cho con và tốc độ tháo dỡ trong đúng 3 giây của Bé Đậu 👕🐶😂\n\n"
                "Bố Minh hì hục gấp từng chiếc body mềm của con vuông vức xếp chồng lên giường, vừa quay sang khoe Mẹ Linh 'Mười điểm bố đảm đang luôn!'... Ai ngờ quay lại thì thanh niên Bé Đậu 9 tháng đã bung sạch cả chồng áo ra tung bay đầy giường, còn cục bông Mochi ngồi ngay bên cạnh nhìn bố đầy nghiêm túc như thanh tra kiểm định vậy ạ 🤣💛\n\n"
                "Có mẹ nào gấp quần áo xong chưa kịp cất tủ đã bị 'trợ lý nhí' phụ tháo ra hết như này chưa?! 👇😂\n\n"
                "#NhatKyBoBim #BoMinh #BeDau #CunMochi #BoDamDang #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Tốc độ gấp 20 phút không bao giờ đọ lại tốc độ bung đồ 3 giây của các thanh niên 9 tháng 😂👕👇",
            "yt_title_1": "Bố gấp đồ 20 phút gọn như shop và tốc độ tháo dỡ 3 giây của Bé Đậu 👕🐶 #Shorts",
            "yt_title_2": "Cún Mochi ngồi làm thanh tra nhìn Bố Minh bị Bé Đậu phá chồng quần áo 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh tỉ mỉ gấp gọn cả chồng quần áo pastel của Bé Đậu trên giường rồi tự hào khoe 'Mười điểm bố đảm đang!'. Vừa quay đi 3 giây, Bé Đậu 9 tháng đã vui vẻ kéo bung sạch cả chồng áo còn cún Phốc Sóc Mochi ngồi nhìn như thanh tra chất lượng! 👕🐶😂\n\n"
                "👉 Bé nhà bạn có đam mê 'phụ bố mẹ gấp quần áo' kiểu này không? Comment nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #BeDau #CunMochi #EmBeDangYeu #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, bé đậu, cún mochi, gấp quần áo cho con, em bé nghịch quần áo, cún phốc sóc, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Đoạn Bé Đậu ngồi giữa đống áo bung cười toe toét 2 răng sữa nhìn cưng chịu không nổi 😂👕👇",
        },
        "shots": [
            {
                "shot_id": "ep21_sc01_sh01",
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
                        "position_hint": "left kneeling cheerfully beside the sunlit queen bed patting a crisp neat stack of folded pastel cotton baby onesies on the grey duvet",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Gấp gọn gàng chưa hai sếp!",
                        "delivery_note": "proud upbeat playful everyday Hanoi young father voice",
                        "action_beat": "pats the top of his neat folded stack of pastel baby onesies proudly gesturing toward baby and puppy like presenting to two bosses",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center seated upright on the sunlit queen bed right beside the neat folded onesie stack staring at it with huge mischievous sparkling eyes",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits upright eyeing the neat stack of folded pastel baby shirts with delighted curious sparkling eyes, hands hovering eagerly",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "right sitting straight and solemn on all four real dog paws on the queen bed mattress (26cm compact size) watching dad's folding like a serious inspector",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits straight on all four paws with ears perked watching dad's neat clothes stack solemnly like a tiny fluffy quality-control boss",
                    },
                ],
                "still_composition_brief": "Bright sunlit morning daylight inside the exact locked master bedroom REF_SET_BEDROOM_CRIB (oak nightstand left with thermos and formula tin, low wooden queen bed center with rumpled light-grey duvet, natural beechwood slatted baby crib right): on the left kneels handsome 27yo @BoMinh (cream waffle-knit crewneck) proudly patting a neat folded stack of pastel cotton baby onesies; center sits chubby 9-month @BeDau (cream bear-ear romper) staring eagerly at the folded stack; right sits tiny 26cm fluffy cream Pomeranian @ThuCungMochi upright on four real paws watching like a serious supervisor.",
            },
            {
                "shot_id": "ep21_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot seated on the sunlit queen bed reaching both chubby hands eagerly onto the neat pastel folded onesie stack",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): gazes at the neat stack of pastel baby clothes with sparkling delighted eyes; Beat 2 (1.2s-2.6s): grabs the top folded pastel-mint baby shirt with both chubby hands and gives it a cheerful tug; Beat 3 (2.6s-4.0s): smiles brightly as the folded stack begins tumbling open across the bed, lips calmly closed",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the sunlit queen bed (@BoMinh on far left and @ThuCungMochi on far right cleanly cropped off-frame!): rosy mochi cheeks, huge excited sparkling eyes grabbing the top pastel cotton baby shirt from the neat folded stack right in front of his knees, wooden baby crib slats visible softly behind right.",
            },
            {
                "shot_id": "ep21_sc01_sh03",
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
                        "position_hint": "left-center tight waist-up turning proudly toward mom's phone camera flashing a confident thumbs-up totally unaware baby is unfolding everything right beside him",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Mười điểm bố đảm đang luôn!",
                        "delivery_note": "cheerful proud playful beaming everyday Hanoi young father voice",
                        "action_beat": "flashes a proud thumbs-up toward mom's phone camera grinning happily while right beside his elbow baby cheerfully pulls the neatly folded clothes apart",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right tight waist-up seated happily on the bed pulling folded pastel baby shirts wide open into a fluffy pile right behind dad's elbow",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "cheerfully pulls and unfolds two pastel baby shirts tossing them softly across the grey duvet with pure joyful baby energy and closed lips",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium two-shot favoring left-center on the sunlit queen bed (@ThuCungMochi on far right cleanly cropped out off-frame right!): left-center @BoMinh (cream waffle-knit crewneck) grins proudly giving mom's phone camera a confident thumbs-up; right chubby 9-month @BeDau joyfully unfolds the pastel cotton baby clothes into a fluffy messy pile right beside dad's arm.",
            },
            {
                "shot_id": "ep21_sc01_sh04",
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
                        "position_hint": "left tight waist-up turning back around blinking in funny speechless disbelief holding one tiny unfolded sock",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "turns back around spotting his ruined clothes stack, lowers his thumbs-up slowly, and flashes a comical defeated dimpled smile with closed lips",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "center tight waist-up sitting triumphantly right in the middle of the unfolded fluffy pastel baby clothes waving a tiny pastel shirt beaming with two milk teeth",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits beaming victoriously amidst the unfolded pastel baby shirts waving one soft cotton shirt happily showing two tiny milk teeth",
                    },
                    {
                        "id": "char_cun_mochi",
                        "position_hint": "right tight waist-up sitting neatly on four real paws on the bed staring straight at dad with a hilarious calm inspector tilt",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits completely composed on all four real paws turning his fluffy cream head straight toward dad with a solemn calm supervisor stare",
                    },
                ],
                "still_composition_brief": "Tight stepped-in waist-up three-shot on the sunlit queen bed: left @BoMinh blinks in amused comic defeat looking at the unfolded laundry pile; center chubby 9-month @BeDau beams joyfully with two tiny milk teeth sitting amidst fluffy unfolded pastel baby onesies waving one shirt proudly; right tiny 26cm cream Pomeranian @ThuCungMochi sits on four real paws staring straight at dad like a calm strict inspector.",
            },
        ],
    },
    # ------------------------------------------------------------------ EP22
    {
        "ep_num": 22,
        "episode_id": "ep22_bo_trum_chan_u_oa_bi_ca_nha_bo_dep",
        "title_vi": "Bố Trùm Chăn Chơi Ú Òa Đầy Tâm Huyết Nhưng Bị Cả Nhà Bơ Đẹp",
        "title_en": "Dad Dramatically Pops Out of Peekaboo Blanket Only to Find Whole Family Happily Playing Without Him",
        "viral_archetype": "peekaboo_dad_ignored_by_whole_family",
        "hero_prop_tag": "soft_beige_knit_throw_blanket",
        "payoff_gesture_tag": "dad_pops_out_blanket_grandma_sister_baby_busy_laughing_together",
        "social_caption_vi": "Bố trùm chăn chơi ú òa đầy tâm huyết, mở chăn ra thấy cả nhà bơ đẹp 😂🧣",
        "set_id": "SET_LIVING_PLAYMAT",
        "lighting_mode": "day",
        "packaging": {
            "ep_badge": "NHẬT KÝ BỐ BỈM • TẬP 22",
            "hook_line1": "BỐ TRÙM CHĂN CHƠI Ú ÒA ĐẦY TÂM HUYẾT",
            "hook_line2": "MỞ CHĂN RA THẤY CẢ NHÀ QUÊN MẤT SỰ TỒN TẠI!",
            "payoff_caption": "Ba bà cháu cười nói rôm rả, Bố Minh tự chơi một mình!",
            "thumb_line1": "BỐ TRÙM CHĂN Ú ÒA ĐẦY TÂM HUYẾT",
            "thumb_line2": "MỞ RA THẤY CẢ NHÀ BƠ ĐẸP!",
            "thumb_shot": "ep22_sc01_sh04",
        },
        "social_post": {
            "fb_body": (
                "Bố trùm chăn chơi ú òa đầy tâm huyết, mở chăn ra thấy cả nhà bơ đẹp 😂🧣\n\n"
                "Bố Minh diễn hết mình trùm chiếc chăn len kín đầu chuẩn bị cú 'Ú òa' bất ngờ nhất thế kỷ để làm Bé Đậu cười... Ai ngờ vừa trùm chăn lên là Bà Mai bảo 'Kệ bố trùm chăn đi các cháu!', cả ba bà cháu quay sang xếp vòng gỗ cười nói rôm rả. Tới lúc Bố Minh hất chăn nhảy ra thì chẳng ai thèm quay lại nhìn luôn ạ 🤣💛\n\n"
                "Ông bố nhà các bác bày trò dỗ con có bao giờ bị cả nhà 'bơ đẹp' như Bố Minh không?! 👇😂\n\n"
                "#NhatKyBoBim #BoMinh #BaMai #ChiKem #BeDau #HaiGiaDinh #ReelsVietNam"
            ),
            "fb_seeding": "Khổ thân Bố Minh diễn sâu hết cỡ mà 3 bà cháu đang bận xếp vòng vui quá quên luôn bố đang trùm chăn 😂🧣👇",
            "yt_title_1": "Bố trùm chăn chơi ú òa đầy tâm huyết, mở chăn ra thấy cả nhà bơ đẹp 😂🧣 #Shorts",
            "yt_title_2": "Pha diễn ú òa đi vào lòng đất của Bố Minh trước đội hình 3 bà cháu 🤣 #Shorts",
            "yt_desc": (
                "Bố Minh háo hức trùm chiếc chăn len mềm lên đầu chơi trốn tìm ú òa dỗ Bé Đậu 9 tháng, nhưng Bà Mai, Chị Kem và Bé Đậu lại mải mê chơi xếp vòng màu cười rôm rả quên luôn bố! Lúc Bố Minh tung chăn ra mới ngơ ngác bật cười! 😂🧣\n\n"
                "👉 Ở nhà bạn có hay trêu bố kiểu này không? Bình luận cho vui nha!\n"
                "🔔 ĐĂNG KÝ KÊNH Nhật Ký Bố Bỉm đón xem tập mới lúc 19:45 mỗi tối!\n\n"
                "#Shorts #NhatKyBoBim #BoMinh #BaMai #ChiKem #BeDau #HaiGiaDinh"
            ),
            "yt_tags": "nhật ký bố bỉm, bố minh, bà mai, chị kem, bé đậu, chơi ú òa, bố bị bơ đẹp, ba thế hệ, hài gia đình, youtube shorts việt nam",
            "yt_pinned": "Đoạn Bố Minh hất chăn ra cười ngơ ngác nhìn ba bà cháu cưng xỉu luôn các bác ạ 😂🧣👇",
        },
        "shots": [
            {
                "shot_id": "ep22_sc01_sh01",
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
                        "position_hint": "left kneeling playfully on the left EVA playmat holding a soft beige knitted throw blanket up across his face and head getting ready for a big peekaboo",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ú òa, bố Minh biến mất rồi!",
                        "delivery_note": "playful theatrical enthusiastic cheerful Hanoi young father voice",
                        "action_beat": "playfully pulls the soft beige knitted throw blanket smoothly up over his face and shoulders ducking low to play peekaboo",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "left-center sitting upright on the EVA playmat glancing briefly left at dad's blanket then turning happily toward grandma's colorful stacking rings",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "blinks once calmly at dad's blanket on left, then immediately turns cheerfully right toward grandma's pastel stacking rings",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "right-center kneeling cheerfully on the EVA playmat holding up a pastel mint plastic stacking ring showing baby",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "smiles warmly handing a colorful pastel stacking ring to baby paying zero attention to dad under the blanket",
                    },
                    {
                        "id": "char_ba_mai",
                        "position_hint": "far-right seated warmly on the EVA playmat beside the kids beaming affectionately holding colorful stacking rings",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "beams with warm crinkle-eye grandmother humor entertaining both grandkids with stacking rings",
                    },
                ],
                "still_composition_brief": "Bright afternoon daylight inside the exact locked living room REF_SET_LIVING_PLAYMAT (sheer balcony curtain back-left, beige L-sofa with white muslin cloth, EVA playmat center, walnut TV console right): on the left kneels handsome 27yo @BoMinh (cream waffle-knit crewneck) playfully lifting a soft beige knitted throw blanket up toward his forehead ready to hide for peekaboo; left-center sits chubby 9-month @BeDau (cream bear-ear romper) looking cheerfully right; right-center kneels 4yo @ChiKem (double Na-tra space buns, peach pinafore dress) offering a pastel stacking ring; far-right sits warm 56yo @BaMai (reading glasses, dusty-rose linen blouse) smiling amusedly playing with the kids.",
            },
            {
                "shot_id": "ep22_sc01_sh02",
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
                        "position_hint": "center tight medium-close shot seated on the EVA playmat cheerfully grasping two pastel stacking rings completely unbothered by the edge of dad's beige blanket visible on far left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): glances briefly left at the edge of dad's wiggling beige blanket with one calm unbothered blink; Beat 2 (1.2s-2.6s): immediately turns his cheerful round face right focusing 100% on clacking two pastel stacking rings together; Beat 3 (2.6s-4.0s): beams a delighted two-milk-teeth grin straight toward grandma off-right",
                    }
                ],
                "still_composition_brief": "Tight stepped-in medium-close handheld shot centered on chubby 9-month @BeDau seated on the EVA playmat (far-left @BoMinh and right-side @ChiKem/@BaMai cleanly cropped off-frame!): rosy mochi cheeks, bright cheerful eyes happily holding two colorful pastel stacking rings facing slightly right, soft edge of a beige knitted blanket visible on far left edge, walnut TV console softly visible behind right.",
            },
            {
                "shot_id": "ep22_sc01_sh03",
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
                        "id": "char_be_dau",
                        "position_hint": "left tight waist-up beaming brightly clapping two pastel stacking rings together facing grandma and sister",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "bounces joyfully holding pastel stacking rings laughing happily with grandma and big sister",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "center tight waist-up giggling happily stacking a ring onto the plastic cone with baby",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "giggles brightly sliding a pastel ring onto the stacking tower with her baby brother",
                    },
                    {
                        "id": "char_ba_mai",
                        "position_hint": "right tight waist-up laughing warmly with amused crinkle-eyes waving playfully toward the kids",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Kệ bố trùm chăn đi các cháu!",
                        "delivery_note": "warm playful chuckling amused Hanoi grandmother voice",
                        "action_beat": "laughs fondly behind her thin glasses patting the playmat cheerfully inviting both grandkids to keep playing rings together",
                    },
                ],
                "still_composition_brief": "Tight stepped-in medium three-shot favoring the right-center EVA playmat (far-left where @BoMinh hides under blanket is cleanly cropped out off-frame left!): left chubby 9-month @BeDau beams holding pastel stacking rings; center 4yo @ChiKem giggles stacking rings with him; right warm 56yo @BaMai (reading glasses, dusty-rose linen blouse) laughs warmly entertaining both grandkids.",
            },
            {
                "shot_id": "ep22_sc01_sh04",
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
                        "id": "char_bo_minh",
                        "position_hint": "left kneeling on the EVA mat pulling the soft beige knitted blanket off his head with arms spread wide in a grand peekaboo reveal, then blinking in hilarious amused confusion",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "pulls the beige throw blanket dramatically off his head spreading both arms wide for a grand surprise, freezes blinking twice seeing nobody looking, then chuckles sheepishly with closed lips",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "left-center happily facing right laughing with grandma and sister totally oblivious to dad's grand reveal",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "claps happily facing right admiring the colorful stacking ring tower with grandma and sister completely ignoring dad",
                    },
                    {
                        "id": "char_chi_kem",
                        "position_hint": "right-center smiling brightly stacking the final pastel ring onto the tower facing baby and grandma",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "cheers softly clapping hands with baby and grandma totally absorbed in their stacking game",
                    },
                    {
                        "id": "char_ba_mai",
                        "position_hint": "far-right applauding baby's stacking tower with a beaming joyful grandmother smile facing left toward the kids",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "claps warmly cheering both grandkids with a radiant amused grandmother smile",
                    },
                ],
                "still_composition_brief": "Medium four-person family payoff shot on the EVA playmat inside REF_SET_LIVING_PLAYMAT: on the left kneels handsome 27yo @BoMinh pulling the beige knit blanket down onto his shoulders with both arms spread wide and a comical stunned dimpled smile; on the center-right chubby 9-month @BeDau, 4yo @ChiKem, and 56yo @BaMai are huddled happily facing each other clapping over pastel stacking rings completely oblivious to dad's peekaboo.",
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


def write_master_22day_schedule() -> None:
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
        ("Ngày 13", "19:45 tối (FB Reels + YT Shorts)", "Tập 13", "Bố Buồn Ngủ Ôm Nhầm Gối Ru Ngủ Còn Con Ngồi Nhìn", "Phòng Ngủ Đêm", "post_package_ep13/EP13_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 14", "19:45 tối (FB Reels + YT Shorts)", "Tập 14", "Lần Đầu Soi Gương Bé Đậu Chia Bánh Cho Bạn Mới", "Phòng Khách Ngày", "post_package_ep14/EP14_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 15", "19:45 tối (FB Reels + YT Shorts)", "Tập 15", "Camera Bếp Bắt Quả Tang Bố Ăn Vụng Bánh Ăn Dặm", "Bếp & Ghế Ăn Dặm", "post_package_ep15/EP15_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 16", "19:45 tối (FB Reels + YT Shorts)", "Tập 16", "Mặt Bố Đầy Hình Dán Sao Và Màn Đổ Tội Cho Cún Mochi", "Phòng Khách Ngày", "post_package_ep16/EP16_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 17", "19:45 tối (FB Reels + YT Shorts)", "Tập 17", "Bà Nội Lén Dúi Bánh Bông Lan Tối Bị Cháu Chỉ Điểm", "Phòng Khách Đêm", "post_package_ep17/EP17_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 18", "19:45 tối (FB Reels + YT Shorts)", "Tập 18", "Bố Cài Khuy Áo Lệch Bị Bà Cụ Non 4 Tuổi Chỉnh Đốn", "Phòng Ngủ Ban Ngày", "post_package_ep18/EP18_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 19", "19:45 tối (FB Reels + YT Shorts)", "Tập 19", "Thử Thách Chọn Bố Hay Mẹ Và Cú Quay Xe Chọn Chìa Khóa", "Phòng Khách Ngày", "post_package_ep19/EP19_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 20", "19:45 tối (FB Reels + YT Shorts)", "Tập 20", "Phản Ứng Trái Ngược Khi Nếm Cháo Bố Nấu Vs Mẹ Nấu", "Bếp & Ghế Ăn Dặm", "post_package_ep20/EP20_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 21", "19:45 tối (FB Reels + YT Shorts)", "Tập 21", "Bố Gấp Quần Áo 20 Phút Và Tốc Độ Tháo Dỡ 3 Giây", "Phòng Ngủ Ban Ngày", "post_package_ep21/EP21_CO_PHU_DE_9x16_1080p.mp4"),
        ("Ngày 22", "19:45 tối (FB Reels + YT Shorts)", "Tập 22", "Bố Trùm Chăn Chơi Ú Òa Đầy Tâm Huyết Bị Cả Nhà Bơ Đẹp", "Phòng Khách Ngày", "post_package_ep22/EP22_CO_PHU_DE_9x16_1080p.mp4"),
    ]

    md_lines = [
        "# Lịch Đăng Liên Tục 22 Ngày (22 Tập Video + 3 Bài Ảnh) — **Nhật Ký Bố Bỉm**",
        "",
        "*Toàn bộ 22 tập đều đã vượt qua cổng chống trùng lặp `nkbb-05` (22 tình huống, 22 đạo cụ khác nhau, không trùng bối cảnh liên tiếp, xoay vòng đủ 6 nhân vật: Bố Minh, Mẹ Linh, Bé Đậu, Chị Kem, Bà Mai, cún Mochi). Khuyên hẹn lịch cố định lúc **`19:45`** mỗi tối trên cả **Meta Business Suite** & **YouTube Studio**.*",
        "",
        "| Ngày | Khung giờ | Nội dung | Tiêu đề tập | Bối cảnh | File Video (bản có phụ đề) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    txt_lines = [
        "================================================================================",
        "LỊCH ĐĂNG LIÊN TỤC 22 NGÀY (22 TẬP VIDEO + 3 BÀI ẢNH) — NHẬT KÝ BỐ BỈM",
        "Khung giờ cố định khuyên dùng: 19:45 mỗi tối trên cả Facebook Reels & YouTube Shorts",
        "================================================================================",
    ]
    for day, time_s, tag, title, room, vpath in rows:
        md_lines.append(f"| **{day}** | {time_s} | **{tag}** | {title} | {room} | `{vpath}` |")
        txt_lines.append(f"{day} | {time_s} | {tag}: {title} [{room}] -> {vpath}")

    (SERIES_DIR / "LICH_DANG_22_TAP_VA_3_BAI_ANH.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    (SERIES_DIR / "LICH_DANG_22_TAP_VA_3_BAI_ANH.txt").write_text("\n".join(txt_lines) + "\n", encoding="utf-8")


def main() -> None:
    ledger_path = SERIES_DIR / ".harness" / "character_intro_ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    existing = list(ledger.get("canonical_episode_order") or [])
    for spec in EPISODES_SPECS:
        if spec["episode_id"] not in existing:
            existing.append(spec["episode_id"])
    ledger["canonical_episode_order"] = existing
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"✔ Updated character_intro_ledger.json with {len(existing)} canonical episodes.")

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

        r = subprocess.run(
            [sys.executable, str(WORKSPACE_ROOT / "scripts" / "compile_candid_reels_series.py"), "--series", SERIES_SLUG, "--episode", ep_id],
            cwd=str(WORKSPACE_ROOT),
        )
        if r.returncode != 0:
            print(f"✘ FAILED compiling {ep_id} (code={r.returncode})")
            sys.exit(r.returncode)

    write_master_22day_schedule()
    print("✔ Bootstrapped, compiled & audited ALL 10 new episodes (ep13..ep22) + 22-day schedule!")


if __name__ == "__main__":
    main()
