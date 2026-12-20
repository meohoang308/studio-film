#!/usr/bin/env node
/**
 * Stage 6A: Multi-Core Parallel Remotion Code-Driven NLE Renderer (`render_episode_nle.mjs`).
 * - Stages a fast clean `.remotion_public/` folder inside the episode directory so Remotion
 *   bundles in ~2s without scanning `.venv` or other series folders.
 * - Renders IN PARALLEL (when `parallel_youtube_deliverables` is enabled in `studio.config.json`):
 *   1. `dist/nle_unmastered_16x9.mp4` (J-Cut/L-Cut, Auto-Ducking, Comedy Hard-Stop, 35mm Film Grain)
 *   2. `dist/shorts_teaser_9x16_raw.mp4` (Smart 3D Speaker Tracking vertical Shorts)
 *   3. `dist/thumb_A_closeup_shock.png`, `thumb_B_versus_split.png`, `thumb_C_cctv_evidence.png`
 */

import fs from "node:fs";
import os from "node:os";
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
    series: null,
    episode: null,
    mode: "animatic-master",
    resume: false,
    fromDraft: false,
    only9x16: false,
    allowUnverifiedVideo: false,
    skipClean: false,
    dryIntroCheck: false,
    multiplatform: false,
    onlyMultiplatform: false,
  };
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--series") out.series = args[++i];
    if (args[i] === "--episode") out.episode = args[++i];
    if (args[i] === "--mode") out.mode = args[++i];
    if (args[i] === "--resume") out.resume = true;
    if (args[i] === "--from-draft") out.fromDraft = true;
    if (args[i] === "--only-9x16") out.only9x16 = true;
    if (args[i] === "--allow-unverified-video") out.allowUnverifiedVideo = true;
    if (args[i] === "--skip-clean") out.skipClean = true;
    if (args[i] === "--dry-intro-check") out.dryIntroCheck = true;
    if (args[i] === "--multiplatform") out.multiplatform = true;
    if (args[i] === "--only-multiplatform") out.onlyMultiplatform = true;
  }
  if (!out.episode) {
    console.error("Usage: node scripts/render_episode_nle.mjs [--series <slug>] --episode <ep_id>");
    process.exit(1);
  }
  return out;
}

function parseEpisodeOrder(epDirName) {
  if (!epDirName || epDirName.startsWith("_archive") || /full_theatrical_feature/i.test(epDirName)) {
    return null;
  }
  const m = epDirName.match(/^ep(\d+)([ab])?(?:_|$)/i);
  if (!m) return null;
  return {
    name: epDirName,
    num: parseInt(m[1], 10),
    part: (m[2] || "").toLowerCase(),
    isSplit: Boolean(m[2]),
  };
}

function compareEpOrder(a, b) {
  if (a.num !== b.num) return a.num - b.num;
  return a.part.localeCompare(b.part);
}

/**
 * Deterministically computes which characters have ALREADY had their Series-First Bio Card
 * in earlier canonical episodes so CharacterIntroCard9x16 appears strictly ONCE per character in the whole series!
 */
function resolveSeriesCharacterIntros(seriesDir, currentEpId, currentStoryboard, writeLedger = true) {
  const epsRoot = path.join(seriesDir, "episodes");
  const curParsed = parseEpisodeOrder(currentEpId);
  const allParsed = [];
  if (fs.existsSync(epsRoot)) {
    for (const ent of fs.readdirSync(epsRoot, { withFileTypes: true })) {
      if (!ent.isDirectory()) continue;
      if (!fs.existsSync(path.join(epsRoot, ent.name, "compiled_storyboard.json"))) continue;
      const p = parseEpisodeOrder(ent.name);
      if (p) allParsed.push(p);
    }
  }
  const hasSplitCanon = allParsed.some((x) => x.isSplit);
  const canonicalEps = (hasSplitCanon && (!curParsed || curParsed.isSplit)
    ? allParsed.filter((x) => x.isSplit)
    : allParsed.filter((x) => !x.isSplit)
  ).sort(compareEpOrder);

  const priorIntroducedSet = new Set();
  const ledgerEntries = {};

  const recordShotDebuts = (epId, shots, targetSet) => {
    const debutedHere = [];
    for (const sh of shots || []) {
      const chars = sh.characters_left_to_right || [];
      const sp = chars.find((c) => c.mouth_state === "speaking") || chars[0];
      if (sp && sp.id && !targetSet.has(sp.id)) {
        targetSet.add(sp.id);
        debutedHere.push(sp.id);
        if (!ledgerEntries[sp.id]) {
          ledgerEntries[sp.id] = { debut_episode_id: epId, debut_shot_id: sh.shot_id };
        }
      }
    }
    return debutedHere;
  };

  for (const ep of canonicalEps) {
    if (curParsed && compareEpOrder(ep, curParsed) >= 0) break;
    try {
      const sbData = JSON.parse(
        fs.readFileSync(path.join(epsRoot, ep.name, "compiled_storyboard.json"), "utf8")
      );
      recordShotDebuts(ep.name, sbData.shots, priorIntroducedSet);
    } catch {}
  }

  const alreadyIntroducedCharIds = Array.from(priorIntroducedSet);
  const runningSet = new Set(priorIntroducedSet);
  const newDebutsInCurrent = recordShotDebuts(currentEpId, currentStoryboard.shots, runningSet);

  if (writeLedger) {
    const ledgerPath = path.join(seriesDir, ".harness", "character_intro_ledger.json");
    fs.mkdirSync(path.dirname(ledgerPath), { recursive: true });
    let existing = {};
    if (fs.existsSync(ledgerPath)) {
      try {
        existing = JSON.parse(fs.readFileSync(ledgerPath, "utf8")).character_debuts || {};
      } catch {}
    }
    const merged = { ...existing, ...ledgerEntries };
    fs.writeFileSync(
      ledgerPath,
      JSON.stringify(
        {
          updated_at: new Date().toISOString(),
          canonical_episode_order: canonicalEps.map((e) => e.name),
          character_debuts: merged,
        },
        null,
        2
      ),
      "utf8"
    );
  }

  return { alreadyIntroducedCharIds, newDebutsInCurrent };
}

const SYNC_SKIP_DIRS = new Set(["golden_rvc_dataset", "rvc_models", "_prev_backup"]);

function syncDirFast(srcDir, dstDir) {
  if (!fs.existsSync(srcDir)) return;
  fs.mkdirSync(dstDir, { recursive: true });
  for (const entry of fs.readdirSync(srcDir, { withFileTypes: true })) {
    if (entry.isDirectory() && (SYNC_SKIP_DIRS.has(entry.name) || entry.name.startsWith("_"))) continue;
    const s = path.join(srcDir, entry.name);
    const d = path.join(dstDir, entry.name);
    if (entry.isDirectory()) {
      syncDirFast(s, d);
    } else {
      fs.copyFileSync(s, d);
    }
  }
}

function resolveConcurrency(spec) {
  const cpus = os.cpus().length || 4;
  if (typeof spec === "number") return Math.max(1, spec);
  if (typeof spec === "string" && spec.endsWith("%")) {
    const pct = parseFloat(spec) / 100.0;
    return Math.max(2, Math.floor(cpus * pct));
  }
  return Math.max(2, Math.floor(cpus * 0.75));
}

async function main() {
  const t0 = Date.now();
  const cli = parseArgs();
  const studioCfg = JSON.parse(
    fs.readFileSync(path.join(WORKSPACE_ROOT, "config", "studio.config.json"), "utf8")
  );
  const seriesSlug = cli.series || studioCfg.active_series;
  const seriesDir = path.join(WORKSPACE_ROOT, "series", seriesSlug);
  const epDir = path.join(seriesDir, "episodes", cli.episode);
  const distDir = path.join(epDir, "dist");
  fs.mkdirSync(distDir, { recursive: true });

  const storyboard = JSON.parse(
    fs.readFileSync(path.join(epDir, "compiled_storyboard.json"), "utf8")
  );
  const { alreadyIntroducedCharIds, newDebutsInCurrent } = resolveSeriesCharacterIntros(
    seriesDir,
    cli.episode,
    storyboard,
    !cli.fromDraft && !cli.dryIntroCheck
  );
  console.log(
    `🎭 [Series Intro Lock] ${cli.episode} | Prior introduced (${alreadyIntroducedCharIds.length}): [${alreadyIntroducedCharIds.join(", ") || "none"}] | New debuts here (${newDebutsInCurrent.length}): [${newDebutsInCurrent.join(", ") || "none (0 bio cards)"}]`
  );
  if (cli.dryIntroCheck) {
    process.exit(0);
  }
  if (!cli.fromDraft && !cli.allowUnverifiedVideo) {
    const vFlagPath = path.join(epDir, ".harness", "VIDEO_QC_PASS.flag");
    let flagOk = false;
    if (fs.existsSync(vFlagPath)) {
      try {
        const fd = JSON.parse(fs.readFileSync(vFlagPath, "utf8"));
        flagOk = Number(fd.shot_count) === (storyboard.shots || []).length;
      } catch {}
    }
    if (!flagOk) {
      console.error("✘ Hard Gate 3 Blocked: missing valid .harness/VIDEO_QC_PASS.flag. Run 04d --mode video-final first, or pass --allow-unverified-video.");
      process.exit(1);
    }
  }

  // Stage minimal isolated publicDir for ultra-fast Remotion bundling
  const pubDir = path.join(epDir, ".remotion_public");
  fs.rmSync(pubDir, { recursive: true, force: true });
  syncDirFast(path.join(epDir, "renders"), path.join(pubDir, "renders"));
  if (cli.fromDraft) {
    syncDirFast(path.join(epDir, "renders_draft"), path.join(pubDir, "renders"));
  }
  syncDirFast(path.join(epDir, "guides_3d"), path.join(pubDir, "guides_3d"));
  syncDirFast(path.join(epDir, "audio_tts"), path.join(pubDir, "audio_tts"));
  syncDirFast(path.join(seriesDir, "assets", "audio_bank"), path.join(pubDir, "audio_bank"));

  const entryPoint = path.join(WORKSPACE_ROOT, "remotion", "index.ts");
  const bundleLocation = await bundle({
    entryPoint,
    publicDir: pubDir,
  });

  const totalThreads = resolveConcurrency(studioCfg.concurrency?.remotion_concurrency || "75%");
  // Run ONE multi-threaded renderMedia pool at a time (up to 8 threads) instead of 4 concurrent browser pools (21 Chrome tabs!) to prevent RAM/OffthreadVideo deadlock!
  const perVideoThreads = Math.min(8, Math.max(4, totalThreads));

  const makeProgressLogger = (label) => {
    let nextMilestone = 25;
    return ({ progress }) => {
      const pct = Math.floor(progress * 100);
      if (pct >= nextMilestone) {
        console.log(`  [${label}] ${pct}%`);
        while (nextMilestone <= pct) nextMilestone += 25;
      }
    };
  };

  const sbPath = path.join(epDir, "compiled_storyboard.json");
  const sbMtime = fs.statSync(sbPath).mtimeMs;
  const isUpToDate = (filePath, minBytes) =>
    fs.existsSync(filePath) &&
    fs.statSync(filePath).size > minBytes &&
    fs.statSync(filePath).mtimeMs >= sbMtime;

  const masterProps = {
    storyboard,
    filmGrainOpacity: studioCfg.video_standards?.film_grain_opacity ?? 0.03,
    burnSubtitles: false,
    fullBleedVertical: false,
    alreadyIntroducedCharIds,
    cleanFeed: false,
  };

  async function renderVerticalEpisode() {
    const outName = cli.fromDraft ? "nle_prodraft_unmastered_9x16.mp4" : "nle_unmastered_9x16.mp4";
    const outPath = path.join(distDir, outName);
    const mastered9x16Path = path.join(distDir, "episode_master_9x16.mp4");
    if (cli.resume && fs.existsSync(outPath) && fs.statSync(outPath).size > 5_000_000) {
      console.log(`  ⏭ Skipping EpisodeMaster9x16 (--resume: ${path.basename(outPath)} already exists).`);
      return outPath;
    }
    if (cli.resume && !cli.fromDraft && isUpToDate(mastered9x16Path, 5_000_000)) {
      console.log(`  ⏭ Skipping EpisodeMaster9x16 (--resume: approved episode_master_9x16.mp4 is already up to date).`);
      return mastered9x16Path;
    }
    console.log(`▶ Rendering EpisodeMaster9x16 (${perVideoThreads} threads)...`);
    const vProps = { ...masterProps, fullBleedVertical: true };
    const comp = await selectComposition({
      serveUrl: bundleLocation,
      id: "EpisodeMaster9x16",
      inputProps: vProps,
    });
    await renderMedia({
      composition: comp,
      serveUrl: bundleLocation,
      codec: "h264",
      colorSpace: "bt709",
      pixelFormat: "yuv420p",
      jpegQuality: 98,
      crf: 18,
      outputLocation: outPath,
      inputProps: vProps,
      concurrency: perVideoThreads,
      onProgress: makeProgressLogger("EpisodeMaster9x16"),
    });
    return outPath;
  }

  async function renderMainEpisode() {
    const outPath = path.join(distDir, "nle_unmastered_16x9.mp4");
    const mastered16x9Path = path.join(distDir, "episode_master_16x9.mp4");
    if (cli.resume && fs.existsSync(outPath) && fs.statSync(outPath).size > 5_000_000) {
      console.log(`  ⏭ Skipping EpisodeMaster16x9 (--resume: ${path.basename(outPath)} already exists).`);
      return outPath;
    }
    if (cli.resume && !cli.fromDraft && isUpToDate(mastered16x9Path, 5_000_000)) {
      console.log(`  ⏭ Skipping EpisodeMaster16x9 (--resume: episode_master_16x9.mp4 is already up to date).`);
      return mastered16x9Path;
    }
    const safeThreads = Math.min(6, perVideoThreads);
    console.log(`▶ Rendering EpisodeMaster16x9 (${safeThreads} threads)...`);
    const comp = await selectComposition({
      serveUrl: bundleLocation,
      id: "EpisodeMaster16x9",
      inputProps: masterProps,
    });
    await renderMedia({
      composition: comp,
      serveUrl: bundleLocation,
      codec: "h264",
      colorSpace: "bt709",
      pixelFormat: "yuv420p",
      jpegQuality: 98,
      crf: 18,
      outputLocation: outPath,
      inputProps: masterProps,
      concurrency: safeThreads,
      onProgress: makeProgressLogger("EpisodeMaster16x9"),
    });
    return outPath;
  }

  async function renderShortsTeaser() {
    const outPath = path.join(distDir, "shorts_teaser_9x16_raw.mp4");
    const masteredShortsPath = path.join(distDir, "shorts_teaser_9x16.mp4");
    if (cli.resume && fs.existsSync(outPath) && fs.statSync(outPath).size > 1_000_000) {
      console.log(`  ⏭ Skipping ShortsTeaser9x16 (--resume: ${path.basename(outPath)} already exists).`);
      return outPath;
    }
    if (cli.resume && !cli.fromDraft && isUpToDate(masteredShortsPath, 1_000_000)) {
      console.log(`  ⏭ Skipping ShortsTeaser9x16 (--resume: shorts_teaser_9x16.mp4 is already up to date).`);
      return masteredShortsPath;
    }
    console.log(`▶ Rendering ShortsTeaser9x16 (${perVideoThreads} threads)...`);
    const comp = await selectComposition({
      serveUrl: bundleLocation,
      id: "ShortsTeaser9x16",
      inputProps: { storyboard },
    });
    await renderMedia({
      composition: comp,
      serveUrl: bundleLocation,
      codec: "h264",
      colorSpace: "bt709",
      pixelFormat: "yuv420p",
      jpegQuality: 98,
      crf: 18,
      outputLocation: outPath,
      inputProps: { storyboard },
      concurrency: perVideoThreads,
      onProgress: makeProgressLogger("ShortsTeaser9x16"),
    });
    return outPath;
  }

  async function renderThumbnails() {
    const variants = storyboard.thumbnail_variants || [];
    const count = Math.max(3, variants.length);
    const paths = [];
    await Promise.all(
      Array.from({ length: count }, async (_, i) => {
        const vId = variants[i]?.variant_id || `variant_${i + 1}`;
        const outPng = path.join(distDir, `thumb_${vId}.png`);
        if (cli.resume && !cli.fromDraft && isUpToDate(outPng, 100_000)) {
          console.log(`  ⏭ Skipping thumb_${vId}.png (--resume: already up to date).`);
          paths.push(outPng);
          return;
        }
        const inputProps = { storyboard, variantIndex: i };
        const comp = await selectComposition({
          serveUrl: bundleLocation,
          id: "ThumbnailCard",
          inputProps,
        });
        await renderStill({
          composition: comp,
          serveUrl: bundleLocation,
          output: outPng,
          inputProps,
        });
        paths.push(outPng);
      })
    );
    return paths;
  }

  async function renderCleanVerticalEpisode() {
    const outPath = path.join(distDir, "nle_clean_unmastered_9x16.mp4");
    const masteredClean9Path = path.join(distDir, "episode_clean_9x16.mp4");
    if (cli.resume && fs.existsSync(outPath) && fs.statSync(outPath).size > 5_000_000) {
      console.log(`  ⏭ Skipping Clean EpisodeMaster9x16 (--resume: ${path.basename(outPath)} already exists).`);
      return outPath;
    }
    if (cli.resume && !cli.fromDraft && isUpToDate(masteredClean9Path, 5_000_000)) {
      console.log(`  ⏭ Skipping Clean EpisodeMaster9x16 (--resume: episode_clean_9x16.mp4 is already up to date).`);
      return masteredClean9Path;
    }
    console.log(`▶ Rendering Clean Concat EpisodeMaster9x16 (${perVideoThreads} threads, cleanFeed=true)...`);
    const vProps = { ...masterProps, fullBleedVertical: true, cleanFeed: true };
    const comp = await selectComposition({
      serveUrl: bundleLocation,
      id: "EpisodeMaster9x16",
      inputProps: vProps,
    });
    await renderMedia({
      composition: comp,
      serveUrl: bundleLocation,
      codec: "h264",
      colorSpace: "bt709",
      pixelFormat: "yuv420p",
      jpegQuality: 98,
      crf: 18,
      outputLocation: outPath,
      inputProps: vProps,
      concurrency: perVideoThreads,
      onProgress: makeProgressLogger("CleanMaster9x16"),
    });
    return outPath;
  }

  async function renderCleanMainEpisode() {
    const outPath = path.join(distDir, "nle_clean_unmastered_16x9.mp4");
    const masteredClean16Path = path.join(distDir, "episode_clean_16x9.mp4");
    if (cli.resume && fs.existsSync(outPath) && fs.statSync(outPath).size > 5_000_000) {
      console.log(`  ⏭ Skipping Clean EpisodeMaster16x9 (--resume: ${path.basename(outPath)} already exists).`);
      return outPath;
    }
    if (cli.resume && !cli.fromDraft && isUpToDate(masteredClean16Path, 5_000_000)) {
      console.log(`  ⏭ Skipping Clean EpisodeMaster16x9 (--resume: episode_clean_16x9.mp4 is already up to date).`);
      return masteredClean16Path;
    }
    const safeThreads = Math.min(6, perVideoThreads);
    console.log(`▶ Rendering Clean Concat EpisodeMaster16x9 (${safeThreads} threads, cleanFeed=true)...`);
    const cProps = { ...masterProps, fullBleedVertical: false, burnSubtitles: false, cleanFeed: true };
    const comp = await selectComposition({
      serveUrl: bundleLocation,
      id: "EpisodeMaster16x9",
      inputProps: cProps,
    });
    await renderMedia({
      composition: comp,
      serveUrl: bundleLocation,
      codec: "h264",
      colorSpace: "bt709",
      pixelFormat: "yuv420p",
      jpegQuality: 98,
      crf: 18,
      outputLocation: outPath,
      inputProps: cProps,
      concurrency: safeThreads,
      onProgress: makeProgressLogger("CleanMaster16x9"),
    });
    return outPath;
  }

  async function renderMultiPlatformVariants() {
    const cutPlanPath = path.join(distDir, "multiplatform_cut_plan.json");
    if (!fs.existsSync(cutPlanPath)) {
      const pyRes = spawnSync(
        "uv",
        ["run", "python", "scripts/export_multiplatform_viral_pack.py", "--series", seriesSlug, "--episode", cli.episode],
        { cwd: WORKSPACE_ROOT, encoding: "utf-8" }
      );
      if (pyRes.status !== 0) {
        console.warn(`⚠ Could not auto-generate multiplatform_cut_plan.json: ${pyRes.stderr || pyRes.stdout}`);
        return [];
      }
    }
    if (!fs.existsSync(cutPlanPath)) return [];
    const cutPlan = JSON.parse(fs.readFileSync(cutPlanPath, "utf-8"));
    const rendered = [];
    for (const platKey of ["facebook_reels", "tiktok"]) {
      const cuts = cutPlan?.platforms?.[platKey]?.cuts || [];
      for (const cut of cuts) {
        const outPath = path.join(distDir, cut.unmastered_filename);
        const finalPath = path.join(distDir, cut.output_filename);
        if (cli.resume && isUpToDate(finalPath, 2_000_000)) {
          console.log(`  ⏭ Skipping ${cut.output_filename} (--resume: already up to date).`);
          continue;
        }
        if (cli.resume && fs.existsSync(outPath) && fs.statSync(outPath).size > 2_000_000) {
          console.log(`  ⏭ Skipping ${cut.unmastered_filename} (--resume: unmastered file already exists).`);
          rendered.push(outPath);
          continue;
        }
        const label = `${platKey}_${cut.id}`;
        console.log(
          `▶ [Skill 06b] Rendering ${label} (shots [${cut.shot_start_idx}..${cut.shot_end_idx}), ${cut.duration_sec}s, ${perVideoThreads} threads)...`
        );
        const platProps = {
          ...masterProps,
          fullBleedVertical: true,
          cleanFeed: false,
          targetPlatform: cut.target_platform,
          hookBannerText: cut.hook_banner_text || "",
          shotStartIdx: cut.shot_start_idx,
          shotEndIdx: cut.shot_end_idx,
        };
        const comp = await selectComposition({
          serveUrl: bundleLocation,
          id: "EpisodeMaster9x16",
          inputProps: platProps,
        });
        await renderMedia({
          composition: comp,
          serveUrl: bundleLocation,
          codec: "h264",
          colorSpace: "bt709",
          pixelFormat: "yuv420p",
          jpegQuality: 98,
          crf: 18,
          outputLocation: outPath,
          inputProps: platProps,
          concurrency: perVideoThreads,
          onProgress: makeProgressLogger(label),
        });
        rendered.push(outPath);
      }
    }
    return rendered;
  }

  if (cli.onlyMultiplatform) {
    await renderMultiPlatformVariants();
  } else {
    await renderVerticalEpisode();
    if (!cli.fromDraft && !cli.skipClean) {
      await renderCleanVerticalEpisode();
    }
    if (!cli.only9x16) {
      await renderMainEpisode();
      if (!cli.fromDraft && !cli.skipClean) {
        await renderCleanMainEpisode();
      }
      await renderShortsTeaser();
      await renderThumbnails();
      if (cli.multiplatform) {
        await renderMultiPlatformVariants();
      }
    }
  }

  // Clean temporary staging folder
  fs.rmSync(pubDir, { recursive: true, force: true });

  const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
  console.log(
    `✔ Stage 6A Remotion NLE Complete in ${elapsed}s (9:16 Master + 16:9 Master + Shorts + 3x Thumbnails rendered cleanly with ${perVideoThreads} threads)`
  );
  process.exit(0);
}

main().catch((err) => {
  console.error("✘ render_episode_nle.mjs failed:", err);
  process.exit(1);
});
