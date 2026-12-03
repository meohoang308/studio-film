import React from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  Sequence,
  staticFile,
  useVideoConfig,
} from "remotion";
import type { CompiledStoryboard } from "../../schemas/ts_models";
import { dbToLinear } from "../utils/audioEnvelope";

export interface ShortsTeaserProps {
  storyboard: CompiledStoryboard;
}

/**
 * 9:16 Vertical YouTube Shorts Funnel (`1080x1920`).
 * Automatically tracks the speaking character's 3D-projected `screen_center_x`
 * so the 16:9 claymation scene reframes onto the active speaker!
 */
export const ShortsTeaser9x16: React.FC<ShortsTeaserProps> = ({ storyboard }) => {
  const { fps } = useVideoConfig();
  const hookIds = new Set(storyboard.shorts_hook_shot_ids || []);
  const selectedShots =
    hookIds.size > 0
      ? storyboard.shots.filter((s) => hookIds.has(s.shot_id))
      : storyboard.shots.slice(0, Math.min(3, storyboard.shots.length));

  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#0e1017" }}>
      {selectedShots.map((shot) => {
        const durFrames = Math.round(shot.duration_sec * fps);
        const fromFrame = cursor;
        cursor += durFrames;

        const speaker =
          shot.characters_left_to_right.find((c) => c.mouth_state === "speaking") ||
          shot.characters_left_to_right[0];
        const centerX = speaker?.projected_head_bbox_start?.screen_center_x ?? 0.5;
        const objectPosX = `${Math.round(Math.min(85, Math.max(15, centerX * 100)))}%`;

        const videoRel =
          shot.artifacts.color_matched_mp4 || shot.artifacts.raw_video_mp4;
        const tts = shot.audio_direction.dialogue_tts;

        return (
          <Sequence
            key={`short-${shot.shot_id}`}
            from={fromFrame}
            durationInFrames={durFrames}
          >
            <AbsoluteFill>
              {videoRel && (
                <OffthreadVideo
                  src={staticFile(videoRel)}
                  muted={
                    Boolean(tts) ||
                    shot.audio_direction.veo_original_audio === "mute"
                  }
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                    objectPosition: `${objectPosX} center`,
                  }}
                />
              )}
              {tts && (
                <Sequence from={Math.round(tts.start_sec * fps)}>
                  <Audio src={staticFile(tts.file)} volume={1.0} />
                </Sequence>
              )}
              {shot.audio_direction.music_bed && (
                <Audio
                  src={staticFile(`audio_bank/${shot.audio_direction.music_bed.file}`)}
                  volume={dbToLinear(-24)}
                />
              )}

              {/* Top Series Branding Badge */}
              <div
                style={{
                  position: "absolute",
                  top: 88,
                  left: 48,
                  right: 48,
                  display: "flex",
                  justifyContent: "center",
                }}
              >
                <div
                  style={{
                    backgroundColor: "#FF007F",
                    color: "#FFFFFF",
                    fontWeight: 900,
                    fontSize: 34,
                    fontFamily: "sans-serif",
                    padding: "10px 26px",
                    borderRadius: 999,
                    boxShadow: "0 8px 24px rgba(0,0,0,0.45)",
                  }}
                >
                  {storyboard.title_vi.toUpperCase()}
                </div>
              </div>

              {/* Kinetic Vietnamese Caption */}
              {speaker?.dialogue_vi && (
                <div
                  style={{
                    position: "absolute",
                    bottom: 240,
                    left: 54,
                    right: 54,
                    textAlign: "center",
                  }}
                >
                  <div
                    style={{
                      display: "inline-block",
                      backgroundColor: "rgba(12, 14, 20, 0.86)",
                      color: "#FFD600",
                      fontSize: 52,
                      fontWeight: 900,
                      fontFamily: "sans-serif",
                      lineHeight: 1.22,
                      padding: "18px 30px",
                      borderRadius: 20,
                      border: "3px solid #FFFFFF",
                    }}
                  >
                    “{speaker.dialogue_vi}”
                  </div>
                </div>
              )}

              {/* Bottom Funnel Hook */}
              <div
                style={{
                  position: "absolute",
                  bottom: 96,
                  left: 0,
                  right: 0,
                  textAlign: "center",
                  color: "#FFFFFF",
                  fontSize: 30,
                  fontWeight: 800,
                  fontFamily: "sans-serif",
                  textShadow: "0 3px 10px rgba(0,0,0,0.9)",
                }}
              >
                ▶ Xem cái kết lật kèo ở video dài bên dưới!
              </div>
            </AbsoluteFill>
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
