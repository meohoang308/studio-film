import { z } from "zod";

export const BBox2DSchema = z.object({
  x: z.number(),
  y: z.number(),
  width: z.number(),
  height: z.number(),
  visibility_ratio: z.number().default(1.0),
  screen_center_x: z.number().default(0.5),
});

export const Camera3DSchema = z.object({
  pos: z.tuple([z.number(), z.number(), z.number()]),
  lookAt: z.tuple([z.number(), z.number(), z.number()]),
  fov: z.number().min(18).max(75).default(38),
  lens_mm: z.union([z.literal(35), z.literal(50)]).default(35),
  camera_motion: z.enum([
    "locked_static_wes_anderson",
    "imperceptibly_slow_dolly_in",
    "smooth_rack_focus_fg_to_bg",
    "smooth_rack_focus_bg_to_fg",
    "subtle_pan_follow",
  ]),
});

export const ShotCharacterSchema = z.object({
  id: z.string(),
  handle_pascal: z.string().regex(/^@[A-Z][A-Za-z0-9]+$/),
  dummy_hex: z.string().regex(/^#[0-9A-Fa-f]{6}$/),
  pos_3d: z.tuple([z.number(), z.number(), z.number()]),
  end_pos_3d: z.tuple([z.number(), z.number(), z.number()]).nullable().optional(),
  ensemble_tier: z.union([z.literal(1), z.literal(2), z.literal(3), z.literal(4)]),
  start_expr: z.string(),
  end_expr: z.string(),
  mouth_state: z.enum(["speaking", "closed_silent"]),
  dialogue_vi: z.string().nullable().optional(),
  dialogue_en_sub: z.string().nullable().optional(),
  prosody_tagged_vi: z.string().nullable().optional(),
  reaction_beat_sec: z.number().default(1.0),
  physical_acting_beat: z.string(),
  projected_head_bbox_start: BBox2DSchema.nullable().optional(),
  projected_head_bbox_end: BBox2DSchema.nullable().optional(),
});

export const SfxCueSchema = z.object({
  file: z.string(),
  at_sec: z.number(),
  gain_db: z.number().default(-19),
});

export const MusicBedCueSchema = z.object({
  track_id: z.string(),
  file: z.string(),
  base_gain_db: z.number().default(-18),
  speech_duck_db: z.number().default(-26),
  hard_stop_at_sec: z.number().nullable().optional(),
  resume_at_sec: z.number().nullable().optional(),
});

export const WordTimingSchema = z.object({
  word: z.string(),
  start_sec: z.number(),
  end_sec: z.number(),
});

export const DialogueTtsSchema = z.object({
  character_id: z.string(),
  provider_used: z.string(),
  file: z.string(),
  start_sec: z.number().default(0.0),
  duration_sec: z.number(),
  target_lufs: z.number().default(-14.5),
  word_timings: z.array(WordTimingSchema).optional(),
});

export const AudioDirectionSchema = z.object({
  veo_original_audio: z.literal("mute").default("mute"),
  room_ambience_file: z.string(),
  room_ambience_gain_db: z.number().default(-34),
  pre_impact_silence_sec: z.number().default(0),
  j_cut_lead_sec: z.number().default(0),
  music_bed: MusicBedCueSchema.nullable().optional(),
  dialogue_tts: DialogueTtsSchema.nullable().optional(),
  sfx_cues: z.array(SfxCueSchema).default([]),
});

export const VisualPolishSchema = z.object({
  impact_shake_at_sec: z.number().nullable().optional(),
  impact_shake_intensity: z.number().default(5),
  dust_motes: z.boolean().default(false),
});

export const RenderArtifactsSchema = z.object({
  guide_start_png: z.string().nullable().optional(),
  guide_end_png: z.string().nullable().optional(),
  keyframe_start_png: z.string().nullable().optional(),
  keyframe_end_png: z.string().nullable().optional(),
  raw_video_mp4: z.string().nullable().optional(),
  color_matched_mp4: z.string().nullable().optional(),
  bridge_before_mp4: z.string().nullable().optional(),
  bridge_duration_sec: z.number().optional(),
  bridge_playback_rate: z.number().optional(),
  playback_rate: z.number().default(1.0),
  trim_end_sec: z.number().default(0.0),
});

export const ShotSpecSchema = z.object({
  shot_id: z.string(),
  scene_id: z.string(),
  narrative_phase: z.enum([
    "cold_open",
    "escalation",
    "false_bottom_twist",
    "true_payoff_cliffhanger",
  ]),
  room_zone: z.string(),
  room_anchor_id: z.string(),
  camera_shot_type: z.string().optional(),
  color_script_lighting: z.string().optional(),
  video_render_tier: z
    .enum([
      "OMNI_FLASH_DIALOGUE",
      "VEO_FAST_SILENT",
      "VEO_BRIDGE_FIRST_LAST",
      "REMOTION_MOTION_STILL_0CREDIT",
      "REUSE_CACHED_VIDEO_0CREDIT",
    ])
    .optional(),
  motion_still_preset: z
    .enum(["ken_burns_push_in", "deadpan_freeze_zoom", "top_down_slow_drift", "snap_zoom_punch"])
    .optional(),
  motion_still_duration_sec: z.number().optional(),
  visual_polish: VisualPolishSchema.optional(),
  duration_sec: z.union([z.literal(4), z.literal(6), z.literal(8)]),
  visual_cut_offset_sec: z.number().min(-0.35).max(0.4).default(0),
  camera_3d: Camera3DSchema,
  characters_left_to_right: z.array(ShotCharacterSchema),
  active_prop_ids: z.array(z.string()).default([]),
  audio_direction: AudioDirectionSchema,
  artifacts: RenderArtifactsSchema,
});

export const ThumbnailVariantSchema = z.object({
  variant_id: z.enum(["A_closeup_shock", "B_versus_split", "C_cctv_evidence"]),
  headline_vi: z.string(),
  focus_character_id: z.string(),
  expression_id: z.string(),
  camera_3d: Camera3DSchema,
  output_png: z.string().nullable().optional(),
});

export const CompiledStoryboardSchema = z.object({
  series_slug: z.string(),
  episode_id: z.string(),
  episode_number: z.number(),
  title_vi: z.string(),
  title_en: z.string(),
  logline_vi: z.string(),
  Previously_on_recap: z
    .array(
      z.object({
        source_episode_id: z.string(),
        shot_id: z.string(),
        clue_id: z.string(),
        duration_sec: z.number(),
        caption_vi: z.string(),
      })
    )
    .default([]),
  cliffhanger: z.object({
    archetype: z.enum([
      "silent_prop_reveal",
      "interrupted_audio_bomb",
      "victory_to_trap",
    ]),
    hard_cut_before_resolution_sec: z.number(),
    payoff_clue_id: z.string(),
    hook_question_for_next_ep: z.string(),
  }),
  thumbnail_variants: z.array(ThumbnailVariantSchema).default([]),
  shorts_hook_shot_ids: z.array(z.string()).default([]),
  shots: z.array(ShotSpecSchema),
});

export type CompiledStoryboard = z.infer<typeof CompiledStoryboardSchema>;
export type ShotSpec = z.infer<typeof ShotSpecSchema>;
