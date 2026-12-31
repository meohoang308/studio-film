import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import type { SurvivalEpisodePlan } from "../../schemas/survival_models";

export interface SurvivalThumbnailProps {
  plan: SurvivalEpisodePlan;
  variantIndex: number;
  bgImageRel?: string | null;
}

export const SurvivalThumbnailCard: React.FC<SurvivalThumbnailProps> = ({
  plan,
  variantIndex = 0,
  bgImageRel,
}) => {
  const variant =
    plan.titles_ab_test?.[variantIndex] || {
      variant: "A",
      title: plan.title_primary,
      thumb_line1: "47 SECONDS",
      thumb_line2: "LEFT",
      thumb_sub: "204 MPH • EF5",
      accent_hex: "#DC2626",
    };

  const accent = variant.accent_hex || "#DC2626";
  const isOverpass = variant.variant === "B";
  const isInside = variant.variant === "C";

  return (
    <AbsoluteFill
      style={{
        fontFamily: "'Arial Black', 'Segoe UI', system-ui, sans-serif",
        background: isOverpass
          ? "radial-gradient(circle at 72% 48%, #2F1A0D 0%, #0E1520 55%, #070B11 100%)"
          : isInside
          ? "radial-gradient(circle at 72% 45%, #0B2D26 0%, #0E1520 55%, #070B11 100%)"
          : "radial-gradient(circle at 74% 44%, #3B1114 0%, #0E1826 52%, #070B11 100%)",
        overflow: "hidden",
      }}
    >
      {bgImageRel ? (
        <Img
          src={staticFile(bgImageRel)}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: 0.85,
          }}
        />
      ) : (
        /* Bold high-contrast SVG hero geometry so thumbnail passes 120px mobile readability immediately! */
        <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{ position: "absolute", inset: 0 }}>
          {!isOverpass && !isInside && (
            /* Variant A: Towering Wedge Funnel + Lightning Bolt */
            <g>
              <path
                d="M 1030 0 L 1890 0 L 1600 940 L 1280 940 Z"
                fill="#0A0F18"
                stroke="#DC2626"
                strokeWidth={10}
                opacity={0.95}
              />
              {[180, 320, 480, 650, 810].map((y, i) => (
                <ellipse
                  key={y}
                  cx={1450}
                  cy={y}
                  rx={390 - i * 52}
                  ry={46 - i * 5}
                  fill="none"
                  stroke={i % 2 === 0 ? "#F59E0B" : "#EF4444"}
                  strokeWidth={14}
                  opacity={0.78}
                />
              ))}
              <path
                d="M 1620 40 L 1510 380 L 1605 390 L 1465 760"
                fill="none"
                stroke="#FEF08A"
                strokeWidth={22}
                strokeLinejoin="round"
                strokeLinecap="round"
              />
              <rect x={990} y={880} width={930} height={200} fill="#05070B" />
            </g>
          )}
          {isOverpass && (
            /* Variant B: Concrete Overpass + Red X Wind Tunnel */
            <g>
              <rect x={980} y={320} width={880} height={135} rx={12} fill="#334155" stroke="#F59E0B" strokeWidth={10} />
              <path d="M 940 900 L 1220 580 L 1660 580 L 1920 900 Z" fill="#1E293B" stroke="#64748B" strokeWidth={8} />
              <rect x={1010} y={470} width={820} height={96} fill="rgba(220,38,38,0.85)" rx={14} />
              <path d="M 1220 260 L 1640 760 M 1640 260 L 1220 760" stroke="#DC2626" strokeWidth={46} strokeLinecap="round" />
            </g>
          )}
          {isInside && (
            /* Variant C: Emerald Safe Core Ring vs Red Outer Wall */
            <g>
              <rect x={1050} y={190} width={740} height={700} rx={24} fill="#111827" stroke="#DC2626" strokeWidth={24} />
              <rect x={1180} y={310} width={480} height={460} rx={20} fill="rgba(245,158,11,0.16)" stroke="#F59E0B" strokeWidth={16} />
              <circle cx={1420} cy={540} r={145} fill="rgba(16,185,129,0.28)" stroke="#10B981" strokeWidth={22} />
              <path
                d="M 1355 545 L 1405 595 L 1500 485"
                fill="none"
                stroke="#6EE7B7"
                strokeWidth={28}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </g>
          )}
        </svg>
      )}

      {/* Left readability scrim (only strong over real background photo) */}
      <AbsoluteFill
        style={{
          background: bgImageRel
            ? "linear-gradient(90deg, rgba(7,11,17,0.96) 0%, rgba(7,11,17,0.82) 52%, rgba(7,11,17,0.08) 100%)"
            : "linear-gradient(90deg, rgba(7,11,17,0.92) 0%, rgba(7,11,17,0.45) 42%, rgba(7,11,17,0.0) 62%)",
        }}
      />

      {/* Left-aligned giant mobile-legible text (`<= 4` words) */}
      <div
        style={{
          position: "absolute",
          left: 88,
          top: 0,
          bottom: 0,
          width: 980,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          gap: 18,
        }}
      >
        <div
          style={{
            alignSelf: "flex-start",
            padding: "14px 30px",
            borderRadius: 14,
            background: accent,
            color: "#FFFFFF",
            fontFamily: "monospace",
            fontWeight: 900,
            fontSize: 40,
            letterSpacing: 2,
          }}
        >
          {plan.thumb_badge_prefix
            ? `${plan.thumb_badge_prefix} • `
            : plan.episode_id?.includes("ef5")
            ? "EF5 • "
            : ""}
          {variant.thumb_sub}
        </div>
        <div
          style={{
            fontSize: 162,
            fontWeight: 900,
            color: "#FFFFFF",
            lineHeight: 0.94,
            letterSpacing: -3,
            textShadow: "0 12px 36px rgba(0,0,0,0.95)",
          }}
        >
          {variant.thumb_line1}
        </div>
        <div
          style={{
            fontSize: 186,
            fontWeight: 900,
            color: accent === "#DC2626" ? "#FBBF24" : accent,
            lineHeight: 0.92,
            letterSpacing: -3,
            textShadow: "0 12px 36px rgba(0,0,0,0.95)",
          }}
        >
          {variant.thumb_line2}
        </div>
      </div>

      {/* Subtle corner badge */}
      <div
        style={{
          position: "absolute",
          bottom: 44,
          left: 92,
          fontFamily: "monospace",
          fontSize: 28,
          fontWeight: 900,
          color: "#CBD5E1",
          letterSpacing: 2.5,
        }}
      >
        ZERO HOUR SURVIVAL
      </div>
    </AbsoluteFill>
  );
};
