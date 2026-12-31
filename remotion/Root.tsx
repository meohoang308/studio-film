

import React from "react";
import { Composition } from "remotion";
import type { CompiledStoryboard } from "../schemas/ts_models";
import {
  EpisodeMaster16x9,
  type EpisodeMasterProps,
} from "./compositions/EpisodeMaster16x9";
import {
  ShortsTeaser9x16,
  type ShortsTeaserProps,
} from "./compositions/ShortsTeaser9x16";
import {
  ThumbnailCard,
  type ThumbnailCardProps,
} from "./compositions/ThumbnailCard";
import type { SurvivalEpisodePlan } from "../schemas/survival_models";
import {
  SurvivalDocMaster16x9,
  type SurvivalDocMasterProps,
} from "./compositions/SurvivalDocMaster16x9";
import {
  SurvivalShort9x16,
  type SurvivalShortProps,
} from "./compositions/SurvivalShort9x16";
import {
  SurvivalThumbnailCard,
  type SurvivalThumbnailProps,
} from "./compositions/SurvivalThumbnailCard";
import {
  SurvivalShortCoverCard,
  type SurvivalShortCoverProps,
} from "./compositions/SurvivalShortCoverCard";

const EMPTY_SURVIVAL_PLAN: SurvivalEpisodePlan = {
  series_slug: "zero-hour-survival",
  episode_id: "ep01_ef5_tornado",
  episode_number: 1,
  location_label: "JOPLIN, MO",
  title_primary: "Zero Hour Survival",
  titles_ab_test: [],
  shorts_slices: [],
  beats: [],
};

const EMPTY_STORYBOARD: CompiledStoryboard = {
  series_slug: "dai-chien-chung-cu",
  episode_id: "ep01_chiec_dep_to_ong",
  episode_number: 1,
  title_vi: "Đại Chiến Chung Cư",
  title_en: "Apartment Wars",
  logline_vi: "",
  Previously_on_recap: [],
  cliffhanger: {
    archetype: "silent_prop_reveal",
    hard_cut_before_resolution_sec: 0.5,
    payoff_clue_id: "clue_pink_paint_slipper",
    hook_question_for_next_ep: "",
  },
  thumbnail_variants: [],
  shorts_hook_shot_ids: [],
  shots: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition<any, EpisodeMasterProps & Record<string, unknown>>
        id="EpisodeMaster16x9"
        component={EpisodeMaster16x9}
        fps={30}
        width={1920}
        height={1080}
        durationInFrames={300}
        defaultProps={{
          storyboard: EMPTY_STORYBOARD,
          filmGrainOpacity: 0.03,
          burnSubtitles: false,
          fullBleedVertical: false,
          alreadyIntroducedCharIds: [],
          cleanFeed: false,
        }}
        calculateMetadata={({ props }) => {
          const fps = 30;
          const totalFrames = (props.storyboard.shots || []).reduce((acc, sh) => {
            const art = sh.artifacts as Record<string, unknown>;
            const bridgeSec = art.bridge_before_mp4 ? Number(art.bridge_duration_sec || 0) : 0;
            const bridgeFrames = bridgeSec > 0.2 ? Math.max(12, Math.round(bridgeSec * fps)) : 0;
            const actualSec = art.actual_duration_sec as number | undefined;
            const base = actualSec ? Math.min(sh.duration_sec, actualSec) : sh.duration_sec;
            const eff = Math.max(1.2, base - (sh.artifacts.trim_end_sec || 0));
            return acc + bridgeFrames + Math.max(18, Math.round(eff * fps));
          }, 0);
          return {
            durationInFrames: Math.max(30, totalFrames),
          };
        }}
      />

      <Composition<any, EpisodeMasterProps & Record<string, unknown>>
        id="EpisodeMaster9x16"
        component={EpisodeMaster16x9}
        fps={30}
        width={1080}
        height={1920}
        durationInFrames={300}
        defaultProps={{
          storyboard: EMPTY_STORYBOARD,
          filmGrainOpacity: 0.025,
          burnSubtitles: false,
          fullBleedVertical: true,
          alreadyIntroducedCharIds: [],
          cleanFeed: false,
          targetPlatform: "youtube_shorts",
          hookBannerText: "",
        }}
        calculateMetadata={({ props }) => {
          const fps = 30;
          const allShots = props.storyboard.shots || [];
          const startIdx = Math.max(0, props.shotStartIdx ?? 0);
          const endIdx = Math.min(allShots.length, props.shotEndIdx ?? allShots.length);
          const slicedShots = allShots.slice(startIdx, endIdx);
          const totalFrames = slicedShots.reduce((acc, sh, idx) => {
            const art = sh.artifacts as Record<string, unknown>;
            const useBridge = !(idx === 0 && startIdx > 0) && Boolean(art.bridge_before_mp4);
            const bridgeSec = useBridge ? Number(art.bridge_duration_sec || 0) : 0;
            const bridgeFrames = bridgeSec > 0.2 ? Math.max(12, Math.round(bridgeSec * fps)) : 0;
            const actualSec = art.actual_duration_sec as number | undefined;
            const base = actualSec ? Math.min(sh.duration_sec, actualSec) : sh.duration_sec;
            const eff = Math.max(1.2, base - (sh.artifacts.trim_end_sec || 0));
            return acc + bridgeFrames + Math.max(18, Math.round(eff * fps));
          }, 0);
          return {
            durationInFrames: Math.max(30, totalFrames),
          };
        }}
      />

      <Composition<any, ShortsTeaserProps & Record<string, unknown>>
        id="ShortsTeaser9x16"
        component={ShortsTeaser9x16}
        fps={24}
        width={1080}
        height={1920}
        durationInFrames={240}
        defaultProps={{
          storyboard: EMPTY_STORYBOARD,
        }}
        calculateMetadata={({ props }) => {
          const fps = 24;
          const hookIds = new Set(props.storyboard.shorts_hook_shot_ids || []);
          const selected =
            hookIds.size > 0
              ? props.storyboard.shots.filter((s) => hookIds.has(s.shot_id))
              : props.storyboard.shots.slice(0, 3);
          const totalSec = selected.reduce((acc, s) => acc + s.duration_sec, 0);
          return {
            durationInFrames: Math.max(24, Math.round(totalSec * fps)),
          };
        }}
      />

      <Composition<any, ThumbnailCardProps & Record<string, unknown>>
        id="ThumbnailCard"
        component={ThumbnailCard}
        fps={24}
        width={1920}
        height={1080}
        durationInFrames={1}
        defaultProps={{
          storyboard: EMPTY_STORYBOARD,
          variantIndex: 0,
        }}
      />

      <Composition<any, SurvivalDocMasterProps & Record<string, unknown>>
        id="SurvivalDocMaster16x9"
        component={SurvivalDocMaster16x9}
        fps={30}
        width={1920}
        height={1080}
        durationInFrames={900}
        defaultProps={{
          plan: EMPTY_SURVIVAL_PLAN,
          burnSubtitles: false,
          startSec: 0,
        }}
        calculateMetadata={({ props }) => {
          const fps = 30;
          const total = props.plan.total_duration_sec || 60;
          const s = props.startSec ?? 0;
          const e = props.endSec !== undefined ? props.endSec : total;
          return { durationInFrames: Math.max(30, Math.round(Math.max(1, e - s) * fps)) };
        }}
      />

      <Composition<any, SurvivalShortProps & Record<string, unknown>>
        id="SurvivalShort9x16"
        component={SurvivalShort9x16}
        fps={30}
        width={1080}
        height={1920}
        durationInFrames={900}
        defaultProps={{
          plan: EMPTY_SURVIVAL_PLAN,
          shortTag: "short1_overpass",
          ctaText: "Full survival sim — tap Related Video ↓",
        }}
        calculateMetadata={({ props }) => {
          const fps = 30;
          const tagged = (props.plan.beats || []).filter((b) => b.short_clip_tag === props.shortTag);
          const slice = tagged.length > 0 ? tagged : (props.plan.beats || []).slice(0, 4);
          const s = props.startSec ?? slice[0]?.actual_start_sec ?? 0;
          const e = props.endSec ?? slice[slice.length - 1]?.actual_end_sec ?? s + 45;
          const dur = Math.min(58, Math.max(3, e - s));
          return { durationInFrames: Math.max(30, Math.round(dur * fps)) };
        }}
      />

      <Composition<any, SurvivalThumbnailProps & Record<string, unknown>>
        id="SurvivalThumbnailCard"
        component={SurvivalThumbnailCard}
        fps={30}
        width={1920}
        height={1080}
        durationInFrames={1}
        defaultProps={{
          plan: EMPTY_SURVIVAL_PLAN,
          variantIndex: 0,
        }}
      />

      <Composition<any, SurvivalShortCoverProps & Record<string, unknown>>
        id="SurvivalShortCoverCard"
        component={SurvivalShortCoverCard}
        fps={30}
        width={1080}
        height={1920}
        durationInFrames={1}
        defaultProps={{
          plan: EMPTY_SURVIVAL_PLAN,
          sliceIndex: 0,
        }}
      />
    </>
  );
};
