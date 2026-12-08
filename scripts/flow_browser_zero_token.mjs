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
    skipProDraftGate: false,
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
    else if (a === "--skip-pro-draft-gate") out.skipProDraftGate = true;
  }
  if (!out.episode) {
    console.error(
      "Usage: node scripts/flow_browser_zero_token.mjs --episode <ep_id> [--phase images|videos] [--account-tier auto|pro-only|pro-draft|ultra-final|all] [--skip-pro-draft-gate] [--workers 1|2|3] [--only sh01,sh04] [--force] [--dry-check]"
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
        const r = el.getBoundingClientRect();
        return r.width > 120 && r.height > 60;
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

const isFlowProjectUrl = (u) => /^https:\/\/flow\.google\.com\/(u\/\d+\/)?project\//.test(String(u || ""));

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
  if (phase !== "videos") return;
  const chips = job.chips || [];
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
  }
}

async function configureFlowSettings(page, phase, aspectRatio = "9:16", durationSec = 8, isSilentVideo = false, optCfg = {}) {
  await dismissOverlays(page);
  const settingsBtn = page.locator(SETTINGS_SEL).first();
  if ((await settingsBtn.count()) === 0) return;

  const labelNow = ((await settingsBtn.innerText().catch(() => "")) || "").toLowerCase().replace(/\s+/g, " ");
  const wantAspectToken = aspectRatio === "9:16" ? "9_16" : "16_9";

  if (
    phase === "images" &&
    labelNow.includes("banana pro") &&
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
    // Enforce Nano Banana Pro model in image mode (never let secondary accounts fall back to Imagen!)
    const imgModelDrop = page
      .locator('.cdk-overlay-pane button:has-text("Imagen"), .cdk-overlay-pane button:has-text("Banana"), .cdk-overlay-pane [role="combobox"]')
      .first();
    if ((await imgModelDrop.count()) > 0) {
      const mTxt = ((await imgModelDrop.innerText().catch(() => "")) || "").toLowerCase();
      if (!mTxt.includes("banana pro")) {
        await imgModelDrop.click({ timeout: 3000 }).catch(() => {});
        await sleep(350);
        const nbPro = page
          .locator('[role="option"]:has-text("Nano Banana Pro"), [role="menuitem"]:has-text("Nano Banana Pro"), [role="option"]:has-text("Banana Pro")')
          .first();
        if ((await nbPro.count()) > 0) {
          await nbPro.click({ timeout: 3000 }).catch(() => {});
          await sleep(300);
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
    const res720 = page.locator('.cdk-overlay-pane [role="radio"]:has-text("720p")').first();
    if ((await res720.count()) > 0) {
      await res720.click({ timeout: 3000 }).catch(() => {});
      await sleep(200);
    }
    // Enforce Fast / Flash model (`Omni 1.2 Flash` for Ingredients, `Veo 3.1 - Fast` or `Omni 1.2 Flash` for Frames — NEVER Quality/Pro!)
    if (optCfg.enforce_fast_flash_model_only !== false) {
      const modelDrop = page
        .locator(
          '.cdk-overlay-pane button:has-text("Veo"), .cdk-overlay-pane button:has-text("Omni"), .cdk-overlay-pane button:has-text("Quality"), .cdk-overlay-pane [role="combobox"]'
        )
        .first();
      if ((await modelDrop.count()) > 0) {
        const dropTxt = ((await modelDrop.innerText().catch(() => "")) || "").toLowerCase();
        const wantModel = isSilentVideo ? "veo 3.1 - fast" : "omni 1.2 flash";
        if (!dropTxt.includes(wantModel)) {
          await modelDrop.click({ timeout: 3000 }).catch(() => {});
          await sleep(350);
          const preferredOpt = isSilentVideo
            ? page.locator('[role="menuitem"]:has-text("Veo 3.1 - Fast"), [role="option"]:has-text("Veo 3.1 - Fast"), [role="menuitem"]:has-text("Omni 1.2 Flash")').first()
            : page.locator('[role="menuitem"]:has-text("Omni 1.2 Flash"), [role="option"]:has-text("Omni 1.2 Flash")').first();
          if ((await preferredOpt.count()) > 0) {
            await preferredOpt.click({ timeout: 3000 }).catch(() => {});
            await sleep(300);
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
  }

  await dismissOverlays(page);

  // Post-configuration HARD CREDIT SHIELD VERIFICATION before clicking Generate!
  const verifiedLabel = ((await settingsBtn.innerText().catch(() => "")) || "").toLowerCase().replace(/\s+/g, " ");
  if (optCfg.enforce_x1_output_count !== false && /\bx[2-9]\b/i.test(verifiedLabel)) {
    throw new Error(`[CREDIT SHIELD ABORT] Settings still show multi-output '${verifiedLabel}' instead of x1!`);
  }
  if (!verifiedLabel.includes(wantAspectToken) && !verifiedLabel.includes(aspectRatio)) {
    throw new Error(`[CREDIT SHIELD ABORT] Flow aspect ratio mismatch! Wanted '${aspectRatio}' (${wantAspectToken}), got '${verifiedLabel}'`);
  }
  if (
    phase === "videos" &&
    optCfg.abort_on_quality_or_pro_model !== false &&
    /\b(quality|pro)\b/i.test(verifiedLabel) &&
    !/\b(fast|flash)\b/i.test(verifiedLabel)
  ) {
    throw new Error(
      `[CREDIT SHIELD ABORT] Video model is '${verifiedLabel}' (Quality/Pro burns 4x-5x credits!). Switch to Fast/Flash first!`
    );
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
  // Wait calmly for Flow to finish transcoding/indexing the uploaded .png / .mp4 by its exact filename (no blind btns[0] rename!)
  await sleep(wantVideoOnly ? 13500 : 6500);
  await dismissOverlays(page);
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

async function renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTo, destFile, phase, workerDlDir = null) {
  // Hover the target card first so Flow reveals its own 'Tuỳ chọn khác'/'More options' button (prevents sibling-card fallback!)
  const clickCardMoreBtnDom = async () => {
    if (newAsbSrc) {
      const box = await page.evaluate((targetSrc) => {
        const mediaEl =
          Array.from(document.querySelectorAll("video")).find((v) => (v.currentSrc || v.src || v.poster) === targetSrc) ||
          Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => i.src === targetSrc);
        if (!mediaEl) return null;
        mediaEl.scrollIntoView({ block: "center", inline: "center" });
        const r = mediaEl.getBoundingClientRect();
        return r.width > 10 && r.height > 10 ? { cx: r.left + r.width / 2, cy: r.top + r.height / 2 } : null;
      }, newAsbSrc);
      if (box) {
        await page.mouse.move(box.cx, box.cy).catch(() => {});
        await sleep(350);
      }
    }
    return await page.evaluate(({ targetSrc, isVid }) => {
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
    }, { targetSrc: newAsbSrc, isVid: phase === "videos" });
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

  // 2A. For Phase 1 Images: try direct `/asb/` fetch first; if Flow returns 403, fall through cleanly to full-res UI Download (`1K`/`Gốc`)!
  if (phase === "images" && newAsbSrc) {
    const b64 = await page.evaluate(async (rawUrl) => {
      const fullUrl = rawUrl.replace(/=s\d+[^/]*$/, "=s0");
      for (const u of fullUrl !== rawUrl ? [fullUrl, rawUrl] : [rawUrl]) {
        try {
          const res = await fetch(u, { credentials: "include" });
          if (res.ok) {
            const buf = new Uint8Array(await res.arrayBuffer());
            if (buf.length > 250_000) {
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
      fs.writeFileSync(destFile, Buffer.from(b64, "base64"));
      const mapPath = path.join(path.dirname(destFile), "flow_image_asb_map.json");
      const curMap = fs.existsSync(mapPath) ? JSON.parse(fs.readFileSync(mapPath, "utf8")) : {};
      curMap[path.basename(destFile)] = newAsbSrc;
      fs.writeFileSync(mapPath, JSON.stringify(curMap, null, 2));
      return;
    }
    // Fall back to full-res UI menu Download (`Tuỳ chọn khác` -> `Tải xuống` -> `1K`) — strictly preserves full 1K resolution!
    // Uses real Playwright mouse.move + mouse.click so Radix/Material submenus (`1K Kích thước gốc`) open reliably!
    for (let attempt = 1; attempt <= 3; attempt++) {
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
        const dlPromise = page.waitForEvent("download", { timeout: 25000 }).catch(() => null);
        await page.mouse.move(dlBox.cx, dlBox.cy);
        await sleep(350);
        await page.mouse.click(dlBox.cx, dlBox.cy);
        await sleep(550);
        const subBox = await page.evaluate(() => {
          const items = Array.from(document.querySelectorAll('[role="menuitem"], [role="menu"] button, .cdk-overlay-pane button')).map((el) => {
            const r = el.getBoundingClientRect();
            return { text: (el.innerText || "").trim(), cx: r.left + r.width / 2, cy: r.top + r.height / 2, w: r.width };
          }).filter((x) => x.w > 10 && x.text);
          for (const rx of [/\b1K\b/i, /Gốc|Original/i, /\b2K\b/i]) {
            const hit = items.find((i) => rx.test(i.text));
            if (hit) return { cx: hit.cx, cy: hit.cy };
          }
          return null;
        });
        if (subBox) {
          await page.mouse.click(subBox.cx, subBox.cy);
        }
        const dl = await dlPromise;
        if (dl) {
          await dl.saveAs(destFile);
          if (fs.existsSync(destFile) && fs.statSync(destFile).size > 200_000) {
            const mapPath = path.join(path.dirname(destFile), "flow_image_asb_map.json");
            const curMap = fs.existsSync(mapPath) ? JSON.parse(fs.readFileSync(mapPath, "utf8")) : {};
            curMap[path.basename(destFile)] = newAsbSrc;
            fs.writeFileSync(mapPath, JSON.stringify(curMap, null, 2));
            await dismissOverlays(page);
            return;
          }
        }
      } catch (e) {
        await dismissOverlays(page);
        await sleep(1000);
      }
    }
    throw new Error(`Failed full-res image download for ${destFile} after 3 attempts`);
  }

  // 2B. For Phase 2 Videos: download via exact video card 'Tuỳ chọn khác' -> 'Tải xuống' -> '720p' + CDP folder fallback + MP4 ftyp guard
  let lastDlErr = null;
  const searchDirs = [workerDlDir, path.join(os.homedir(), "Downloads")];
  for (let attempt = 1; attempt <= 3; attempt++) {
    if (workerDlDir && fs.existsSync(workerDlDir)) {
      for (const f of fs.readdirSync(workerDlDir)) {
        try { fs.unlinkSync(path.join(workerDlDir, f)); } catch {}
      }
    }
    const dlStartMs = Date.now();
    const dlPromise = page.waitForEvent("download", { timeout: 28000 }).catch(() => null);
    try {
      await dismissOverlays(page);
      await page.evaluate(() => window.scrollTo(0, 0));
      await sleep(450);
      const opened = await clickCardMoreBtnDom();
      if (!opened) throw new Error("Could not locate 'Tuỳ chọn khác' button on generated video card");
      await sleep(500);

      await page.evaluate(() => {
        const dl = Array.from(document.querySelectorAll('[role="menuitem"]')).find((i) =>
          /Tải xuống|Download/i.test(i.innerText || "")
        );
        dl?.click();
      });
      await sleep(500);

      const subChoice = ["720p", "1080p", "Gốc", "Original"];
      await page.evaluate((choices) => {
        const items = Array.from(document.querySelectorAll('[role="menuitem"]'));
        for (const c of choices) {
          const hit = items.find((i) => (i.innerText || "").toUpperCase().includes(c.toUpperCase()));
          if (hit) {
            hit.click();
            break;
          }
        }
      }, subChoice);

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
        for (let w = 0; w < 14 && !savedOk; w++) {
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

  // Force feed scroll to top (scrollTop = 0) before snapshotting so virtualized bottom cards never mount mid-poll!
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    document.querySelectorAll("*").forEach((el) => {
      if (el.scrollTop > 0) el.scrollTop = 0;
    });
  });
  await sleep(300);

  // Snapshot ONLY matching media type (`play_circle` / `video` for Phase 2 videos; `/asb/` imgs for Phase 1 images!)
  const prevAsbUrls = new Set(
    await page.evaluate((isVid) => {
      const urls = [];
      if (!isVid) {
        return Array.from(document.querySelectorAll('img[src*="/asb/"]')).map((i) => i.src);
      }
      for (const v of document.querySelectorAll("video")) {
        const s = v.currentSrc || v.src || v.poster || "";
        if (s) urls.push(s);
      }
      const playBadges = Array.from(document.querySelectorAll("*")).filter(
        (n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle"
      );
      for (const badge of playBadges) {
        let cur = badge;
        for (let d = 0; d < 6 && cur; d++) {
          if (cur.querySelectorAll('img[src*="/asb/"]').length > 1) break;
          const img = cur.querySelector('img[src*="/asb/"]');
          if (img?.src) {
            urls.push(img.src);
            break;
          }
          cur = cur.parentElement;
        }
      }
      return urls;
    }, phase === "videos")
  );
  const prevRejectCount = await page.evaluate(() => {
    const txt = document.body?.innerText || "";
    return (txt.match(/Không thành công|violate our policies|vi phạm các chính sách/gi) || []).length;
  });

  // Attach each required chip cleanly (in Frames mode, attach the single KF_* chip via the `Bắt đầu`/`Start` slot!)
  for (const chip of job.chips || []) {
    await attachIngredientChip(page, chip, useFramesMode);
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
  await sleep(800);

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

  // Poll DOM cleanly (0 screenshots, 0 LLM tokens) until a NEW loaded card appears (video-only in videos mode!)
  const timeoutMs = phase === "images" ? 150000 : 300000;
  const t0 = Date.now();
  let newAsbSrc = null;

  while (Date.now() - t0 < timeoutMs) {
    await sleep(3000);
    await checkAntiBotOrRateLimit(page);
    const pollState = await page.evaluate(
      ({ knownList, baseRejects, isVid }) => {
        window.scrollTo(0, 0);
        const known = new Set(knownList);
        if (isVid) {
          const vids = Array.from(document.querySelectorAll("video")).slice(0, 8);
          for (const v of vids) {
            const src = v.currentSrc || v.src || v.poster || "";
            if (src && !known.has(src)) {
              return { foundSrc: src, rejected: false };
            }
          }
          const playBadges = Array.from(document.querySelectorAll("*"))
            .filter((n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle")
            .slice(0, 8);
          for (const badge of playBadges) {
            let cur = badge;
            for (let d = 0; d < 6 && cur; d++) {
              if (cur.querySelectorAll('img[src*="/asb/"]').length > 1) break;
              const img = cur.querySelector('img[src*="/asb/"]');
              if (img && img.src && !known.has(img.src) && img.complete && img.naturalWidth > 140) {
                return { foundSrc: img.src, rejected: false };
              }
              cur = cur.parentElement;
            }
          }
        } else {
          const imgs = Array.from(document.querySelectorAll('img[src*="/asb/"]')).slice(0, 8);
          for (const img of imgs) {
            if (!known.has(img.src) && img.complete && img.naturalWidth > 180) {
              return { foundSrc: img.src, rejected: false };
            }
          }
        }
        const txt = document.body?.innerText || "";
        const rejNow = (txt.match(/Không thành công|violate our policies|vi phạm các chính sách/gi) || []).length;
        if (rejNow > baseRejects) {
          return { foundSrc: null, rejected: true };
        }
        return { foundSrc: null, rejected: false };
      },
      { knownList: Array.from(prevAsbUrls), baseRejects: prevRejectCount, isVid: phase === "videos" }
    );

    if (pollState.rejected) {
      throw new Error(`[POLICY REJECT] [${job.shotId}] Google Flow rejected prompt (0 credits charged) — sanitize sensitive words!`);
    }
    if (pollState.foundSrc) {
      newAsbSrc = pollState.foundSrc;
      await sleep(1500);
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

  const renameTarget = phase === "images" ? job.outputKeyframeName || `KF_${job.shotId}` : null;
  await renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTarget, destFile, phase, workerDlDir);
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
  let jobs = cli.phase === "images" ? manifest.phase1_image_jobs : manifest.phase2_video_jobs;
  if (cli.onlyShots) {
    jobs = jobs.filter((j) => cli.onlyShots.has(j.shotId));
  }

  const flowOpts = studioCfg.providers.video_image.options["google-flow-cdp"];
  const optCfg = studioCfg.omni_credit_optimizer || {};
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
    console.log(
      `✔ Zero-Token CDP & 04c Credit Shield Verified: Phase='${cli.phase}' | AccountTier='${cli.accountTier}' | ActiveFlowJobs=${activeJobs.length}/${jobs.length} | Skipped0Credit=${skippedZeroCredit.length} | Aspect=${aspectRatio} | RequestedWorkers=${cli.workers} (TierPool=${selectedTierPool.map((a) => `${a.id}:${a.tier || "default"}`).join(",")})`
    );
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
  const pendingJobs = [];
  for (let i = 0; i < activeJobs.length; i++) {
    const job = activeJobs[i];
    const destFile = path.join(epDir, outputSubdir, `${job.shotId}${ext}`);
    if (!cli.force && fs.existsSync(destFile) && fs.statSync(destFile).size > 25000) {
      console.log(`  ⏭ [${i + 1}/${activeJobs.length}] ${job.shotId} already exists in ${outputSubdir}/ (${Math.round(fs.statSync(destFile).size / 1024)} KB) — skipping.`);
      continue;
    }
    pendingJobs.push({ job, destFile, idx: i + 1 });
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

main().catch((e) => {
  console.error("✘ flow_browser_zero_token.mjs error:", e.message || e);
  process.exit(1);
});
