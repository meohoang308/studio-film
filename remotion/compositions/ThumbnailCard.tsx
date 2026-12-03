import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import type { CompiledStoryboard } from "../../schemas/ts_models";

export interface ThumbnailCardProps {
  storyboard: CompiledStoryboard;
  variantIndex: number;
}

/**
 * Generates 1920x1080 YouTube 'Test & Compare' A/B/C Thumbnails directly from
 * canonical 3D / Claymation frames with safe-zone high-CTR Vietnamese typography.
 */
export const ThumbnailCard: React.FC<ThumbnailCardProps> = ({
  storyboard,
  variantIndex,
}) => {
  const variants = storyboard.thumbnail_variants || [];
  const tv = variants[variantIndex] || {
    variant_id: "A_closeup_shock",
    headline_vi: storyboard.title_vi,
  };

  const shotIdx = Math.min(
    storyboard.shots.length - 1,
    variantIndex === 0 ? storyboard.shots.length - 1 : variantIndex === 1 ? 1 : 0
  );
  const refShot = storyboard.shots[shotIdx];
  const bgFile =
    refShot?.artifacts.keyframe_end_png ||
    refShot?.artifacts.keyframe_start_png ||
    `guides_3d/thumb_${tv.variant_id}_guide.png`;

  const accentColors = ["#FFD600", "#FF007F", "#00E5FF"];
  const accent = accentColors[variantIndex % accentColors.length];

  return (
    <AbsoluteFill style={{ backgroundColor: "#14161f" }}>
      <Img
        src={staticFile(bgFile)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(90deg, rgba(10,12,18,0.86) 0%, rgba(10,12,18,0.28) 55%, rgba(10,12,18,0.1) 100%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          top: 84,
          left: 84,
          maxWidth: 920,
          display: "flex",
          flexDirection: "column",
          gap: 24,
        }}
      >
        <div
          style={{
            alignSelf: "flex-start",
            backgroundColor: accent,
            color: "#111218",
            fontWeight: 900,
            fontSize: 38,
            fontFamily: "sans-serif",
            padding: "10px 26px",
            borderRadius: 12,
          }}
        >
          TẬP {storyboard.episode_number} • ĐẠI CHIẾN CHUNG CƯ
        </div>
        <div
          style={{
            color: "#FFFFFF",
            fontSize: 108,
            fontWeight: 900,
            fontFamily: "sans-serif",
            lineHeight: 1.05,
            textShadow: "0 10px 28px rgba(0,0,0,0.92)",
          }}
        >
          {tv.headline_vi}
        </div>
      </div>
    </AbsoluteFill>
  );
};
