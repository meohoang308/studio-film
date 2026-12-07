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
        "CINEMATIC ELEVATED HIGH-ANGLE PERCH (30-degree downward angle): camera positioned high atop the oak TV cabinet beside the compact short-necked celadon vase, "
        "looking diagonally downward across the honey-oak living room arena below."
    ),
    "WORMS_EYE_LOW": (
        "CINEMATIC WORM'S-EYE LOW-ANGLE (pet-height floor perspective): camera resting near the honey-oak floor planks tilting gently upward "
        "to emphasize the towering height difference between tiny bipedal pets in foreground and compact humans/doorway rising above."
    ),
    "MACRO_INSERT": (
        "CINEMATIC TACTILE MACRO INSERT (miniature shallow depth-of-field close-up): tight dramatic detail framing isolating the key prop/paw/insect action "
        "with crisp soft-matte clay texture and creamy background bokeh."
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
        "soft warm rim light cleanly separating matte-clay silhouettes, and tiny crisp white specular catchlights in glossy black eyes."
    ),
    "ACT_SPARRING_CONTRAST": (
        "BALANCED UNIFORM 3800K GOLDEN MORNING COLOR LOCK: identical warm golden-cream sunlit walls and medium-rich honey-oak floor planks matching opening scenes 100% "
        "(strictly NO pale milky white washout, NO cool white desaturation, NO dark shadow crush, and NO cool blue ceiling shift), "
        "clean warm separation rim highlight on clay brows and props with crisp grounded contact shadows."
    ),
    "ACT_CRISIS_LOW_KEY": (
        "BALANCED UNIFORM 3800K GOLDEN MORNING COLOR LOCK: identical warm golden-cream sunlit kitchen walls and medium-rich sunlit honey-oak planks matching the living room 100% "
        "(strictly NO pale bleached white kitchen washout, NO dark heavy under-table shadow crush, NO overly dark orange/brown cast, and NO cool cyan/blue shift!), "
        "crisp specular eye catchlights heightening comic surprise."
    ),
    "ACT_MIDNIGHT_GOBO": (
        "PIXAR COLOR SCRIPT [MIDNIGHT MOONLIT GOBO]: deep cool moonlit indoor darkness casting soft diagonal terracotta breeze-block lattice gobo shadows "
        "across honey-oak floor planks, contrasted by crisp warm golden rim highlights on dramatic doorway reveals."
    ),
}

PET_CODES = {"MUOP_CAM", "XAM_DAI_CA", "CAU_VANG"}
HUMAN_CODES = {"CUC_BOT", "BO_COI", "ME_VUONG", "BA_TRON", "GA_NHON"}

CHAR_CLEAN_LABELS: Dict[str, str] = {
    "MUOP_CAM": (
        "the compact bipedal anthropomorphic inverted-pear-shaped orange striped clay tabby cat ALWAYS STANDING UPRIGHT ON TWO SHORT STUBBY HIND LEGS "
        "with STRICT 1:3 HEAD-TO-BELLY PROPORTION (tiny round cat head three times narrower than his massive wide spherical orange striped lower belly, "
        "two short orange arms at his sides, STRICTLY NEVER on four legs like a real cat, NO white muzzle pads, clean smooth forehead with ZERO objects on head), "
        "short flat horizontal cat ears, solid glossy black bead eyes without white sclera, smooth orange cheeks, wearing a smooth lime-green cloth bib"
    ),
    "XAM_DAI_CA": (
        "the compact rectangular cube-bodied blue-grey British Shorthair clay cat with a solid square-block torso, "
        "and tiny round black sunglasses pushed up resting flat on his boxy forehead above eyebrows leaving eyes, pink nose, and mouth 100% unobstructed"
    ),
    "CAU_VANG": (
        "the compact bipedal anthropomorphic golden-yellow rural clay puppy figurine ALWAYS STANDING UPRIGHT ON TWO SHORT HIND LEGS like a playful cartoon mascot "
        "(two front paws free like little arms, wearing a short red knitted wool vest over his smooth round yellow tummy, beige cloth charm pouch around neck, "
        "plain smooth yellow clay back with STRICTLY NO backpack and NO bag, "
        "STRICTLY NEVER on four legs, NEVER quadrupedal, and STRICTLY NO leash or cord!), "
        "with a broad rectangular square-jawed clay head and a cute COMPACT SHORT STUBBY SNOUT (half-length short flat muzzle protruding only slightly, strictly NO long protruding snout), single white lower snaggletooth, thick black caterpillar eyebrows, floppy left ear and upright pointed right ear"
    ),
    "CUC_BOT": (
        "the tiny round-headed chibi clay kid with smooth rounded soft-matte clay and designer vinyl toy finish, single question-mark hair curl, and smooth matte-yellow duckling onesie"
    ),
    "BO_COI": (
        "the tall slender C-curved matchstick dad with smooth soft-matte clay and designer vinyl toy finish, small oval head, oversized round matte-black glasses, and clean matte sky-blue duck T-shirt"
    ),
    "ME_VUONG": (
        "the compact slender geometric A-line young mom with smooth rounded soft-matte clay and designer vinyl toy finish matching Grandma and the pets "
        "(silky-smooth molded clay-vinyl skin and pastel-pink apron, strictly NO realistic human skin, NO giant bloated head), topped with a smooth spherical matte-black top hair bun and diagonal pink comb"
    ),
    "BA_TRON": (
        "the compact plump rounded Vietnamese grandmother with smooth rounded soft-matte clay and designer vinyl toy finish "
        "(silky-smooth molded clay-vinyl skin, strictly NO realistic human skin, NO giant bloated head), black beauty mole near her right lip, "
        "Northern black velvet hair coil, lavender buttoned shirt, and brown cloth crossbody bag"
    ),
    "GA_NHON": (
        "the inverted-triangle neighbor with smooth soft-matte clay and designer vinyl toy finish, broad shoulders, sharp pointy chin, spiky matte-black hair, and matte-purple pajamas with green coin emblems"
    ),
}

# IMPORTANT: Never emit 'upper body from waist up' (which causes Nano Banana & Omni 1.2 to zoom into giant bloated humans!).
CHAR_TABLE_OCCLUDED_LABELS: Dict[str, str] = {}

# Non-numeric, metaphor-free, strictly anti-realism clay caricature descriptors for Veo 3.1 / Omni 1.2 video prompts
CLAY_VIDEO_CHAR_LABELS: Dict[str, str] = {
    "MUOP_CAM": (
        "the compact bipedal inverted-pear-shaped orange striped cartoon clay tabby cat STANDING UPRIGHT ON TWO SHORT STUBBY HIND LEGS "
        "with smooth rounded soft-matte clay and designer vinyl toy finish (strictly ZERO real animal fur, NEVER on four legs, NO white muzzle pads, "
        "keeping his tiny round clay cat head SMALL and COMPACT strictly one-third the width of his massive wide spherical orange striped clay belly, "
        "short flat horizontal clay ears 100% rigid and fixed in length, tiny solid glossy black bead eyes, strictly preserving his exact Frame-0 compact tiny head and chubby pear clay silhouette from start to end, "
        "wearing a smooth molded lime-green cloth bib)"
    ),
    "XAM_DAI_CA": (
        "the compact rectangular cube-bodied blue-grey cartoon clay cat with smooth soft-matte clay and designer vinyl toy finish "
        "(strictly ZERO real animal fur, solid square-block clay torso with tiny round black sunglasses resting flat on his boxy clay forehead above eyebrows)"
    ),
    "CAU_VANG": (
        "the compact bipedal anthropomorphic golden-yellow cartoon clay puppy figurine with smooth rounded soft-matte clay and designer vinyl toy finish "
        "STANDING UPRIGHT ON TWO SHORT HIND LEGS (strictly ZERO real dog fur, NEVER on four legs, ZERO leash or cord, plain smooth yellow back with ZERO backpack or bag, "
        "broad rectangular square-jawed clay head and cute COMPACT SHORT STUBBY SNOUT (half-length short flat muzzle, strictly NO long protruding snout), "
        "moderate jaw opening preserving single white snaggletooth shape, thick black clay eyebrows, floppy left ear and upright right ear, short red molded wool vest over smooth yellow tummy, beige cloth charm pouch)"
    ),
    "CUC_BOT": (
        "the tiny round-headed cartoon chibi clay kid with smooth rounded soft-matte clay and designer vinyl toy finish "
        "(strictly ZERO live-action human skin, single question-mark hair curl, smooth matte-yellow duckling onesie)"
    ),
    "BO_COI": (
        "the tall slender C-curved matchstick cartoon clay dad with smooth rounded soft-matte clay and designer vinyl toy finish "
        "(strictly ZERO live-action human skin, small oval clay head, oversized round matte-black glasses, matte sky-blue duck T-shirt)"
    ),
    "ME_VUONG": (
        "the compact geometric A-line triangle-bodied cartoon clay young mom with smooth rounded soft-matte clay and designer vinyl toy finish "
        "matching Grandma and the clay pets (silky-smooth molded soft-matte clay-vinyl skin and pastel-pink apron, strictly ZERO live-action human face or real skin, "
        "smooth spherical matte-black top hair bun with diagonal pink comb)"
    ),
    "BA_TRON": (
        "the compact plump rounded cartoon clay Vietnamese grandmother with smooth rounded soft-matte clay and designer vinyl toy finish "
        "(silky-smooth molded soft-matte clay-vinyl skin, strictly ZERO live-action human skin, black beauty mole near right lip, Northern black velvet hair coil, "
        "lavender buttoned shirt, and brown cloth crossbody bag)"
    ),
    "GA_NHON": (
        "the inverted-triangle cartoon clay neighbor with smooth rounded soft-matte clay and designer vinyl toy finish "
        "(strictly ZERO live-action human skin, sharp pointy clay chin, spiky matte-black hair, matte-purple pajamas)"
    ),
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
    (r"\bcockroach(?:es)?\b", "tiny glossy dark-brown clay beetle"),
    (r"\bbaby\s+bib\b", "cloth bib"),
    (r"\b(?:cartoon|clay)\s+toddler\b|\btoddler\b", "tiny round chibi clay kid"),
    (r"\bexposing\s+(?:his\s+)?(?:round\s+)?belly\s+button\b", "wearing his short red wool vest"),
    (r"\bbare\s+yellow\b", "smooth yellow"),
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
        "CUC_BOT": "the tiny chibi clay kid",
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
    out = re.sub(r"\s{2,}", " ", out).strip(" ,.;")
    return out


def strip_offscreen_animal_mentions(text: str, present_codes: List[str]) -> str:
    """Prevents Nano Banana Pro from spawning an unreferenced extra cat/puppy when off-screen pets are mentioned."""
    out = text
    present = set(present_codes)
    if "CAU_VANG" not in present:
        out = re.sub(r"@CauVang\b", "the listener off-camera", out)
    if "MUOP_CAM" not in present:
        out = re.sub(r"@MuopCam\b", "the listener off-camera", out)
    if "XAM_DAI_CA" not in present:
        out = re.sub(r"@XamDaiCa\b", "the listener off-camera", out)
    if "ME_VUONG" not in present:
        out = re.sub(r"@MeVuong's\b", "a", out)
        out = re.sub(r"@MeVuong\b", "someone off-camera", out)
    return out


def build_scale_cage(present_codes: List[str], set_id: str, action_text: str, lens_mm: int) -> str:
    has_pet = any(c in PET_CODES for c in present_codes)
    has_human = any(c in HUMAN_CODES for c in present_codes)
    low = action_text.lower()
    is_elevated = any(k in low for k in ("elevated", "tv cabinet", "cabinet shelf", "atop the"))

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
                "AUTO SCALE-CAGE [CHAIR-FIT & FRIDGE-WIDTH PROPORTIONAL LOCK — DEEP LONG 8TH-FLOOR CORRIDOR, ZERO BLOATED HUMANS]: "
                "wide deep one-point perspective modern apartment hallway (~8 meters long) with clean warm-beige porcelain tiles and recessed warm ceiling lights; "
                "the brushed-steel elevator alcove sits FAR AWAY at the distant back end of the long corridor (NEVER adjacent to Door 802!), "
                "while wooden apartment door '802' with white doorbell button sits in mid-corridor depth along the left wall; "
                "NATURAL HARMONIOUS SMALL HUMAN SCALE (STRICTLY NO BLOATED GIANT HEADS): grandmother stands in mid-corridor depth occupying ONLY 24%-26% of vertical 9:16 image height "
                "(head well below Door 802 top lintel, shoulder narrower than Door 802), while the bipedal rural puppy stands strictly ankle-high on TWO short hind legs beside her sandals (~11%-12% of frame height, top of puppy ears strictly below grandmother's knee, ZERO leash)."
            )
        return "AUTO SCALE-CAGE [DEEP LONG CORRIDOR]: deep perspective apartment corridor with elevator far down the hall away from wooden door '802'."

    if set_id in ("SET_BALCONY", "SET_SPA", "SET_NEIGHBOR", "SET_BATHROOM"):
        set_notes = {
            "SET_BALCONY": "8th-floor sunlit/moonlit apartment balcony with vertical steel railings, potted green plants, and terracotta breeze-block divider (compact bipedal pets well below railing mid-bar; yellow clay puppy ~20% taller than compact plump pear orange cat)",
            "SET_SPA": "bright pastel boutique pet spa salon with glossy grooming tables, cream tiled walls, and glass display shelves (Chair-fit human proportions; yellow clay puppy visibly taller than compact plump pear orange cat)",
            "SET_NEIGHBOR": "narrow theatrical Unit 804 room featuring a cramped 2-meter faux-gold livestream backdrop wall hiding cluttered instant-noodle boxes and plain concrete walls behind (bipedal pets low on floor, zero realistic human faces)",
            "SET_BATHROOM": "compact clean cream-tiled modern apartment bathroom with white ceramic sink, mirror, and white toilet bowl (compact bipedal pets standing low on tiled floor below sink rim, chibi clay kid compact and stylized)",
        }
        return f"AUTO SCALE-CAGE [{set_id} LOCK]: {set_notes[set_id]}."

    if has_pet and not has_human:
        if len(present_codes) == 1 and lens_mm >= 50:
            if is_elevated or present_codes == ["XAM_DAI_CA"]:
                if any(k in low for k in ("empty", "bare", "shattered", "no vase")):
                    return (
                        "AUTO SCALE-CAGE [ELEVATED PET CLOSEUP — EMPTY SHELF AFTER VASE SHATTERED]: "
                        "perched atop the completely bare empty warm-oak TV cabinet shelf against the clean cream wall "
                        "(STRICTLY NO vase and NO objects remaining on top of the wooden TV cabinet!)."
                    )
                return (
                    "AUTO SCALE-CAGE [ELEVATED PET CLOSEUP]: perched atop the 54cm warm-oak TV cabinet shelf beside the 30cm pale-green celadon vase "
                    "(cat height roughly matches the 30cm celadon vase against clean warm cream wall)."
                )
            if set_id == "SET_KITCHEN":
                return (
                    "AUTO SCALE-CAGE [UNDER 75CM DINING TABLE]: on continuous warm honey-oak wooden floor planks (NO ceramic tiles), "
                    "top of pet's head and ears stays STRICTLY BELOW the 45cm wooden chair seat and reaches ONLY 38%-42% up the 75cm oak dining table legs."
                )
            return (
                "AUTO SCALE-CAGE [TRIPLE-TIER STOOL-HORIZON LOCK: PET < 42CM STOOL < 60CM SOFA ARMREST]: "
                "on continuous warm honey-oak wooden floor planks (NO ceramic tiles), the 42cm round wooden stool on the left stays STRICTLY 25%-30% LOWER than the 60cm beige sofa armrest behind it; "
                "the pet stands/sits on the EXACT SAME floor-plank depth line right beside the right leg of the 42cm wooden stool (NEVER closer to camera in front of the stool!), "
                "and 100% of the pet's head AND upright ear tips MUST stay STRICTLY BELOW the 42cm round wooden stool tabletop."
            )
        return (
            "AUTO SCALE-CAGE [WIDE PET ROOM LOCK]: continuous warm honey-oak wooden floor planks (NO ceramic tiles); "
            "floor pet occupies ONLY 11%-14% of frame height with head/ears strictly BELOW the 42cm wooden stool seat and 45cm sofa cushion."
        )

    clauses = [
        "AUTO SCALE-CAGE [CHAIR-FIT & FRIDGE-WIDTH PROPORTIONAL LOCK — NATURAL HARMONIOUS SMALL HUMAN SCALE, ZERO BLOATED HEADS]: "
        "wide full-room interior view on continuous warm honey-oak wooden floor planks (NO ceramic tiles); "
        "standing adults in mid-room depth occupy ONLY 23%-26% of vertical 9:16 image height (waist aligns with the 75cm oak dining tabletop, "
        "human hip/shoulder width matches ONE single wooden dining chair width ~12%-14% of frame width, human head width stays narrower than chair backrest, "
        "and top of hair/bun stays strictly BELOW ~78%-82% of the silver refrigerator top edge — STRICTLY NO giant bloated heads and NO tight portrait framing!)."
    ]
    if has_pet:
        clauses.append(
            "Accompanying house-pet occupies ONLY 11%-13% of vertical frame height, with top of pet's head/ears strictly at human knee / lower shin level "
            "(matching the 42cm wooden stool height, NEVER reaching human waist)."
        )
    return " ".join(clauses)


def expand_action_with_char_labels(action_text: str, present_codes: List[str], set_id: str) -> str:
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
            label = CHAR_TABLE_OCCLUDED_LABELS.get(code, CHAR_CLEAN_LABELS[code]) if table_occluded else CHAR_CLEAN_LABELS[code]
            cleaned = re.sub(rf"{re.escape(handle)}'s\b", f"({label})'s", cleaned)
            cleaned = re.sub(rf"{re.escape(handle)}\b", label, cleaned)
    return cleaned


def compile_shot_prompts(
    shot: Dict[str, Any],
    roster_map: Dict[str, Dict[str, Any]],
    props_map: Dict[str, Dict[str, Any]],
) -> Tuple[str, List[str]]:
    shot_id = shot["shot_id"]
    chars = shot["characters_left_to_right"]
    cam = shot["camera_3d"]
    light = shot["lighting"]
    lens_mm = int(cam.get("lens_mm", 35))
    set_id = shot.get("set_id") or ("SET_HALLWAY" if "hallway" in shot.get("room_zone", "") else shot["room_anchor_id"])
    present_codes = [c["id"].replace("char_", "").upper() for c in chars]

    lens_desc = (
        "35mm wide miniature prime lens, f/4 natural depth of field keeping room architecture and furniture proportions crisp"
        if lens_mm == 35
        else "50mm miniature prime lens, f/2.8 tactile depth of field keeping nearby furniture legs as clear scale reference"
    )

    raw_action = shot.get("raw_action_detail") or ""
    expanded_action = expand_action_with_char_labels(raw_action, present_codes, set_id)
    scale_cage = build_scale_cage(present_codes, set_id, raw_action, lens_mm)

    ingredients_start: List[str] = [f"assets/room_anchors/{shot['room_anchor_id']}.png"]
    ingredients_end = list(ingredients_start)

    if len(chars) == 1:
        pos_labels = ["in the center"]
    elif len(chars) == 2:
        pos_labels = ["on the left", "on the right"]
    elif len(chars) == 3:
        pos_labels = ["on the left", "in the center", "on the right"]
    else:
        pos_labels = ["on the left", "in the center-left", "in the center-right", "on the right"]
    guide_clauses = []
    veo_clauses = []

    for idx, ch in enumerate(chars):
        slot = pos_labels[min(idx, len(pos_labels) - 1)]
        code = ch["id"].replace("char_", "").upper()
        cmeta = roster_map.get(ch["id"], {})
        height_cm = cmeta.get("height_cm", 75)
        clay_desc = cmeta.get("clay_surface_brief", CHAR_CLEAN_LABELS.get(code, "soft-matte clay figure"))
        handle = ch["handle_pascal"]
        hex_code = ch["dummy_hex"]

        guide_clauses.append(
            f"replace dummy block {hex_code} {slot} with {handle} ({height_cm}cm {clay_desc}, expression '{ch['start_expr']}')"
        )
        if len(ingredients_start) < 6:
            ingredients_start.append(f"assets/characters/sheets/{code}.png")
        if len(ingredients_end) < 6:
            ingredients_end.append(f"assets/characters/sheets/{code}.png")

        clay_video_label = CLAY_VIDEO_CHAR_LABELS.get(code, "smooth soft-matte clay and vinyl toy caricature character")
        clean_beat = sanitize_video_motion_text(ch.get("physical_acting_beat", ""), present_codes)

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
            raw_prosody = re.sub(r"\bcondescending\b", "playful, bright, and bouncy (strictly NO deep low bass voice)", raw_prosody, flags=re.IGNORECASE)
            raw_prosody = re.sub(r"\bstartled,\s*urgent\b|\burgent,\s*startled\b", "surprised, animated, and steady-pitched (strictly NO sudden pitch spike)", raw_prosody, flags=re.IGNORECASE)
            veo_clauses.append(
                f"{v_tag} ({clay_video_label} positioned {slot}): {clean_beat}, natural 3D clay jaw and cheek articulation synchronized to speech, "
                f"speaks clearly at a comfortable unhurried pace pronouncing every syllable distinctly in strictly consistent pure Hanoi Northern Vietnamese accent from start to finish "
                f"(100% Northern Vietnamese phonology, strictly NO Southern Vietnamese accent shift and NO sudden voice break or pitch jump) with {v_anchor}, {raw_prosody}: \"{clean_spoken_vi}\"."
            )
        elif ch["ensemble_tier"] == 2:
            veo_clauses.append(
                f"While the other character {slot} ({clay_video_label}) listens silently with lips sealed and keeps mouth tightly closed ({clean_beat})."
            )
        # Track Tier-3 Persistent Background Cast (Method A) so background room occupants stay crisp and static at exact Frame-0 spot without cloning
        elif ch["ensemble_tier"] == 3:
            veo_clauses.append(
                f"STRICTLY ONLY ONE persistent background occupant at exact Frame-0 background position ({clean_beat}; {clay_video_label}) remains calm in the background with lips sealed and keeps mouth tightly closed, static subtle breathing only (strictly NEVER duplicate this character elsewhere in the room)."
            )
        else:
            raw_act_low_chk = (shot.get("raw_action_detail") or "").lower()
            is_lower_paw_macro = (
                (shot.get("camera_shot_type") or "").upper() == "MACRO_INSERT"
                and any(k in raw_act_low_chk for k in ("paw", "foot", "step", "plank", "floor"))
                and not any(k in raw_act_low_chk for k in ("face", "head", "eyes", "snout", "beetle", "insect"))
            )
            if is_lower_paw_macro:
                veo_clauses.append(
                    f"Lower-body macro framing ONLY {slot}: keep camera 100% locked on the exact lower torso and short stubby clay hind legs/paws from Frame 0 "
                    f"(strictly DO NOT zoom out or reveal face/head; character listens silently with lips sealed and keeps mouth tightly closed)."
                )
            else:
                veo_clauses.append(
                    f"Background clay character {slot} ({clay_video_label}) listens silently with lips sealed and keeps mouth tightly closed, static soft-matte clay posture with subtle micro-blink only."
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
        "Handcrafted 3D stylized soft-matte clay and designer vinyl toy miniature film frame, "
        "silky-smooth rounded soft-matte clay finish (strictly NO rough bumpy thumbprint dents on faces, NO realistic skin, NO text, NO subtitles, NO watermarks)."
    )
    shot_type_key = (shot.get("camera_shot_type") or "").upper()
    shot_type_clause = f" {CAMERA_SHOT_TYPE_DIRECTIVES[shot_type_key]}" if shot_type_key in CAMERA_SHOT_TYPE_DIRECTIVES else ""

    color_script_key = (shot.get("color_script_lighting") or "").upper()
    color_script_clause = f" {COLOR_SCRIPT_PRESETS[color_script_key]}" if color_script_key in COLOR_SCRIPT_PRESETS else ""

    lighting_clause = (
        f"Motivated practical lighting: {light['primary_source']} contrasting against {light['secondary_source']}, "
        f"plus {light['rim_light']}. Foreground repoussoir: {light['foreground_repoussoir']}."
    )

    if "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes:
        scale_cage += (
            " CANONICAL PET SCALE LOCK (EXACT DOORWAY SH09/SH10 RATIO): golden-yellow bipedal clay puppy stands ONLY SLIGHTLY (~8%-12%) taller "
            "than the plump inverted-pear orange tabby clay cat on the same floor plane (cat's forehead reaches right up to the puppy's eye/cheek level — strictly NEVER tower 30%+ over the cat!)."
        )
    has_tier3_bg = any(c.get("ensemble_tier") == 3 for c in chars)
    if set_id == "SET_LIVING" and ("MUOP_CAM" in present_codes or "CAU_VANG" in present_codes) and (not "XAM_DAI_CA" in present_codes or has_tier3_bg):
        scale_cage += (
            " UNIFIED LIVING-ROOM RUG LOCK: floor pets interact grounded on the single canonical oval fluffy cream-white sheepskin rug "
            "beside the round wooden stool on continuous warm honey-oak planks (TV cabinet stays strictly flush against the right wall with the celadon vase)."
        )

    raw_start_prompt = (
        f"{style_header} {lens_desc}.{shot_type_clause} {expanded_action}{prop_sentence} "
        f"{scale_cage}{color_script_clause} {lighting_clause} All characters in this resting start frame have relaxed closed mouths."
    )
    has_human_present = any(c in HUMAN_CODES for c in present_codes)
    if has_human_present and shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
        raw_start_prompt = re.sub(
            r"\b(close-up|medium-wide|medium-full|upper body from waist up)\b",
            "full-room interior view",
            raw_start_prompt,
            flags=re.IGNORECASE,
        )
    if "CAU_VANG" in present_codes and len(present_codes) >= 2:
        raw_start_prompt = re.sub(r"\b(winged|wing-cases|wings|feathers)\b", "buzzing", raw_start_prompt, flags=re.IGNORECASE)
    start_prompt = strip_cm_and_metaphors_for_visual(raw_start_prompt)
    end_prompt = start_prompt
    guide_prompt = strip_cm_and_metaphors_for_visual(f"{start_prompt} 3D guide mapping: {'; '.join(guide_clauses)}.")

    solo_video_clause = (
        "SOLO SINGLE-CHARACTER FRAME (strictly ONLY one clay cartoon character in the entire shot, clean empty frame corners with zero other creatures or human heads). "
        if len(chars) == 1
        else ""
    )
    cam_motion = cam["camera_motion"]
    strict_cam_lock = (
        "100% stationary locked camera (STRICTLY NO zoom-in, NO zoom-out, NO camera push-in, NO dolly move, NO cropping, NO reframing, NO enlarging characters)"
        if (cam_motion == "locked_static_wes_anderson" or shot_type_key == "MACRO_INSERT")
        else CAMERA_MOTION_PHRASES[cam_motion]
    )
    pet_video_scale_lock = ""
    if "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes:
        pet_video_scale_lock = (
            "TWO-PET RELATIVE SCALE & POSTURE LOCK: keep the orange cat on the floor compact and slightly SHORTER than the yellow puppy at their EXACT Frame-0 sizes "
            "from start to end (STRICTLY NEVER enlarge the orange cat, NEVER shrink the yellow puppy, NEVER drop either pet onto four legs, keep feet planted on the exact same floor plank!). "
        )
    elif "MUOP_CAM" in present_codes:
        pet_video_scale_lock = (
            "BIPEDAL PEAR SILHOUETTE & SIZE LOCK: keep the orange cat 100% UPRIGHT on two short stubby hind legs at his exact compact short Frame-0 height and width "
            "(STRICTLY ZERO vertical stretching, ZERO elongating legs/torso, NEVER crouching or dropping onto four legs, NEVER walking forward toward camera to enlarge!). "
        )

    # 3-Beat Micro-Disney Acting (12 Principles: Anticipation -> Weighted Squash/Stretch & Overlapping -> Smooth Settle) + Living Background
    acting_3beat = shot.get("disney_acting_3beat") or {}
    if acting_3beat and any(acting_3beat.values()):
        ant = sanitize_video_motion_text(str(acting_3beat.get("anticipation") or ""), present_codes)
        act_ov = sanitize_video_motion_text(str(acting_3beat.get("action_overlap") or ""), present_codes)
        stl = sanitize_video_motion_text(str(acting_3beat.get("settle") or ""), present_codes)
        lbg = sanitize_video_motion_text(str(acting_3beat.get("living_bg") or ""), present_codes)
        disney_motion_clause = (
            f"DISNEY MICRO-ACTING CADENCE (smooth weight & follow-through while keeping feet planted and clay proportions 100% locked): "
            f"Opening anticipation ({ant}); main overlapping action ({act_ov}); smooth settle ({stl}). "
            + (f"Subtle living background: {lbg}. " if lbg else "")
        )
    else:
        has_balcony_bg = "living" in (shot.get("room_zone") or "").lower()
        lbg_default = (
            "Subtle living background: potted balcony leaves sway faintly in a gentle breeze and sheer curtains breathe softly while architecture stays locked. "
            if has_balcony_bg
            else ""
        )
        disney_motion_clause = (
            "DISNEY MICRO-ACTING CADENCE: natural eye-dart and clean double-blink anticipation before speaking, "
            "gentle weight shift with subtle overlapping arm and tail follow-through keeping feet anchored and clay proportions 100% locked, "
            f"ending with a smooth relaxed breath settle. {lbg_default}"
        )

    veo_prompt = (
        f"STRICT START-FRAME & SCALE LOCK: use the attached 9:16 cartoon image as the exact 1:1 pixel-locked starting frame "
        f"(Frame 0 MUST match the attached image 100%) with {strict_cam_lock}; keep the entire room architecture, background walls, "
        f"furniture distance, wooden floor planks, and compact small clay character heights 100% locked to their exact positions and sizes in the attached image from start to end. "
        f"3D stylized soft-matte clay and designer vinyl toy caricature animation, smooth molded clay-vinyl surfaces, strictly ZERO photorealism, "
        f"NO real animal fur, NO live-action human skin, NO real human faces. {solo_video_clause}{pet_video_scale_lock}"
        f"FIXED-STATE UNIFORM COLOR & SATURATION LOCK: preserve exact balanced medium-warm daylight exposure, uniform medium honey-oak color saturation, and clean shadow depth from Frame 0 to the final frame with zero washout and zero dark contrast shift. "
        f"{disney_motion_clause}"
        f"{' '.join(veo_clauses)} "
        f"Clean dry indoor room acoustics, strictly NO background music, NO singing, NO subtitles. NO text, NO numbers, NO Vietnamese words, NO labels on walls."
    )
    if "CAU_VANG" in present_codes and len(present_codes) >= 2:
        veo_prompt = re.sub(r"\b(winged|wing-cases|wings|feathers)\b", "buzzing", veo_prompt, flags=re.IGNORECASE)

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
    if has_human_in_shot and shot_type_key not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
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
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda s: compile_shot_prompts(s, roster_map, props_map), sb["shots"]))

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
