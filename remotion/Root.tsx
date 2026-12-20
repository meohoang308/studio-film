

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
    </>
  );
};
