export type SurvivalVisualTier =
  | "flow_motion"
  | "wan_local"
  | "grid_parallax"
  | "remotion_hud";

export type SurvivalDangerLevel =
  | "WATCH"
  | "WARNING"
  | "CRITICAL"
  | "EXTREME"
  | "SAFE";

export interface SurvivalHudTelemetry {
  clock_label: string;
  wind_mph: number;
  pressure_mb: number;
  survival_odds_pct: number;
  danger_level: SurvivalDangerLevel | string;
  metric_a_label?: string;
  metric_a_value?: string;
  metric_b_label?: string;
  metric_b_value?: string;
}

export interface SurvivalEyewitnessQuote {
  quote: string;
  attribution: string;
}

export interface SurvivalDecisionChoice {
  label: string;
  text: string;
  outcome: "FATAL" | "SURVIVE" | string;
}

export interface SurvivalDecisionFork {
  fork_id: string;
  title: string;
  choice_a: SurvivalDecisionChoice;
  choice_b: SurvivalDecisionChoice;
  reveal_phase: "prompt" | "reveal" | string;
}

export interface SurvivalBeat {
  beat_id: string;
  act_number: number;
  act_title: string;
  narration_en: string;
  visual_tier: SurvivalVisualTier;
  visual_prompt: string;
  hud_widget?: string | null;
  hud: SurvivalHudTelemetry;
  sfx_cue?: string;
  pause_after_sec?: number;
  fact_ids?: string[];
  decision_fork?: SurvivalDecisionFork | null;
  short_clip_tag?: string | null;
  eyewitness_quote?: SurvivalEyewitnessQuote | null;
  actual_start_sec?: number;
  actual_duration_sec?: number;
  actual_end_sec?: number;
  resolved_media_rel?: string | null;
  resolved_media_kind?: "video" | "image" | null;
  resolved_media_duration_sec?: number | null;
}

export interface SurvivalTitleVariant {
  variant: string;
  title: string;
  thumb_line1: string;
  thumb_line2: string;
  thumb_sub: string;
  accent_hex: string;
}

export interface SurvivalShortSlice {
  short_id: string;
  title_no_shorts_tag: string;
  tag: string;
  cta_text: string;
  cover_badge?: string;
  cover_line1?: string;
  cover_line2?: string;
  cover_accent_hex?: string;
  description?: string;
  tags?: string[];
  pinned_comment?: string;
}

export interface SurvivalEpisodePlan {
  series_slug: string;
  episode_id: string;
  episode_number: number;
  location_label: string;
  title_primary: string;
  thumb_badge_prefix?: string;
  debrief_title?: string;
  debrief_rules?: string[];
  initial_odds_pct?: number;
  titles_ab_test: SurvivalTitleVariant[];
  shorts_slices: SurvivalShortSlice[];
  ep_next_teaser?: {
    episode_id: string;
    title: string;
  };
  tts_engine_used?: string;
  total_duration_sec?: number;
  measured_lufs?: number;
  chapters?: string[];
  audio_master_rel?: string;
  beats: SurvivalBeat[];
}
