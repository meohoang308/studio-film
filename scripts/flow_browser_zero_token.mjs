#!/usr/bin/env node
/**
 * ZERO-LLM-TOKEN Google Flow CDP 9222/9223 Runner (`scripts/flow_browser_zero_token.mjs`).
 *
 * Verified against live Google Flow DOM (Chrome 158+):
 *   1. Connects over `http://127.0.0.1:9222` or `http://127.0.0.1:9223` (`chromium.connectOverCDP`) — 0 popups, 0 LLM tokens!
 *   2. Switches Settings (`Điều kiện kích hoạt cài đặt`) strictly via `[role="radio"]` (`Hình ảnh` / `Video`, `9:16`, `x1`).
 *   3. Searches & attaches `REF_*` / `KF_*` / `VOICE_*` strictly inside `.cdk-overlay-pane input` (auto-uploading from disk via
 *      `Tải nội dung nghe nhìn lên` if missing).
 *   4. Detects completion via new `img[src*="/asb/"]` / `video` cards, stops immediately if any anti-bot or
 *      `"hoạt động bất thường"` warning appears, renames generated Start-Frames to `KF_<shotId>` for deterministic Phase 2 lookup,
 *      and saves directly to `renders/<shotId>_start.png` / `_raw.mp4` via `Tuỳ chọn khác -> Tải xuống -> 1K / 720p`.
 *   5. Enforces single-tab calm human pacing (`parallel_flow_tabs = 1`, `4500ms` pause) & resume-safe skip of existing files.
 */

import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WORKSPACE_ROOT = path.resolve(__dirname, "..");

function parseArgs() {
  const args = process.argv.slice(2);
  const out = {
    series: null,
    episode: null,
    phase: "images",
    projectUrl: null,
    onlyShots: null,
    dryCheck: false,
    autoLaunch: true,
    force: false,
    workers: 1,
    accountTier: "auto",
    onlyAccounts: null,
    videoMode: "auto",
    gridMode: "auto",
    skipProDraftGate: false,
    imageModel: null,
    genRes: null,
    dlRes: null,
  };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--series") out.series = args[++i];
    else if (a === "--episode") out.episode = args[++i];
    else if (a === "--phase") out.phase = args[++i];
    else if (a === "--project-url") out.projectUrl = args[++i];
    else if (a === "--only") out.onlyShots = new Set(args[++i].split(",").map((s) => s.trim()).filter(Boolean));
    else if (a === "--only-accounts") out.onlyAccounts = new Set(args[++i].split(",").map((s) => s.trim().toLowerCase()).filter(Boolean));
    else if (a === "--dry-check") out.dryCheck = true;
    else if (a === "--no-auto-launch") out.autoLaunch = false;
    else if (a === "--force") out.force = true;
    else if (a === "--workers") out.workers = Math.max(1, Math.min(3, Number(args[++i] || 1)));
    else if (a === "--account-tier") out.accountTier = String(args[++i] || "auto").toLowerCase();
    else if (a === "--video-mode") out.videoMode = String(args[++i] || "auto").toLowerCase();
    else if (a === "--grid-mode") out.gridMode = String(args[++i] || "auto").toLowerCase();
    else if (a === "--skip-pro-draft-gate") out.skipProDraftGate = true;
    else if (a === "--image-model") out.imageModel = String(args[++i] || "").trim().toLowerCase();
    else if (a === "--gen-res") out.genRes = String(args[++i] || "").trim().toLowerCase();
    else if (a === "--dl-res") out.dlRes = String(args[++i] || "").trim().toLowerCase();
  }
  if (!out.episode) {
    console.error(
      "Usage: node scripts/flow_browser_zero_token.mjs --episode <ep_id> [--phase images|videos] [--grid-mode auto|hybrid|solo] [--account-tier auto|pro-only|pro-draft|ultra-final|all] [--skip-pro-draft-gate] [--workers 1|2|3] [--only sh01,sh04] [--force] [--dry-check]"
    );
    process.exit(1);
  }
  return out;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function isCdpEndpointReady(cdpUrl) {
  try {
    const res = await fetch(`${cdpUrl.replace(/\/$/, "")}/json/version`, {
      signal: AbortSignal.timeout(1500),
    });
    return res.ok;
  } catch {
    return false;
  }
}

async function resolveActiveCdpEndpoint(preferredUrl) {
  const candidates = [preferredUrl, "http://127.0.0.1:9222", "http://127.0.0.1:9223"];
  for (const url of new Set(candidates.filter(Boolean))) {
    if (await isCdpEndpointReady(url)) return url;
  }
  return null;
}

async function ensureIsolatedChromeCdp(cdpUrl, targetProjectUrl, autoLaunch) {
  const active = await resolveActiveCdpEndpoint(cdpUrl);
  if (active) return active;
  if (!autoLaunch) {
    throw new Error(`CDP port 9222/9223 not open. Run 'scripts\\open_chrome_flow.cmd' first!`);
  }
  const cmdPath = path.join(WORKSPACE_ROOT, "scripts", "open_chrome_flow.cmd");
  console.log(`🚀 Launching isolated Chrome-Flow-Studio via ${cmdPath}...`);
  const child = spawn("cmd.exe", ["/c", cmdPath, targetProjectUrl], {
    cwd: WORKSPACE_ROOT,
    detached: true,
    stdio: "ignore",
  });
  child.unref();

  for (let attempt = 0; attempt < 20; attempt++) {
    await sleep(1000);
    const found = await resolveActiveCdpEndpoint(cdpUrl);
    if (found) {
      console.log(`✔ Connected to Chrome-Flow-Studio on ${found} (0 popups)!`);
      return found;
    }
  }
  throw new Error(`Timed out waiting for Chrome-Flow-Studio CDP endpoint (9222/9223).`);
}

function resolveLocalIngredientPath(chipName, seriesDir, epDir) {
  if (chipName.startsWith("REF_")) {
    const staged = path.join(seriesDir, "flow_upload_refs", `${chipName}.png`);
    if (fs.existsSync(staged)) return staged;
    const rawName = chipName.replace(/^REF_/, "");
    for (const sub of ["assets/room_anchors", "assets/characters/sheets", "assets/props"]) {
      const candidate = path.join(seriesDir, sub, `${rawName}.png`);
      if (fs.existsSync(candidate)) return candidate;
      const candidateLower = path.join(seriesDir, sub, `${rawName.toLowerCase()}.png`);
      if (fs.existsSync(candidateLower)) return candidateLower;
    }
  }
  if (/^(V\d+)?KF_/.test(chipName)) {
    const sid = chipName.replace(/^(V\d+)?KF_/, "").replace(/_EXACT$/, "");
    const kfPath = path.join(epDir, "renders", `${sid}_start.png`);
    if (fs.existsSync(kfPath)) {
      return kfPath;
    }
  }
  if (chipName.startsWith("VOICE_")) {
    const charKey = chipName.replace(/^VOICE_/, "").toLowerCase();
    for (const relDir of ["assets/audio_bank/voices", "assets/voice_samples"]) {
      const vDir = path.join(seriesDir, relDir);
      if (fs.existsSync(vDir)) {
        const files = fs.readdirSync(vDir);
        const exactMp4 = files.find((f) => f.toUpperCase().startsWith(chipName.toUpperCase()) && /\.mp4$/i.test(f));
        if (exactMp4) return path.join(vDir, exactMp4);
        const hitMp4 = files.find((f) => f.toLowerCase().includes(charKey) && /\.mp4$/i.test(f));
        if (hitMp4) return path.join(vDir, hitMp4);
        const exact = files.find((f) => f.toUpperCase().startsWith(chipName.toUpperCase()) && /\.(wav|mp3|m4a)$/i.test(f));
        if (exact) return path.join(vDir, exact);
        const hit = files.find((f) => f.toLowerCase().includes(charKey) && /\.(wav|mp3|m4a)$/i.test(f));
        if (hit) return path.join(vDir, hit);
      }
    }
  }
  return null;
}

function resolveVersionedChip(chipName, seriesDir, epDir) {
  const rawPath = resolveLocalIngredientPath(chipName, seriesDir, epDir);
  if (!rawPath || !fs.existsSync(rawPath) || chipName.startsWith("VOICE_")) {
    return { effectiveChip: chipName, uploadPath: rawPath };
  }
  // Content-hash suffix (`_<4hex>`) on KF_* / V*KF_* & updated REF_* prevents stale-cache collisions while keeping unchanged chips fast!
  const needsHash = /^(V\d+)?KF_/.test(chipName) || chipName === "REF_SET_LIVING_V2" || chipName === "REF_CAU_VANG" || chipName === "REF_LIVING_RUG_PETS_BASE" || chipName === "REF_FOYER_BASE";
  if (!needsHash) {
    return { effectiveChip: chipName, uploadPath: rawPath };
  }
  const h4 = crypto.createHash("sha1").update(fs.readFileSync(rawPath)).digest("hex").slice(0, 4);
  const effectiveChip = `${chipName}_${h4}`;
  const stageDir = path.join(WORKSPACE_ROOT, ".tmp", "flow_kf");
  fs.mkdirSync(stageDir, { recursive: true });
  const ext = path.extname(rawPath) || ".png";
  const stagedPath = path.join(stageDir, `${effectiveChip}${ext}`);
  if (!fs.existsSync(stagedPath)) {
    fs.copyFileSync(rawPath, stagedPath);
  }
  return { effectiveChip, uploadPath: stagedPath };
}

async function dismissOverlays(page) {
  for (let pass = 0; pass < 3; pass++) {
    const hasOverlay = await page
      .evaluate(() => Boolean(document.querySelector(".cdk-overlay-pane, .cdk-overlay-backdrop-showing")))
      .catch(() => false);
    if (!hasOverlay) return;
    // First try clicking persistent onboarding/changelog dialog CTA with real Playwright pointer click!
    const modalCta = page
      .locator(
        '.cdk-overlay-pane button:has-text("Get started"), .cdk-overlay-pane button:has-text("Bắt đầu"), .cdk-overlay-pane button:has-text("Got it"), .cdk-overlay-pane button:has-text("Đã hiểu"), .cdk-overlay-pane button:has-text("Continue")'
      )
      .first();
    if ((await modalCta.count().catch(() => 0)) > 0) {
      await modalCta.click({ force: true, timeout: 3000 }).catch(() => {});
      await sleep(700);
      continue;
    }
    await page.keyboard.press("Escape").catch(() => {});
    await sleep(350);
    const stillThere = await page
      .evaluate(() => Boolean(document.querySelector(".cdk-overlay-backdrop-showing")))
      .catch(() => false);
    if (!stillThere) return;
    await page.locator(".cdk-overlay-backdrop-showing").first().click({ force: true, timeout: 2000 }).catch(() => {});
    await sleep(400);
  }
}

async function checkAntiBotOrRateLimit(page) {
  const alertText = await page.evaluate(() => {
    const bodyTxt = (document.body?.innerText || "").toLowerCase();
    if (bodyTxt.includes("hoạt động bất thường") || bodyTxt.includes("unusual activity")) {
      return "Google Flow displayed 'hoạt động bất thường' rate-limit banner.";
    }
    if (/không đủ tín dụng|hết tín dụng|not enough credits|out of credits|insufficient credits/i.test(bodyTxt)) {
      return "Google Flow account is out of credits.";
    }
    const visibleCaptcha = Array.from(document.querySelectorAll('iframe[src*="recaptcha"], iframe[src*="captcha"]')).some(
      (el) => {
        const cs = getComputedStyle(el);
        if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity || "1") <= 0.05) {
          return false;
        }
        const r = el.getBoundingClientRect();
        if (r.width <= 120 || r.height <= 65) return false;
        const src = (el.getAttribute("src") || "").toLowerCase();
        if (src.includes("/anchor") && r.height < 75) return false;
        return true;
      }
    );
    if (visibleCaptcha) {
      return "Visible CAPTCHA challenge detected — stopping immediately per guardrail.";
    }
    return null;
  });
  if (alertText) {
    throw new Error(`[GUARDRAIL STOP] ${alertText}`);
  }
}

const EDITOR_SEL =
  'div[aria-label="Bạn muốn tạo những gì?"]:visible, div[aria-label="What do you want to create?"]:visible, div.ProseMirror[contenteditable="true"]:visible';
const SETTINGS_SEL =
  'button[aria-label="Điều kiện kích hoạt cài đặt"]:visible, button[aria-label="Settings trigger"]:visible, button[aria-label*="Settings trigger"]:visible';
const ADD_ING_SEL =
  'button[aria-label="Thêm thành phần vào ô nhập câu lệnh"]:visible, button[aria-label="Add ingredients to the prompt box"]:visible';
const GEN_BTN_SEL =
  'button[aria-label="Bắt đầu tạo"]:visible, button[aria-label="Start generation"]:visible';

async function closeRightAgentSidebar(page) {
  const closeBtn = page.locator('button:has-text("right_panel_close"):visible').first();
  if ((await closeBtn.count().catch(() => 0)) > 0) {
    await closeBtn.click({ force: true, timeout: 3000 }).catch(() => {});
    await sleep(500);
  }
}

async function ensureDirectStudioMode(page) {
  // Brand-new Google Flow accounts default to "Flow Agent" (`spark`), hiding the direct Settings trigger!
  // Toggle Flow Agent OFF (`spark_off`) whenever the direct Settings trigger is hidden.
  const hasSettings = await page
    .evaluate(() => {
      const s =
        document.querySelector('button[aria-label="Điều kiện kích hoạt cài đặt"]') ||
        document.querySelector('button[aria-label="Settings trigger"]');
      return Boolean(s && s.getBoundingClientRect().width > 10);
    })
    .catch(() => false);
  if (!hasSettings) {
    const agentToggle = page.locator('button[aria-label="Tác nhân Flow"]:visible, button[aria-label="Flow Agent"]:visible').first();
    if ((await agentToggle.count().catch(() => 0)) > 0) {
      await agentToggle.click({ force: true, timeout: 3000 }).catch(() => {});
      await sleep(700);
    }
  }
}

const isFlowProjectUrl = (u) => /^https:\/\/flow\.google\.com\/(u\/\d+\/)?project\/[^/?#]+\/?([?#].*)?$/.test(String(u || ""));

async function ensureSignedInAndProjectReady(page, projectUrl) {
  if (!isFlowProjectUrl(page.url())) {
    await page.goto(projectUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
  }
  await sleep(1500);
  await dismissOverlays(page);
  await closeRightAgentSidebar(page);
  await ensureDirectStudioMode(page);
  await checkAntiBotOrRateLimit(page);
  const editorLoc = page.locator(EDITOR_SEL);
  if ((await editorLoc.count()) === 0) {
    console.log("⏸ Waiting for Google Flow editor to become visible (up to 60s)...");
    await editorLoc.first().waitFor({ state: "visible", timeout: 60000 });
  }
}

function prepareJobForVideoMode(job, phase, videoMode = "auto") {
  if (phase !== "videos") return job;
  const wantFrames = videoMode === "frames" || (videoMode === "auto" && Boolean(job.forceFramesMode));
  if (!wantFrames) return job;
  const kfOnly = (job.chips || []).filter((c) => /^(V\d+)?KF_/.test(c));
  const cleanPrompt = String(job.prompt || "")
    .replace(/@VOICE_[A-Z0-9_]+\s*/g, "")
    .replace(/\s{2,}/g, " ")
    .trim();
  return {
    ...job,
    useFramesMode: true,
    chips: kfOnly.length > 0 ? [kfOnly[0]] : job.chips,
    prompt: cleanPrompt,
  };
}

function assertPreFlightCreditShield(job, phase, optCfg = {}) {
  const chips = job.chips || [];
  if (phase === "images") {
    if (chips.length > 6) {
      throw new Error(`[CREDIT SHIELD ABORT] ${job.shotId}: Phase 1 image exceeds 6-chip Flow ceiling (${chips.length} chips)`);
    }
    return;
  }
  if (phase !== "videos") return;
  const tier = job.videoRenderTier || (chips.length === 1 ? "VEO_FAST_SILENT" : "OMNI_FLASH_DIALOGUE");

  if (chips.some((c) => c.startsWith("REF_"))) {
    throw new Error(`[CREDIT SHIELD ABORT] ${job.shotId}: 16:9 REF_* chip forbidden in Phase 2 Video (${JSON.stringify(chips)})`);
  }
  if (job.useFramesMode) {
    if (chips.length !== 1 || !/^(V\d+)?KF_/.test(chips[0])) {
      throw new Error(
        `[CREDIT SHIELD ABORT] ${job.shotId}: Frame-0 Pixel-Lock (Khung hinh) requires exact 1-Chip [KF_*], got ${JSON.stringify(chips)}`
      );
    }
  } else if (tier === "OMNI_FLASH_DIALOGUE") {
    if (chips.length !== 2 || !/^(V\d+)?KF_/.test(chips[0]) || !chips[1].startsWith("VOICE_")) {
      throw new Error(
        `[CREDIT SHIELD ABORT] ${job.shotId}: OMNI_FLASH_DIALOGUE requires exact 2-Chip Lock [KF_*, VOICE_*], got ${JSON.stringify(chips)}`
      );
    }
  } else if (tier === "VEO_FAST_SILENT") {
    if (chips.length !== 1 || !/^(V\d+)?KF_/.test(chips[0])) {
      throw new Error(
        `[CREDIT SHIELD ABORT] ${job.shotId}: VEO_FAST_SILENT requires exact 1-Chip Lock [KF_*], got ${JSON.stringify(chips)}`
      );
    }
  }

  if (optCfg.enable_preflight_prompt_firewall !== false) {
    const p = String(job.prompt || "");
    const bannedVoice = p.match(/\b(screaming|shrieking|raspy|hoarse|gravelly|high-pitched|squeaky|khàn|frantic|panicked|hyped|hysterical|yelling|shouting)\b/i);
    if (bannedVoice) {
      throw new Error(
        `[CREDIT SHIELD ABORT] ${job.shotId}: Prompt contains voice-breaking term '${bannedVoice[0]}' — fix before burning Omni credits!`
      );
    }
    const metricLeak = p.match(/\b(\d+\s*cm|1:3)\b/i);
    if (metricLeak) {
      throw new Error(
        `[CREDIT SHIELD ABORT] ${job.shotId}: Prompt contains metric text '${metricLeak[0]}' that burns onto floor — fix before burning credits!`
      );
    }
    if (/\bwings?\b/i.test(p) && /(@MuopCam|@CauVang|orange\s+tabby|yellow\s+puppy)/i.test(p)) {
      throw new Error(
        `[CREDIT SHIELD ABORT] ${job.shotId}: Cross-entity 'wing' keyword alongside pet causes temporal morph — remove before burning credits!`
      );
    }
    const quadrupedMatch = p.match(/\b(sniffs?|sniffing|crouch(?:es|ing)?|kneads?|crawls?|crawling)\b/i);
    if (
      quadrupedMatch &&
      /(Cau\s*Vang|Muop\s*Cam|@CauVang|@MuopCam|orange\s+tabby|yellow\s+(?:puppy|dog)|bipedal)/i.test(p)
    ) {
      throw new Error(
        `[CREDIT SHIELD ABORT] ${job.shotId}: Quadruped trigger verb '${quadrupedMatch[0]}' alongside bipedal pet causes 4-legged morph — remove before burning credits!`
      );
    }
  }
}

export function isPaidUpscaleOption(rawText) {
  const txt = String(rawText || "").replace(/\s+/g, " ").trim();
  if (!txt) return false;
  if (/\b(4k|2160p)\b/i.test(txt)) return true;
  if (/\b(upgrade|nâng cấp|subscribe|đăng ký)\b/i.test(txt)) return true;
  const stripped = txt
    .replace(/\b(360|480|720|1080|1440|2160)p\b/gi, " ")
    .replace(/\b[1248]k\b/gi, " ")
    .replace(/\b\d+\s*(?:fps|giây|sec|s)\b/gi, " ")
    .replace(/\b0\s*(?:credits?|tín dụng|xu)?\b/gi, " ");
  const nums = stripped.match(/\b\d+\b/g) || [];
  return nums.some((n) => Number(n) >= 1);
}

export function selectBestFreeDownloadOption(items, preferredOrder = ["1080p", "720p", "Gốc", "Original", "360p"], forbidPaid = true) {
  const skippedPaid = [];
  const eligible = [];
  for (const item of items || []) {
    if (!item || item.disabled) continue;
    if (forbidPaid !== false && isPaidUpscaleOption(item.text)) {
      skippedPaid.push(item.text);
      continue;
    }
    eligible.push(item);
  }
  for (const pref of preferredOrder) {
    const pUp = String(pref || "").toUpperCase();
    if (!pUp) continue;
    const hit = eligible.find((i) => String(i.text || "").toUpperCase().includes(pUp));
    if (hit) {
      return { chosen: hit, skippedPaid };
    }
  }
  return { chosen: eligible[0] || null, skippedPaid };
}

export function selectBestFreeImageDownloadOption(
  items,
  preferredOrder = ["2K", "Gốc", "Original", "1K"],
  forbidPaid = true
) {
  return selectBestFreeDownloadOption(items, preferredOrder, forbidPaid);
}

export function resolvePhase1ImageJobs(manifest, cli, studioCfg = {}) {
  const soloJobs = Array.isArray(manifest?.phase1_image_jobs) ? manifest.phase1_image_jobs : [];
  const hybridJobs = Array.isArray(manifest?.phase1_hybrid_image_jobs) ? manifest.phase1_hybrid_image_jobs : [];
  const gridJobs = Array.isArray(manifest?.phase1_grid_jobs) ? manifest.phase1_grid_jobs : [];
  const reqMode = String(cli?.gridMode || "auto").toLowerCase();

  // Surgical `--only` reroll rule: if targeting specific shot IDs (not explicit GRID_* IDs),
  // ALWAYS use solo image jobs so fixing 1 bad panel NEVER re-renders or overwrites 3 good panels!
  if (cli?.onlyShots && cli.onlyShots.size > 0) {
    const wantsGridIds = Array.from(cli.onlyShots).every((id) => /^GRID_/i.test(id));
    if (wantsGridIds && gridJobs.length > 0) {
      return {
        effectiveGridMode: "grid-only",
        jobs: gridJobs.filter((j) => cli.onlyShots.has(j.shotId) || cli.onlyShots.has(j.gridId)),
      };
    }
    return {
      effectiveGridMode: "solo-surgical",
      jobs: soloJobs.filter((j) => cli.onlyShots.has(j.shotId)),
    };
  }

  if (reqMode === "solo" || reqMode === "off" || reqMode === "none") {
    return { effectiveGridMode: "solo", jobs: soloJobs };
  }

  const cfgMode = String(studioCfg?.director_and_grid_defaults?.grid_execution_mode || "hybrid-2x2").toLowerCase();
  const useHybrid = reqMode === "hybrid" || reqMode === "hybrid-2x2" || (reqMode === "auto" && cfgMode.includes("hybrid"));
  if (useHybrid && hybridJobs.length > 0) {
    return { effectiveGridMode: "hybrid-2x2", jobs: hybridJobs };
  }
  return { effectiveGridMode: "solo", jobs: soloJobs };
}

function readPngDimensions(buf) {
  if (!buf || buf.length < 24) return null;
  if (buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47) {
    return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
  }
  return null;
}

async function runSliceGridScript(seriesSlug, episodeId, gridId, skipExisting = false) {
  const args = [
    "run",
    "python",
    "scripts/slice_storyboard_grids.py",
    "--series",
    seriesSlug,
    "--episode",
    episodeId,
    "--grid-id",
    gridId,
  ];
  if (skipExisting) args.push("--skip-existing");
  return await new Promise((resolve, reject) => {
    const child = spawn("uv", args, {
      cwd: WORKSPACE_ROOT,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let out = "";
    let err = "";
    child.stdout.on("data", (d) => {
      out += d.toString();
    });
    child.stderr.on("data", (d) => {
      err += d.toString();
    });
    child.on("error", (e) => reject(e));
    child.on("close", (code) => {
      if (code === 0) resolve(out.trim());
      else reject(new Error(`slice_storyboard_grids.py (${gridId}) exited with code ${code}: ${(err || out).slice(0, 300)}`));
    });
  });
}

function resolveKeyframeModelSpec(modelKey) {
  const key = String(modelKey || "nano-banana-pro").trim().toLowerCase();
  if (key === "nano-banana-3" || key === "banana-3") {
    return {
      key: "nano-banana-3",
      label: "Nano Banana 3",
      matchTokens: ["banana 3"],
      optionSelector:
        '[role="option"]:has-text("Nano Banana 3"), [role="menuitem"]:has-text("Nano Banana 3"), [role="menuitemradio"]:has-text("Nano Banana 3"), [role="option"]:has-text("Banana 3")',
    };
  }
  if (key === "nano-banana-2" || key === "banana-2") {
    return {
      key: "nano-banana-2",
      label: "Nano Banana 2",
      matchTokens: ["banana 2"],
      optionSelector:
        '[role="option"]:has-text("Nano Banana 2"), [role="menuitem"]:has-text("Nano Banana 2"), [role="menuitemradio"]:has-text("Nano Banana 2"), [role="option"]:has-text("Banana 2")',
    };
  }
  return {
    key: "nano-banana-pro",
    label: "Nano Banana Pro",
    matchTokens: ["banana pro"],
    optionSelector:
      '[role="option"]:has-text("Nano Banana Pro"), [role="menuitem"]:has-text("Nano Banana Pro"), [role="menuitemradio"]:has-text("Nano Banana Pro"), [role="option"]:has-text("Banana Pro")',
  };
}

async function configureFlowSettings(page, phase, aspectRatio = "9:16", durationSec = 8, isSilentVideo = false, optCfg = {}) {
  await dismissOverlays(page);
  const settingsBtn = page.locator(SETTINGS_SEL).first();
  if ((await settingsBtn.count()) === 0) return;

  const labelNow = ((await settingsBtn.innerText().catch(() => "")) || "").toLowerCase().replace(/\s+/g, " ");
  const wantAspectToken = aspectRatio === "9:16" ? "9_16" : "16_9";
  const primarySpec = resolveKeyframeModelSpec(optCfg.keyframe_model || "nano-banana-pro");
  const fallbackSpec = resolveKeyframeModelSpec(optCfg.keyframe_model_fallback || "nano-banana-pro");

  if (
    phase === "images" &&
    primarySpec.matchTokens.some((tok) => labelNow.includes(tok)) &&
    (labelNow.includes(wantAspectToken) || labelNow.includes("9:16")) &&
    labelNow.includes("x1")
  ) {
    return;
  }

  await settingsBtn.click({ timeout: 5000 });
  await sleep(450);

  if (phase === "images") {
    const imgRadio = page
      .locator('.cdk-overlay-pane [role="radio"]:has-text("Hình ảnh"), .cdk-overlay-pane [role="radio"]:has-text("Image")')
      .first();
    if ((await imgRadio.count()) > 0) {
      await imgRadio.click({ timeout: 3000 });
      await sleep(300);
    }
    const ratioSel =
      aspectRatio === "9:16"
        ? '.cdk-overlay-pane [role="radio"]:has-text("9:16"), .cdk-overlay-pane [role="radio"]:has-text("crop_9_16"), .cdk-overlay-pane [role="radio"]:has-text("Dọc"), .cdk-overlay-pane [role="radio"]:has-text("Portrait")'
        : '.cdk-overlay-pane [role="radio"]:has-text("16:9"), .cdk-overlay-pane [role="radio"]:has-text("crop_16_9"), .cdk-overlay-pane [role="radio"]:has-text("Ngang"), .cdk-overlay-pane [role="radio"]:has-text("Landscape")';
    const ratioRadio = page.locator(ratioSel).first();
    if ((await ratioRadio.count()) > 0) {
      await ratioRadio.click({ timeout: 3000 });
      await sleep(250);
    } else {
      const ratioDrop = page
        .locator('.cdk-overlay-pane button[aria-label*="Tỷ lệ khung hình"], .cdk-overlay-pane button[aria-label*="Aspect ratio"]')
        .first();
      if ((await ratioDrop.count()) > 0) {
        const rTxt = ((await ratioDrop.innerText().catch(() => "")) || "").trim();
        if (!rTxt.includes(aspectRatio)) {
          await ratioDrop.click({ timeout: 3000 }).catch(() => {});
          await sleep(350);
          const rOpt = page
            .locator(`[role="menuitemradio"]:has-text("${aspectRatio}"), [role="menuitem"]:has-text("${aspectRatio}"), [role="option"]:has-text("${aspectRatio}")`)
            .first();
          if ((await rOpt.count()) > 0) {
            await rOpt.click({ timeout: 3000 }).catch(() => {});
            await sleep(300);
          }
        }
      }
    }
    const x1Radio = page.locator('.cdk-overlay-pane [role="radio"]:has-text("x1")').first();
    if ((await x1Radio.count()) > 0) {
      await x1Radio.click({ timeout: 3000 });
      await sleep(250);
    }
    // Enforce configured Nano Banana model in image mode (with automatic fallback, never falling back to Imagen!)
    let imgModelDrop = page
      .locator('.cdk-overlay-pane button[aria-label="Select model family"], .cdk-overlay-pane button:has-text("Banana"), .cdk-overlay-pane button:has-text("Imagen")')
      .first();
    if ((await imgModelDrop.count()) === 0) {
      imgModelDrop = page.locator('.cdk-overlay-pane [role="combobox"]').first();
    }
    if ((await imgModelDrop.count()) > 0) {
      const mTxt = ((await imgModelDrop.innerText().catch(() => "")) || "").toLowerCase();
      if (!primarySpec.matchTokens.some((tok) => mTxt.includes(tok))) {
        await imgModelDrop.click({ timeout: 3000 }).catch(() => {});
        await sleep(350);
        const primaryOpt = page.locator(primarySpec.optionSelector).first();
        if ((await primaryOpt.count()) > 0) {
          await primaryOpt.click({ timeout: 3000 }).catch(() => {});
          await sleep(300);
        } else if (fallbackSpec.key !== primarySpec.key) {
          console.log(
            `ℹ Image model '${primarySpec.label}' unavailable in Flow dropdown; falling back to '${fallbackSpec.label}'`
          );
          const fallbackOpt = page.locator(fallbackSpec.optionSelector).first();
          if ((await fallbackOpt.count()) > 0) {
            await fallbackOpt.click({ timeout: 3000 }).catch(() => {});
            await sleep(300);
          }
        }
      }
    }
  } else {
    const vidRadio = page.locator('.cdk-overlay-pane [role="radio"]:has-text("Video")').first();
    if ((await vidRadio.count()) > 0) {
      await vidRadio.click({ timeout: 3000 });
      await sleep(300);
    }
    const subRadio = isSilentVideo
      ? page.locator('.cdk-overlay-pane [role="radio"]:has-text("Khung hình"), .cdk-overlay-pane [role="radio"]:has-text("Frames")').first()
      : page.locator('.cdk-overlay-pane [role="radio"]:has-text("Thành phần"), .cdk-overlay-pane [role="radio"]:has-text("Ingredients")').first();
    if ((await subRadio.count()) > 0) {
      await subRadio.click({ timeout: 3000 });
      await sleep(300);
    }
    const ratioSelV =
      aspectRatio === "9:16"
        ? '.cdk-overlay-pane [role="radio"]:has-text("9:16"), .cdk-overlay-pane [role="radio"]:has-text("crop_9_16"), .cdk-overlay-pane [role="radio"]:has-text("Dọc"), .cdk-overlay-pane [role="radio"]:has-text("Portrait")'
        : '.cdk-overlay-pane [role="radio"]:has-text("16:9"), .cdk-overlay-pane [role="radio"]:has-text("crop_16_9"), .cdk-overlay-pane [role="radio"]:has-text("Ngang"), .cdk-overlay-pane [role="radio"]:has-text("Landscape")';
    const ratioRadio = page.locator(ratioSelV).first();
    if ((await ratioRadio.count()) > 0) {
      await ratioRadio.click({ timeout: 3000 });
      await sleep(250);
    } else {
      const ratioDropV = page
        .locator('.cdk-overlay-pane button[aria-label*="Tỷ lệ khung hình"], .cdk-overlay-pane button[aria-label*="Aspect ratio"]')
        .first();
      if ((await ratioDropV.count()) > 0) {
        const rTxt = ((await ratioDropV.innerText().catch(() => "")) || "").trim();
        if (!rTxt.includes(aspectRatio)) {
          await ratioDropV.click({ timeout: 3000 }).catch(() => {});
          await sleep(350);
          const rOpt = page
            .locator(`[role="menuitemradio"]:has-text("${aspectRatio}"), [role="menuitem"]:has-text("${aspectRatio}"), [role="option"]:has-text("${aspectRatio}")`)
            .first();
          if ((await rOpt.count()) > 0) {
            await rOpt.click({ timeout: 3000 }).catch(() => {});
            await sleep(300);
          }
        }
      }
    }
    const x1Radio = page.locator('.cdk-overlay-pane [role="radio"]:has-text("x1")').first();
    if ((await x1Radio.count()) > 0) {
      await x1Radio.click({ timeout: 3000 });
      await sleep(250);
    }
    // Enforce Fast / Flash model FIRST (`Omni 1.2 Flash` supports 360p + 720p; NEVER Quality/Pro!)
    const targetGenRes = String(optCfg.video_generation_resolution || "360p").trim().toLowerCase();
    const preferOmni = targetGenRes === "360p" || !isSilentVideo || optCfg.prefer_omni_for_360p_silent !== false;
    if (optCfg.enforce_fast_flash_model_only !== false) {
      let modelDrop = page
        .locator(
          '.cdk-overlay-pane button[aria-label="Select model family"], .cdk-overlay-pane button:has-text("Omni"), .cdk-overlay-pane button:has-text("Veo"), .cdk-overlay-pane button:has-text("Quality")'
        )
        .first();
      if ((await modelDrop.count()) === 0) {
        modelDrop = page.locator('.cdk-overlay-pane [role="combobox"]').first();
      }
      if ((await modelDrop.count()) > 0) {
        const dropTxt = ((await modelDrop.innerText().catch(() => "")) || "").toLowerCase();
        const wantModel = preferOmni ? "omni 1.2 flash" : "veo 3.1 - fast";
        if (!dropTxt.includes(wantModel)) {
          await modelDrop.click({ timeout: 3000 }).catch(() => {});
          await sleep(350);
          const preferredOpt = preferOmni
            ? page.locator('[role="menuitem"]:has-text("Omni 1.2 Flash"), [role="option"]:has-text("Omni 1.2 Flash"), [role="menuitem"]:has-text("Veo 3.1 - Fast"), [role="menuitem"]:has-text("Veo 3.1 - Lite")').first()
            : page.locator('[role="menuitem"]:has-text("Veo 3.1 - Fast"), [role="option"]:has-text("Veo 3.1 - Fast"), [role="menuitem"]:has-text("Omni 1.2 Flash")').first();
          if ((await preferredOpt.count()) > 0) {
            await preferredOpt.click({ timeout: 3000 }).catch(() => {});
            await sleep(300);
          }
        }
      }
    }
    // Select target generation resolution (default 360p -> 1 credit/sec vs 3 credits/sec at 720p)
    let genResControlPresent = false;
    const resRadio = page.locator(`.cdk-overlay-pane [role="radio"]:has-text("${targetGenRes}")`).first();
    if ((await resRadio.count()) > 0) {
      genResControlPresent = true;
      await resRadio.click({ timeout: 3000 }).catch(() => {});
      await sleep(250);
    } else {
      const resDrop = page
        .locator('.cdk-overlay-pane button:has-text("360p"), .cdk-overlay-pane button:has-text("720p"), .cdk-overlay-pane button:has-text("1080p"), .cdk-overlay-pane button[aria-label*="Độ phân giải"], .cdk-overlay-pane button[aria-label*="Resolution"]')
        .first();
      if ((await resDrop.count()) > 0) {
        genResControlPresent = true;
        const rTxt = ((await resDrop.innerText().catch(() => "")) || "").toLowerCase();
        if (!rTxt.includes(targetGenRes)) {
          await resDrop.click({ timeout: 3000 }).catch(() => {});
          await sleep(350);
          const rOpt = page
            .locator(`[role="option"]:has-text("${targetGenRes}"), [role="menuitem"]:has-text("${targetGenRes}"), [role="menuitemradio"]:has-text("${targetGenRes}")`)
            .first();
          if ((await rOpt.count()) > 0) {
            await rOpt.click({ timeout: 3000 }).catch(() => {});
            await sleep(250);
          }
        }
      }
    }
    // ONLY click explicit duration buttons containing 'giây' or 'sec'/'s' (NEVER bare '4' which matches the 'x4' multi-output radio!)
    const durOpt = page
      .locator(
        `.cdk-overlay-pane button:has-text("${durationSec} giây"), .cdk-overlay-pane [role="radio"]:has-text("${durationSec} giây"), .cdk-overlay-pane button:has-text("${durationSec}s"), .cdk-overlay-pane [role="radio"]:has-text("${durationSec}s")`
      )
      .first();
    if ((await durOpt.count()) > 0) {
      await durOpt.click({ timeout: 3000 }).catch(() => {});
      await sleep(250);
    }

    await dismissOverlays(page);

    // Post-configuration HARD CREDIT SHIELD VERIFICATION before clicking Generate!
    const verifiedLabel = ((await settingsBtn.innerText().catch(() => "")) || "").toLowerCase().replace(/\s+/g, " ");
    console.log(`  🎬 Phase 2 Settings verified: ${verifiedLabel}`);
    if (optCfg.enforce_x1_output_count !== false && /\bx[2-9]\b/i.test(verifiedLabel)) {
      throw new Error(`[CREDIT SHIELD ABORT] Settings still show multi-output '${verifiedLabel}' instead of x1!`);
    }
    if (!verifiedLabel.includes(wantAspectToken) && !verifiedLabel.includes(aspectRatio)) {
      throw new Error(`[CREDIT SHIELD ABORT] Flow aspect ratio mismatch! Wanted '${aspectRatio}' (${wantAspectToken}), got '${verifiedLabel}'`);
    }
    if (
      optCfg.abort_on_quality_or_pro_model !== false &&
      /\b(quality|pro)\b/i.test(verifiedLabel) &&
      !/\b(fast|flash)\b/i.test(verifiedLabel)
    ) {
      throw new Error(
        `[CREDIT SHIELD ABORT] Video model is '${verifiedLabel}' (Quality/Pro burns 4x-5x credits!). Switch to Fast/Flash first!`
      );
    }
    if (optCfg.enforce_360p_generation !== false && targetGenRes === "360p") {
      if (/\b(1080p|4k|2160p)\b/i.test(verifiedLabel)) {
        throw new Error(`[CREDIT SHIELD ABORT] Video generation resolution is '${verifiedLabel}' instead of 360p!`);
      }
      if (genResControlPresent && /\b720p\b/i.test(verifiedLabel) && !verifiedLabel.includes("360p")) {
        throw new Error(`[CREDIT SHIELD ABORT] Settings remained on 720p ('${verifiedLabel}') instead of 360p!`);
      }
    }
    return;
  }

  await dismissOverlays(page);

  // Post-configuration HARD CREDIT SHIELD VERIFICATION for Phase 1 Images!
  const verifiedLabel = ((await settingsBtn.innerText().catch(() => "")) || "").toLowerCase().replace(/\s+/g, " ");
  console.log(`  🎨 Phase 1 Settings verified: ${verifiedLabel}`);
  if (optCfg.enforce_x1_output_count !== false && /\bx[2-9]\b/i.test(verifiedLabel)) {
    throw new Error(`[CREDIT SHIELD ABORT] Settings still show multi-output '${verifiedLabel}' instead of x1!`);
  }
  if (!verifiedLabel.includes(wantAspectToken) && !verifiedLabel.includes(aspectRatio)) {
    throw new Error(`[CREDIT SHIELD ABORT] Flow aspect ratio mismatch! Wanted '${aspectRatio}' (${wantAspectToken}), got '${verifiedLabel}'`);
  }
}

async function openAssetPicker(page, useFramesStartSlot = false) {
  await dismissOverlays(page);
  await ensureDirectStudioMode(page);
  for (let openTry = 0; openTry < 3; openTry++) {
    await page.evaluate((useStart) => {
      if (useStart) {
        const startBtns = Array.from(document.querySelectorAll("button")).filter((b) => {
          const r = b.getBoundingClientRect();
          const t = (b.innerText || "").trim();
          return r.width > 10 && r.y > window.innerHeight * 0.5 && (t === "Bắt đầu" || t === "Start");
        });
        if (startBtns.length > 0) {
          startBtns[0].click();
          return;
        }
      }
      const addBtns = Array.from(
        document.querySelectorAll(
          'button[aria-label="Thêm thành phần vào ô nhập câu lệnh"], button[aria-label="Add ingredients to the prompt box"], button[aria-label="Add media menu"]'
        )
      ).filter((b) => b.getBoundingClientRect().width > 4);
      if (addBtns.length > 0) {
        addBtns[addBtns.length - 1].click();
        return;
      }
      // Fallback if currently in Frames mode during pre-flight upload
      const startFallback = Array.from(document.querySelectorAll("button")).find((b) => {
        const r = b.getBoundingClientRect();
        const t = (b.innerText || "").trim();
        return r.width > 10 && r.y > window.innerHeight * 0.5 && (t === "Bắt đầu" || t === "Start");
      });
      startFallback?.click();
    }, useFramesStartSlot);
    await sleep(550);
    if ((await page.locator(".cdk-overlay-pane").count()) > 0) return true;
    await dismissOverlays(page);
    await sleep(350);
  }
  return false;
}

async function uploadMissingIngredientFromDisk(page, chipName, localFilePath, uploadedRegistry, useFramesStartSlot = false) {
  if (uploadedRegistry.has(chipName)) return false;
  await dismissOverlays(page);
  await ensureDirectStudioMode(page);
  const wantVideoOnly = chipName.startsWith("VOICE_");

  const opened = await openAssetPicker(page, useFramesStartSlot);
  if (opened) {
    const paneInput = page.locator(".cdk-overlay-pane input").first();
    if ((await paneInput.count()) > 0) {
      await paneInput.fill(chipName);
      await sleep(850);
      const exists = await page.evaluate(({ target, videoOnly }) => {
        const pane = document.querySelector(".cdk-overlay-pane");
        if (!pane) return false;
        const upper = target.toUpperCase();
        const escaped = upper.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        const re = new RegExp(`(^|[^A-Z0-9_])${escaped}([^A-Z0-9_]|\\.(PNG|MP4)|$)`);
        return Array.from(pane.querySelectorAll("button")).some((b) => {
          const txt = (b.innerText || b.getAttribute("aria-label") || "").trim().toUpperCase();
          if (!re.test(txt)) return false;
          if (txt.includes("TẢI NỘI DUNG") || txt.includes("UPLOAD") || txt.includes("THÊM VÀO") || txt.includes("ADD TO")) return false;
          if (videoOnly && (txt.includes("HÌNH ẢNH") || txt.includes("IMAGE"))) return false;
          return true;
        });
      }, { target: chipName, videoOnly: wantVideoOnly });
      if (exists) {
        await dismissOverlays(page);
        uploadedRegistry.set(chipName, true);
        return false;
      }
    }
  }

  if (!localFilePath || !fs.existsSync(localFilePath)) {
    await dismissOverlays(page);
    throw new Error(`Missing ingredient '${chipName}' in Google Flow AND local file not found: ${localFilePath}`);
  }
  if (/\.(mp3|wav|m4a)$/i.test(localFilePath)) {
    await dismissOverlays(page);
    throw new Error(
      `[FLOW UPLOAD GUARD] Cannot upload raw audio '${path.basename(localFilePath)}' directly to Google Flow (ignored by Flow media uploader). Pre-mux '${chipName}.mp4' first!`
    );
  }

  console.log(`  📤 Auto-uploading '${chipName}' from ${path.basename(localFilePath)}...`);
  await dismissOverlays(page);
  const upOpen = await openAssetPicker(page, useFramesStartSlot);
  if (!upOpen) throw new Error(`Could not open asset picker to upload '${chipName}'`);
  const clearSearch = page.locator(".cdk-overlay-pane input").first();
  if ((await clearSearch.count()) > 0) {
    await clearSearch.fill("");
    await sleep(350);
  }
  const uploadBtn = page
    .locator('.cdk-overlay-pane button:has-text("Tải nội dung nghe nhìn lên"), .cdk-overlay-pane button:has-text("Upload media"), .cdk-overlay-pane button:has-text("Upload")')
    .first();
  const [chooser] = await Promise.all([
    page.waitForEvent("filechooser", { timeout: 10000 }),
    uploadBtn.click({ timeout: 4000 }),
  ]);
  await chooser.setFiles(localFilePath);
  await sleep(3000);
  const agreeBtn = page
    .locator('.cdk-overlay-pane button:has-text("I agree"), .cdk-overlay-pane button:has-text("Agree"), .cdk-overlay-pane button:has-text("Accept"), .cdk-overlay-pane button:has-text("Đồng ý"), .cdk-overlay-pane button:has-text("Tiếp tục")')
    .first();
  if ((await agreeBtn.count().catch(() => 0)) > 0) {
    await agreeBtn.click({ force: true, timeout: 3000 }).catch(() => {});
  }
  // Wait actively until Flow finishes indexing the uploaded .png / .mp4 inside .cdk-overlay-pane AND mounts its feed card!
  await sleep(wantVideoOnly ? 9000 : 4000);
  await dismissOverlays(page);
  for (let idxTry = 0; idxTry < 8; idxTry++) {
    const pickerOk = await openAssetPicker(page, useFramesStartSlot);
    let foundInPicker = false;
    if (pickerOk) {
      const pInput = page.locator(".cdk-overlay-pane input").first();
      if ((await pInput.count()) > 0) {
        await pInput.fill(chipName).catch(() => {});
        await sleep(850);
        foundInPicker = await page.evaluate(({ target, videoOnly }) => {
          const pane = document.querySelector(".cdk-overlay-pane");
          if (!pane) return false;
          const upper = target.toUpperCase();
          const escaped = upper.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
          const re = new RegExp(`(^|[^A-Z0-9_])${escaped}([^A-Z0-9_]|\\.(PNG|MP4)|$)`);
          return Array.from(pane.querySelectorAll("button")).some((b) => {
            const txt = (b.innerText || b.getAttribute("aria-label") || "").trim().toUpperCase();
            if (!re.test(txt)) return false;
            if (txt.includes("TẢI NỘI DUNG") || txt.includes("UPLOAD") || txt.includes("THÊM VÀO") || txt.includes("ADD TO")) return false;
            if (videoOnly && (txt.includes("HÌNH ẢNH") || txt.includes("IMAGE"))) return false;
            return true;
          });
        }, { target: chipName, videoOnly: wantVideoOnly });
      }
      await dismissOverlays(page);
    }
    if (foundInPicker) break;
    await sleep(2500);
  }
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    document.querySelectorAll("*").forEach((el) => {
      if (el.scrollTop > 0) el.scrollTop = 0;
    });
  });
  await sleep(1500);
  uploadedRegistry.set(chipName, true);
  return true;
}

async function clearComposer(page) {
  await dismissOverlays(page);
  // Click 'Xoá câu lệnh'/'Clear prompt' AND any individual chip close buttons inside composer
  await page.evaluate(() => {
    const clearAll = Array.from(document.querySelectorAll("button")).find((b) =>
      /xoá câu lệnh|xóa câu lệnh|clear prompt/i.test(b.getAttribute("aria-label") || "")
    );
    if (clearAll) clearAll.click();
    const ed =
      document.querySelector('div[aria-label="Bạn muốn tạo những gì?"]') ||
      document.querySelector('div[aria-label="What do you want to create?"]') ||
      document.querySelector('div.ProseMirror[contenteditable="true"]');
    const box = ed?.closest("form") || ed?.parentElement?.parentElement?.parentElement;
    if (box) {
      Array.from(box.querySelectorAll("button")).forEach((b) => {
        const t = (b.innerText || "").trim().toLowerCase();
        const a = (b.getAttribute("aria-label") || "").toLowerCase();
        if (t === "close" || a.includes("xoá") || a.includes("xóa") || a.includes("remove") || a.includes("delete")) {
          b.click();
        }
      });
    }
  });
  await sleep(300);
  const editor = page.locator(EDITOR_SEL).first();
  await editor.click({ timeout: 4000 }).catch(() => {});
  await page.keyboard.press("Control+A");
  await page.keyboard.press("Backspace");
  await sleep(150);
}

async function attachIngredientChip(page, chipName, useFramesStartSlot = false) {
  const pickerOk = await openAssetPicker(page, useFramesStartSlot);
  if (!pickerOk) {
    throw new Error(`Asset picker overlay did not open for chip '${chipName}'!`);
  }

  const paneInput = page.locator(".cdk-overlay-pane input").first();
  await paneInput.waitFor({ state: "visible", timeout: 4500 });
  await paneInput.fill(chipName, { timeout: 6000 });
  await sleep(900);

  const wantVideoOnly = chipName.startsWith("VOICE_");
  let clicked = false;
  for (let waitTry = 0; waitTry < 6; waitTry++) {
    clicked = await page.evaluate(({ target, videoOnly }) => {
      const pane = document.querySelector(".cdk-overlay-pane");
      if (!pane) return false;
      const upper = target.toUpperCase();
      const boundaryRe = new RegExp(`(^|[^A-Z0-9_])${upper.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}([^A-Z0-9_]|\\.(PNG|MP4)|$)`);
      const candidates = Array.from(pane.querySelectorAll("button")).filter((b) => {
        const txt = (b.innerText || b.getAttribute("aria-label") || "").trim().toUpperCase();
        return (
          boundaryRe.test(txt) &&
          !txt.includes("TẢI NỘI DUNG") &&
          !txt.includes("UPLOAD") &&
          !txt.includes("THÊM VÀO CÂU LỆNH") &&
          !txt.includes("ADD TO PROMPT")
        );
      });
      const nonImg = videoOnly
        ? candidates.filter((b) => {
            const txt = (b.innerText || b.getAttribute("aria-label") || "").trim().toUpperCase();
            return !txt.includes("HÌNH ẢNH") && !txt.includes("IMAGE");
          })
        : candidates;
      const pick = nonImg[0];
      if (pick) {
        pick.click();
        return true;
      }
      return false;
    }, { target: chipName, videoOnly: wantVideoOnly });
    if (clicked) break;
    await sleep(750);
  }

  if (!clicked) {
    await dismissOverlays(page);
    throw new Error(`Could not find ingredient chip '${chipName}' in .cdk-overlay-pane!`);
  }
  await sleep(400);
  await dismissOverlays(page);
}

function validateSavedMp4Integrity(mp4Path) {
  if (!fs.existsSync(mp4Path)) return "File does not exist after download";
  const st = fs.statSync(mp4Path);
  if (st.size < 450_000) {
    return `Downloaded video too small (${st.size} B < 450 KB — likely still image/thumbnail!)`;
  }
  const fd = fs.openSync(mp4Path, "r");
  const head = Buffer.alloc(32);
  fs.readSync(fd, head, 0, 32, 0);
  fs.closeSync(fd);
  if (head[0] === 0xff && head[1] === 0xd8 && head[2] === 0xff) {
    return "Downloaded file is a JPEG/MJPEG image, not an MP4 video!";
  }
  if (head[0] === 0x89 && head[1] === 0x50 && head[2] === 0x4e) {
    return "Downloaded file is a PNG image, not an MP4 video!";
  }
  if (head.subarray(4, 8).toString("ascii") !== "ftyp") {
    return `Downloaded file lacks valid ISO MP4 'ftyp' header (got ${head.subarray(4, 8).toString("hex")})`;
  }
  try {
    const sha = crypto.createHash("sha1").update(fs.readFileSync(mp4Path)).digest("hex");
    const parentDir = path.dirname(mp4Path);
    const selfBase = path.basename(mp4Path);
    for (const f of fs.readdirSync(parentDir)) {
      if (f === selfBase || !f.endsWith("_raw.mp4")) continue;
      const otherPath = path.join(parentDir, f);
      const otherSha = crypto.createHash("sha1").update(fs.readFileSync(otherPath)).digest("hex");
      if (otherSha === sha) {
        return `[DUPLICATE VIDEO GUARD] Downloaded MP4 matches existing ${f} (sha1=${sha.slice(0, 12)}) — refusing duplicate save!`;
      }
    }
  } catch {}
  return null;
}

async function waitForDownloadedMp4Fallback(dirs, dlStartMs, destFile) {
  const candidates = [];
  for (const dir of dirs.filter(Boolean)) {
    if (!fs.existsSync(dir)) continue;
    for (const f of fs.readdirSync(dir)) {
      if (!/\.mp4$/i.test(f) || f.endsWith(".crdownload") || f.endsWith(".tmp")) continue;
      const fp = path.join(dir, f);
      const st = fs.statSync(fp);
      if (st.mtimeMs >= dlStartMs - 3000 && st.size >= 450_000) {
        candidates.push({ fp, mtimeMs: st.mtimeMs, size: st.size });
      }
    }
  }
  if (candidates.length === 0) return false;
  candidates.sort((a, b) => b.mtimeMs - a.mtimeMs);
  const newest = candidates[0];
  await sleep(700);
  if (!fs.existsSync(newest.fp)) return false;
  const st2 = fs.statSync(newest.fp);
  if (st2.size !== newest.size) {
    await sleep(1200);
  }
  fs.copyFileSync(newest.fp, destFile);
  if (dirs[0] && newest.fp.startsWith(dirs[0])) {
    try { fs.unlinkSync(newest.fp); } catch {}
  }
  return true;
}

async function waitForDownloadedImageFallback(dirs, dlStartMs, destFile) {
  const candidates = [];
  for (const dir of dirs.filter(Boolean)) {
    if (!fs.existsSync(dir)) continue;
    for (const f of fs.readdirSync(dir)) {
      if (!/\.(png|jpe?g|webp)$/i.test(f) || f.endsWith(".crdownload") || f.endsWith(".tmp")) continue;
      const fp = path.join(dir, f);
      const st = fs.statSync(fp);
      if (st.mtimeMs >= dlStartMs - 3000 && st.size >= 150_000) {
        candidates.push({ fp, mtimeMs: st.mtimeMs, size: st.size });
      }
    }
  }
  if (candidates.length === 0) return false;
  candidates.sort((a, b) => b.mtimeMs - a.mtimeMs);
  const newest = candidates[0];
  await sleep(600);
  if (!fs.existsSync(newest.fp)) return false;
  const st2 = fs.statSync(newest.fp);
  if (st2.size !== newest.size) {
    await sleep(1000);
  }
  fs.copyFileSync(newest.fp, destFile);
  if (dirs[0] && newest.fp.startsWith(dirs[0])) {
    try { fs.unlinkSync(newest.fp); } catch {}
  }
  return true;
}

async function renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTo, destFile, phase, workerDlDir = null, optCfg = {}, jobMeta = {}) {
  // Hover the target card first so Flow reveals its own 'Tuỳ chọn khác'/'More options' button (prevents sibling-card fallback!)
  const clickCardMoreBtnDom = async () => {
    let hoverBox = null;
    if (newAsbSrc) {
      hoverBox = await page.evaluate((targetSrc) => {
        document.querySelectorAll('[data-flow-dl-target]').forEach((el) => el.removeAttribute("data-flow-dl-target"));
        const mediaEl =
          Array.from(document.querySelectorAll("video")).find((v) => (v.currentSrc || v.src || v.poster) === targetSrc) ||
          Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => i.src === targetSrc);
        if (!mediaEl) return null;
        let cur = mediaEl;
        for (let d = 0; d < 10 && cur; d++) {
          const allMore = cur.querySelectorAll?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]') || [];
          if (allMore.length > 1) break;
          if (allMore.length === 1) {
            cur.setAttribute("data-flow-dl-target", "1");
            break;
          }
          cur = cur.parentElement;
        }
        mediaEl.scrollIntoView({ block: "center", inline: "center" });
        const r = mediaEl.getBoundingClientRect();
        return r.width > 10 && r.height > 10 ? { cx: r.left + r.width / 2, cy: r.top + r.height / 2 } : null;
      }, newAsbSrc);
      if (hoverBox) {
        await page.mouse.move(hoverBox.cx, hoverBox.cy).catch(() => {});
        await sleep(350);
      }
    }
    return await page.evaluate(({ targetSrc, isVid, boxPt }) => {
      const cardHasVideoBadge = (el) => {
        if (!el) return false;
        if (el.querySelector("video")) return true;
        return Array.from(el.querySelectorAll("*")).some((n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle");
      };
      const findCardContainer = (el) => {
        let cur = el;
        for (let d = 0; d < 10 && cur; d++) {
          const allMore = cur.querySelectorAll?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]') || [];
          if (allMore.length > 1) return null;
          if (allMore.length === 1 && allMore[0].getBoundingClientRect().width > 4) {
            return { card: cur, btn: allMore[0] };
          }
          cur = cur.parentElement;
        }
        return null;
      };
      const tagged = document.querySelector('[data-flow-dl-target="1"]');
      if (tagged) {
        const btn = tagged.querySelector('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]');
        if (btn && btn.getBoundingClientRect().width > 4 && (!isVid || cardHasVideoBadge(tagged))) {
          btn.click();
          return true;
        }
      }
      if (targetSrc) {
        const mediaEl =
          Array.from(document.querySelectorAll("video")).find((v) => (v.currentSrc || v.src || v.poster) === targetSrc) ||
          Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => i.src === targetSrc);
        if (mediaEl) {
          const hit = findCardContainer(mediaEl);
          if (hit && (!isVid || cardHasVideoBadge(hit.card))) {
            hit.btn.click();
            return true;
          }
        }
      }
      if (boxPt) {
        const atPt = document.elementsFromPoint(boxPt.cx, boxPt.cy);
        for (const node of atPt) {
          const hit = findCardContainer(node);
          if (hit && (!isVid || cardHasVideoBadge(hit.card))) {
            hit.btn.click();
            return true;
          }
        }
      }
      if (isVid && targetSrc) {
        return false;
      }
      const moreBtns = Array.from(
        document.querySelectorAll('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]')
      ).filter((b) => b.getBoundingClientRect().width > 4 && b.getBoundingClientRect().y > 70);
      for (const b of moreBtns) {
        const hit = findCardContainer(b);
        if (!isVid || (hit && cardHasVideoBadge(hit.card))) {
          b.click();
          return true;
        }
      }
      return false;
    }, { targetSrc: newAsbSrc, isVid: phase === "videos", boxPt: hoverBox });
  };

  // 1. Rename Start-Frame card to `KF_<shotId>` ONLY if we find 'Tuỳ chọn khác'/'More options' strictly inside that card's own ancestor!
  if (renameTo) {
    await dismissOverlays(page);
    const clickedExactMore = await page.evaluate((targetSrc) => {
      if (!targetSrc) return false;
      const img = Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => i.src === targetSrc);
      if (!img) return false;
      let cur = img;
      for (let d = 0; d < 12 && cur; d++) {
        // Stop before hitting the multi-card grid container!
        if (cur.querySelectorAll?.('img[src*="/asb/"]').length > 1) break;
        const m = cur.querySelector?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]');
        if (m) {
          m.click();
          return true;
        }
        cur = cur.parentElement;
      }
      return false;
    }, newAsbSrc);

    if (clickedExactMore) {
      await sleep(450);
      const clickedRen = await page.evaluate(() => {
        const item = Array.from(document.querySelectorAll('[role="menuitem"]')).find((i) =>
          /Đổi tên|Rename/i.test(i.innerText || "")
        );
        if (item) {
          item.click();
          return true;
        }
        return false;
      });
      if (clickedRen) {
        await sleep(400);
        await page.keyboard.press("Control+A");
        await page.keyboard.type(renameTo);
        await page.keyboard.press("Enter");
        await sleep(650);
      }
      await dismissOverlays(page);
    }
  }

  fs.mkdirSync(path.dirname(destFile), { recursive: true });

  // 2A. For Phase 1 Images: prefer native 2K via `/asb/=s0` (if already >= 1400px wide),
  // otherwise use UI Download (`Tuỳ chọn khác -> Tải xuống -> 2K > Gốc > Original > 1K`, blocking paid 4K!)
  // and fall back cleanly to the fetched `/asb/=s0` buffer so a valid generated image is never lost!
  if (phase === "images" && newAsbSrc) {
    const imgDlOrder = Array.isArray(optCfg.image_download_resolution_order) && optCfg.image_download_resolution_order.length > 0
      ? optCfg.image_download_resolution_order
      : ["2K", "Gốc", "Original", "1K"];
    const forbidPaid = optCfg.forbid_paid_upscale !== false;
    const needs2K = Boolean(jobMeta?.isGridJob) || String(jobMeta?.targetDownloadResolution || "").toUpperCase() === "2K" || String(imgDlOrder[0] || "").toUpperCase() === "2K";

    let asbBuf = null;
    const b64 = await page.evaluate(async (rawUrl) => {
      const fullUrl = rawUrl.replace(/=s\d+[^/]*$/, "=s0");
      for (const u of fullUrl !== rawUrl ? [fullUrl, rawUrl] : [rawUrl]) {
        try {
          const res = await fetch(u, { credentials: "include" });
          if (res.ok) {
            const buf = new Uint8Array(await res.arrayBuffer());
            if (buf.length > 200_000) {
              let bin = "";
              const chunk = 0x8000;
              for (let i = 0; i < buf.length; i += chunk) {
                bin += String.fromCharCode.apply(null, buf.subarray(i, i + chunk));
              }
              return btoa(bin);
            }
          }
        } catch {}
      }
      return null;
    }, newAsbSrc);
    if (b64) {
      asbBuf = Buffer.from(b64, "base64");
      const dims = readPngDimensions(asbBuf);
      // Fast path: if direct `/asb/=s0` is already 2K (>=1400px wide or >=2400px tall) OR 2K isn't required, save immediately!
      if (!needs2K || (dims && (dims.width >= 1400 || dims.height >= 2400))) {
        fs.writeFileSync(destFile, asbBuf);
        const mapPath = path.join(path.dirname(destFile), "flow_image_asb_map.json");
        const curMap = fs.existsSync(mapPath) ? JSON.parse(fs.readFileSync(mapPath, "utf8")) : {};
        curMap[path.basename(destFile)] = newAsbSrc;
        fs.writeFileSync(mapPath, JSON.stringify(curMap, null, 2));
        return;
      }
    }

    // Try UI menu Download (`Tuỳ chọn khác` -> `Tải xuống` -> highest FREE image res: `2K` -> `Gốc` -> `1K`, blocking paid 4K!)
    const searchDirs = [workerDlDir, path.join(os.homedir(), "Downloads")];
    for (let attempt = 1; attempt <= 3; attempt++) {
      if (workerDlDir && fs.existsSync(workerDlDir)) {
        for (const f of fs.readdirSync(workerDlDir)) {
          try { fs.unlinkSync(path.join(workerDlDir, f)); } catch {}
        }
      }
      const dlStartMs = Date.now();
      try {
        await dismissOverlays(page);
        const opened = await clickCardMoreBtnDom();
        if (!opened) throw new Error("Could not open 'Tuỳ chọn khác' on image card");
        await sleep(500);
        const dlBox = await page.evaluate(() => {
          const dl = Array.from(document.querySelectorAll('[role="menuitem"], [role="menu"] button')).find((i) =>
            /Tải xuống|Download/i.test(i.innerText || "")
          );
          if (!dl) return null;
          const r = dl.getBoundingClientRect();
          return r.width > 10 ? { cx: r.left + r.width / 2, cy: r.top + r.height / 2 } : null;
        });
        if (!dlBox) throw new Error("Could not find 'Tải xuống'/'Download' menuitem");
        const dlPromise = page.waitForEvent("download", { timeout: 75000 }).catch(() => null);
        await page.mouse.move(dlBox.cx, dlBox.cy);
        await sleep(350);
        await page.mouse.click(dlBox.cx, dlBox.cy);
        await sleep(550);
        const subItems = await page.evaluate(() => {
          return Array.from(document.querySelectorAll('[role="menuitem"], [role="menu"] button, .cdk-overlay-pane button'))
            .map((el) => {
              const r = el.getBoundingClientRect();
              const disabled = el.hasAttribute("disabled") || el.getAttribute("aria-disabled") === "true";
              return {
                text: (el.innerText || "").trim().replace(/\s+/g, " "),
                cx: r.left + r.width / 2,
                cy: r.top + r.height / 2,
                w: r.width,
                disabled,
              };
            })
            .filter((x) => x.w > 10 && x.text && !/^(Tải xuống|Download|Đổi tên|Rename|Xóa|Delete|Đóng|Close)$/i.test(x.text));
        });
        const imgChoiceItems = subItems.filter((x) => /\b([124]K|Gốc|Original)\b/i.test(x.text));
        const { chosen, skippedPaid } = selectBestFreeImageDownloadOption(
          imgChoiceItems.length > 0 ? imgChoiceItems : [],
          imgDlOrder,
          forbidPaid
        );
        if (skippedPaid.length > 0) {
          console.log(`    🛡 Blocked paid image upscale option(s): ${skippedPaid.join(" | ")}`);
        }
        if (chosen) {
          console.log(`    ⬇ Chosen FREE image download: '${chosen.text}'`);
          await page.mouse.click(chosen.cx, chosen.cy);
        }
        let savedOk = false;
        let stopPoll = false;
        const pollDiskPromise = (async () => {
          for (let w = 0; w < 55 && !stopPoll; w++) {
            const ok = await waitForDownloadedImageFallback(searchDirs, dlStartMs, destFile);
            if (ok) return { kind: "disk" };
            await sleep(1000);
          }
          return { kind: "timeout" };
        })();
        const eventDlPromise = dlPromise.then(async (dl) => {
          if (!dl) return { kind: "null" };
          try {
            await dl.saveAs(destFile);
            if (fs.existsSync(destFile) && fs.statSync(destFile).size > 150_000) {
              return { kind: "event" };
            }
          } catch {}
          return { kind: "event_err" };
        });
        const firstRes = await Promise.race([
          pollDiskPromise,
          eventDlPromise.then((r) => (r.kind === "event" ? r : sleep(55000).then(() => ({ kind: "timeout" })))),
        ]);
        stopPoll = true;
        if (firstRes.kind === "disk" || firstRes.kind === "event") {
          savedOk = fs.existsSync(destFile) && fs.statSync(destFile).size > 150_000;
        }
        if (!savedOk) {
          savedOk = await waitForDownloadedImageFallback(searchDirs, dlStartMs, destFile);
        }
        if (savedOk) {
          const mapPath = path.join(path.dirname(destFile), "flow_image_asb_map.json");
          const curMap = fs.existsSync(mapPath) ? JSON.parse(fs.readFileSync(mapPath, "utf8")) : {};
          curMap[path.basename(destFile)] = newAsbSrc;
          fs.writeFileSync(mapPath, JSON.stringify(curMap, null, 2));
          await dismissOverlays(page);
          return;
        }
      } catch (e) {
        await dismissOverlays(page);
        await sleep(1000);
      }
    }
    if (asbBuf && asbBuf.length > 200_000) {
      console.warn(`    ⚠ UI 2K download unavailable for ${path.basename(destFile)} — falling back cleanly to fetched /asb/=s0 image.`);
      fs.writeFileSync(destFile, asbBuf);
      const mapPath = path.join(path.dirname(destFile), "flow_image_asb_map.json");
      const curMap = fs.existsSync(mapPath) ? JSON.parse(fs.readFileSync(mapPath, "utf8")) : {};
      curMap[path.basename(destFile)] = newAsbSrc;
      fs.writeFileSync(mapPath, JSON.stringify(curMap, null, 2));
      return;
    }
    throw new Error(`Failed full-res image download for ${destFile} after 3 attempts`);
  }

  // 2B. For Phase 2 Videos: download via exact video card 'Tuỳ chọn khác' -> 'Tải xuống' -> highest FREE resolution (1080p -> 720p -> Original -> 360p)
  let lastDlErr = null;
  const searchDirs = [workerDlDir, path.join(os.homedir(), "Downloads")];
  const dlOrder = Array.isArray(optCfg.video_download_resolution_order) && optCfg.video_download_resolution_order.length > 0
    ? optCfg.video_download_resolution_order
    : ["1080p", "720p", "Gốc", "Original", "360p"];
  const forbidPaid = optCfg.forbid_paid_upscale !== false;
  const dlTimeoutMs = Math.max(45000, Number(optCfg.video_upscale_download_timeout_ms || 150000));

  for (let attempt = 1; attempt <= 3; attempt++) {
    if (workerDlDir && fs.existsSync(workerDlDir)) {
      for (const f of fs.readdirSync(workerDlDir)) {
        try { fs.unlinkSync(path.join(workerDlDir, f)); } catch {}
      }
    }
    const dlStartMs = Date.now();
    const dlPromise = page.waitForEvent("download", { timeout: dlTimeoutMs }).catch(() => null);
    try {
      await dismissOverlays(page);
      await page.evaluate(() => window.scrollTo(0, 0));
      await sleep(450);
      const opened = await clickCardMoreBtnDom();
      if (!opened) throw new Error("Could not locate 'Tuỳ chọn khác' button on generated video card");
      await sleep(500);

      const dlBox = await page.evaluate(() => {
        const dl = Array.from(document.querySelectorAll('[role="menuitem"], [role="menu"] button')).find((i) =>
          /Tải xuống|Download/i.test(i.innerText || "")
        );
        if (!dl) return null;
        const r = dl.getBoundingClientRect();
        return r.width > 10 ? { cx: r.left + r.width / 2, cy: r.top + r.height / 2 } : null;
      });
      if (!dlBox) throw new Error("Could not find 'Tải xuống'/'Download' menuitem");
      await page.mouse.move(dlBox.cx, dlBox.cy);
      await sleep(300);
      await page.mouse.click(dlBox.cx, dlBox.cy);
      await sleep(600);

      const subItems = await page.evaluate(() => {
        return Array.from(document.querySelectorAll('[role="menuitem"], [role="menu"] button, .cdk-overlay-pane button'))
          .map((el) => {
            const r = el.getBoundingClientRect();
            const disabled = el.hasAttribute("disabled") || el.getAttribute("aria-disabled") === "true";
            return {
              text: (el.innerText || "").trim().replace(/\s+/g, " "),
              cx: r.left + r.width / 2,
              cy: r.top + r.height / 2,
              w: r.width,
              disabled,
            };
          })
          .filter((x) => x.w > 10 && x.text && !/^(Tải xuống|Download|Đổi tên|Rename|Xóa|Delete)$/i.test(x.text));
      });

      const { chosen, skippedPaid } = selectBestFreeDownloadOption(subItems, dlOrder, forbidPaid);
      if (skippedPaid.length > 0) {
        console.log(`    🛡 Blocked paid upscale option(s): ${skippedPaid.join(" | ")}`);
      }
      if (chosen) {
        console.log(`    ⬇ Chosen FREE download: '${chosen.text}' (waiting up to ${Math.round(dlTimeoutMs / 1000)}s for server upscale)...`);
        await page.mouse.click(chosen.cx, chosen.cy);
      } else if (subItems.length > 0) {
        throw new Error(`No FREE download option available (options seen: ${subItems.map((i) => i.text).join(", ")})`);
      }

      const download = await dlPromise;
      let savedOk = false;
      if (download) {
        try {
          await download.saveAs(destFile);
          savedOk = fs.existsSync(destFile);
        } catch {
          savedOk = false;
        }
      }
      if (!savedOk) {
        for (let w = 0; w < 30 && !savedOk; w++) {
          savedOk = await waitForDownloadedMp4Fallback(searchDirs, dlStartMs, destFile);
          if (!savedOk) await sleep(1000);
        }
      }
      if (!savedOk) {
        throw new Error("Download did not produce an MP4 via Playwright or CDP folder fallback");
      }
      const badReason = validateSavedMp4Integrity(destFile);
      if (badReason) {
        try { fs.unlinkSync(destFile); } catch {}
        throw new Error(badReason);
      }
      await dismissOverlays(page);
      return;
    } catch (err) {
      lastDlErr = err;
      console.warn(`    ⚠ Download attempt ${attempt}/3 warning: ${err.message || err}`);
      await dismissOverlays(page);
      await sleep(1200);
    }
  }
  throw lastDlErr || new Error(`Failed downloading ${destFile} after 3 attempts`);
}

async function executeShotOnPage(page, job, phase, destFile, aspectRatio, optCfg = {}, workerDlDir = null) {
  await checkAntiBotOrRateLimit(page);
  assertPreFlightCreditShield(job, phase, optCfg);
  const useFramesMode = phase === "videos" && (Boolean(job.useFramesMode) || (job.chips || []).length === 1);
  await configureFlowSettings(page, phase, aspectRatio, job.durationBucketSec || 6, useFramesMode, optCfg);
  await clearComposer(page);

  // Attach each required chip cleanly (in Frames mode, attach the single KF_* chip via the `Bắt đầu`/`Start` slot and verify attachment!)
  for (const chip of job.chips || []) {
    await attachIngredientChip(page, chip, useFramesMode);
  }
  if (useFramesMode && (job.chips || []).length > 0) {
    const verifyStartAttached = async () =>
      page.evaluate(() => {
        const btns = Array.from(document.querySelectorAll("button")).filter((b) => {
          const r = b.getBoundingClientRect();
          const t = (b.innerText || "").trim();
          return r.width > 10 && r.y > window.innerHeight * 0.45 && (t === "Bắt đầu" || t === "Start" || /^Bắt đầu$/i.test(t));
        });
        // Attached start-frame replaces bare "Bắt đầu" text pill with a thumbnail slot containing an <img>
        if (btns.length === 0) return true;
        return btns.some((b) => Boolean(b.querySelector("img")));
      });
    if (!(await verifyStartAttached())) {
      console.warn(`  ↻ [${job.shotId}] Start-frame slot still empty after attach — retrying Start-frame bind once...`);
      await attachIngredientChip(page, job.chips[0], true);
      await sleep(800);
      if (!(await verifyStartAttached())) {
        throw new Error(`Start-frame KF chip '${job.chips[0]}' failed to dock in Frames slot — aborting to protect credits!`);
      }
    }
  }

  // Enter prompt into ProseMirror editor (VI or EN)
  const editor = page.locator(EDITOR_SEL).first();
  await editor.click({ timeout: 4000 });
  await editor.fill(job.prompt).catch(async () => {
    await page.evaluate((txt) => {
      const ed =
        document.querySelector('div[aria-label="Bạn muốn tạo những gì?"]') ||
        document.querySelector('div[aria-label="What do you want to create?"]') ||
        document.querySelector('div.ProseMirror[contenteditable="true"]');
      if (ed) {
        ed.focus();
        document.execCommand("insertText", false, txt);
      }
    }, job.prompt);
  });
  await sleep(2500);

  // Move mouse away from grid & force scroll to top AFTER chip upload+attach & prompt entry so hover doesn't swap cards!
  await page.mouse.move(8, 8).catch(() => {});
  await sleep(450);
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    document.querySelectorAll("*").forEach((el) => {
      if (el.scrollTop > 0) el.scrollTop = 0;
    });
  });
  await sleep(400);

  // Snapshot ALL matching media URLs + portrait video card count right BEFORE clicking Generate
  const baseSnapshot = await page.evaluate((isVid) => {
    if (!isVid) {
      return {
        urls: Array.from(document.querySelectorAll('img[src*="/asb/"]')).map((i) => i.src).filter(Boolean),
        portraitVideoCount: 0,
      };
    }
    const urls = [];
    for (const v of document.querySelectorAll("video")) {
      const s = v.currentSrc || v.src || v.poster || "";
      if (s) urls.push(s);
    }
    const playBadges = Array.from(document.querySelectorAll("*")).filter(
      (n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle"
    );
    let portraitVideoCount = 0;
    for (const badge of playBadges) {
      let cur = badge;
      let matchedCard = null;
      for (let d = 0; d < 10 && cur; d++) {
        const m = cur.querySelectorAll?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]')?.length || 0;
        if (m > 1) break;
        const img = cur.querySelector('img[src*="/asb/"]');
        const vid = cur.querySelector("video");
        if (img?.src) urls.push(img.src);
        if (vid) {
          const vs = vid.currentSrc || vid.src || vid.poster || "";
          if (vs) urls.push(vs);
        }
        if (m === 1 || img || vid) matchedCard = cur;
        if (m === 1) break;
        cur = cur.parentElement;
      }
      if (matchedCard && !(matchedCard.innerText || "").includes("VOICE_")) {
        const mr = (matchedCard.querySelector("video") || matchedCard.querySelector('img[src*="/asb/"]') || matchedCard).getBoundingClientRect();
        if (mr.height > mr.width * 1.1) portraitVideoCount++;
      }
    }
    return { urls, portraitVideoCount };
  }, phase === "videos");
  const prevAsbUrls = new Set(baseSnapshot.urls);
  const prevPortraitVideoCount = baseSnapshot.portraitVideoCount || 0;
  const prevRejectCount = await page.evaluate(() => {
    const txt = document.body?.innerText || "";
    return (txt.match(/Không thành công|violate our policies|vi phạm các chính sách|generating speech for people in uploaded videos|tạo lời nói cho mọi người trong video/gi) || []).length;
  });

  // Guard before clicking Generate: check visible low-credit (<15) or disabled generate button
  const genGuard = await page.evaluate(() => {
    const txt = document.body?.innerText || "";
    const m = txt.match(/\b([0-9]|1[0-4])\s+(google flow credits|tín dụng google flow)/i);
    if (m) return `Low credits detected (${m[0]})`;
    return null;
  });
  if (genGuard) {
    throw new Error(`[GUARDRAIL STOP] ${genGuard}`);
  }

  // Click Generate (`Bắt đầu tạo` or `Start generation`)
  const genBtn = page.locator(GEN_BTN_SEL).first();
  await genBtn.click({ timeout: 5000 });
  console.log(`  ⏳ [${job.shotId}] Submitted (${phase}) chips=${JSON.stringify(job.chips)}`);

  // Verify submission actually cleared the composer (if still populated after 2.5s, re-click once cleanly)
  await sleep(2500);
  const stillUnsent = await page.evaluate(() => {
    const ed =
      document.querySelector('div[aria-label="Bạn muốn tạo những gì?"]') ||
      document.querySelector('div[aria-label="What do you want to create?"]') ||
      document.querySelector('div.ProseMirror[contenteditable="true"]');
    return (ed?.innerText || "").trim().length > 40;
  });
  if (stillUnsent) {
    await dismissOverlays(page);
    await genBtn.click({ timeout: 5000 }).catch(() => {});
    console.log(`  ↻ [${job.shotId}] Re-clicked Generate (composer had not cleared yet).`);
  }
  await sleep(phase === "videos" ? 15000 : 3000);

  // Poll DOM cleanly (0 screenshots, 0 LLM tokens) until a NEW loaded card appears (video-only in videos mode!)
  const timeoutMs = phase === "images" ? 150000 : 300000;
  const t0 = Date.now();
  let newAsbSrc = null;

  while (Date.now() - t0 < timeoutMs) {
    await sleep(3000);
    await checkAntiBotOrRateLimit(page);
    const pollState = await page.evaluate(
      ({ knownList, baseRejects, basePortraitCount, isVid, isPortrait }) => {
        window.scrollTo(0, 0);
        const known = new Set(knownList);
        if (isVid) {
          const isVoiceCard = (node) => {
            if (!node || node.closest?.(".cdk-overlay-pane") || node.closest?.("form")) return true;
            const r = node.getBoundingClientRect();
            if (isPortrait && r.width > 10 && r.height > 10 && r.width > r.height * 1.15) return true;
            let cur = node;
            for (let d = 0; d < 6 && cur; d++) {
              if ((cur.innerText || "").includes("VOICE_")) return true;
              if (cur.querySelectorAll?.('img[src*="/asb/"], video').length > 1) break;
              cur = cur.parentElement;
            }
            return false;
          };
          const playBadgesAll = Array.from(document.querySelectorAll("*")).filter(
            (n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle"
          );
          let curPortraitCount = 0;
          for (const badge of playBadgesAll) {
            let cur = badge;
            let card = null;
            for (let d = 0; d < 10 && cur; d++) {
              const m = cur.querySelectorAll?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]')?.length || 0;
              if (m > 1) break;
              if (m === 1) { card = cur; break; }
              cur = cur.parentElement;
            }
            if (!card || (card.innerText || "").includes("VOICE_")) continue;
            const mr = (card.querySelector("video") || card.querySelector('img[src*="/asb/"]') || card).getBoundingClientRect();
            if (mr.height > mr.width * 1.1) curPortraitCount++;
          }
          const acceptRect = (rect) => curPortraitCount > basePortraitCount || (rect && rect.top < 320);

          const vids = Array.from(document.querySelectorAll("video"));
          for (const v of vids) {
            if (isVoiceCard(v)) continue;
            const src = v.currentSrc || v.src || v.poster || "";
            if (src && !known.has(src) && acceptRect(v.getBoundingClientRect())) {
              return { foundSrc: src, rejected: false };
            }
          }
          for (const badge of playBadgesAll) {
            let cur = badge;
            for (let d = 0; d < 8 && cur; d++) {
              if (cur.querySelectorAll('img[src*="/asb/"]').length > 1) break;
              const img = cur.querySelector('img[src*="/asb/"]');
              if (img && img.src && !known.has(img.src) && img.complete && img.naturalWidth > 140 && !isVoiceCard(img) && acceptRect(img.getBoundingClientRect())) {
                return { foundSrc: img.src, rejected: false };
              }
              cur = cur.parentElement;
            }
          }
        } else {
          const imgs = Array.from(document.querySelectorAll('img[src*="/asb/"]')).slice(0, 24);
          for (const img of imgs) {
            if (img.closest(".cdk-overlay-pane") || img.closest("form")) continue;
            const r = img.getBoundingClientRect();
            if (r.height < 110) continue;
            if (isPortrait && r.width > r.height * 1.15) continue;
            if (!known.has(img.src) && img.complete && img.naturalWidth > 180) {
              return { foundSrc: img.src, rejected: false };
            }
          }
        }
        const txt = document.body?.innerText || "";
        const rejNow = (txt.match(/Không thành công|violate our policies|vi phạm các chính sách|generating speech for people in uploaded videos|tạo lời nói cho mọi người trong video/gi) || []).length;
        if (rejNow > baseRejects) {
          return { foundSrc: null, rejected: true };
        }
        return { foundSrc: null, rejected: false };
      },
      { knownList: Array.from(prevAsbUrls), baseRejects: prevRejectCount, basePortraitCount: prevPortraitVideoCount, isVid: phase === "videos", isPortrait: aspectRatio === "9:16" }
    );

    if (pollState.rejected) {
      throw new Error(`[POLICY REJECT] [${job.shotId}] Google Flow rejected prompt (0 credits charged) — sanitize sensitive words!`);
    }
    if (pollState.foundSrc) {
      if (phase === "images") {
        // Verify candidate card is an AI-generated result (has Reuse prompt / Share menuitem), NOT a newly mounted uploaded REF_*/KF_* asset!
        await dismissOverlays(page);
        const menuCheck = await page.evaluate(async (targetSrc) => {
          const img = Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => i.src === targetSrc);
          if (!img) return { checked: false };
          img.scrollIntoView({ block: "center", inline: "center" });
          const r = img.getBoundingClientRect();
          return { checked: true, cx: r.left + r.width / 2, cy: r.top + r.height / 2 };
        }, pollState.foundSrc);
        if (menuCheck?.checked) {
          await page.mouse.move(menuCheck.cx, menuCheck.cy).catch(() => {});
          await sleep(300);
          const openedMenu = await page.evaluate((targetSrc) => {
            const img = Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => i.src === targetSrc);
            let cur = img;
            for (let d = 0; d < 10 && cur; d++) {
              const allM = cur.querySelectorAll?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]') || [];
              if (allM.length > 1) break;
              if (allM.length === 1 && allM[0].getBoundingClientRect().width > 4) {
                allM[0].click();
                return true;
              }
              cur = cur.parentElement;
            }
            return false;
          }, pollState.foundSrc);
          if (openedMenu) {
            await sleep(350);
            const hasReuseOrShare = await page.evaluate(() => {
              const items = Array.from(document.querySelectorAll('[role="menuitem"]')).map((e) => (e.innerText || "").trim());
              return {
                count: items.length,
                isGenerated: items.some((t) => /Sử dụng lại câu lệnh|Reuse prompt|Chia sẻ|Share|Gắn cờ|Flag/i.test(t)),
              };
            });
            await dismissOverlays(page);
            if (hasReuseOrShare.count >= 4 && !hasReuseOrShare.isGenerated) {
              console.log(`  ⏭ [${job.shotId}] Ignoring uploaded asset card mounted in gallery (no Reuse prompt menu) — still waiting for generated image...`);
              prevAsbUrls.add(pollState.foundSrc);
              continue;
            }
          }
        }
      }
      newAsbSrc = pollState.foundSrc;
      await sleep(1000);
      break;
    }
  }

  if (!newAsbSrc) {
    const diag = await page.evaluate(() => ({
      setBtn: document.querySelector('button[aria-label="Điều kiện kích hoạt cài đặt"]')?.innerText?.trim(),
      edLen: (document.querySelector('div[aria-label="Bạn muốn tạo những gì?"]')?.innerText || "").trim().length,
      alerts: Array.from(document.querySelectorAll('[role="alert"], .mat-mdc-snack-bar-label')).map((e) => e.innerText.trim()).filter(Boolean),
    })).catch(() => ({}));
    throw new Error(`[${job.shotId}] Timed out after ${timeoutMs / 1000}s waiting for new /asb/ card on Google Flow. diag=${JSON.stringify(diag)}`);
  }

  const renameTarget = phase === "images" ? job.outputKeyframeName || (job.isGridJob ? job.gridId : `KF_${job.shotId}`) : null;
  await renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTarget, destFile, phase, workerDlDir, optCfg, job);
  const sizeKb = Math.round(fs.statSync(destFile).size / 1024);
  console.log(`  ✔ [${job.shotId}] Saved (${sizeKb} KB) -> ${path.relative(WORKSPACE_ROOT, destFile)}`);
}

async function main() {
  const cli = parseArgs();
  const studioCfg = JSON.parse(fs.readFileSync(path.join(WORKSPACE_ROOT, "config", "studio.config.json"), "utf8"));
  const seriesSlug = cli.series || studioCfg.active_series;
  const seriesDir = path.join(WORKSPACE_ROOT, "series", seriesSlug);
  const epDir = path.join(seriesDir, "episodes", cli.episode);
  const manifestPath = path.join(epDir, "flow_batches", "flow_zero_token_manifest.json");

  if (!fs.existsSync(manifestPath)) {
    console.error(`✘ Manifest not found at ${manifestPath}. Run export_flow_dom_macros.py first.`);
    process.exit(1);
  }

  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  let effectiveGridMode = "n/a";
  let jobs;
  if (cli.phase === "images") {
    const resolved = resolvePhase1ImageJobs(manifest, cli, studioCfg);
    effectiveGridMode = resolved.effectiveGridMode;
    jobs = resolved.jobs;
  } else {
    jobs = manifest.phase2_video_jobs;
    if (cli.onlyShots) {
      jobs = jobs.filter((j) => cli.onlyShots.has(j.shotId));
    }
  }

  const flowOpts = studioCfg.providers.video_image.options["google-flow-cdp"];
  const baseDlOrder = Array.isArray(flowOpts.video_download_resolution_order)
    ? flowOpts.video_download_resolution_order
    : ["1080p", "720p", "Gốc", "Original", "360p"];
  const dlOrder = cli.dlRes
    ? [cli.dlRes, ...baseDlOrder.filter((r) => String(r).toLowerCase() !== cli.dlRes)]
    : baseDlOrder;
  const imgDlOrder = Array.isArray(flowOpts.image_download_resolution_order)
    ? flowOpts.image_download_resolution_order
    : ["2K", "Gốc", "Original", "1K"];
  const optCfg = {
    ...(studioCfg.omni_credit_optimizer || {}),
    keyframe_model: cli.imageModel || flowOpts.keyframe_model || "nano-banana-pro",
    keyframe_model_fallback: flowOpts.keyframe_model_fallback || "nano-banana-pro",
    image_download_resolution_order: imgDlOrder,
    video_generation_resolution: cli.genRes || flowOpts.video_generation_resolution || "360p",
    video_download_resolution_order: dlOrder,
    forbid_paid_upscale: flowOpts.forbid_paid_upscale !== false && (studioCfg.omni_credit_optimizer?.forbid_paid_upscale !== false),
    prefer_omni_for_360p_silent: flowOpts.prefer_omni_for_360p_silent !== false,
    video_upscale_download_timeout_ms: Number(flowOpts.video_upscale_download_timeout_ms || 150000),
  };
  const cdpUrl = process.env.FLOW_CDP_URL || flowOpts.cdp_url || "http://127.0.0.1:9222";
  const projectUrl = cli.projectUrl || process.env.FLOW_PROJECT_URL || flowOpts.default_project_url || flowOpts.flow_url;
  const aspectRatio = flowOpts.aspect_ratio || "9:16";

  // Apply 04c Omni Credit Optimizer: filter 0-credit Motion-Still & Cached-Reuse jobs before uploading or rendering!
  const skippedZeroCredit = [];
  const activeJobs = [];
  for (const job of jobs) {
    if (cli.phase === "videos" && job.skipFlowVideo && !cli.force) {
      skippedZeroCredit.push(job);
      continue;
    }
    if (cli.phase === "images" && job.skip_due_to_cached_reuse && !cli.force) {
      skippedZeroCredit.push(job);
      continue;
    }
    activeJobs.push(prepareJobForVideoMode(job, cli.phase, cli.videoMode));
  }

  const configuredPoolAll = (flowOpts.flow_account_pool || []).filter((a) => a.enabled !== false);
  const proPool = configuredPoolAll.filter((a) => (a.tier || "").toLowerCase() === "pro");
  const ultraPool = configuredPoolAll.filter((a) => (a.tier || "").toLowerCase() === "ultra");
  const isProDraftMode = cli.phase === "videos" && cli.accountTier === "pro-draft";
  const requireDraftGate =
    cli.phase === "videos" &&
    !isProDraftMode &&
    (cli.accountTier === "ultra-final" ||
      (cli.accountTier === "auto" && optCfg.pro_draft_before_ultra_master !== false));

  let selectedTierPool = configuredPoolAll;
  if (cli.accountTier === "pro-only" || isProDraftMode) {
    selectedTierPool = proPool.length > 0 ? proPool : configuredPoolAll;
  } else if (cli.accountTier === "ultra-final" || cli.accountTier === "ultra-only" || cli.accountTier === "auto") {
    // Ultra acc1 guarantees 0 `✦` / `AI` watermarks on BOTH Phase 1 final keyframes and Phase 2 final videos!
    selectedTierPool = ultraPool.length > 0 ? ultraPool : configuredPoolAll;
  }

  if (cli.dryCheck) {
    for (const j of activeJobs) {
      assertPreFlightCreditShield(j, cli.phase, optCfg);
    }
    const rep = manifest.credit_budget_report || {};
    const draftFlagPath = path.join(epDir, ".harness", "PRO_DRAFT_APPROVED.flag");
    const activeDlPreview =
      cli.phase === "images"
        ? (optCfg.image_download_resolution_order || []).slice(0, 2).join(">")
        : (optCfg.video_download_resolution_order || []).slice(0, 2).join(">");
    console.log(
      `✔ Zero-Token CDP & 04c Credit Shield Verified: Phase='${cli.phase}'${cli.phase === "images" ? ` | GridMode='${effectiveGridMode}'` : ""} | AccountTier='${cli.accountTier}' | ActiveFlowJobs=${activeJobs.length}/${jobs.length} | Skipped0Credit=${skippedZeroCredit.length} | Aspect=${aspectRatio} | GenRes=${optCfg.video_generation_resolution} | DlOrder=${activeDlPreview} | FreeUpscaleOnly=${optCfg.forbid_paid_upscale !== false} | RequestedWorkers=${cli.workers} (TierPool=${selectedTierPool.map((a) => `${a.id}:${a.tier || "default"}`).join(",")})`
    );
    if (cli.phase === "images") {
      const gridJobsNow = activeJobs.filter((j) => j.isGridJob);
      const soloJobsNow = activeJobs.filter((j) => !j.isGridJob);
      const coveredShots = gridJobsNow.reduce((acc, j) => acc + (j.shotIds?.length || 0), 0);
      const totalEpShots = manifest.total_shots || (manifest.phase1_image_jobs || []).length || activeJobs.length;
      const p1RedPct = totalEpShots > 0 ? Math.round((1 - activeJobs.length / totalEpShots) * 1000) / 10 : 0;
      console.log(
        `  🧩 Phase 1 Grid Plan: ${gridJobsNow.length} Grid(s) (${coveredShots} shots) + ${soloJobsNow.length} Solo 2K = ${activeJobs.length}/${totalEpShots} image calls (${p1RedPct}% reduction)`
      );
      if (gridJobsNow.length > 0) {
        console.log(
          `  📦 Grids: ${gridJobsNow.map((g) => `${g.gridId}[${g.layout}:${(g.shotIds || []).length}sh,${(g.chips || []).length}ch]`).join(" | ")}`
        );
      }
      if (soloJobsNow.length > 0 && gridJobsNow.length > 0) {
        console.log(
          `  🎯 Solo 2K Exceptions: ${soloJobsNow.map((s) => `${s.shotId}(${s.soloReason || "solo"})`).join(", ")}`
        );
      }
    }
    if (requireDraftGate && !cli.skipProDraftGate) {
      console.log(
        `  🛡 Pro-Draft Gate Status: ${fs.existsSync(draftFlagPath) ? "APPROVED (ready for clean Ultra Final render)" : "LOCKED (run '--phase videos --account-tier pro-draft' + 'verify_perceptual_and_master_qc.py --mode approve-draft' first, or pass '--skip-pro-draft-gate')"}`
      );
    }
    if (cli.workers > 1 && selectedTierPool.length > 0) {
      console.log(
        `  👥 Account Pool: ${selectedTierPool.slice(0, cli.workers).map((a) => `${a.id}[${a.tier || "std"}](${a.cdp_url}, project=${a.project_url ? "SET" : "AUTO-DETECT"})`).join(" | ")}`
      );
    }
    if (cli.phase === "videos" && rep.tier_breakdown) {
      console.log(
        `  💰 Credit Budget: OMNI_FLASH_DIALOGUE=${rep.tier_breakdown.OMNI_FLASH_DIALOGUE || 0} | VEO_FAST_SILENT=${rep.tier_breakdown.VEO_FAST_SILENT || 0} | REMOTION_MOTION_STILL_0CREDIT=${rep.tier_breakdown.REMOTION_MOTION_STILL_0CREDIT || 0} | REUSE_CACHED_VIDEO_0CREDIT=${rep.tier_breakdown.REUSE_CACHED_VIDEO_0CREDIT || 0} (Est. Savings ~${rep.weighted_credit_savings_pct || 0}%)`
      );
      if (skippedZeroCredit.length > 0) {
        console.log(`  ⏭ 0-Credit Skipped Shots: ${skippedZeroCredit.map((j) => `${j.shotId}[${j.videoRenderTier}]`).join(", ")}`);
      }
      const durDist = activeJobs.reduce((acc, j) => {
        const k = `${j.durationBucketSec || 6}s`;
        acc[k] = (acc[k] || 0) + 1;
        return acc;
      }, {});
      console.log(`  ⏱ Min-Safe Duration Buckets: ${JSON.stringify(durDist)} | Pre-Flight Prompt Firewall: PASS`);
    }
    return;
  }

  if (cli.phase === "videos" && !fs.existsSync(path.join(epDir, ".harness", "IMAGES_APPROVED.flag"))) {
    console.error(
      "✘ [MANDATORY 2-PHASE GATE] Phase 1 Start-Frame images have not been approved yet!\n" +
      `  1. Review series/${seriesSlug}/episodes/${cli.episode}/dist/contact_sheet_phase1.html\n` +
      `  2. Approve via: New-Item -ItemType File series/${seriesSlug}/episodes/${cli.episode}/.harness/IMAGES_APPROVED.flag`
    );
    process.exit(2);
  }

  const proDraftFlagPath = path.join(epDir, ".harness", "PRO_DRAFT_APPROVED.flag");
  if (requireDraftGate && !cli.skipProDraftGate && !fs.existsSync(proDraftFlagPath)) {
    console.error(
      "✘ [ULTRA CREDIT PROTECTION GATE] Pro-Draft video QC has not been approved yet!\n" +
      `  Render & QC on Pro accounts first to avoid wasting Ultra credits:\n` +
      `  1. node scripts/flow_browser_zero_token.mjs --episode ${cli.episode} --phase videos --account-tier pro-draft --workers 2\n` +
      `  2. uv run python scripts/verify_perceptual_and_master_qc.py --episode ${cli.episode} --mode approve-draft\n` +
      `  (Or pass --skip-pro-draft-gate if explicitly overriding on a small surgical re-roll.)`
    );
    process.exit(3);
  }

  if (skippedZeroCredit.length > 0) {
    console.log(
      `💰 [04c CREDIT OPTIMIZER] Skipping ${skippedZeroCredit.length} 0-credit shot(s): ${skippedZeroCredit
        .map((j) => `${j.shotId}(${j.videoRenderTier})`)
        .join(", ")}`
    );
  }

  const ext = cli.phase === "images" ? "_start.png" : "_raw.mp4";
  const outputSubdir = isProDraftMode ? "renders_draft" : "renders";
  fs.mkdirSync(path.join(epDir, outputSubdir), { recursive: true });
  if (cli.phase === "images") {
    fs.mkdirSync(path.join(epDir, "renders", "grids"), { recursive: true });
  }
  const pendingJobs = [];
  const cachedGridsToSlice = [];
  for (let i = 0; i < activeJobs.length; i++) {
    const job = activeJobs[i];
    if (cli.phase === "images" && job.isGridJob) {
      const destFile = path.join(epDir, "renders", "grids", `${job.gridId}.png`);
      const memberFiles = (job.shotIds || []).map((sid) => path.join(epDir, "renders", `${sid}_start.png`));
      const allPanelsExist =
        memberFiles.length > 0 && memberFiles.every((p) => fs.existsSync(p) && fs.statSync(p).size > 25000);
      if (!cli.force && allPanelsExist) {
        console.log(
          `  ⏭ [${i + 1}/${activeJobs.length}] ${job.gridId} (${job.shotIds.join(", ")}) — all ${memberFiles.length} sliced panels already exist, skipping.`
        );
        continue;
      }
      if (!cli.force && fs.existsSync(destFile) && fs.statSync(destFile).size > 100000) {
        console.log(
          `  ✂ [${i + 1}/${activeJobs.length}] ${job.gridId} already exists in renders/grids/ (${Math.round(fs.statSync(destFile).size / 1024)} KB) — slicing locally (0 Flow credits)!`
        );
        cachedGridsToSlice.push(job);
        continue;
      }
      pendingJobs.push({ job, destFile, idx: i + 1 });
      continue;
    }
    const destFile = path.join(epDir, outputSubdir, `${job.shotId}${ext}`);
    if (!cli.force && fs.existsSync(destFile) && fs.statSync(destFile).size > 25000) {
      console.log(`  ⏭ [${i + 1}/${activeJobs.length}] ${job.shotId} already exists in ${outputSubdir}/ (${Math.round(fs.statSync(destFile).size / 1024)} KB) — skipping.`);
      continue;
    }
    pendingJobs.push({ job, destFile, idx: i + 1 });
  }
  for (const gJob of cachedGridsToSlice) {
    const sliceOut = await runSliceGridScript(seriesSlug, cli.episode, gJob.gridId, true);
    if (sliceOut) console.log(`  ${sliceOut}`);
  }
  if (pendingJobs.length === 0) {
    console.log(`✔ All ${activeJobs.length} '${cli.phase}' files already exist in ${outputSubdir}/ — nothing to render!`);
    process.exit(0);
  }

  // Build worker endpoints strictly from the resolved account-tier pool (`pro-only`, `pro-draft`, `ultra-final`, or `auto`)
  const desiredWorkers = Math.min(cli.workers, Math.max(1, selectedTierPool.length || 1));

  if (desiredWorkers > 1 && cli.autoLaunch) {
    const poolCmd = path.join(WORKSPACE_ROOT, "scripts", "open_chrome_flow_pool.cmd");
    if (fs.existsSync(poolCmd)) {
      const urls = [0, 1, 2].map((k) => configuredPoolAll[k]?.project_url || "https://flow.google.com");
      console.log(`🚀 Ensuring Chrome-Flow-Studio Pool is open (${poolCmd})...`);
      const child = spawn("cmd.exe", ["/c", poolCmd, urls[0], urls[1], urls[2]], {
        cwd: WORKSPACE_ROOT,
        detached: true,
        stdio: "ignore",
      });
      child.unref();
      await sleep(3500);
    }
  }

  let workerSpecs;
  if (cli.accountTier === "pro-only" || isProDraftMode) {
    workerSpecs = selectedTierPool.slice(0, desiredWorkers);
  } else if (cli.accountTier === "ultra-final" || cli.accountTier === "ultra-only" || cli.accountTier === "auto") {
    const ultraSpec = selectedTierPool[0];
    workerSpecs = ultraSpec
      ? [ultraSpec]
      : [
          {
            id: "acc1",
            label: "Primary Flow Account",
            cdp_url: await ensureIsolatedChromeCdp(
              cdpUrl,
              projectUrl,
              cli.autoLaunch && flowOpts.auto_launch_isolated_chrome !== false
            ),
            project_url: projectUrl,
          },
        ];
  } else if (cli.phase === "images" && cli.accountTier === "auto") {
    // Check which Pro endpoints are already reachable; if none, fall back cleanly to Ultra acc1
    const reachablePro = [];
    for (const pSpec of proPool) {
      if (await isCdpEndpointReady(pSpec.cdp_url)) reachablePro.push(pSpec);
    }
    if (reachablePro.length > 0) {
      workerSpecs = reachablePro.slice(0, cli.workers);
    } else if (desiredWorkers > 1) {
      workerSpecs = selectedTierPool.slice(0, desiredWorkers);
    } else {
      workerSpecs = [
        {
          id: "acc1",
          label: "Primary Flow Account",
          cdp_url: await ensureIsolatedChromeCdp(
            cdpUrl,
            projectUrl,
            cli.autoLaunch && flowOpts.auto_launch_isolated_chrome !== false
          ),
          project_url: projectUrl,
        },
      ];
    }
  } else {
    workerSpecs =
      desiredWorkers > 1
        ? selectedTierPool.slice(0, desiredWorkers)
        : [
            {
              id: selectedTierPool[0]?.id || "acc1",
              label: selectedTierPool[0]?.label || "Primary Flow Account",
              cdp_url: await ensureIsolatedChromeCdp(
                selectedTierPool[0]?.cdp_url || cdpUrl,
                selectedTierPool[0]?.project_url || projectUrl,
                cli.autoLaunch && flowOpts.auto_launch_isolated_chrome !== false
              ),
              project_url: selectedTierPool[0]?.project_url || projectUrl,
            },
          ];
  }

  const connectedWorkers = [];
  let cfgMutated = false;

  for (const spec of workerSpecs) {
    let endpoint = spec.cdp_url;
    if (!(await isCdpEndpointReady(endpoint))) {
      // Wait up to 8s if just launched by pool cmd
      for (let t = 0; t < 8; t++) {
        await sleep(1000);
        if (await isCdpEndpointReady(endpoint)) break;
      }
    }
    if (!(await isCdpEndpointReady(endpoint))) {
      console.warn(`  ⚠ [${spec.id}] CDP ${endpoint} not reachable — skipping worker.`);
      continue;
    }
    try {
      const verRes = await fetch(`${endpoint.replace(/\/$/, "")}/json/version`, { signal: AbortSignal.timeout(5000) });
      const verJson = await verRes.json();
      const browser = await chromium.connectOverCDP(verJson.webSocketDebuggerUrl || endpoint);
      const context = browser.contexts()[0];
      if (!context) {
        await browser.close();
        continue;
      }
      const pages = context.pages();
      const projPage =
        pages.find((p) => isFlowProjectUrl(p.url())) ||
        pages.find((p) => p.url().includes("flow.google.com")) ||
        pages[0] ||
        (await context.newPage());

      let targetProjUrl = spec.project_url || "";
      if (isFlowProjectUrl(projPage.url()) && !targetProjUrl) {
        targetProjUrl = projPage.url();
        // Auto-save discovered Flow project URL for Account 2 / Account 3 into studio.config.json!
        const cfgEntry = (studioCfg.providers.video_image.options["google-flow-cdp"].flow_account_pool || []).find(
          (a) => a.id === spec.id
        );
        if (cfgEntry && !cfgEntry.project_url) {
          cfgEntry.project_url = targetProjUrl;
          cfgMutated = true;
        }
      }

      if (targetProjUrl && !isFlowProjectUrl(projPage.url())) {
        await projPage.goto(targetProjUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
      }
      await sleep(1200);
      await dismissOverlays(projPage);
      await closeRightAgentSidebar(projPage);
      await ensureDirectStudioMode(projPage);
      await checkAntiBotOrRateLimit(projPage);

      const editorLoc = projPage.locator(EDITOR_SEL);
      const waitMs = spec.id === "acc1" ? 60000 : 12000;
      const ready = await editorLoc
        .first()
        .waitFor({ state: "visible", timeout: waitMs })
        .then(() => true)
        .catch(() => false);

      if (!ready) {
        console.warn(
          `  ⚠ [${spec.id}] Not signed into a Flow /project/ yet on ${endpoint} (url=${projPage.url()}) — sign in & open a Flow project in that Chrome window to activate!`
        );
        await browser.close();
        continue;
      }

      if (isFlowProjectUrl(projPage.url())) {
        targetProjUrl = projPage.url();
      }
      const workerDlDir = path.join(WORKSPACE_ROOT, ".tmp", "cdp_dl", spec.id);
      fs.mkdirSync(workerDlDir, { recursive: true });
      try {
        const cdpSess = await context.newCDPSession(projPage);
        await cdpSess.send("Browser.setDownloadBehavior", {
          behavior: "allow",
          downloadPath: workerDlDir,
          eventsEnabled: true,
        });
      } catch {}

      console.log(`🔌 [${spec.id}] Ready on ${endpoint} -> ${targetProjUrl} (0 LLM tokens)`);
      connectedWorkers.push({
        id: spec.id,
        browser,
        page: projPage,
        dlDir: workerDlDir,
        projectUrl: targetProjUrl || projectUrl,
        uploadedRegistry: new Map(),
      });
    } catch (err) {
      console.warn(`  ⚠ [${spec.id}] Could not attach to ${endpoint}: ${err.message || err}`);
    }
  }

  if (cfgMutated) {
    fs.writeFileSync(path.join(WORKSPACE_ROOT, "config", "studio.config.json"), JSON.stringify(studioCfg, null, 2), "utf8");
    console.log("  💾 Auto-saved discovered Flow Project URL(s) into config/studio.config.json!");
  }

  if (connectedWorkers.length === 0) {
    throw new Error("No signed-in Google Flow worker windows are ready! Open scripts\\open_chrome_flow_pool.cmd and sign in.");
  }

  console.log(`🚀 Starting ${cli.phase} work-stealing pool across ${connectedWorkers.length} independent Flow account(s) for ${pendingJobs.length} shot(s)...`);

  const staggerMs = Math.max(4000, Number(studioCfg.low_token_browser_rules?.download_stagger_ms || 4500));
  let queueCursor = 0;
  let completedCount = 0;
  let fatalStopErr = null;

  async function runWorkerLoop(worker) {
    while (!fatalStopErr) {
      const myCursor = queueCursor++;
      if (myCursor >= pendingJobs.length) break;
      const { job, destFile, idx } = pendingJobs[myCursor];

      console.log(
        `▶ [${worker.id}] [${idx}/${activeJobs.length}] Rendering ${job.shotId} [${job.videoRenderTier || cli.phase} · ${job.durationBucketSec || "-"}s]...`
      );
      let shotOk = false;
      for (let attempt = 1; attempt <= 2; attempt++) {
        try {
          // On-demand per-worker ingredient upload inside retry guard with content-hash versioning for KF_*/REF_*!
          let uploadedNow = false;
          const effectiveChips = [];
          const runJob = prepareJobForVideoMode(job, cli.phase, cli.videoMode);
          const preFramesMode = cli.phase === "videos" && (Boolean(runJob.useFramesMode) || (runJob.chips || []).length === 1);
          await configureFlowSettings(worker.page, cli.phase, aspectRatio, runJob.durationBucketSec || 6, preFramesMode, optCfg);
          for (const chip of runJob.chips || []) {
            const { effectiveChip, uploadPath } = resolveVersionedChip(chip, seriesDir, epDir);
            effectiveChips.push(effectiveChip);
            if (!worker.uploadedRegistry.has(effectiveChip)) {
              const didUp = await uploadMissingIngredientFromDisk(worker.page, effectiveChip, uploadPath, worker.uploadedRegistry, preFramesMode);
              if (didUp) uploadedNow = true;
            }
          }
          if (uploadedNow) {
            await sleep(1500);
            await dismissOverlays(worker.page);
          }

          const effectiveJob = { ...runJob, chips: effectiveChips };
          await executeShotOnPage(worker.page, effectiveJob, cli.phase, destFile, aspectRatio, optCfg, worker.dlDir);
          if (cli.phase === "images" && job.isGridJob) {
            const sliceOut = await runSliceGridScript(seriesSlug, cli.episode, job.gridId, false);
            console.log(
              `  ✂ [${worker.id}] [${job.gridId}] Auto-sliced into ${(job.shotIds || []).length} Start-Frames: ${(job.shotIds || []).join(", ")}`
            );
            if (sliceOut) console.log(`    ${sliceOut}`);
          }
          shotOk = true;
          completedCount++;
          break;
        } catch (err) {
          const msg = String(err?.message || err);
          if (msg.includes("[GUARDRAIL STOP]") || msg.includes("[CREDIT SHIELD ABORT]")) {
            fatalStopErr = err;
            return;
          }
          if (attempt < 2) {
            if (msg.includes("Could not find ingredient chip")) {
              worker.uploadedRegistry.clear();
            }
            console.warn(`  ⚠ [${worker.id}] [${job.shotId}] Attempt ${attempt} hiccup (${msg.slice(0, 120)}) — reloading & retrying once...`);
            await worker.page.goto(worker.projectUrl, { waitUntil: "domcontentloaded", timeout: 60000 }).catch(() => {});
            await ensureSignedInAndProjectReady(worker.page, worker.projectUrl);
            await sleep(4000);
          } else {
            console.error(`  ✘ [${worker.id}] [${job.shotId}] Failed after 2 attempts: ${msg.slice(0, 160)} — continuing!`);
          }
        }
      }
      if (shotOk && queueCursor < pendingJobs.length) {
        await sleep(staggerMs);
      }
    }
  }

  await Promise.all(connectedWorkers.map((w) => runWorkerLoop(w)));
  for (const w of connectedWorkers) {
    await w.browser.close().catch(() => {});
  }
  if (fatalStopErr) throw fatalStopErr;

  console.log(
    `✔ Completed Zero-Token CDP '${cli.phase}' run across ${connectedWorkers.length} account(s): ${completedCount}/${pendingJobs.length} rendered (${skippedZeroCredit.length} saved at 0 credits).`
  );
  process.exit(0);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((e) => {
    console.error("✘ flow_browser_zero_token.mjs error:", e.message || e);
    process.exit(1);
  });
}
