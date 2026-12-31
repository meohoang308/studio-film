import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Loop,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type { SurvivalBeat, SurvivalEpisodePlan } from "../../schemas/survival_models";

export interface SurvivalShortProps {
  plan: SurvivalEpisodePlan;
  audioMasterRel?: string;
  shortTag: string;
  ctaText: string;
  startSec?: number;
  endSec?: number;
}

const COLORS = {
  bg: "#0B111A",
  slate: "#111827",
  amber: "#F59E0B",
  crimson: "#DC2626",
  emerald: "#10B981",
  text: "#F9FAFB",
};

const ShortBeatView: React.FC<{
  beat: SurvivalBeat;
  locationLabel: string;
  isLast: boolean;
  ctaText: string;
}> = ({ beat, locationLabel, isLast, ctaText }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 14, stiffness: 130 } });
  const zoom = interpolate(frame, [0, Math.max(1, durationInFrames)], [1.0, 1.08], {
    extrapolateRight: "clamp",
  });
  const isDanger = ["CRITICAL", "EXTREME"].includes(String(beat.hud.danger_level).toUpperCase());
  const accent = isDanger ? COLORS.crimson : beat.hud.danger_level === "SAFE" ? COLORS.emerald : COLORS.amber;

  return (
    <AbsoluteFill style={{ background: COLORS.bg, fontFamily: "'Segoe UI', Arial, sans-serif" }}>
      {/* Visual Stage */}
      {beat.resolved_media_rel ? (
        beat.resolved_media_kind === "video" ? (
          <Loop durationInFrames={Math.max(30, Math.floor(((beat.resolved_media_duration_sec || 4.8) / 0.85) * 30) - 2)}>
            <OffthreadVideo
              src={staticFile(beat.resolved_media_rel)}
              muted
              playbackRate={0.85}
              style={{ width: "100%", height: "100%", objectFit: "cover", opacity: 0.9 }}
            />
          </Loop>
        ) : (
          <Img
            src={staticFile(beat.resolved_media_rel)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${zoom})`,
              opacity: 0.9,
            }}
          />
        )
      ) : (
        <AbsoluteFill
          style={{
            background:
              "radial-gradient(circle at 50% 35%, #1E3A5F 0%, #0F172A 50%, #0B111A 95%)",
          }}
        >
          <svg width={1080} height={1920} style={{ opacity: 0.25 }}>
            {[160, 290, 420].map((r, idx) => (
              <ellipse
                key={r}
                cx={540}
                cy={720}
                rx={r}
                ry={r * 0.52}
                fill="none"
                stroke={idx % 2 === 0 ? accent : "#38BDF8"}
                strokeWidth={3}
                strokeDasharray="20 20"
                transform={`rotate(${frame * (0.6 + idx * 0.2)} 540 720)`}
              />
            ))}
          </svg>
        </AbsoluteFill>
      )}

      {/* Subtle top & bottom gradient scrims for crisp readability */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(11,17,26,0.88) 0%, rgba(11,17,26,0.12) 28%, rgba(11,17,26,0.2) 56%, rgba(11,17,26,0.94) 100%)",
        }}
      />

      {/* Top HUD Telemetry (YouTube Shorts safe zone) */}
      <div
        style={{
          position: "absolute",
          top: 96,
          left: 48,
          right: 48,
          display: "flex",
          flexDirection: "column",
          gap: 14,
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span
            style={{
              padding: "8px 18px",
              borderRadius: 8,
              background: accent,
              color: "#FFF",
              fontFamily: "monospace",
              fontWeight: 900,
              fontSize: 24,
            }}
          >
            {beat.hud.danger_level} • {beat.hud.metric_a_value || `${beat.hud.wind_mph} MPH`}
          </span>
          <span
            style={{
              padding: "8px 18px",
              borderRadius: 8,
              background: "rgba(17,24,39,0.9)",
              border: `2px solid ${COLORS.amber}`,
              color: COLORS.amber,
              fontFamily: "monospace",
              fontWeight: 900,
              fontSize: 24,
            }}
          >
            ODDS: {beat.hud.survival_odds_pct}%
          </span>
        </div>
        <div
          style={{
            fontFamily: "monospace",
            color: "#CBD5E1",
            fontSize: 22,
            fontWeight: 700,
            letterSpacing: 1.2,
          }}
        >
          ZERO HOUR • {locationLabel}
        </div>
      </div>

      {/* Center Fork / Hook Card */}
      <div
        style={{
          position: "absolute",
          top: 460,
          left: 52,
          right: 52,
          transform: `scale(${0.94 + 0.06 * pop})`,
        }}
      >
        {beat.decision_fork ? (
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            <div
              style={{
                padding: "14px 24px",
                borderRadius: 12,
                background: COLORS.amber,
                color: COLORS.bg,
                fontFamily: "monospace",
                fontWeight: 900,
                fontSize: 26,
                textAlign: "center",
              }}
            >
              {beat.decision_fork.title}
            </div>
            {[beat.decision_fork.choice_a, beat.decision_fork.choice_b].map((ch) => {
              const rev = beat.decision_fork?.reveal_phase === "reveal";
              const col = rev ? (ch.outcome === "SURVIVE" ? COLORS.emerald : COLORS.crimson) : COLORS.amber;
              return (
                <div
                  key={ch.label}
                  style={{
                    padding: "28px 30px",
                    borderRadius: 18,
                    background: "rgba(17,24,39,0.93)",
                    border: `4px solid ${col}`,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
                    <span style={{ color: COLORS.amber, fontFamily: "monospace", fontSize: 30, fontWeight: 900 }}>
                      CHOICE {ch.label}
                    </span>
                    {rev && (
                      <span
                        style={{
                          padding: "4px 16px",
                          borderRadius: 8,
                          background: col,
                          color: "#FFF",
                          fontFamily: "monospace",
                          fontSize: 26,
                          fontWeight: 900,
                        }}
                      >
                        {ch.outcome === "SURVIVE" ? "✓ SURVIVE" : "✕ FATAL"}
                      </span>
                    )}
                  </div>
                  <div style={{ color: COLORS.text, fontSize: 34, fontWeight: 800, lineHeight: 1.25 }}>
                    {ch.text}
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div
            style={{
              padding: "32px 34px",
              borderRadius: 18,
              background: "rgba(11,17,26,0.78)",
              borderLeft: `8px solid ${accent}`,
            }}
          >
            <div style={{ color: accent, fontFamily: "monospace", fontSize: 24, fontWeight: 900, marginBottom: 14 }}>
              {beat.hud.clock_label}
            </div>
            <div style={{ color: COLORS.text, fontSize: 40, fontWeight: 900, lineHeight: 1.28 }}>
              {beat.narration_en.slice(0, 145)}
              {beat.narration_en.length > 145 ? "…" : ""}
            </div>
          </div>
        )}
      </div>

      {/* Bottom Safe-Zone Caption / Related Video CTA (`paddingBottom >= 292px`) */}
      <div
        style={{
          position: "absolute",
          bottom: 305,
          left: 56,
          right: 104,
          textAlign: "center",
        }}
      >
        {isLast ? (
          <div
            style={{
              display: "inline-block",
              padding: "20px 30px",
              borderRadius: 14,
              background: COLORS.amber,
              color: COLORS.bg,
              fontSize: 30,
              fontWeight: 900,
              lineHeight: 1.25,
            }}
          >
            {ctaText}
          </div>
        ) : (
          <div
            style={{
              display: "inline-block",
              padding: "14px 24px",
              borderRadius: 12,
              background: "rgba(7,11,17,0.86)",
              color: COLORS.text,
              fontSize: 30,
              fontWeight: 800,
              lineHeight: 1.28,
            }}
          >
            {beat.hud.clock_label} • {beat.hud.metric_b_label || "PRESSURE"}{" "}
            {beat.hud.metric_b_value || `${beat.hud.pressure_mb} MB`}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

export const SurvivalShort9x16: React.FC<SurvivalShortProps> = ({
  plan,
  audioMasterRel,
  shortTag,
  ctaText,
  startSec,
  endSec,
}) => {
  const { fps } = useVideoConfig();
  const tagged = (plan.beats || []).filter((bt) => bt.short_clip_tag === shortTag);
  const slice = tagged.length > 0 ? tagged : (plan.beats || []).slice(0, 4);
  const s0 = startSec ?? slice[0]?.actual_start_sec ?? 0;
  const e0 = endSec ?? slice[slice.length - 1]?.actual_end_sec ?? s0 + 45;
  const cappedEnd = Math.min(e0, s0 + 58);

  return (
    <AbsoluteFill style={{ background: COLORS.bg, fontFamily: "'Segoe UI', Arial, sans-serif" }}>
      {audioMasterRel && (
        <Audio src={staticFile(audioMasterRel)} startFrom={Math.max(0, Math.round(s0 * fps))} />
      )}
      {slice.map((bt, idx) => {
        const bs = Math.max(s0, bt.actual_start_sec ?? s0);
        const be = Math.min(cappedEnd, bt.actual_end_sec ?? bs + 6);
        if (be <= bs + 0.2) return null;
        const fromF = Math.max(0, Math.round((bs - s0) * fps));
        const durF = Math.max(12, Math.round((be - bs) * fps));
        return (
          <Sequence key={bt.beat_id} from={fromF} durationInFrames={durF}>
            <ShortBeatView
              beat={bt}
              locationLabel={plan.location_label || "ZERO HOUR"}
              isLast={idx === slice.length - 1 || be >= cappedEnd - 0.1}
              ctaText={ctaText}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
