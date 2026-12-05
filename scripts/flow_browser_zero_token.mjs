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
import fs from "node:fs";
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
    skipProDraftGate: false,
  };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--series") out.series = args[++i];
    else if (a === "--episode") out.episode = args[++i];
    else if (a === "--phase") out.phase = args[++i];
    else if (a === "--project-url") out.projectUrl = args[++i];
    else if (a === "--only") out.onlyShots = new Set(args[++i].split(",").map((s) => s.trim()).filter(Boolean));
    else if (a === "--dry-check") out.dryCheck = true;
    else if (a === "--no-auto-launch") out.autoLaunch = false;
    else if (a === "--force") out.force = true;
    else if (a === "--workers") out.workers = Math.max(1, Math.min(3, Number(args[++i] || 1)));
    else if (a === "--account-tier") out.accountTier = String(args[++i] || "auto").toLowerCase();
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
      // Stage with exact `<chipName>.png` filename so Google Flow indexes it uniquely with zero collision!
      const stageDir = path.join(WORKSPACE_ROOT, ".tmp", "flow_kf");
      fs.mkdirSync(stageDir, { recursive: true });
      const stagedPath = path.join(stageDir, `${chipName}.png`);
      fs.copyFileSync(kfPath, stagedPath);
      return stagedPath;
    }
  }
  if (chipName.startsWith("VOICE_")) {
    const charKey = chipName.replace(/^VOICE_/, "").toLowerCase();
    for (const relDir of ["assets/audio_bank/voices", "assets/voice_samples"]) {
      const vDir = path.join(seriesDir, relDir);
      if (fs.existsSync(vDir)) {
        const files = fs.readdirSync(vDir);
        const exact = files.find((f) => f.toUpperCase().startsWith(chipName.toUpperCase()) && /\.(wav|mp3|m4a|mp4)$/i.test(f));
        if (exact) return path.join(vDir, exact);
        const hit = files.find((f) => f.toLowerCase().includes(charKey) && /\.(wav|mp3|m4a|mp4)$/i.test(f));
        if (hit) return path.join(vDir, hit);
      }
    }
  }
  return null;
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

async function ensureSignedInAndProjectReady(page, projectUrl) {
  if (!page.url().startsWith("https://flow.google.com/project/")) {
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

function assertPreFlightCreditShield(job, phase, optCfg = {}) {
  if (phase !== "videos") return;
  const chips = job.chips || [];
  const tier = job.videoRenderTier || (chips.length === 1 ? "VEO_FAST_SILENT" : "OMNI_FLASH_DIALOGUE");

  if (chips.some((c) => c.startsWith("REF_"))) {
    throw new Error(`[CREDIT SHIELD ABORT] ${job.shotId}: 16:9 REF_* chip forbidden in Phase 2 Video (${JSON.stringify(chips)})`);
  }
  if (tier === "OMNI_FLASH_DIALOGUE") {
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
    const bannedVoice = p.match(/\b(screaming|shrieking|raspy|hoarse|gravelly|high-pitched|squeaky|khàn)\b/i);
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
    const ratioRadio = page.locator(`.cdk-overlay-pane [role="radio"]:has-text("${aspectRatio}")`).first();
    if ((await ratioRadio.count()) > 0) {
      await ratioRadio.click({ timeout: 3000 });
      await sleep(250);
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
    const ratioRadio = page.locator(`.cdk-overlay-pane [role="radio"]:has-text("${aspectRatio}")`).first();
    if ((await ratioRadio.count()) > 0) {
      await ratioRadio.click({ timeout: 3000 });
      await sleep(250);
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

async function uploadMissingIngredientFromDisk(page, chipName, localFilePath, uploadedRegistry) {
  if (uploadedRegistry.has(chipName)) return false;
  await dismissOverlays(page);
  await ensureDirectStudioMode(page);

  const opened = await openAssetPicker(page, false);
  if (opened) {
    // For VOICE_* chips, switch to All/Voices if search doesn't immediately show audio
    const paneInput = page.locator(".cdk-overlay-pane input").first();
    if ((await paneInput.count()) > 0) {
      await paneInput.fill(chipName);
      await sleep(600);
      const exists = await page.evaluate((target) => {
        const pane = document.querySelector(".cdk-overlay-pane");
        if (!pane) return false;
        return Array.from(pane.querySelectorAll("button")).some((b) =>
          (b.innerText || b.getAttribute("aria-label") || "").toUpperCase().includes(target.toUpperCase())
        );
      }, chipName);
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

  console.log(`  📤 Auto-uploading '${chipName}' from ${path.basename(localFilePath)}...`);
  await dismissOverlays(page);
  await openAssetPicker(page, false);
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
  // Wait 9s so Google Flow finishes upload + indexing (and dismiss any one-time upload confirmation modal if present!)
  await sleep(3000);
  const agreeBtn = page
    .locator('.cdk-overlay-pane button:has-text("I agree"), .cdk-overlay-pane button:has-text("Agree"), .cdk-overlay-pane button:has-text("Accept"), .cdk-overlay-pane button:has-text("Đồng ý"), .cdk-overlay-pane button:has-text("Tiếp tục")')
    .first();
  if ((await agreeBtn.count().catch(() => 0)) > 0) {
    await agreeBtn.click({ force: true, timeout: 3000 }).catch(() => {});
  }
  await sleep(chipName.startsWith("VOICE_") ? 9500 : 6500);
  await dismissOverlays(page);

  // Explicitly rename the newly uploaded top card [0] to `chipName` so `.cdk-overlay-pane input` always finds it!
  await page.evaluate(() => {
    const btns = Array.from(
      document.querySelectorAll('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]')
    ).filter((b) => b.getBoundingClientRect().width > 4 && b.getBoundingClientRect().y > 70);
    btns[0]?.click();
  });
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
    await page.keyboard.type(chipName);
    await page.keyboard.press("Enter");
    await sleep(750);
  }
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
  await openAssetPicker(page, useFramesStartSlot);

  const paneInput = page.locator(".cdk-overlay-pane input").first();
  await paneInput.fill(chipName, { timeout: 6000 });
  await sleep(600);

  const clicked = await page.evaluate((target) => {
    const pane = document.querySelector(".cdk-overlay-pane");
    if (!pane) return false;
    const upper = target.toUpperCase();
    const boundaryRe = new RegExp(`(^|[^A-Z0-9_])${upper.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}([^A-Z0-9_]|\\.PNG|$)`);
    const btns = Array.from(pane.querySelectorAll("button")).filter((b) => {
      const txt = (b.innerText || b.getAttribute("aria-label") || "").trim().toUpperCase();
      return (
        boundaryRe.test(txt) &&
        !txt.includes("TẢI NỘI DUNG") &&
        !txt.includes("UPLOAD") &&
        !txt.includes("THÊM VÀO CÂU LỆNH") &&
        !txt.includes("ADD TO PROMPT")
      );
    });
    if (btns.length > 0) {
      btns[0].click();
      return true;
    }
    return false;
  }, chipName);

  if (!clicked) {
    await dismissOverlays(page);
    throw new Error(`Could not find ingredient chip '${chipName}' in .cdk-overlay-pane!`);
  }
  await sleep(400);
  await dismissOverlays(page);
}

async function renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTo, destFile, phase) {
  // Click the 'Tuỳ chọn khác' button belonging to the card that owns img[src=newAsbSrc] directly via DOM .click()
  // (100% immune to sticky top header overlap when card top sits at y <= 120px!)
  const clickCardMoreBtnDom = async () => {
    return await page.evaluate((targetSrc) => {
      const findMoreInAncestors = (el) => {
        let cur = el;
        for (let d = 0; d < 8 && cur; d++) {
          const m = cur.querySelector?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]');
          if (m && m.getBoundingClientRect().width > 4) return m;
          cur = cur.parentElement;
        }
        return null;
      };
      if (targetSrc) {
        const mediaEl =
          Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => i.src === targetSrc) ||
          Array.from(document.querySelectorAll("video")).find((v) => (v.currentSrc || v.src || v.poster) === targetSrc);
        if (mediaEl) {
          const btn = findMoreInAncestors(mediaEl);
          if (btn) {
            btn.click();
            return true;
          }
        }
      }
      const moreBtns = Array.from(
        document.querySelectorAll('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]')
      ).filter((b) => b.getBoundingClientRect().width > 4 && b.getBoundingClientRect().y > 70);
      if (moreBtns.length > 0) {
        moreBtns[0].click();
        return true;
      }
      return false;
    }, newAsbSrc);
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

  // 2A. For Phase 1 Images: fetch `newAsbSrc` (`=s0` full 756x1344 native resolution) DIRECTLY in memory!
  //     100% locked to `newAsbSrc` (impossible to ever download an adjacent/shifted card, 0 menu clicks, 0.05s speed!).
  if (phase === "images" && newAsbSrc) {
    const b64 = await page.evaluate(async (rawUrl) => {
      const fullUrl = rawUrl.replace(/=s\d+[^/]*$/, "=s0");
      const res = await fetch(fullUrl);
      if (!res.ok) throw new Error(`HTTP ${res.status} fetching ${fullUrl}`);
      const buf = new Uint8Array(await res.arrayBuffer());
      let bin = "";
      const chunk = 0x8000;
      for (let i = 0; i < buf.length; i += chunk) {
        bin += String.fromCharCode.apply(null, buf.subarray(i, i + chunk));
      }
      return btoa(bin);
    }, newAsbSrc);
    fs.writeFileSync(destFile, Buffer.from(b64, "base64"));
    const mapPath = path.join(path.dirname(destFile), "flow_image_asb_map.json");
    const curMap = fs.existsSync(mapPath) ? JSON.parse(fs.readFileSync(mapPath, "utf8")) : {};
    curMap[path.basename(destFile)] = newAsbSrc;
    fs.writeFileSync(mapPath, JSON.stringify(curMap, null, 2));
    return;
  }

  // 2B. For Phase 2 Videos: download via exact card 'Tuỳ chọn khác' -> 'Tải xuống' -> '720p'
  let lastDlErr = null;
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      await dismissOverlays(page);
      await sleep(350);
      const dlPromise = page.waitForEvent("download", { timeout: 25000 });
      const opened = await clickCardMoreBtnDom();
      if (!opened) throw new Error("Could not locate 'Tuỳ chọn khác' button on generated card");
      await sleep(450);

      await page.evaluate(() => {
        const dl = Array.from(document.querySelectorAll('[role="menuitem"]')).find((i) =>
          /Tải xuống|Download/i.test(i.innerText || "")
        );
        dl?.click();
      });
      await sleep(450);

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
      await download.saveAs(destFile);
      await dismissOverlays(page);
      return;
    } catch (err) {
      lastDlErr = err;
      console.warn(`    ⚠ Download attempt ${attempt}/3 warning: ${err.message || err}`);
      await dismissOverlays(page);
      await sleep(1000);
    }
  }
  throw lastDlErr || new Error(`Failed downloading ${destFile} after 3 attempts`);
}

async function executeShotOnPage(page, job, phase, destFile, aspectRatio, optCfg = {}) {
  await checkAntiBotOrRateLimit(page);
  assertPreFlightCreditShield(job, phase, optCfg);
  const isSilentVideo = phase === "videos" && (job.chips || []).length === 1;
  await configureFlowSettings(page, phase, aspectRatio, job.durationBucketSec || 6, isSilentVideo, optCfg);
  await clearComposer(page);

  // Force feed scroll to top (scrollTop = 0) before snapshotting so virtualized bottom cards never mount mid-poll!
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    document.querySelectorAll("*").forEach((el) => {
      if (el.scrollTop > 0) el.scrollTop = 0;
    });
  });
  await sleep(300);

  // Snapshot existing media URLs (`img[src*="/asb/"]` + `video`) and policy-rejection banners before submitting
  const prevAsbUrls = new Set(
    await page.evaluate(() => [
      ...Array.from(document.querySelectorAll('img[src*="/asb/"]')).map((i) => i.src),
      ...Array.from(document.querySelectorAll("video")).map((v) => v.currentSrc || v.src || v.poster || "").filter(Boolean),
    ])
  );
  const prevRejectCount = await page.evaluate(() => {
    const txt = document.body?.innerText || "";
    return (txt.match(/Không thành công|violate our policies|vi phạm các chính sách/gi) || []).length;
  });

  // Attach each required chip cleanly (in Frames mode, attach the single KF_* chip via the `Bắt đầu`/`Start` slot!)
  for (const chip of job.chips || []) {
    await attachIngredientChip(page, chip, isSilentVideo);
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

  // Poll DOM cleanly (0 screenshots, 0 LLM tokens) until a NEW loaded /asb/ image card appears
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
        }
        const imgs = Array.from(document.querySelectorAll('img[src*="/asb/"]')).slice(0, 8);
        for (const img of imgs) {
          if (!known.has(img.src) && img.complete && img.naturalWidth > 180) {
            return { foundSrc: img.src, rejected: false };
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
  await renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTarget, destFile, phase);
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
    activeJobs.push(job);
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
  } else if (cli.accountTier === "ultra-final" || (cli.phase === "videos" && cli.accountTier === "auto")) {
    selectedTierPool = ultraPool.length > 0 ? ultraPool : configuredPoolAll;
  } else if (cli.phase === "images" && cli.accountTier === "auto") {
    // Prefer reachable Pro accounts first for Phase 1 Images; fall back cleanly to Ultra if Pro tabs aren't open
    selectedTierPool = proPool.length > 0 ? [...proPool, ...ultraPool] : configuredPoolAll;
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
  } else if (cli.accountTier === "ultra-final" || (cli.phase === "videos" && cli.accountTier === "auto")) {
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
        pages.find((p) => p.url().startsWith("https://flow.google.com/project/")) ||
        pages.find((p) => p.url().includes("flow.google.com")) ||
        pages[0] ||
        (await context.newPage());

      let targetProjUrl = spec.project_url || "";
      if (projPage.url().startsWith("https://flow.google.com/project/") && !targetProjUrl) {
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

      if (targetProjUrl && !projPage.url().startsWith("https://flow.google.com/project/")) {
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

      if (projPage.url().startsWith("https://flow.google.com/project/")) {
        targetProjUrl = projPage.url();
      }
      console.log(`🔌 [${spec.id}] Ready on ${endpoint} -> ${targetProjUrl} (0 LLM tokens)`);
      connectedWorkers.push({
        id: spec.id,
        browser,
        page: projPage,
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
          // On-demand per-worker ingredient upload inside retry guard (each account uploads ONLY chips its shots need!)
          let uploadedNow = false;
          for (const chip of job.chips || []) {
            if (!worker.uploadedRegistry.has(chip)) {
              const localPath = resolveLocalIngredientPath(chip, seriesDir, epDir);
              const didUp = await uploadMissingIngredientFromDisk(worker.page, chip, localPath, worker.uploadedRegistry);
              if (didUp) uploadedNow = true;
            }
          }
          if (uploadedNow) {
            console.log(`  🔄 [${worker.id}] Reloading Flow project cleanly after auto-uploading ingredient(s)...`);
            await worker.page.goto(worker.projectUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
            await ensureSignedInAndProjectReady(worker.page, worker.projectUrl);
          }

          await executeShotOnPage(worker.page, job, cli.phase, destFile, aspectRatio, optCfg);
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
