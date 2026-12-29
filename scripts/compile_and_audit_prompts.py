"""
Stage 3 & Gate 2: Clay Cinematography Prompt Compiler & 6-Point Dramaturgy Linter.
- Compiles clean Pure Google Flow `Nano Banana Pro` Start/End keyframe prompts using:
    * Shot-specific theatrical `raw_action_detail` (preserving Hallway 802 arrival, Shadow Omen, Macro Paw, Kibble Bowl, Cockroach, etc.)
    * Canonical `CHAR_CLEAN_LABELS` & `CHAR_TABLE_OCCLUDED_LABELS`
    * Phantom-pet hallucination stripper (`strip_unreferenced_animal_mentions`)
    * `AUTO SCALE-CAGE` (`FURNITURE-HORIZON CAP` for pets below 42cm stool / 45cm sofa cushion / 75cm table, `CHAIR-FIT & FRIDGE-WIDTH` for humans)
    * `3200K`/`5600K` dual color-temperature practical lighting & 3-layer foreground repoussoir
- Also preserves `nano_banana_3d_guide_prompt` for optional 3D blockout dummy mode.
- Compiles `Veo 3.1 / Omni 1.2` Native Audio movement prompts with `@VOICE_<SPEAKER>` 4-layer locks,
  explicit Vietnamese dialogue in quotes, mandatory `keeps mouth tightly closed` for silent characters,
  and max 1 camera movement.
- Enforces Gate 2 (`DRAMATURGY_AUDIT_PASS`) across all shots concurrently.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import (
    get_episode_dir,
    get_series_dir,
    load_studio_config,
    update_pipeline_gate,
)

console = Console()

BANNED_PROMPT_TERMS = [
    r"\bbright lighting\b",
    r"\bcinematic lighting\b",
    r"\bextremely sad\b",
    r"\bvery angry\b",
    r"\bfeels nervous\b",
    r"\blooks happy\b",
]

CAMERA_MOTION_PHRASES = {
    "locked_static_wes_anderson": "Camera remains 100% locked-off on a static Wes Anderson tripod framing with zero pan or zoom.",
    "imperceptibly_slow_dolly_in": "Camera executes one imperceptibly slow dolly push-in aligned with the character's breathing beat.",
    "smooth_rack_focus_fg_to_bg": "Camera stays locked while executing one smooth rack focus from foreground repoussoir to background evidence prop.",
    "smooth_rack_focus_bg_to_fg": "Camera stays locked while executing one smooth rack focus from background speaker to foreground reaction.",
    "subtle_pan_follow": "Camera executes one gentle, weighted stop-motion pan following the character's step.",
}

CAMERA_SHOT_TYPE_DIRECTIVES: Dict[str, str] = {
    "OTS_LOW": (
        "TRUE-SCALE DIAGONAL TWO-CHARACTER CONVERSATIONAL FRAME (miniature scale-safe angle): "
        "camera placed at a clean 3/4 diagonal floor-level medium-wide angle showing BOTH characters at their exact compact miniature proportions on the same floor-plank plane "
        "(strictly NO giant blurred foreground head/shoulder filling the side of the frame — preserve 100% crisp full-body silhouettes and exact pairwise height ratio!)."
    ),
    "HIGH_ANGLE_PERCH": (
        "CINEMATIC BALCONY-CORNER TV-CONSOLE PERCH MEDIUM-CLOSE FRAME (faithful 1:1 to @REF_SET_LIVING_V2 architecture): "
        "camera steps forward into the living room looking 3/4 toward the SINGLE low 4-legged warm-oak TV console cabinet that sits flush against the right cream wall "
        "directly between the closed black-framed sliding glass balcony door on the left and the red terracotta breeze-block partition column on the right "
        "(clean honey-oak floor planks visible in front of the console's 4 short wooden legs — STRICTLY ONLY ONE wooden TV console in the entire room, ZERO foreground wooden table, ZERO foreground counter, ZERO duplicate cabinet!)."
    ),
    "WORMS_EYE_LOW": (
        "CINEMATIC WORM'S-EYE LOW-ANGLE (pet-height floor perspective): camera resting near the honey-oak floor planks tilting gently upward "
        "to emphasize the towering height difference between tiny bipedal pets in foreground and compact humans/doorway rising above."
    ),
    "MACRO_INSERT": (
        "CINEMATIC TACTILE MACRO INSERT (miniature shallow depth-of-field close-up): tight dramatic detail framing isolating the key prop/paw/insect action "
        "with crisp matte plasticine clay texture and creamy background bokeh."
    ),
    "TOP_DOWN_INSERT": (
        "CINEMATIC TOP-DOWN OVERHEAD INSERT (90-degree flat-lay): camera pointing straight down onto the honey-oak surface or dining table "
        "arranging hero props cleanly in graphic stop-motion composition."
    ),
    "DOORWAY_BACKLIT": (
        "CINEMATIC DOORWAY BACKLIT SILHOUETTE: camera positioned low looking into a dramatic warm golden doorway light beam slicing diagonally across "
        "the shadowed honey-oak planks, casting long stylized character shadows toward the foreground."
    ),
    "TWO_TIER_ENSEMBLE": (
        "CINEMATIC TWO-TIER ENSEMBLE WIDE FRAME: full-room composition staging compact chair-fit humans on the upper tier behind furniture "
        "while tiny bipedal clay pets react expressively on the foreground floor tier."
    ),
    "REACTION_CUTAWAY": (
        "CINEMATIC BLANK-FACED REACTION CUTAWAY: crisp expressive character reaction shot holding steady eye-line with subtle brow/ear micro-acting."
    ),
}

COLOR_SCRIPT_PRESETS: Dict[str, str] = {
    "ACT_WARM_MORNING_BAO": (
        "BALANCED UNIFORM 3800K GOLDEN MORNING COLOR LOCK: warm golden-cream sunlit apartment walls and medium-rich honey-oak floor planks "
        "(strictly matching Scene 3 living-room warmth — NO pale bleached white walls, NO milky glare washout, NO dark under-table shadow crush, and NO heavy dark mahogany cast), "
        "soft warm rim light cleanly separating matte-clay silhouettes, and dry matte solid-clay bead eyes without plastic glare."
    ),
    "ACT_SPARRING_CONTRAST": (
        "BALANCED UNIFORM 3800K GOLDEN MORNING COLOR LOCK: identical warm golden-cream sunlit walls and medium-rich honey-oak floor planks matching opening scenes 100% "
        "(strictly NO pale milky white washout, NO cool white desaturation, NO dark shadow crush, and NO cool blue ceiling shift), "
        "clean warm separation rim highlight on clay brows and props with crisp grounded contact shadows."
    ),
    "ACT_CRISIS_LOW_KEY": (
        "BALANCED UNIFORM 3800K GOLDEN MORNING COLOR LOCK: identical warm golden-cream sunlit kitchen walls and medium-rich sunlit honey-oak planks matching the living room 100% "
        "(strictly NO pale bleached white kitchen washout, NO dark heavy under-table shadow crush, NO overly dark orange/brown cast, and NO cool cyan/blue shift!), "
        "clear warm rim lighting on chalky matte clay brows heightening comic surprise."
    ),
    "ACT_MIDNIGHT_GOBO": (
        "MIDNIGHT MOONLIT GOBO COLOR SCRIPT: deep cool moonlit indoor darkness casting soft diagonal terracotta breeze-block lattice gobo shadows "
        "across honey-oak floor planks, contrasted by crisp warm golden rim highlights on dramatic doorway reveals."
    ),
}

PET_CODES = {"MUOP_CAM", "XAM_DAI_CA", "CAU_VANG"}
HUMAN_CODES = {"CUC_BOT", "BO_COI", "ME_VUONG", "BA_TRON", "GA_NHON"}

CHAR_CLEAN_LABELS: Dict[str, str] = {
    "MUOP_CAM": (
        "the compact bipedal anthropomorphic inverted-pear-shaped orange striped clay tabby cat ALWAYS STANDING UPRIGHT ON TWO SHORT STUBBY HIND LEGS "
        "with STRICT 1:3 HEAD-TO-BELLY PROPORTION (tiny round cat head three times narrower than his massive wide spherical orange striped lower belly, "
        "hand-sculpted chalky matte plasticine and modeling-wax surface with subtle fingerprints, uneven clay facets, matte dry orange pigment, "
        "two short orange arms at his sides, STRICTLY NEVER on four legs like a real cat, NO white muzzle pads, clean matte forehead with ZERO objects on head), "
        "short flat horizontal clay ears, tiny solid matte-black bead eyes strictly without white sclera, wearing a molded matte lime-green cloth bib"
    ),
    "XAM_DAI_CA": (
        "the compact rectangular cube-bodied blue-grey British Shorthair clay cat with a solid square-block torso, "
        "hand-sculpted chalky matte plasticine finish with subtle fingerprints and clay facets, "
        "and tiny round black sunglasses pushed up resting flat on his boxy forehead above eyebrows leaving eyes, pink nose, and mouth 100% unobstructed"
    ),
    "CAU_VANG": (
        "the compact bipedal anthropomorphic golden-yellow rural clay puppy puppet ALWAYS STANDING UPRIGHT ON TWO SHORT HIND LEGS like a playful tabletop figurine "
        "(two front paws free like little arms, hand-sculpted chalky matte plasticine with subtle visible fingerprints and dry ochre-yellow pigment, "
        "wearing a short red knitted wool vest over his matte round yellow tummy, beige cloth charm pouch around neck, "
        "plain matte yellow clay back with STRICTLY NO backpack and NO bag, "
        "STRICTLY NEVER on four legs, NEVER quadrupedal, and STRICTLY NO leash or cord!), "
        "with a broad rectangular square-jawed clay head and a cute COMPACT SHORT STUBBY SNOUT (half-length short flat muzzle protruding only slightly, strictly NO long protruding snout), single white lower snaggletooth, thick black clay eyebrows, floppy left ear and upright pointed right ear"
    ),
    "CUC_BOT": (
        "the tiny round-headed baby stop-motion puppet with hand-sculpted chalky matte plasticine and modeling-wax finish, subtle visible thumbprints and uneven clay facets, "
        "single question-mark hair curl, and matte-yellow duckling onesie"
    ),
    "BO_COI": (
        "the tall slim upright straight-backed dad stop-motion puppet (straight vertical neck and level shoulders, strictly NO hunched neck or stooped back) sculpted in dry matte plasticine clay matching Xam Dai Ca with visible thumbprints and uneven sculpted facets across matte pale-clay skin and matte clothing, "
        "small oval head, oversized round matte-black glasses, and clean matte sky-blue duck T-shirt"
    ),
    "ME_VUONG": (
        "the compact slender geometric A-line young mom stop-motion puppet with hand-sculpted chalky matte plasticine and modeling-wax finish matching Grandma and Xam Dai Ca "
        "(visible thumbprints, uneven sculpted clay facets, chalky dry matte sculpted plasticine skin and pastel-pink apron, NO giant bloated head), "
        "topped with a spherical matte-black top hair bun and diagonal pink comb"
    ),
    "BA_TRON": (
        "the compact plump rounded Vietnamese grandmother stop-motion puppet with hand-sculpted chalky matte plasticine and modeling-wax finish "
        "(visible thumbprints, uneven sculpted clay facets, chalky dry matte sculpted plasticine skin, NO giant bloated head), "
        "black beauty mole near her right lip, Northern black velvet hair coil, lavender buttoned shirt, and brown cloth crossbody bag"
    ),
    "GA_NHON": (
        "the inverted-triangle neighbor stop-motion puppet with hand-sculpted chalky matte plasticine and modeling-wax finish, subtle visible thumbprints and uneven clay facets, "
        "broad shoulders, sharp pointy chin, spiky matte-black hair, and matte-purple pajamas with green coin emblems"
    ),
}

# IMPORTANT: Never emit 'upper body from waist up' (which causes Nano Banana & Omni 1.2 to zoom into giant bloated humans!).
CHAR_TABLE_OCCLUDED_LABELS: Dict[str, str] = {}

# Compact (<=140 chars), purely positive tactile clay descriptors for Veo 3.1 / Omni 1.2 video prompts (Skill 03g)
CLAY_VIDEO_CHAR_LABELS: Dict[str, str] = {
    "MUOP_CAM": "bipedal pear-shaped orange striped matte plasticine clay cat on two stubby legs, tiny head, flat ears, matte-black bead eyes, lime-green bib",
    "XAM_DAI_CA": "cube-bodied blue-grey matte plasticine clay cat puppet with round black sunglasses pushed up on forehead",
    "CAU_VANG": "bipedal golden-yellow matte plasticine clay puppy STANDING UPRIGHT ON TWO SHORT HIND LEGS, square head, short snout, snaggletooth, red vest",
    "CUC_BOT": "tiny matte plasticine clay baby puppet with single hair curl and matte-yellow duckling onesie",
    "BO_COI": "tall slim upright straight-backed matte plasticine clay dad puppet (straight vertical neck and level shoulders, strictly NO hunched or stooped back) with round black glasses, sky-blue duck tee, striped shorts",
    "ME_VUONG": "slender A-line matte plasticine clay mom puppet with high black bun, diagonal pink comb, pastel-pink apron",
    "BA_TRON": "plump matte plasticine clay grandmother puppet with black hair coil, lip mole, lavender shirt, brown bag",
    "GA_NHON": "broad-shouldered pointy-chinned matte plasticine clay neighbor puppet with spiky hair and purple pajamas",
}

VOICE_LOCK_MAP: Dict[str, Tuple[str, str]] = {
    "MUOP_CAM": ("@VOICE_MUOP_CAM", "playful young Northern Vietnamese male cartoon voice, bright medium-high pitch, crisp energetic articulation"),
    "XAM_DAI_CA": ("@VOICE_XAM_DAI_CA", "calm mature Northern Vietnamese baritone voice, steady low-medium resonant pitch, dry unhurried articulation"),
    "CAU_VANG": ("@VOICE_CAU_VANG", "honest young Northern rural Vietnamese male voice, warm medium resonant pitch, clear steady articulation"),
    "CUC_BOT": ("@VOICE_CUC_BOT", "adorable tiny cartoon chibi kid Vietnamese voice, ultra-sweet soft bell-like bright pitch, cheerful baby-talk articulation"),
    "BO_COI": ("@VOICE_BO_COI", "gentle young Hanoi father Vietnamese voice, light medium pitch, polite conversational articulation"),
    "ME_VUONG": ("@VOICE_ME_VUONG", "crisp modern young Hanoi mother Vietnamese voice, clear bright female pitch, brisk decisive articulation"),
    "BA_TRON": ("@VOICE_BA_TRON", "warm loving 70-year-old Northern Vietnamese grandmother voice, gentle mellow female pitch, clear affectionate articulation"),
    "GA_NHON": ("@VOICE_GA_NHON", "flashy middle-aged Northern Vietnamese male voice, sharp bright medium-high pitch, slick theatrical articulation"),
}

BANNED_VOICE_BREAKING_TERMS = [
    r"\bscreaming\b",
    r"\bshrieking\b",
    r"\braspy\b",
    r"\bhoarse\b",
    r"\bgravelly\b",
    r"\bhigh-pitched\b",
    r"\bsqueaky\b",
    r"\bchildlike\b",
    r"\bkhàn\b",
    r"\bfrantic\b",
    r"\bpanicked\b",
    r"\bhyped\b",
    r"\bhysterical\b",
    r"\byelling\b",
    r"\bshouting\b",
]
BANNED_VOICE_BREAKING_RE = re.compile("|".join(BANNED_VOICE_BREAKING_TERMS), flags=re.IGNORECASE)

# Universal `ep_01_short` Safe Prosody Map (NEVER uses pitch-warping words like screaming/shrieking/raspy/high-pitched/startled!)
EXPR_TO_PROSODY: Dict[str, str] = {
    "smug_side_eye": "sounding smug, cheeky, and lively in a steady consistent pitch",
    "deadpan_blink": "sounding calm, dry, and deadpan in a steady consistent pitch",
    "shocked_jaw_drop": "sounding surprised, earnest, and animated in a steady consistent natural pitch (NO pitch spike)",
    "shock_meme": "sounding surprised, comically flustered, and expressive in a steady consistent natural pitch (NO pitch spike)",
    "panic_sweat": "sounding flustered, animated, and expressive in a steady consistent natural pitch (NO pitch spike)",
    "angry_pout": "sounding indignant, teasing, and lively in a steady consistent pitch",
    "crying_comic": "sounding comically flustered and dramatically expressive in a steady consistent natural pitch (NO pitch spike)",
    "evil_grin": "sounding mischievous, playful, and lively in a steady consistent pitch",
    "warm_happy": "sounding warm, cheerful, and lively in a steady consistent pitch",
    "frozen_stone": "sounding hushed, dry, and understated in a steady consistent pitch",
    "neutral": "sounding warm, natural, and lively in a steady consistent pitch",
}

HANDLE_TO_CODE = {
    "@MuopCam": "MUOP_CAM",
    "@XamDaiCa": "XAM_DAI_CA",
    "@CauVang": "CAU_VANG",
    "@CucBot": "CUC_BOT",
    "@BoCoi": "BO_COI",
    "@MeVuong": "ME_VUONG",
    "@BaTron": "BA_TRON",
    "@GaNhon": "GA_NHON",
}


METAPHOR_REPLACEMENTS = [
    (r"\bpumpkin(?:-shaped)?\s+(?:circle\s+)?(?:shape|belly|hips|back/hips|chest)\b", "wide round lower belly"),
    (r"\bpumpkin\b", "round"),
    (r"\btangerine(?:-sized)?\b", "compact round"),
    (r"\bshoebox(?:-shaped)?\b", "broad square-jawed"),
    (r"\bbrick\s+speaker\b", "solid square-block torso"),
    (r"\bstone\s+speaker\b", "solid square-block statue"),
    (r"\bgarlic\s+(?:hair\s+)?bun\b", "spherical top hair bun"),
    (r"\bpebbles?\b", "dry kibble pellets"),
    (r"\bdurian\b", "spiky"),
    (r"\bpeanut-shaped\b", "compact"),
    (r"\bgourd-shaped\b", "plump rounded"),
    (r"\bcockroach(?:es)?\b", "tiny dark-brown matte clay beetle"),
    (r"\bbaby\s+bib\b", "cloth bib"),
    (r"\b(?:cartoon|clay)\s+toddler\b|\btoddler\b", "tiny round clay baby"),
    (r"\bexposing\s+(?:his\s+)?(?:round\s+)?belly\s+button\b", "wearing his short red wool vest"),
    (r"\bbare\s+yellow\b", "plain matte yellow"),
    (r"\bsniper\b", "elevated observer"),
    (r"\bintimate\b", "warm cozy"),
    (r"\bon\s+all\s+(?:fours|paws)\b", "standing upright on two short hind legs"),
    (r"\bhunter\s+crouch\b", "excited forward lean on two stubby hind legs"),
    (r"\b(?:kneads|lies\s+sprawled|lies\s+sulking|lounges)\b", "stands upright on two stubby hind legs"),
    (r"\b(?:perk|perks|perking|stretch|stretches|stretching)\s+((?:his\s+|its\s+|both\s+)?(?:flat\s+|airplane-wing\s+)?ears)\b", r"tilts head keeping \1 steady"),
    (r"\b(?:bright|cinematic)\s+lighting\b", "warm natural practical 3200K indoor daylight"),
    (r"\b(?:extremely\s+sad|very\s+angry|feels\s+nervous|looks\s+happy)\b", "expressive matte-clay micro-acting"),
]


def strip_cm_and_metaphors_for_visual(text: str) -> str:
    """
    Rule A.1 & A.3:
    - Removes metric numbers ('42cm', '75cm', '30cm', '85cm') from BOTH image and video visual prompts
      so Nano Banana Pro & Veo/Omni NEVER draw ruler numbers ('42cm') onto floors or furniture!
    - Strips dialogue metaphors ('pumpkin', 'shoebox', 'tangerine', 'garlic', 'pebbles') so AI never spawns literal pumpkins/boxes!
    """
    out = text
    for pat, rep in METAPHOR_REPLACEMENTS:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    out = re.sub(r"\b\d+(?:\.\d+)?\s*(?:cm|mm|meters?|m)\b", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def clean_dialogue_onomatopoeia(line: str) -> str:
    """Rule B.3: Strips robotic TTS/AI laughter strings ('hơ hơ hơ', 'ha ha ha', 'hì hì') from spoken text."""
    cleaned = re.sub(r"\b(?:hơ(?:\s+hơ)+|ha(?:\s+ha)+|hì(?:\s+hì)+|khà(?:\s+khà)+)[,!.\s]*", "", line, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", cleaned).strip()
def sanitize_video_motion_text(text: str, present_codes: List[str]) -> str:
    """
    1. Strips off-screen @Handles and nouns ('newcomer', 'listener') so Veo/Omni never spawns phantom heads.
    2. Strips '(Immutable Voice Lock: ...)', metaphors ('pumpkin', 'shoebox'), & metric numbers ('42cm', '1:3') so Omni never burns '42cm' text on floors!
    3. Expands in-frame @Handles to concise clay cartoon references.
    """
    out = re.sub(r"\(Immutable Voice Lock:[^)]*\)", "", text)
    present = set(present_codes)
    short_names = {
        "MUOP_CAM": "the pear-shaped orange clay cat",
        "XAM_DAI_CA": "the boxy grey clay cat",
        "CAU_VANG": "the bipedal yellow clay puppy",
        "CUC_BOT": "the tiny round clay baby puppet",
        "BO_COI": "the slender clay dad",
        "ME_VUONG": "the A-line clay young mom",
        "BA_TRON": "the plump clay grandmother",
        "GA_NHON": "the spiky-haired clay neighbor",
    }
    for handle, code in HANDLE_TO_CODE.items():
        if code in present:
            out = re.sub(rf"{re.escape(handle)}'s\b", f"{short_names[code]}'s", out)
            out = re.sub(rf"{re.escape(handle)}\b", short_names[code], out)
        else:
            out = re.sub(rf"inspecting\s+{re.escape(handle)}\s+from head to toe", "narrowing eyes forward", out, flags=re.IGNORECASE)
            out = re.sub(rf"{re.escape(handle)}'s\b", "the", out)
            out = re.sub(rf"{re.escape(handle)}\b", "ahead off-camera", out)

    out = re.sub(r"\binspecting the newcomer\b", "narrowing eyes forward", out, flags=re.IGNORECASE)
    out = re.sub(r"\bnewcomer\b", "doorway direction", out, flags=re.IGNORECASE)
    out = re.sub(r"\bcrouches(?:\s+slightly)?(?:\s+on\s+his\s+two\s+stubby\s+hind\s+legs)?(?:\s+preparing\s+to\s+pounce)?\b", "stands tall and 100% upright on two short stubby hind legs puffing his round chest proudly (NEVER crouching, NEVER dropping onto four legs)", out, flags=re.IGNORECASE)
    out = re.sub(r"\bpounces\s+and\s+slams\b", "swipes downward in place without stepping forward or growing larger, tapping", out, flags=re.IGNORECASE)
    out = re.sub(r"\bpreparing\s+to\s+pounce\b", "standing 100% upright on two short stubby hind legs without crouching or lunging forward", out, flags=re.IGNORECASE)
    out = strip_cm_and_metaphors_for_visual(out)
    out = re.sub(r"\b\d+(?:\.\d+)?\s*(?:s|sec|seconds)\b", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\b1:3\b", "pear-shaped", out)
    out = re.sub(r"\bfor\s+(?:before|while|then|and)\b", lambda m: m.group(0).split()[-1], out, flags=re.IGNORECASE)
    out = re.sub(r"\bafter\s+(?=and\b|while\b|,|\.)", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\bglossy\b", "matte", out, flags=re.IGNORECASE)
    out = re.sub(r"\bsquash-and-stretch\b", "subtle stop-motion step-frame weight", out, flags=re.IGNORECASE)
    out = re.sub(r"\bpixar\b", "stop-motion", out, flags=re.IGNORECASE)
    out = re.sub(r"\s{2,}", " ", out).strip(" ,.;")
    return out


def strip_offscreen_animal_mentions(text: str, present_codes: List[str]) -> str:
    """Prevents Nano Banana Pro from spawning any unreferenced off-camera character (pets OR humans) in sub-group shots."""
    out = text
    present = set(present_codes)
    offscreen_map = {
        "CAU_VANG": ("@CauVang", "the listener off-camera"),
        "MUOP_CAM": ("@MuopCam", "the listener off-camera"),
        "XAM_DAI_CA": ("@XamDaiCa", "the listener off-camera"),
        "ME_VUONG": ("@MeVuong", "someone off-camera"),
        "BA_TRON": ("@BaTron", "someone off-camera"),
        "BO_COI": ("@BoCoi", "someone off-camera"),
        "CUC_BOT": ("@CucBot", "someone off-camera"),
        "GA_NHON": ("@GaNhon", "someone off-camera"),
    }
    for code, (handle, rep) in offscreen_map.items():
        if code not in present:
            out = re.sub(rf"{re.escape(handle)}'s\b", "an off-camera", out)
            out = re.sub(rf"{re.escape(handle)}\b", rep, out)
    return out


def build_scale_cage(
    present_codes: List[str],
    set_id: str,
    action_text: str,
    lens_mm: int,
    is_post_vase_break: bool = False,
    subgroup_cam_mode: str = "",
) -> str:
    has_pet = any(c in PET_CODES for c in present_codes)
    has_human = any(c in HUMAN_CODES for c in present_codes)
    low = action_text.lower()
    is_elevated = any(k in low for k in ("elevated", "tv cabinet", "cabinet shelf", "atop the"))
    sg_mode = (subgroup_cam_mode or "").upper()

    if sg_mode == "MACRO_FLOOR_SHARDS":
        return (
            "AUTO SCALE-CAGE [TIGHT OVERHEAD-ANGLED MACRO FLOOR INSERT — ZERO WIDE ROOM]: "
            "tight 85mm macro close-up zoomed directly down onto jagged pale-green broken celadon ceramic vase shards "
            "and scattered green-blue 500,000 VND polymer banknotes resting on the clean bare smooth warm honey-oak hardwood floor planks running straight front-to-back (STRICTLY ZERO white sheepskin rug or floor mat!) "
            "and smooth warm honey-oak hardwood floor planks (STRICTLY tight macro close-up — ZERO wide room walls, "
            "ZERO ceiling, ZERO full sofa view, ZERO intact vase, ZERO characters!)."
        )
    if sg_mode == "MACRO_TABLETOP_SCREW":
        return (
            "AUTO SCALE-CAGE [TIGHT TABLETOP MACRO EVIDENCE CLOSE-UP — ZERO DISTANT HUMANS]: "
            "tight 85mm macro tabletop close-up zoomed directly onto the honey-oak dining tabletop / highchair tray surface showing ONLY boxy blue-grey clay cat @XamDaiCa (with TWO distinct short chubby blue-grey 3-toed clay arms/paws) "
            "pushing white baby porridge aside with his short chubby grey clay paw to reveal the tiny gleaming gold-plated skull-shaped screw resting on the wood/tray surface (STRICTLY ZERO distant standing humans, ZERO wide room walls, ZERO second table!)."
        )
    if sg_mode == "PET_TABLE_EDGE_PUSH":
        if "XAM_DAI_CA" in present_codes and "MUOP_CAM" not in present_codes:
            return (
                "AUTO SCALE-CAGE [DIRECT TABLETOP INSPECTION CLOSE-UP — ZERO HUMANS & ZERO HIGHCHAIR]: "
                "tight 85mm direct tabletop close-up zoomed onto the warm honey-oak dining tabletop showing ONLY boxy blue-grey clay cat @XamDaiCa (with TWO distinct short chubby blue-grey 3-toed clay arms/paws) "
                "standing right beside the white baby porridge bowl extending one short chubby blue-grey 3-toed clay arm/paw to push white porridge aside revealing a tiny gleaming gold-plated skull-shaped screw "
                "(STRICTLY ZERO humans, ZERO second table in frame!)."
            )
        return (
            "AUTO SCALE-CAGE [DIRECT TABLETOP-EDGE ACTION ZOOM — ZERO HUMANS & ZERO HIGHCHAIR]: "
            "tight 85mm direct close-up zoomed onto the right half of the 75cm warm honey-oak dining tabletop showing ONLY @MuopCam "
            "(standing upright on the 45cm wooden dining chair seat at the right edge of the table so his green-bibbed chest, head, and arms rise naturally above the oak tabletop!) "
            "stretching both short orange clay paws forward across the tabletop to physically push the small dark ceramic bowl of dark-brown braised beef out from behind the cream ceramic teapot right toward the white ceramic baby porridge bowl, "
            "while upright square-headed @CauVang stands full-body on the smooth honey-oak floor planks right beside the wooden dining chair looking up at @MuopCam and waving both front paws frantically in wide-eyed panic "
            "(STRICTLY ZERO humans, ZERO yellow baby highchair, ZERO second table in frame!)."
        )
    if sg_mode == "PET_FLOOR_CLOSEUP":
        floor_bg = (
            "smooth continuous warm golden honey-oak hardwood floor planks right beside the wooden dining chair and oak dining table leg — "
            "PROPORTIONAL PET-TO-CHAIR & TABLE HEIGHT LOCK (MATCHING WIDE KITCHEN #12): @MuopCam's head and horizontal ears reach right up to the 45cm wooden dining chair seat level (~60% of the 75cm dining table height), "
            "and upright @CauVang's tall pointed ear rises clearly ABOVE the wooden dining chair seat reaching ~80% up right near the underside apron of the 75cm oak dining table "
            "(STRICTLY NEVER shrink the pets tiny below the chair legs and NEVER draw a giant towering bar-table or giant chair; ZERO humans, ZERO yellow baby highchair, and ZERO silver refrigerator in frame!)"
            if set_id == "SET_KITCHEN"
            else "the clean bare smooth warm honey-oak hardwood floor planks running straight front-to-back (STRICTLY ZERO white sheepskin rug or floor mat!) in front of the lower fabric edge of the beige sofa "
            "(STRICTLY ZERO standing humans, ZERO oak TV console top, and ZERO ceiling visible in frame!)"
        )
        return (
            f"AUTO SCALE-CAGE [DIRECT FLOOR-LEVEL TWO-PET CLOSE-UP ZOOM — ZERO HUMANS & ZERO HIGHCHAIR]: "
            f"tight 85mm low floor-level close-up zoomed directly onto ONLY the listed clay pet character(s) filling 48%-58% of vertical 9:16 frame height on {floor_bg}."
        )
    if sg_mode == "HUMAN_WAIST_UP":
        return (
            "AUTO SCALE-CAGE [DIRECT WAIST-UP TWO-SHOT ZOOM — ZERO FLOOR & ZERO PETS]: "
            "tight 85mm portrait medium close-up camera zoomed directly onto ONLY the listed standing human characters from the waist/hip upward "
            "(bottom edge of 9:16 frame cuts strictly at human waist level — STRICTLY ZERO floor planks, ZERO sheepskin rug, ZERO pets, and ZERO low oak TV console visible in frame!)."
        )
    if sg_mode == "TABLETOP_WAIST_UP":
        return (
            "AUTO SCALE-CAGE [DIRECT TABLETOP WAIST-UP ZOOM — ZERO FLOOR BELOW TABLE]: "
            "tight 85mm portrait medium close-up camera zoomed directly onto the warm honey-oak dining tabletop surface and the upper bodies (waist-up) of ONLY the listed characters at the table "
            "(bottom edge of 9:16 frame cuts strictly at the oak dining tabletop / baby highchair tray — STRICTLY ZERO floor planks, ZERO table lower legs, ZERO floor pets, and ZERO left living-room TV console visible in frame!). "
            "SINGLE DINING TABLE LOCK [02d]: the foreground warm honey-oak dining tabletop at the bottom edge of the frame IS the ONLY dining table in the kitchen — strictly ZERO second empty wooden dining table behind the characters (only the cream kitchen cabinets, tiled backsplash, stove/sink, and silver fridge appear behind them!)."
        )

    if set_id == "SET_FOYER":
        if has_pet and not has_human:
            return (
                "SCALE-CAGE LOCK [DEDICATED ENTRANCE FOYER — NO SOFA, NO ELEVATOR OPPOSITE DOOR]: dedicated apartment entryway vestibule "
                "(85cm cream louvered-slat shoe rack with slippers & coat hooks on LEFT, clean cream wall with low 38cm round shoe stool on RIGHT, "
                "STRICTLY NO sofa, NO TV cabinet, NO elevator doors visible behind open door, NO balcony, NO windows); continuous warm honey-oak floor planks; "
                "floor pet occupies ONLY 11%-14% of frame height with top of ears STRICTLY BELOW the 38cm round wooden shoe stool."
            )
        foyer_clauses = [
            "AUTO SCALE-CAGE [CHAIR-FIT & FRIDGE-WIDTH PROPORTIONAL LOCK — DEDICATED ENTRANCE FOYER, ZERO BLOATED HUMANS]: "
            "wide full-foyer interior view (85cm cream louvered-slat shoe rack with slippers & coat hooks on LEFT, clean cream wall with low 38cm shoe stool on RIGHT — STRICTLY NO sofa, NO living-room TV cabinet!); "
            "solid warm-oak front door opens ONLY onto a plain smooth warm-cream opposite corridor wall with beige floor tiles (STRICTLY NO elevator doors facing the doorway, NO balcony, NO windows, NO sky); "
            "NATURAL HARMONIOUS SMALL HUMAN SCALE (STRICTLY NO BLOATED GIANT HEADS): standing adults in mid-foyer depth occupy ONLY 23%-26% of vertical 9:16 image height, "
            "with top of hair/bun staying WELL BELOW (at ~75% of) the wooden front doorway top lintel and shoulder width matching ONE wooden stool/chair width (~12%-14% of frame width)."
        ]
        if has_pet:
            foyer_clauses.append(
                "TWO-TIER FLOOR PET ENSEMBLE LOCK: Accompanying bipedal pet(s) stand upright on TWO short hind legs on the foreground/midground honey-oak floor planks "
                "occupying ONLY 11%-12% of vertical frame height with top of ears strictly below human knee level and below the round wooden shoe stool."
            )
        return " ".join(foyer_clauses)

    if set_id == "SET_HALLWAY":
        if has_human and has_pet:
            return (
                "AUTO SCALE-CAGE [DEEP LONG 8TH-FLOOR CORRIDOR — HARMONIOUS HUMAN & KNEE-HIGH PET SCALE, ZERO HALLWAY FURNITURE]: "
                "wide deep one-point perspective modern apartment hallway with clean unobstructed warm-beige porcelain tiles and recessed warm ceiling lights "
                "(STRICTLY ZERO wooden chair, ZERO stool, ZERO bench, and ZERO table anywhere in the corridor!); "
                "brushed-steel elevator alcove sits FAR AWAY at the distant back end while wooden apartment door '802' sits along the left wall; "
                "standing adults stand in mid-corridor depth at natural compact scale (~32%-36% of vertical 9:16 frame height, top of hair/head clearly BELOW Door 802 top wooden lintel), "
                "while the bipedal clay pet (@MuopCam / @CauVang) stands clearly in the open foreground on TWO short hind legs at full knee-to-mid-thigh height (~17%-20% of vertical 9:16 frame height, ~45%-50% of adult height — STRICTLY NEVER shrunk to tiny ankle/bug size, ZERO leash)."
            )
        return (
            "AUTO SCALE-CAGE [DEEP LONG CORRIDOR — ZERO HALLWAY FURNITURE & CONSISTENT DOOR-HEIGHT HUMANS]: "
            "deep perspective apartment corridor with clean unobstructed warm-beige porcelain floor tiles (STRICTLY ZERO wooden chair, ZERO stool, ZERO bench, or table anywhere in the hallway!), "
            "elevator far down the hall away from wooden door '802', and standing adults keeping top of head/hair clearly BELOW Door 802 top wooden frame."
        )

    if set_id in ("SET_BALCONY", "SET_SPA", "SET_NEIGHBOR", "SET_BATHROOM"):
        set_notes = {
            "SET_BALCONY": "8th-floor sunlit/moonlit apartment balcony with vertical steel railings, potted green plants, and terracotta breeze-block divider (compact bipedal pets well below railing mid-bar; yellow clay puppy ~20% taller than compact plump pear orange cat)",
            "SET_SPA": "bright pastel boutique pet spa salon with clean matte cream square ceramic floor tiles (STRICTLY ZERO wooden floor planks!), pastel-pink & oak grooming table, brushed stainless-steel herbal bubble bath tub, and open cream wooden towel shelf (Chair-fit human proportions; compact miniature clay pets)",
            "SET_NEIGHBOR": "narrow theatrical Unit 804 room featuring a cramped 2-meter faux-gold livestream backdrop wall hiding cluttered instant-noodle boxes and plain concrete walls behind (bipedal pets low on floor, zero realistic human faces)",
            "SET_BATHROOM": "compact clean cream-tiled modern apartment bathroom with white ceramic sink, mirror, and white toilet bowl (compact bipedal pets standing low on tiled floor below sink rim, chibi clay kid compact and stylized)",
        }
        return f"AUTO SCALE-CAGE [{set_id} LOCK]: {set_notes[set_id]}."

    if has_pet and not has_human:
        if len(present_codes) == 1 and lens_mm >= 50:
            if is_elevated or present_codes == ["XAM_DAI_CA"]:
                if is_post_vase_break or any(k in low for k in ("empty", "bare", "shattered", "no vase")):
                    return (
                        "AUTO SCALE-CAGE [SINGLE BALCONY-CORNER TV CONSOLE PERCH — EMPTY SHELF AFTER VASE SHATTERED]: "
                        "perched atop the ONLY low 3-bay 4-legged 140cm warm-oak TV console cabinet against the right cream wall "
                        "right between the closed black-framed glass balcony door on the left and the red terracotta breeze-block column on the right "
                        "with its wooden top surface 100% BARE AND EMPTY (STRICTLY NO celadon vase remaining on top, ZERO second foreground wooden table or counter, and STRICTLY NO small round wooden/bamboo stool anywhere in the room!). "
                        "MINIATURE HOUSECAT-TO-140CM-CONSOLE PROPORTION LOCK: the long 3-bay oak TV console is 140cm wide while perched clay cat (@XamDaiCa / @MuopCam) is a SMALL COMPACT HOUSECAT (~22-24cm tall) occupying ONLY 15%-18% of the TV console's horizontal length (width narrower than ONE single wooden cabinet door panel, height ONLY ~55% of cabinet height, leaving >70% of the long wooden tabletop open around the cat — STRICTLY NEVER a giant oversized cat filling half the cabinet!)."
                    )
                return (
                    "AUTO SCALE-CAGE [SINGLE BALCONY-CORNER TV CONSOLE PERCH]: perched atop the ONLY low 3-bay 4-legged 140cm warm-oak TV console cabinet against the right cream wall "
                    "right between the closed black-framed glass balcony door on the left and the red terracotta breeze-block column on the right beside the FULL-SIZED plump round-bellied crackle-glaze pale-green celadon money-jar vase (~26cm tall — EQUAL IN HEIGHT TO OR SLIGHTLY TALLER THAN the cat's head and wide enough to hold thick banknote bundles, NEVER a tiny teacup-sized vase); "
                    "MINIATURE HOUSECAT-TO-140CM-CONSOLE PROPORTION LOCK: each perched clay cat is a SMALL COMPACT HOUSECAT (~22-24cm tall) occupying ONLY 15%-18% of the 140cm TV console's horizontal length (width narrower than ONE single wooden cabinet door panel, height ONLY ~55% of cabinet height, leaving >65% of the long wooden tabletop open — STRICTLY NEVER a giant oversized cat!); clean open honey-oak floor planks in front with STRICTLY NO small round wooden/bamboo stool anywhere in the room!"
                )
            if set_id == "SET_KITCHEN":
                return (
                    "AUTO SCALE-CAGE [UNDER 75CM DINING TABLE]: on continuous warm honey-oak wooden floor planks (NO ceramic tiles), "
                    "top of pet's head and ears stays STRICTLY BELOW the 45cm wooden chair seat and reaches ONLY 38%-42% up the 75cm oak dining table legs."
                )
            return (
                "AUTO SCALE-CAGE [SOFA-CUSHION HORIZON LOCK — NO WOODEN STOOL]: "
                "continuous warm honey-oak wooden floor planks (NO ceramic tiles) with STRICTLY NO small round wooden or bamboo stool anywhere in front of the beige sofa; "
                "floor pet occupies ONLY 11%-14% of frame height with 100% of head and ear tips staying STRICTLY BELOW the 45cm beige fabric sofa seat cushion height and BELOW the 45cm oak TV console tabletop."
            )
        return (
            "AUTO SCALE-CAGE [WIDE PET ROOM LOCK — NO WOODEN STOOL]: continuous warm honey-oak wooden floor planks (NO ceramic tiles) with STRICTLY NO small round wooden or bamboo stool anywhere in the room; "
            "floor pet occupies ONLY 11%-14% of frame height with head/ears strictly BELOW the 45cm beige sofa seat cushion and BELOW the 45cm oak TV console tabletop."
        )

    clauses = [
        "AUTO SCALE-CAGE [CHAIR-FIT & FRIDGE-WIDTH PROPORTIONAL LOCK — NATURAL HARMONIOUS SMALL HUMAN SCALE, ZERO BLOATED HEADS]: "
        "wide full-room interior view on continuous warm honey-oak wooden floor planks (NO ceramic tiles) with STRICTLY NO small round wooden/bamboo stool in the living room; "
        "standing adults in mid-room depth occupy ONLY 23%-26% of vertical 9:16 image height (waist aligns with the 75cm oak dining tabletop, "
        "human hip/shoulder width matches ONE single wooden dining chair width ~12%-14% of frame width, human head width stays narrower than chair backrest, "
        "and top of hair/bun stays strictly BELOW ~78%-82% of the silver refrigerator top edge — STRICTLY NO giant bloated heads and NO tight portrait framing!)."
    ]
    if has_pet:
        clauses.append(
            "Accompanying house-pet occupies ONLY 11%-13% of vertical frame height, with top of pet's head/ears strictly at human knee / lower shin level "
            "(strictly below the 45cm dining chair seat / sofa seat cushion, NEVER reaching human waist)."
        )
    return " ".join(clauses)


CHAR_CAU_VANG_TUB_LABEL = (
    "the compact bipedal golden-yellow rural clay puppy puppet sitting CHEST-DEEP INSIDE the brushed stainless-steel herbal bubble bath tub "
    "(lower torso and legs 100% hidden and submerged beneath opaque matte-white clay foam bubbles and the solid metal tub rim — "
    "ONLY his broad rectangular square-jawed yellow clay head, cute COMPACT SHORT STUBBY SNOUT, single white lower snaggletooth, "
    "thick black clay eyebrows, floppy left ear and upright pointed right ear, red knitted wool vest shoulders/chest, beige cloth charm pouch around neck, "
    "and short front paws rise above the white foam bubbles; hand-sculpted chalky matte plasticine with subtle visible fingerprints and dry ochre-yellow pigment; "
    "STRICTLY NEVER standing on the floor, NEVER floating in front of the tub, and NEVER standing on top of the pink grooming table)"
)

CHAR_CAU_VANG_TUB_VIDEO_LABEL = (
    "golden-yellow matte plasticine clay puppy sitting chest-deep inside stainless bubble bath tub, square head, short snout, snaggletooth, red vest"
)


def expand_action_with_char_labels(
    action_text: str,
    present_codes: List[str],
    set_id: str,
    is_cau_in_tub: bool = False,
) -> str:
    cleaned = strip_offscreen_animal_mentions(action_text, present_codes)
    has_human = any(c in HUMAN_CODES for c in present_codes)
    low = cleaned.lower()
    table_occluded = (
        set_id == "SET_KITCHEN"
        and has_human
        and any(k in low for k in ("behind the 75cm oak dining table", "kitchen table shot", "tabletop"))
        and not any(k in low for k in ("floor", "beneath", "under"))
    )
    for handle, code in HANDLE_TO_CODE.items():
        if code in present_codes:
            if code == "CAU_VANG" and is_cau_in_tub:
                label = CHAR_CAU_VANG_TUB_LABEL
            else:
                label = CHAR_TABLE_OCCLUDED_LABELS.get(code, CHAR_CLEAN_LABELS[code]) if table_occluded else CHAR_CLEAN_LABELS[code]
            cleaned = re.sub(rf"{re.escape(handle)}'s\b", f"({label})'s", cleaned)
            cleaned = re.sub(rf"{re.escape(handle)}\b", label, cleaned)
    return cleaned


def compile_shot_prompts(
    shot: Dict[str, Any],
    roster_map: Dict[str, Dict[str, Any]],
    props_map: Dict[str, Dict[str, Any]],
    is_post_vase_break_override: Optional[bool] = None,
) -> Tuple[str, List[str]]:
    shot_id = shot["shot_id"]
    chars = shot["characters_left_to_right"]
    cam = shot["camera_3d"]
    light = shot["lighting"]
    lens_mm = int(cam.get("lens_mm", 35))
    set_id = shot.get("set_id") or ("SET_HALLWAY" if "hallway" in shot.get("room_zone", "") else shot["room_anchor_id"])
    present_codes = [c["id"].replace("char_", "").upper() for c in chars]

    subgroup_cam_mode = str(shot.get("subgroup_cam_mode") or "").upper()
    if not subgroup_cam_mode and bool(shot.get("subgroup_shot")):
        if not any(c in HUMAN_CODES for c in present_codes) and len(present_codes) >= 1:
            subgroup_cam_mode = "PET_FLOOR_CLOSEUP"
        elif set_id == "SET_KITCHEN" and any(c in HUMAN_CODES for c in present_codes):
            subgroup_cam_mode = "TABLETOP_WAIST_UP"
        elif any(c in HUMAN_CODES for c in present_codes):
            subgroup_cam_mode = "HUMAN_WAIST_UP"

    lens_desc = (
        "85mm tight miniature portrait prime lens, f/2.4 zoomed-in direct close-up framing"
        if subgroup_cam_mode
        else (
            "35mm wide miniature prime lens, f/4 natural depth of field keeping room architecture and furniture proportions crisp"
            if lens_mm == 35
            else "50mm miniature prime lens, f/2.8 tactile depth of field keeping nearby furniture legs as clear scale reference"
        )
    )

    raw_action = shot.get("raw_action_detail") or ""
    is_cau_in_tub = (
        set_id == "SET_SPA"
        and "CAU_VANG" in present_codes
        and (
            any(c["id"] == "char_cau_vang" and float((c.get("pos_3d") or [0, 0, 0])[1]) > 0.15 for c in chars)
            or bool(re.search(r"bubble\s*bath|foam\s*tub|stainless\s*(?:herbal\s*)?(?:bubble\s*)?tub|bồn\s*tắm", raw_action, re.I))
        )
    )
    has_vase_prop = any("binh_gom" in str(p).lower() for p in shot.get("active_prop_ids", []))
    if is_post_vase_break_override is not None:
        is_post_vase_break = bool(is_post_vase_break_override) and not has_vase_prop
    else:
        is_post_vase_break = bool(re.match(r"^ep0[2-9]|^ep1\d", shot_id, re.I)) and not has_vase_prop
    expanded_action = expand_action_with_char_labels(raw_action, present_codes, set_id, is_cau_in_tub=is_cau_in_tub)
    scale_cage = build_scale_cage(
        present_codes,
        set_id,
        raw_action,
        lens_mm,
        is_post_vase_break=is_post_vase_break,
        subgroup_cam_mode=subgroup_cam_mode,
    )

    ingredients_start: List[str] = [f"assets/room_anchors/{shot['room_anchor_id']}.png"]
    ingredients_end = list(ingredients_start)

    if len(chars) == 1:
        pos_labels = ["in the center"]
    elif len(chars) == 2:
        pos_labels = ["on the left", "on the right"]
    elif len(chars) == 3:
        pos_labels = ["on the left", "in the center", "on the right"]
    elif len(chars) == 4:
        pos_labels = ["on the left", "in the center-left", "in the center-right", "on the right"]
    elif len(chars) == 5:
        pos_labels = ["far left", "left", "center", "right", "far right"]
    else:
        pos_labels = ["far-left console", "left", "center-left", "center-right", "front-right", "far-right"]
    guide_clauses = []
    speaker_veo_clauses = []
    silent_veo_clauses = []

    expects_lying_dog = bool(re.search(r"pancake|belly-down|sprawling|lying\s+flat|sleeping|nằm\s+bẹp", raw_action, re.I))

    # Skill 03h: Deterministic Conversational 3/4 Eyeline Vector Inference (eliminates passport-photo front stares!)
    short_partner_noun = {
        "MUOP_CAM": "orange clay cat",
        "XAM_DAI_CA": "boxy grey clay cat",
        "CAU_VANG": "yellow clay puppy",
        "CUC_BOT": "clay baby",
        "BO_COI": "clay dad",
        "ME_VUONG": "clay mom",
        "BA_TRON": "clay grandma",
        "GA_NHON": "clay neighbor",
    }
    sp_idx_03h = next((i for i, c in enumerate(chars) if c.get("mouth_state") == "speaking"), None)

    def _infer_03h_target_idx(idx_cur: int) -> Optional[int]:
        if len(chars) < 2:
            return None
        if idx_cur == sp_idx_03h:
            dlg_low = str(chars[idx_cur].get("dialogue_vi") or "").lower()
            cue_pairs = [
                ("anh xám", "char_xam_dai_ca"),
                ("đại ca", "char_xam_dai_ca"),
                ("cục bột", "char_cuc_bot"),
                ("chó quê", "char_cau_vang"),
                ("cậu vàng", "char_cau_vang"),
                ("bác mướp", "char_muop_cam"),
                ("mướp", "char_muop_cam"),
                ("em vào", "char_me_vuong"),
                ("vợ ơi", "char_me_vuong"),
                ("hả con", "char_me_vuong"),
                ("mẹ nhớ", "char_ba_tron"),
                ("mẹ ơi", "char_ba_tron"),
            ]
            for kw_vi, tid in cue_pairs:
                if kw_vi in dlg_low:
                    found_j = next((j for j, c in enumerate(chars) if j != idx_cur and c["id"] == tid), None)
                    if found_j is not None:
                        return found_j
            best_j = None
            best_dist = 999
            for j, c in enumerate(chars):
                if j == idx_cur:
                    continue
                tier_pen = 3 if int(c.get("ensemble_tier") or 1) == 3 else 0
                d = abs(j - idx_cur) + tier_pen
                if d < best_dist:
                    best_dist = d
                    best_j = j
            return best_j
        if sp_idx_03h is not None:
            return sp_idx_03h
        return (len(chars) - 1) if idx_cur == 0 else 0

    eyeline_p1_clauses: List[str] = []
    eyeline_p2_by_idx: Dict[int, str] = {}
    shot_type_pre = (shot.get("camera_shot_type") or "").upper()
    if len(chars) >= 2 and shot_type_pre not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
        for i_c, c_cur in enumerate(chars):
            t_idx = _infer_03h_target_idx(i_c)
            if t_idx is None:
                continue
            code_cur = c_cur["id"].replace("char_", "").upper()
            code_tgt = chars[t_idx]["id"].replace("char_", "").upper()
            self_noun = short_partner_noun.get(code_cur, "clay character")
            tgt_noun = short_partner_noun.get(code_tgt, "partner")
            if code_tgt == "XAM_DAI_CA" and set_id == "SET_LIVING" and code_cur != "XAM_DAI_CA":
                dir_p1 = f"angled 3/4 screen-right tilting head up toward the {tgt_noun} on the oak TV shelf"
                dir_p2 = "angled 3/4 up-right"
            elif code_cur == "XAM_DAI_CA" and set_id == "SET_LIVING" and code_tgt != "XAM_DAI_CA":
                vase_shelf_phrase = (
                    "on the bare empty oak TV console top (STRICTLY NO celadon vase!)"
                    if is_post_vase_break
                    else "beside the celadon vase"
                )
                dir_p1 = f"perched high up on top of the right-wall low oak TV console shelf {vase_shelf_phrase} (STRICTLY up on the wooden TV cabinet top, NEVER down on the floor!), angled 3/4 screen-left looking down toward the {tgt_noun}"
                dir_p2 = "angled 3/4 down-left"
            elif i_c < t_idx:
                dir_p1 = f"angled 3/4 screen-right facing the {tgt_noun} with direct eye contact"
                dir_p2 = "angled 3/4 right"
            else:
                dir_p1 = f"angled 3/4 screen-left facing the {tgt_noun} with direct eye contact"
                dir_p2 = "angled 3/4 left"
            sealed_suffix = " with lips 100% closed sealed" if (sp_idx_03h is not None and i_c != sp_idx_03h) else ""
            eyeline_p1_clauses.append(f"the {self_noun} ({pos_labels[min(i_c, len(pos_labels) - 1)]}) is {dir_p1}{sealed_suffix}")
            eyeline_p2_by_idx[i_c] = dir_p2

    for idx, ch in enumerate(chars):
        slot = pos_labels[min(idx, len(pos_labels) - 1)]
        code = ch["id"].replace("char_", "").upper()
        cmeta = roster_map.get(ch["id"], {})
        height_cm = cmeta.get("height_cm", 75)
        clay_desc = cmeta.get("clay_surface_brief", CHAR_CLEAN_LABELS.get(code, "hand-sculpted matte plasticine clay puppet"))
        handle = ch["handle_pascal"]
        hex_code = ch["dummy_hex"]

        guide_clauses.append(
            f"replace dummy block {hex_code} {slot} with {handle} ({height_cm}cm {clay_desc}, expression '{ch['start_expr']}')"
        )
        if len(ingredients_start) < 6:
            ingredients_start.append(f"assets/characters/sheets/{code}.png")
        if len(ingredients_end) < 6:
            ingredients_end.append(f"assets/characters/sheets/{code}.png")

        clay_video_label = CLAY_VIDEO_CHAR_LABELS.get(code, "hand-sculpted chalky matte plasticine and wax-clay miniature character")
        if code == "CAU_VANG" and is_cau_in_tub:
            clay_video_label = CHAR_CAU_VANG_TUB_VIDEO_LABEL
        elif code == "CAU_VANG" and expects_lying_dog:
            clay_video_label = clay_video_label.replace(
                "STANDING UPRIGHT ON TWO SHORT HIND LEGS",
                "LYING COMPLETELY FLATTENED BELLY-DOWN PANCAKE-STYLE ON THE FLOOR",
            )
        clean_beat = sanitize_video_motion_text(ch.get("physical_acting_beat", ""), present_codes)

        short_bg = {
            "MUOP_CAM": "orange striped clay cat", "XAM_DAI_CA": "boxy grey clay cat",
            "CAU_VANG": ("yellow clay puppy in bubble tub" if is_cau_in_tub else "bipedal yellow clay puppy"), "CUC_BOT": "tiny yellow-onesie clay baby",
            "BO_COI": "tall clay dad in glasses", "ME_VUONG": "A-line clay mom in pink apron",
            "BA_TRON": "plump clay grandma in lavender shirt", "GA_NHON": "spiky-haired clay neighbor",
        }.get(code, "clay puppet")

        if ch["mouth_state"] == "speaking":
            fallback_tag, fallback_anchor = VOICE_LOCK_MAP.get(
                code, (f"@VOICE_{code}", "clear natural Northern Vietnamese cartoon voice, steady medium pitch, clear articulation")
            )
            raw_ing = str(cmeta.get("flow_voice_ingredient") or "").strip()
            v_tag = f"@{raw_ing.lstrip('@')}" if raw_ing else fallback_tag
            v_anchor = str(cmeta.get("immutable_vocal_anchor") or "").strip() or fallback_anchor
            clean_spoken_vi = clean_dialogue_onomatopoeia(ch["dialogue_vi"])
            ch["dialogue_vi"] = clean_spoken_vi
            raw_prosody = ch.get("vocal_prosody") or EXPR_TO_PROSODY.get(ch.get("start_expr", "neutral"), "sounding warm, natural, and lively")
            for bad_pat in BANNED_VOICE_BREAKING_TERMS:
                raw_prosody = re.sub(bad_pat, "animated", raw_prosody, flags=re.IGNORECASE)
            raw_prosody = re.sub(r"\bcondescending\b", "playful, bright", raw_prosody, flags=re.IGNORECASE)
            raw_prosody = re.sub(r"\bstartled,\s*urgent\b|\burgent,\s*startled\b", "surprised, steady-pitched", raw_prosody, flags=re.IGNORECASE)
            if len(raw_prosody) > 65:
                raw_prosody = raw_prosody[:62].rsplit(" ", 1)[0]
            sp_label = short_bg if len(chars) >= 3 else clay_video_label
            sp_eyeline = f", {eyeline_p2_by_idx[idx]}" if idx in eyeline_p2_by_idx else ""
            mouth_lock_full = "using subtle compact clay lip movements (small sculpted mouth opening, strictly NO wide gaping black mouth), "
            speaker_veo_clauses.append(
                f"{v_tag} ({sp_label} {slot}{sp_eyeline}): {clean_beat[:56]}, "
                f"{mouth_lock_full}"
                f"speaks clearly at a comfortable unhurried pace pronouncing every syllable distinctly in strictly consistent pure Hanoi Northern Vietnamese accent "
                f"with {v_anchor}, {raw_prosody}: \"{clean_spoken_vi}\"."
            )
        else:
            raw_act_low_chk = (shot.get("raw_action_detail") or "").lower()
            is_lower_paw_macro = (
                (shot.get("camera_shot_type") or "").upper() == "MACRO_INSERT"
                and any(k in raw_act_low_chk for k in ("paw", "foot", "step", "plank", "floor"))
                and not any(k in raw_act_low_chk for k in ("face", "head", "eyes", "snout", "beetle", "insect"))
            )
            if is_lower_paw_macro:
                silent_veo_clauses.append(
                    f"Macro {slot}: lock Frame-0 lower clay paws (no zoom out; keeps mouth tightly closed)."
                )
            else:
                ls_eyeline = f" ({eyeline_p2_by_idx[idx]})" if idx in eyeline_p2_by_idx and len(chars) <= 3 else ""
                silent_veo_clauses.append(
                    f"{slot} {short_bg}{ls_eyeline} keeps mouth tightly closed."
                )

    prop_descs = []
    raw_low = raw_action.lower()
    for pid in shot.get("active_prop_ids", []):
        pmeta = props_map.get(pid, {})
        pname = pmeta.get("name") or ""
        if not pname:
            continue
        # Only emit explicit visual prop clause when visibly featured in the shot action (prevents stray jewelry boxes or rubber ducks on floor!)
        if pid == "prop_binh_gom_quy_den_15cu" and ("vase" in raw_low or "celadon" in raw_low or "bình" in raw_low):
            prop_descs.append("compact squat plump round-bellied short-necked pale-green crackle-glaze celadon ceramic jar-vase")
        elif pid == "prop_dep_to_ong_hong" and ("slipper" in raw_low or "dép" in raw_low):
            prop_descs.append(pname)
        elif any(kw in raw_low for kw in ("bracelet", "jewelry", "banknotes", "duck ring", "vòng vịt", "vàng")):
            prop_descs.append(pname)
    prop_sentence = f" Key tactile prop in frame: {'; '.join(prop_descs)}." if prop_descs else ""

    style_header = (
        "Authentic physical stop-motion claymation miniature photographed on a real tabletop diorama film set "
        "(Aardman / Wallace & Gromit hand-sculpted plasticine and modeling wax: every human and pet puppet has visible subtle thumbprints, "
        "uneven hand-pressed matte clay facets, dry chalky pigment, sculpted clay seams, miniature wood and plaster diorama props, solid matte-black bead eyes on pets, "
        "NO text, NO subtitles, NO watermarks)."
    )
    shot_type_key = (shot.get("camera_shot_type") or "").upper()
    shot_type_clause = f" {CAMERA_SHOT_TYPE_DIRECTIVES[shot_type_key]}" if shot_type_key in CAMERA_SHOT_TYPE_DIRECTIVES else ""
    if set_id == "SET_SPA" and shot_type_key == "OTS_LOW":
        shot_type_clause = (
            " TWO-LEVEL SPA GROOMING-TABLE & BUBBLE-TUB CONVERSATIONAL FRAME (miniature scale-safe angle): "
            "camera placed at a clean 3/4 diagonal medium angle showing the elevated pastel-pink grooming table on the LEFT "
            "and the lower brushed stainless-steel herbal bubble bath tub on the RIGHT against pastel-pink & cream ceramic spa tiles "
            "(strictly NO giant blurred foreground head/shoulder filling the side of the frame — preserve crisp compact miniature clay puppet proportions!)."
        )
    elif is_post_vase_break and shot_type_key == "HIGH_ANGLE_PERCH":
        shot_type_clause = shot_type_clause.replace(
            "beside the compact short-necked celadon vase",
            "with its oak shelf top completely empty (NO vase)",
        )

    color_script_key = (shot.get("color_script_lighting") or "").upper()
    color_script_clause = f" {COLOR_SCRIPT_PRESETS[color_script_key]}" if color_script_key in COLOR_SCRIPT_PRESETS else ""

    fg_rep_str = str(light.get("foreground_repoussoir") or "")
    if set_id == "SET_KITCHEN" and "chair" not in fg_rep_str.lower():
        fg_rep_clause = f" Foreground repoussoir: {fg_rep_str}."
    elif set_id == "SET_HALLWAY":
        fg_rep_clause = (
            " Foreground lock: 100% empty open warm-beige ceramic corridor floor tiles across the entire bottom foreground "
            "(STRICTLY ZERO wooden chair, ZERO stool, ZERO bench, and ZERO furniture legs anywhere in the hallway!)."
        )
    elif set_id == "SET_BALCONY":
        fg_rep_clause = (
            " Foreground lock: 100% clean unobstructed outdoor grey balcony tiles in front of the black iron railing "
            "(STRICTLY ZERO coffee table, ZERO low table, ZERO sofa, ZERO wooden chair, ZERO pillow, and ZERO cushion on the balcony!)."
        )
    elif set_id == "SET_BATHROOM":
        fg_rep_clause = (
            " Foreground lock: 100% clean pastel-cream ceramic bathroom floor tiles beside the white porcelain toilet "
            "(STRICTLY ZERO wooden dining table, ZERO wooden chairs, ZERO kitchen cabinets, and ZERO living-room furniture!)."
        )
    elif set_id == "SET_LIVING":
        fg_rep_clause = (
            " Foreground lock: 100% clean unobstructed bare warm honey-oak hardwood planks across the entire center and bottom foreground "
            "(STRICTLY ZERO coffee table, ZERO low table, ZERO tea table, ZERO round wooden stool, ZERO pillow, ZERO cushion, ZERO rug, ZERO baby crib, and ZERO foreground dining table or chair legs!)."
        )
    else:
        fg_rep_clause = ""

    lighting_clause = (
        f"Motivated practical lighting: {light['primary_source']} contrasting against {light['secondary_source']}, "
        f"plus {light['rim_light']}.{fg_rep_clause}"
    )

    if set_id in ("SET_SPA", "SET_HALLWAY", "SET_BATHROOM"):
        if set_id == "SET_SPA":
            tile_phrase = "matte cream ceramic square spa floor tiles"
        elif set_id == "SET_BATHROOM":
            tile_phrase = "pastel-cream ceramic bathroom floor tiles"
        else:
            tile_phrase = "clean warm-beige porcelain corridor floor tiles"
        def _sanitize_tile_floor(txt: str) -> str:
            for pat in (
                r"medium-rich sunlit honey-oak planks",
                r"medium-rich honey-oak floor planks",
                r"honey-oak wooden floor planks",
                r"honey-oak floor planks",
                r"floor-plank grain",
            ):
                txt = re.sub(pat, tile_phrase, txt, flags=re.IGNORECASE)
            return txt
        shot_type_clause = _sanitize_tile_floor(shot_type_clause)
        color_script_clause = _sanitize_tile_floor(color_script_clause)
        lighting_clause = _sanitize_tile_floor(lighting_clause)

    if "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes:
        if is_cau_in_tub:
            scale_cage += (
                " SPA TABLE-VS-TUB VERTICAL SCALE LOCK: plump orange cat @MuopCam stands elevated on top of the pastel-pink grooming table on the LEFT "
                "while golden puppy @CauVang sits CHEST-DEEP INSIDE the lower brushed stainless-steel herbal bubble bath tub on the RIGHT "
                "(legs & lower belly 100% submerged behind the opaque metal tub rim and white clay foam bubbles); "
                "because @MuopCam stands up on the higher grooming table closer to camera while @CauVang sits down inside the deeper lower tub, "
                "@CauVang's head MUST stay compact and visibly LOWER than @MuopCam's head "
                "(strictly matching @REF_MUOP_CAM vs @REF_CAU_VANG ~1:1 puppet head scale — NEVER giant, NEVER towering over @MuopCam, "
                "NEVER floating in front of the tub, NEVER standing on the floor or grooming table!)."
            )
        else:
            scale_cage += (
                " CANONICAL PET SCALE LOCK (EXACT DOORWAY SH09/SH10 RATIO): golden-yellow bipedal clay puppy stands ONLY SLIGHTLY (~8%-12%) taller "
                "than the plump inverted-pear orange tabby clay cat on the same floor plane (cat's forehead reaches right up to the puppy's eye/cheek level — strictly NEVER tower 30%+ over the cat!)."
            )
    has_tier3_bg = any(c.get("ensemble_tier") == 3 for c in chars)
    tv_vase_note = (
        "TV cabinet stays strictly flush against the right wall with its top surface 100% EMPTY and ZERO vase"
        if is_post_vase_break
        else "TV cabinet stays strictly flush against the right wall with the celadon vase"
    )
    if set_id == "SET_LIVING" and not subgroup_cam_mode:
        scale_cage += (
            " STRICT CANONICAL LIVING-ROOM FLOOR LOCK: 100% clean unobstructed bare warm honey-oak hardwood planks across the entire center and foreground floor matching @REF_SET_LIVING_V2 "
            "(STRICTLY ZERO coffee table, ZERO low table, ZERO tea table, ZERO round stool, ZERO pillow, ZERO cushion, ZERO rug, ZERO baby crib, and ZERO foreground dining table or chair legs; "
            f"beige sofa strictly parallel to LEFT wall facing RIGHT; oak TV cabinet flush at back-right between balcony glass door and terracotta breeze-block divider; {tv_vase_note})."
        )

    has_human_present = any(c in HUMAN_CODES for c in present_codes)

    if (subgroup_cam_mode or "").upper() == "PET_TABLE_EDGE_PUSH":
        if "XAM_DAI_CA" in present_codes and "MUOP_CAM" not in present_codes:
            eyeline_nb_sentence = (
                " ACTION EYELINE LOCK: boxy blue-grey clay cat @XamDaiCa looks sharply down at the tiny gleaming gold-plated skull-shaped screw he is exposing in the white porridge with his chubby grey clay paw."
            )
        else:
            eyeline_nb_sentence = (
                " ACTION EYELINE LOCK: the orange clay cat standing on the wooden chair seat faces screen-left looking straight at the small dark ceramic braised beef bowl he is pushing across the tabletop, "
                "while the upright yellow clay puppy on the floor on the right looks up screen-left at the orange cat in wide-eyed panic."
            )
    elif (subgroup_cam_mode or "").upper() == "MACRO_TABLETOP_SCREW":
        eyeline_nb_sentence = ""
    else:
        eyeline_nb_sentence = (
            f" CONVERSATIONAL 3/4 EYELINE LOCK: {'; '.join(eyeline_p1_clauses)} (characters engage each other cinematically in 3/4 profile rather than staring blankly straight at the camera lens)."
            if eyeline_p1_clauses
            else ""
        )

    # Skill 03i: 3-Layer Miniature Diorama Depth & Foreground Repoussoir
    depth_3layer_clause = ""
    if shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
        if set_id == "SET_LIVING":
            depth_3layer_clause = (
                " 3-LAYER DIORAMA DEPTH: clean open warm honey-oak hardwood floor planks in the immediate foreground "
                "(STRICTLY ZERO blurred foreground chair back or stray table corner blocking the bottom corners!) "
                "framing the razor-sharp mid-room clay cast, receding deep to the balcony glass and perpendicular terracotta breeze-block partition in the background "
                "(strictly NO giant blurred character shoulders)."
            )
        elif set_id == "SET_KITCHEN":
            depth_3layer_clause = (
                " 3-LAYER DIORAMA DEPTH: subtle softly-defocused outer 10% foreground corner edge of the terracotta partition "
                "framing the razor-sharp mid-room clay cast around the oak dining table, receding deep to the tiled kitchen backsplash and warm pendant depth."
            )
        else:
            depth_floor_lbl = (
                "matte cream ceramic square spa floor tiles"
                if set_id == "SET_SPA"
                else "clean unobstructed warm-beige porcelain corridor floor tiles (ZERO chair or furniture in bottom corners)"
                if set_id == "SET_HALLWAY"
                else "foreground floor-plank grain"
            )
            depth_3layer_clause = (
                f" 3-LAYER DIORAMA DEPTH: crisp 3-plane miniature tabletop depth from {depth_floor_lbl} "
                "through razor-sharp mid-room clay cast to deep recessed background walls with soft practical light falloff."
            )

    shelf_vase_suffix = (
        "with the wooden TV cabinet top surface completely bare and empty (STRICTLY NO celadon vase!)"
        if is_post_vase_break
        else "beside the short-necked pale-green celadon vase"
    )
    shelf_cat_lock = ""
    if "XAM_DAI_CA" in present_codes and set_id == "SET_LIVING" and len(chars) >= 2 and shot_type_key != "HIGH_ANGLE_PERCH":
        shelf_cat_lock = (
            f" TV CONSOLE ARCHITECTURAL SANDWICH LOCK [02d]: there is STRICTLY ONLY ONE low warm-oak TV console cabinet in the entire room — "
            f"positioned DEEP IN THE BACK-RIGHT CORNER flush against the right wall STRICTLY BETWEEN the black-framed glass balcony door (behind/left) "
            f"and the perpendicular red terracotta breeze-block divider (in front/right), matching @REF_SET_LIVING_V2; "
            f"boxy blue-grey clay cat @XamDaiCa MUST sit perched compactly ON TOP OF that deep back-right oak TV console BEHIND the terracotta breeze-block divider {shelf_vase_suffix} "
            f"(STRICTLY NEVER slide the oak TV console or @XamDaiCa forward in front of the terracotta breeze-block divider into the right foreground, NEVER put him on the floor, and STRICTLY ZERO second cabinet!)."
        )
    elif "XAM_DAI_CA" in present_codes and set_id == "SET_KITCHEN" and len(chars) >= 5:
        shelf_cat_lock = (
            " LEFT CONSOLE PERCH LOCK: boxy blue-grey clay cat @XamDaiCa sits perched cleanly ON TOP OF the low warm-oak TV console cabinet on the far left right beside the red terracotta breeze-block divider (STRICTLY perched on that left oak console top, NEVER down on the kitchen floor and NEVER on the dining table!)."
        )
    seated_grandma_lock = (
        " SEATED GRANDMA FULL-LENGTH GROUNDED LEGS LOCK: @BaTron sits comfortably on the left wooden dining chair behind the oak dining table with natural full-length adult seated lower legs in long black trousers extending all the way down beneath the table so BOTH flat brown sandals rest firmly flat on the honey-oak floor planks (strictly NO short stubby toddler legs dangling mid-air above the floor!)."
        if ("BA_TRON" in present_codes and set_id == "SET_KITCHEN" and subgroup_cam_mode != "TABLETOP_WAIST_UP" and shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"))
        else ""
    )

    subgroup_isolation_lock = ""
    if bool(shot.get("subgroup_shot")):
        present_handles = ", ".join(c["handle_pascal"] for c in chars)
        absent_clauses: List[str] = []
        if not any(c in PET_CODES for c in present_codes):
            absent_clauses.append("ZERO cats and ZERO dogs on the floor")
        else:
            if "MUOP_CAM" not in present_codes:
                absent_clauses.append("NO orange cat")
            if "CAU_VANG" not in present_codes:
                absent_clauses.append("NO yellow puppy")
            if "XAM_DAI_CA" not in present_codes:
                absent_clauses.append("NO grey cat")
        if not any(c in HUMAN_CODES for c in present_codes):
            absent_clauses.append("ZERO humans and ZERO baby highchair")
        else:
            if "BA_TRON" not in present_codes:
                absent_clauses.append("NO grandmother")
            if "CUC_BOT" not in present_codes:
                absent_clauses.append("NO baby and NO yellow baby highchair")
            if "ME_VUONG" not in present_codes:
                absent_clauses.append("NO young mom")
            if "BO_COI" not in present_codes:
                absent_clauses.append("NO dad in glasses")
            if "GA_NHON" not in present_codes:
                absent_clauses.append("NO spiky-haired neighbor")
        absent_str = "; ".join(absent_clauses)
        subgroup_isolation_lock = (
            f" STRICT SUB-GROUP SHOT/REVERSE-SHOT CAST LOCK: ONLY {present_handles} appear in this closer conversational camera angle "
            f"(strictly {absent_str} anywhere in frame!)."
        )

    def _compose_nb_prompt(action_text: str) -> str:
        exp_act = expand_action_with_char_labels(action_text, present_codes, set_id, is_cau_in_tub=is_cau_in_tub)
        raw_p = (
            f"{style_header} {lens_desc}.{shot_type_clause} {exp_act}{shelf_cat_lock}{seated_grandma_lock}{subgroup_isolation_lock}{prop_sentence}{eyeline_nb_sentence}{depth_3layer_clause} "
            f"{scale_cage}{color_script_clause} {lighting_clause} All characters in this resting start frame have relaxed closed mouths."
        )
        if has_human_present and not subgroup_cam_mode and not bool(shot.get("subgroup_shot")) and shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
            raw_p = re.sub(
                r"\b(close-up|medium-wide|medium-full|upper body from waist up)\b",
                "full-room interior view",
                raw_p,
                flags=re.IGNORECASE,
            )
        if "CAU_VANG" in present_codes and len(present_codes) >= 2:
            raw_p = re.sub(r"\b(winged|wing-cases|wings|feathers)\b", "buzzing", raw_p, flags=re.IGNORECASE)
        return strip_cm_and_metaphors_for_visual(raw_p)

    start_prompt = _compose_nb_prompt(raw_action)
    raw_action_end = (shot.get("raw_action_detail_end") or "").strip()
    end_prompt = _compose_nb_prompt(raw_action_end) if raw_action_end else start_prompt
    guide_prompt = strip_cm_and_metaphors_for_visual(f"{start_prompt} 3D guide mapping: {'; '.join(guide_clauses)}.")

    solo_video_clause = (
        "SOLO FRAME (one clay puppet only, empty corners). "
        if len(chars) == 1
        else ""
    )
    cam_motion = cam["camera_motion"]
    strict_cam_lock = (
        "100% locked static tripod camera (no zoom, pan, dolly, crop, or enlarging)"
        if (cam_motion == "locked_static_wes_anderson" or shot_type_key == "MACRO_INSERT")
        else CAMERA_MOTION_PHRASES[cam_motion]
    )
    pet_video_scale_lock = ""
    if "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes:
        if is_cau_in_tub:
            pet_video_scale_lock = (
                "PET SCALE LOCK: orange cat stays compact on pink grooming table at exact Frame-0 size; "
                "yellow puppy stays submerged chest-deep inside stainless bubble bath tub with head compact and lower than cat at exact Frame-0 size and spot. "
            )
        elif expects_lying_dog:
            _raw_act_low_v = (raw_action or "").lower()
            _has_bills_v = any(k in _raw_act_low_v for k in ("banknote", "500k", "bills"))
            _dog_lie_desc = (
                "puppy stays belly-down over banknotes"
                if _has_bills_v
                else "puppy stays curled resting on his spot in exact Frame-0 posture and size"
            )
            pet_video_scale_lock = (
                f"PET SCALE LOCK: {_dog_lie_desc}; orange cat stays upright on two short legs at exact Frame-0 size and spot. "
            )
        else:
            pet_video_scale_lock = (
                "PET SCALE LOCK: orange cat stays compact and shorter than yellow puppy on two short hind legs at exact Frame-0 sizes and spots. "
            )
    elif "MUOP_CAM" in present_codes:
        pet_video_scale_lock = (
            "PET SCALE LOCK: orange cat stays upright on two short legs at compact Frame-0 size and spot (no stretching, no walking closer). "
        )

    is_night_shot = ("night" in (shot.get("room_zone") or "").lower()) or ("MIDNIGHT" in color_script_key)
    has_hot_steaming_food = (
        set_id == "SET_KITCHEN"
        and bool(re.search(r"\b(porridge|cháo|hot\s+soup|steaming|boiling|bò\s+kho)\b", raw_action, re.I))
        and not bool(re.search(r"\b(kibble|pellets|dry\s+brown|pet\s+bowl|hạt)\b", raw_action, re.I))
    )
    if has_hot_steaming_food:
        disney_motion_clause = (
            "CADENCE & DEPTH: 12fps on twos, feet glued to Frame-0 spots; faint warm steam drifts above hot soup and listeners blink naturally. "
        )
    elif set_id == "SET_KITCHEN":
        disney_motion_clause = (
            "CADENCE & DEPTH: 12fps on twos, feet glued to Frame-0 spots; room-temperature dry pet kibble bowl with STRICTLY ZERO steam, ZERO smoke, and ZERO vapor rising from any bowl, listeners blink naturally. "
        )
    elif set_id == "SET_LIVING" and not is_night_shot:
        disney_motion_clause = (
            "CADENCE & DEPTH: 12fps on twos, feet glued to Frame-0 spots; faint balcony leaf breeze in background and staggered listener blinks. "
        )
    else:
        disney_motion_clause = (
            "CADENCE & DEPTH: 12fps on twos (step-frame tactile clay, zero fluid CGI), feet glued to Frame-0 spots; subtle breathing and blinks. "
        )

    concrete_motion_raw = sanitize_video_motion_text(str(shot.get("raw_motion_detail") or "").strip(), present_codes)
    if sp_idx_03h is not None:
        sp_code_act = chars[sp_idx_03h]["id"].replace("char_", "").upper()
        sp_noun_act = short_partner_noun.get(sp_code_act, "speaker")
        if len(concrete_motion_raw) > 95:
            concrete_motion_raw = concrete_motion_raw[:92].rsplit(" ", 1)[0]
        if concrete_motion_raw:
            concrete_action_clause = (
                f"ACTION: ONLY the {sp_noun_act} moves and speaks ({concrete_motion_raw}); "
                f"all other characters stay still with lips sealed. "
            )
        else:
            concrete_action_clause = f"ACTION: ONLY the {sp_noun_act} speaks; all other characters stay still with lips sealed. "
    else:
        if len(concrete_motion_raw) > 130:
            concrete_motion_raw = concrete_motion_raw[:127].rsplit(" ", 1)[0]
        concrete_action_clause = f"ACTION: {concrete_motion_raw}. " if concrete_motion_raw else ""

    color_lock_clause = (
        "FIXED-STATE UNIFORM COLOR & SATURATION LOCK: match Frame-0 night shadows and 3200K warm doorway light. "
        if is_night_shot
        else (
            "FIXED-STATE UNIFORM COLOR & SATURATION LOCK: match Frame-0 warm pastel spa daylight and matte cream ceramic tile tone. "
            if set_id == "SET_SPA"
            else "FIXED-STATE UNIFORM COLOR & SATURATION LOCK: match Frame-0 warm daylight and honey-oak floor tone. "
        )
    )
    veo_parts = []
    if speaker_veo_clauses:
        veo_parts.append(" ".join(speaker_veo_clauses))
    if silent_veo_clauses:
        veo_parts.append(f"Silent cast listens silently with lips sealed: {' '.join(silent_veo_clauses)}")
    ordered_veo_block = " ".join(veo_parts)

    veo_prompt = (
        f"STRICT START-FRAME & SCALE LOCK: pixel-locked 1:1 Frame 0 clay photo with {strict_cam_lock}, 1-take uncut (lock layout and heights to Frame 0, zero clones). "
        f"Dry chalky matte plasticine clay with visible thumbprints and facets, ZERO photorealism. "
        f"{concrete_action_clause}{solo_video_clause}{pet_video_scale_lock}"
        f"{color_lock_clause}{disney_motion_clause}{ordered_veo_block} "
        f"Clean dry indoor room acoustics, strictly NO background music, NO singing, NO subtitles."
    )
    if "CAU_VANG" in present_codes and len(present_codes) >= 2:
        veo_prompt = re.sub(r"\b(winged|wing-cases|wings|feathers)\b", "buzzing", veo_prompt, flags=re.IGNORECASE)
    if len(veo_prompt) > 1835:
        veo_prompt = veo_prompt.replace(
            "using subtle compact clay lip movements (small sculpted mouth opening, strictly NO wide gaping black mouth), ",
            "with small subtle clay lip movements, ",
        )
    if len(veo_prompt) > 1835:
        veo_prompt = veo_prompt.replace(
            "pixel-locked 1:1 Frame 0 clay photo with 100% locked static tripod camera (no zoom, pan, dolly, crop, or enlarging), 1-take uncut (lock layout and character sizes). ",
            "pixel-locked 1:1 Frame 0 clay photo, locked static tripod camera (no zoom, pan, crop, or enlarging), 1-take uncut. ",
        )
    if len(veo_prompt) > 1835:
        veo_prompt = veo_prompt.replace(
            "Dry chalky matte plasticine clay with visible thumbprints and facets, ZERO photorealism. ",
            "Dry matte plasticine clay with thumbprints, ZERO photorealism. ",
        )

    shot["prompts"] = {
        "nano_banana_start_prompt": start_prompt,
        "nano_banana_end_prompt": end_prompt,
        "nano_banana_3d_guide_prompt": guide_prompt,
        "veo_movement_prompt": veo_prompt,
        "ingredients_start": ingredients_start,
        "ingredients_end": ingredients_end,
    }

    violations: List[str] = []
    combined_text = f"{start_prompt} {end_prompt} {veo_prompt}".lower()
    for banned in BANNED_PROMPT_TERMS:
        if re.search(banned, combined_text):
            violations.append(f"[{shot_id}] Contains banned abstract term matching '{banned}'")

    # Anti-Realism & Anti-Text-Burn Video Linter Checks
    if "strict start-frame & scale lock" not in veo_prompt.lower() or "zero photorealism" not in veo_prompt.lower():
        violations.append(f"[{shot_id}] Video prompt missing mandatory STRICT START-FRAME & SCALE LOCK / ZERO photorealism guard")
    veo_without_quotes = re.sub(r'"[^"]*"', '""', veo_prompt)
    start_without_quotes = re.sub(r"'[^']*'|\"[^\"]*\"", '""', start_prompt)
    if re.search(r"\b\d+\s*cm\b", start_without_quotes + " " + veo_without_quotes, flags=re.IGNORECASE):
        violations.append(f"[{shot_id}] Visual prompt contains metric measurement ('cm') that risks burned-in floor text")
    if "1:3" in veo_without_quotes:
        violations.append(f"[{shot_id}] Video prompt contains '1:3' ratio string")
    if re.search(r"\b(pumpkin|tangerine|shoebox|garlic|pebbles?|durian)\b", start_without_quotes + " " + veo_without_quotes, flags=re.IGNORECASE):
        violations.append(f"[{shot_id}] Visual prompt contains dialogue metaphor noun ('pumpkin/shoebox/garlic/pebble')!")
    for raw_handle in HANDLE_TO_CODE:
        if raw_handle in veo_without_quotes:
            violations.append(f"[{shot_id}] Video prompt contains unexpanded handle '{raw_handle}' instead of full clay caricature lock")

    # Ported from doi-thuong-veo-studio validate_flow_package.py & audit_v2_gate.py:
    has_human_in_shot = any(c in HUMAN_CODES for c in present_codes)
    if has_human_in_shot and not bool(shot.get("subgroup_cam_mode")) and not bool(shot.get("subgroup_shot")) and shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
        if re.search(r"\b(close-up|medium-wide|medium-full|upper body from waist up)\b", start_prompt, flags=re.IGNORECASE):
            violations.append(f"[{shot_id}] Human shot contains close/medium/waist-up framing keyword that bloats human scale!")
    if "MUOP_CAM" in present_codes:
        if re.search(r"\b(kneads|lies sprawled|lies sulking|lounges|hunter crouch)\b", combined_text, flags=re.IGNORECASE):
            violations.append(f"[{shot_id}] MUOP_CAM shot contains 4-legged cat pose verb causing inconsistent pet silhouette!")
        if re.search(r"\b(?:perk|perks|perking|stretch|stretches|stretching)\b[^.]{0,35}\bears\b", veo_without_quotes, flags=re.IGNORECASE):
            violations.append(f"[{shot_id}] MUOP_CAM video prompt contains ear-stretching verb ('perk/stretch ears') causing fennec-fox ear morph!")
    if "CAU_VANG" in present_codes and len(present_codes) >= 2:
        non_airplane = re.sub(r"airplane-wing", "short-horizontal", start_without_quotes + " " + veo_without_quotes, flags=re.IGNORECASE)
        if re.search(r"\b(winged|wing-cases|wings|feathers)\b", non_airplane, flags=re.IGNORECASE):
            violations.append(f"[{shot_id}] Multi-character CAU_VANG visual prompt contains 'wing/winged' keyword risking cross-entity angel-wing bleed!")

    tpd = shot.get("three_physical_details")
    if tpd is not None:
        for req_key in ("env_pressure", "body_micro_action", "object_gaze_anchor"):
            if not str(tpd.get(req_key, "")).strip():
                violations.append(f"[{shot_id}] Missing Three Physical Details field '{req_key}'")

    if len(ingredients_start) > 6 or len(ingredients_end) > 6:
        violations.append(f"[{shot_id}] Exceeds Nano Banana Pro 6-ingredient optimal ceiling")

    silent_chars = [c for c in chars if c["mouth_state"] == "closed_silent"]
    if silent_chars and veo_prompt.count("keeps mouth tightly closed") < len(silent_chars):
        violations.append(f"[{shot_id}] Missing mandatory 'keeps mouth tightly closed' lock for silent characters")

    # Universal 4-Layer `ep_01_short` Voice Lock Gate (applies to ALL series!)
    speaking_chars = [c for c in chars if c["mouth_state"] == "speaking"]
    if len(speaking_chars) > 1:
        violations.append(f"[{shot_id}] Violates Layer 2 ('One Speaker per Clip'): found {len(speaking_chars)} speaking characters!")
    if len(speaking_chars) == 1:
        sp_ch = speaking_chars[0]
        sp_code = sp_ch["id"].replace("char_", "").upper()
        sp_meta = roster_map.get(sp_ch["id"], {})
        expected_anchor = str(sp_meta.get("immutable_vocal_anchor") or VOICE_LOCK_MAP.get(sp_code, ("", ""))[1]).strip()
        if expected_anchor and expected_anchor.lower() not in veo_without_quotes.lower():
            violations.append(f"[{shot_id}] Violates Layer 3: missing verbatim immutable_vocal_anchor for {sp_code}!")
        if "comfortable unhurried pace pronouncing every syllable distinctly" not in veo_without_quotes.lower():
            violations.append(f"[{shot_id}] Violates Layer 3: missing 'comfortable unhurried pace pronouncing every syllable distinctly' articulation lock!")
        if "strictly consistent pure hanoi northern vietnamese accent" not in veo_without_quotes.lower():
            violations.append(f"[{shot_id}] Violates Layer 3: missing 'strictly consistent pure Hanoi Northern Vietnamese accent' phonology lock!")
        # Strip the character's own immutable_vocal_anchor before checking banned pitch-warping adjectives
        veo_minus_anchor = veo_without_quotes.replace(expected_anchor, "") if expected_anchor else veo_without_quotes
        bad_voice_m = BANNED_VOICE_BREAKING_RE.search(veo_minus_anchor)
        if bad_voice_m:
            violations.append(f"[{shot_id}] Violates Layer 3: contains voice-breaking term '{bad_voice_m.group(0)}'!")
        if silent_chars and "listens silently with lips sealed" not in veo_without_quotes.lower():
            violations.append(f"[{shot_id}] Violates Layer 2: missing 'listens silently with lips sealed' for non-speaking characters!")
    if "fixed-state uniform color & saturation lock" not in veo_without_quotes.lower():
        violations.append(f"[{shot_id}] Missing 'FIXED-STATE UNIFORM COLOR & SATURATION LOCK' in video prompt!")
    if "clean dry indoor room acoustics" not in veo_without_quotes.lower() or "no background music" not in veo_without_quotes.lower():
        violations.append(f"[{shot_id}] Violates Layer 4: missing 'Clean dry indoor room acoustics, strictly NO background music' lock!")

    if "3200k" not in combined_text and "3800k" not in combined_text and "k " not in combined_text:
        violations.append(f"[{shot_id}] Lighting lacks explicit Kelvin color temperature contrast")

    # Skill 03g: Stop-Motion Prompt Compressor & Anti-Slop Linter
    conflict_m = re.search(r"\b(glossy|pixar|squash-and-stretch)\b", veo_without_quotes, flags=re.IGNORECASE)
    if conflict_m:
        violations.append(f"[{shot_id}] [03g-CONFLICT] Video prompt contains CGI/Disney conflict token '{conflict_m.group(0)}'")
    if "on twos" not in veo_without_quotes.lower() and "12fps" not in veo_without_quotes.lower():
        violations.append(f"[{shot_id}] [03g-CADENCE] Video prompt missing 'on twos' / '12fps' stop-motion cadence")
    if len(veo_prompt) > 1850:
        violations.append(f"[{shot_id}] [03g-BLOAT] Video prompt too long ({len(veo_prompt)} chars > 1850 ceiling)")

    # Skill 03h: Conversational 3/4 Eyeline Vector & Visible Speaker Face Gate
    if len(chars) >= 2 and len(speaking_chars) == 1 and shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
        if "angled 3/4" not in start_prompt.lower() or "angled 3/4" not in veo_without_quotes.lower():
            violations.append(f"[{shot_id}] [03h-EYELINE-LOCK] Multi-character dialogue shot missing explicit 'angled 3/4' conversational eyeline vector!")
        if re.search(r"\b(?:staring|looking|facing)\s+straight\s+(?:at|into)\s+(?:the\s+)?(?:camera|lens)\b", start_without_quotes + " " + veo_without_quotes, flags=re.IGNORECASE):
            violations.append(f"[{shot_id}] [03h-EYELINE-LOCK] Dialogue shot instructs character to stare straight into the camera lens!")
    if len(speaking_chars) == 1 and shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
        # Strip explicit negative prohibitions ("NEVER ... from behind") before checking positive rear-head staging
        pos_raw_action = re.sub(r"\b(?:never|strictly\s+no|not)\b[^.;,)]*", "", raw_action, flags=re.IGNORECASE)
        if re.search(r"\b(?:3/4\s+back-(?:right|left)|back\s+to\s+(?:the\s+)?camera|turned\s+away\s+from\s+(?:the\s+)?camera|from\s+behind)\b", pos_raw_action, flags=re.IGNORECASE):
            violations.append(
                f"[{shot_id}] [03h-SPEAKER-FACE-VISIBLE] Speaking character is staged facing away from camera (causes Veo face-spin hallucination); use open 3/4 front-left/front-right profile!"
            )

    return shot_id, violations


def compile_single_episode(series_slug: str, episode_id: str, cfg: Dict[str, Any]) -> bool:
    sdir = get_series_dir(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"

    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    roster_path = sdir / "assets" / "characters" / "character_roster.json"
    props_path = sdir / "assets" / "props" / "hero_props.json"

    roster_map = (
        {c["id"]: c for c in json.loads(roster_path.read_text(encoding="utf-8")).get("characters", [])}
        if roster_path.exists()
        else {}
    )
    props_map = (
        {p["prop_id"]: p for p in json.loads(props_path.read_text(encoding="utf-8")).get("props", [])}
        if props_path.exists()
        else {}
    )

    workers = int(cfg["concurrency"].get("vision_qc_async_workers", 6))
    all_errors: List[str] = []
    # Track celadon vase shatter causally across the episode: intact in ep01a & pre-shatter ep01b, broken post-shatter & ep02..ep10b
    vase_broken = bool(re.match(r"^ep0[2-9]|^ep1\d", episode_id, re.I))
    shot_tasks = []
    for s in sb["shots"]:
        low_ra = (s.get("raw_action_detail") or "").lower()
        if any(k in low_ra for k in ("shattered", "vỡ tan", "broken ceramic", "broken green vase")):
            vase_broken = True
        shot_tasks.append((s, vase_broken))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda pair: compile_shot_prompts(pair[0], roster_map, props_map, is_post_vase_break_override=pair[1]), shot_tasks))

    for sid, errs in results:
        if errs:
            all_errors.extend(errs)
        else:
            update_pipeline_gate(
                series_slug,
                episode_id,
                shot_id=sid,
                shot_gate="DRAMATURGY_AUDIT_PASS",
                new_status="DRAMATURGY_AUDIT_PASS",
            )

    # Skill 01d: Script Beat-Deduplication & Anti-Spoiler Twist Gate (Gate 1B)
    vi_stop = {
        "của", "và", "là", "cái", "này", "kia", "đó", "nào", "nhé", "nhá", "ơi", "mà", "thì",
        "rồi", "đã", "đang", "sẽ", "không", "chứ", "đâu", "sao", "cho", "với", "tôi", "con", "mẹ",
        "bác", "anh", "em", "ông", "bà", "nó", "ra", "vào", "lên", "xuống", "lại", "nữa", "thế",
    }
    by_scene: Dict[str, List[Tuple[str, set]]] = {}
    for sh in sb.get("shots", []):
        sp = next((c for c in sh.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking" and c.get("dialogue_vi")), None)
        if not sp:
            continue
        toks = {w for w in re.findall(r"[a-zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ0-9]+", sp["dialogue_vi"].lower()) if len(w) >= 2 and w not in vi_stop}
        by_scene.setdefault(str(sh.get("scene_id") or "sc00"), []).append((sh["shot_id"], toks))
    for sc_id, items in by_scene.items():
        for i in range(len(items)):
            sid_i, ti = items[i]
            if len(ti) < 6:
                continue
            for j in range(i + 1, min(len(items), i + 6)):
                sid_j, tj = items[j]
                if len(tj) < 6:
                    continue
                shared = ti & tj
                ratio = len(shared) / float(max(1, min(len(ti), len(tj))))
                if len(shared) >= 5 and ratio >= 0.35:
                    all_errors.append(
                        f"[{sid_i}] [01d-SPOILER-REDUNDANCY] Dialogue overlaps heavily with later reveal in {sid_j} (shared={sorted(shared)}, ratio={ratio:.2f})"
                    )

    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    if all_errors:
        console.print(f"[bold red]✘ GATE 2 FAILED ({len(all_errors)} violation(s)) for {series_slug}/{episode_id}:[/bold red]")
        for e in all_errors[:15]:
            console.print(f"  - {e}")
        return False

    update_pipeline_gate(series_slug, episode_id, episode_gate="DRAMATURGY_AUDIT_PASS")
    console.print(
        f"[bold green]✔ GATE 2 PASSED (DRAMATURGY_AUDIT_PASS) — {episode_id} ({len(sb['shots'])} shots)[/bold green]"
    )

    if cfg.get("director_and_grid_defaults", {}).get("enabled_for_all_series", True):
        from scripts.ai_director_continuity_engine import compile_master_grids

        compile_master_grids(series_slug, episode_id)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage 3 & Gate 2 Prompt Compiler and Dramaturgy Auditor")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None)
    parser.add_argument("--all", action="store_true", help="Compile & Gate 2 audit all active episodes")
    parser.add_argument("--skip", default="", help="Comma-separated episode IDs to skip when using --all")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    skip_set = {x.strip() for x in args.skip.split(",") if x.strip()}

    if args.all:
        ep_root = get_series_dir(series_slug) / "episodes"
        ep_ids = [
            p.name
            for p in sorted(ep_root.iterdir())
            if p.is_dir()
            and not p.name.startswith("_archive")
            and p.name not in skip_set
            and (p / "compiled_storyboard.json").exists()
        ]
    elif args.episode:
        ep_ids = [args.episode]
    else:
        parser.error("Provide --episode <id> or --all")

    failed = 0
    for eid in ep_ids:
        if not compile_single_episode(series_slug, eid, cfg):
            failed += 1
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
