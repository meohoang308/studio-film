import { interpolate } from "remotion";

export function dbToLinear(db: number): number {
  if (db <= -80) return 0;
  return Math.pow(10, db / 20);
}

/**
 * Frame-accurate music bed volume calculator enforcing:
 * 1. Smooth 150ms speech ducking (-18 dB -> -26 dB) whenever Vietnamese TTS is active
 * 2. Razor-sharp Comedy Hard-Stop (0.0 amplitude in 2 frames) at `hardStopAtSec`
 */
export function computeMusicBedVolume(params: {
  frame: number;
  fps: number;
  baseGainDb: number;
  speechDuckDb: number;
  ttsStartSec?: number | null;
  ttsDurationSec?: number | null;
  hardStopAtSec?: number | null;
  resumeAtSec?: number | null;
}): number {
  const {
    frame,
    fps,
    baseGainDb,
    speechDuckDb,
    ttsStartSec,
    ttsDurationSec,
    hardStopAtSec,
    resumeAtSec,
  } = params;

  const curSec = frame / fps;

  if (typeof hardStopAtSec === "number") {
    const resume = typeof resumeAtSec === "number" ? resumeAtSec : 9999;
    if (curSec >= hardStopAtSec && curSec < resume) {
      // 2-frame crisp stop without digital click
      const fadeFrames = 2;
      const stopFrame = Math.round(hardStopAtSec * fps);
      if (frame >= stopFrame + fadeFrames) return 0;
      return interpolate(
        frame,
        [stopFrame, stopFrame + fadeFrames],
        [dbToLinear(speechDuckDb), 0],
        { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
      );
    }
  }

  const baseAmp = dbToLinear(baseGainDb);
  const duckAmp = dbToLinear(speechDuckDb);

  if (typeof ttsStartSec === "number" && typeof ttsDurationSec === "number") {
    const fadeSec = 0.15;
    const duckStart = Math.max(0, ttsStartSec - fadeSec);
    const speechEnd = ttsStartSec + ttsDurationSec;
    const duckEnd = speechEnd + fadeSec;

    if (curSec >= duckStart && curSec <= duckEnd) {
      if (curSec < ttsStartSec) {
        return interpolate(curSec, [duckStart, ttsStartSec], [baseAmp, duckAmp], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
      }
      if (curSec > speechEnd) {
        return interpolate(curSec, [speechEnd, duckEnd], [duckAmp, baseAmp], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
      }
      return duckAmp;
    }
  }

  return baseAmp;
}
