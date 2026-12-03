"""
Single Source of Truth Pydantic Models for the 3D Claymation YouTube Studio Harness.
Enforces strict invariants across all 7 pipeline stages and multi-series workspaces.
"""

from __future__ import annotations

from enum import Enum
from typing import Dict, List, Literal, Optional, Tuple
from pydantic import BaseModel, Field, field_validator, model_validator


class ShotStageStatus(str, Enum):
    PENDING = "PENDING"
    STORY_AUDIT_PASS = "STORY_AUDIT_PASS"
    ANIMATIC_READY = "ANIMATIC_READY"
    BLOCKOUT_3D_READY = "BLOCKOUT_3D_READY"
    DRAMATURGY_AUDIT_PASS = "DRAMATURGY_AUDIT_PASS"
    KEYFRAME_QC_PASS = "KEYFRAME_QC_PASS"
    VIDEO_QC_PASS = "VIDEO_QC_PASS"
    SCORED = "SCORED"
    PACKAGED = "PACKAGED"
    FAILED_QC = "FAILED_QC"


class ClueStatus(str, Enum):
    PLANTED_AS_JOKE = "PLANTED_AS_JOKE"
    BACKGROUND_BRUSH_BY = "BACKGROUND_BRUSH_BY"
    PAID_OFF = "PAID_OFF"


class TouchRecord(BaseModel):
    touch_number: Literal[1, 2, 3]
    status: ClueStatus
    episode_id: str
    shot_id: str
    visual_or_line_note: str


class ClueItem(BaseModel):
    clue_id: str
    prop_id: str
    description: str
    dummy_hex: str = Field(default="#00FF66", pattern=r"^#[0-9A-Fa-f]{6}$")
    size_cm: Tuple[float, float, float] = (18.0, 12.0, 10.0)
    current_status: ClueStatus
    touches: List[TouchRecord] = Field(default_factory=list)


class ClueLedger(BaseModel):
    series_slug: str
    clues: List[ClueItem] = Field(default_factory=list)


class PropPlacementDelta(BaseModel):
    prop_id: str
    dummy_hex: str = Field(default="#00FF66", pattern=r"^#[0-9A-Fa-f]{6}$")
    size_m: Tuple[float, float, float]
    pos_3d: Tuple[float, float, float]
    rotation_deg_y: float = 0.0
    state_note: str
    active_from_shot: str
    cleaned_at_shot: Optional[str] = None


class SceneStateDelta(BaseModel):
    series_slug: str
    episode_id: str
    persistent_props: List[PropPlacementDelta] = Field(default_factory=list)
    wardrobe_overrides: Dict[str, str] = Field(default_factory=dict)


class Camera3DSpec(BaseModel):
    pos: Tuple[float, float, float]
    lookAt: Tuple[float, float, float]
    fov: float = Field(default=38.0, ge=18.0, le=75.0)
    lens_mm: Literal[35, 50] = 35
    camera_motion: Literal[
        "locked_static_wes_anderson",
        "imperceptibly_slow_dolly_in",
        "smooth_rack_focus_fg_to_bg",
        "smooth_rack_focus_bg_to_fg",
        "subtle_pan_follow",
    ] = "locked_static_wes_anderson"


class BBox2D(BaseModel):
    x: int
    y: int
    width: int
    height: int
    visibility_ratio: float = 1.0
    screen_center_x: float = 0.5


class ShotCharacterStaging(BaseModel):
    id: str
    handle_pascal: str = Field(..., pattern=r"^@[A-Z][A-Za-z0-9]+$")
    dummy_hex: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    pos_3d: Tuple[float, float, float]
    end_pos_3d: Optional[Tuple[float, float, float]] = None
    ensemble_tier: Literal[1, 2, 3, 4]
    start_expr: str
    end_expr: str
    mouth_state: Literal["speaking", "closed_silent"]
    dialogue_vi: Optional[str] = None
    dialogue_en_sub: Optional[str] = None
    prosody_tagged_vi: Optional[str] = None
    reaction_beat_sec: float = Field(default=1.0, ge=0.0, le=5.0)
    physical_acting_beat: str = Field(
        default="eyes dart 0.5s before head turn with double micro-blink, subtle hand business"
    )
    projected_head_bbox_start: Optional[BBox2D] = None
    projected_head_bbox_end: Optional[BBox2D] = None

    @model_validator(mode="after")
    def validate_speaking_consistency(self) -> "ShotCharacterStaging":
        if self.mouth_state == "speaking" and not self.dialogue_vi:
            raise ValueError(f"Character {self.id} has mouth_state='speaking' but empty dialogue_vi")
        if self.mouth_state == "closed_silent" and self.dialogue_vi:
            raise ValueError(f"Character {self.id} has dialogue_vi but mouth_state='closed_silent'")
        if self.ensemble_tier in (3, 4) and self.mouth_state == "speaking":
            raise ValueError(f"Ensemble tier {self.ensemble_tier} character {self.id} cannot be primary speaker")
        return self


class LightingSpec(BaseModel):
    primary_source: str = "3200K warm tungsten kitchen pendant lamp from upper-left"
    secondary_source: str = "5600K cool bluish daylight filtering through balcony glass door"
    rim_light: str = "subtle soft warm rim light separating matte-clay silhouette from background"
    foreground_repoussoir: str = "blurred clay object occupying 12% of left/right foreground edge"


class SfxCue(BaseModel):
    file: str
    at_sec: float = Field(ge=0.0)
    gain_db: float = Field(default=-19.0, le=-6.0)


class MusicBedCue(BaseModel):
    track_id: str
    file: str
    base_gain_db: float = -18.0
    speech_duck_db: float = -26.0
    hard_stop_at_sec: Optional[float] = None
    resume_at_sec: Optional[float] = None


class DialogueTtsTrack(BaseModel):
    character_id: str
    provider_used: str
    file: str
    start_sec: float = 0.25
    duration_sec: float
    target_lufs: float = -16.0


class ThreePhysicalDetails(BaseModel):
    env_pressure: str
    body_micro_action: str
    object_gaze_anchor: str


class AudioDirection(BaseModel):
    veo_original_audio: Literal["mute"] = "mute"
    room_ambience_file: str = "amb_apartment_room_tone.wav"
    room_ambience_gain_db: float = -34.0
    pre_impact_silence_sec: float = Field(default=0.0, ge=0.0, le=3.0)
    j_cut_lead_sec: float = Field(default=0.0, ge=0.0, le=0.5)
    music_bed: Optional[MusicBedCue] = None
    dialogue_tts: Optional[DialogueTtsTrack] = None
    sfx_cues: List[SfxCue] = Field(default_factory=list)


class VisualPolishSpec(BaseModel):
    impact_shake_at_sec: Optional[float] = None
    impact_shake_intensity: float = 5.0
    dust_motes: bool = False


class DisneyActing3Beat(BaseModel):
    anticipation: str = ""
    action_overlap: str = ""
    settle: str = ""
    living_bg: str = ""


class ChekhovTwistTracker(BaseModel):
    visual_plant_shot_id: str
    mid_episode_reminder_shot_id: str
    double_twist_payoff_shot_id: str


class CompiledPrompts(BaseModel):
    nano_banana_start_prompt: str = ""
    nano_banana_end_prompt: str = ""
    veo_movement_prompt: str = ""
    ingredients_start: List[str] = Field(default_factory=list)
    ingredients_end: List[str] = Field(default_factory=list)


class RenderArtifacts(BaseModel):
    guide_start_png: Optional[str] = None
    guide_end_png: Optional[str] = None
    keyframe_start_png: Optional[str] = None
    keyframe_end_png: Optional[str] = None
    raw_video_mp4: Optional[str] = None
    color_matched_mp4: Optional[str] = None
    playback_rate: float = Field(default=1.0, ge=0.85, le=1.05)
    trim_end_sec: float = Field(default=0.0, ge=0.0, le=2.0)


class ShotSpec(BaseModel):
    shot_id: str
    scene_id: str
    cinematic_beat_type: Literal[
        "dialogue_sparring",
        "establishing_ma",
        "threshold_shadow_omen",
        "threshold_macro_step",
        "silent_scheming_contrast",
        "silent_eye_trace",
        "ensemble_reaction",
        "impact_payoff",
    ] = "dialogue_sparring"
    value_polarity_shift: str = "0 -> 0"
    three_physical_details: Optional[ThreePhysicalDetails] = None
    narrative_phase: Literal["cold_open", "escalation", "false_bottom_twist", "true_payoff_cliffhanger"]
    room_zone: str
    room_anchor_id: str
    camera_shot_type: Optional[str] = None
    color_script_lighting: Optional[str] = None
    video_render_tier: Optional[
        Literal[
            "OMNI_FLASH_DIALOGUE",
            "VEO_FAST_SILENT",
            "REMOTION_MOTION_STILL_0CREDIT",
            "REUSE_CACHED_VIDEO_0CREDIT",
        ]
    ] = None
    motion_still_preset: Optional[
        Literal["ken_burns_push_in", "deadpan_freeze_zoom", "top_down_slow_drift", "snap_zoom_punch"]
    ] = None
    motion_still_duration_sec: Optional[float] = Field(default=None, ge=1.0, le=6.0)
    disney_acting_3beat: Optional[DisneyActing3Beat] = None
    visual_polish: Optional[VisualPolishSpec] = None
    duration_sec: Literal[4, 6, 8] = 6
    visual_cut_offset_sec: float = Field(default=0.0, ge=-0.35, le=0.40)
    camera_3d: Camera3DSpec
    lighting: LightingSpec = Field(default_factory=LightingSpec)
    characters_left_to_right: List[ShotCharacterStaging]
    active_prop_ids: List[str] = Field(default_factory=list)
    prompts: CompiledPrompts = Field(default_factory=CompiledPrompts)
    audio_direction: AudioDirection = Field(default_factory=AudioDirection)
    artifacts: RenderArtifacts = Field(default_factory=RenderArtifacts)

    @field_validator("characters_left_to_right")
    @classmethod
    def check_unique_dummy_colors(cls, chars: List[ShotCharacterStaging]) -> List[ShotCharacterStaging]:
        seen_hex = set()
        speakers = 0
        for ch in chars:
            hex_up = ch.dummy_hex.upper()
            if hex_up in seen_hex:
                raise ValueError(f"Duplicate dummy_hex {hex_up} in same shot causes identity bleeding")
            seen_hex.add(hex_up)
            if ch.mouth_state == "speaking":
                speakers += 1
        if speakers > 1:
            raise ValueError("Max 1 primary speaking character per 4-8s shot for clean J/L-cut & lip-sync")
        return chars


class CliffhangerSpec(BaseModel):
    archetype: Literal["silent_prop_reveal", "interrupted_audio_bomb", "victory_to_trap"]
    hard_cut_before_resolution_sec: float = Field(default=0.5, ge=0.3, le=0.8)
    payoff_clue_id: str
    hook_question_for_next_ep: str


class RecapClipRef(BaseModel):
    source_episode_id: str
    shot_id: str
    clue_id: str
    duration_sec: float = 1.6
    caption_vi: str


class ThumbnailVariantSpec(BaseModel):
    variant_id: Literal["A_closeup_shock", "B_versus_split", "C_cctv_evidence"]
    headline_vi: str
    focus_character_id: str
    expression_id: str
    camera_3d: Camera3DSpec
    output_png: Optional[str] = None


class CompiledStoryboard(BaseModel):
    series_slug: str
    episode_id: str
    episode_number: int = 1
    title_vi: str
    title_en: str
    logline_vi: str
    Previously_on_recap: List[RecapClipRef] = Field(default_factory=list)
    cliffhanger: CliffhangerSpec
    chekhov_twist_tracker: Optional[ChekhovTwistTracker] = None
    thumbnail_variants: List[ThumbnailVariantSpec] = Field(default_factory=list)
    shorts_hook_shot_ids: List[str] = Field(default_factory=list)
    shots: List[ShotSpec]


class ShotGateRecord(BaseModel):
    shot_id: str
    status: ShotStageStatus = ShotStageStatus.PENDING
    qc_retries: int = 0
    passed_gates: List[str] = Field(default_factory=list)
    last_error: Optional[str] = None
    updated_at: str = ""


class EpisodePipelineState(BaseModel):
    series_slug: str
    episode_id: str
    world_lock_sha256: str
    episode_gates_passed: List[str] = Field(default_factory=list)
    shots: Dict[str, ShotGateRecord] = Field(default_factory=dict)
