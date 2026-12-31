import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import type { SurvivalEpisodePlan } from "../../schemas/survival_models";

export interface SurvivalShortCoverProps {
  plan: SurvivalEpisodePlan;
  sliceIndex: number;
  bgImageRel?: string | null;
}

export const SurvivalShortCoverCard: React.FC<SurvivalShortCoverProps> = ({
  plan,
  sliceIndex = 0,
  bgImageRel,
}) => {
  const sl = plan.shorts_slices?.[sliceIndex] || {
    short_id: `short${sliceIndex + 1}`,
    title_no_shorts_tag: plan.title_primary,
    tag: "short1",
    cta_text: "Full survival sim — tap Related Video ↓",
  };
  const accent = sl.cover_accent_hex || (sliceIndex === 0 ? "#DC2626" : "#F59E0B");
  const prefix = plan.thumb_badge_prefix
    ? `${plan.thumb_badge_prefix} • `
    : plan.episode_id?.includes("ef5")
    ? "EF5 • "
    : "";
  const badgeText = `${prefix}${sl.cover_badge || "SURVIVAL TEST"}`;
  const line1 = sl.cover_line1 || "SURVIVE";
  const line2 = sl.cover_line2 || "OR FAIL?";

  return (
    <AbsoluteFill
      style={{
        fontFamily: "'Arial Black', 'Segoe UI', system-ui, sans-serif",
        background:
          "radial-gradient(circle at 50% 42%, #3B1114 0%, #0E1826 52%, #070B11 100%)",
        overflow: "hidden",
      }}
    >
      {bgImageRel && (
        <Img
          src={staticFile(bgImageRel)}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: 0.88,
          }}
        />
      )}

      {/* Clean upper & lower readability scrims keeping center artwork punchy */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(7,11,17,0.90) 0%, rgba(7,11,17,0.34) 30%, rgba(7,11,17,0.52) 55%, rgba(7,11,17,0.94) 100%)",
        }}
      />

      {/* Top Urgency Badge */}
      <div
        style={{
          position: "absolute",
          top: 150,
          left: 56,
          right: 56,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            padding: "16px 34px",
            borderRadius: 14,
            background: accent,
            color: accent === "#F59E0B" ? "#0B111A" : "#FFFFFF",
            fontFamily: "monospace",
            fontWeight: 900,
            fontSize: 38,
            letterSpacing: 2,
            textTransform: "uppercase",
            boxShadow: "0 12px 32px rgba(0,0,0,0.55)",
          }}
        >
          {badgeText}
        </div>
      </div>

      {/* Giant High-Contrast 2-Line Mobile Hook Headline */}
      <div
        style={{
          position: "absolute",
          left: 48,
          right: 48,
          top: 640,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          gap: 12,
        }}
      >
        <div
          style={{
            fontSize: 132,
            fontWeight: 900,
            lineHeight: 1.0,
            color: "#FFFFFF",
            textTransform: "uppercase",
            letterSpacing: -1.5,
            textShadow: "0 10px 36px rgba(0,0,0,0.95), 0 4px 0 rgba(0,0,0,0.85)",
          }}
        >
          {line1}
        </div>
        <div
          style={{
            fontSize: 132,
            fontWeight: 900,
            lineHeight: 1.0,
            color: accent === "#F59E0B" ? "#F59E0B" : "#FDE047",
            textTransform: "uppercase",
            letterSpacing: -1.5,
            textShadow: "0 10px 36px rgba(0,0,0,0.95), 0 4px 0 rgba(0,0,0,0.85)",
          }}
        >
          {line2}
        </div>
      </div>

      {/* Bottom Safe-Zone CTA Pill (`bottom >= 260px` above YouTube Shorts UI chrome) */}
      <div
        style={{
          position: "absolute",
          bottom: 260,
          left: 56,
          right: 56,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <div
          style={{
            padding: "18px 34px",
            borderRadius: 16,
            background: "rgba(11,17,26,0.92)",
            border: "4px solid #F59E0B",
            color: "#F9FAFB",
            fontFamily: "monospace",
            fontWeight: 900,
            fontSize: 32,
            letterSpacing: 1.2,
            textAlign: "center",
            boxShadow: "0 14px 38px rgba(0,0,0,0.6)",
          }}
        >
          CHOICE A vs CHOICE B • FULL SIM ↓
        </div>
      </div>

      {/* Subtle top-left series corner tag */}
      <div
        style={{
          position: "absolute",
          top: 72,
          left: 0,
          right: 0,
          textAlign: "center",
          fontFamily: "monospace",
          fontSize: 26,
          fontWeight: 800,
          color: "rgba(229,231,235,0.82)",
          letterSpacing: 3,
        }}
      >
        ZERO HOUR SURVIVAL
      </div>
    </AbsoluteFill>
  );
};
