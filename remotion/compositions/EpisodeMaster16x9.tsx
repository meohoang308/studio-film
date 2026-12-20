import React from "react";
import {
  AbsoluteFill,
  Audio,
  Freeze,
  Img,
  interpolate,
  Loop,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type { CompiledStoryboard } from "../../schemas/ts_models";
import { dbToLinear } from "../utils/audioEnvelope";

export type TargetPlatform9x16 = "youtube_shorts" | "facebook_reels" | "tiktok";

export interface EpisodeMasterProps {
  storyboard: CompiledStoryboard;
  filmGrainOpacity?: number;
  burnSubtitles?: boolean;
  fullBleedVertical?: boolean;
  alreadyIntroducedCharIds?: string[];
  cleanFeed?: boolean;
  targetPlatform?: TargetPlatform9x16;
  hookBannerText?: string;
  shotStartIdx?: number;
  shotEndIdx?: number;
}

export interface WordTiming {
  word: string;
  start_sec: number;
  end_sec: number;
}

export interface CaptionChunk {
  text: string;
  words: string[];
  startFrame: number;
  endFrame: number;
  wordStartFrames?: number[];
}

interface CharBioTheme {
  title: string;
  roleTag: string;
  trait: string;
  accent: string;
  wordHighlight: string;
}

// Exact SPEAKER_THEMES & CHAR_BIOS ported 1:1 from F:\VCB\ck\doi-thuong-veo-studio\remotion-cartoon\src\types.ts & CharacterIntroTag.tsx
const CHAR_THEMES: Record<string, CharBioTheme> = {
  char_muop_cam: {
    title: "MƯỚP CAM",
    roleTag: "PHE MÈO PHỐ • 30CM",
    trait: "Thái tử mèo phố • Chuyên gia báo đời",
    accent: "#FF6B00",
    wordHighlight: "#A3E635",
  },
  char_xam_dai_ca: {
    title: "XÁM ĐẠI CA",
    roleTag: "QUÂN SƯ KHỐI HỘP • 28CM",
    trait: "Quân sư nóc tủ • Hệ đơ nhìn thấu hồng trần",
    accent: "#334155",
    wordHighlight: "#38BDF8",
  },
  char_ba_tron: {
    title: "BÀ NỘI TRÒN",
    roleTag: "TUYẾN QUÊ LÊN PHỐ",
    trait: "Hệ nước xương mắm cốt • Kho vàng di động",
    accent: "#7E22CE",
    wordHighlight: "#E9D5FF",
  },
  char_cau_vang: {
    title: "CẬU VÀNG",
    roleTag: "TÂN BINH CỦ LẠC • 38CM",
    trait: "Chó quê mới lên • Thật thà phản đam cực gắt",
    accent: "#DC2626",
    wordHighlight: "#FACC15",
  },
  char_me_vuong: {
    title: "MẸ VUÔNG",
    roleTag: "NÓC NHÀ PHÒNG 802",
    trait: "Mẹ bỉm chuẩn Nhật • Máy quét đọc vị thần tốc",
    accent: "#DB2777",
    wordHighlight: "#F9A8D4",
  },
  char_bo_coi: {
    title: "BỐ CÒI",
    roleTag: "ĐỒNG MINH NGẦM",
    trait: "Chủ hộ sợ vợ • Cao thủ giấu quỹ đen lọ hoa",
    accent: "#2563EB",
    wordHighlight: "#93C5FD",
  },
  char_cuc_bot: {
    title: "CỤC BỘT",
    roleTag: "TRÙM CUỐI NHÍ",
    trait: "Trùm cuối 14 tháng • Đam mê điều khiển bọc nilon",
    accent: "#CA8A04",
    wordHighlight: "#FDE047",
  },
  char_ga_nhon: {
    title: "GÃ NHỌN",
    roleTag: "HÀNG XÓM BẤT ỔN",
    trait: "Đại gia phông bạt • Chuyên gia ăn vạ hành lang",
    accent: "#6B21A8",
    wordHighlight: "#4ADE80",
  },
};

/**
 * Ported 1:1 from F:\VCB\ck\doi-thuong-veo-studio\remotion-cartoon\src\types.ts (`buildCaptionChunks`):
 * - Punctuation-boundary chunking (`[,.;!?…]$`),
 * - Anti-orphan 1-word merge rule,
 * - Frame-accurate acoustic forced alignment from `word_timings` (`wordStartFrames`),
 * - Bridges tiny <=0.30s breath micro-gaps while keeping real dramatic pauses blank!
 */
export function buildCaptionChunks(
  line: string,
  totalAudioFrames: number,
  maxWordsPerChunk = 4,
  wordTimings?: WordTiming[],
  fps = 30
): CaptionChunk[] {
  const allWords = line.trim().split(/\s+/).filter(Boolean);
  if (allWords.length === 0) return [];

  const rawGroups: string[][] = [];
  let buffer: string[] = [];

  for (const word of allWords) {
    buffer.push(word);
    const endsWithPunctuation = /[,.;!?…]$/.test(word);
    if (buffer.length >= maxWordsPerChunk || (endsWithPunctuation && buffer.length >= 2)) {
      rawGroups.push(buffer);
      buffer = [];
    }
  }
  if (buffer.length > 0) {
    rawGroups.push(buffer);
  }

  // Anti-orphan word rule: merge a lonely 1-word final chunk into the previous chunk
  if (rawGroups.length > 1 && rawGroups[rawGroups.length - 1].length === 1) {
    rawGroups[rawGroups.length - 2].push(...rawGroups.pop()!);
  }

  if (wordTimings && wordTimings.length === allWords.length) {
    let wordCursor = 0;
    const alignedChunks: CaptionChunk[] = rawGroups.map((words) => {
      const slice = wordTimings.slice(wordCursor, wordCursor + words.length);
      wordCursor += words.length;
      const startFrame = Math.max(0, Math.round(slice[0].start_sec * fps));
      const endFrame = Math.min(
        totalAudioFrames,
        Math.max(startFrame + 4, Math.round(slice[slice.length - 1].end_sec * fps) + 2)
      );
      const wordStartFrames = slice.map((wt, idx) =>
        idx === 0 ? startFrame : Math.max(startFrame, Math.round(wt.start_sec * fps))
      );
      return {
        text: words.join(" "),
        words,
        startFrame,
        endFrame,
        wordStartFrames,
      };
    });

    const maxBridgeGap = Math.max(6, Math.round(0.30 * fps));
    for (let i = 0; i < alignedChunks.length - 1; i++) {
      const gap = alignedChunks[i + 1].startFrame - alignedChunks[i].endFrame;
      if (gap >= 0 && gap <= maxBridgeGap) {
        alignedChunks[i].endFrame = alignedChunks[i + 1].startFrame;
      } else if (gap < 0) {
        alignedChunks[i].endFrame = Math.max(
          alignedChunks[i].startFrame + 2,
          alignedChunks[i + 1].startFrame
        );
      }
    }
    return alignedChunks;
  }

  const weights = rawGroups.map((g) => Math.max(2, g.join(" ").length));
  const totalWeight = weights.reduce((acc, w) => acc + w, 0);
  let cursor = 0;
  return rawGroups.map((words, idx) => {
    const isLast = idx === rawGroups.length - 1;
    const allocated = isLast
      ? totalAudioFrames - cursor
      : Math.max(5, Math.round((weights[idx] / totalWeight) * totalAudioFrames));
    const chunk: CaptionChunk = {
      text: words.join(" "),
      words,
      startFrame: cursor,
      endFrame: Math.max(cursor + 1, cursor + allocated),
    };
    cursor += allocated;
    return chunk;
  });
}

/**
 * Ported 1:1 from F:\VCB\ck\doi-thuong-veo-studio\remotion-cartoon\src\components\BouncingCaptions.tsx
 * Skill 06b: Platform-exact UI Safe-Zone margins for YouTube Shorts, Facebook Reels & TikTok.
 */
const BouncingCaptions: React.FC<{
  charId: string;
  chunks: CaptionChunk[];
  targetPlatform?: TargetPlatform9x16;
}> = ({ charId, chunks, targetPlatform = "youtube_shorts" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const activeChunkIndex = chunks.findIndex(
    (c) => frame >= c.startFrame && frame < c.endFrame
  );
  if (activeChunkIndex === -1) return null;

  const chunk = chunks[activeChunkIndex];
  const localChunkFrame = frame - chunk.startFrame;
  const chunkDuration = Math.max(1, chunk.endFrame - chunk.startFrame);

  const popScale = spring({
    fps,
    frame: localChunkFrame,
    config: { damping: 12, stiffness: 245, mass: 0.62 },
  });
  const tiltDeg = activeChunkIndex % 2 === 0 ? -1.2 : 1.2;

  const progressInChunk = interpolate(localChunkFrame, [0, chunkDuration], [0, 1], {
    extrapolateRight: "clamp",
  });
  let activeWordIdx = Math.min(
    chunk.words.length - 1,
    Math.floor(progressInChunk * chunk.words.length)
  );
  if (chunk.wordStartFrames && chunk.wordStartFrames.length === chunk.words.length) {
    let matchedIdx = 0;
    for (let i = 0; i < chunk.wordStartFrames.length; i++) {
      if (frame >= chunk.wordStartFrames[i]) {
        matchedIdx = i;
      } else {
        break;
      }
    }
    activeWordIdx = matchedIdx;
  }

  const activeWordColor = CHAR_THEMES[charId]?.wordHighlight ?? "#FACC15";
  const captionFontSize = chunk.text.length > 20 ? 54 : chunk.text.length > 15 ? 58 : 64;
  const safeZone =
    targetPlatform === "facebook_reels"
      ? { paddingBottom: 420, paddingLeft: 56, paddingRight: 148 }
      : targetPlatform === "tiktok"
        ? { paddingBottom: 404, paddingLeft: 52, paddingRight: 156 }
        : { paddingBottom: 292, paddingLeft: 64, paddingRight: 104 };

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        alignItems: "center",
        paddingBottom: safeZone.paddingBottom,
        paddingLeft: safeZone.paddingLeft,
        paddingRight: safeZone.paddingRight,
        pointerEvents: "none",
        zIndex: 20,
      }}
    >
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          transform: `scale(${interpolate(popScale, [0, 1], [0.76, 1])}) rotate(${tiltDeg}deg)`,
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "13px",
            textAlign: "center",
            fontFamily: "'Montserrat', 'Arial Black', 'Segoe UI', sans-serif",
            fontWeight: 900,
            fontSize: captionFontSize,
            lineHeight: 1.16,
            textTransform: "uppercase",
          }}
        >
          {chunk.words.map((word, wIdx) => {
            const isHighlighted = wIdx === activeWordIdx;
            return (
              <span
                key={`${word}-${wIdx}`}
                style={{
                  color: isHighlighted ? activeWordColor : "#FFFFFF",
                  WebkitTextStroke: "11px #090D16",
                  paintOrder: "stroke fill",
                  textShadow: "0 8px 0 #090D16, 0 12px 24px rgba(0,0,0,0.68)",
                  transform: isHighlighted ? "scale(1.09) translateY(-4px)" : "scale(1)",
                  display: "inline-block",
                }}
              >
                {word}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/**
 * Ported 1:1 from F:\VCB\ck\doi-thuong-veo-studio\remotion-cartoon\src\components\CharacterIntroTag.tsx
 */
const CharacterIntroCard9x16: React.FC<{
  charId: string;
  totalFrames: number;
  topOffsetPx?: number;
}> = ({ charId, totalFrames, topOffsetPx = 170 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bio = CHAR_THEMES[charId];
  if (!bio) return null;

  const enter = spring({
    fps,
    frame,
    config: { damping: 13, stiffness: 210, mass: 0.75 },
  });
  const fadeStart = Math.max(20, totalFrames - Math.round(0.5 * fps));
  const exit = interpolate(frame, [fadeStart, totalFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const slideX = interpolate(enter, [0, 1], [-460, 0]);
  const exitOffset = interpolate(frame, [fadeStart, totalFrames], [0, -80], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        top: topOffsetPx,
        left: 44,
        transform: `translateX(${slideX + exitOffset}px) rotate(-1.4deg)`,
        opacity: exit,
        backgroundColor: "#FFFBEB",
        border: "6px solid #090D16",
        borderLeft: `18px solid ${bio.accent}`,
        borderRadius: 20,
        padding: "14px 28px 16px",
        boxShadow: "0 10px 0 #090D16, 0 16px 32px rgba(0,0,0,0.45)",
        fontFamily: "'Montserrat', 'Segoe UI', sans-serif",
        maxWidth: 760,
        pointerEvents: "none",
        zIndex: 22,
      }}
    >
      <div
        style={{
          display: "inline-block",
          backgroundColor: bio.accent,
          color: "#FFFFFF",
          fontSize: 20,
          fontWeight: 900,
          letterSpacing: 1.4,
          padding: "4px 14px",
          borderRadius: 999,
          marginBottom: 6,
        }}
      >
        {bio.roleTag}
      </div>
      <div
        style={{
          fontSize: 36,
          fontWeight: 900,
          color: "#090D16",
          letterSpacing: 0.8,
          lineHeight: 1.12,
        }}
      >
        ★ {bio.title}
      </div>
      <div
        style={{
          fontSize: 26,
          fontWeight: 800,
          color: "#1E293B",
          marginTop: 5,
          lineHeight: 1.28,
        }}
      >
        {bio.trait}
      </div>
    </div>
  );
};

/**
 * Ported 1:1 from F:\VCB\ck\doi-thuong-veo-studio\remotion-cartoon\src\components\BrandWatermark.tsx
 */
const BrandWatermark9x16: React.FC<{
  activeBioWindows: Array<{ fromFrame: number; durFrames: number }>;
}> = ({ activeBioWindows }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const slots = [
    { side: "right" as const, top: 114, insetX: 86 },
    { side: "left" as const, top: 114, insetX: 84 },
    { side: "right" as const, top: 206, insetX: 92 },
    { side: "left" as const, top: 206, insetX: 88 },
  ];
  const cycleFrames = Math.round(35 * fps);
  const slotIndex = Math.floor(frame / cycleFrames) % slots.length;
  const localFrame = frame % cycleFrames;
  const slot = slots[slotIndex];
  const fadeFrames = Math.round(0.6 * fps);
  const enterOpacity =
    frame < fadeFrames
      ? interpolate(frame, [4, fadeFrames], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
      : interpolate(localFrame, [0, fadeFrames], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const exitOpacity =
    frame >= durationInFrames - fadeFrames
      ? 1
      : interpolate(localFrame, [cycleFrames - fadeFrames, cycleFrames - 1], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  const hasOverlappingBio =
    slot.side === "left" &&
    slot.top > 130 &&
    activeBioWindows.some((w) => frame >= w.fromFrame - 6 && frame <= w.fromFrame + w.durFrames + 6);
  const resolvedTop = hasOverlappingBio ? 112 : slot.top;
  const driftX = Math.sin(frame * 0.032) * 9;
  const driftY = Math.cos(frame * 0.023) * 5;
  const finalOpacity = 0.44 * enterOpacity * exitOpacity;
  if (finalOpacity <= 0.01) return null;

  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 25 }}>
      <div
        style={{
          position: "absolute",
          top: resolvedTop,
          ...(slot.side === "left" ? { left: slot.insetX } : { right: slot.insetX }),
          transform: `translate3d(${driftX.toFixed(2)}px, ${driftY.toFixed(2)}px, 0)`,
          opacity: finalOpacity,
          display: "inline-flex",
          alignItems: "center",
          gap: 9,
          backgroundColor: "rgba(12, 18, 30, 0.32)",
          border: "1.5px solid rgba(255, 255, 255, 0.26)",
          borderRadius: 999,
          padding: "6px 16px 6px 12px",
          boxShadow: "0 3px 10px rgba(0, 0, 0, 0.35)",
          fontFamily: "'Montserrat', 'Segoe UI', sans-serif",
        }}
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
          <path d="M12 2.5L21 7.5L12 12.5L3 7.5L12 2.5Z" fill="#FDE047" />
          <path d="M3 7.5L12 12.5V22L3 17V7.5Z" fill="#FB923C" />
          <path d="M21 7.5L12 12.5V22L21 17V7.5Z" fill="#EA580C" />
          <path d="M12 2.5L21 7.5V17L12 22L3 17V7.5L12 2.5Z" stroke="#090D16" strokeWidth="1.6" strokeLinejoin="round" />
        </svg>
        <span
          style={{
            color: "#FFFFFF",
            fontSize: 22,
            fontWeight: 800,
            letterSpacing: 0.5,
            lineHeight: 1.05,
            textShadow: "0 2px 5px rgba(0, 0, 0, 0.78), 0 0 2px rgba(9, 13, 22, 0.9)",
          }}
        >
          @XomDatSet
        </span>
      </div>
    </AbsoluteFill>
  );
};

function resolveBgmMood(phase: string): { file: string; loopSec: number; volume: number } {
  if (phase === "true_payoff_cliffhanger") {
    return { file: "audio_bank/bgm_tension.wav", loopSec: 2.86, volume: 0.13 };
  }
  if (phase === "false_bottom_twist") {
    return { file: "audio_bank/bgm_sneaky.wav", loopSec: 3.83, volume: 0.12 };
  }
  return { file: "audio_bank/bgm_playful.wav", loopSec: 3.36, volume: 0.11 };
}

/**
 * Zero-Color-Shift Disney+ Floating Dust Motes (`<FloatingDustMotes/>`):
 * Adds subtle sunlit dust specks (pure soft white, opacity <= 0.11, ZERO CSS color tint/filter)
 * so daytime apartment air feels alive like Pixar's Bao/Dug Days without altering 1 pixel of Google Veo's color!
 */
const FloatingDustMotes: React.FC = () => {
  const frame = useCurrentFrame();
  const motes = React.useMemo(
    () =>
      Array.from({ length: 12 }, (_, idx) => ({
        xPct: (idx * 37 + 11) % 92 + 4,
        yPct: (idx * 53 + 17) % 68 + 8,
        size: 3 + (idx % 3) * 1.5,
        speedX: 0.012 + (idx % 4) * 0.004,
        speedY: 0.008 + (idx % 3) * 0.003,
        phase: idx * 1.37,
      })),
    []
  );

  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 12, overflow: "hidden" }}>
      {motes.map((m, i) => {
        const dx = Math.sin(frame * m.speedX + m.phase) * 26;
        const dy = Math.cos(frame * m.speedY + m.phase * 0.8) * 18 - (frame * 0.08) % 30;
        const alpha = 0.05 + 0.06 * (0.5 + 0.5 * Math.sin(frame * 0.045 + m.phase));
        return (
          <div
            key={`mote-${i}`}
            style={{
              position: "absolute",
              left: `${m.xPct}%`,
              top: `${m.yPct}%`,
              width: m.size,
              height: m.size,
              borderRadius: "50%",
              backgroundColor: "#FFFFFF",
              opacity: alpha,
              transform: `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0)`,
              boxShadow: "0 0 6px rgba(255,255,255,0.55)",
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

/**
 * Zero-Color-Shift Damped Spring Impact Shake wrapper:
 * Triggers a crisp 4-frame micro-shake on impact beats (vase shatter, roach lunge, door slam) via pure translate3d!
 */
const ImpactShakeWrapper: React.FC<{
  shakeFrame?: number | null;
  intensity?: number;
  children: React.ReactNode;
}> = ({ shakeFrame, intensity = 5, children }) => {
  const frame = useCurrentFrame();
  if (shakeFrame == null || frame < shakeFrame || frame > shakeFrame + 8) {
    return <AbsoluteFill>{children}</AbsoluteFill>;
  }
  const dt = frame - shakeFrame;
  const decay = Math.exp(-dt * 0.52);
  const dx = Math.sin(dt * 2.9) * intensity * decay;
  const dy = Math.cos(dt * 3.7) * (intensity * 0.7) * decay;
  return (
    <AbsoluteFill style={{ transform: `translate3d(${dx.toFixed(2)}px, ${dy.toFixed(2)}px, 0) scale(1.015)` }}>
      {children}
    </AbsoluteFill>
  );
};

/**
 * 0-Credit Omni Optimizer (`04c-omni-credit-optimizer`):
 * Smooth Pixar-style camera move directly on a Nano Banana Pro keyframe (`0` Flow video credits, ZERO CSS color filters!).
 */
const MotionStillShot: React.FC<{
  src: string;
  preset?: string | null;
  totalFrames: number;
  fullBleedVertical: boolean;
}> = ({ src, preset = "ken_burns_push_in", totalFrames, fullBleedVertical }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const safeTotal = Math.max(12, totalFrames);

  let scale = 1.0;
  let tx = 0;
  let ty = 0;

  if (preset === "deadpan_freeze_zoom") {
    // Hold completely deadpan for 0.55s, then smooth comic zoom-in on blink beat!
    const holdEnd = Math.round(0.55 * fps);
    const zoomProg = spring({
      frame: Math.max(0, frame - holdEnd),
      fps,
      config: { damping: 18, stiffness: 110, mass: 0.9 },
    });
    scale = 1.0 + 0.085 * zoomProg;
    ty = -8 * zoomProg;
  } else if (preset === "top_down_slow_drift") {
    scale = interpolate(frame, [0, safeTotal], [1.02, 1.085], { extrapolateRight: "clamp" });
    tx = interpolate(frame, [0, safeTotal], [-8, 8], { extrapolateRight: "clamp" });
  } else if (preset === "snap_zoom_punch") {
    const snap = spring({ frame, fps, config: { damping: 12, stiffness: 220, mass: 0.6 } });
    scale = 1.0 + 0.11 * snap;
  } else {
    // ken_burns_push_in
    scale = interpolate(frame, [0, safeTotal], [1.0, 1.075], { extrapolateRight: "clamp" });
    ty = interpolate(frame, [0, safeTotal], [4, -6], { extrapolateRight: "clamp" });
  }

  const transform = `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) scale(${scale.toFixed(4)})`;

  if (fullBleedVertical) {
    return (
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", transform }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ backgroundColor: "#0c0e14", overflow: "hidden" }}>
      <AbsoluteFill style={{ overflow: "hidden", zIndex: 1 }}>
        <Img
          src={staticFile(src)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            filter: "blur(28px) brightness(0.42)",
            transform: "scale(1.08)",
          }}
        />
      </AbsoluteFill>
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", zIndex: 2 }}>
        <div
          style={{
            position: "relative",
            height: "100%",
            aspectRatio: "9 / 16",
            overflow: "hidden",
            boxShadow: "0 0 48px rgba(0, 0, 0, 0.72)",
          }}
        >
          <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", transform }} />
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/**
 * Skill 06b: Transient Platform-Native Opening Hook Overlay (0 CSS filters on video!).
 * - `facebook_reels`: 0.0s–2.2s high-contrast Sound-Off Hook Banner (`top: 168px`) for muted Newsfeed autoplay.
 * - `tiktok`: 0.0s–1.8s compact TikTok Search-Keyword Hook Pill (`top: 172px`) for Search SEO indexing.
 * - `youtube_shorts`: Never rendered (YouTube is >90% sound-on; clean theatrical frame maximizes VVSA).
 */
const PlatformHookOverlay9x16: React.FC<{
  platform: "facebook_reels" | "tiktok";
  text: string;
  totalFrames: number;
}> = ({ platform, text, totalFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cleanText = (text || "").trim();
  if (!cleanText) return null;

  const enter = spring({
    fps,
    frame,
    config: { damping: 13, stiffness: 240, mass: 0.65 },
  });
  const fadeOutFrames = Math.max(8, Math.round(0.35 * fps));
  const fadeStart = Math.max(12, totalFrames - fadeOutFrames);
  const exitOpacity = interpolate(frame, [fadeStart, totalFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const scale = interpolate(enter, [0, 1], [0.84, 1]);
  const translateY = interpolate(enter, [0, 1], [-36, 0]);

  if (platform === "tiktok") {
    return (
      <AbsoluteFill
        style={{
          justifyContent: "flex-start",
          alignItems: "center",
          paddingTop: 172,
          paddingLeft: 56,
          paddingRight: 132,
          pointerEvents: "none",
          zIndex: 24,
        }}
      >
        <div
          style={{
            opacity: exitOpacity,
            transform: `translateY(${translateY}px) scale(${scale})`,
            backgroundColor: "rgba(9, 13, 22, 0.86)",
            border: "4px solid #FACC15",
            borderRadius: 999,
            padding: "12px 26px",
            boxShadow: "0 8px 0 rgba(9, 13, 22, 0.92), 0 14px 26px rgba(0, 0, 0, 0.48)",
            fontFamily: "'Montserrat', 'Arial Black', 'Segoe UI', sans-serif",
            textAlign: "center",
            maxWidth: 840,
          }}
        >
          <span
            style={{
              fontSize: 32,
              fontWeight: 900,
              color: "#FEF08A",
              letterSpacing: 0.5,
              textTransform: "uppercase",
              lineHeight: 1.18,
            }}
          >
            {cleanText}
          </span>
        </div>
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-start",
        alignItems: "center",
        paddingTop: 168,
        paddingLeft: 52,
        paddingRight: 120,
        pointerEvents: "none",
        zIndex: 24,
      }}
    >
      <div
        style={{
          opacity: exitOpacity,
          transform: `translateY(${translateY}px) scale(${scale}) rotate(-0.8deg)`,
          backgroundColor: "#FFFBEB",
          border: "6px solid #090D16",
          borderBottom: "12px solid #DC2626",
          borderRadius: 22,
          padding: "14px 28px",
          boxShadow: "0 10px 0 #090D16, 0 16px 32px rgba(0, 0, 0, 0.45)",
          fontFamily: "'Montserrat', 'Arial Black', 'Segoe UI', sans-serif",
          textAlign: "center",
          maxWidth: 860,
        }}
      >
        <div
          style={{
            fontSize: 38,
            fontWeight: 900,
            color: "#090D16",
            letterSpacing: 0.5,
            textTransform: "uppercase",
            lineHeight: 1.18,
          }}
        >
          {cleanText}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const EpisodeMaster16x9: React.FC<EpisodeMasterProps> = ({
  storyboard,
  burnSubtitles = false,
  fullBleedVertical = false,
  alreadyIntroducedCharIds = [],
  cleanFeed = false,
  targetPlatform = "youtube_shorts",
  hookBannerText = "",
  shotStartIdx,
  shotEndIdx,
}) => {
  const { fps } = useVideoConfig();

  const startIdx = Math.max(0, shotStartIdx ?? 0);
  const endIdx = Math.min(storyboard.shots.length, shotEndIdx ?? storyboard.shots.length);
  const activeShots = storyboard.shots.slice(startIdx, endIdx);

  // Build exact shot timeline (+ optional 03i BRIDGE AI continuous camera glides) + continuous BGM/Ambience spans!
  let cursorFrames = 0;
  const scheduledShots = activeShots.map((shot, idx) => {
    const art = shot.artifacts as Record<string, unknown>;
    // Skill 06b: When slicing Part 2 (`startIdx > 0`), omit `bridge_before_mp4` on the very first shot so Part 2 starts crisp!
    const rawBridgeRel = (art.bridge_before_mp4 as string | null | undefined) || null;
    const bridgeRel = idx === 0 && startIdx > 0 ? null : rawBridgeRel;
    const bridgeSec = bridgeRel ? Number(art.bridge_duration_sec || 0) : 0;
    const bridgeFrames = bridgeSec > 0.2 ? Math.max(12, Math.round(bridgeSec * fps)) : 0;
    const bridgeRate = Number(art.bridge_playback_rate || 1.6);
    const bridgeStartFrame = cursorFrames;
    cursorFrames += bridgeFrames;

    const rawClipSec = art.actual_duration_sec as number | undefined;
    const baseSec = rawClipSec ? Math.min(shot.duration_sec, rawClipSec) : shot.duration_sec;
    const effectiveSec = Math.max(1.2, baseSec - (shot.artifacts.trim_end_sec || 0));
    const durFrames = Math.max(18, Math.round(effectiveSec * fps));
    const startFrame = cursorFrames;
    cursorFrames += durFrames;
    return { shot, idx, bridgeRel, bridgeStartFrame, bridgeFrames, bridgeRate, startFrame, durFrames };
  });

  const showPlatformHook =
    !cleanFeed &&
    fullBleedVertical &&
    Boolean((hookBannerText || "").trim()) &&
    (targetPlatform === "facebook_reels" || targetPlatform === "tiktok");
  const hookOverlayFrames = showPlatformHook
    ? Math.round((targetPlatform === "facebook_reels" ? 2.2 : 1.8) * fps)
    : 0;

  // Collect Pre-Impact Tactical Silence windows (0.8s-1.2s dead silence right before catastrophe/punchline!)
  const tacticalSilenceWindows: Array<{ start: number; end: number }> = [];
  for (const item of scheduledShots) {
    const silSec = Number(item.shot.audio_direction?.pre_impact_silence_sec || 0);
    if (silSec > 0.1) {
      const silFrames = Math.min(item.durFrames - 4, Math.round(silSec * fps));
      if (silFrames > 0) {
        tacticalSilenceWindows.push({
          start: item.startFrame + item.durFrames - silFrames,
          end: item.startFrame + item.durFrames,
        });
      }
    }
  }

  const isInTacticalSilence = (absFrame: number): boolean =>
    tacticalSilenceWindows.some((w) => absFrame >= w.start && absFrame < w.end);

  // Merge consecutive same-mood BGM spans across shots (including 03i bridge camera glides)
  const bgmSpans: Array<{ file: string; loopFrames: number; volume: number; startFrame: number; durationInFrames: number }> = [];
  for (const item of scheduledShots) {
    const mood = resolveBgmMood(item.shot.narrative_phase);
    const loopFrames = Math.max(24, Math.round(mood.loopSec * fps));
    const itemSpanFrames = item.bridgeFrames + item.durFrames;
    const itemSpanStart = item.bridgeStartFrame;
    const prev = bgmSpans[bgmSpans.length - 1];
    if (prev && prev.file === mood.file) {
      prev.durationInFrames += itemSpanFrames;
    } else {
      bgmSpans.push({
        file: mood.file,
        loopFrames,
        volume: mood.volume,
        startFrame: itemSpanStart,
        durationInFrames: itemSpanFrames,
      });
    }
  }

  // Merge consecutive same-zone Ambience spans across shots (Layer 3 of 8-Layer Sound Bible — ZERO Dead Air!)
  const ambSpans: Array<{ file: string; gainLin: number; loopFrames: number; startFrame: number; durationInFrames: number }> = [];
  for (const item of scheduledShots) {
    const ambFile = item.shot.audio_direction?.room_ambience_file || "amb_apartment_room_tone.wav";
    const ambDb = Number(item.shot.audio_direction?.room_ambience_gain_db ?? -34);
    const fullPath = `audio_bank/${ambFile}`;
    const itemSpanFrames = item.bridgeFrames + item.durFrames;
    const itemSpanStart = item.bridgeStartFrame;
    const prev = ambSpans[ambSpans.length - 1];
    if (prev && prev.file === fullPath) {
      prev.durationInFrames += itemSpanFrames;
    } else {
      ambSpans.push({
        file: fullPath,
        gainLin: dbToLinear(ambDb),
        loopFrames: Math.round(11.5 * fps),
        startFrame: itemSpanStart,
        durationInFrames: itemSpanFrames,
      });
    }
  }

  // Series-Wide First-Appearance Character Bio Cards (strictly ONCE per character across the entire series; disabled in cleanFeed!)
  const seenIntros = new Set<string>(alreadyIntroducedCharIds);
  const introOverlays: Array<{ charId: string; fromFrame: number; durFrames: number }> = [];
  if (fullBleedVertical && !cleanFeed) {
    for (const item of scheduledShots) {
      const sp =
        item.shot.characters_left_to_right.find((c) => c.mouth_state === "speaking") ||
        item.shot.characters_left_to_right[0];
      if (sp && CHAR_THEMES[sp.id] && !seenIntros.has(sp.id)) {
        seenIntros.add(sp.id);
        introOverlays.push({
          charId: sp.id,
          fromFrame: item.startFrame,
          durFrames: Math.min(Math.round(2.8 * fps), item.durFrames),
        });
      }
    }
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#090D16" }}>
      <style>
        {`@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@800;900&display=swap');`}
      </style>

      {/* 1A. Continuous Mood-Segmented BGM with REAL Pre-Impact Tactical Silence drop! */}
      {bgmSpans.map((span, idx) => (
        <Sequence key={`bgm-${idx}-${span.file}`} from={span.startFrame} durationInFrames={span.durationInFrames}>
          <Loop durationInFrames={span.loopFrames}>
            <Audio
              src={staticFile(span.file)}
              volume={(localF) => (isInTacticalSilence(span.startFrame + localF) ? 0 : span.volume)}
            />
          </Loop>
        </Sequence>
      ))}

      {/* 1B. Continuous Zone Room Ambience (Layer 3 Sound Bible — eliminates Dead Air, mutes cleanly on Tactical Silence!) */}
      {ambSpans.map((span, idx) => (
        <Sequence key={`amb-${idx}-${span.file}`} from={span.startFrame} durationInFrames={span.durationInFrames}>
          <Loop durationInFrames={span.loopFrames}>
            <Audio
              src={staticFile(span.file)}
              volume={(localF) => (isInTacticalSilence(span.startFrame + localF) ? 0 : span.gainLin)}
            />
          </Loop>
        </Sequence>
      ))}

      {/* 2. Frame-0 Lip-Sync Video Track, 03i BRIDGE AI Continuous Glides, 03h J-Cut & Motion-Stills (100% Untouched Raw Colors) */}
      <AbsoluteFill style={{ zIndex: 5 }}>
      {scheduledShots.map(({ shot, idx, bridgeRel, bridgeStartFrame, bridgeFrames, bridgeRate, startFrame, durFrames }) => {
        const isMotionStill = (shot as Record<string, unknown>).video_render_tier === "REMOTION_MOTION_STILL_0CREDIT";
        const videoRel = isMotionStill ? null : shot.artifacts.color_matched_mp4 || shot.artifacts.raw_video_mp4;
        const fallbackImg = shot.artifacts.keyframe_start_png || shot.artifacts.guide_start_png;
        const motionStillPreset = ((shot as Record<string, unknown>).motion_still_preset as string | undefined) || "ken_burns_push_in";
        const rawSec = (shot.artifacts as Record<string, unknown>).actual_duration_sec as number | undefined;
        const rawFrames = rawSec ? Math.max(1, Math.round(rawSec * fps)) : durFrames;
        // Skill 03h Law 5 + 03i: Disable J-Cut overhang if next shot opens with a 03i BRIDGE AI camera glide (already 0px continuous!)
        const nextItem = idx + 1 < scheduledShots.length ? scheduledShots[idx + 1] : null;
        const nextJCutSec = Number((nextItem?.shot.audio_direction as Record<string, unknown> | undefined)?.j_cut_lead_sec || 0);
        const nextHasBridge = Boolean(nextItem && nextItem.bridgeFrames > 0);
        const overhangFrames = !isMotionStill && !nextHasBridge && nextJCutSec > 0.04 ? Math.min(5, Math.round(nextJCutSec * fps)) : 0;
        const visualSpanFrames = durFrames + overhangFrames;
        const playFrames = Math.min(visualSpanFrames, rawFrames);
        const holdFrames = Math.max(0, visualSpanFrames - playFrames);
        const vp = (shot as Record<string, unknown>).visual_polish as
          | { impact_shake_at_sec?: number | null; impact_shake_intensity?: number; dust_motes?: boolean }
          | undefined;
        const shakeFrame = vp?.impact_shake_at_sec != null ? Math.round(vp.impact_shake_at_sec * fps) : null;
        const showDust = Boolean(vp?.dust_motes) && fullBleedVertical;

        return (
          <React.Fragment key={`vis-wrap-${shot.shot_id}-${idx}`}>
            {/* Skill 03i: Cross-Shot BRIDGE AI Continuous Camera Glide (KF_prev -> KF_curr, 100% Untouched Raw Veo Color) */}
            {bridgeRel && bridgeFrames > 0 && (
              <Sequence
                key={`bridge-${shot.shot_id}-${idx}`}
                from={bridgeStartFrame}
                durationInFrames={bridgeFrames}
                style={{ zIndex: 1000 - idx }}
              >
                {fullBleedVertical ? (
                  <AbsoluteFill>
                    <OffthreadVideo
                      src={staticFile(bridgeRel)}
                      muted
                      playbackRate={bridgeRate}
                      style={{ width: "100%", height: "100%", objectFit: "cover" }}
                    />
                  </AbsoluteFill>
                ) : (
                  <AbsoluteFill style={{ backgroundColor: "#0c0e14", overflow: "hidden" }}>
                    <AbsoluteFill style={{ overflow: "hidden", zIndex: 1 }}>
                      <OffthreadVideo
                        src={staticFile(bridgeRel)}
                        muted
                        playbackRate={bridgeRate}
                        style={{
                          width: "100%",
                          height: "100%",
                          objectFit: "cover",
                          filter: "blur(28px) brightness(0.42)",
                          transform: "scale(1.08)",
                        }}
                      />
                    </AbsoluteFill>
                    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", zIndex: 2 }}>
                      <div
                        style={{
                          position: "relative",
                          height: "100%",
                          aspectRatio: "9 / 16",
                          overflow: "hidden",
                          boxShadow: "0 0 48px rgba(0, 0, 0, 0.72)",
                        }}
                      >
                        <OffthreadVideo
                          src={staticFile(bridgeRel)}
                          muted
                          playbackRate={bridgeRate}
                          style={{ width: "100%", height: "100%", objectFit: "cover" }}
                        />
                      </div>
                    </AbsoluteFill>
                  </AbsoluteFill>
                )}
              </Sequence>
            )}

            <Sequence
              key={`vis-${shot.shot_id}-${idx}`}
              from={startFrame}
              durationInFrames={visualSpanFrames}
              style={{ zIndex: 1000 - idx }}
            >
            <ImpactShakeWrapper shakeFrame={shakeFrame} intensity={vp?.impact_shake_intensity ?? 5}>
              {videoRel ? (
                fullBleedVertical ? (
                  <AbsoluteFill>
                    <Sequence from={0} durationInFrames={playFrames}>
                      <OffthreadVideo
                        src={staticFile(videoRel)}
                        muted
                        playbackRate={1}
                        style={{ width: "100%", height: "100%", objectFit: "cover" }}
                      />
                    </Sequence>
                    {holdFrames > 0 && (
                      <Sequence from={playFrames} durationInFrames={holdFrames}>
                        <Freeze frame={Math.max(0, playFrames - 1)}>
                          <OffthreadVideo
                            src={staticFile(videoRel)}
                            muted
                            playbackRate={1}
                            style={{ width: "100%", height: "100%", objectFit: "cover" }}
                          />
                        </Freeze>
                      </Sequence>
                    )}
                    {showDust && <FloatingDustMotes />}
                  </AbsoluteFill>
                ) : (
                  <AbsoluteFill style={{ backgroundColor: "#0c0e14", overflow: "hidden" }}>
                    {/* Background ambient side-blur layer (explicitly isolated in its own AbsoluteFill so Flexbox never pushes foreground off-screen!) */}
                    <AbsoluteFill style={{ overflow: "hidden", zIndex: 1 }}>
                      <Sequence from={0} durationInFrames={playFrames}>
                        <OffthreadVideo
                          src={staticFile(videoRel)}
                          muted
                          playbackRate={1}
                          style={{
                            width: "100%",
                            height: "100%",
                            objectFit: "cover",
                            filter: "blur(28px) brightness(0.42)",
                            transform: "scale(1.08)",
                          }}
                        />
                      </Sequence>
                      {holdFrames > 0 && (
                        <Sequence from={playFrames} durationInFrames={holdFrames}>
                          <Freeze frame={Math.max(0, playFrames - 1)}>
                            <OffthreadVideo
                              src={staticFile(videoRel)}
                              muted
                              playbackRate={1}
                              style={{
                                width: "100%",
                                height: "100%",
                                objectFit: "cover",
                                filter: "blur(28px) brightness(0.42)",
                                transform: "scale(1.08)",
                              }}
                            />
                          </Freeze>
                        </Sequence>
                      )}
                    </AbsoluteFill>
                    {/* Sharp centered 9:16 foreground video (100% untouched raw Google Omni/Veo color, ZERO CSS filters!) */}
                    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", zIndex: 2 }}>
                      <div
                        style={{
                          position: "relative",
                          height: "100%",
                          aspectRatio: "9 / 16",
                          overflow: "hidden",
                          boxShadow: "0 0 48px rgba(0, 0, 0, 0.72)",
                        }}
                      >
                        <Sequence from={0} durationInFrames={playFrames}>
                          <OffthreadVideo
                            src={staticFile(videoRel)}
                            muted
                            playbackRate={1}
                            style={{ width: "100%", height: "100%", objectFit: "cover" }}
                          />
                        </Sequence>
                        {holdFrames > 0 && (
                          <Sequence from={playFrames} durationInFrames={holdFrames}>
                            <Freeze frame={Math.max(0, playFrames - 1)}>
                              <OffthreadVideo
                                src={staticFile(videoRel)}
                                muted
                                playbackRate={1}
                                style={{ width: "100%", height: "100%", objectFit: "cover" }}
                              />
                            </Freeze>
                          </Sequence>
                        )}
                      </div>
                    </AbsoluteFill>
                  </AbsoluteFill>
                )
              ) : fallbackImg ? (
                <AbsoluteFill>
                  <MotionStillShot
                    src={fallbackImg}
                    preset={motionStillPreset}
                    totalFrames={durFrames}
                    fullBleedVertical={fullBleedVertical}
                  />
                  {showDust && <FloatingDustMotes />}
                </AbsoluteFill>
              ) : null}
            </ImpactShakeWrapper>
          </Sequence>
          </React.Fragment>
        );
      })}
      </AbsoluteFill>

      {/* 3. Episode-Level Dialogue Audio Spans + J-Cut Foley Cues + Word-Timing-Synced BouncingCaptions */}
      {scheduledShots.map(({ shot, startFrame, durFrames }) => {
        const ad = shot.audio_direction;
        const tts = ad.dialogue_tts;
        const speaker = shot.characters_left_to_right.find((c) => c.mouth_state === "speaking");
        const audioFrames = tts ? Math.max(12, Math.round(tts.duration_sec * fps)) : durFrames;
        const jCutFrames = Math.round(Number((ad as Record<string, unknown>).j_cut_lead_sec || 0) * fps);
        const chunks =
          speaker?.dialogue_vi
            ? buildCaptionChunks(
                speaker.dialogue_vi,
                Math.min(durFrames, audioFrames + 4),
                4,
                tts?.word_timings,
                fps
              )
            : [];

        return (
          <React.Fragment key={`aud-wrap-${shot.shot_id}`}>
            {/* Episode-level Audio Sequence: never hard-chops trailing consonants at cut boundary! */}
            {tts && (
              <Sequence
                from={startFrame + Math.round((tts.start_sec || 0) * fps)}
                durationInFrames={audioFrames + Math.round(0.12 * fps)}
              >
                <Audio src={staticFile(tts.file)} volume={1.0} />
              </Sequence>
            )}

            {/* Episode-level Foley & Spot SFX (up to 4 cues/shot; suppress cliffhanger slams in cleanFeed for smooth full-movie seams!) */}
            {(ad.sfx_cues || [])
              .filter((c) => !(cleanFeed && /cliffhanger/i.test(c.file)))
              .slice(0, 4)
              .map((cue, cIdx) => {
              const rawAt = Math.round(cue.at_sec * fps);
              const absFrom = Math.max(0, startFrame + rawAt - (cIdx === 0 ? jCutFrames : 0));
              const cueDur = Math.max(12, durFrames - rawAt + jCutFrames + 6);
              return (
                <Sequence key={`sfx-${shot.shot_id}-${cIdx}`} from={absFrom} durationInFrames={cueDur}>
                  <Audio src={staticFile(`audio_bank/${cue.file}`)} volume={dbToLinear(cue.gain_db)} />
                </Sequence>
              );
            })}

            <Sequence from={startFrame} durationInFrames={durFrames}>
              {!cleanFeed && fullBleedVertical && speaker?.dialogue_vi && chunks.length > 0 ? (
                <BouncingCaptions charId={speaker.id} chunks={chunks} targetPlatform={targetPlatform} />
              ) : !cleanFeed && burnSubtitles && speaker?.dialogue_vi ? (
                <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 64 }}>
                  <div
                    style={{
                      backgroundColor: "rgba(15, 16, 22, 0.78)",
                      color: "#FFFDF7",
                      padding: "12px 28px",
                      borderRadius: 12,
                      fontSize: 38,
                      fontWeight: 700,
                      fontFamily: "sans-serif",
                      maxWidth: "82%",
                      textAlign: "center",
                    }}
                  >
                    {speaker.dialogue_vi}
                  </div>
                </AbsoluteFill>
              ) : null}
            </Sequence>
          </React.Fragment>
        );
      })}

      {/* 4. Skill 06b Transient Hook Overlay (Facebook Reels 0-2.2s / TikTok 0-1.8s) + Series-First Bio Cards + @XomDatSet Watermark */}
      {showPlatformHook && hookOverlayFrames > 0 && (targetPlatform === "facebook_reels" || targetPlatform === "tiktok") && (
        <Sequence from={0} durationInFrames={hookOverlayFrames}>
          <PlatformHookOverlay9x16
            platform={targetPlatform}
            text={hookBannerText}
            totalFrames={hookOverlayFrames}
          />
        </Sequence>
      )}

      {!cleanFeed &&
        fullBleedVertical &&
        introOverlays.map((ov) => {
          const overlapsHook = hookOverlayFrames > 0 && ov.fromFrame < hookOverlayFrames;
          return (
            <Sequence key={`intro-${ov.charId}`} from={ov.fromFrame} durationInFrames={ov.durFrames}>
              <CharacterIntroCard9x16
                charId={ov.charId}
                totalFrames={ov.durFrames}
                topOffsetPx={overlapsHook ? 304 : 170}
              />
            </Sequence>
          );
        })}

      {!cleanFeed && fullBleedVertical && <BrandWatermark9x16 activeBioWindows={introOverlays} />}
    </AbsoluteFill>
  );
};
