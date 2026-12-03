"""
Theatrical Cinema Compiler V3.5 for 'Đại Chiến Chung Cư: Khi Chó Quê Lên Phố' (`compile_dccc_series.py`).
Applies `01c-cinematic-scene-expander` (distilled from jtydhr88/screenwriting-skills + smixs/visual-skills):
  - Splits Episode 1 into TWO Deep Theatrical Parts (~4.2 mins each) AND compiles a combined ~8.5-minute
    YouTube Mid-Roll Cinema Feature (`ep01_full_movie_theatrical`):
      * `ep01a_khach_que_bam_chuong_802` (28 shots): Morning ritual + Elevator & Hallway 802 Doorway Arrival
        ('bà và chó vàng bước vào từ cổng/cửa khi mở') + Mirror-floor discovery + Khen đểu sparring +
        300K Kibble vs Braised Perch + Daytime scheming interrupted by the Giant Cockroach Cliffhanger!
      * `ep01b_muu_hen_no_quy_den_15cu` (28 shots): 2.5s Cold Overlap + Garlic Hair-Bun Explosion +
        Honeycomb-Slipper Heroics + Full 6-Shot Visual Interiority Sequel ('cảnh Mướp Cam nằm vắt chân suy nghĩ
        mưu kế đuổi Cậu Vàng về quê') + Midnight Vase Confrontation + 15-Million Stash Explosion Cliffhanger!
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_series_dir, load_or_init_pipeline_state

console = Console()

STYLE_CORE_V3 = (
    "Handcrafted 3D stylized soft-matte clay and designer vinyl toy miniature cinema, "
    "exaggerated geometric caricature silhouettes inspired by Big-Headed Son and Small-Headed Dad, "
    "silky-smooth soft-matte clay finish with tactile warmth, subtle closed-mouth micro-acting via eyelid occlusion and brow angles, "
    "zero realism, zero uncanny valley, NO text, NO Vietnamese words, NO labels on walls"
)

SET_TO_ANCHOR = {
    "SET_LIVING": "SET_LIVING",
    "SET_KITCHEN": "SET_KITCHEN",
    "SET_FOYER": "SET_FOYER_ENTRANCE",
    "SET_HALLWAY": "SET_HALLWAY_802",
}

CHAR_DEFAULT_3D: Dict[str, Tuple[float, float, float]] = {
    "MUOP_CAM": (-0.85, 0.09, -0.55),
    "BA_TRON": (-0.65, 0.0, -1.15),
    "ME_VUONG": (-0.35, 0.0, -1.20),
    "CUC_BOT": (-0.25, 0.45, -1.85),
    "CAU_VANG": (0.15, 0.0, -0.75),
    "BO_COI": (0.65, 0.0, -1.25),
    "GA_NHON": (0.85, 0.0, -1.15),
    "XAM_DAI_CA": (1.45, 0.54, -1.05),
}


def build_ep01a_theatrical_beats() -> List[Dict[str, Any]]:
    """
    TẬP 1A: 'Khách Quê Bấm Chuông Nhà 802' (28 cú máy điện ảnh chậm rãi ~3.8 - 4.2 phút).
    Bao gồm trọn vẹn cảnh thang máy - hành lang - mở cửa gỗ căn hộ 802 đón Bà Tròn & Cậu Vàng bước vào.
    """
    return [
        # --- CẢNH 1: NGHI THỨC BUỔI SÁNG CỦA "THÁI TỬ MƯỚP" (6 SHOTS) ---
        {
            "scene_id": "sc01",
            "phase": "cold_open",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["MUOP_CAM", "XAM_DAI_CA"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Sunlit morning establishing wide shot across Apartment 802's continuous warm honey-oak wooden floor planks. "
                "Beside the 45cm beige sofa cushion and 42cm round wooden stool on the left, tiny 30cm pear-shaped @MuopCam kneads a plush white sheepskin cushion, "
                "while atop the 54cm warm-oak TV cabinet beside a 30cm pale-green crackle celadon vase, boxy @XamDaiCa watches the hallway calmly."
            ),
            "motion_detail": (
                "Unhurried 6-second morning atmosphere: warm sunlight motes drift across oak planks; @MuopCam stretches stubby front paws luxuriously "
                "with sealed mouth while @XamDaiCa gives one slow half-lidded blink."
            ),
            "sfx": "bgm_playful.wav",
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc01",
            "phase": "cold_open",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Anh Xám nhìn xem, sáng xơi súp cá hồi, trưa nằm đệm lông cừu ấm êm!",
            "line_en": "Look Brother Xam—salmon puree at dawn, plush sheepskin cushion by noon!",
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level 50mm close-up beside the 42cm wooden stool (pet strictly below 42cm stool top): "
                "@MuopCam lounges regally on the white sheepskin cushion smoothing his lime-green baby bib."
            ),
            "motion_detail": (
                "Glances upper-right for 0.85s before speaking leisurely, patting his spherical 1:3 pumpkin belly twice with a stubby paw."
            ),
            "props": [],
        },
        {
            "scene_id": "sc01",
            "phase": "cold_open",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "XAM_DAI_CA",
            "chars": ["XAM_DAI_CA"],
            "line_vi": "Cứ hưởng nốt đi em. Sáng nay Bố Còi cất kỹ bình gốm, Mẹ Vuông trải chiếu cói rồi.",
            "line_en": "Enjoy it while it lasts, kid. Dad tucked the vase back and Mom unrolled a straw mat.",
            "cut_offset": 0.30,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Elevated close-up on the warm-oak TV cabinet shelf right beside the 30cm pale-green celadon vase (Chekhov Touch 1): "
                "@XamDaiCa sits squarely with tiny round sunglasses pushed flat onto his boxy forehead."
            ),
            "motion_detail": (
                "Waits 0.85s in stone-like calm, shifts pupils downward toward the sofa, and gestures one subtle grey paw toward the celadon vase."
            ),
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc01",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Trải chiếu là dọn chỗ bày quà sinh nhật sớm cho thái tử Mướp chứ gì nữa!",
            "line_en": "Unrolling a mat obviously means staging early birthday gifts for Prince Muop!",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Exact same camera distance and furniture scale as Shot 02 beside the 42cm round wooden stool (the 42cm wooden stool tabletop stays STRICTLY LOWER than the 60cm beige sofa armrest behind it!): "
                "@MuopCam sits upright on the white sheepskin cushion right beside the wooden stool leg puffing out his lime-green baby bib smugly with both stubby paws resting proudly on his round belly, "
                "with his head and flat airplane-wing ears staying slightly below the 42cm wooden stool top."
            ),
            "motion_detail": (
                "Arches one eyebrow smugly for 0.8s, pointing both stubby thumbs at his lime-green bib with blissful arrogance while staying strictly below the 42cm stool top."
            ),
            "props": [],
        },
        {
            "scene_id": "sc01",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "XAM_DAI_CA",
            "chars": ["XAM_DAI_CA"],
            "line_vi": "Sinh nhật mày tháng mười một. Còn ngoài hành lang vừa có tiếng thang máy dừng kia kìa.",
            "line_en": "Your birthday is in November. And the elevator out in the corridor just chimed.",
            "cut_offset": 0.30,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Elevated close-up on the oak TV cabinet shelf: @XamDaiCa angles one boxy ear toward the entrance door."
            ),
            "motion_detail": (
                "Left ear twitches once at the distant elevator chime before speaking in dry baritone."
            ),
            "sfx": "doorbell.wav",
            "props": [],
        },

        # --- CẢNH 2: HÀNH LANG TẦNG 8 & KHOẢNH KHẮC MỞ CỬA BƯỚC QUA NGƯỠNG NHÀ 802 (6 SHOTS MỚI ĐIỆN ẢNH) ---
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_HALLWAY",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["BA_TRON", "CAU_VANG"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "subtle_pan_follow",
            "action_detail": (
                "Cinematic 8th-floor apartment corridor shot outside wooden door '802' on clean beige hallway tiles: "
                "brushed-steel elevator doors slide open in the background as plump gourd-shaped @BaTron in lavender buttoned shirt "
                "and brown cloth crossbody bag walks slowly forward side-by-side with tiny ankle-high @CauVang walking upright on TWO short hind legs "
                "(STRICTLY NO LEASH, NO ROPE, hands and neck completely free without any cord!)."
            ),
            "motion_detail": (
                "Silent 6-second arrival journey: @BaTron walks unhurriedly while @CauVang waddles upright on two short hind legs freely beside her sandals (NO leash), "
                "head swiveling left and right in wide-eyed country curiosity at the recessed ceiling lights."
            ),
            "props": ["prop_hop_nhung_2_cay_vang"],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_HALLWAY",
            "lighting": "DAY",
            "speaker": "BA_TRON",
            "chars": ["BA_TRON", "CAU_VANG"],
            "line_vi": "Tới cửa tám lẻ hai rồi Vàng ơi, đứng ngoan bà bấm chuông đừng sủa ầm nhé con.",
            "line_en": "Here's unit 802, Vang—stand nicely while Grandma rings the bell, no loud barking now.",
            "cut_offset": 0.20,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Medium-full corridor shot right outside wooden apartment door '802': @BaTron reaches gently toward the white wall doorbell button "
                "while tiny ankle-high @CauVang STANDS UPRIGHT ON TWO SHORT HIND LEGS beside her sandals with both front paws clasped politely in front of his belly "
                "(STRICTLY bipedal on 2 hind legs, NEVER sitting on 4 legs, and STRICTLY NO leash or rope!)."
            ),
            "motion_detail": (
                "@BaTron smiles gently downward patting her brown crossbody bag before pressing the doorbell; "
                "@CauVang stands upright on two hind legs with sealed mouth and one polite tail wag."
            ),
            "sfx": "doorbell.wav",
            "props": ["prop_hop_nhung_2_cay_vang"],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_FOYER",
            "lighting": "DAY",
            "beat_type": "threshold_shadow_omen",
            "speaker": None,
            "chars": ["MUOP_CAM"],
            "duration_sec": 4,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "THRESHOLD_ENTRANCE Shot 1 (Dedicated Apartment Entrance Foyer Vestibule — ZERO sofa, ZERO living-room TV cabinet, ZERO balcony): "
                "left foyer wall features the 85cm cream louvered-slat shoe rack with indoor slippers underneath and wall coat pegs above; right foyer wall is clean cream plaster with a low 38cm round shoe-changing stool. "
                "Seen from behind right beside the 38cm shoe stool on the right, tiny @MuopCam has an ULTRA-SMALL TANGERINE-SIZED HEAD 3x NARROWER than his wide spherical orange-striped pumpkin back/hips (strictly NO big cat head from behind, ears strictly below 38cm stool top!) looking toward the cracking solid warm-oak front door; "
                "through the narrow gap ONLY the plain smooth warm-cream opposite corridor wall is visible (NO elevator doors) as a warm golden hallway light wedge and the shadows of Grandma and a tiny bipedal puppy (NO leash) stretch across the honey-oak floor planks toward @MuopCam!"
            ),
            "motion_detail": (
                "Silent 4-second shadow omen beat: the solid wooden front door cracks open with a slow creak, casting the newcomer shadows across @MuopCam's wide pumpkin back as his airplane-wing ears flatten on his tiny round head."
            ),
            "sfx": "doorknob_click.wav",
            "props": [],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_FOYER",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["ME_VUONG", "BA_TRON", "CAU_VANG"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "imperceptibly_slow_dolly_in",
            "action_detail": (
                "Warm indoor apartment entrance foyer wide shot (85cm cream louvered-slat shoe rack with slippers and wall coat hooks on the LEFT, clean cream foyer wall with low 38cm shoe stool on the RIGHT — STRICTLY NO sofa, NO TV cabinet, NO balcony!). "
                "The solid warm-oak front door in the center cream wall swings open inward, revealing ONLY the narrow beige-tiled corridor floor and the plain smooth warm-cream opposite hallway wall with white baseboard behind them (STRICTLY NO elevator doors facing the doorway, NO windows, NO sky!). "
                "@MeVuong in pastel-pink apron holds the wooden door open on honey-oak planks welcoming @BaTron and tiny ankle-high @CauVang STANDING UPRIGHT ON TWO SHORT HIND LEGS (strictly bipedal on 2 legs exposing belly button under red vest, NEVER on 4 legs, NO leash!) on the beige foyer doormat."
            ),
            "motion_detail": (
                "6-second cinematic door-opening beat: @MeVuong clasps both hands welcoming @BaTron warmly while bipedal @CauVang stands on two hind legs peering onto the gleaming honey-oak planks with sealed mouth."
            ),
            "sfx": "doorknob_click.wav",
            "props": [],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_FOYER",
            "lighting": "DAY",
            "speaker": "ME_VUONG",
            "chars": ["ME_VUONG", "BA_TRON"],
            "line_vi": "Mẹ mới lên ạ! Đường xa thế mà mẹ còn xách cả làn cá kho nặng thế này!",
            "line_en": "Mom, you're here! Such a long trip and you still carried this heavy jar of braised fish!",
            "cut_offset": 0.25,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Eye-level medium indoor entrance foyer greeting (closed solid warm-oak front door in the center cream wall behind them, 85cm cream louvered-slat shoe rack with slippers and coat pegs on the left, clean cream wall on the right — STRICTLY NO sofa, NO balcony): "
                "@MeVuong reaches out respectfully on honey-oak planks to support @BaTron's arm as Grandma steps inside."
            ),
            "motion_detail": (
                "@MeVuong bows slightly helping hold @BaTron's heavy bag while @BaTron beams with an affectionate closed-lip grandmotherly smile."
            ),
            "props": [],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_FOYER",
            "lighting": "DAY",
            "speaker": "BA_TRON",
            "chars": ["BA_TRON", "CAU_VANG"],
            "line_vi": "Úi giời cái hòm sắt thang máy rút ruột mẹ lên mây! Vàng ơi bước vào đi con!",
            "line_en": "Goodness, that iron elevator box pulled my stomach to the clouds! Step on in, Vang!",
            "cut_offset": 0.30,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Medium-full indoor entrance foyer shot (85cm cream louvered-slat shoe rack with indoor slippers and wall coat pegs on the LEFT, clean cream wall with low 38cm shoe stool on the RIGHT — STRICTLY NO sofa!). "
                "Through the open solid warm-oak front door behind them, ONLY the beige-tiled hallway floor and plain smooth warm-cream opposite corridor wall with white baseboard are visible (STRICTLY NO elevator doors facing the doorway, NO balcony!). "
                "@BaTron stands inside on honey-oak planks patting her chest smiling gently and waves downward toward the foyer doormat where tiny ankle-high @CauVang hesitates."
            ),
            "motion_detail": (
                "Pats chest in good-natured relief then beckons lovingly downward toward @CauVang at the doorway doormat."
            ),
            "props": ["prop_hop_nhung_2_cay_vang"],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["CAU_VANG"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Macro floor-level threshold shot right where corridor tile meets satin-polished honey-oak wooden planks: "
                "@CauVang cautiously lifts one golden front paw, taps the shiny oak plank twice to test if it is water, "
                "and slips 2cm forward as he sees his clear snaggletooth reflection."
            ),
            "motion_detail": (
                "Silent 6-second Pixar-style tactile discovery: one golden paw gingerly touches the glossy oak plank, slides a tiny fraction, "
                "and @CauVang dips his boxy snout down close to inspect his upside-down reflection with wide amazed eyes."
            ),
            "props": [],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Ối giời... Nhà trên tỉnh lát gương dưới đất sao cháu soi rõ cả răng khểnh thế này!",
            "line_en": "Whoa... Do city folks pave their floors with mirrors? I can see my snaggletooth!",
            "cut_offset": 0.20,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up on glossy honey-oak planks beside the 42cm round wooden stool: @CauVang STANDS UPRIGHT ON TWO SHORT HIND LEGS leaning his torso slightly forward to look down at his reflection on the polished oak floor while touching his white snaggletooth with one front paw (strictly bipedal on 2 hind legs, NEVER on 4 legs!)."
            ),
            "motion_detail": (
                "Standing on two short hind legs, touches his single white lower snaggletooth curiously while staring at the floor reflection before looking up in pure wonder."
            ),
            "props": [],
        },

        # --- CẢNH 3: MÀN ĐẤU KHẨU "KHEN ĐỂU THẬT THÀ" GIỮA MƯỚP CAM & CẬU VÀNG (7 SHOTS) ---
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Đứng im ngay mép thảm kia củ lạc! Chưa rửa chân cấm bước lên gỗ sồi của tao!",
            "line_en": "Freeze right on that mat, peanut! No unwashed paws on my royal honey-oak floor!",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beside the 42cm round wooden stool: @MuopCam waddles out puffing his chest like a strict border guard."
            ),
            "motion_detail": (
                "Narrows eyes inspecting @CauVang from head to toe for 0.85s before pointing one stubby orange paw down at the mat edge."
            ),
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Dạ chân em Bà Nội lau khăn ấm từ dưới sảnh rồi! Em chào bác bí ngô đeo yếm ạ!",
            "line_en": "Grandma wiped my paws with a warm towel downstairs! Hello there, bib-wearing Mr. Pumpkin!",
            "cut_offset": 0.30,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beside wooden table legs: @CauVang lifts one clean paw politely to show it off and bows his boxy snout."
            ),
            "motion_detail": (
                "Holds up one clean front paw innocently for 0.8s then bows politely with warm sincere eyes and a friendly tail wag."
            ),
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Ăn nói cho cẩn thận! Đây là phom mèo quý tộc châu Âu, săn mồi số một tầng tám đấy!",
            "line_en": "Watch your tongue! This is a royal European feline build—number one hunter on floor eight!",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beside beige sofa cushion: @MuopCam sucks in his giant 1:3 spherical orange striped belly indignantly."
            ),
            "motion_detail": (
                "Tries desperately to suck in his round pumpkin belly for 0.85s while flexing tiny stubby claws."
            ),
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Dạ phúc hậu thật mà! Ở quê em quả bí tròn cỡ bác là Bà Nội để dành cúng rằm!",
            "line_en": "Truly majestic, sir! Back home, pumpkins as round as you are saved for the full-moon altar!",
            "cut_offset": 0.30,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beside table legs: @CauVang traces a big round pumpkin shape in the air with both paws in earnest admiration."
            ),
            "motion_detail": (
                "Beams with 100% innocent village sincerity, drawing a round circle with both front paws."
            ),
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Mày... mày khen hay mày khịa đểu tao đấy hả cái thằng hộp giày mặc áo len kia?!",
            "line_en": "Are... are you complimenting me or roasting me, you sweater-wearing shoebox?!",
            "cut_offset": 0.20,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beside the 42cm wooden stool: @MuopCam stammers half-speechless, whiskers twitching asymmetrically."
            ),
            "motion_detail": (
                "Opens and closes stubby paw twice speechless for 0.9s before pointing accusingly with flustered brow."
            ),
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "XAM_DAI_CA",
            "chars": ["XAM_DAI_CA"],
            "line_vi": "Một không cho đội lũy tre làng. Đòn khen thật thà lúc nào cũng đau gấp đôi đòn chửi.",
            "line_en": "One-nil for team bamboo village. An honest compliment always hurts twice as much as an insult.",
            "cut_offset": 0.35,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Elevated close-up atop the warm-oak TV cabinet shelf: @XamDaiCa rests his square grey paw calmly on the cabinet edge."
            ),
            "motion_detail": (
                "Waits 0.9s with a dry 2mm micro-smirk before delivering his deadpan score update."
            ),
            "sfx": "rimshot.wav",
            "props": [],
        },

        # --- CẢNH 4: CUỘC ĐỌ SỨC ẨM THỰC BẾP MỞ & CLIFFHANGER TẬP 1A (9 SHOTS) ---
        {
            "scene_id": "sc04",
            "phase": "false_bottom_twist",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "ME_VUONG",
            "chars": ["ME_VUONG", "BA_TRON"],
            "line_vi": "Mẹ ơi nhà kín gió, Vàng ăn hạt hữu cơ ba trăm nghìn túi này mới sạch ạ.",
            "line_en": "Mom, apartments are sealed tight—Vang needs this 300k odor-free organic kibble to stay clean.",
            "cut_offset": -0.25,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Medium-wide bright kitchen shot behind the 75cm oak dining table: @MeVuong holds up a sleek pastel-green organic kibble bag beside @BaTron."
            ),
            "motion_detail": (
                "@MeVuong taps the pastel-green bag politely after 0.8s while @BaTron listens with sealed lips."
            ),
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "false_bottom_twist",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "BA_TRON",
            "chars": ["BA_TRON", "ME_VUONG"],
            "line_vi": "Gớm mấy viên sỏi sấy khô ấy nhạt thếch! Tôi kho sẵn hộp cá rô đồng tương bần đây rồi.",
            "line_en": "Oh, those dried pebbles are tasteless! I braised a jar of country perch in soy paste right here.",
            "cut_offset": 0.30,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Medium-wide kitchen table shot: @BaTron sets a warm glass container of golden braised fish onto the oak tabletop."
            ),
            "motion_detail": (
                "Waves gently dismissing the kibble bag after 0.85s and pats her braised fish container affectionately."
            ),
            "sfx": "container_set.wav",
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "false_bottom_twist",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Nếm thử một viên sỏi ba trăm cành đi chú em, kẻo về quê không biết mùi thượng lưu!",
            "line_en": "Taste one 300k pebble, little bro, or you'll go home never knowing high society!",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beneath the 75cm oak dining table legs: @MuopCam slides a stainless-steel kibble bowl forward."
            ),
            "motion_detail": (
                "Nudges the stainless bowl across the oak planks with one stubby paw and an arrogant side-eye."
            ),
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "false_bottom_twist",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Giòn hệt ngói vỡ sân đình! Đồ quý em nhường bác xơi cả bát cho chắc răng!",
            "line_en": "Crunches just like broken temple tiles! Keep the whole bowl for strong teeth, sir!",
            "cut_offset": 0.30,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beneath oak dining table legs: @CauVang grimaces after crunching one hard pellet and slides the bowl back, "
                "beside a bright-yellow plastic duck toy ring resting by the table leg (Chekhov Touch 1)."
            ),
            "motion_detail": (
                "Wrinkles his boxy snout after a loud crunch, generously sliding the bowl back with both paws."
            ),
            "sfx": "stone_crunch.wav",
            "props": ["prop_vong_nhua_vit_vang"],
        },
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["MUOP_CAM"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "imperceptibly_slow_dolly_in",
            "action_detail": (
                "Visual Scheming Beat 1 beside the 42cm wooden stool: @MuopCam lies sulking on his side on the sheepskin cushion, "
                "drumming stubby claws on his round pumpkin belly as his eyes narrow plotting how to outshine @CauVang."
            ),
            "motion_detail": (
                "Silent 6-second interiority hold: @MuopCam rolls onto his belly, taps three claws rhythmically on the wood planks thinking hard, "
                "then perks his ears sharply as a dark shadow skitters near the kitchen baseboard."
            ),
            "sfx": "bgm_sneaky.wav",
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Cơ hội dằn mặt thằng chó quê đây rồi! Để tao vồ con gián kia lập đại công!",
            "line_en": "Here's my chance to humble that country pup! Watch me catch that bug and steal the glory!",
            "cut_offset": 0.20,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beside oak dining table legs: @MuopCam grins mischievously eyeing a large dark cockroach near the kitchen cabinet."
            ),
            "motion_detail": (
                "Rubs two stubby paws together eagerly with gleaming eyes before dropping into a showy hunter crouch."
            ),
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Khoan bác bí ơi! Gián đất đang rung râu lấy đà, nó sắp xòe cánh bay thẳng mặt đấy!",
            "line_en": "Hold on Mr. Pumpkin! Its antennae are vibrating—it's about to spread wings and fly at your face!",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beneath table legs: @CauVang leans forward urgently waving both front paws to stop @MuopCam."
            ),
            "motion_detail": (
                "Eyes widen sharply for 0.8s before waving both paws urgently in honest alarm."
            ),
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["MUOP_CAM"],
            "duration_sec": 4,
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "imperceptibly_slow_dolly_in",
            "action_detail": (
                "Razor-sharp cliffhanger close-up at kitchen floor level: the giant dark cockroach suddenly spreads shimmering wings lifting airborne "
                "straight toward @MuopCam's wide-open stunned bead eyes right beside @MeVuong's pink slipper!"
            ),
            "motion_detail": (
                "4-second high-tension cliffhanger: dark winged bug lifts into the air buzzing straight toward @MuopCam's frozen face -> "
                "HARD CUT TO BLACK 0.5s before impact!"
            ),
            "sfx": "cliffhanger_slam.wav",
            "props": [],
        },
    ]


def build_ep01b_theatrical_beats() -> List[Dict[str, Any]]:
    """
    TẬP 1B: 'Mưu Hèn Kế Bẩn & Hũ Quỹ Đen 15 Củ' (26 cú máy điện ảnh ~3.8 - 4.2 phút).
    Bao gồm trọn vẹn chuỗi 6 cú máy 'Mướp Cam nằm vắt chân lên trán suy nghĩ mưu kế đuổi Cậu Vàng về quê' không cần thoại lộ liễu!
    """
    return [
        # --- CẢNH 1: GIÁN BAY TỰ HỦY BÚI TÓC CỦ TỎI & CẬU VÀNG LẬP CÔNG (7 SHOTS) ---
        {
            "scene_id": "sc01",
            "phase": "cold_open",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Á MÁ ƠI GIÁN CHUNG CƯ BIẾT BAY THẬT! CỨU THÁI TỬ VỚI CON SEN ƠI!",
            "line_en": "MOMMY APARTMENT BUGS ACTUALLY FLY! SAVE THE PRINCE!",
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Cold-overlap opening close-up on honey-oak kitchen planks: terrified @MuopCam flails stubby paws ducking backward "
                "as the dark winged cockroach buzzes straight toward his nose."
            ),
            "motion_detail": (
                "Jolts backward with pinpoint pupils flailing both stubby orange arms in sheer panic before springing upward out of frame."
            ),
            "sfx": "cartoon_boing.wav",
            "props": [],
        },
        {
            "scene_id": "sc01",
            "phase": "cold_open",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "ME_VUONG",
            "chars": ["ME_VUONG"],
            "line_vi": "Trời ơi Mướp Cam! Sợ gián nhảy lên cào tung quả đầu củ tỏi của tao hả?!",
            "line_en": "Good heavens Muop Cam! Scared of a bug so you shred my garlic hair bun into a bird's nest?!",
            "cut_offset": 0.20,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Medium-wide bright kitchen shot: @MeVuong stands stunned as her giant spherical matte-black garlic hair bun is clawed into "
                "a hilarious exploded bird-nest puff with crooked 45-degree pink comb and two orange fur tufts."
            ),
            "motion_detail": (
                "Touches her exploded bird-nest hair bun in exasperated disbelief while the crooked pink comb wobbles."
            ),
            "props": [],
        },
        {
            "scene_id": "sc01",
            "phase": "escalation",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["BA_TRON", "CAU_VANG", "XAM_DAI_CA"],
            "duration_sec": 4,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Staggered 3-layer 'Đại Tam Nguyên' closed-mouth ensemble reaction in bright kitchen: "
                "@BaTron behind the oak table, @CauVang beside the table leg, and @XamDaiCa on the divider shelf stare speechless at @MeVuong's hair."
            ),
            "motion_detail": (
                "Silent 4-second ensemble hold: staggered eye-blinks at 0.4s, 1.1s, and 1.9s with strictly sealed mouths."
            ),
            "sfx": "rimshot.wav",
            "props": [],
        },
        {
            "scene_id": "sc01",
            "phase": "escalation",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": None,
            "chars": ["CAU_VANG"],
            "duration_sec": 4,
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Crisp floor-level action shot at the kitchen cabinet baseboard corner: @CauVang calmly pins the winged cockroach flat "
                "beneath a pastel-pink rubber honeycomb slipper."
            ),
            "motion_detail": (
                "Decisive downward front-paw press on the pink honeycomb slipper, right ear perking up cleanly with sealed mouth."
            ),
            "sfx": "slipper_slap.wav",
            "props": ["prop_dep_to_ong_hong"],
        },
        {
            "scene_id": "sc01",
            "phase": "escalation",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Báo cáo hai bà chủ, cháu mượn tạm dép tổ ong chốt gọn quân địch ở góc tủ rồi ạ!",
            "line_en": "Reporting to both mistresses—borrowed a honeycomb slipper and neutralized the target cleanly!",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low floor-level close-up beneath wooden dining table legs: @CauVang stands neatly beside the pink honeycomb slipper raising one front paw in a crisp salute."
            ),
            "motion_detail": (
                "Raises right front paw to his thick black eyebrow in a proud village salute with cheerful tail wag."
            ),
            "props": ["prop_dep_to_ong_hong"],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_KITCHEN",
            "lighting": "DAY",
            "speaker": "ME_VUONG",
            "chars": ["ME_VUONG", "BA_TRON"],
            "line_vi": "Duyệt luôn mẹ ơi! Tối nay Vàng nằm đệm lông cừu, còn Mướp ra thảm gai nhịn súp thưởng!",
            "line_en": "Approved, Mom! Tonight Vang gets the sheepskin cushion, and Muop sleeps on the prickly mat with zero treats!",
            "cut_offset": 0.30,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Medium-wide kitchen shot: @MeVuong straightens her ruffled garlic bun decisively while @BaTron holds up a thick slice of pork roll smiling warmly."
            ),
            "motion_detail": (
                "@MeVuong points briskly toward the living room sofa while @BaTron nods approvingly with sealed lips."
            ),
            "props": [],
        },
        {
            "scene_id": "sc02",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "XAM_DAI_CA",
            "chars": ["XAM_DAI_CA"],
            "line_vi": "Chúc mừng cao thủ săn mồi châu Âu. Pha dọn ổ chim trên đầu bà chủ mười điểm tròn trĩnh.",
            "line_en": "Congrats to our European apex predator. Ten out of ten for sculpting a bird's nest on Mom's head.",
            "cut_offset": 0.35,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Elevated close-up on the warm-oak TV cabinet shelf right beside the intact 30cm pale-green celadon ceramic vase (Chekhov Touch 2): "
                "@XamDaiCa claps two square grey paws slowly."
            ),
            "motion_detail": (
                "Gives two slow deadpan sarcastic claps right beside the celadon vase before speaking in calm baritone."
            ),
            "props": ["prop_binh_gom_quy_den_15cu"],
        },

        # --- CẢNH 3: NGHI THỨC TẮT ĐÈN, DRAMATIC IRONY CỦA BỐ CÒI & MƯỚP CAM NẰM SUY NGHĨ MƯU KẾ (10 SHOTS ĐIỆN ẢNH) ---
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "DAY",
            "speaker": "BO_COI",
            "chars": ["BO_COI"],
            "line_vi": "May quá bình vẫn nguyên... Góp thêm năm củ nữa là đủ ghế mát-xa rồi!",
            "line_en": "Thank goodness the vase is safe... Five million more and Mom & Wife get their massage chair!",
            "cut_offset": 0.25,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Hitchcockian Dramatic Irony beat in warm evening living room: tall lanky matchstick-thin @BoCoi in sky-blue duck T-shirt "
                "stops beside the wooden TV cabinet, glancing over his shoulder before affectionately patting the 30cm pale-green celadon ceramic vase."
            ),
            "motion_detail": (
                "@BoCoi checks left and right behind his oversized round glasses for 0.85s, pats the celadon vase fondly with a warm secret husband smile, "
                "then reaches toward the wall light switch."
            ),
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": None,
            "chars": ["BO_COI", "CAU_VANG", "MUOP_CAM"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Atmospheric lights-out transition in Apartment 802 (#0F1E36 indoor night lock): ceiling lamps click OFF leaving cool moonlit blue across the honey-oak planks "
                "as @BoCoi tiptoes away toward the bedroom, @CauVang curls onto the white sheepskin cushion, and @MuopCam sits banished by the door."
            ),
            "motion_detail": (
                "Silent 6-second nighttime transition: @BoCoi quietly exits frame while @CauVang circles twice on the fluffy white cushion settling in."
            ),
            "sfx": "doorknob_click.wav",
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc03",
            "phase": "escalation",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Đệm trên phố êm hệt đống rơm nếp mới phơi nắng ở sân quê mình...",
            "line_en": "City cushions feel just as cozy as sun-dried sticky-rice straw back in my village yard...",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Warmly moonlit floor-level close-up (#0F1E36 night) beside the 42cm wooden stool: @CauVang snuggles his boxy snout into the fluffy white sheepskin cushion."
            ),
            "motion_detail": (
                "Yawns gently then murmurs sleepily in contented village warmth before closing his eyes peacefully."
            ),
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "false_bottom_twist",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": None,
            "chars": ["MUOP_CAM", "CAU_VANG"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Failed Attempt #1 physical comedy beat in midnight-blue (#0F1E36): @MuopCam tiptoes over and grips the edge of the white sheepskin cushion "
                "pulling with all his stubby-legged might, but sleeping @CauVang rolls over heavily pinning the cushion down flat!"
            ),
            "motion_detail": (
                "Silent 6-second slapstick beat: @MuopCam tugs the cushion corner twice straining his round pumpkin body, slips backward onto his rump "
                "with a soft thud as @CauVang rolls over snoring, and retreats furiously to the prickly doormat."
            ),
            "sfx": "cartoon_boing.wav",
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "false_bottom_twist",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": None,
            "chars": ["MUOP_CAM", "CAU_VANG"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Midnight-blue (#0F1E36, ceiling lights OFF, indoor night lock) wide contrast shot across Apartment 802: "
                "in the warm plush background beside the 42cm stool, @CauVang sleeps blissfully curled on the white sheepskin cushion; "
                "in the cold foreground doorway corner, @MuopCam lies flat on his back on a rough brown coir doormat staring at the ceiling."
            ),
            "motion_detail": (
                "Silent 6-second visual contrast Sequel Beat 1: @CauVang snores peacefully while @MuopCam tosses restlessly side-to-side on the prickly doormat, "
                "scratching his itchy back with a grumpy scowl."
            ),
            "sfx": "bgm_sneaky.wav",
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc03",
            "phase": "false_bottom_twist",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Đệm êm mất, súp cá hồi cũng bay... Không nghĩ kế tiễn nó về quê thì đời thái tử tàn!",
            "line_en": "Lost my plush cushion, lost my salmon treats... If I don't plot his ticket home, my royal life is over!",
            "cut_offset": 0.20,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low profile close-up on the dark entrance doormat (#0F1E36 night): @MuopCam lies on his round striped back with stubby paws tucked behind his tiny head, "
                "staring up in brooding midnight contemplation."
            ),
            "motion_detail": (
                "Lies on his back drumming one short rear leg thoughtfully for 0.9s before muttering in a hushed scheming whisper."
            ),
            "sfx": "stomach_growl.wav",
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "false_bottom_twist",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": None,
            "chars": ["MUOP_CAM"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "smooth_rack_focus_fg_to_bg",
            "action_detail": (
                "Visual Scheming Beat 3 ('Scanning the Room for a Trap' — Show, Don't Tell) in midnight-blue (#0F1E36): "
                "@MuopCam rolls onto his pumpkin belly propping his chin on two stubby paws, glossy black eyes scanning left toward a slipper (shakes head no), "
                "then locking sharply onto moonlight glinting off the 30cm pale-green celadon vase perched right above sleeping @CauVang!"
            ),
            "motion_detail": (
                "Silent 6-second pure visual acting: @MuopCam glances left and shakes his tiny head dismissively, glances center and shakes head again, "
                "then freezes completely as his pupils lock onto the celadon ceramic vase on the wooden TV cabinet."
            ),
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc03",
            "phase": "false_bottom_twist",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": None,
            "chars": ["MUOP_CAM"],
            "duration_sec": 6,
            "cut_offset": 0.0,
            "lens_mm": 50,
            "cam_motion": "imperceptibly_slow_dolly_in",
            "action_detail": (
                "Visual Scheming Beat 4 ('The Evil Lightbulb') tight close-up in cool moonlight (#0F1E36): "
                "camera executes a slow push-in on @MuopCam's face as his flat airplane-wing ears slowly angle upward and a razor-thin scheming smirk creeps across his sealed lips."
            ),
            "motion_detail": (
                "Silent 6-second slow dolly-in: @MuopCam holds deadpan stillness for 1.5s, then his hooded eyelids narrow cunningly "
                "as he taps his stubby orange claws together one by one with sealed mouth."
            ),
            "props": [],
        },
        {
            "scene_id": "sc03",
            "phase": "false_bottom_twist",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Mẹ Vuông cưng nhất cái bình cổ trên kệ... Nó mà vỡ ngay cạnh mõm thằng Vàng thì xong phim!",
            "line_en": "Mom treasures that antique vase on the shelf... If it shatters right beside Vang's snout, he's history!",
            "cut_offset": 0.20,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Low midnight close-up on honey-oak planks: @MuopCam rises stealthily onto his stubby 2cm tiptoes, glancing toward the wooden TV cabinet."
            ),
            "motion_detail": (
                "Whispers his eureka realization in hushed glee after 0.8s before creeping silently across the dark oak planks."
            ),
            "props": [],
        },

        # --- CẢNH 4: ĐỐI ĐẦU THÌ THẦM TRÊN KỆ TV GIỮA ĐÊM KHUYA (5 SHOTS) ---
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "XAM_DAI_CA",
            "chars": ["XAM_DAI_CA"],
            "line_vi": "Đứng lại ngay Mướp. Hai giờ sáng mày thở phì phò leo lên kệ tivi định phá gì đấy?",
            "line_en": "Freeze right there, Muop. Climbing the TV shelf huffing and puffing at 2 AM—what are you sabotaging?",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Midnight-blue (#0F1E36) elevated close-up on the oak TV cabinet shelf: @XamDaiCa materializes calmly in the moonlit shadow blocking the shelf."
            ),
            "motion_detail": (
                "Opens half-lidded eyes calmly in the dark for 0.85s, blocking the path with steady baritone authority."
            ),
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Anh Xám làm ngơ năm phút đi! Mai nó về quê, em chia đôi gói súp cá hồi cho anh!",
            "line_en": "Look the other way for five minutes, Brother Xam! Once he's shipped home tomorrow, we split my salmon treats!",
            "cut_offset": 0.30,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Midnight-blue (#0F1E36) close-up atop wooden TV cabinet: @MuopCam leans in whispering a bribe beside the 30cm pale-green celadon vase."
            ),
            "motion_detail": (
                "Holds up two stubby toes offering a 50-50 bribe in a hushed conspiratorial tone."
            ),
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "XAM_DAI_CA",
            "chars": ["XAM_DAI_CA"],
            "line_vi": "Tao không ăn hối lộ. Mà cái bình rạn đấy không rỗng đâu, tuần nào Bố Còi cũng lén nhét...",
            "line_en": "I don't take bribes. And that crackle vase isn't empty—every week Dad secretly stuffs—",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Midnight-blue (#0F1E36) close-up on oak shelf: @XamDaiCa leans forward urgently raising one square grey paw to stop him."
            ),
            "motion_detail": (
                "Raises square grey paw urgently with widened eyes warning about what's inside the vase."
            ),
            "props": [],
        },
        {
            "scene_id": "sc04",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM"],
            "line_vi": "Nhét giấy lót đáy chứ gì! Tạm biệt củ lạc áo len nhé, mai lên xe khách về quê!",
            "line_en": "Just packing paper at the bottom! Bye-bye sweater peanut, catch the morning bus home!",
            "cut_offset": 0.20,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Midnight-blue (#0F1E36) close-up at the wooden TV cabinet edge: @MuopCam stubbornly shoves the 30cm pale-green celadon vase over the brink."
            ),
            "motion_detail": (
                "Waves dismissively then pushes both stubby orange paws firmly against the celadon vase tipping it off the cabinet edge."
            ),
            "sfx": "whoosh_tip.wav",
            "props": ["prop_binh_gom_quy_den_15cu"],
        },

        # --- CẢNH 5: BÌNH GỐM NỔ QUỸ ĐEN 15 CỦ & CÁNH CỬA PHÒNG NGỦ HÉ MỞ (5 SHOTS CAO TRÀO) ---
        {
            "scene_id": "sc05",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": None,
            "chars": ["CAU_VANG", "MUOP_CAM"],
            "duration_sec": 4,
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Catastrophic midnight-blue (#0F1E36) floor-level impact shot beside the wooden TV cabinet: "
                "shattered pale-green ceramic shards, thirty sky-blue cartoon paper slips printed ONLY with bold '500K' text, "
                "and one folded yellow heart note burst across the dark oak planks around startled @CauVang on the sheepskin cushion (Chekhov Touch 3 PAID_OFF)!"
            ),
            "motion_detail": (
                "4-second impact & flutter: ceramic shards scatter and thirty sky-blue '500K' slips rain softly onto @CauVang's boxy snout."
            ),
            "sfx": "crash_shatter.wav",
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc05",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT",
            "speaker": "XAM_DAI_CA",
            "chars": ["XAM_DAI_CA"],
            "line_vi": "Xong đời mày rồi Mướp. Mười lăm củ quỹ đen Bố Còi nhịn ăn sáng hai năm giấu vợ đấy.",
            "line_en": "You're dead meat, Muop. That's Dad's 15-million secret stash from skipping breakfast for two years.",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Midnight-blue (#0F1E36) elevated close-up on oak TV cabinet: @XamDaiCa presses one square grey paw flat against his forehead in solemn dread."
            ),
            "motion_detail": (
                "Slowly places one grey paw over his forehead shaking his boxy head in quiet funeral solemnity."
            ),
            "props": [],
        },
        {
            "scene_id": "sc05",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT_DOOR_CRACK",
            "speaker": "CAU_VANG",
            "chars": ["CAU_VANG"],
            "line_vi": "Hả?! Sao người thành phố không cất tiền vào tủ mà đem trồng cả xấp trong lọ hoa thế bác?!",
            "line_en": "Huh?! Why don't city folks keep money in a drawer instead of planting stacks inside a flower vase?!",
            "cut_offset": 0.25,
            "lens_mm": 50,
            "cam_motion": "locked_static_wes_anderson",
            "action_detail": (
                "Dark living room floor sliced by a narrow warm golden bedroom doorway light wedge (NIGHT_DOOR_CRACK): "
                "@CauVang sits cross-eyed amid celadon shards with one sky-blue '500K' slip resting flat on his snout and the yellow heart note by his paw."
            ),
            "motion_detail": (
                "Blinks cross-eyed up at the sky-blue '500K' slip on his boxy snout before whispering in innocent shock."
            ),
            "sfx": "paper_flutter.wav",
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
        {
            "scene_id": "sc05",
            "phase": "true_payoff_cliffhanger",
            "set_id": "SET_LIVING",
            "lighting": "NIGHT_DOOR_CRACK",
            "speaker": "MUOP_CAM",
            "chars": ["MUOP_CAM", "CAU_VANG", "XAM_DAI_CA"],
            "line_vi": "Cửa phòng ngủ mở rồi... Quả này anh em mình vào nồi giả cầy hết Vàng ơi!",
            "line_en": "The bedroom door just opened... All three of us are going straight into the stewpot, Vang!",
            "cut_offset": 0.0,
            "lens_mm": 35,
            "cam_motion": "imperceptibly_slow_dolly_in",
            "action_detail": (
                "Floor-level wide cliffhanger shot inside dark midnight-blue Apartment 802: Left-to-Right @MuopCam, @CauVang, and @XamDaiCa "
                "stand petrified over the scattered sky-blue '500K' slips as the off-camera bedroom doorway casts a widening golden light wedge across the oak floor."
            ),
            "motion_detail": (
                "Golden bedroom doorway light wedge widens across the scattered '500K' slips as @MuopCam trembles whispering in dread "
                "while @CauVang and @XamDaiCa freeze with sealed mouths -> HARD CUT 0.5s before human footsteps step out!"
            ),
            "sfx": "cliffhanger_slam.wav",
            "props": ["prop_binh_gom_quy_den_15cu"],
        },
    ]


def compile_beats_to_storyboard(
    series_slug: str,
    episode_id: str,
    ep_num: int,
    title_vi: str,
    title_en: str,
    logline_vi: str,
    payoff_clue_id: str,
    hook_question: str,
    beats: List[Dict[str, Any]],
    roster_map: Dict[str, Dict[str, Any]],
    recap_refs: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    sdir = get_series_dir(series_slug)
    rel_ledger_path = sdir / ".harness" / "relationship_ledger.json"
    stillness_map = (
        json.loads(rel_ledger_path.read_text(encoding="utf-8")).get("stillness_signatures", {})
        if rel_ledger_path.exists()
        else {}
    )

    shots = []
    for idx, b in enumerate(beats, start=1):
        shot_id = f"ep{ep_num:02d}_{b['scene_id']}_sh{idx:02d}"
        set_id = b["set_id"]
        lighting_code = b.get("lighting", "DAY")
        has_spk = bool(b.get("speaker"))
        beat_type = b.get("beat_type") or ("dialogue_sparring" if has_spk else "establishing_ma")

        # Inject 1.2s Pre-Impact Dead Silence right before catastrophe/cliffhanger shots
        next_beat = beats[idx] if idx < len(beats) else None
        pre_silence = 0.0
        if next_beat and next_beat.get("sfx") in ("crash_shatter.wav", "cliffhanger_slam.wav") and has_spk:
            pre_silence = 1.2

        if lighting_code == "NIGHT":
            light_spec = {
                "primary_source": "3200K faint moonlit practical shadow (#0F1E36 indoor night lock, ceiling lamps OFF)",
                "secondary_source": "5600K cool deep-blue night window bounce across honey-oak planks",
                "rim_light": "crisp cool moonlight rim highlight separating matte-clay silhouettes from dark oak furniture",
                "foreground_repoussoir": "blurred dark wooden table leg occupying 11% of foreground edge",
            }
        elif lighting_code == "NIGHT_DOOR_CRACK":
            light_spec = {
                "primary_source": "3200K sharp warm golden light wedge slicing from off-camera bedroom doorway crack across dark oak floor",
                "secondary_source": "5600K deep midnight-blue (#0F1E36) unlit apartment interior shadow",
                "rim_light": "dramatic warm golden rim light outlining frozen clay silhouettes",
                "foreground_repoussoir": "blurred celadon ceramic shard edge occupying 12% of lower foreground",
            }
        else:
            light_spec = {
                "primary_source": "3200K warm morning indoor spotlight bouncing off continuous honey-oak wooden floor planks",
                "secondary_source": "5600K soft crisp daylight fill from living room balcony direction",
                "rim_light": "soft warm rim light highlighting smooth soft-matte vinyl-clay contours",
                "foreground_repoussoir": "blurred wooden furniture edge occupying 11% of foreground frame margin",
            }

        raw_char_codes = b["chars"]
        sorted_codes = sorted(raw_char_codes, key=lambda code: CHAR_DEFAULT_3D.get(code, (0.0, 0.0, -0.8))[0])

        char_entries = []
        for c_code in sorted_codes:
            c_meta = roster_map[c_code]
            is_spk = b.get("speaker") == c_code
            pos = list(CHAR_DEFAULT_3D.get(c_code, (0.0, 0.0, -0.8)))
            tier = 1 if is_spk else (2 if len(sorted_codes) <= 2 else 3)
            start_e = "smug_side_eye" if c_code in ("MUOP_CAM", "XAM_DAI_CA") else "warm_happy"
            end_e = "shock_meme" if b["phase"] == "true_payoff_cliffhanger" else start_e

            entry: Dict[str, Any] = {
                "id": c_meta["id"],
                "handle_pascal": c_meta["handle_pascal"],
                "dummy_hex": c_meta["default_dummy_hex"],
                "pos_3d": pos,
                "ensemble_tier": tier,
                "start_expr": start_e,
                "end_expr": end_e,
                "mouth_state": "speaking" if is_spk else "closed_silent",
                "reaction_beat_sec": 1.85 if is_spk else 2.2,
                "physical_acting_beat": (
                    f"{b['motion_detail']} (Immutable Voice Lock: @{c_meta['flow_voice_ingredient']} — {c_meta['immutable_vocal_anchor']})"
                    if is_spk
                    else f"keeps mouth tightly closed, {stillness_map.get(c_code, 'attentive stillness with staggered blink at 0.9s')}"
                ),
            }
            if is_spk:
                entry["dialogue_vi"] = b["line_vi"]
                entry["dialogue_en_sub"] = b.get("line_en", b["line_vi"])
                entry["prosody_tagged_vi"] = (
                    f"Speak at a comfortable, unhurried real-life pace pronouncing every syllable distinctly "
                    f"({c_meta['immutable_vocal_anchor']}): {b['line_vi']}"
                )
            char_entries.append(entry)

        if len(sorted_codes) == 1 and sorted_codes[0] == "XAM_DAI_CA":
            cam_pos = [0.95, 0.72, 0.45]
            cam_look = [1.45, 0.66, -1.05]
        elif len(sorted_codes) == 1 and sorted_codes[0] in ("MUOP_CAM", "CAU_VANG"):
            px, py, pz = CHAR_DEFAULT_3D[sorted_codes[0]]
            cam_pos = [px, 0.28, pz + 1.35]
            cam_look = [px, 0.18, pz]
        else:
            cam_pos = [0.0, 1.15, 2.35]
            cam_look = [0.0, 0.55, -1.05]

        sfx_list = []
        if b.get("sfx") and not str(b["sfx"]).startswith("bgm_"):
            sfx_list.append({"file": b["sfx"], "at_sec": 0.35, "gain_db": -19.0})

        lead_code = b.get("speaker") or sorted_codes[0]
        shots.append(
            {
                "shot_id": shot_id,
                "scene_id": b["scene_id"],
                "cinematic_beat_type": beat_type,
                "value_polarity_shift": "+ -> -" if b["phase"] in ("false_bottom_twist", "true_payoff_cliffhanger") else "- -> +",
                "three_physical_details": {
                    "env_pressure": light_spec["primary_source"],
                    "body_micro_action": stillness_map.get(lead_code, b["motion_detail"][:120]),
                    "object_gaze_anchor": (
                        f"locked on {', '.join(b['props'])}"
                        if b.get("props")
                        else f"locked on eye-line across {set_id.lower()}"
                    ),
                },
                "narrative_phase": b["phase"],
                "set_id": set_id,
                "raw_action_detail": b["action_detail"],
                "raw_motion_detail": b["motion_detail"],
                "room_zone": f"{set_id.lower()}_{lighting_code.lower()}",
                "room_anchor_id": SET_TO_ANCHOR.get(set_id, "SET_LIVING"),
                "duration_sec": b.get("duration_sec", 8 if b.get("speaker") else 6),
                "visual_cut_offset_sec": b.get("cut_offset", 0.0),
                "camera_3d": {
                    "pos": cam_pos,
                    "lookAt": cam_look,
                    "fov": 35.0 if b.get("lens_mm") == 50 else 38.0,
                    "lens_mm": b.get("lens_mm", 35),
                    "camera_motion": b.get("cam_motion", "locked_static_wes_anderson"),
                },
                "lighting": light_spec,
                "characters_left_to_right": char_entries,
                "active_prop_ids": b.get("props", []),
                "prompts": {
                    "nano_banana_start_prompt": f"{STYLE_CORE_V3}. {b['action_detail']}",
                    "nano_banana_end_prompt": f"{STYLE_CORE_V3}. {b['action_detail']}",
                    "veo_movement_prompt": b["motion_detail"],
                    "ingredients_start": [],
                    "ingredients_end": [],
                },
                "audio_direction": {
                    "veo_original_audio": "mute",
                    "room_ambience_file": "amb_apartment_room_tone.wav",
                    "room_ambience_gain_db": -36.0,
                    "pre_impact_silence_sec": pre_silence,
                    "sfx_cues": sfx_list,
                },
                "artifacts": {},
            }
        )

    hook_candidates = [s["shot_id"] for s in shots[: min(5, len(shots))]]
    return {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "episode_number": ep_num,
        "title_vi": title_vi,
        "title_en": title_en,
        "logline_vi": logline_vi,
        "Previously_on_recap": recap_refs or [],
        "cliffhanger": {
            "archetype": "silent_prop_reveal",
            "hard_cut_before_resolution_sec": 0.5,
            "payoff_clue_id": payoff_clue_id,
            "hook_question_for_next_ep": hook_question,
        },
        "thumbnail_variants": [
            {
                "variant_id": "A_closeup_shock",
                "headline_vi": title_vi.upper()[:22],
                "focus_character_id": "char_muop_cam",
                "expression_id": "shock_meme",
                "camera_3d": {
                    "pos": [-0.85, 0.32, 0.65],
                    "lookAt": [-0.85, 0.18, -0.55],
                    "fov": 34.0,
                    "lens_mm": 50,
                    "camera_motion": "locked_static_wes_anderson",
                },
            },
            {
                "variant_id": "B_versus_split",
                "headline_vi": "MÈO PHỐ ĐỤNG CHÓ QUÊ!",
                "focus_character_id": "char_cau_vang",
                "expression_id": "warm_happy",
                "camera_3d": {
                    "pos": [-0.3, 0.45, 1.45],
                    "lookAt": [-0.3, 0.22, -0.65],
                    "fov": 38.0,
                    "lens_mm": 35,
                    "camera_motion": "locked_static_wes_anderson",
                },
            },
            {
                "variant_id": "C_cctv_evidence",
                "headline_vi": "MƯU HÈN PHẢN CHỦ!",
                "focus_character_id": "char_xam_dai_ca",
                "expression_id": "smug_side_eye",
                "camera_3d": {
                    "pos": [0.95, 0.72, 0.55],
                    "lookAt": [1.45, 0.66, -1.05],
                    "fov": 38.0,
                    "lens_mm": 35,
                    "camera_motion": "locked_static_wes_anderson",
                },
            },
        ],
        "shorts_hook_shot_ids": hook_candidates,
        "shots": shots,
    }


def write_episode_package(
    series_slug: str,
    ep_id: str,
    ep_num: int,
    title_vi: str,
    title_en: str,
    logline_vi: str,
    payoff_clue_id: str,
    hook_question: str,
    beats: List[Dict[str, Any]],
    roster_by_code: Dict[str, Dict[str, Any]],
    recap_refs: List[Dict[str, Any]] | None = None,
) -> Path:
    sdir = get_series_dir(series_slug)
    ep_dir = sdir / "episodes" / ep_id
    (ep_dir / ".harness").mkdir(parents=True, exist_ok=True)

    sb = compile_beats_to_storyboard(
        series_slug=series_slug,
        episode_id=ep_id,
        ep_num=ep_num,
        title_vi=title_vi,
        title_en=title_en,
        logline_vi=logline_vi,
        payoff_clue_id=payoff_clue_id,
        hook_question=hook_question,
        beats=beats,
        roster_map=roster_by_code,
        recap_refs=recap_refs,
    )
    sb_path = ep_dir / "compiled_storyboard.json"
    if sb_path.exists():
        try:
            old_sb = json.loads(sb_path.read_text(encoding="utf-8"))
            old_map = {s["shot_id"]: s for s in old_sb.get("shots", [])}
            for s in sb["shots"]:
                prev_s = old_map.get(s["shot_id"])
                if prev_s:
                    if prev_s.get("artifacts"):
                        s["artifacts"] = prev_s["artifacts"]
                    prev_chars = {c["id"]: c for c in prev_s.get("characters_left_to_right", [])}
                    for ch in s["characters_left_to_right"]:
                        pc = prev_chars.get(ch["id"])
                        if pc:
                            for bk in ("projected_head_bbox_start", "projected_head_bbox_end"):
                                if bk in pc:
                                    ch[bk] = pc[bk]
        except Exception:
            pass
    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    delta = {
        "series_slug": series_slug,
        "episode_id": ep_id,
        "persistent_props": [
            {
                "prop_id": "prop_binh_gom_quy_den_15cu",
                "dummy_hex": "#00FF66",
                "size_m": [0.18, 0.30, 0.18],
                "pos_3d": [1.82, 0.54, -1.05],
                "rotation_deg_y": 0.0,
                "state_note": "Bình gốm rạn xanh ngọc 30cm đựng quỹ đen 15 củ trên kệ TV gỗ sồi.",
                "active_from_shot": sb["shots"][0]["shot_id"],
                "cleaned_at_shot": None,
            },
            {
                "prop_id": "prop_vong_nhua_vit_vang",
                "dummy_hex": "#00FF66",
                "size_m": [0.08, 0.04, 0.08],
                "pos_3d": [-0.95, 0.0, -1.75],
                "rotation_deg_y": 15.0,
                "state_note": "Vòng nhựa vịt vàng 5k dưới chân bàn ăn gỗ sồi.",
                "active_from_shot": sb["shots"][0]["shot_id"],
                "cleaned_at_shot": None,
            },
        ],
        "wardrobe_overrides": {},
    }
    (ep_dir / ".harness" / "scene_state_delta.json").write_text(
        json.dumps(delta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    load_or_init_pipeline_state(series_slug, ep_id, [s["shot_id"] for s in sb["shots"]])
    total_est_sec = sum(int(s["duration_sec"]) for s in sb["shots"])
    silent_cnt = sum(1 for s in sb["shots"] if all(c["mouth_state"] == "closed_silent" for c in s["characters_left_to_right"]))
    console.print(
        f"[bold green]✔ Compiled '{ep_id}': {len(sb['shots'])} shots (~{total_est_sec // 60}m {total_est_sec % 60:02d}s | "
        f"Silent breathing={silent_cnt}/{len(sb['shots'])} [{silent_cnt/len(sb['shots']):.0%}])[/bold green]"
    )
    return sb_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile 2-Part Theatrical Episodes & 8+ Min Feature")
    parser.add_argument("--merge-feature", action="store_true", help="Also compile combined ~8m20s YouTube Mid-Roll Feature")
    args = parser.parse_args()

    series_slug = "dai-chien-chung-cu"
    sdir = get_series_dir(series_slug)
    roster_data = json.loads((sdir / "assets" / "characters" / "character_roster.json").read_text(encoding="utf-8"))
    roster_by_code = {c["canonical_code"]: c for c in roster_data["characters"]}

    beats_1a = build_ep01a_theatrical_beats()
    beats_1b = build_ep01b_theatrical_beats()

    write_episode_package(
        series_slug=series_slug,
        ep_id="ep01a_khach_que_bam_chuong_802",
        ep_num=1,
        title_vi="Tập 1A: Khách Quê Bấm Chuông Nhà 802",
        title_en="Ep 1A: Country Guests at Unit 802",
        logline_vi=(
            "Từ hành lang tầng 8 bước qua cánh cửa gỗ 802, Bà Tròn và chú chó quê Cậu Vàng làm đảo lộn cuộc sống thái tử của mèo béo Mướp Cam. "
            "Màn đấu khẩu khen đểu thật thà chưa kịp hạ nhiệt thì một bóng đen có cánh xuất hiện ngay chân tủ bếp!"
        ),
        payoff_clue_id="clue_yellow_duck_plastic_ring",
        hook_question="Con gián đất khổng lồ vừa xòe cánh bay thẳng vào mặt — Mướp Cam sẽ lập đại công hay tự hủy?",
        beats=beats_1a,
        roster_by_code=roster_by_code,
    )

    write_episode_package(
        series_slug=series_slug,
        ep_id="ep01b_muu_hen_no_quy_den_15cu",
        ep_num=2,
        title_vi="Tập 1B: Mưu Hèn Kế Bẩn & Hũ Quỹ Đen 15 Củ",
        title_en="Ep 1B: Midnight Scheme & The 15-Million Vase",
        logline_vi=(
            "Sau pha bắt gián bay cào tung búi tóc củ tỏi của Mẹ Vuông, Mướp Cam mất trắng đệm lông cừu vào tay Cậu Vàng. "
            "Nằm trằn trọc trên thảm gai giữa đêm khuya, Mướp Cam nảy ra mưu kế hẩy chiếc bình gốm cổ đổ tội cho chó quê — nào ngờ làm nổ tung 15 củ quỹ đen giấu vợ của Bố Còi!"
        ),
        payoff_clue_id="clue_celadon_vase_15m_stash",
        hook_question="Cửa phòng ngủ đã vặn mở — ai sẽ chịu trận trước đống tiền '500K' bay trắng sàn nhà lúc 2 giờ sáng?",
        beats=beats_1b,
        roster_by_code=roster_by_code,
        recap_refs=[
            {
                "source_episode_id": "ep01a_khach_que_bam_chuong_802",
                "shot_id": "ep01_sc04_sh25",
                "clue_id": "clue_yellow_duck_plastic_ring",
                "duration_sec": 2.5,
                "caption_vi": "Tập trước: Gián đất xòe cánh bay thẳng mặt Mướp Cam!",
            }
        ],
    )

    if args.merge_feature:
        write_episode_package(
            series_slug=series_slug,
            ep_id="ep01_full_theatrical_feature",
            ep_num=1,
            title_vi="Phim Dài Tập 1: Khi Chó Quê Lên Phố (Bản Điện Ảnh)",
            title_en="Episode 1 Full Feature: Country Pup in the City",
            logline_vi="Bản điện ảnh trọn vẹn nối liền Tập 1A & Tập 1B (~6m40s - 8m30s chuẩn Mid-Roll YouTube).",
            payoff_clue_id="clue_celadon_vase_15m_stash",
            hook_question="Ai sẽ cứu Bố Còi và bộ ba thú cưng khi Mẹ Vuông bước ra khỏi phòng ngủ?",
            beats=beats_1a[:-1] + beats_1b,
            roster_by_code=roster_by_code,
        )


if __name__ == "__main__":
    main()
