#!/usr/bin/env node
/**
 * Remotion Survival Documentary Renderer (`scripts/render_survival_episode.mjs`).
 * Stages a lightweight `.remotion_public/` inside the episode dir so Remotion bundles fast.
 *
 * Modes:
 *   --preview-cold-open : Renders 60s Cold Open 16:9 + Decision Fork #1 9:16 Short + 3 A/B/C Thumbnails
 *   --full              : Renders full 16:9 Long Video + 2 9:16 Shorts + 3 A/B/C Thumbnails
 */

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { bundle } from "@remotion/bundler";
import { renderMedia, renderStill, selectComposition } from "@remotion/renderer";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WORKSPACE_ROOT = path.resolve(__dirname, "..");

function parseArgs() {
  const args = process.argv.slice(2);
  const out = {
    series: "zero-hour-survival",
    episode: null,
    previewColdOpen: false,
    full: false,
    onlyThumbs: false,
    onlyLong: false,
    onlyShortCovers: false,
  };
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--series") out.series = args[++i];
    if (args[i] === "--episode") out.episode = args[++i];
    if (args[i] === "--preview-cold-open") out.previewColdOpen = true;
    if (args[i] === "--full") out.full = true;
    if (args[i] === "--only-thumbs") out.onlyThumbs = true;
    if (args[i] === "--only-long") out.onlyLong = true;
    if (args[i] === "--only-short-covers") out.onlyShortCovers = true;
  }
  if (!out.episode) {
    console.error("Usage: node scripts/render_survival_episode.mjs --series zero-hour-survival --episode <ep_id> [--preview-cold-open|--full|--only-thumbs|--only-long|--only-short-covers]");
    process.exit(1);
  }
  if (!out.previewColdOpen && !out.full && !out.onlyThumbs && !out.onlyLong && !out.onlyShortCovers) out.previewColdOpen = true;
  return out;
}

function findFfmpeg() {
  const res = spawnSync("where.exe", ["ffmpeg"], { encoding: "utf8" });
  if (res.status === 0 && res.stdout.trim()) {
    return res.stdout.trim().split(/\r?\n/)[0].trim();
  }
  const pyRes = spawnSync("uv", ["run", "python", "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"], {
    cwd: WORKSPACE_ROOT,
    encoding: "utf8",
  });
  if (pyRes.status === 0 && pyRes.stdout.trim()) return pyRes.stdout.trim();
  return "ffmpeg";
}

function stripContainerMetaCopy(ffmpegBin, srcMp4, dstMp4, commentTag) {
  const r = spawnSync(
    ffmpegBin,
    [
      "-y", "-hide_banner", "-v", "error",
      "-i", srcMp4,
      "-map", "0",
      "-c", "copy",
      "-map_metadata", "-1",
      "-metadata", `comment=${commentTag}`,
      "-movflags", "+faststart",
      dstMp4,
    ],
    { encoding: "utf8" }
  );
  if (r.status !== 0) {
    throw new Error(`FFmpeg metadata strip failed: ${r.stderr}`);
  }
  fs.unlinkSync(srcMp4);
}

function probeVideoDurationSec(ffmpegBin, mp4Path) {
  const r = spawnSync(ffmpegBin, ["-hide_banner", "-i", mp4Path], { encoding: "utf8" });
  const text = `${r.stderr || ""}\n${r.stdout || ""}`;
  const m = text.match(/Duration:\s*(\d{2}):(\d{2}):(\d{2})\.(\d{2,3})/);
  if (!m) return 4.8;
  const hh = parseInt(m[1], 10);
  const mm = parseInt(m[2], 10);
  const ss = parseInt(m[3], 10);
  const frac = parseInt(m[4], 10) / (m[4].length === 3 ? 1000 : 100);
  return Math.max(1.0, hh * 3600 + mm * 60 + ss + frac);
}

function stageMedia(epDir, plan, ffmpegBin) {
  const pubDir = path.join(epDir, ".remotion_public");
  fs.rmSync(pubDir, { recursive: true, force: true });
  fs.mkdirSync(pubDir, { recursive: true });

  const mediaDir = path.join(pubDir, "media");
  fs.mkdirSync(mediaDir, { recursive: true });

  let audioRel = null;
  if (plan.audio_master_rel) {
    const srcAudio = path.join(epDir, plan.audio_master_rel);
    if (fs.existsSync(srcAudio)) {
      const dstName = path.basename(srcAudio);
      fs.copyFileSync(srcAudio, path.join(mediaDir, dstName));
      audioRel = `media/${dstName}`;
    }
  }

  const rendersDir = path.join(epDir, "renders");
  const patchedBeats = (plan.beats || []).map((bt) => {
    const copy = { ...bt, resolved_media_rel: null, resolved_media_kind: null, resolved_media_duration_sec: null };
    const vidCandidates = [
      path.join(rendersDir, `${bt.beat_id}_raw.mp4`),
      path.join(rendersDir, `${bt.beat_id}_wan.mp4`),
    ];
    const imgCandidates = [path.join(rendersDir, `${bt.beat_id}_start.png`)];
    const hitVid = vidCandidates.find((p) => fs.existsSync(p) && fs.statSync(p).size > 100000);
    if (hitVid) {
      const bn = path.basename(hitVid);
      fs.copyFileSync(hitVid, path.join(mediaDir, bn));
      copy.resolved_media_rel = `media/${bn}`;
      copy.resolved_media_kind = "video";
      copy.resolved_media_duration_sec = probeVideoDurationSec(ffmpegBin, hitVid);
      return copy;
    }
    const hitImg = imgCandidates.find((p) => fs.existsSync(p));
    if (hitImg) {
      const bn = path.basename(hitImg);
      fs.copyFileSync(hitImg, path.join(mediaDir, bn));
      copy.resolved_media_rel = `media/${bn}`;
      copy.resolved_media_kind = "image";
    }
    return copy;
  });

  // Also check if dedicated thumb hero images exist
  const thumbBgs = {};
  for (const tv of plan.titles_ab_test || []) {
    const cand = path.join(rendersDir, `thumb_bg_${tv.variant}.png`);
    if (fs.existsSync(cand)) {
      const bn = path.basename(cand);
      fs.copyFileSync(cand, path.join(mediaDir, bn));
      thumbBgs[tv.variant] = `media/${bn}`;
    }
  }

  // Stage best background plate for each 9:16 Short cover (`short*_cover_9x16.png`)
  const shortCoverBgs = {};
  const fallbackThumbs = ["thumb_bg_B.png", "thumb_bg_C.png", "thumb_bg_A.png"];
  for (let si = 0; si < (plan.shorts_slices || []).length; si++) {
    const sl = plan.shorts_slices[si];
    const firstBeat = (plan.beats || []).find((b) => b.short_clip_tag === sl.tag);
    const cands = [];
    if (firstBeat) {
      cands.push(path.join(rendersDir, `${firstBeat.beat_id}_start.png`));
    }
    if (fallbackThumbs[si]) cands.push(path.join(rendersDir, fallbackThumbs[si]));
    cands.push(path.join(rendersDir, "thumb_bg_A.png"));
    const hit = cands.find((p) => fs.existsSync(p));
    if (hit) {
      const bn = path.basename(hit);
      const dst = path.join(mediaDir, bn);
      if (!fs.existsSync(dst)) fs.copyFileSync(hit, dst);
      shortCoverBgs[sl.short_id] = `media/${bn}`;
    }
  }

  return { pubDir, audioRel, thumbBgs, shortCoverBgs, stagedPlan: { ...plan, beats: patchedBeats } };
}

async function main() {
  const args = parseArgs();
  const epDir = path.join(WORKSPACE_ROOT, "series", args.series, "episodes", args.episode);
  const distDir = path.join(epDir, "dist");
  fs.mkdirSync(distDir, { recursive: true });

  const plan = JSON.parse(fs.readFileSync(path.join(epDir, "episode_plan.json"), "utf8"));
  const ffmpegBin = findFfmpeg();
  const { pubDir, audioRel, thumbBgs, shortCoverBgs, stagedPlan } = stageMedia(epDir, plan, ffmpegBin);

  console.log(`📦 Bundling Remotion for ${args.series}/${args.episode}...`);
  const serveUrl = await bundle({
    entryPoint: path.join(WORKSPACE_ROOT, "remotion", "index.ts"),
    publicDir: pubDir,
    webpackOverride: (cfg) => cfg,
  });

  // 1. Always render all 3 A/B/C 16:9 Thumbnails (skip when --only-long or --only-short-covers)
  if (!args.onlyLong && !args.onlyShortCovers) {
    for (let i = 0; i < (stagedPlan.titles_ab_test || []).length; i++) {
      const v = stagedPlan.titles_ab_test[i];
      const outPng = path.join(distDir, `thumb_${v.variant}_16x9.png`);
      const inputProps = {
        plan: stagedPlan,
        variantIndex: i,
        bgImageRel: thumbBgs[v.variant] || null,
      };
      const comp = await selectComposition({
        serveUrl,
        id: "SurvivalThumbnailCard",
        inputProps,
      });
      await renderStill({
        composition: comp,
        serveUrl,
        output: outPng,
        inputProps,
        frame: 0,
      });
      console.log(`✔ Thumbnail ${v.variant} -> ${outPng}`);
    }
  }

  // 1b. Render 9:16 Viral Short Covers (`short1_cover_9x16.png`, `short2_cover_9x16.png`, skip only on --only-long)
  if (!args.onlyLong) {
    for (let si = 0; si < (stagedPlan.shorts_slices || []).length; si++) {
      const sl = stagedPlan.shorts_slices[si];
      const outPng = path.join(distDir, `short${si + 1}_cover_9x16.png`);
      const inputProps = {
        plan: stagedPlan,
        sliceIndex: si,
        bgImageRel: shortCoverBgs[sl.short_id] || null,
      };
      const comp = await selectComposition({
        serveUrl,
        id: "SurvivalShortCoverCard",
        inputProps,
      });
      await renderStill({
        composition: comp,
        serveUrl,
        output: outPng,
        inputProps,
        frame: 0,
      });
      console.log(`✔ Short Cover #${si + 1} -> ${outPng}`);
    }
  }

  if (args.onlyThumbs || args.onlyShortCovers) {
    fs.rmSync(pubDir, { recursive: true, force: true });
    console.log(args.onlyShortCovers ? "🏁 Survival Short Covers complete!" : "🏁 Survival Thumbnails + Short Covers complete!");
    return;
  }

  // 2. Render 16:9 Master (60s Cold Open preview OR full documentary)
  const isFullLong = args.full || args.onlyLong;
  const totalSec = stagedPlan.total_duration_sec || 60;
  const masterEndSec = isFullLong ? totalSec : Math.min(60, totalSec);
  const masterRaw = path.join(distDir, isFullLong ? ".tmp_long_16x9.mp4" : ".tmp_cold_open_16x9.mp4");
  const masterOut = path.join(
    distDir,
    isFullLong ? `${args.episode}_long_16x9.mp4` : `${args.episode}_cold_open_preview_16x9.mp4`
  );
  const docProps = {
    plan: stagedPlan,
    audioMasterRel: audioRel,
    burnSubtitles: false,
    startSec: 0,
    endSec: masterEndSec,
  };
  const docComp = await selectComposition({
    serveUrl,
    id: "SurvivalDocMaster16x9",
    inputProps: docProps,
  });
  console.log(`🎬 Rendering ${isFullLong ? "FULL 16:9" : "60s COLD OPEN 16:9"} (${masterEndSec.toFixed(1)}s)...`);
  await renderMedia({
    composition: docComp,
    serveUrl,
    codec: "h264",
    outputLocation: masterRaw,
    inputProps: docProps,
    concurrency: "75%",
    pixelFormat: "yuv420p",
    crf: 19,
  });
  stripContainerMetaCopy(ffmpegBin, masterRaw, masterOut, `series:${args.series};episode:${args.episode};format:16x9`);
  console.log(`✔ Master 16:9 -> ${masterOut}`);

  if (args.onlyLong) {
    fs.rmSync(pubDir, { recursive: true, force: true });
    console.log("🏁 Survival Long 16:9 render complete!");
    return;
  }

  // 3. Render 9:16 Shorts (Short #1 in preview mode; both Shorts in full mode)
  const slices = stagedPlan.shorts_slices || [];
  const targetSlices = args.full ? slices : slices.slice(0, 1);
  for (let si = 0; si < targetSlices.length; si++) {
    const sl = targetSlices[si];
    const sRaw = path.join(distDir, `.tmp_short${si + 1}_9x16.mp4`);
    const sOut = path.join(
      distDir,
      args.full ? `${args.episode}_short${si + 1}_9x16.mp4` : `${args.episode}_short${si + 1}_preview_9x16.mp4`
    );
    const shortProps = {
      plan: stagedPlan,
      audioMasterRel: audioRel,
      shortTag: sl.tag,
      ctaText: sl.cta_text,
    };
    const shortComp = await selectComposition({
      serveUrl,
      id: "SurvivalShort9x16",
      inputProps: shortProps,
    });
    console.log(`📱 Rendering Short #${si + 1} (${sl.tag})...`);
    await renderMedia({
      composition: shortComp,
      serveUrl,
      codec: "h264",
      outputLocation: sRaw,
      inputProps: shortProps,
      concurrency: "75%",
      pixelFormat: "yuv420p",
      crf: 19,
    });
    stripContainerMetaCopy(ffmpegBin, sRaw, sOut, `series:${args.series};episode:${args.episode};short:${sl.short_id}`);
    console.log(`✔ Short #${si + 1} -> ${sOut}`);
  }

  fs.rmSync(pubDir, { recursive: true, force: true });
  console.log("🏁 Survival Remotion render complete!");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
