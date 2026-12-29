"""
Candid Live-Action Smartphone Reels Compiler, Anti-AI Token Firewall & Flow Manifest Exporter
(`scripts/compile_candid_reels_series.py`).

Dedicated compiler for `visual_style_mode == "candid_live_action_smartphone"` series
(e.g. `series/nhat-ky-bo-bim/`), cleanly separated from `dai-chien-chung-cu`'s 3D claymation
compiler so zero clay/plasticine/12fps tokens ever leak into live-action smartphone episodes
and `dai-chien-chung-cu` remains 100% untouched.

Enforces:
- `nkbb-01-viral-reels-baby-comedy-hook`: 15s-24s 4-shot retention curve, <=10-syllable
  (<=6-word) micro-dialogue cap, >=25% silent visual comedy shots, <=1 speaker/clip.
- `nkbb-02-iphone-isp-anti-ai-photorealism`: Hard Anti-AI & Anti-Clay Token Firewall,
  consumer smartphone 24mm f/1.8 deep small-sensor focus, ISO 640 shadow grain, uncorrected
  household lighting, skin/hair imperfections, and >=3 lived-in baby-home clutter items.
- `nkbb-03-handheld-camerawork-and-unscripted-baby-acting`: Organic MOM_HANDHELD_PHONE_POV /
  HOME_BABYCAM_WIDE_CORNER camera physics (bans dead-frozen tripod), 3/4 off-axis staging,
  and 3-Beat unscripted 24fps infant micro-acting.
- `nkbb-04-live-action-cast-and-room-continuity`: Cast/room REF_* & KF_<MASTER> continuity
  chaining + raw smartphone close-mic indoor room audio (0 BGM in Flow generation).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw
from rich.console import Console

from scripts.media_utils import (
    compute_world_lock_hash,
    get_episode_dir,
    get_ffmpeg_bin,
    get_series_dir,
    load_or_init_pipeline_state,
    load_studio_config,
    update_pipeline_gate,
)
from scripts.sync_and_audit_skills import compute_skills_catalog_snapshot
from scripts.export_multiplatform_viral_pack import (
    FB_BANNED_SPAM_HASHTAGS,
    FB_ENGAGEMENT_BAIT_RE,
    FB_EXTERNAL_URL_RE,
)

console = Console()

BANNED_AI_SHEEN_AND_CLAY_PATTERNS: List[Tuple[str, str]] = [
    (r"\bphotorealistic\b", "AI-sheen trigger 'photorealistic'"),
    (r"\bhyperrealistic\b", "AI-sheen trigger 'hyperrealistic'"),
    (r"\bhyperdetailed\b", "AI-sheen trigger 'hyperdetailed'"),
    (r"\b8k\b", "AI-sheen trigger '8K'"),
    (r"\bcinematic lighting\b", "AI-sheen trigger 'cinematic lighting'"),
    (r"\bstudio lighting\b", "AI-sheen trigger 'studio lighting'"),
    (r"\bcozy\b", "AI-sheen showroom trigger 'cozy'"),
    (r"\bminimalist\b", "AI-sheen showroom trigger 'minimalist'"),
    (r"\bbokeh\b", "Fake DSLR trigger 'bokeh'"),
    (r"\bshallow depth of field\b", "Fake DSLR trigger 'shallow depth of field'"),
    (r"\bperfect skin\b", "Airbrushed skin trigger 'perfect skin'"),
    (r"\bstock photo\b", "Synthetic trigger 'stock photo'"),
    (r"\bunreal engine\b", "CGI trigger 'unreal engine'"),
    (r"\bclay\b", "Cross-series clay token 'clay'"),
    (r"\bclaymation\b", "Cross-series clay token 'claymation'"),
    (r"\bplasticine\b", "Cross-series clay token 'plasticine'"),
    (r"\baardman\b", "Cross-series clay token 'aardman'"),
    (r"\blaika\b", "Cross-series clay token 'laika'"),
    (r"\bstop-motion\b", "Cross-series clay token 'stop-motion'"),
    (r"\bstopmotion\b", "Cross-series clay token 'stopmotion'"),
    (r"\b12fps\b", "Cross-series 12fps stutter token '12fps'"),
    (r"\bfilmed on twos\b", "Cross-series 12fps token 'filmed on twos'"),
    (r"\bvinyl miniature\b", "Cross-series clay token 'vinyl miniature'"),
    (r"\bpuppet\b", "Cross-series clay token 'puppet'"),
    (r"\bdiorama\b", "Cross-series clay token 'diorama'"),
    (r"\bbead eyes\b", "Cross-series clay token 'bead eyes'"),
    (r"\bporcelain skin\b", "Uncanny doll-skin trigger 'porcelain skin'"),
    (r"\bdoll-like\b", "Uncanny doll trigger 'doll-like'"),
    (r"\bbug-eyed\b", "Cartoon eye-distortion trigger 'bug-eyed'"),
    (r"\bunhinged jaw\b", "Uncanny mouth-distortion trigger 'unhinged jaw'"),
    (r"\bwailing meltdown\b", "Uncanny toddler distortion trigger 'wailing meltdown'"),
    (r"\bglamorous\b", "AI glamour trigger 'glamorous'"),
    (r"(?<!zero\s)(?<!no\s)\bairbrushed\b", "Airbrushed skin trigger 'airbrushed'"),
    (r"(?<!zero\s)(?<!no\s)\bbeauty filter\b", "Beauty-filter trigger 'beauty filter'"),
    (r"\bflawless\b", "Airbrushed trigger 'flawless'"),
]

IPHONE_ISP_BASE_NIGHT = (
    "Raw unedited vertical 9:16 consumer smartphone home video still captured on an iPhone main 24mm f/1.8 wide-angle camera: "
    "deep small-sensor hyperfocal sharpness keeping BOTH foreground subjects and the lived-in apartment background roughly 88% legible in focus "
    "(zero fake DSLR background blur), uneven uncorrected indoor night lighting mixing a slightly harsh 4500K kitchen hallway LED spill from one side "
    "with a dim 3000K corner lamp, natural auto-exposure highlight clipping on bright edges, subtle ISO 640 smartphone CMOS shadow luminance grain in darker corners, "
    "casual 1.2-degree imperfect handheld horizon tilt, zero commercial color grade, zero text, zero @handle labels, zero floating name tags, zero subtitles, zero watermark."
)

IPHONE_ISP_BASE_DAY = (
    "Raw unedited vertical 9:16 consumer smartphone home video still captured on an iPhone main 24mm f/1.8 wide-angle camera: "
    "deep small-sensor hyperfocal sharpness keeping BOTH foreground subjects and the lived-in apartment background roughly 90% legible in focus "
    "(zero fake DSLR background blur), uneven natural apartment window daylight slightly overexposing the sheer curtain edge while indoor corners stay in flat everyday shadow, "
    "uncorrected Rec.709 phone auto white balance, faint natural sensor grain in shadows, casual 1.2-degree imperfect handheld horizon tilt, zero text, zero @handle labels, zero floating name tags, zero subtitles, zero watermark."
)

IPHONE_ISP_OUTDOOR_DAY = (
    "Raw unedited vertical 9:16 consumer smartphone home video still captured outdoors on an iPhone main 24mm f/1.8 wide-angle camera: "
    "deep small-sensor hyperfocal sharpness keeping BOTH foreground family subjects and the real Vietnamese outdoor surroundings roughly 90% legible in focus "
    "(zero fake DSLR background blur), natural uneven outdoor daylight mix of dappled tree-canopy shade and slightly clipped bright sky/pavement highlights, "
    "uncorrected Rec.709 phone auto white balance, faint natural shadow grain, casual 1.2-degree imperfect handheld horizon tilt, zero commercial color grade, zero text, zero @handle labels, zero floating name tags, zero subtitles, zero watermark."
)

IPHONE_ISP_OUTDOOR_NIGHT = (
    "Raw unedited vertical 9:16 consumer smartphone home video still captured outdoors at night on an iPhone main 24mm f/1.8 wide-angle camera: "
    "deep small-sensor hyperfocal sharpness keeping BOTH foreground family subjects and the evening Vietnamese pedestrian street background roughly 88% legible in focus "
    "(zero fake DSLR background blur), uneven uncorrected night street lighting mixing 3000K overhead string lights with 4800K storefront LED spill, "
    "natural auto-exposure highlight clipping on bright bulbs, authentic ISO 640 smartphone CMOS shadow luminance grain, casual 1.2-degree imperfect handheld horizon tilt, zero commercial color grade, zero text, zero @handle labels, zero floating name tags, zero subtitles, zero watermark."
)

CAMERA_RIG_VIDEO_DIRECTIVES: Dict[str, str] = {
    "BABY_EYE_LEVEL_HANDHELD_POV": (
        "Continuous 24fps real-time handheld smartphone home video filmed by mom crouching low at child eye-level about one step away: "
        "foreground child fills 50-60% of the vertical 9:16 frame with zero wasted upper ceiling or air-conditioner dead space, "
        "deep smartphone focus keeping foreground culprit, midground pet or sibling, and background parents clearly legible simultaneously, "
        "subtle organic human breathing micro-sway (~1% natural hand tremor), brief 0.2s natural smartphone autofocus breath, "
        "zero robotic gimbal stabilization and zero dead-frozen tripod stillness."
    ),
    "MOM_HANDHELD_PHONE_POV": (
        "Continuous 24fps real-time handheld smartphone home video filmed by mom standing 1.5m away: "
        "subtle organic human breathing micro-sway (~1% natural hand tremor), tiny instinctive framing drift keeping the baby centered as he moves, "
        "brief 0.2s natural smartphone autofocus breath, zero robotic gimbal stabilization and zero dead-frozen tripod stillness."
    ),
    "OUTDOOR_WALKING_HANDHELD_POV": (
        "Continuous 24fps real-time handheld smartphone outdoor family video filmed by mom standing or strolling 1.6m away: "
        "organic human walking/breathing micro-sway (~1.5% natural hand drift), tiny instinctive framing adjustment keeping the baby centered, "
        "brief 0.2s natural smartphone outdoor auto-exposure/autofocus breath, zero robotic gimbal stabilization and zero dead-frozen tripod stillness."
    ),
    "HOME_BABYCAM_WIDE_CORNER": (
        "Continuous 24fps real-time wide 24mm elevated corner home baby-camera / shelf-propped phone capture looking slightly downward "
        "across the cluttered EVA playmat and living room, deep focus across the entire room, authentic domestic micro-life with subtle curtain/shadow movement."
    ),
}

CHEERFUL_WARDROBE_PALETTE_PRESETS: Dict[str, Dict[str, str]] = {
    "berry_butter": {
        "char_be_dau": "a cheerful warm butter-yellow cotton bear-ear snap-button baby romper",
        "char_chi_kem": "a cheerful cherry-burgundy cotton knit button cardigan over a crisp white tee, warm brown plaid skirt, and two small cream hair ribbon bows on her double space-bun hair",
        "char_bo_minh": "a coordinated warm burgundy-maroon casual cotton polo shirt and dark home lounge shorts",
        "char_me_linh": "a soft butter-cream puff-sleeve cotton home blouse with chestnut-brown half-up claw-clip hair",
        "char_ba_mai": "a warm rose-berry breathable linen home blouse",
    },
    "sunshine_sky": {
        "char_be_dau": "a fresh pastel sky-blue and cream striped cotton snap-button baby romper",
        "char_chi_kem": "a sunny butter-yellow cotton pinafore dress over a crisp white tee with cute pastel star hairclips on her double space-bun hair",
        "char_bo_minh": "a fresh sky-blue casual cotton crewneck T-shirt and dark home shorts",
        "char_me_linh": "a cheerful pastel peach-pink cotton knit cardigan over a crisp white tee",
        "char_ba_mai": "a soft warm apricot-linen home blouse",
    },
    "mint_peach": {
        "char_be_dau": "a cute fresh pastel mint-green cotton snap-button baby romper",
        "char_chi_kem": "a sweet coral-peach cotton pinafore dress over a white tee with tiny mint hair clips on her double space-bun hair",
        "char_bo_minh": "a clean sage-mint casual cotton home polo T-shirt and dark lounge shorts",
        "char_me_linh": "a soft coral-blush cotton home knit top",
        "char_ba_mai": "a fresh sage-cream breathable linen blouse",
    },
    "festive_warm": {
        "char_be_dau": "a joyful crimson-red and warm cream cotton trim snap-button baby romper",
        "char_chi_kem": "a festive cherry-red knit cardigan over a cream cotton dress with cute red-and-cream hair bows on her double space-bun hair",
        "char_bo_minh": "a warm brick-red casual cotton crewneck sweater-tee and dark shorts",
        "char_me_linh": "a warm cream-and-berry trim cotton knit cardigan over a white tee",
        "char_ba_mai": "a warm dusty-crimson breathable linen blouse",
    },
}

CHEERFUL_PALETTE_ORDER: Tuple[str, ...] = ("berry_butter", "sunshine_sky", "mint_peach", "festive_warm")


def _resolve_episode_wardrobe(
    raw_script: Dict[str, Any],
    ep_dir: Path,
    episode_id: str,
) -> Tuple[str, Dict[str, str]]:
    """
    Keep 100% canonical locked REF_* outfits by default so Nano Banana 3 copies real photographic
    skin pores, facial bone structure, and REF_SET_* architecture faithfully (proven by ep16 vs ep25 v1
    A/B audit). Only apply wardrobe overrides when `allow_wardrobe_override: true` is explicitly set.
    """
    if not bool(raw_script.get("allow_wardrobe_override")):
        return ("", {})
    preset = str(raw_script.get("color_palette_preset") or "").strip().lower()
    explicit_ovr: Dict[str, str] = {
        str(k): str(v).strip()
        for k, v in (raw_script.get("wardrobe_overrides") or {}).items()
        if str(v).strip()
    }
    if preset in CHEERFUL_WARDROBE_PALETTE_PRESETS:
        return (preset, {**CHEERFUL_WARDROBE_PALETTE_PRESETS[preset], **explicit_ovr})
    return (preset, explicit_ovr)


NATURAL_CHARISMA_AND_SMILE_EXTENSIONS: Dict[str, str] = {
    "char_bo_minh": (
        "upright relaxed confident masculine posture, clean defined jawline, natural window-lit clear real skin texture, "
        "warm handsome masculine smile with natural outer-eye crinkles and a single subtle cheek dimple"
    ),
    "char_me_linh": (
        "pretty photogenic oval face in soft natural window daylight with clear real skin texture, "
        "beaming with a warm friendly approachable sweet crescent-eye young-mom smile without forced dimples"
    ),
    "char_be_dau": (
        "expressive natural window-lit baby Duchenne charm with crinkling sparkling dark boba eyes, "
        "lifted rosy chubby mochi cheeks with adorable tiny baby cheek dimples inherited from dad, and sweet joyful two-milk-teeth baby grin when happy"
    ),
    "char_chi_kem": (
        "expressive adorable natural window-lit cheeky crescent-eye little-girl smile with pinchable rosy cheeks, "
        "cute small cheek dimples inherited from dad, and lively playful warmth"
    ),
    "char_ba_mai": (
        "warm kind-faced grandmother charm in natural window light with affectionate crinkle-eyed crescent smile and real skin texture"
    ),
}

_SHORTS_MENTION_RE = re.compile(r"(?<!-)\bshorts\b|quần\s*soóc|quần\s*sóc|quần\s*đùi", flags=re.IGNORECASE)
_LONG_PANTS_MENTION_RE = re.compile(
    r"\blong\s+pants\b|\blounge\s+pants\b|\btrousers\b|\bjeans\b|\bsweatpants\b|\bjoggers\b|quần\s*dài",
    flags=re.IGNORECASE,
)


def _strip_negated_garment_clauses(text: str) -> str:
    return re.sub(
        r"\b(?:never|no|not|without)\s+(?:wearing\s+)?(?:long\s+pants|lounge\s+pants|trousers|jeans|sweatpants|joggers|shorts)\b",
        "",
        str(text or ""),
        flags=re.IGNORECASE,
    )


def _resolve_episode_bottom_garments(
    raw_script: Dict[str, Any],
    roster_map: Dict[str, Dict[str, Any]],
) -> Dict[str, str]:
    """
    Resolve per-episode bottom garments (`Đồng Nhất Quần Trong 1 Tập`) so waist-up REF_* adult cast
    keep identical bottoms across Shot 1 and Shots 2-4 within an episode without hardcoding shorts
    globally across all episodes.
    """
    resolved: Dict[str, str] = {
        str(k): str(v).strip()
        for k, v in (raw_script.get("episode_bottom_garments") or {}).items()
        if str(v).strip()
    }
    shots = raw_script.get("shots") or []
    present_ids = {
        str(ch.get("id") or "")
        for sh in shots
        for ch in (sh.get("characters_left_to_right") or [])
        if str(ch.get("id") or "")
    }
    for cid in present_ids:
        if cid in resolved:
            continue
        cm = roster_map.get(cid) or {}
        outfit_lock = str(cm.get("outfit_lock") or "")
        m_tail = re.search(r"\band\s+([^,;]+(?:shorts|pants|trousers|jeans|joggers|skirt)[^,;]*)$", outfit_lock, flags=re.IGNORECASE)
        if not m_tail:
            continue
        # Only inherit roster default bottom when the episode's own hints don't explicitly specify a different category
        char_hints = " ".join(
            _strip_negated_garment_clauses(f"{ch.get('position_hint') or ''} {ch.get('action_beat') or ''}")
            for sh in shots
            for ch in (sh.get("characters_left_to_right") or [])
            if str(ch.get("id") or "") == cid
        )
        default_bottom = m_tail.group(1).strip()
        if _SHORTS_MENTION_RE.search(default_bottom) and _LONG_PANTS_MENTION_RE.search(char_hints):
            resolved[cid] = "casual full-length cotton home trousers"
        elif _LONG_PANTS_MENTION_RE.search(default_bottom) and _SHORTS_MENTION_RE.search(char_hints):
            resolved[cid] = "casual knee-length cotton home shorts"
        else:
            resolved[cid] = default_bottom
    return resolved


def _apply_wardrobe_to_char_brief(
    cm: Dict[str, Any],
    outfit_override: Optional[str],
    active_p1_chips: List[str],
    bottom_garment: Optional[str] = None,
) -> Tuple[str, str]:
    """Swap only the clothing clause while locking facial features, age, hair & proportions to REF_*."""
    cid = str(cm.get("id") or "")
    ext = NATURAL_CHARISMA_AND_SMILE_EXTENSIONS.get(cid, "")
    eff_bottom = str(bottom_garment or "").strip()
    if not outfit_override:
        base_brief = str(cm["live_action_appearance_brief"]).strip()
        if eff_bottom and eff_bottom.lower() not in base_brief.lower():
            base_brief = f"{base_brief} paired with {eff_bottom}"
        brief = f"{base_brief}, {ext}" if ext else base_brief
        raw_lock = str(cm.get("outfit_lock") or cm["live_action_appearance_brief"][:80]).strip()
        if eff_bottom:
            top_only = re.sub(
                r"\s+and\s+[^,;]+(?:shorts|pants|trousers|jeans|joggers|skirt)[^,;]*$",
                "",
                raw_lock,
                flags=re.IGNORECASE,
            ).strip()
            lock_str = f"{top_only} and {eff_bottom}" if top_only and eff_bottom.lower() not in top_only.lower() else (top_only or eff_bottom)
        else:
            lock_str = raw_lock
        return (brief, lock_str)
    base = re.sub(r",\s*wearing\s+.*$", "", str(cm["live_action_appearance_brief"]), flags=re.IGNORECASE).strip()
    ref_chip = str(cm.get("flow_ref_chip") or "").strip()
    ref_note = (
        f" (preserve exact facial features, age, hair, and proportions from @{ref_chip})"
        if ref_chip and ref_chip in active_p1_chips
        else ""
    )
    ovr_full = outfit_override
    if eff_bottom and eff_bottom.lower() not in ovr_full.lower() and not (_SHORTS_MENTION_RE.search(ovr_full) or _LONG_PANTS_MENTION_RE.search(ovr_full)):
        ovr_full = f"{ovr_full} and {eff_bottom}"
    return (f"{base}{ref_note}, wearing {ovr_full}", ovr_full)

BANNED_VOICE_BREAKING_TERMS: List[str] = [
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
    r"\bhysterical\b",
    r"\byelling\b",
    r"\bshouting\b",
]
BANNED_VOICE_BREAKING_RE = re.compile("|".join(BANNED_VOICE_BREAKING_TERMS), flags=re.IGNORECASE)

PURE_HANOI_NORTHERN_LOCK = (
    "speaks clearly at a comfortable unhurried pace pronouncing every syllable distinctly "
    "in strictly consistent pure Hanoi Northern Vietnamese accent "
    "(chuẩn giọng Hà Nội miền Bắc, tròn vành rõ chữ, tuyệt đối không pha giọng miền Nam)"
)


def _sanitize_delivery_note(note: str) -> str:
    cleaned = str(note or "").strip()
    if not cleaned:
        return "natural everyday affectionate Hanoi conversational tone"
    for pat in BANNED_VOICE_BREAKING_TERMS:
        cleaned = re.sub(pat, "animated steady-pitched", cleaned, flags=re.IGNORECASE)
    return cleaned


RAW_PHONE_AUDIO_LOCK = (
    "Raw unedited consumer smartphone microphone indoor room acoustics: faint everyday apartment fridge/AC hum, "
    "natural close-mic room slap, soft realistic domestic Foley (paper cup rustle, cracker tap, fabric shift). "
    "Strictly NO background music, NO laugh track, NO dramatic movie SFX, NO subtitles, NO on-screen text."
)

RAW_PHONE_OUTDOOR_AUDIO_LOCK = (
    "Raw unedited consumer smartphone outdoor microphone acoustics: light natural open-air breeze across the phone mic, "
    "faint distant Vietnamese park/street ambient hum, crisp close-mic outdoor Foley (stroller wheel roll, plastic cup or wrapper rustle, footsteps on pavement/grass). "
    "Strictly NO background music, NO laugh track, NO dramatic movie SFX, NO subtitles, NO on-screen text."
)


def count_syllables_vi(text: str) -> int:
    cleaned = re.sub(r"[^\w\sÀ-ỹ]", " ", text or "")
    return len([w for w in cleaned.split() if w.strip()])


def build_pilot_ep01_raw_script() -> Dict[str, Any]:
    """Bootstrap Pilot Episode 01 ('Đồng Phạm Phản Bội Lúc 1 Giờ Sáng' — 4 shots, 20s viral Reel)."""
    return {
        "series_slug": "nhat-ky-bo-bim",
        "episode_id": "ep01_dong_pham_phan_boi_2h_sang",
        "title_vi": "Đồng Phạm Phản Bội Lúc 1 Giờ Sáng",
        "title_en": "1AM Snack Accomplice Instant Betrayal",
        "viral_archetype": "accomplice_betrayal",
        "social_caption_vi": "Giao con cho bố trông đêm và cái kết bị bán đứng trong 1 nốt nhạc 😭",
        "target_duration_sec": 20,
        "master_anchor_shot_id": "ep01_sc01_sh01",
        "shots": [
            {
                "shot_id": "ep01_sc01_sh01",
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
                        "position_hint": "left-center hunched sideways at 3/4 oblique angle on the EVA foam playmat",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Suỵt... ăn đi, cấm mách mẹ.",
                        "delivery_note": "low guilty whispered voice with brief nervous exhale, glancing sideways toward the hallway",
                        "action_beat": "hunched sideways holding an open cardboard instant noodle cup in left hand while quietly sneaking a plain baby rice cracker into the baby's chubby fingers with his right hand, keeping shoulders hunched low like a guilty accomplice",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center seated upright at 3/4 angle on the interlocking EVA foam playmat",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1: intently staring down at the rice cracker gripped clumsily in both chubby hands with neutral concentrating baby expression; Beat 2: tiny blink without looking at dad; Beat 3: lifts cracker halfway toward mouth slowly",
                    },
                ],
                "still_composition_brief": (
                    "Caught in-medias-res from 1.8m away at slightly off-level handheld doorway height (NEVER posed facing the camera!): "
                    "on the left-center of the interlocking cream-and-grey EVA foam playmat sits @BoMinh hunched sideways at a 3/4 oblique angle beside a steaming disposable instant-noodle cup and plastic fork, "
                    "leaning conspiratorially toward right-center where chubby 9-month @BeDau sits upright on the foam mat gripping a plain white baby rice cracker with clumsy chubby fingers and staring intently down at the cracker. "
                    "Background shows the worn beige L-sofa with a crumpled white muslin burp cloth tossed over its armrest, a half-open pastel-blue baby wet-wipes pack and toppled clear plastic sippy cup on the playmat edge, "
                    "two stray plastic stacking rings, a slightly crooked off-white balcony sheer curtain, and a low walnut TV stand with a tangled white USB-C cable."
                ),
            },
            {
                "shot_id": "ep01_sc01_sh02",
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
                        "position_hint": "center-right medium-close handheld frame on the EVA foam playmat with dad's cream waffle-knit sleeve edge visible on far left",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.2s): holds the rice cracker still mid-air staring at it neutrally; Beat 2 (1.2s-2.5s): hears a quiet floorboard creak off-camera, freezes completely still for 0.5s and executes one slow unhurried blink; Beat 3 (2.5s-4.0s): slowly shifts dark eyes up toward mom's phone lens then slides into an unmistakable deadpan judgmental baby side-eye toward dad's shoulder on the left — strictly closed relaxed baby lips, zero cartoon smile",
                    }
                ],
                "still_composition_brief": (
                    "Medium-close candid handheld iPhone frame zoomed gently onto chubby 9-month @BeDau seated on the interlocking EVA foam playmat "
                    "holding the plain white rice cracker halfway to his mouth with slightly rumpled soft cream cotton bear-ear snap romper, fine damp baby hair wisps on forehead, "
                    "and faint natural chin moisture; only the soft left edge of @BoMinh's soft cream-white waffle-knit cotton home crewneck sleeve and the instant noodle cup edge remain on far left, "
                    "while the half-open pastel-blue wet-wipes pack, toppled clear sippy cup, and crumpled muslin burp cloth on the beige sofa remain clearly legible in deep smartphone focus behind."
                ),
            },
            {
                "shot_id": "ep01_sc01_sh03",
                "scene_id": "sc01",
                "set_id": "SET_LIVING_PLAYMAT",
                "room_anchor_id": "SET_LIVING_PLAYMAT",
                "lighting_mode": "night",
                "camera_shot_type": "OTS_LOW",
                "camera_rig": "MOM_HANDHELD_PHONE_POV",
                "duration_sec": 5,
                "narrative_phase": "confrontation_caught",
                "characters_left_to_right": [
                    {
                        "id": "char_bo_minh",
                        "position_hint": "left-center turning abruptly 3/4 toward mom's phone camera with chopsticks paused mid-air",
                        "mouth_state": "speaking",
                        "dialogue_vi": "Ơ... con đòi ăn mà em!",
                        "delivery_note": "flustered quiet guilty chuckle-mutter after a quick nervous swallow, keeping voice hushed at 1am",
                        "action_beat": "freezes mid-slurp lowering the noodle cup awkwardly behind his knee, swallows hard, glances quickly down at the baby for backup, then offers a weak guilty half-smile toward mom's phone camera while whispering his flimsy excuse",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center seated beside dad on the EVA playmat looking straight up toward mom's phone camera",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "sits completely unbothered holding the rice cracker in his left fist with a dead-serious unblinking blank baby stare straight at mom's phone camera, lips softly closed and motionless",
                    },
                ],
                "still_composition_brief": (
                    "Candid handheld two-shot stepping one pace closer from mom's standing POV looking slightly down at @BoMinh (left-center) and @BeDau (right-center) on the cluttered EVA foam playmat: "
                    "@BoMinh sits frozen mid-guilt gripping his cardboard instant noodle cup and plastic fork trying awkwardly to tuck it near his leg with wide tired eyes under messy bedhead hair, "
                    "while @BeDau beside him holds the rice cracker with a totally unimpressed blank baby stare up toward the phone lens. "
                    "Identical lived-in room details behind them: beige L-sofa with crumpled white muslin burp cloth, half-open wet-wipes pack, toppled clear sippy cup, and tangled white USB-C charger."
                ),
            },
            {
                "shot_id": "ep01_sc01_sh04",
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
                        "id": "char_bo_minh",
                        "position_hint": "left-center leaning slightly toward baby hoping he stays quiet",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "keeps mouth closed frozen in utter disbelief as his eyes widen and his jaw slowly slackens in quiet betrayal while staring at the baby's pointing finger",
                    },
                    {
                        "id": "char_be_dau",
                        "position_hint": "right-center closer framing on the EVA foam playmat",
                        "mouth_state": "closed",
                        "dialogue_vi": "",
                        "delivery_note": "",
                        "action_beat": "Beat 1 (0.0s-1.5s): pauses silently for 0.5s holding eye contact with mom's phone camera; Beat 2 (1.5s-3.0s): deliberately opens his chubby fingers letting the rice cracker drop straight down onto the EVA foam mat with a tiny dry tap; Beat 3 (3.0s-6.0s): slowly raises his chubby right hand and extends one unmistakable stubby index finger pointing directly at @BoMinh's guilty face on the left while maintaining a 100% serious deadpan expression and letting out one tiny soft satisfied baby grunt",
                    },
                ],
                "still_composition_brief": (
                    "Tight handheld medium-close two-shot capturing the instant betrayal payoff on the EVA foam playmat: "
                    "on the right-center, chubby 9-month @BeDau sits upright with a completely deadpan serious face having just let the white rice cracker fall onto the mat in front of his knees, "
                    "starting to lift his chubby right hand toward left-center where @BoMinh in his soft cream-white waffle-knit cotton home crewneck watches nervously with a frozen guilty expression and closed lips, noodle cup still awkwardly in his lap. "
                    "Same lived-in living room cues visible in crisp deep smartphone focus: half-open wet-wipes pack, toppled clear sippy cup, crumpled muslin burp cloth on beige sofa."
                ),
            },
        ],
    }


def _parse_hex_rgb(hex_col: str, fallback: Tuple[int, int, int] = (96, 165, 250)) -> Tuple[int, int, int]:
    h = str(hex_col or "").lstrip("#")
    if len(h) == 6:
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except ValueError:
            pass
    return fallback


def _render_portrait_framing_guide(
    out_path: Path,
    shot: Dict[str, Any],
    roster_map: Dict[str, Dict[str, Any]],
    room_info: Optional[Dict[str, Any]] = None,
    resolved_room_chip: str = "",
) -> None:
    """
    Create a crisp 720x1280 9:16 metric perspective room & character spatial layout blueprint
    (nkbb-06) showing floor horizon, fixed architectural furniture landmarks at true physical
    cm heights, Left-to-Right metric-scaled character silhouettes, 180-degree axis vectors,
    and Northern voice lock headers.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (720, 1280), (20, 24, 32))
    draw = ImageDraw.Draw(img)
    rinfo = room_info or {}

    # Camera vertical framing scale by shot type (cm mapped onto floor-to-ceiling band y=1080..220)
    shot_type = str(shot.get("camera_shot_type") or "STANDARD_WIDE").upper()
    floor_y = 1120
    ceil_y = 200
    span_px = floor_y - ceil_y  # 920 px
    if shot_type in ("REACTION_CUTAWAY", "MACRO_INSERT"):
        visible_cm = 125.0
    elif str(shot.get("camera_rig") or "") == "BABY_EYE_LEVEL_HANDHELD_POV":
        visible_cm = 185.0
    elif shot_type in ("OTS_LOW", "MEDIUM_TWO_SHOT"):
        visible_cm = 205.0
    else:
        visible_cm = 275.0

    def cm_to_y(cm_val: float) -> int:
        return max(150, min(1150, int(floor_y - (cm_val / visible_cm) * span_px)))

    # Perspective floor trapezoid (warm oak floor zone)
    horizon_y = cm_to_y(135.0 if visible_cm >= 200 else 82.0)
    draw.polygon([(0, 1280), (720, 1280), (650, horizon_y + 180), (70, horizon_y + 180)], fill=(30, 34, 44))
    draw.line([(0, floor_y), (720, floor_y)], fill=(78, 92, 114), width=2)

    # Rule-of-thirds & 1.2-deg handheld horizon reference
    for x in (240, 480):
        draw.line([(x, 145), (x, 1220)], fill=(42, 48, 60), width=1)
    for y in (426, 853):
        draw.line([(0, y), (720, y)], fill=(42, 48, 60), width=1)
    draw.line([(0, horizon_y - 7), (720, horizon_y + 8)], fill=(86, 118, 152), width=2)

    # Metric height ruler along left gutter
    for mark_cm in (26, 43, 48, 75, 88, 102, 156, 176, 210):
        if mark_cm <= visible_cm:
            my = cm_to_y(mark_cm)
            draw.line([(8, my), (34, my)], fill=(100, 116, 139), width=1)
            draw.text((38, my - 6), f"{mark_cm}cm", fill=(100, 116, 139))

    # Draw fixed room architectural furniture landmarks at true metric heights
    for lm in rinfo.get("landmarks_metric") or []:
        lx1 = int(float(lm.get("x_norm", 0.1)) * 720)
        lw = int(float(lm.get("width_norm", 0.25)) * 720)
        lx2 = min(706, lx1 + lw)
        h_cm = float(lm.get("height_cm", 60))
        ly1 = cm_to_y(h_cm)
        rgb = _parse_hex_rgb(lm.get("color_hex", "#94A3B8"), (148, 163, 184))
        fill_dim = (rgb[0] // 5 + 14, rgb[1] // 5 + 16, rgb[2] // 5 + 20)
        draw.rectangle([(lx1, ly1), (lx2, floor_y)], fill=fill_dim, outline=rgb, width=2)
        if lm.get("seat_cm"):
            sy = cm_to_y(float(lm["seat_cm"]))
            draw.line([(lx1 + 2, sy), (lx2 - 2, sy)], fill=rgb, width=1)
        draw.text((lx1 + 6, ly1 + 6), str(lm.get("label", ""))[:26], fill=rgb)

    # Header badge with Room Chip, Rig, Shot Type, and Axis Lock
    draw.rectangle([(16, 14), (704, 136)], fill=(14, 18, 26), outline=(96, 128, 168), width=2)
    draw.text((28, 24), f"SHOT: {shot['shot_id']} | {shot_type} | {shot['duration_sec']}s | {shot.get('lighting_mode', 'day').upper()}", fill=(241, 245, 249))
    draw.text((28, 52), f"ROOM PLATE: {resolved_room_chip or rinfo.get('ref_chip', shot['set_id'])} | RIG: {shot['camera_rig']}", fill=(147, 197, 253))
    chars = shot.get("characters_left_to_right") or []
    speaker = next((c for c in chars if c.get("mouth_state") == "speaking"), None)
    sp_txt = f"SPEAKER (Hanoi North): {roster_map[speaker['id']]['flow_voice_ingredient']}" if speaker else "SILENT VISUAL COMEDY (0 words)"
    draw.text((28, 80), f"180-DEG AXIS L->R: {' -> '.join(roster_map[c['id']]['handle_pascal'] for c in chars)}", fill=(250, 204, 21))
    draw.text((28, 106), sp_txt, fill=(134, 239, 172))

    # Draw Left-to-Right metric-proportioned character silhouettes + eyeline arrow
    n = max(1, len(chars))
    centers: List[Tuple[int, int]] = []
    for idx, ch in enumerate(chars):
        cid = ch["id"]
        cmeta = roster_map.get(cid, {})
        rgb = _parse_hex_rgb(str(cmeta.get("default_dummy_hex") or "#60A5FA"))
        cx = int((idx + 1) * (720 / (n + 1)))

        # Use seated height if baby or sitting on playmat, else standing height_cm
        pos_low = str(ch.get("position_hint") or "").lower()
        if cid == "char_be_dau":
            eff_h_cm = float(cmeta.get("seated_height_cm") or 44)
            bw = 170 if visible_cm <= 150 else 130
        elif cid == "char_cun_mochi":
            eff_h_cm = float(cmeta.get("height_cm") or 26)
            bw = 120
        elif any(k in pos_low for k in ("sit", "hunched", "playmat", "sofa", "kneel")):
            eff_h_cm = float(cmeta.get("height_cm") or 165) * 0.54
            bw = 210 if visible_cm <= 210 else 175
        else:
            eff_h_cm = float(cmeta.get("height_cm") or 165)
            bw = 200 if visible_cm <= 210 else 160

        by2 = floor_y
        by1 = cm_to_y(eff_h_cm)
        bx1 = max(24, cx - bw // 2)
        bx2 = min(696, cx + bw // 2)

        # Silhouette body + head marker
        draw.rectangle([(bx1, by1), (bx2, by2)], outline=rgb, width=4)
        head_r = max(18, min(40, (by2 - by1) // 6))
        draw.ellipse([(cx - head_r, by1 + 6), (cx + head_r, by1 + 6 + head_r * 2)], outline=rgb, width=3)
        centers.append((cx, by1 + 6 + head_r))

        mouth = ch.get("mouth_state", "closed").upper()
        tag = f"{cmeta.get('handle_pascal', cid)} [{int(round(eff_h_cm))}cm]"
        draw.rectangle([(bx1, max(144, by1 - 44)), (min(700, bx1 + max(bw, 210)), by1 - 2)], fill=(15, 20, 30), outline=rgb, width=1)
        draw.text((bx1 + 6, max(146, by1 - 40)), tag, fill=rgb)
        draw.text((bx1 + 6, max(164, by1 - 22)), f"LIPS: {mouth}", fill=(250, 204, 21) if mouth == "SPEAKING" else (203, 213, 225))

    if len(centers) >= 2:
        p0, p1 = centers[0], centers[-1]
        draw.line([p0, p1], fill=(250, 204, 21), width=2)
        draw.text(((p0[0] + p1[0]) // 2 - 42, (p0[1] + p1[1]) // 2 - 18), "EYELINE AXIS", fill=(250, 204, 21))

    # Footer scale reminder
    draw.rectangle([(16, 1185), (704, 1264)], fill=(14, 18, 26), outline=(71, 85, 105), width=1)
    draw.text((28, 1196), "NKBB-06 SCALE CAGE: Mochi 26cm < Sofa 43cm ~= BeDau(sit) 44cm < TV 48cm", fill=(148, 163, 184))
    draw.text((28, 1222), "Highchair 72cm < Table 75cm < Crib 88cm < ChiKem 102cm < BaMai 156cm < MeLinh 162cm < BoMinh 176cm", fill=(148, 163, 184))

    img.save(out_path, format="PNG")


def _audit_anti_ai_and_story(
    raw_script: Dict[str, Any],
    compiled_shots: List[Dict[str, Any]],
    ep_dir: Optional[Path] = None,
) -> List[str]:
    """Run Gate 1 (Story/Reels Hook + 06b FB Reels Copy Gate) & Gate 2 (Anti-AI / Anti-Clay Token Firewall) audits."""
    errors: List[str] = []
    if not compiled_shots:
        return ["No shots in raw_script.json"]

    # Skill 06b / nkbb-01 / nkbb-08 single-Reel completion sweet spot (supports tight 3-shot 10-14s & 4-shot 15-24s)
    total_dur = sum(int(s.get("duration_sec") or 0) for s in compiled_shots)
    if not (10 <= total_dur <= 35):
        errors.append(f"[06b-FB-REELS] Total duration {total_dur}s outside single-Reel sweet spot [10..35]s")
    first_sh = compiled_shots[0]
    if str(first_sh.get("narrative_phase") or "") != "hook_in_medias_res":
        errors.append(f"[06b-FB-REELS] Shot 1 narrative_phase must be 'hook_in_medias_res' (got '{first_sh.get('narrative_phase')}')")
    if len(str(first_sh.get("still_composition_brief") or "").strip()) < 100:
        errors.append("[06b-FB-REELS] Shot 1 still_composition_brief too short (< 100 chars) for mute-legible 0.0-1.5s visual hook")

    cap_vi = str(raw_script.get("social_caption_vi") or "").strip()
    if not cap_vi:
        errors.append("[06b-FB-REELS] social_caption_vi is empty")
    elif len(cap_vi) > 120:
        errors.append(f"[06b-FB-REELS] social_caption_vi too long ({len(cap_vi)} > 120 chars)")
    if "#" in cap_vi:
        errors.append("[06b-FB-REELS] social_caption_vi must NOT embed hashtags (06b attaches strictly 3 niche tags)")
    if FB_EXTERNAL_URL_RE.search(cap_vi):
        errors.append("[06b-FB-REELS] social_caption_vi must NOT contain external URLs")
    m_bait = FB_ENGAGEMENT_BAIT_RE.search(cap_vi)
    if m_bait:
        errors.append(f"[06b-FB-REELS] social_caption_vi triggers Meta engagement-bait rule: '{m_bait.group(0)}'")

    # Skill nkbb-08 Breakout Gate (enforced on ep25+ or explicit nkbb_08_breakout=true so untouched historical ep01..ep24 remain Gate-0 compatible)
    m_ep_num = re.match(r"^ep(\d+)", str(raw_script.get("episode_id") or ""), flags=re.IGNORECASE)
    ep_num_val = int(m_ep_num.group(1)) if m_ep_num else 0
    if ep_num_val >= 25 or bool(raw_script.get("nkbb_08_breakout")):
        first_ct = str(first_sh.get("camera_shot_type") or "").upper()
        if first_ct in ("STANDARD_WIDE", "TWO_TIER_ENSEMBLE"):
            errors.append(
                f"[NKBB-08-HOOK] Shot 1 camera_shot_type '{first_ct}' violates Law 1 — ep25+ must open in child-eye-level medium/close framing (MEDIUM_TWO_SHOT / OTS_LOW / REACTION_CUTAWAY)"
            )
        if len(cap_vi) > 95:
            errors.append(f"[NKBB-08-NO-SPOILER] social_caption_vi too long for 1-line curiosity hook ({len(cap_vi)} > 95 chars)")
        m_spoil = re.search(
            r"(?i)(?:cuỗm\s+sạch|ăn\s+sạch|cướp\s+mất|bóc\s+mẽ|tố\s+giác|bán\s+đứng)",
            cap_vi,
        )
        if m_spoil:
            errors.append(
                f"[NKBB-08-NO-SPOILER] social_caption_vi spoils the twist ('{m_spoil.group(0)}') — tease setup only and hide the ending!"
            )

        # Law 6A [NKBB-08-OCCLUSION-PHYSICS]: ban disembodied frame-edge hands/sleeves/arms without torso orientation
        edge_hand_re = re.compile(
            r"(?i)(?:(?:far-(?:left|right)|frame)\s+edge\s+shows\b[^.;]{0,120}\b(?:fingers?|hand)\s+holding\b"
            r"|cropped\s+(?:cleanly\s+)?off-frame[^.;]{0,120}\bonly\b[^.;]{0,80}\b(?:fingers?|hand)\s+holding\b"
            r"|\bedge\s+of\b[^.;]{0,90}\b(?:sleeve|arm|hand|pinafore)\b[^.;]{0,90}\bvisible\s+on\s+far\s+(?:left|right)\b)"
        )
        for sh_occ in compiled_shots:
            occ_txt = " ".join(
                [str(sh_occ.get("still_composition_brief") or "")]
                + [str(c.get("position_hint") or "") for c in (sh_occ.get("characters_left_to_right") or [])]
            )
            if edge_hand_re.search(occ_txt):
                errors.append(
                    f"[NKBB-08-OCCLUSION-PHYSICS] [{sh_occ['shot_id']}] Never prompt disembodied frame-edge hands/sleeves holding props "
                    f"(causes diffusion models to distort arm identity or invert behind-the-back hiding); keep full torso in characters_left_to_right or omit redundant insert!"
                )
            for c_occ in sh_occ.get("characters_left_to_right") or []:
                if re.search(r"(?i)\bpry(?:ing)?\s+(?:at|open)\s+the\s+lid\b", str(c_occ.get("action_beat") or "")):
                    errors.append(
                        f"[NKBB-08-SINGLE-CAVITY-PROP] [{sh_occ['shot_id']}] Never animate 'prying at/open the lid' mid-clip "
                        f"(causes Veo/Omni 2-compartment tin morphing); start with a single-cavity open tin and flat lid already resting on the mat!"
                    )

            # Law 6C [NKBB-08-NO-UNANCHORED-CHAR]: forbid depicting/mentioning visible off-list characters or intruding limbs
            present_ids_occ = {str(c.get("id") or "") for c in (sh_occ.get("characters_left_to_right") or [])}
            occ_full_txt = " ".join(
                [str(sh_occ.get("still_composition_brief") or "")]
                + [
                    f"{c.get('position_hint') or ''} {c.get('action_beat') or ''}"
                    for c in (sh_occ.get("characters_left_to_right") or [])
                ]
            )
            cleaned_occ_txt = re.sub(
                r"\([^)]*(?:cropped|outside\s+the\s+frame)[^)]*\)", "", occ_full_txt, flags=re.IGNORECASE
            )
            cleaned_occ_txt = re.sub(
                r"\bmom(?:'s)?\s+(?:phone|camera|lens|standing\s+pov|handheld)\b", "", cleaned_occ_txt, flags=re.IGNORECASE
            )
            unanchored_char_rules = [
                ("char_bo_minh", r"(?i)(?:@BoMinh\b|\bdad's\s+(?:hand|arm|sleeve|sock|elbow|shoulder)\b)"),
                ("char_me_linh", r"(?i)(?:@MeLinh\b|\bmom's\s+(?:hand|arm|sleeve|elbow|shoulder)\b|\bmom\s+(?:is\s+)?peeking\b)"),
                ("char_chi_kem", r"(?i)(?:@ChiKem\b|\bsister's\s+(?:hand|arm|sleeve|fingers|elbow|shoulder)\b)"),
                ("char_ba_mai", r"(?i)(?:@BaMai\b|\bgrandma's\s+(?:hand|arm|sleeve|elbow|shoulder)\b)"),
                ("char_cun_mochi", r"(?i)@ThuCungMochi\b"),
            ]
            for req_cid, req_rx in unanchored_char_rules:
                if req_cid not in present_ids_occ:
                    m_un = re.search(req_rx, cleaned_occ_txt)
                    if m_un:
                        errors.append(
                            f"[NKBB-08-NO-UNANCHORED-CHAR] [{sh_occ['shot_id']}] References '{m_un.group(0)}' while '{req_cid}' "
                            f"is absent from characters_left_to_right (causes wrong identity or disembodied limb); add '{req_cid}' or remove the mention!"
                        )

            # Law 6D [NKBB-08-BEDROOM-AXIS]: SET_BEDROOM_CRIB doorway is strictly LEFT, crib + window are RIGHT
            if str(sh_occ.get("set_id") or "").upper() == "SET_BEDROOM_CRIB":
                if re.search(r"(?i)\b(?:right\s+doorway|toward\s+the\s+right\s+doorway|doorway\s+on\s+(?:the\s+)?right)\b", occ_full_txt):
                    errors.append(
                        f"[NKBB-08-BEDROOM-AXIS] [{sh_occ['shot_id']}] SET_BEDROOM_CRIB doorway is strictly on the LEFT (crib + window are on the RIGHT)!"
                    )

            # Law 6E [NKBB-08-SINGLE-SIDE-MIRROR]: any mirror shot must lock single reflective face + solid opaque backing board
            sb_occ_txt = str(sh_occ.get("still_composition_brief") or "")
            if re.search(r"(?i)\bmirror\b", sb_occ_txt):
                has_single_face = bool(
                    re.search(r"(?i)(?:single-sided|strictly\s+one\s+reflective|one\s+single\s+front\s+reflective)", sb_occ_txt)
                )
                has_solid_back = bool(re.search(r"(?i)solid\s+opaque", sb_occ_txt))
                if not (has_single_face and has_solid_back):
                    errors.append(
                        f"[NKBB-08-SINGLE-SIDE-MIRROR] [{sh_occ['shot_id']}] Mirror shots must explicitly specify a single-sided reflective front face "
                        f"AND a 'solid opaque' wooden backing board so Nano Banana/Veo never renders a 2-sided or transparent mirror!"
                    )

        # Law 6B [NKBB-08-QA-ADJACENCY]: forbid silent theft cutaway breaking direct Question (?) -> Denial adjacency
        for idx_q in range(len(compiled_shots) - 2):
            sh_q, sh_mid, sh_a = compiled_shots[idx_q], compiled_shots[idx_q + 1], compiled_shots[idx_q + 2]
            q_sp = [c for c in (sh_q.get("characters_left_to_right") or []) if c.get("mouth_state") == "speaking"]
            mid_sp = [c for c in (sh_mid.get("characters_left_to_right") or []) if c.get("mouth_state") == "speaking"]
            a_sp = [c for c in (sh_a.get("characters_left_to_right") or []) if c.get("mouth_state") == "speaking"]
            if len(q_sp) == 1 and "?" in str(q_sp[0].get("dialogue_vi") or "") and len(mid_sp) == 0 and len(a_sp) == 1:
                mid_txt = " ".join(
                    [str(sh_mid.get("still_composition_brief") or "")]
                    + [str(c.get("action_beat") or "") for c in (sh_mid.get("characters_left_to_right") or [])]
                )
                a_line = str(a_sp[0].get("dialogue_vi") or "")
                if re.search(r"(?i)\b(?:takes|steals|grabs|snatches|eats)\s+the\b", mid_txt) and re.search(
                    r"(?i)(?:đâu\s+có|đâu\s+ăn|không\s+có|làm\s+gì\s+có|đọc\s+sách)", a_line
                ):
                    errors.append(
                        f"[NKBB-08-QA-ADJACENCY] Silent shot '{sh_mid['shot_id']}' prematurely executes/spoils the theft between "
                        f"Question ('{sh_q['shot_id']}') and Denial ('{sh_a['shot_id']}') — cut directly from Question -> Denial (3-shot tight cut)!"
                    )

    s_tag = str(raw_script.get("seasonal_hashtag") or "").strip()
    if s_tag:
        if not re.fullmatch(r"#[A-Za-z0-9_]+", s_tag):
            errors.append(f"[01b-SEASONAL] Invalid seasonal_hashtag format (must be #AsciiTag, no spaces): '{s_tag}'")
        elif s_tag.lower() in FB_BANNED_SPAM_HASHTAGS:
            errors.append(f"[01b-SEASONAL] seasonal_hashtag '{s_tag}' is a banned generic spam tag on Facebook Reels")

    if ep_dir is not None:
        pm_path = ep_dir / "packaging_meta.json"
        if pm_path.exists():
            try:
                pm = json.loads(pm_path.read_text(encoding="utf-8"))
                hl1 = str(pm.get("hook_line1") or "").strip()
                hl2 = str(pm.get("hook_line2") or "").strip()
                if hl1 or hl2:
                    comb_len = len(f"{hl1} {hl2}".strip())
                    if comb_len > 86:
                        errors.append(
                            f"[06b-FB-REELS] packaging_meta hook_line1+hook_line2 too long ({comb_len} > 86 chars) for Meta 876px safe width"
                        )
            except Exception as exc:
                errors.append(f"[06b-FB-REELS] Invalid packaging_meta.json: {exc}")

    silent_count = 0
    max_consec_wide = 0
    cur_wide = 0
    non_wide = 0

    for sh in compiled_shots:
        sid = sh["shot_id"]
        chars = sh.get("characters_left_to_right") or []
        speakers = [c for c in chars if c.get("mouth_state") == "speaking"]
        if len(speakers) > 1:
            errors.append(f"[{sid}] >1 speaker in a single clip ({len(speakers)} speakers)")
        if len(speakers) == 0:
            silent_count += 1
        else:
            sp = speakers[0]
            syl = count_syllables_vi(sp.get("dialogue_vi") or "")
            if syl > 10:
                errors.append(f"[{sid}] Dialogue too long for candid Reel ({syl} syllables > 10 cap): '{sp.get('dialogue_vi')}'")
            if sp["id"] == "char_be_dau":
                errors.append(f"[{sid}] 9-month baby @BeDau must NEVER have spoken adult dialogue")

        ct = str(sh.get("camera_shot_type") or "STANDARD_WIDE").upper()
        if ct in ("STANDARD_WIDE", "TWO_TIER_ENSEMBLE"):
            cur_wide += 1
            max_consec_wide = max(max_consec_wide, cur_wide)
        else:
            cur_wide = 0
            non_wide += 1

        p1 = sh["prompts"]["nano_banana_start_prompt"]
        p2 = sh["prompts"]["veo_video_prompt"]
        for tag, txt in (("Phase1", p1), ("Phase2", p2)):
            for rx, desc in BANNED_AI_SHEEN_AND_CLAY_PATTERNS:
                if re.search(rx, txt, re.I):
                    errors.append(f"[{sid} {tag}] Anti-AI/Anti-Clay Firewall hit: {desc}")

        if "24mm" not in p1.lower():
            errors.append(f"[{sid} Phase1] Missing smartphone 24mm ISP optics anchor")
        if "24fps" not in p2.lower():
            errors.append(f"[{sid} Phase2] Missing real-time 24fps capture anchor")
        if "strictly no background music" not in p2.lower():
            errors.append(f"[{sid} Phase2] Missing dry smartphone audio / NO background music lock")
        if len(speakers) == 1:
            if "pure hanoi northern vietnamese accent" not in p2.lower():
                errors.append(f"[{sid} Phase2] Missing Pure Hanoi Northern Vietnamese accent lock")
            m_vb = BANNED_VOICE_BREAKING_RE.search(p2)
            if m_vb:
                errors.append(f"[{sid} Phase2] Voice-breaking token '{m_vb.group(0)}' violates 4-layer Northern voice lock")

    if max_consec_wide > 2:
        errors.append(f"max_consec_wide={max_consec_wide} exceeds ceiling 2")
    if silent_count / max(1, len(compiled_shots)) < 0.25:
        errors.append(f"Silent visual-comedy shot ratio too low ({silent_count}/{len(compiled_shots)} < 25%)")
    if non_wide / max(1, len(compiled_shots)) < 0.50:
        errors.append(f"Non-wide medium/close shot ratio too low ({non_wide}/{len(compiled_shots)} < 50%)")

    # Gate 2 [BOTTOM-CONTINUITY]: ensure no character mixes shorts and long pants within the same episode
    ep_bottoms_raw = raw_script.get("episode_bottom_garments") or {}
    char_bottom_cats: Dict[str, Dict[str, List[str]]] = {}
    for cid, btxt in ep_bottoms_raw.items():
        clean_b = _strip_negated_garment_clauses(str(btxt))
        if _SHORTS_MENTION_RE.search(clean_b):
            char_bottom_cats.setdefault(str(cid), {}).setdefault("shorts", []).append("episode_bottom_garments")
        if _LONG_PANTS_MENTION_RE.search(clean_b):
            char_bottom_cats.setdefault(str(cid), {}).setdefault("long_pants", []).append("episode_bottom_garments")
    for sh in compiled_shots:
        sid = sh["shot_id"]
        for ch in sh.get("characters_left_to_right") or []:
            cid = str(ch.get("id") or "")
            hint_txt = _strip_negated_garment_clauses(f"{ch.get('position_hint') or ''} {ch.get('action_beat') or ''}")
            if _SHORTS_MENTION_RE.search(hint_txt):
                char_bottom_cats.setdefault(cid, {}).setdefault("shorts", []).append(sid)
            if _LONG_PANTS_MENTION_RE.search(hint_txt):
                char_bottom_cats.setdefault(cid, {}).setdefault("long_pants", []).append(sid)
    for cid, cats in char_bottom_cats.items():
        if "shorts" in cats and "long_pants" in cats:
            errors.append(
                f"[BOTTOM-CONTINUITY] Character '{cid}' mixes shorts ({cats['shorts']}) and long pants ({cats['long_pants']}) within the same episode!"
            )

    return errors


def _tokenize_vi(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9À-ỹ]+", (text or "").lower())
    bigrams = {f"{words[i]}_{words[i + 1]}" for i in range(len(words) - 1)}
    return set(words) | bigrams


def _audit_and_update_cross_episode_dedup(
    sdir: Path,
    episode_id: str,
    raw_script: Dict[str, Any],
    compiled_shots: List[Dict[str, Any]],
) -> List[str]:
    """
    Enforce nkbb-05 Cross-Episode Anti-Duplication Laws against `.harness/content_dedup_ledger.json`:
      1. Archetype cooldown (>=3 episodes)
      2. Hero prop/snack cooldown (>=5 episodes)
      3. Payoff gesture cooldown (>=4 episodes)
      4. Dialogue & caption Jaccard similarity < 0.28 across all historical episodes
      5. Max 2 consecutive episodes in identical room + lighting
    """
    ledger_path = sdir / ".harness" / "content_dedup_ledger.json"
    if ledger_path.exists():
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    else:
        ledger = {
            "series_slug": sdir.name,
            "rules": {
                "archetype_cooldown_episodes": 3,
                "hero_prop_cooldown_episodes": 5,
                "payoff_gesture_cooldown_episodes": 4,
                "max_dialogue_caption_jaccard": 0.28,
                "max_consecutive_same_room_lighting": 2,
            },
            "episodes": [],
        }

    rules = ledger.get("rules") or {}
    arch_cd = int(rules.get("archetype_cooldown_episodes", 3))
    prop_cd = int(rules.get("hero_prop_cooldown_episodes", 5))
    payoff_cd = int(rules.get("payoff_gesture_cooldown_episodes", 4))
    max_jac = float(rules.get("max_dialogue_caption_jaccard", 0.28))
    max_consec_room = int(rules.get("max_consecutive_same_room_lighting", 2))

    existing_eps = list(ledger.get("episodes") or [])
    existing_idx = next((i for i, e in enumerate(existing_eps) if e.get("episode_id") == episode_id), None)
    if existing_idx is not None:
        prior_chrono = existing_eps[:existing_idx]
        other_eps = [e for i, e in enumerate(existing_eps) if i != existing_idx]
    else:
        prior_chrono = existing_eps
        other_eps = existing_eps

    cur_arch = str(raw_script.get("viral_archetype") or "").strip().lower()
    cur_prop = str(raw_script.get("hero_prop_tag") or "").strip().lower()
    cur_payoff = str(raw_script.get("payoff_gesture_tag") or "").strip().lower()
    first_sh = compiled_shots[0] if compiled_shots else {}
    cur_room_light = f"{first_sh.get('set_id', 'SET_LIVING_PLAYMAT')}:{first_sh.get('lighting_mode', 'day')}"
    cur_lines = [
        str(c.get("dialogue_vi") or "").strip()
        for s in compiled_shots
        for c in (s.get("characters_left_to_right") or [])
        if str(c.get("dialogue_vi") or "").strip()
    ]
    cur_cap = str(raw_script.get("social_caption_vi") or "").strip()
    cur_tokens = _tokenize_vi(" ".join(cur_lines + [cur_cap]))

    errors: List[str] = []
    if cur_arch and any(str(e.get("viral_archetype") or "").lower() == cur_arch for e in prior_chrono[-arch_cd:]):
        errors.append(f"[DEDUP-GATE] viral_archetype '{cur_arch}' already used within last {arch_cd} episodes!")
    if cur_prop and any(str(e.get("hero_prop_tag") or "").lower() == cur_prop for e in prior_chrono[-prop_cd:]):
        errors.append(f"[DEDUP-GATE] hero_prop_tag '{cur_prop}' already used within last {prop_cd} episodes!")
    if cur_payoff and any(str(e.get("payoff_gesture_tag") or "").lower() == cur_payoff for e in prior_chrono[-payoff_cd:]):
        errors.append(f"[DEDUP-GATE] payoff_gesture_tag '{cur_payoff}' already used within last {payoff_cd} episodes!")
    if len(prior_chrono) >= max_consec_room and all(
        str(e.get("room_lighting_key") or "") == cur_room_light for e in prior_chrono[-max_consec_room:]
    ):
        errors.append(f"[DEDUP-GATE] Room/lighting '{cur_room_light}' repeated >{max_consec_room} consecutive episodes!")

    for prev in other_eps:
        prev_tokens = _tokenize_vi(" ".join((prev.get("dialogue_lines") or []) + [str(prev.get("social_caption_vi") or "")]))
        if cur_tokens and prev_tokens:
            jac = len(cur_tokens & prev_tokens) / max(1, len(cur_tokens | prev_tokens))
            if jac >= max_jac:
                errors.append(
                    f"[DEDUP-GATE] Dialogue/caption Jaccard similarity {jac:.2f} >= {max_jac:.2f} against '{prev['episode_id']}'!"
                )

    if not errors:
        entry = {
            "episode_id": episode_id,
            "title_vi": raw_script.get("title_vi", ""),
            "viral_archetype": cur_arch,
            "hero_prop_tag": cur_prop,
            "payoff_gesture_tag": cur_payoff,
            "room_lighting_key": cur_room_light,
            "cast_ids": sorted({c["id"] for s in compiled_shots for c in (s.get("characters_left_to_right") or [])}),
            "dialogue_lines": cur_lines,
            "social_caption_vi": cur_cap,
        }
        if existing_idx is not None:
            existing_eps[existing_idx] = entry
        else:
            existing_eps.append(entry)
        ledger["episodes"] = existing_eps
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return errors


CANDIDATE_BRIEF_CATALOG: Dict[str, Dict[str, Tuple[str, str]]] = {
    "char_be_dau": {
        "A": ("BABY_A.png", "irresistibly adorable chubby 9-month East Asian baby with rosy milky-fair mochi cheeks, huge sparkling dark round boba eyes with natural lashes, soft fluffy baby hair tuft, sweet tiny smile showing two tiny lower milk teeth, chubby wrist rolls, wearing a soft cream cotton bear-ear snap romper"),
        "B": ("BABY_B.png", "irresistibly adorable chubby 10-month East Asian baby with deep sweet cheek dimples, crescent smiling dark eyes, soft fluffy baby bangs, cute pink Cupid's-bow lips, wearing a pastel butter-yellow cotton overall romper"),
        "C": ("BABY_C.png", "super cute round-faced 9-month East Asian baby with big double-eyelid sparkling curious eyes, pinchable chubby cheeks, adorable wrist rolls, curious slightly pouty lips, wearing a pastel mint-green cotton baby romper"),
    },
    "char_bo_minh": {
        "A": ("DAD_A.png", "handsome 27-year-old East Asian young dad, clean-shaven clear natural skin texture, straight nose bridge, warm affectionate double-eyelid smiling eyes with a gentle dimple, stylish natural fluffy dark layered hair, lean-fit build wearing a soft cream-white waffle-knit cotton home crewneck"),
        "B": ("DAD_B.png", "handsome 28-year-old East Asian young dad wearing lightweight thin silver-titanium round-frame glasses, clean sharp yet gentle facial features, warm doting playful half-smile, neat natural dark hair, wearing a soft pastel slate-blue cotton knit home T-shirt"),
        "C": ("DAD_C.png", "handsome youthful 26-year-old East Asian young dad with a bright sunshine boyish smile, clean neat brows, fresh short natural black hair, expressive lovable playful eyes, wearing a clean light sage-grey casual cotton home T-shirt"),
    },
    "char_me_linh": {
        "A": ("MOM_A.png", "very pretty cute 25-year-old East Asian young mom, sweet oval face, clear radiant natural skin texture, big bright crescent-smiling dark eyes, delicate nose, soft rosy lips, chestnut-brown long hair clipped half-up with a cream claw clip and soft face-framing wisps, wearing a soft blush-cream home knit cardigan over a white tee"),
        "B": ("MOM_B.png", "adorable youthful 25-year-old East Asian young mom with cute baby-face charm, shoulder-length soft inward-curled dark bob hair with airy wispy bangs, big sparkling eyes, cute small cheek dimples, wearing a soft butter-cream cotton home T-shirt"),
        "C": ("MOM_C.png", "pretty radiant 26-year-old East Asian young mom with sweet bright features, casual high ponytail with natural wispy strands at temples, warm playful smile, wearing a soft oat-beige cotton lounge set"),
    },
    "char_chi_kem": {
        "A": ("SIS_A.png", "adorable 4-year-old East Asian little girl with double round space-bun hair, rosy chubby cheeks, big sparkling mischievous eyes, wearing a soft peach-cream cotton home pinafore dress over white tee"),
        "B": ("SIS_B.png", "adorable 4-year-old East Asian little girl with cute short bob hair and wispy forehead bangs, round pinchable cheeks, playful lively eyes, wearing a pastel butter-yellow cotton home T-shirt with tiny bear print"),
        "C": ("SIS_C.png", "adorable 4-year-old East Asian little girl with two neat small braids, sweet dimpled smile, warm caring big-sister eyes, wearing a soft baby-blue and cream cotton home set"),
    },
    "char_ba_mai": {
        "A": ("GRANDMA_A.png", "youthful kind-faced 54-year-old East Asian grandmother with bright natural rosy skin, warm smiling crinkle-eyes, neat dark hair with subtle natural silver strands gathered in a soft low bun, wearing a neat cream knit home cardigan"),
        "B": ("GRANDMA_B.png", "warm cheerful 56-year-old East Asian grandmother with round kind face, thin lightweight reading glasses, amused affectionate eyes, neat soft short perm hair, wearing a soft dusty-rose linen home blouse"),
        "C": ("GRANDMA_C.png", "youthful warm 53-year-old East Asian grandmother with bright affectionate smile, natural shoulder-length hair, wearing a soft sage-mint and beige linen home blouse"),
    },
    "char_cun_mochi": {
        "A": ("PET_A.png", "adorable real living quadrupedal short-legged Pembroke Welsh Corgi with plump golden-and-white fluffy coat, big upright ears, round sparkling dark eyes, strictly on four real dog paws"),
        "B": ("PET_B.png", "adorable real living quadrupedal fluffy cream-white Pomeranian house dog shaped like a soft cotton ball with bright dark button eyes and happy grin, strictly on four real dog paws"),
        "C": ("PET_C.png", "adorable real living quadrupedal chubby golden-cream short-legged Munchkin British Shorthair house cat with round mochi cheeks and big sparkling amber-dark eyes, strictly on four real cat paws"),
    },
}


CANDIDATE_METADATA_OVERRIDES: Dict[str, Dict[str, Dict[str, Any]]] = {
    "char_be_dau": {
        "A": {
            "name_vi": "Bé Đậu (9 Tháng Tuổi — Má Bánh Bao, Mắt Tròn Boba, Cười Hé 2 Răng Sữa)",
            "age_label": "irresistibly adorable chubby 9-month-old East Asian Vietnamese baby boy",
            "height_cm": 71,
            "seated_height_cm": 44,
            "outfit_lock": "soft cream cotton bear-ear snap-button baby romper",
            "gemini_voice": "non_verbal_infant",
            "accent_lock": "non_verbal_infant_hanoi_home",
            "immutable_vocal_anchor": "adorable natural 9-month-old infant soft sweet coos and tiny bubbly giggles, strictly non-verbal baby sounds",
        }
    },
    "char_bo_minh": {
        "A": {
            "name_vi": "Bố Minh (27 Tuổi — Đẹp Trai Ấm Áp, Má Lúm Nhẹ, Áo Waffle Kem)",
            "age_label": "handsome warm 27-year-old East Asian Vietnamese young father",
            "height_cm": 176,
            "outfit_lock": "soft cream-white cotton waffle-knit home crewneck and dark lounge shorts",
            "gemini_voice": "Orus",
            "accent_lock": "pure_hanoi_northern_vn",
            "immutable_vocal_anchor": "warm charming 27-year-old pure Hanoi Northern Vietnamese young father voice, gentle playful medium-low pitch, clear crisp Northern Hanoi tone and consonant articulation (tròn vành rõ chữ giọng Hà Nội chuẩn)",
        }
    },
    "char_me_linh": {
        "A": {
            "name_vi": "Mẹ Linh (25 Tuổi — Xinh Trong Trẻo, Tóc Kẹp Càng Cua Kem, Cardigan Hồng Phấn)",
            "age_label": "very pretty cute 25-year-old East Asian Vietnamese young mother",
            "height_cm": 162,
            "outfit_lock": "soft blush-cream cotton home knit cardigan over a clean white tee, chestnut-brown half-up hair with cream claw clip",
            "gemini_voice": "Zephyr",
            "accent_lock": "pure_hanoi_northern_vn",
            "immutable_vocal_anchor": "sweet cheerful 25-year-old pure Hanoi Northern Vietnamese young mother voice, clear bright affectionate female pitch, crisp natural Hanoi Northern articulation",
        }
    },
    "char_chi_kem": {
        "A": {
            "name_vi": "Chị Kem (4 Tuổi — Tóc 2 Chùm Na-Tra Siêu Cưng, Váy Yếm Đào Kem)",
            "age_label": "adorable mischievous 4-year-old East Asian Vietnamese little girl",
            "height_cm": 102,
            "outfit_lock": "soft peach-cream cotton home pinafore dress over a white short-sleeve tee, double round space-bun hair",
            "gemini_voice": "Leda",
            "accent_lock": "pure_hanoi_northern_vn",
            "immutable_vocal_anchor": "adorable bright 4-year-old pure Hanoi Northern Vietnamese little girl voice, bubbly sweet child pitch, clear playful Northern Vietnamese articulation",
        }
    },
    "char_ba_mai": {
        "B": {
            "name_vi": "Bà Mai (56 Tuổi — Bà Phúc Hậu Vui Tính Đeo Kính Gọng Mảnh)",
            "age_label": "warm cheerful 56-year-old East Asian Vietnamese grandmother wearing lightweight thin metal reading glasses",
            "height_cm": 156,
            "outfit_lock": "soft dusty-rose breathable linen home blouse, lightweight thin reading glasses, neat short-waved dark hair with subtle silver highlights",
            "gemini_voice": "Aoede",
            "accent_lock": "pure_hanoi_northern_vn",
            "immutable_vocal_anchor": "warm loving 56-year-old pure Hanoi Northern Vietnamese grandmother voice, gentle mellow cheerful female pitch, doting affectionate Hanoi Northern articulation",
        }
    },
    "char_cun_mochi": {
        "B": {
            "name_vi": "Mochi (Cún Phốc Sóc Pomeranian Kem Trắng Tròn Như Cục Bông Gòn)",
            "age_label": "adorable real living quadrupedal fluffy cream-white Pomeranian house dog",
            "height_cm": 26,
            "outfit_lock": "fluffy cream-white Pomeranian double coat, strictly on four real dog paws",
            "gemini_voice": "non_verbal_pet",
            "accent_lock": "non_verbal_pet_quiet",
            "immutable_vocal_anchor": "natural quiet domestic Pomeranian soft sniff, tiny sleepy sigh, or gentle happy pant, strictly non-speaking real pet",
        }
    },
}


def lock_selected_cast(series_slug: str, picks: Dict[str, Optional[str]]) -> None:
    """Promote user-selected A/B/C 2K candidate portraits to canonical flow_upload_refs/REF_*.png & lock world hash."""
    import shutil
    from datetime import datetime, timezone

    sdir = get_series_dir(series_slug)
    cand_dir = sdir / "assets" / "characters" / "candidates"
    sheets_dir = sdir / "assets" / "characters" / "sheets"
    refs_dir = sdir / "flow_upload_refs"
    sheets_dir.mkdir(parents=True, exist_ok=True)
    refs_dir.mkdir(parents=True, exist_ok=True)

    roster_path = sdir / "assets" / "characters" / "character_roster.json"
    roster = json.loads(roster_path.read_text(encoding="utf-8"))
    locked_summary = []

    for ch in roster.get("characters", []):
        cid = ch["id"]
        pick = (picks.get(cid) or "").strip().upper()
        if not pick or pick == "NONE":
            continue
        spec = CANDIDATE_BRIEF_CATALOG.get(cid, {}).get(pick)
        if not spec:
            raise ValueError(f"Invalid cast choice '{pick}' for {cid}")
        fname, brief = spec
        src = cand_dir / fname
        if not src.exists():
            raise FileNotFoundError(f"Candidate portrait not found: {src}")
        ref_chip = ch["flow_ref_chip"]
        code = ch["canonical_code"]
        shutil.copy2(src, refs_dir / f"{ref_chip}.png")
        shutil.copy2(src, sheets_dir / f"{code}.png")
        ch["live_action_appearance_brief"] = brief
        ch["selected_candidate"] = f"{pick} ({fname})"
        meta_ovr = CANDIDATE_METADATA_OVERRIDES.get(cid, {}).get(pick) or {}
        for k, v in meta_ovr.items():
            ch[k] = v
        locked_summary.append(f"{ch['handle_pascal']}={pick}->{ref_chip}.png")

    roster["cast_lock_status"] = "LOCKED_BY_USER"
    roster["voice_accent_lock"] = "pure_hanoi_northern_vn"
    roster_path.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    digest = compute_world_lock_hash(series_slug)
    (sdir / ".harness" / "lock.json").write_text(
        json.dumps(
            {
                "series_slug": series_slug,
                "world_lock_sha256": digest,
                "locked_at": datetime.now(timezone.utc).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    console.print(f"[bold green]✔ Locked Canonical Cast for '{series_slug}':[/bold green] " + " | ".join(locked_summary))
    console.print(f"  🔒 World lock SHA-256 updated: {digest[:16]}...")


def _sanitize_p1_non_chip_handles(text: str, roster_map: Dict[str, Dict[str, Any]]) -> str:
    """
    Replace raw non-chip social-handle tokens (`@BoMinh`, `@MeLinh`, `@BeDau`, `@ChiKem`,
    `@BaMai`, `@ThuCungMochi`) inside Phase-1 Nano Banana prompts with plain natural names
    so Nano Banana 3 never renders floating `@Handle` text onto walls/headboards, while
    preserving valid Flow chip references (`@REF_*`, `@KF_*`).
    """
    plain_labels = {
        "@BoMinh": "young dad Bo Minh",
        "@MeLinh": "young mom Me Linh",
        "@BeDau": "9-month baby Be Dau",
        "@ChiKem": "4-year-old sister Chi Kem",
        "@BaMai": "grandma Ba Mai",
        "@ThuCungMochi": "cream Pomeranian Mochi",
    }
    out = str(text or "")
    for ch in roster_map.values():
        h = str(ch.get("handle_pascal") or "").strip()
        if not h or not h.startswith("@"):
            continue
        repl = plain_labels.get(h, h.lstrip("@"))
        out = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(h)}(?![A-Za-z0-9_])", repl, out)
    return out


def compile_candid_episode(series_slug: str, episode_id: str, bootstrap_pilot: bool = False) -> None:
    cfg = load_studio_config(series_slug)
    sdir = get_series_dir(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    ep_dir.mkdir(parents=True, exist_ok=True)

    raw_path = ep_dir / "raw_script.json"
    if not raw_path.exists():
        if bootstrap_pilot or episode_id == "ep01_dong_pham_phan_boi_2h_sang":
            raw_data = build_pilot_ep01_raw_script()
            raw_data["series_slug"] = series_slug
            raw_data["episode_id"] = episode_id
            raw_path.write_text(json.dumps(raw_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            console.print(f"[cyan]📝 Bootstrapped pilot script: {raw_path}[/cyan]")
        else:
            raise FileNotFoundError(f"Missing raw_script.json at {raw_path}")

    raw_script = json.loads(raw_path.read_text(encoding="utf-8"))
    roster = json.loads((sdir / "assets" / "characters" / "character_roster.json").read_text(encoding="utf-8"))
    roster_map = {c["id"]: c for c in roster.get("characters", [])}
    world_spec = json.loads((sdir / "assets" / "world_3d" / "apartment_unit_spec.json").read_text(encoding="utf-8"))
    rooms_map = world_spec.get("rooms", {})
    upload_refs_dir = sdir / "flow_upload_refs"

    master_sid = str(raw_script.get("master_anchor_shot_id") or raw_script["shots"][0]["shot_id"])
    resolved_palette_preset, ep_wardrobe_map = _resolve_episode_wardrobe(raw_script, ep_dir, episode_id)
    ep_bottom_map = _resolve_episode_bottom_garments(raw_script, roster_map)
    compiled_shots: List[Dict[str, Any]] = []
    p1_jobs: List[Dict[str, Any]] = []
    p2_jobs: List[Dict[str, Any]] = []

    est_credits_360p = 0
    est_credits_hybrid_720p = 0
    tier_counts = {
        "OMNI_FLASH_DIALOGUE": 0,
        "VEO_FAST_SILENT": 0,
        "VEO_BRIDGE_FIRST_LAST": 0,
        "REMOTION_MOTION_STILL_0CREDIT": 0,
        "REUSE_CACHED_VIDEO_0CREDIT": 0,
    }

    for idx, sh in enumerate(raw_script["shots"]):
        sid = sh["shot_id"]
        room_id = sh["set_id"]
        lighting_mode = str(sh.get("lighting_mode", "night")).lower()
        room_info = rooms_map.get(room_id, {})

        # Resolve lighting-matched empty room master plate (e.g. SET_LIVING_PLAYMAT + night -> REF_SET_LIVING_NIGHT)
        resolved_room_chip = str(room_info.get("ref_chip") or "").strip()
        effective_room_info = room_info
        if lighting_mode == "night" and room_info.get("night_ref_chip"):
            night_chip = str(room_info["night_ref_chip"]).strip()
            if (upload_refs_dir / f"{night_chip}.png").exists():
                resolved_room_chip = night_chip
                night_room_key = night_chip.replace("REF_", "")
                if night_room_key in rooms_map:
                    effective_room_info = rooms_map[night_room_key]

        is_outdoor = (
            str(effective_room_info.get("environment_type") or "").lower() == "outdoor"
            or str(room_id or "").upper().startswith("SET_OUTDOOR_")
        )
        if is_outdoor:
            isp_base = IPHONE_ISP_OUTDOOR_NIGHT if lighting_mode == "night" else IPHONE_ISP_OUTDOOR_DAY
        else:
            isp_base = IPHONE_ISP_BASE_NIGHT if lighting_mode == "night" else IPHONE_ISP_BASE_DAY
        audio_lock = RAW_PHONE_OUTDOOR_AUDIO_LOCK if is_outdoor else RAW_PHONE_AUDIO_LOCK
        chars = sh.get("characters_left_to_right") or []

        # Resolve Phase 1 photographic chips safely (<= 6 chips; never attach wireframe diagram PNGs into candid live-action)
        p1_chips: List[str] = []
        if resolved_room_chip and (upload_refs_dir / f"{resolved_room_chip}.png").exists():
            p1_chips.append(resolved_room_chip)
        if sid != master_sid:
            p1_chips.append(f"KF_{master_sid}")
        for ch in chars:
            ref_chip = str(roster_map[ch["id"]].get("flow_ref_chip") or "").strip()
            if ref_chip and (upload_refs_dir / f"{ref_chip}.png").exists() and ref_chip not in p1_chips:
                p1_chips.append(ref_chip)
        p1_chips = p1_chips[:6]

        # Build authentic human/infant appearance anchors with nkbb-07 episode-level cheerful wardrobe decoupling
        char_briefs = []
        scale_notes = []
        outfit_lock_parts = []
        for ch in chars:
            cm = roster_map[ch["id"]]
            ep_outfit = str(ch.get("wardrobe_override") or ep_wardrobe_map.get(ch["id"]) or "").strip() or None
            ep_bottom = ep_bottom_map.get(ch["id"])
            resolved_brief, resolved_outfit = _apply_wardrobe_to_char_brief(
                cm, ep_outfit, p1_chips, bottom_garment=ep_bottom
            )
            char_briefs.append(f"{cm['handle_pascal']} ({ch['position_hint']}): {resolved_brief}")
            outfit_lock_parts.append(f"{cm['handle_pascal']} in {resolved_outfit}")
            if ch["id"] == "char_be_dau":
                scale_notes.append(f"{cm['handle_pascal']} (9-month infant, seated {cm.get('seated_height_cm', 44)}cm, standing {cm.get('height_cm', 71)}cm)")
            elif ch["id"] == "char_cun_mochi":
                if is_outdoor:
                    scale_notes.append(f"{cm['handle_pascal']} (fluffy cream Pomeranian {cm.get('height_cm', 26)}cm wearing a soft pastel chest harness, strictly smaller than 45cm park bench / 52cm stroller seat, on 4 real dog paws)")
                else:
                    scale_notes.append(f"{cm['handle_pascal']} (fluffy cream Pomeranian {cm.get('height_cm', 26)}cm, strictly smaller than 43cm sofa seat, on 4 real dog paws)")
            else:
                scale_notes.append(f"{cm['handle_pascal']} ({cm.get('height_cm', 165)}cm)")

        raw_clutter = list(effective_room_info.get("mandatory_lived_in_clutter", []))
        m_ep_c = re.match(r"^ep(\d+)", str(episode_id or ""), flags=re.IGNORECASE)
        ep_c_num = int(m_ep_c.group(1)) if m_ep_c else 0
        if bool(raw_script.get("exclude_stacking_rings")) or bool(raw_script.get("nkbb_08_breakout")) or ep_c_num >= 25:
            raw_clutter = [c for c in raw_clutter if not re.search(r"(?i)stacking\s+rings|teether", str(c))]
        clutter_items = raw_clutter[:4]
        clutter_prefix = "Authentic lived-in family outing gear visible in frame: " if is_outdoor else "Lived-in domestic details visible in frame: "
        clutter_clause = clutter_prefix + "; ".join(clutter_items) + "." if clutter_items else ""

        cast_outfit_locks = "; ".join(outfit_lock_parts)
        env_cont_desc = (
            "identical outdoor Vietnamese location lighting/landmarks/stroller gear"
            if is_outdoor
            else "identical lived-in apartment lighting/furniture/clutter"
        )
        continuity_prefix = (
            f"CONTINUITY LOCK TO @{('KF_' + master_sid)}: preserve the exact same East Asian Vietnamese family faces, ages, proportions, "
            f"locked wardrobes ({cast_outfit_locks}), and {env_cont_desc} from @{('KF_' + master_sid)}. "
            if sid != master_sid
            else ""
        )

        lr_order = " -> ".join(roster_map[ch["id"]]["handle_pascal"] for ch in chars)
        sandwich_lock = str(effective_room_info.get("architectural_sandwich_lock") or "").strip()
        room_tag = f"@{resolved_room_chip}" if resolved_room_chip else room_id
        axis_label = "180-degree spatial axis" if is_outdoor else "180-degree room axis"
        spatial_layout_clause = (
            f"SPATIAL LAYOUT & SCALE LOCK ({room_tag}, Left-to-Right order: {lr_order}): "
            f"{sandwich_lock} "
            f"Strict metric scale proportions: {'; '.join(scale_notes)}. "
            f"Zero duplicate furniture, zero floating objects, preserve {axis_label}."
        ).strip()

        p1_prompt = _sanitize_p1_non_chip_handles(
            (
                f"{continuity_prefix}{isp_base} "
                f"{spatial_layout_clause} "
                f"{sh['still_composition_brief']} "
                f"Cast appearance lock (100% authentic real-human skin texture and natural candid expressions; non-speaking characters hold genuine relaxed smiles or calm reactions without mid-speech talking mouths): {' | '.join(char_briefs)}. "
                f"{clutter_clause}"
            ).strip(),
            roster_map,
        )

        # Compile Phase 2 video prompt (24fps real-time organic handheld + 4-Layer Pure Hanoi Northern Voice Lock)
        rig_key = sh.get("camera_rig", "MOM_HANDHELD_PHONE_POV")
        rig_directive = CAMERA_RIG_VIDEO_DIRECTIVES.get(rig_key, CAMERA_RIG_VIDEO_DIRECTIVES["MOM_HANDHELD_PHONE_POV"])
        speaker = next((c for c in chars if c.get("mouth_state") == "speaking"), None)
        listeners = [c for c in chars if c is not speaker]

        action_clauses_frames = []
        action_clauses_ing = []
        if speaker is not None:
            sm = roster_map[speaker["id"]]
            safe_delivery = _sanitize_delivery_note(speaker.get("delivery_note") or "")
            voice_ing_tag = f"@{sm['flow_voice_ingredient']}"
            spoken_core = (
                f"{speaker['action_beat']}; {PURE_HANOI_NORTHERN_LOCK} "
                f"with {sm['immutable_vocal_anchor']} ({safe_delivery}): "
                f"\"{speaker['dialogue_vi']}\"."
            )
            action_clauses_frames.append(f"ACTION: ONLY {sm['handle_pascal']} moves and speaks — {spoken_core}")
            action_clauses_ing.append(f"ACTION: ONLY {voice_ing_tag} ({sm['handle_pascal']}) moves and speaks — {spoken_core}")
        else:
            silent_line = "ACTION: Silent visual-comedy moment with zero spoken words."
            action_clauses_frames.append(silent_line)
            action_clauses_ing.append(silent_line)

        for lst in listeners:
            lm = roster_map[lst["id"]]
            lst_line = f"{lm['handle_pascal']} stays non-speaking with relaxed closed lips: {lst['action_beat']}."
            action_clauses_frames.append(lst_line)
            action_clauses_ing.append(lst_line)

        p2_env_desc = (
            f"identical outdoor Vietnamese location landmarks, natural outdoor {lighting_mode} lighting, and authentic outing gear"
            if is_outdoor
            else f"room furniture coordinates, uneven indoor {lighting_mode} lighting, and lived-in apartment clutter"
        )
        p2_base_head = (
            f"START-FRAME CONTINUITY LOCK: begin seamlessly from the exact Frame-0 smartphone photo keeping identical faces, "
            f"ages, proportions, locked outfits, {p2_env_desc} "
            f"(zero morphing, zero beauty filter, strictly static floor props with zero new toys or extra objects appearing mid-shot). {rig_directive} "
        )
        p2_prompt = _sanitize_p1_non_chip_handles(f"{p2_base_head}{' '.join(action_clauses_frames)} {audio_lock}".strip(), roster_map)
        p2_prompt_ing = f"{p2_base_head}{' '.join(action_clauses_ing)} {audio_lock}".strip()

        dur = max(4, min(8, int(sh.get("duration_sec") or 5)))
        tier = "OMNI_FLASH_DIALOGUE" if speaker is not None else "VEO_FAST_SILENT"
        tier_counts[tier] += 1
        est_credits_360p += dur
        rec_gen_res = "720p"
        est_credits_hybrid_720p += dur * 3

        # Render portrait 9:16 metric spatial layout blueprint for Gate 0 parity & visual review
        guide_path = ep_dir / "guides_3d" / f"{sid}_start_guide.png"
        _render_portrait_framing_guide(
            guide_path,
            sh,
            roster_map,
            room_info=effective_room_info,
            resolved_room_chip=resolved_room_chip,
        )

        compiled_shot = {
            **sh,
            "resolved_room_ref_chip": resolved_room_chip,
            "video_render_tier": tier,
            "prompts": {
                "nano_banana_start_prompt": p1_prompt,
                "veo_video_prompt": p2_prompt,
                "veo_ingredients_voice_prompt": p2_prompt_ing,
            },
        }
        compiled_shots.append(compiled_shot)

        p1_jobs.append(
            {
                "shotId": sid,
                "isGridJob": False,
                "combo3dMode": "CANDID_LIVE_ACTION_START",
                "outputKeyframeName": f"KF_{sid}",
                "targetDownloadResolution": "2K",
                "videoRenderTier": tier,
                "skip_due_to_cached_reuse": False,
                "skip_due_to_tail_chain": False,
                "chainSourceShotId": master_sid if sid != master_sid else None,
                "chips": p1_chips,
                "prompt": p1_prompt,
                "soloReason": "candid_live_action_2k_solo",
            }
        )

        sp_voice_chip = roster_map[speaker["id"]]["flow_voice_ingredient"] if speaker else None
        p2_jobs.append(
            {
                "shotId": sid,
                "videoRenderTier": tier,
                "useFramesMode": True,
                "forceFramesMode": speaker is None,
                "voiceChip": sp_voice_chip,
                "affinitySpeaker": sp_voice_chip,
                "skipFlowVideo": False,
                "motionStillPreset": None,
                "motionStillDurationSec": None,
                "preferredModel": "omni-flash",
                "durationBucketSec": dur,
                "recommendedGenRes": rec_gen_res,
                "recommendedGenResReason": "candid_human_1080p_realism_lock",
                "chips": [f"KF_{sid}", sp_voice_chip] if sp_voice_chip else [f"KF_{sid}"],
                "prompt": p2_prompt,
                "rawIngredientsPrompt": p2_prompt_ing,
            }
        )

    # Run Gate 1 & Gate 2 Anti-AI + Story Audit + nkbb-05 Cross-Episode Anti-Duplication Gate
    audit_errors = _audit_anti_ai_and_story(raw_script, compiled_shots, ep_dir=ep_dir)
    audit_errors.extend(_audit_and_update_cross_episode_dedup(sdir, episode_id, raw_script, compiled_shots))
    if audit_errors:
        for err in audit_errors:
            console.print(f"[red]✘ AUDIT FAIL: {err}[/red]")
        sys.exit(1)

    compiled_sb = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "title_vi": raw_script["title_vi"],
        "title_en": raw_script["title_en"],
        "visual_style_mode": "candid_live_action_smartphone",
        "color_palette_preset": resolved_palette_preset,
        "viral_archetype": raw_script.get("viral_archetype", ""),
        "hero_prop_tag": raw_script.get("hero_prop_tag", ""),
        "payoff_gesture_tag": raw_script.get("payoff_gesture_tag", ""),
        "seasonal_occasion": raw_script.get("seasonal_occasion", ""),
        "seasonal_hashtag": raw_script.get("seasonal_hashtag", ""),
        "social_caption_vi": raw_script.get("social_caption_vi", ""),
        "target_duration_sec": sum(int(s["duration_sec"]) for s in compiled_shots),
        "shots": compiled_shots,
    }
    (ep_dir / "compiled_storyboard.json").write_text(
        json.dumps(compiled_sb, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    shot_ids = [s["shot_id"] for s in compiled_shots]
    load_or_init_pipeline_state(series_slug, episode_id, shot_ids)
    update_pipeline_gate(series_slug, episode_id, episode_gate="STORY_AUDIT_PASS")
    update_pipeline_gate(series_slug, episode_id, episode_gate="DRAMATURGY_AUDIT_PASS")

    # Export Flow manifest stamped with live skills_catalog_sha256
    out_dir = ep_dir / "flow_batches"
    out_dir.mkdir(parents=True, exist_ok=True)
    skills_snap = compute_skills_catalog_snapshot(series_slug)

    total_shots = len(compiled_shots)
    baseline_720p_8s = total_shots * 24
    weighted_savings_pct = round((1.0 - (est_credits_360p / max(1, baseline_720p_8s))) * 100.0, 1)

    grid_manifest = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "continuity_status": "CANDID_LIVE_ACTION_SOLO_2K",
        "planning_mode": "solo-2k-live-action",
        "grids": [],
        "solo_shot_ids": shot_ids,
        "cached_reuse_shot_ids": [],
        "solo_reasons": {sid: "candid_live_action_2k_solo" for sid in shot_ids},
    }
    (out_dir / "master_grids_manifest.json").write_text(
        json.dumps(grid_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    manifest = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "visual_style_mode": "candid_live_action_smartphone",
        "skills_catalog_sha256": skills_snap["skills_catalog_sha256"],
        "shared_skills_applied": [s["name"] for s in skills_snap["shared_skills"]],
        "series_skills_applied": [s["name"] for s in skills_snap["series_skills"]],
        "default_video_mode": "frames",
        "total_shots": total_shots,
        "use_3d_layout_guide": False,
        "tail_chained_image_savings": 0,
        "phase1_hybrid_summary": {
            "planning_mode": "solo-2k-live-action",
            "total_shots": total_shots,
            "grid_count": 0,
            "grid_covered_shots": 0,
            "solo_count": total_shots,
            "cached_skipped_count": 0,
            "total_phase1_calls": total_shots,
            "phase1_call_reduction_pct": 0.0,
            "solo_reasons": {sid: "candid_live_action_2k_solo" for sid in shot_ids},
        },
        "credit_budget_report": {
            "total_shots": total_shots,
            "flow_video_calls_needed": total_shots,
            "zero_credit_video_shots_saved": 0,
            "direct_call_reduction_pct": 0.0,
            "weighted_credit_savings_pct": weighted_savings_pct,
            "est_credits_default_360p": est_credits_360p,
            "est_credits_hybrid_720p_wide": est_credits_hybrid_720p,
            "baseline_720p_8s_credits": baseline_720p_8s,
            "recommended_720p_wide_shots": [j["shotId"] for j in p2_jobs if j["recommendedGenRes"] == "720p"],
            "small_mouth_720p_shots": [],
            "tier_breakdown": tier_counts,
            "zero_credit_motion_still_ids": [],
            "zero_credit_cached_reuse_ids": [],
            "combo_ab_guides_attached": 0,
            "combo_b_bridge_shots": [],
        },
        "phase1_grid_jobs": [],
        "phase1_hybrid_image_jobs": p1_jobs,
        "phase1_image_jobs": p1_jobs,
        "phase2_video_jobs": p2_jobs,
    }
    (out_dir / "flow_zero_token_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    console.print(
        f"[bold green]✔ Compiled Candid Reels Episode '{episode_id}' ({series_slug})[/bold green] | "
        f"shots={total_shots} ({compiled_sb['target_duration_sec']}s) | "
        f"est_credits_360p=[cyan]{est_credits_360p}[/cyan] | est_credits_hybrid_720p=[cyan]{est_credits_hybrid_720p}[/cyan] | "
        f"Anti-AI & Anti-Clay Firewall=[green]PASS[/green] | skills_sha={skills_snap['skills_catalog_sha256'][:12]}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Candid Live-Action Smartphone Reels Compiler, Anti-AI Firewall & Cast Locker")
    parser.add_argument("--series", required=True)
    parser.add_argument("--episode", default=None)
    parser.add_argument("--bootstrap-pilot", action="store_true", help="Create default ep01 pilot raw_script.json if missing")
    parser.add_argument("--lock-cast", action="store_true", help="Lock selected A/B/C cast portraits into flow_upload_refs/REF_*.png")
    parser.add_argument("--baby", default=None, help="A|B|C for @BeDau")
    parser.add_argument("--dad", default=None, help="A|B|C for @BoMinh")
    parser.add_argument("--mom", default=None, help="A|B|C for @MeLinh")
    parser.add_argument("--sis", default=None, help="A|B|C|NONE for @ChiKem")
    parser.add_argument("--grandma", default=None, help="A|B|C|NONE for @BaMai")
    parser.add_argument("--pet", default=None, help="A|B|C|NONE for @ThuCungMochi")
    args = parser.parse_args()
    if args.lock_cast:
        lock_selected_cast(
            args.series,
            {
                "char_be_dau": args.baby,
                "char_bo_minh": args.dad,
                "char_me_linh": args.mom,
                "char_chi_kem": args.sis,
                "char_ba_mai": args.grandma,
                "char_cun_mochi": args.pet,
            },
        )
        return
    if not args.episode:
        parser.error("Provide --episode <ep_id> or --lock-cast")
    compile_candid_episode(args.series, args.episode, bootstrap_pilot=args.bootstrap_pilot)


if __name__ == "__main__":
    main()
