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

import { spawn, spawnSync } from "node:child_process";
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
    projects: 1,
    accountTier: "auto",
    onlyAccounts: null,
    videoMode: null,
    gridMode: "auto",
    skipProDraftGate: false,
    imageModel: null,
    genRes: null,
    dlRes: null,
    streamPostproc: true,
    maxStreamRerolls: 2,
    batchUpload: true,
    batchUploadChunk: 8,
    separateWindows: true,
    affinityShard: true,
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
    else if (a === "--workers") out.workers = Math.max(1, Math.min(8, Number(args[++i] || 1)));
    else if (a === "--projects") out.projects = Math.max(1, Math.min(3, Number(args[++i] || 1)));
    else if (a === "--account-tier") out.accountTier = String(args[++i] || "auto").toLowerCase();
    else if (a === "--video-mode") out.videoMode = String(args[++i] || "auto").toLowerCase();
    else if (a === "--grid-mode") out.gridMode = String(args[++i] || "auto").toLowerCase();
    else if (a === "--skip-pro-draft-gate") out.skipProDraftGate = true;
    else if (a === "--image-model") out.imageModel = String(args[++i] || "").trim().toLowerCase();
    else if (a === "--gen-res") out.genRes = String(args[++i] || "").trim().toLowerCase();
    else if (a === "--dl-res") out.dlRes = String(args[++i] || "").trim().toLowerCase();
    else if (a === "--aspect-ratio") out.aspectRatio = String(args[++i] || "").trim();
    else if (a === "--stream-postproc") out.streamPostproc = true;
    else if (a === "--no-stream-postproc") out.streamPostproc = false;
    else if (a === "--max-stream-rerolls") out.maxStreamRerolls = Math.max(0, Math.min(3, Number(args[++i] || 0)));
    else if (a === "--batch-upload") out.batchUpload = true;
    else if (a === "--no-batch-upload") out.batchUpload = false;
    else if (a === "--batch-upload-chunk") out.batchUploadChunk = Math.max(1, Math.min(12, Number(args[++i] || 8)));
    else if (a === "--separate-windows") out.separateWindows = true;
    else if (a === "--same-window-tabs") out.separateWindows = false;
    else if (a === "--affinity-shard") out.affinityShard = true;
    else if (a === "--no-affinity-shard") out.affinityShard = false;
  }
  if (!out.episode) {
    console.error(
      "Usage: node scripts/flow_browser_zero_token.mjs --episode <ep_id> [--phase images|videos] [--video-mode frames|auto|ingredients] [--grid-mode auto|hybrid|solo] [--account-tier auto|pro-only|pro-draft|ultra-final|all] [--skip-pro-draft-gate] [--workers 1..8] [--projects 1..3] [--no-batch-upload] [--batch-upload-chunk 8] [--same-window-tabs] [--only sh01,sh04] [--force] [--dry-check]"
    );
    process.exit(1);
  }
  return out;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const STREAM_IPC_PREFIX = "@@STREAM_JSON@@";

class StreamingPostprocSidecar {
  constructor({ seriesSlug, episodeId, isDraft = false, allowWatermark = false }) {
    this.seriesSlug = seriesSlug;
    this.episodeId = episodeId;
    this.isDraft = Boolean(isDraft);
    this.allowWatermark = Boolean(allowWatermark);
    this.child = null;
    this.ready = false;
    this.closed = false;
    this.reqSeq = 0;
    this.pending = new Map();
    this.stdoutBuf = "";
    this.readyPromise = null;
  }

  async start() {
    const scriptPath = path.join(WORKSPACE_ROOT, "scripts", "stream_shot_postproc.py");
    if (!fs.existsSync(scriptPath)) {
      console.warn("  ⚠ [STREAM-GPU] scripts/stream_shot_postproc.py not found — streaming post-processing disabled.");
      return false;
    }
    const venvVoicePy = path.join(WORKSPACE_ROOT, ".venv-voice", "Scripts", "python.exe");
    const venvMainPy = path.join(WORKSPACE_ROOT, ".venv", "Scripts", "python.exe");
    const pyExe = fs.existsSync(venvVoicePy) ? venvVoicePy : (fs.existsSync(venvMainPy) ? venvMainPy : "python");
    const pyArgs = [
      scriptPath,
      "--no-reexec",
      "--daemon",
      "--series",
      this.seriesSlug,
      "--episode",
      this.episodeId,
    ];
    if (this.isDraft) pyArgs.push("--draft");
    if (this.allowWatermark) pyArgs.push("--allow-watermark");

    try {
      this.child = spawn(pyExe, pyArgs, {
        cwd: WORKSPACE_ROOT,
        stdio: ["pipe", "pipe", "pipe"],
      });
    } catch (err) {
      console.warn(`  ⚠ [STREAM-GPU] Could not spawn sidecar (${err.message || err}) — continuing without streaming postproc.`);
      return false;
    }

    let resolveReady;
    this.readyPromise = new Promise((res) => {
      resolveReady = res;
    });

    this.child.stdout.setEncoding("utf8");
    this.child.stdout.on("data", (chunk) => {
      this.stdoutBuf += chunk;
      let nl;
      while ((nl = this.stdoutBuf.indexOf("\n")) >= 0) {
        const line = this.stdoutBuf.slice(0, nl).trim();
        this.stdoutBuf = this.stdoutBuf.slice(nl + 1);
        if (!line.startsWith(STREAM_IPC_PREFIX)) continue;
        try {
          const msg = JSON.parse(line.slice(STREAM_IPC_PREFIX.length));
          if (msg.event === "ready") {
            this.ready = true;
            console.log(
              `⚡ [STREAM-GPU] Local GPU sidecar ready (gpu=${msg.gpu || "CPU"}, voice_lock=${Boolean(msg.voice_lock_enabled)}) — running 04d QC + BS-RoFormer/RVC + ASR + trim asynchronously!`
            );
            resolveReady(true);
            continue;
          }
          const reqId = msg.req_id;
          if (reqId !== undefined && this.pending.has(reqId)) {
            const { resolve } = this.pending.get(reqId);
            this.pending.delete(reqId);
            resolve(msg);
          }
        } catch {}
      }
    });

    this.child.stderr.setEncoding("utf8");
    this.child.stderr.on("data", (chunk) => {
      for (const ln of String(chunk || "").split(/\r?\n/)) {
        const trimmed = ln.trim();
        if (trimmed && /\[stream-gpu\]|\[05c\]|error|traceback/i.test(trimmed)) {
          console.log(`    [stream-gpu] ${trimmed.slice(0, 180)}`);
        }
      }
    });

    this.child.on("exit", (code) => {
      this.closed = true;
      if (!this.ready) resolveReady(false);
      for (const [, { resolve }] of this.pending) {
        resolve({ ok: false, qc_pass: true, should_reroll: false, errors: [`sidecar exited (code=${code})`] });
      }
      this.pending.clear();
    });

    const ok = await Promise.race([this.readyPromise, sleep(25000).then(() => false)]);
    if (!ok) {
      console.warn("  ⚠ [STREAM-GPU] Sidecar did not report ready within 25s — continuing Flow video render without streaming postproc.");
      this.kill();
      return false;
    }
    return true;
  }

  sendRequest(payload, timeoutMs = 240000) {
    if (!this.ready || this.closed || !this.child?.stdin?.writable) {
      return Promise.resolve({ ok: false, qc_pass: true, should_reroll: false, summary: "sidecar unavailable" });
    }
    const reqId = ++this.reqSeq;
    const msg = { ...payload, req_id: reqId };
    return new Promise((resolve) => {
      const timer = setTimeout(() => {
        if (this.pending.has(reqId)) {
          this.pending.delete(reqId);
          resolve({ ok: false, qc_pass: true, should_reroll: false, summary: "sidecar timeout (non-fatal)" });
        }
      }, timeoutMs);
      this.pending.set(reqId, {
        resolve: (res) => {
          clearTimeout(timer);
          resolve(res);
        },
      });
      try {
        this.child.stdin.write(JSON.stringify(msg) + "\n");
      } catch {
        clearTimeout(timer);
        this.pending.delete(reqId);
        resolve({ ok: false, qc_pass: true, should_reroll: false, summary: "sidecar stdin error" });
      }
    });
  }

  processClip({ jobId, shotId, mp4Path, isBridge = false }) {
    return this.sendRequest({
      cmd: "process",
      job_id: jobId,
      shot_id: shotId,
      mp4_path: mp4Path,
      is_bridge: Boolean(isBridge),
    });
  }

  async finalize() {
    if (!this.ready || this.closed) return null;
    const res = await this.sendRequest({ cmd: "finalize" }, 300000);
    await sleep(300);
    this.kill();
    return res;
  }

  kill() {
    if (this.child && !this.closed) {
      try {
        this.child.kill();
      } catch {}
    }
    this.closed = true;
    this.ready = false;
  }
}

const _browserUiLockChains = new Map();
function withBrowserUiLock(browserKey, fn) {
  if (!browserKey) return fn();
  const prev = _browserUiLockChains.get(browserKey) || Promise.resolve();
  const next = prev.catch(() => {}).then(() => fn());
  _browserUiLockChains.set(browserKey, next.catch(() => {}));
  return next;
}

function expandEnvVarsWin(str) {
  return String(str || "").replace(/%([^%]+)%/g, (_, name) => process.env[name] || `%${name}%`);
}

function readChromeProfileEmails(profileDir) {
  if (!profileDir) return [];
  try {
    const prefPath = path.join(expandEnvVarsWin(profileDir), "Default", "Preferences");
    if (!fs.existsSync(prefPath)) return [];
    const j = JSON.parse(fs.readFileSync(prefPath, "utf8"));
    return (j.account_info || []).map((a) => String(a.email || "").trim().toLowerCase()).filter(Boolean);
  } catch {
    return [];
  }
}

async function verifyExpectedGoogleAccount(page, spec) {
  const expected = String(spec?.expected_email || "").trim().toLowerCase();
  if (!expected) return;
  const profileEmails = readChromeProfileEmails(spec.profile_dir);
  const domEmails = await page
    .evaluate(() => {
      const found = [];
      for (const el of document.querySelectorAll('[aria-label*="@"], [title*="@"]')) {
        const txt = `${el.getAttribute("aria-label") || ""} ${el.getAttribute("title") || ""}`;
        const ms = txt.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g) || [];
        for (const m of ms) found.push(m.toLowerCase());
      }
      return Array.from(new Set(found));
    })
    .catch(() => []);
  const allSeen = Array.from(new Set([...domEmails, ...profileEmails]));
  if (allSeen.length > 0 && !allSeen.includes(expected)) {
    throw new Error(
      `[GUARDRAIL STOP] Wrong Google account signed in for '${spec.id}': expected '${expected}', found ${JSON.stringify(allSeen)}!`
    );
  }
}

function normalizeFlowProjectUrl(url) {
  const m = String(url || "").match(/^(https:\/\/flow\.google\.com\/(?:u\/\d+\/)?project\/[^/?#]+)/i);
  return m ? m[1] : String(url || "");
}

function extractFlowProjectUuid(url) {
  const m = String(url || "").match(/\/project\/([^/?#]+)/i);
  return m ? m[1] : null;
}

async function createNewFlowProjectPage(context, existingUuids, basePage = null) {
  const page = basePage || (await context.newPage());
  await page.bringToFront().catch(() => {});
  await page.goto("https://flow.google.com", { waitUntil: "domcontentloaded", timeout: 60000 });
  await sleep(2200);
  await dismissOverlays(page);
  await checkAntiBotOrRateLimit(page);

  const curUuid = extractFlowProjectUuid(page.url());
  if (curUuid && !existingUuids.has(curUuid)) {
    return page;
  }

  const newProjSel =
    'button:has-text("Dự án mới"):visible, button:has-text("New project"):visible, a:has-text("Dự án mới"):visible, a:has-text("New project"):visible, button[aria-label*="New project"]:visible, button[aria-label*="Dự án mới"]:visible';
  let newProjBtn = page.locator(newProjSel).first();

  if ((await newProjBtn.count().catch(() => 0)) === 0) {
    const projectsTab = page
      .locator('button:has-text("grid_view"):visible, button:has-text("Dự án"):visible, button:has-text("Projects"):visible')
      .first();
    if ((await projectsTab.count().catch(() => 0)) > 0) {
      await projectsTab.click({ timeout: 5000 }).catch(() => {});
      await sleep(1500);
    }
    newProjBtn = page.locator(newProjSel).first();
    if ((await newProjBtn.count().catch(() => 0)) === 0) {
      await newProjBtn.waitFor({ state: "visible", timeout: 6000 }).catch(() => {});
    }
  }

  let clickedCreate = false;
  if ((await newProjBtn.count().catch(() => 0)) > 0) {
    await newProjBtn.click({ timeout: 5000 }).catch(() => {});
    clickedCreate = true;
    const tWait = Date.now();
    while (Date.now() - tWait < 8000) {
      await sleep(700);
      const u = extractFlowProjectUuid(page.url());
      if (u && !existingUuids.has(u)) {
        return page;
      }
    }
  }

  // Fallback: click 'Create Image' / 'Tạo hình ảnh' on Flow home page which spawns a fresh /project/<uuid> workspace
  if (!extractFlowProjectUuid(page.url()) || existingUuids.has(extractFlowProjectUuid(page.url()))) {
    const quickWorkflowTab = page.locator('button:has-text("Quy trình nhanh"):visible, button:has-text("Quick workflows"):visible').first();
    if ((await quickWorkflowTab.count().catch(() => 0)) > 0) {
      await quickWorkflowTab.click({ timeout: 4000 }).catch(() => {});
      await sleep(1000);
    }
    const createImgBtn = page
      .locator('button:has-text("Create Image"):visible, button:has-text("Tạo hình ảnh"):visible')
      .first();
    if ((await createImgBtn.count().catch(() => 0)) > 0) {
      await createImgBtn.click({ timeout: 5000 }).catch(() => {});
      clickedCreate = true;
    }
  }

  if (!clickedCreate) {
    throw new Error(`Could not find 'New project' / 'Dự án mới' or 'Create Image' button on ${page.url()} — ensure Google account is signed into Google Flow.`);
  }

  const t0 = Date.now();
  while (Date.now() - t0 < 25000) {
    await sleep(800);
    const u = extractFlowProjectUuid(page.url());
    if (u && !existingUuids.has(u)) {
      return page;
    }
  }
  throw new Error(`Timed out waiting for new Flow /project/<uuid> URL (stuck at ${page.url()})`);
}

async function ensureMultiProjectPages(context, spec, desiredProjects, browser = null, useSeparateWindows = true) {
  const targetCount = Math.max(1, Math.min(3, Number(desiredProjects || 1)));
  const pages = context.pages();
  const seenUuids = new Set();
  const chosenEntries = [];

  const registerUrl = (url, pageRef = null) => {
    const uuid = extractFlowProjectUuid(url);
    if (!uuid || seenUuids.has(uuid)) return false;
    seenUuids.add(uuid);
    chosenEntries.push({ url, uuid, page: pageRef });
    return true;
  };

  for (const p of pages) {
    if (isFlowProjectUrl(p.url())) {
      registerUrl(p.url(), p);
    }
  }
  const cfgUrls = [
    ...(Array.isArray(spec.project_urls) ? spec.project_urls : []),
    ...(spec.project_url ? [spec.project_url] : []),
  ];
  for (const u of cfgUrls) {
    if (chosenEntries.length >= targetCount) break;
    if (isFlowProjectUrl(u)) {
      registerUrl(u, null);
    }
  }

  let reusableLanding = pages.find((p) => !isFlowProjectUrl(p.url()) && p.url().includes("flow.google.com")) || (!chosenEntries.length ? pages[0] : null);
  while (chosenEntries.length < targetCount) {
    const createdPage = await createNewFlowProjectPage(context, seenUuids, reusableLanding);
    reusableLanding = null;
    registerUrl(createdPage.url(), createdPage);
  }

  // Close any leftover /chat/ or duplicate-UUID tabs so strictly targetCount clean /project/<uuid> gallery slots stay open
  const keptPages = new Set(chosenEntries.map((e) => e.page).filter(Boolean));
  for (const p of context.pages()) {
    if (keptPages.has(p) || p === reusableLanding) continue;
    const u = p.url();
    if (/\/project\/[^/?#]+\/chat\//i.test(u) || (isFlowProjectUrl(u) && !keptPages.has(p))) {
      await p.close().catch(() => {});
    }
  }

  const wantsSplitWindows = Boolean(useSeparateWindows && targetCount > 1 && browser);
  const browserCdp = wantsSplitWindows ? await browser.newBrowserCDPSession().catch(() => null) : null;
  const usedWindowIds = new Set();

  const getPageWindowInfo = async (pageRef) => {
    if (!browserCdp || !pageRef) return null;
    let pSess = null;
    try {
      pSess = await context.newCDPSession(pageRef);
      const { targetInfo } = await pSess.send("Target.getTargetInfo");
      const targetId = targetInfo?.targetId;
      if (!targetId) return null;
      const win = await browserCdp.send("Browser.getWindowForTarget", { targetId });
      return { targetId, windowId: win?.windowId ?? null, bounds: win?.bounds || null };
    } catch {
      return null;
    } finally {
      if (pSess) await pSess.detach().catch(() => {});
    }
  };

  const tileWindow = async (windowId, slotIdx) => {
    if (!browserCdp || windowId == null) return;
    await browserCdp.send("Browser.setWindowBounds", { windowId, bounds: { windowState: "normal" } }).catch(() => {});
    await browserCdp
      .send("Browser.setWindowBounds", {
        windowId,
        bounds: {
          left: 20 + (slotIdx % 3) * 440,
          top: 24 + (slotIdx % 2) * 32,
          width: 980,
          height: 900,
        },
      })
      .catch(() => {});
  };

  const openPageInSeparateWindow = async (cleanUrl, slotIdx, oldDuplicatePage = null) => {
    if (!browserCdp) return null;
    try {
      const beforePages = new Set(context.pages());
      const created = await browserCdp.send("Target.createTarget", {
        url: cleanUrl,
        newWindow: true,
        background: false,
      });
      const targetId = created?.targetId;
      let newPage = null;
      const tStart = Date.now();
      while (Date.now() - tStart < 5000) {
        const added = context.pages().filter((cand) => !beforePages.has(cand));
        if (added.length === 1) {
          newPage = added[0];
          break;
        }
        if (added.length > 1) {
          newPage = added.find((cand) => normalizeFlowProjectUrl(cand.url()) === cleanUrl) || added[added.length - 1];
          break;
        }
        await sleep(150);
      }
      if (!newPage) return null;
      if (oldDuplicatePage && oldDuplicatePage !== newPage) {
        await oldDuplicatePage.close().catch(() => {});
      }
      let winId = null;
      if (targetId) {
        const win = await browserCdp.send("Browser.getWindowForTarget", { targetId }).catch(() => null);
        winId = win?.windowId ?? null;
      } else {
        const info = await getPageWindowInfo(newPage);
        winId = info?.windowId ?? null;
      }
      if (winId != null) {
        usedWindowIds.add(winId);
        await tileWindow(winId, slotIdx);
      }
      await newPage.waitForLoadState("domcontentloaded", { timeout: 60000 }).catch(() => {});
      return { page: newPage, separateWindow: winId != null };
    } catch {
      return null;
    }
  };

  const result = [];
  try {
    for (let i = 0; i < targetCount; i++) {
      const entry = chosenEntries[i];
      let p = entry.page;
      const cleanUrl = normalizeFlowProjectUrl(entry.url);
      let slotSeparateWindow = false;

      if (browserCdp) {
        const existingInfo = p ? await getPageWindowInfo(p) : null;
        if (p && existingInfo && existingInfo.windowId != null && !usedWindowIds.has(existingInfo.windowId)) {
          usedWindowIds.add(existingInfo.windowId);
          await tileWindow(existingInfo.windowId, i);
          slotSeparateWindow = true;
          if (normalizeFlowProjectUrl(p.url()) !== p.url()) {
            await p.goto(cleanUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
          }
        } else {
          const splitRes = await openPageInSeparateWindow(cleanUrl, i, p);
          if (splitRes?.page) {
            p = splitRes.page;
            slotSeparateWindow = Boolean(splitRes.separateWindow);
          } else {
            if (!p) {
              p = reusableLanding || (await context.newPage());
              reusableLanding = null;
              await p.goto(cleanUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
            } else if (normalizeFlowProjectUrl(p.url()) !== p.url()) {
              await p.goto(cleanUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
            }
            slotSeparateWindow = false;
          }
        }
      } else {
        if (!p) {
          p = reusableLanding || (await context.newPage());
          reusableLanding = null;
          await p.goto(cleanUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
        } else if (normalizeFlowProjectUrl(p.url()) !== p.url()) {
          await p.goto(cleanUrl, { waitUntil: "domcontentloaded", timeout: 60000 });
        }
      }

      await p.bringToFront().catch(() => {});
      await sleep(1000);
      await dismissOverlays(p);
      await closeRightAgentSidebar(p);
      await ensureDirectStudioMode(p, spec?.cdp_url || "default");
      await checkAntiBotOrRateLimit(p);
      result.push({
        page: p,
        projectUrl: normalizeFlowProjectUrl(isFlowProjectUrl(p.url()) ? p.url() : cleanUrl),
        separateWindow: slotSeparateWindow,
      });
    }
  } finally {
    if (browserCdp) await browserCdp.detach().catch(() => {});
  }
  return result;
}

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
  if (chipName.startsWith("GUIDE_")) {
    const rawGuide = chipName.replace(/^GUIDE_/, "");
    if (rawGuide.endsWith("_END")) {
      const sid = rawGuide.replace(/_END$/, "");
      const gEnd = path.join(epDir, "guides_3d", `${sid}_end_guide.png`);
      if (fs.existsSync(gEnd)) return gEnd;
    }
    const gStart = path.join(epDir, "guides_3d", `${rawGuide}_start_guide.png`);
    if (fs.existsSync(gStart)) return gStart;
  }
  if (/^(V\d+)?KF_/.test(chipName)) {
    const rawKf = chipName.replace(/^(V\d+)?KF_/, "").replace(/_EXACT$/, "");
    if (rawKf.endsWith("_END")) {
      const sid = rawKf.replace(/_END$/, "");
      const endPath = path.join(epDir, "renders", `${sid}_end.png`);
      if (fs.existsSync(endPath)) return endPath;
    }
    const kfPath = path.join(epDir, "renders", `${rawKf}_start.png`);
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
  const needsHash =
    /^(V\d+)?KF_/.test(chipName) ||
    chipName.startsWith("GUIDE_") ||
    chipName.startsWith("REF_");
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
        'flow-change-log-modal button:has-text("Bắt đầu"), #changelog-dialog button:has-text("Bắt đầu"), flow-change-log-modal button:has-text("Get started"), .cdk-overlay-pane button:has-text("Get started"), .cdk-overlay-pane button:has-text("Bắt đầu"), .cdk-overlay-pane button:has-text("Got it"), .cdk-overlay-pane button:has-text("Đã hiểu"), .cdk-overlay-pane button:has-text("Continue")'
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

async function checkAntiBotOrRateLimit(page, baseUnusualCount = null) {
  const alertText = await page.evaluate((baseCnt) => {
    const bodyTxt = (document.body?.innerText || "").toLowerCase();
    // Check ONLY live visible toast/snackbar/alert/dialog overlays (ignore stale historical failed cards in project scrollback!)
    const liveAlertEls = Array.from(
      document.querySelectorAll('.mat-mdc-snack-bar-container, [role="alert"], [role="alertdialog"], mat-dialog-container, .cdk-overlay-container')
    );
    const liveAlertTxt = liveAlertEls
      .filter((el) => {
        const cs = getComputedStyle(el);
        const r = el.getBoundingClientRect();
        return cs.display !== "none" && cs.visibility !== "hidden" && r.width > 10 && r.height > 10;
      })
      .map((el) => el.innerText || "")
      .join(" ")
      .toLowerCase();
    if (/hoạt động bất thường|unusual activity/i.test(liveAlertTxt)) {
      return "Google Flow displayed live 'hoạt động bất thường' rate-limit alert.";
    }
    if (typeof baseCnt === "number") {
      const curUnusual = (bodyTxt.match(/hoạt động bất thường|unusual activity/gi) || []).length;
      if (curUnusual > baseCnt) {
        return "Google Flow displayed NEW 'hoạt động bất thường' rate-limit card.";
      }
    }
    if (/không đủ tín dụng|hết tín dụng|not enough credits|out of credits|insufficient credits/i.test(liveAlertTxt)) {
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
  }, baseUnusualCount);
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

const _verifiedStudioSettingsBrowsers = new Set();

async function ensureDirectStudioMode(page, browserSessionKey = "") {
  // Brand-new Google Flow accounts default to:
  //   1. "Sử dụng Tác nhân Flow mới" / "Use new Flow Agent" = ON (hiding direct Settings trigger & defaulting to 16:9 x2 + Confirm Always!)
  //   2. "Trả về video không có âm thanh" / "Return video without audio" = ON (muting ALL Phase 2 Omni native-voice videos!)
  // Enforce BOTH OFF (and Visible Watermark OFF on Ultra) inside flow-settings-dialog once per browser session or whenever direct Settings trigger is hidden!
  const hasSettings = await page
    .evaluate(() => {
      const s =
        document.querySelector('button[aria-label="Điều kiện kích hoạt cài đặt"]') ||
        document.querySelector('button[aria-label="Settings trigger"]');
      return Boolean(s && s.getBoundingClientRect().width > 10);
    })
    .catch(() => false);

  const sessionKey = browserSessionKey || "default";
  const needSettingsAudit = !hasSettings || !_verifiedStudioSettingsBrowsers.has(sessionKey);

  if (needSettingsAudit) {
    const railSettingsBtn = page
      .locator(
        'flow-agent-centric-rail-footer button[aria-label="Cài đặt"]:visible, flow-agent-centric-rail-footer button[aria-label="Settings"]:visible, button[aria-label="Cài đặt"]:visible, button[aria-label="Settings"]:visible'
      )
      .first();
    if ((await railSettingsBtn.count().catch(() => 0)) > 0) {
      await railSettingsBtn.click({ force: true, timeout: 4000 }).catch(() => {});
      await sleep(700);
      const changed = await page
        .evaluate(() => {
          const containers = Array.from(document.querySelectorAll('flow-settings-dialog, .cdk-overlay-pane, [role="dialog"]'));
          if (containers.length === 0) return { opened: false, toggled: [] };
          const toggled = [];
          const seen = new Set();
          for (const dlg of containers) {
            const switches = Array.from(dlg.querySelectorAll('button[role="switch"], [role="switch"]'));
            for (const sw of switches) {
              if (seen.has(sw)) continue;
              seen.add(sw);
              const lbl = (sw.getAttribute("aria-label") || sw.innerText || "").toLowerCase();
              const isChecked = sw.getAttribute("aria-checked") === "true";
              const isDisabled = sw.hasAttribute("disabled") || sw.getAttribute("aria-disabled") === "true";
              if (!isChecked || isDisabled) continue;
              if (
                lbl.includes("tác nhân flow mới") ||
                lbl.includes("new flow agent") ||
                lbl.includes("không có âm thanh") ||
                lbl.includes("without audio") ||
                lbl.includes("hình mờ") ||
                lbl.includes("watermark")
              ) {
                sw.click();
                toggled.push(sw.getAttribute("aria-label") || lbl);
              }
            }
          }
          return { opened: true, toggled };
        })
        .catch(() => ({ opened: false, toggled: [] }));
      _verifiedStudioSettingsBrowsers.add(sessionKey);
      if (changed.toggled.length > 0) {
        console.log(`  ⚙ Disabled Flow account switches: ${changed.toggled.join(" | ")}`);
        await sleep(1200);
      }
      const closeBtn = page.locator('flow-settings-dialog button[aria-label="Đóng"], flow-settings-dialog button[aria-label="Close"]').first();
      if ((await closeBtn.count().catch(() => 0)) > 0) {
        await closeBtn.click({ force: true, timeout: 2500 }).catch(() => {});
      } else {
        await page.keyboard.press("Escape").catch(() => {});
      }
      await sleep(700);
    }
  }

  // Re-check direct Settings trigger; fall back to Flow Agent spark toggle ONLY when not already spark_off
  const hasSettingsAfter = await page
    .evaluate(() => {
      const s =
        document.querySelector('button[aria-label="Điều kiện kích hoạt cài đặt"]') ||
        document.querySelector('button[aria-label="Settings trigger"]');
      return Boolean(s && !s.hidden && s.getBoundingClientRect().width > 10);
    })
    .catch(() => false);
  if (!hasSettingsAfter) {
    const toggledSpark = await page
      .evaluate(() => {
        const btns = Array.from(document.querySelectorAll("button"));
        const sparkBtn = btns.find((b) => {
          const r = b.getBoundingClientRect();
          if (r.width <= 10 || b.hidden) return false;
          const txt = (b.innerText || "").trim();
          const aria = (b.getAttribute("aria-label") || "").trim();
          return txt === "spark" || ((aria === "Tác nhân Flow" || aria === "Flow Agent") && txt !== "spark_off");
        });
        if (sparkBtn) {
          sparkBtn.click();
          return true;
        }
        return false;
      })
      .catch(() => false);
    if (toggledSpark) {
      await sleep(900);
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

export function resolveJobGenRes(job, optCfg = {}) {
  if (optCfg.explicit_gen_res) {
    return String(optCfg.explicit_gen_res).trim().toLowerCase();
  }
  const baseRes = String(optCfg.video_generation_resolution || "360p").trim().toLowerCase();
  if (optCfg.auto_per_shot_recommended_gen_res !== false && job) {
    if (String(job.recommendedGenRes || "").trim().toLowerCase() === "720p") {
      return "720p";
    }
    // Backward-compatible fallback for older manifests exported before small_speaker_mouth tagging
    if (job.videoRenderTier === "OMNI_FLASH_DIALOGUE" && !job.recommendedGenResReason) {
      const promptStr = String(job.prompt || "");
      const spClause = promptStr.split(/speaks clearly/i)[0] || "";
      const isPerchOrMacro = /HIGH_ANGLE_PERCH|MACRO_INSERT|perched\s+high\s+on\s+the\s+TV|on\s+top\s+of\s+the\s+right-wall\s+low\s+oak\s+TV/i.test(spClause);
      if (
        !isPerchOrMacro &&
        /\b(orange\s+(?:striped\s+)?(?:matte\s+plasticine\s+)?clay\s+cat|yellow\s+(?:rural\s+)?(?:bipedal\s+)?clay\s+puppy|@MuopCam|@CauVang)\b/i.test(
          spClause.slice(-360)
        )
      ) {
        return "720p";
      }
    }
  }
  return baseRes;
}

function prepareJobForVideoMode(job, phase, videoMode = "frames") {
  if (phase !== "videos") return job;
  const isBridgeFirstLast = job.videoRenderTier === "VEO_BRIDGE_FIRST_LAST" && (job.chips || []).length === 2;
  if (isBridgeFirstLast) {
    return { ...job, useFramesMode: true };
  }
  const kfOnly = (job.chips || []).filter((c) => /^(V\d+)?KF_/.test(c));
  const voiceOrigin =
    (job.chips || []).find((c) => String(c || "").startsWith("VOICE_")) ||
    job.voiceChip ||
    job.affinitySpeaker ||
    null;

  if (videoMode === "ingredients") {
    if (job.videoRenderTier === "OMNI_FLASH_DIALOGUE" && voiceOrigin) {
      return {
        ...job,
        useFramesMode: false,
        forceFramesMode: false,
        affinitySpeaker: voiceOrigin,
        chips: kfOnly.length > 0 ? [kfOnly[0], voiceOrigin] : job.chips,
        prompt: job.rawIngredientsPrompt || job.prompt,
      };
    }
    return { ...job, useFramesMode: (job.chips || []).length === 1, affinitySpeaker: voiceOrigin };
  }

  const wantFrames =
    videoMode === "frames" ||
    (videoMode === "auto" && (Boolean(job.forceFramesMode) || Boolean(job.useFramesMode) || (job.chips || []).length === 1));
  if (!wantFrames) {
    return { ...job, affinitySpeaker: voiceOrigin };
  }
  const cleanPrompt = String(job.prompt || "")
    .replace(/@VOICE_[A-Z0-9_]+\s*/g, "")
    .replace(/\s{2,}/g, " ")
    .trim();
  return {
    ...job,
    useFramesMode: true,
    affinitySpeaker: voiceOrigin,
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
    if (tier === "VEO_BRIDGE_FIRST_LAST") {
      if (chips.length !== 2 || !/^(V\d+)?KF_/.test(chips[0]) || !/^(V\d+)?KF_/.test(chips[1])) {
        throw new Error(
          `[CREDIT SHIELD ABORT] ${job.shotId}: VEO_BRIDGE_FIRST_LAST requires [KF_<start>, KF_<end>], got ${JSON.stringify(chips)}`
        );
      }
    } else if (chips.length !== 1 || !/^(V\d+)?KF_/.test(chips[0])) {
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

  const cfgMode = String(studioCfg?.director_and_grid_defaults?.grid_execution_mode || "solo").toLowerCase();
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

async function configureFlowSettings(page, phase, aspectRatio = "9:16", durationSec = 8, isSilentVideo = false, optCfg = {}, isDialogueShot = false) {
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
    (labelNow.includes(wantAspectToken) || labelNow.includes(aspectRatio)) &&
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
    const uiCreditsImg = await readComposerUiCreditCost(page);
    await dismissOverlays(page);

    // Post-configuration HARD CREDIT SHIELD VERIFICATION for Phase 1 Images!
    const verifiedLabel = ((await settingsBtn.innerText().catch(() => "")) || "").toLowerCase().replace(/\s+/g, " ");
    console.log(`  🎨 Phase 1 Settings verified: ${verifiedLabel}${uiCreditsImg !== null ? ` (${uiCreditsImg} cr)` : ""}`);
    if (optCfg.enforce_x1_output_count !== false && /\bx[2-9]\b/i.test(verifiedLabel)) {
      throw new Error(`[CREDIT SHIELD ABORT] Settings still show multi-output '${verifiedLabel}' instead of x1!`);
    }
    if (!verifiedLabel.includes(wantAspectToken) && !verifiedLabel.includes(aspectRatio)) {
      throw new Error(`[CREDIT SHIELD ABORT] Flow aspect ratio mismatch! Wanted '${aspectRatio}' (${wantAspectToken}), got '${verifiedLabel}'`);
    }
    return { uiCredits: uiCreditsImg, genRes: "2K", verifiedLabel };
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
    // Enforce Fast / Flash / Lite model FIRST (`Omni 1.2 Flash` supports 360p + 720p in both Ingredients and Frames modes; at 720p, non-dialogue silent/BRIDGE Frames use `Veo 3.1 - Lite` / `Veo 3.1 - Fast`; NEVER Quality/Pro!)
    const targetGenRes = String(optCfg.video_generation_resolution || "360p").trim().toLowerCase();
    const preferOmni = isDialogueShot || !isSilentVideo || (targetGenRes === "360p" && optCfg.prefer_omni_for_360p_silent !== false);
    if (optCfg.enforce_fast_flash_model_only !== false) {
      let modelDrop = page
        .locator(
          '.cdk-overlay-pane button[aria-label="Chọn nhóm mô hình"], .cdk-overlay-pane button[aria-label="Select model family"], .cdk-overlay-pane button:has-text("Omni"), .cdk-overlay-pane button:has-text("Veo"), .cdk-overlay-pane button:has-text("Quality")'
        )
        .first();
      if ((await modelDrop.count()) === 0) {
        modelDrop = page.locator('.cdk-overlay-pane [role="combobox"]').first();
      }
      if ((await modelDrop.count()) > 0) {
        const dropTxt = ((await modelDrop.innerText().catch(() => "")) || "").toLowerCase();
        const wantModelTokens = preferOmni ? ["omni 1.2 flash"] : ["veo 3.1 - fast", "veo 3.1 - lite"];
        const hasWanted = wantModelTokens.some((tok) => dropTxt.includes(tok)) && !dropTxt.includes("lower priority");
        if (!hasWanted) {
          await modelDrop.click({ timeout: 3000 }).catch(() => {});
          await sleep(350);
          const preferredOpt = preferOmni
            ? page
                .locator(
                  '[role="menuitem"]:has-text("Omni 1.2 Flash"), [role="option"]:has-text("Omni 1.2 Flash"), [role="menuitem"]:has-text("Veo 3.1 - Fast"), [role="menuitem"]:text-is("Veo 3.1 - Lite")'
                )
                .first()
            : page
                .locator(
                  '[role="menuitem"]:text-is("Veo 3.1 - Lite"), [role="option"]:text-is("Veo 3.1 - Lite"), [role="menuitem"]:has-text("Veo 3.1 - Fast"), [role="option"]:has-text("Veo 3.1 - Fast"), [role="menuitem"]:has-text("Omni 1.2 Flash")'
                )
                .first();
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
    } else {
      // Dec 2026 Flow Omni 1.2 Flash uses 1-second range slider (either min=0..max=12 meaning seconds-3, OR min=3..max=15 meaning literal seconds)
      const durSlider = page
        .locator('.cdk-overlay-pane input[type="range"][aria-label*="Độ dài"], .cdk-overlay-pane input[type="range"][aria-label*="Duration"], .cdk-overlay-pane mat-slider input[type="range"], .cdk-overlay-pane input[type="range"]')
        .first();
      if ((await durSlider.count()) > 0) {
        await durSlider
          .evaluate((inp, targetSec) => {
            const min = Number(inp.min !== "" ? inp.min : 0);
            const max = Number(inp.max !== "" ? inp.max : 12);
            const offset = min === 0 && max <= 12 ? 3 : 0;
            const targetVal = Math.max(min, Math.min(max, Number(targetSec) - offset));
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value")?.set;
            if (setter) setter.call(inp, String(targetVal));
            else inp.value = String(targetVal);
            inp.dispatchEvent(new Event("input", { bubbles: true }));
            inp.dispatchEvent(new Event("change", { bubbles: true }));
          }, durationSec)
          .catch(() => {});
        await sleep(250);
      } else {
        const roleSlider = page.locator('.cdk-overlay-pane [role="slider"]').first();
        if ((await roleSlider.count()) > 0) {
          const steps = Math.max(0, Math.min(12, Number(durationSec) - 3));
          await roleSlider.focus().catch(() => {});
          await page.keyboard.press("Home").catch(() => {});
          for (let k = 0; k < steps; k++) {
            await page.keyboard.press("ArrowRight").catch(() => {});
          }
          await sleep(250);
        }
      }
    }

    const uiCreditsVid = await readComposerUiCreditCost(page);
    await dismissOverlays(page);

    // Post-configuration HARD CREDIT SHIELD VERIFICATION before clicking Generate!
    const verifiedLabel = ((await settingsBtn.innerText().catch(() => "")) || "").toLowerCase().replace(/\s+/g, " ");
    console.log(`  🎬 Phase 2 Settings verified: ${verifiedLabel}${uiCreditsVid !== null ? ` (${uiCreditsVid} cr)` : ""}`);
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
    } else if (targetGenRes === "720p") {
      if (/\b(1080p|4k|2160p)\b/i.test(verifiedLabel)) {
        throw new Error(`[CREDIT SHIELD ABORT] Video generation resolution is '${verifiedLabel}' instead of 720p!`);
      }
      if (genResControlPresent && /\b360p\b/i.test(verifiedLabel) && !verifiedLabel.includes("720p")) {
        throw new Error(`[CREDIT SHIELD ABORT] Settings remained on 360p ('${verifiedLabel}') instead of requested 720p!`);
      }
    }
    return { uiCredits: uiCreditsVid, genRes: targetGenRes, verifiedLabel };
  }
}

function cleanProImageWatermarkIfNeeded(pngPath, isProAccount = false) {
  if (!isProAccount) return;
  try {
    let res = spawnSync(
      "uv",
      ["run", "python", "-m", "flow_watermark_cleaner", "--image", pngPath, "--quiet"],
      { cwd: WORKSPACE_ROOT, encoding: "utf8", timeout: 30000 }
    );
    if (res.status !== 0) {
      res = spawnSync(
        "uv",
        ["run", "python", path.join(WORKSPACE_ROOT, "scripts", "remove_pro_watermark.py"), "--image", pngPath, "--quiet"],
        { cwd: WORKSPACE_ROOT, encoding: "utf8", timeout: 30000 }
      );
    }
    if (res.status === 0 && res.stdout) {
      const lastLine = String(res.stdout).trim().split(/\r?\n/).pop() || "";
      let cleaned = false;
      try {
        cleaned = Boolean(JSON.parse(lastLine)?.cleaned);
      } catch {
        cleaned = lastLine.includes('"cleaned": true');
      }
      if (cleaned) {
        console.log(`    ✨ [04f flow_watermark_cleaner] Auto-cleaned newly generated Pro image ${path.basename(pngPath)}`);
      }
    }
  } catch {}
}

function readComposerUiCreditCostSyncStub() {}
async function readComposerUiCreditCost(page) {
  try {
    return await page.evaluate(() => {
      const panes = Array.from(document.querySelectorAll(".cdk-overlay-pane"));
      for (const pane of panes) {
        const txt = (pane.innerText || "").replace(/\s+/g, " ").trim();
        const m =
          txt.match(/Quá trình tạo sẽ tốn\s+(\d+)\s+tín dụng/i) ||
          txt.match(/(?:Generation\s+)?(?:will\s+cost|costs?|uses?)\s+(\d+)\s+credits?/i);
        if (m) return parseInt(m[1], 10);
        if (/Miễn phí|0\s+tín dụng|0\s+credits?/i.test(txt)) return 0;
      }
      return null;
    });
  } catch {
    return null;
  }
}

async function probeFlowAccountCredits(page) {
  try {
    await dismissOverlays(page);
    const info = await page.evaluate(async () => {
      const btn = document.querySelector(
        '[aria-label="Thông tin về tài khoản"], [aria-label*="Account info" i], .header-user-button'
      );
      if (!btn) return null;
      btn.click();
      await new Promise((r) => setTimeout(r, 750));
      const overlays = Array.from(document.querySelectorAll('.cdk-overlay-pane, [role="menu"], [role="dialog"]'))
        .map((e) => (e.innerText || "").trim())
        .filter(Boolean);
      for (const closeBtn of document.querySelectorAll(".cdk-overlay-pane button")) {
        if ((closeBtn.innerText || "").trim() === "close") closeBtn.click();
      }
      const joined = overlays.join("\n");
      const balMatch = joined.match(
        /(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(?:tín dụng\s+Google\s+Flow|Google\s+Flow\s+credits?)/i
      );
      const balance = balMatch ? parseInt(balMatch[1].replace(/[.,\s]/g, ""), 10) : null;
      const tierMatch = joined.match(/\b(ULTRA|PRO)\b/);
      const resetMatch = joined.match(/(?:Đặt lại[^\n]+|Resets[^\n]+)/i);
      const emailMatch = joined.match(/[\w.+-]+@[\w.-]+\.[a-z]{2,}/i);
      return {
        balance,
        tier: tierMatch ? tierMatch[1].toUpperCase() : null,
        resetInfo: resetMatch ? resetMatch[0].trim() : "",
        email: emailMatch ? emailMatch[0].trim() : null,
      };
    });
    await page.keyboard.press("Escape").catch(() => {});
    return info;
  } catch {
    return null;
  }
}

function loadFlowCreditLedger(epDir, seriesSlug, episodeId) {
  const lp = path.join(epDir, ".harness", "flow_credit_ledger.json");
  if (fs.existsSync(lp)) {
    try {
      const parsed = JSON.parse(fs.readFileSync(lp, "utf8"));
      parsed.series_slug = parsed.series_slug || seriesSlug;
      parsed.episode_id = parsed.episode_id || episodeId;
      parsed.accounts = parsed.accounts || {};
      parsed.sessions = parsed.sessions || [];
      parsed.events = parsed.events || [];
      return parsed;
    } catch {}
  }
  return {
    series_slug: seriesSlug,
    episode_id: episodeId,
    updated_at: new Date().toISOString(),
    accounts: {},
    sessions: [],
    events: [],
  };
}

function saveFlowCreditLedger(epDir, ledger) {
  const lp = path.join(epDir, ".harness", "flow_credit_ledger.json");
  fs.mkdirSync(path.dirname(lp), { recursive: true });
  ledger.updated_at = new Date().toISOString();
  fs.writeFileSync(lp, JSON.stringify(ledger, null, 2), "utf8");
}

function appendFlowCreditEvent(epDir, seriesSlug, episodeId, evt) {
  try {
    const ledger = loadFlowCreditLedger(epDir, seriesSlug, episodeId);
    ledger.events.push({
      event_id: `ev_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
      timestamp: new Date().toISOString(),
      ...evt,
    });
    if (evt.account_id) {
      const cur = ledger.accounts[evt.account_id] || {};
      ledger.accounts[evt.account_id] = {
        email: evt.email || cur.email || evt.account_id,
        tier: evt.tier || cur.tier || "ULTRA",
        last_seen_balance: cur.last_seen_balance ?? null,
        reset_info: cur.reset_info || "",
        updated_at: new Date().toISOString(),
      };
    }
    saveFlowCreditLedger(epDir, ledger);
  } catch (e) {
    console.warn(`  ⚠ Could not append Flow credit event: ${e?.message || e}`);
  }
}

function recordFlowAccountSession(epDir, seriesSlug, episodeId, phase, acctId, email, beforeInfo, afterInfo) {
  try {
    const ledger = loadFlowCreditLedger(epDir, seriesSlug, episodeId);
    const balBefore = beforeInfo?.balance ?? null;
    const balAfter = afterInfo?.balance ?? balBefore;
    const cur = ledger.accounts[acctId] || {};
    ledger.accounts[acctId] = {
      email: afterInfo?.email || beforeInfo?.email || email || cur.email || acctId,
      tier: afterInfo?.tier || beforeInfo?.tier || cur.tier || "ULTRA",
      last_seen_balance: balAfter ?? cur.last_seen_balance ?? null,
      reset_info: afterInfo?.resetInfo || beforeInfo?.resetInfo || cur.reset_info || "",
      updated_at: new Date().toISOString(),
    };
    if (balBefore !== null && balAfter !== null) {
      ledger.sessions.push({
        session_id: `sess_${Date.now()}_${acctId}`,
        timestamp: new Date().toISOString(),
        phase,
        account_id: acctId,
        email: ledger.accounts[acctId].email,
        balance_before: balBefore,
        balance_after: balAfter,
        dom_balance_delta: Math.max(0, balBefore - balAfter),
      });
    }
    saveFlowCreditLedger(epDir, ledger);
  } catch {}
}

async function openAssetPicker(page, slotMode = false) {
  await dismissOverlays(page);
  await ensureDirectStudioMode(page);
  const normSlot = slotMode === "end" ? "end" : (slotMode ? "start" : "ingredients");
  for (let openTry = 0; openTry < 3; openTry++) {
    await page.evaluate((slot) => {
      if (slot === "end") {
        const endBtns = Array.from(document.querySelectorAll("button")).filter((b) => {
          const r = b.getBoundingClientRect();
          const t = (b.innerText || "").trim();
          return r.width > 10 && r.y > window.innerHeight * 0.5 && (t === "Kết thúc" || t === "End");
        });
        if (endBtns.length > 0) {
          endBtns[0].click();
          return;
        }
      }
      if (slot === "start") {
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
    }, normSlot);
    await sleep(550);
    if ((await page.locator("flow-add-menu-popover-content, .cdk-overlay-pane input").count()) > 0) return true;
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
    const paneInput = page.locator("flow-add-menu-popover-content input, .cdk-overlay-pane input").first();
    if ((await paneInput.count()) > 0) {
      await paneInput.fill(chipName);
      await sleep(850);
      const exists = await page.evaluate(({ target, videoOnly }) => {
        const pane =
          document.querySelector("flow-add-menu-popover-content") ||
          Array.from(document.querySelectorAll(".cdk-overlay-pane")).find((p) => p.querySelector("input")) ||
          document.querySelector(".cdk-overlay-pane");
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
  const clearSearch = page.locator("flow-add-menu-popover-content input, .cdk-overlay-pane input").first();
  if ((await clearSearch.count()) > 0) {
    await clearSearch.fill("");
    await sleep(350);
  }
  const uploadBtn = page
    .locator('flow-add-menu-popover-content button:has-text("Tải nội dung nghe nhìn lên"), .cdk-overlay-pane button:has-text("Tải nội dung nghe nhìn lên"), flow-add-menu-popover-content button:has-text("Upload media"), .cdk-overlay-pane button:has-text("Upload media"), .cdk-overlay-pane button:has-text("Upload")')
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
      const pInput = page.locator("flow-add-menu-popover-content input, .cdk-overlay-pane input").first();
      if ((await pInput.count()) > 0) {
        await pInput.fill(chipName).catch(() => {});
        await sleep(850);
        foundInPicker = await page.evaluate(({ target, videoOnly }) => {
          const pane =
            document.querySelector("flow-add-menu-popover-content") ||
            Array.from(document.querySelectorAll(".cdk-overlay-pane")).find((p) => p.querySelector("input")) ||
            document.querySelector(".cdk-overlay-pane");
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

/**
 * Compute per-worker room/cast affinity shards so shots sharing VOICE_* or REF_SET_* chips
 * land on the same worker (minimizing cross-account/cross-project uploads) while keeping
 * work balance within ~15% and supporting work-stealing spillover at runtime.
 */
export function assignAffinityShards(items, workerCount, phase = "videos", enableAffinity = true) {
  const list = Array.isArray(items) ? items : [];
  const wCount = Math.max(1, Number(workerCount || 1));
  const shards = Array.from({ length: wCount }, () => []);

  const getJob = (it) => (it && it.job ? it.job : it || {});
  const getChips = (it) => (Array.isArray(getJob(it).chips) ? getJob(it).chips : []);
  const getReusableChips = (it) => getChips(it).filter((c) => /^(VOICE_|REF_)/.test(String(c || "")));
  const getWeight = (it) => {
    const j = getJob(it);
    if (phase === "videos") return Math.max(1, Number(j.durationBucketSec || 6));
    return j.isGridJob ? 1.4 : 1.0;
  };
  const getAffinityKey = (it) => {
    const chips = getChips(it);
    if (phase === "videos") {
      const voice = chips.find((c) => String(c || "").startsWith("VOICE_")) || getJob(it).affinitySpeaker || getJob(it).voiceChip;
      return voice || "__FRAMES_SILENT__";
    }
    const room = chips.find((c) => /^REF_SET_/i.test(String(c || "")));
    if (room) return room;
    const anyRef = chips.find((c) => /^REF_/i.test(String(c || "")));
    return anyRef || "__SOLO_MISC__";
  };

  if (wCount === 1) {
    shards[0] = [...list];
  } else if (!enableAffinity || list.length <= 1) {
    for (let i = 0; i < list.length; i++) {
      shards[i % wCount].push(list[i]);
    }
  } else {
    const groupsMap = new Map();
    let totalWeight = 0;
    let maxItemWeight = 0;
    for (let origPos = 0; origPos < list.length; origPos++) {
      const item = list[origPos];
      const w = getWeight(item);
      totalWeight += w;
      if (w > maxItemWeight) maxItemWeight = w;
      const key = getAffinityKey(item);
      if (!groupsMap.has(key)) groupsMap.set(key, { key, items: [], weight: 0 });
      const g = groupsMap.get(key);
      g.items.push({ item, origPos, weight: w });
      g.weight += w;
    }

    const avgWeight = totalWeight / wCount;
    const maxShardWeight = Math.max(maxItemWeight, Math.ceil(avgWeight * 1.15));
    const shardWeights = new Array(wCount).fill(0);
    const shardTagged = Array.from({ length: wCount }, () => []);

    const sortedGroups = Array.from(groupsMap.values()).sort((a, b) => b.weight - a.weight);
    const pickLightestShard = () => {
      let best = 0;
      for (let s = 1; s < wCount; s++) {
        if (shardWeights[s] < shardWeights[best]) best = s;
      }
      return best;
    };

    for (const grp of sortedGroups) {
      let targetShard = pickLightestShard();
      for (const entry of grp.items) {
        const minNow = Math.min(...shardWeights);
        if (
          shardTagged[targetShard].length > 0 &&
          shardWeights[targetShard] + entry.weight > maxShardWeight &&
          minNow < avgWeight
        ) {
          targetShard = pickLightestShard();
        }
        shardTagged[targetShard].push(entry);
        shardWeights[targetShard] += entry.weight;
      }
    }

    for (let s = 0; s < wCount; s++) {
      shardTagged[s].sort((a, b) => {
        const ai = a.item?.idx ?? a.origPos;
        const bi = b.item?.idx ?? b.origPos;
        return ai - bi;
      });
      shards[s] = shardTagged[s].map((e) => e.item);
    }
  }

  // Compute round-robin baseline vs affinity unique chip totals for diagnostics
  const rrShards = Array.from({ length: wCount }, () => []);
  for (let i = 0; i < list.length; i++) rrShards[i % wCount].push(list[i]);

  const countUniqueChips = (sh, reusableOnly = false) =>
    sh.map((q) => {
      const set = new Set();
      for (const it of q) {
        const cs = reusableOnly ? getReusableChips(it) : getChips(it);
        for (const c of cs) set.add(c);
      }
      return set.size;
    });

  const perWorkerTotalChips = countUniqueChips(shards, false);
  const perWorkerReusableChips = countUniqueChips(shards, true);
  const rrTotalChips = countUniqueChips(rrShards, false).reduce((a, b) => a + b, 0);
  const rrReusableChips = countUniqueChips(rrShards, true).reduce((a, b) => a + b, 0);
  const totalWorkerChips = perWorkerTotalChips.reduce((a, b) => a + b, 0);
  const totalReusableChips = perWorkerReusableChips.reduce((a, b) => a + b, 0);

  return {
    shards,
    stats: {
      workerCount: wCount,
      perWorkerShots: shards.map((q) => q.length),
      perWorkerTotalChips,
      perWorkerReusableChips,
      totalWorkerChips,
      roundRobinWorkerChips: rrTotalChips,
      savedUploads: Math.max(0, rrTotalChips - totalWorkerChips),
      savedPct: rrTotalChips > 0 ? Math.round(((rrTotalChips - totalWorkerChips) / rrTotalChips) * 1000) / 10 : 0,
      totalReusableChips,
      roundRobinReusableChips: rrReusableChips,
      savedReusableUploads: Math.max(0, rrReusableChips - totalReusableChips),
    },
  };
}

/**
 * Split missing upload descriptors into batches of <= chunkSize while keeping .mp4 (VOICE_*)
 * separate from .png (REF_, KF_, GUIDE_) so image-only batches avoid the 9s video-indexing wait.
 */
export function planUploadChunks(missingItems, chunkSize = 8) {
  const cap = Math.max(1, Math.min(12, Number(chunkSize || 8)));
  const items = Array.isArray(missingItems) ? missingItems : [];
  const videos = items.filter((x) => Boolean(x?.isVideo));
  const images = items.filter((x) => !x?.isVideo);
  const chunks = [];
  for (const bucket of [videos, images]) {
    for (let i = 0; i < bucket.length; i += cap) {
      chunks.push(bucket.slice(i, i + cap));
    }
  }
  return chunks;
}

async function scanPickerMatches(page, targetItems) {
  if (!targetItems || targetItems.length === 0) return [];
  return page
    .evaluate((targets) => {
      const pane =
        document.querySelector("flow-add-menu-popover-content") ||
        Array.from(document.querySelectorAll(".cdk-overlay-pane")).find((p) => p.querySelector("input")) ||
        document.querySelector(".cdk-overlay-pane");
      if (!pane) return [];
      const btnTexts = Array.from(pane.querySelectorAll("button"))
        .map((b) => (b.innerText || b.getAttribute("aria-label") || "").trim().toUpperCase())
        .filter(
          (txt) =>
            txt &&
            !txt.includes("TẢI NỘI DUNG") &&
            !txt.includes("UPLOAD") &&
            !txt.includes("THÊM VÀO") &&
            !txt.includes("ADD TO")
        );
      const found = [];
      for (const item of targets) {
        const upper = String(item.effectiveChip || "").toUpperCase();
        const escaped = upper.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        const re = new RegExp(`(^|[^A-Z0-9_])${escaped}([^A-Z0-9_]|\\.(PNG|MP4)|$)`);
        const hit = btnTexts.some((txt) => {
          if (!re.test(txt)) return false;
          if (item.isVideo && (txt.includes("HÌNH ẢNH") || txt.includes("IMAGE"))) return false;
          return true;
        });
        if (hit) found.push(item.effectiveChip);
      }
      return found;
    }, targetItems)
    .catch(() => []);
}

async function batchPreUploadIngredientsForWorker(worker, shardItems, phase, aspectRatio, optCfg, cli, seriesDir, epDir) {
  if (!cli.batchUpload || !Array.isArray(shardItems) || shardItems.length === 0) {
    return { checked: 0, alreadyPresent: 0, uploaded: 0, chunks: 0 };
  }

  const neededMap = new Map();
  for (const item of shardItems) {
    const runJob = prepareJobForVideoMode(item.job || item, phase, cli.videoMode);
    for (const rawChip of runJob.chips || []) {
      const { effectiveChip, uploadPath } = resolveVersionedChip(rawChip, seriesDir, epDir);
      if (worker.uploadedRegistry.has(effectiveChip) || neededMap.has(effectiveChip)) continue;
      neededMap.set(effectiveChip, {
        rawChip,
        effectiveChip,
        uploadPath,
        isVideo: effectiveChip.startsWith("VOICE_"),
      });
    }
  }

  const neededList = Array.from(neededMap.values());
  if (neededList.length === 0) {
    return { checked: 0, alreadyPresent: 0, uploaded: 0, chunks: 0 };
  }

  const runInsideLock = async () => {
    const page = worker.page;
    if (worker.sharedBrowser) {
      await page.bringToFront().catch(() => {});
      await sleep(200);
    }
    await checkAntiBotOrRateLimit(page);
    await dismissOverlays(page);
    await ensureDirectStudioMode(page, worker.browserKey || worker.id);

    // Ensure picker matches active phase (Frames/Khung hình for frames-mode .png keyframes; Ingredients for VOICE_*.mp4!)
    const useFramesPicker = phase === "videos" && !neededList.some((x) => x.isVideo) && cli.videoMode === "frames";
    if (phase === "images") {
      await configureFlowSettings(page, "images", aspectRatio, 6, false, optCfg, false).catch(() => {});
    } else if (neededList.some((x) => x.isVideo)) {
      await configureFlowSettings(page, "videos", aspectRatio, 6, false, optCfg, true).catch(() => {});
    } else if (useFramesPicker) {
      await configureFlowSettings(page, "videos", aspectRatio, 6, true, optCfg, true).catch(() => {});
      await clearComposer(page).catch(() => {});
    }

    const markHits = (hits) => {
      for (const h of hits || []) worker.uploadedRegistry.set(h, true);
    };
    const getUnmatched = (list) => list.filter((x) => !worker.uploadedRegistry.has(x.effectiveChip));

    // Step 1: Fast bulk presence scan inside a single asset picker session (empty + prefix queries + straggler check)
    const opened = await openAssetPicker(page, useFramesPicker);
    if (opened) {
      const paneInput = page.locator("flow-add-menu-popover-content input, .cdk-overlay-pane input").first();
      if ((await paneInput.count()) > 0) {
        await paneInput.fill("").catch(() => {});
        await sleep(450);
        markHits(await scanPickerMatches(page, getUnmatched(neededList)));

        const prefixes = [];
        if (getUnmatched(neededList).some((x) => x.effectiveChip.startsWith("VOICE_"))) prefixes.push("VOICE_");
        if (getUnmatched(neededList).some((x) => x.effectiveChip.startsWith("REF_"))) prefixes.push("REF_");
        if (getUnmatched(neededList).some((x) => /^(V\d+)?KF_/.test(x.effectiveChip))) prefixes.push("KF_");
        if (getUnmatched(neededList).some((x) => x.effectiveChip.startsWith("GUIDE_"))) prefixes.push("GUIDE_");

        for (const pfx of prefixes) {
          const rem = getUnmatched(neededList);
          if (rem.length === 0) break;
          await paneInput.fill(pfx).catch(() => {});
          await sleep(650);
          markHits(await scanPickerMatches(page, rem));
        }

        // Check any still-unmatched chips individually (handles >30 items in CDK virtual scroll)
        for (const item of getUnmatched(neededList)) {
          await paneInput.fill(item.effectiveChip).catch(() => {});
          await sleep(550);
          markHits(await scanPickerMatches(page, [item]));
        }
      }
      await dismissOverlays(page);
    }

    const missingItems = getUnmatched(neededList);
    const alreadyPresent = neededList.length - missingItems.length;
    if (missingItems.length === 0) {
      console.log(
        `  ⚡ [${worker.id}] Batch Pre-Check: ${neededList.length}/${neededList.length} chip(s) already indexed in Flow (0 uploads needed).`
      );
      return { checked: neededList.length, alreadyPresent, uploaded: 0, chunks: 0 };
    }

    // Validate local paths strictly for chips missing in Flow
    for (const it of missingItems) {
      if (!it.uploadPath || !fs.existsSync(it.uploadPath)) {
        throw new Error(`Missing ingredient '${it.effectiveChip}' in Google Flow AND local file not found: ${it.uploadPath}`);
      }
      if (/\.(mp3|wav|m4a)$/i.test(it.uploadPath)) {
        throw new Error(
          `[FLOW UPLOAD GUARD] Cannot upload raw audio '${path.basename(it.uploadPath)}' directly to Google Flow (ignored by Flow media uploader). Pre-mux '${it.effectiveChip}.mp4' first!`
        );
      }
    }

    const chunks = planUploadChunks(missingItems, cli.batchUploadChunk);
    console.log(
      `  📦 [${worker.id}] Batch Pre-Upload: ${missingItems.length} missing chip(s) (${alreadyPresent} cached) -> ${chunks.length} chunk(s) of <=${cli.batchUploadChunk}...`
    );

    const uploadBtnSel =
      'flow-add-menu-popover-content button:has-text("Tải nội dung nghe nhìn lên"), .cdk-overlay-pane button:has-text("Tải nội dung nghe nhìn lên"), flow-add-menu-popover-content button:has-text("Upload media"), .cdk-overlay-pane button:has-text("Upload media"), .cdk-overlay-pane button:has-text("Upload")';
    const agreeBtnSel =
      '.cdk-overlay-pane button:has-text("I agree"), .cdk-overlay-pane button:has-text("Agree"), .cdk-overlay-pane button:has-text("Accept"), .cdk-overlay-pane button:has-text("Đồng ý"), .cdk-overlay-pane button:has-text("Tiếp tục")';

    let uploadedCount = 0;
    for (let ci = 0; ci < chunks.length; ci++) {
      const chunk = chunks[ci];
      await dismissOverlays(page);
      const upOpen = await openAssetPicker(page, useFramesPicker);
      if (!upOpen) {
        console.warn(`  ⚠ [${worker.id}] Could not open asset picker for batch chunk ${ci + 1}/${chunks.length} — falling back to per-shot upload.`);
        break;
      }
      const clearSearch = page.locator("flow-add-menu-popover-content input, .cdk-overlay-pane input").first();
      if ((await clearSearch.count()) > 0) {
        await clearSearch.fill("").catch(() => {});
        await sleep(300);
      }
      const uploadBtn = page.locator(uploadBtnSel).first();
      const [chooser] = await Promise.all([
        page.waitForEvent("filechooser", { timeout: 10000 }),
        uploadBtn.click({ timeout: 4000 }),
      ]);

      const multiSupported = typeof chooser.isMultiple === "function" ? chooser.isMultiple() : false;
      if (multiSupported || chunk.length === 1) {
        await chooser.setFiles(chunk.length === 1 ? chunk[0].uploadPath : chunk.map((x) => x.uploadPath));
        console.log(
          `    📤 [${worker.id}] Chunk ${ci + 1}/${chunks.length} (${chunk.length} file(s), multi=${multiSupported}): ${chunk.map((x) => x.effectiveChip).join(", ")}`
        );
      } else {
        console.log(
          `    ℹ [${worker.id}] Flow file input is single-file; queuing ${chunk.length} file(s) back-to-back before single index wait...`
        );
        await chooser.setFiles(chunk[0].uploadPath);
        await sleep(1400);
        const agree0 = page.locator(agreeBtnSel).first();
        if ((await agree0.count().catch(() => 0)) > 0) {
          await agree0.click({ force: true, timeout: 3000 }).catch(() => {});
          await sleep(600);
        }
        for (let k = 1; k < chunk.length; k++) {
          await dismissOverlays(page);
          const reOpen = await openAssetPicker(page, useFramesPicker);
          if (!reOpen) break;
          const upBtnK = page.locator(uploadBtnSel).first();
          const [chooserK] = await Promise.all([
            page.waitForEvent("filechooser", { timeout: 10000 }),
            upBtnK.click({ timeout: 4000 }),
          ]);
          await chooserK.setFiles(chunk[k].uploadPath);
          await sleep(1100);
        }
      }

      await sleep(2000);
      const agreeBtn = page.locator(agreeBtnSel).first();
      if ((await agreeBtn.count().catch(() => 0)) > 0) {
        await agreeBtn.click({ force: true, timeout: 3000 }).catch(() => {});
      }

      const hasVideo = chunk.some((x) => x.isVideo);
      await sleep(hasVideo ? 9000 : Math.min(8000, 3500 + chunk.length * 450));
      await dismissOverlays(page);

      // Verify uploaded chips appeared in Flow asset picker (max 8 polls, breaking early once all confirmed)
      for (let idxTry = 0; idxTry < 8; idxTry++) {
        const pendingChunk = getUnmatched(chunk);
        if (pendingChunk.length === 0) break;
        const pOk = await openAssetPicker(page, useFramesPicker);
        if (pOk) {
          const pInput = page.locator("flow-add-menu-popover-content input, .cdk-overlay-pane input").first();
          if ((await pInput.count()) > 0) {
            await pInput.fill("").catch(() => {});
            await sleep(450);
            markHits(await scanPickerMatches(page, pendingChunk));
            const stillLeft = getUnmatched(chunk);
            if (stillLeft.length > 0) {
              const pfx = hasVideo ? "VOICE_" : (stillLeft[0].effectiveChip.startsWith("REF_") ? "REF_" : "KF_");
              await pInput.fill(pfx).catch(() => {});
              await sleep(600);
              markHits(await scanPickerMatches(page, stillLeft));
            }
            for (const lone of getUnmatched(chunk)) {
              await pInput.fill(lone.effectiveChip).catch(() => {});
              await sleep(500);
              markHits(await scanPickerMatches(page, [lone]));
            }
          }
          await dismissOverlays(page);
        }
        if (getUnmatched(chunk).length === 0) break;
        await sleep(2000);
      }

      const confirmedNow = chunk.filter((x) => worker.uploadedRegistry.has(x.effectiveChip)).length;
      uploadedCount += confirmedNow;
      await page.evaluate(() => {
        window.scrollTo(0, 0);
        document.querySelectorAll("*").forEach((el) => {
          if (el.scrollTop > 0) el.scrollTop = 0;
        });
      });
      await sleep(700);
    }

    console.log(
      `  ✔ [${worker.id}] Batch Pre-Upload done: ${uploadedCount}/${missingItems.length} confirmed (+${alreadyPresent} cached).`
    );
    return { checked: neededList.length, alreadyPresent, uploaded: uploadedCount, chunks: chunks.length };
  };

  return withBrowserUiLock(worker.browserKey, runInsideLock);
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

  const paneInput = page.locator("flow-add-menu-popover-content input, .cdk-overlay-pane input").first();
  await paneInput.waitFor({ state: "visible", timeout: 4500 });
  await paneInput.fill(chipName, { timeout: 6000 });
  await sleep(900);

  const wantVideoOnly = chipName.startsWith("VOICE_");
  let clicked = false;
  for (let waitTry = 0; waitTry < 6; waitTry++) {
    clicked = await page.evaluate(({ target, videoOnly }) => {
      const pane =
        document.querySelector("flow-add-menu-popover-content") ||
        Array.from(document.querySelectorAll(".cdk-overlay-pane")).find((p) => p.querySelector("input")) ||
        document.querySelector(".cdk-overlay-pane");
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

const SESSION_SEEN_VIDEO_SHA1 = new Map();

function validateSavedMp4Integrity(mp4Path, job = null) {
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
  let currentSha = null;
  const selfBase = path.basename(mp4Path);
  try {
    currentSha = crypto.createHash("sha1").update(fs.readFileSync(mp4Path)).digest("hex");
    const parentDir = path.dirname(mp4Path);
    for (const f of fs.readdirSync(parentDir)) {
      if (!f.endsWith("_raw.mp4")) continue;
      if (f === selfBase) continue;
      const otherPath = path.join(parentDir, f);
      const otherSha = crypto.createHash("sha1").update(fs.readFileSync(otherPath)).digest("hex");
      SESSION_SEEN_VIDEO_SHA1.set(otherSha, f);
      if (otherSha === currentSha) {
        return `[DUPLICATE VIDEO GUARD] Downloaded MP4 matches existing ${f} (sha1=${currentSha.slice(0, 12)}) — refusing duplicate save!`;
      }
    }
    const prevOwner = SESSION_SEEN_VIDEO_SHA1.get(currentSha);
    if (prevOwner && prevOwner !== selfBase) {
      return `[DUPLICATE VIDEO GUARD] Downloaded MP4 matches previously seen ${prevOwner} in this session (sha1=${currentSha.slice(0, 12)}) — refusing duplicate save!`;
    }
  } catch {}
  if (mp4Path.endsWith("_raw.mp4")) {
    const isDraftDir = /[\\/]renders_draft[\\/]/i.test(mp4Path);
    const rendersRoot = path.join(path.dirname(mp4Path), "..", "renders");
    const kfPath = job?.bridgeStartKeyframe
      ? path.join(rendersRoot, job.bridgeStartKeyframe)
      : mp4Path.replace(/_raw\.mp4$/, "_start.png");
    const endKfPath = job?.bridgeEndKeyframe ? path.join(rendersRoot, job.bridgeEndKeyframe) : "";
    const hasKf = fs.existsSync(kfPath);
    const hasEndKf = Boolean(endKfPath && fs.existsSync(endKfPath));
    try {
      const venvPy = path.join(WORKSPACE_ROOT, ".venv", "Scripts", "python.exe");
      const pyExe = fs.existsSync(venvPy) ? venvPy : "python";
      const pyCode = [
        "import sys, cv2, numpy as np",
        "cap = cv2.VideoCapture(sys.argv[1])",
        "w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)",
        "h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)",
        "tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)",
        "ok, f0 = cap.read()",
        "mae = -1.0",
        "end_mae = -1.0",
        "if len(sys.argv) > 2 and sys.argv[2] and ok and f0 is not None:",
        "    kf = cv2.imread(sys.argv[2])",
        "    if kf is not None:",
        "        a = cv2.resize(f0, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)",
        "        b = cv2.resize(kf, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)",
        "        mae = float(np.mean(np.abs(a - b)))",
        "if len(sys.argv) > 3 and sys.argv[3] and tot > 2:",
        "    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, tot - 2))",
        "    ok2, f_end = cap.read()",
        "    if ok2 and f_end is not None:",
        "        ekf = cv2.imread(sys.argv[3])",
        "        if ekf is not None:",
        "            a2 = cv2.resize(f_end, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)",
        "            b2 = cv2.resize(ekf, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)",
        "            end_mae = float(np.mean(np.abs(a2 - b2)))",
        "cap.release()",
        "print(f'{w} {h} {mae:.2f} {end_mae:.2f}')",
      ].join("\n");
      const pyArgs = ["-c", pyCode, mp4Path, hasKf ? kfPath : "", hasEndKf ? endKfPath : ""];
      const res = spawnSync(pyExe, pyArgs, { encoding: "utf8", timeout: 15000 });
      if (res.status === 0 && res.stdout) {
        const parts = res.stdout.trim().split(/\s+/);
        const w = parseInt(parts[0], 10);
        const h = parseInt(parts[1], 10);
        const mae = parseFloat(parts[2]);
        const endMae = parseFloat(parts[3]);
        if (!isDraftDir && !Number.isNaN(w) && w > 0 && w < 720) {
          return `[LOW-RES GUARD] Downloaded final MP4 is ${w}x${h} (< 720px width) — refusing raw 360p stream so downloader retries FREE 720p/1080p Upscaled!`;
        }
        if (hasKf && !Number.isNaN(mae) && mae >= 0 && mae > 22.0) {
          return `[WRONG CARD GUARD] Downloaded MP4 Frame-0 mismatches ${path.basename(kfPath)} (F0_MAE=${mae.toFixed(1)} > 22.0) — refusing wrong-card save!`;
        }
        if (hasEndKf && !Number.isNaN(endMae) && endMae >= 0 && endMae > 28.0) {
          return `[BRIDGE END-FRAME GUARD] Downloaded Bridge MP4 Last-Frame mismatches ${path.basename(endKfPath)} (F_END_MAE=${endMae.toFixed(1)} > 28.0) — refusing broken bridge save!`;
        }
      }
    } catch {}
  }
  if (currentSha) {
    SESSION_SEEN_VIDEO_SHA1.set(currentSha, selfBase);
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

async function renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTo, destFile, phase, workerDlDir = null, optCfg = {}, jobMeta = {}, seenMediaUrls = null) {
  let curTargetSrc = newAsbSrc;
  // Hover the target card first so Flow reveals its own 'Tuỳ chọn khác'/'More options' button (prevents sibling-card fallback!)
  const clickCardMoreBtnDom = async (targetUrl = curTargetSrc) => {
    let hoverBox = null;
    if (targetUrl) {
      hoverBox = await page.evaluate((targetSrc) => {
        const base = (u) => String(u || "").split("?")[0];
        const tBase = base(targetSrc);
        document.querySelectorAll('[data-flow-dl-target]').forEach((el) => el.removeAttribute("data-flow-dl-target"));
        const mediaEl =
          Array.from(document.querySelectorAll("video")).find((v) => base(v.currentSrc || v.src || v.querySelector("source")?.src || v.poster) === tBase) ||
          Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => base(i.src) === tBase);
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
      }, targetUrl);
      if (hoverBox) {
        await page.mouse.move(hoverBox.cx, hoverBox.cy).catch(() => {});
        await sleep(350);
      }
    }
    const clickedRes = await page.evaluate(({ targetSrc, isVid, boxPt }) => {
      const base = (u) => String(u || "").split("?")[0];
      const tBase = base(targetSrc);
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
          return { ok: true };
        }
      }
      if (tBase) {
        const mediaEl =
          Array.from(document.querySelectorAll("video")).find((v) => base(v.currentSrc || v.src || v.querySelector("source")?.src || v.poster) === tBase) ||
          Array.from(document.querySelectorAll('img[src*="/asb/"]')).find((i) => base(i.src) === tBase);
        if (mediaEl) {
          const hit = findCardContainer(mediaEl);
          if (hit && (!isVid || cardHasVideoBadge(hit.card))) {
            hit.btn.click();
            return { ok: true };
          }
        }
      }
      if (boxPt) {
        const atPt = document.elementsFromPoint(boxPt.cx, boxPt.cy);
        for (const node of atPt) {
          const hit = findCardContainer(node);
          if (hit && (!isVid || cardHasVideoBadge(hit.card))) {
            hit.btn.click();
            return { ok: true };
          }
        }
      }
      if (isVid) {
        const badges = Array.from(document.querySelectorAll("*")).filter(
          (n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle"
        );
        const cands = [];
        for (const b of badges) {
          const hit = findCardContainer(b);
          if (!hit || (hit.card.innerText || "").includes("VOICE_")) continue;
          const m = hit.card.querySelector("video") || hit.card.querySelector('img[src*="/asb/"]') || hit.card;
          const mr = m.getBoundingClientRect();
          if (mr.height > mr.width * 1.1 && mr.height > 100) {
            cands.push({ hit, top: mr.top, left: mr.left, cx: mr.left + mr.width / 2, cy: mr.top + mr.height / 2 });
          }
        }
        cands.sort((a, b) => (Math.abs(a.top - b.top) > 30 ? a.top - b.top : a.left - b.left));
        if (cands.length > 0) {
          const topCard = cands[0];
          topCard.hit.card.scrollIntoView({ block: "center", inline: "center" });
          return { ok: false, fallbackPt: { cx: topCard.cx, cy: topCard.cy } };
        }
        return { ok: false };
      }
      const moreBtns = Array.from(
        document.querySelectorAll('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]')
      ).filter((b) => b.getBoundingClientRect().width > 4 && b.getBoundingClientRect().y > 70);
      for (const b of moreBtns) {
        const hit = findCardContainer(b);
        if (!isVid || (hit && cardHasVideoBadge(hit.card))) {
          b.click();
          return { ok: true };
        }
      }
      return { ok: false };
    }, { targetSrc: targetUrl, isVid: phase === "videos", boxPt: hoverBox });
    if (clickedRes?.ok) return true;
      if (clickedRes?.fallbackPt) {
        await page.mouse.move(clickedRes.fallbackPt.cx, clickedRes.fallbackPt.cy).catch(() => {});
        await sleep(350);
        const fbOk = await page.evaluate((pt) => {
          for (const node of document.elementsFromPoint(pt.cx, pt.cy)) {
            let cur = node;
            for (let d = 0; d < 10 && cur; d++) {
              const allM = cur.querySelectorAll?.('button[aria-label="Tuỳ chọn khác"], button[aria-label="More options"]') || [];
              if (allM.length > 1) break;
              if (allM.length === 1 && allM[0].getBoundingClientRect().width > 4) {
                allM[0].click();
                return true;
              }
              cur = cur.parentElement;
            }
          }
          return false;
        }, clickedRes.fallbackPt);
        if (fbOk) return true;
      }
      if (hoverBox) {
        await page.mouse.click(hoverBox.cx, hoverBox.cy, { button: "right" }).catch(() => {});
        await sleep(450);
        return true;
      }
      return false;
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
        cleanProImageWatermarkIfNeeded(destFile, Boolean(jobMeta?._isProAccount));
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
          cleanProImageWatermarkIfNeeded(destFile, Boolean(jobMeta?._isProAccount));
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
      cleanProImageWatermarkIfNeeded(destFile, Boolean(jobMeta?._isProAccount));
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
      await page.evaluate(() => {
        window.scrollTo(0, 0);
        const sc = document.querySelector(".cdk-virtual-scrollable.page-container");
        if (sc && sc.scrollTop > 0) sc.scrollTop = 0;
      });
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
      const badReason = validateSavedMp4Integrity(destFile, jobMeta);
      if (badReason) {
        try { fs.unlinkSync(destFile); } catch {}
        throw new Error(badReason);
      }
      // Skill 04f: Creation-Time Pro Video Watermark Auto-Remover v2.2 (runs ONLY on newly created videos from Pro accounts; 0-subprocess skip on Ultra!)
      if (Boolean(jobMeta?._isProAccount)) {
        try {
          const rendersRootWm = path.join(path.dirname(destFile), "..", "renders");
          const kfWmPath = jobMeta?.bridgeStartKeyframe
            ? path.join(rendersRootWm, jobMeta.bridgeStartKeyframe)
            : path.join(rendersRootWm, `${String(jobMeta?.shotId || "").replace(/_bridge$/, "")}_start.png`);
          const endKfWmPath = jobMeta?.bridgeEndKeyframe
            ? path.join(rendersRootWm, jobMeta.bridgeEndKeyframe)
            : "";
          const wmTailArgs = [
            "--video",
            destFile,
            ...(kfWmPath && fs.existsSync(kfWmPath) ? ["--start-png", kfWmPath] : []),
            ...(endKfWmPath && fs.existsSync(endKfWmPath) ? ["--end-png", endKfWmPath] : []),
            "--quiet",
          ];
          let wmRes = spawnSync(
            "uv",
            ["run", "python", "-m", "flow_watermark_cleaner", ...wmTailArgs],
            { cwd: WORKSPACE_ROOT, encoding: "utf8", timeout: 120000 }
          );
          if (wmRes.status !== 0) {
            wmRes = spawnSync(
              "uv",
              ["run", "python", path.join(WORKSPACE_ROOT, "scripts", "remove_pro_watermark.py"), ...wmTailArgs],
              { cwd: WORKSPACE_ROOT, encoding: "utf8", timeout: 120000 }
            );
          }
          if (wmRes.status === 0 && wmRes.stdout) {
            const lastLine = String(wmRes.stdout).trim().split(/\r?\n/).pop() || "";
            const wmJson = JSON.parse(lastLine);
            if (wmJson && wmJson.cleaned) {
              const zTag = Array.isArray(wmJson.zones) && wmJson.zones.length > 0 ? wmJson.zones.join("+") : "star";
              console.log(
                `    ✨ [04f flow_watermark_cleaner] Auto-cleaned newly created Pro video ${path.basename(destFile)} [${zTag}] (${wmJson.frames_modified}/${wmJson.total_frames} frames, remaining=${wmJson.remaining_watermark})`
              );
            }
          }
        } catch {}
      }
      await dismissOverlays(page);
      return;
    } catch (err) {
      lastDlErr = err;
      const errMsg = String(err.message || err);
      console.warn(`    ⚠ Download attempt ${attempt}/3 warning: ${errMsg}`);
      await dismissOverlays(page);
      if (/DUPLICATE VIDEO GUARD|WRONG CARD GUARD/i.test(errMsg)) {
        if (seenMediaUrls && curTargetSrc) {
          seenMediaUrls.add(String(curTargetSrc).split("?")[0]);
        }
        await page.mouse.move(2, 2).catch(() => {});
        await sleep(15000);
        // Re-detect genuinely new top-leftmost target-aspect video card not in seenMediaUrls
        const nextTop = await page.evaluate(({ knownArr, isPortraitVid }) => {
          window.scrollTo(0, 0);
          const sc = document.querySelector(".cdk-virtual-scrollable.page-container");
          if (sc && sc.scrollTop > 0) sc.scrollTop = 0;
          const base = (u) => String(u || "").split("?")[0];
          const known = new Set(knownArr.map(base));
          const badges = Array.from(document.querySelectorAll("*")).filter(
            (n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle"
          );
          const cards = [];
          for (const b of badges) {
            let cur = b;
            for (let d = 0; d < 10 && cur; d++) {
              const imgs = cur.querySelectorAll('img[src*="/asb/"]');
              const vids = cur.querySelectorAll("video");
              if (imgs.length + vids.length > 1) break;
              if (imgs.length === 1 || vids.length === 1) {
                if ((cur.innerText || "").includes("VOICE_")) break;
                const m = imgs[0] || vids[0];
                const r = m.getBoundingClientRect();
                const src = m.currentSrc || m.src || m.poster || "";
                const aspectOk = isPortraitVid ? r.height > r.width * 1.1 && r.height > 100 : r.width > r.height * 1.1 && r.width > 120;
                if (src && aspectOk) {
                  cards.push({ src, top: r.top, left: r.left });
                }
                break;
              }
              cur = cur.parentElement;
            }
          }
          cards.sort((a, b) => (Math.abs(a.top - b.top) > 30 ? a.top - b.top : a.left - b.left));
          const top = cards[0];
          return top && !known.has(base(top.src)) ? top.src : null;
        }, { knownArr: seenMediaUrls ? Array.from(seenMediaUrls) : [], isPortraitVid: aspectRatio === "9:16" }).catch(() => null);
        curTargetSrc = nextTop;
      } else {
        await sleep(1200);
      }
    }
  }
  throw lastDlErr || new Error(`Failed downloading ${destFile} after 3 attempts`);
}

async function executeShotOnPage(page, job, phase, destFile, aspectRatio, optCfg = {}, workerDlDir = null, lockOpts = {}) {
  const uiLock = typeof lockOpts.uiLock === "function" ? lockOpts.uiLock : (fn) => fn();
  const sharedBrowser = Boolean(lockOpts.sharedBrowser);
  const separateWindow = Boolean(lockOpts.separateWindow);
  const cdpSess = lockOpts.cdpSess || null;
  const uploadedRegistry = lockOpts.uploadedRegistry || null;
  const seenMediaUrls = lockOpts.seenMediaUrls || new Set();
  const rawChips = lockOpts.rawChips || null;
  const seriesDir = lockOpts.seriesDir || null;
  const epDir = lockOpts.epDir || null;

  const { prevAsbUrls, prevPortraitVideoCount, prevRejectCount, prevUnusualCount } = await uiLock(async () => {
    if (sharedBrowser) {
      await page.bringToFront().catch(() => {});
      await sleep(200);
    }
    await checkAntiBotOrRateLimit(page);
    const useFramesMode = phase === "videos" && (Boolean(job.useFramesMode) || (job.chips || []).length === 1);
    const isDialogueShot = phase === "videos" && (job.videoRenderTier === "OMNI_FLASH_DIALOGUE" || job.preferredModel === "omni-flash");
    const shotGenRes = phase === "videos" ? resolveJobGenRes(job, optCfg) : optCfg.video_generation_resolution;
    const shotOptCfg =
      phase === "videos" && shotGenRes !== optCfg.video_generation_resolution
        ? { ...optCfg, video_generation_resolution: shotGenRes }
        : optCfg;
    const settingsMeta = await configureFlowSettings(page, phase, aspectRatio, job.durationBucketSec || 6, useFramesMode, shotOptCfg, isDialogueShot);
    if (settingsMeta) {
      job._lastUiCredits = settingsMeta.uiCredits;
      job._lastGenRes = settingsMeta.genRes || shotGenRes;
      job._lastModelLabel = settingsMeta.verifiedLabel || "";
    }

    let effectiveChips = job.chips || [];
    if (Array.isArray(rawChips) && uploadedRegistry && seriesDir && epDir) {
      let uploadedNow = false;
      effectiveChips = [];
      for (const chip of rawChips) {
        const { effectiveChip, uploadPath } = resolveVersionedChip(chip, seriesDir, epDir);
        effectiveChips.push(effectiveChip);
        if (!uploadedRegistry.has(effectiveChip)) {
          const didUp = await uploadMissingIngredientFromDisk(page, effectiveChip, uploadPath, uploadedRegistry, useFramesMode);
          if (didUp) uploadedNow = true;
        }
      }
      if (uploadedNow) {
        await sleep(1500);
        await dismissOverlays(page);
      }
      job = { ...job, chips: effectiveChips };
    }

    assertPreFlightCreditShield(job, phase, optCfg);
    await clearComposer(page);

    // Attach each required chip cleanly (in Frames mode: 1-chip Start-only OR 2-chip Bridge Start + End!)
    const chipList = job.chips || [];
    for (let ci = 0; ci < chipList.length; ci++) {
      const slotMode = useFramesMode ? (ci === 1 ? "end" : "start") : false;
      await attachIngredientChip(page, chipList[ci], slotMode);
    }
    if (useFramesMode && chipList.length > 0) {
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
        await attachIngredientChip(page, chipList[0], "start");
        await sleep(800);
        if (!(await verifyStartAttached())) {
          throw new Error(`Start-frame KF chip '${chipList[0]}' failed to dock in Frames slot — aborting to protect credits!`);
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
    await page.mouse.move(2, 2).catch(() => {});
    await sleep(600);
    await page.evaluate(() => {
      window.scrollTo(0, 0);
      document.querySelectorAll("*").forEach((el) => {
        if (el.scrollTop > 0) el.scrollTop = 0;
      });
    });
    await page.mouse.move(2, 2).catch(() => {});
    await sleep(1000);

    // Snapshot ALL matching media URLs + hover-independent portrait video card count right BEFORE clicking Generate
    await page.evaluate(() => {
      window.scrollTo(0, 0);
      const sc = document.querySelector(".cdk-virtual-scrollable.page-container");
      if (sc && sc.scrollTop > 0) sc.scrollTop = 0;
    });
    await sleep(500);
    const baseSnapshot = await page.evaluate((isVid) => {
      const base = (u) => String(u || "").split("?")[0];
      const urls = new Set();
      for (const i of document.querySelectorAll('img[src*="/asb/"]')) {
        const s = base(i.src);
        if (s) urls.add(s);
      }
      if (!isVid) {
        return {
          urls: Array.from(urls),
          portraitVideoCount: 0,
        };
      }
      for (const v of document.querySelectorAll("video")) {
        for (const cand of [v.currentSrc, v.src, v.querySelector("source")?.src, v.poster]) {
          const s = base(cand || "");
          if (s) urls.add(s);
        }
      }
      // Hover-independent portrait video card count (includes BOTH play_circle tiles AND live auto-playing <video> tiles!)
      const playBadges = Array.from(document.querySelectorAll("*")).filter(
        (n) => n.childElementCount === 0 && (n.innerText || "").trim() === "play_circle"
      );
      const seenCardNodes = new Set();
      const seenPts = [];
      let portraitVideoCount = 0;
      for (const badge of playBadges) {
        let cur = badge;
        for (let d = 0; d < 10 && cur; d++) {
          const imgs = cur.querySelectorAll('img[src*="/asb/"]');
          const vids = cur.querySelectorAll("video");
          if (imgs.length + vids.length > 1) break;
          if (imgs.length === 1 || vids.length === 1) {
            if (!seenCardNodes.has(cur) && !(cur.innerText || "").includes("VOICE_")) {
              seenCardNodes.add(cur);
              const m = imgs[0] || vids[0];
              const mr = m.getBoundingClientRect();
              if (mr.height > mr.width * 1.1 && mr.height > 100) {
                portraitVideoCount++;
                seenPts.push({ top: mr.top, left: mr.left });
              }
            }
            break;
          }
          cur = cur.parentElement;
        }
      }
      for (const v of document.querySelectorAll("video")) {
        if (v.closest?.(".cdk-overlay-pane") || v.closest?.("form")) continue;
        const mr = v.getBoundingClientRect();
        if (mr.height > mr.width * 1.1 && mr.height > 100) {
          if (!seenPts.some((p) => Math.abs(p.top - mr.top) < 25 && Math.abs(p.left - mr.left) < 25)) {
            portraitVideoCount++;
            seenPts.push({ top: mr.top, left: mr.left });
          }
        }
      }
      return { urls: Array.from(urls), portraitVideoCount };
    }, phase === "videos");
    for (const u of baseSnapshot.urls) {
      seenMediaUrls.add(u);
    }
    const { snapRejectCount, snapUnusualCount } = await page.evaluate(() => {
      const txt = document.body?.innerText || "";
      return {
        snapRejectCount: (txt.match(/Không thành công|violate our policies|vi phạm các chính sách|generating speech for people in uploaded videos|tạo lời nói cho mọi người trong video/gi) || []).length,
        snapUnusualCount: (txt.match(/hoạt động bất thường|unusual activity/gi) || []).length,
      };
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

    return {
      prevAsbUrls: new Set(seenMediaUrls),
      prevPortraitVideoCount: baseSnapshot.portraitVideoCount || 0,
      prevRejectCount: snapRejectCount,
      prevUnusualCount: snapUnusualCount,
    };
  });
  await sleep(phase === "videos" ? 15000 : 3000);

  // Poll DOM cleanly (0 screenshots, 0 LLM tokens) until a NEW loaded card appears (video-only in videos mode!)
  const timeoutMs = phase === "images" ? 150000 : 300000;
  const t0 = Date.now();
  let newAsbSrc = null;
  let pollTick = 0;

  while (Date.now() - t0 < timeoutMs) {
    await sleep(3000);
    pollTick++;
    if (sharedBrowser && !separateWindow && pollTick % 5 === 0) {
      // Briefly surface background project tab so Chromium paints newly completed cards inside CDK virtual scroll
      await uiLock(async () => {
        await page.bringToFront().catch(() => {});
        await sleep(350);
      });
    }
    await checkAntiBotOrRateLimit(page, prevUnusualCount);
    const pollState = await page.evaluate(
      ({ knownList, baseRejects, basePortraitCount, isVid, isPortrait }) => {
        window.scrollTo(0, 0);
        const _sc = document.querySelector(".cdk-virtual-scrollable.page-container");
        if (_sc && _sc.scrollTop > 0) _sc.scrollTop = 0;
        const base = (u) => String(u || "").split("?")[0];
        const known = new Set(knownList.map(base));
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
          const portraitCards = [];
          const seenCardNodes = new Set();
          for (const badge of playBadgesAll) {
            let cur = badge;
            for (let d = 0; d < 10 && cur; d++) {
              const imgs = cur.querySelectorAll('img[src*="/asb/"]');
              const vids = cur.querySelectorAll("video");
              if (imgs.length + vids.length > 1) break;
              if (imgs.length === 1 || vids.length === 1) {
                if (!seenCardNodes.has(cur) && !isVoiceCard(cur) && !(cur.innerText || "").includes("VOICE_")) {
                  seenCardNodes.add(cur);
                  const m = imgs[0] || vids[0];
                  const mr = m.getBoundingClientRect();
                  const isReadyImg = m.tagName !== "IMG" || (m.complete && m.naturalWidth > 140);
                  const src = m.tagName === "IMG" ? (m.src || "") : (m.currentSrc || m.src || m.poster || "");
                  const aspectOk = isPortrait ? mr.height > mr.width * 1.1 && mr.height > 100 : mr.width > mr.height * 1.1 && mr.width > 120;
                  if (aspectOk) {
                    portraitCards.push({
                      src,
                      isReadyImg,
                      top: mr.top,
                      left: mr.left,
                    });
                  }
                }
                break;
              }
              cur = cur.parentElement;
            }
          }
          // Also scan live auto-playing <video> tiles directly (Google Flow renders newest Slot #0 video without play_circle!)
          for (const vidEl of Array.from(document.querySelectorAll("video"))) {
            if (isVoiceCard(vidEl)) continue;
            const mr = vidEl.getBoundingClientRect();
            const src = vidEl.currentSrc || vidEl.src || vidEl.querySelector("source")?.src || vidEl.poster || "";
            const aspectOk = isPortrait ? mr.height > mr.width * 1.1 && mr.height > 100 : mr.width > mr.height * 1.1 && mr.width > 120;
            if (src && aspectOk) {
              if (!portraitCards.some((c) => Math.abs(c.top - mr.top) < 25 && Math.abs(c.left - mr.left) < 25)) {
                portraitCards.push({ src, isReadyImg: true, top: mr.top, left: mr.left });
              }
            }
          }
          const curPortraitCount = portraitCards.length;
          if (portraitCards.length > 0) {
            portraitCards.sort((a, b) => (Math.abs(a.top - b.top) > 30 ? a.top - b.top : a.left - b.left));
            // Strictly inspect Slot #0 (top-leftmost generated video card) so unhovering Card #1 at left>=400 NEVER triggers false detection!
            const topCard = portraitCards[0];
            const isSlotZero = topCard.left < 340;
            if (
              topCard.src &&
              topCard.isReadyImg &&
              !known.has(base(topCard.src)) &&
              (curPortraitCount > basePortraitCount || isSlotZero)
            ) {
              return { foundSrc: topCard.src, rejected: false };
            }
          }
        } else {
          const imgs = Array.from(document.querySelectorAll('img[src*="/asb/"]'));
          for (const img of imgs) {
            if (img.closest(".cdk-overlay-pane") || img.closest("form")) continue;
            const r = img.getBoundingClientRect();
            if (r.height < 110) continue;
            if (isPortrait && (r.width > r.height * 1.05 || (img.naturalWidth > 0 && img.naturalHeight > 0 && img.naturalWidth >= img.naturalHeight))) continue;
            if (!isPortrait && (r.height > r.width * 1.05 || (img.naturalWidth > 0 && img.naturalHeight > 0 && img.naturalHeight >= img.naturalWidth))) continue;
            if (!known.has(base(img.src)) && img.complete && img.naturalWidth > 180) {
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
        const skipUploaded = await uiLock(async () => {
          if (sharedBrowser) {
            await page.bringToFront().catch(() => {});
            await sleep(150);
          }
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
                return true;
              }
            }
          }
          return false;
        });
        if (skipUploaded) {
          console.log(`  ⏭ [${job.shotId}] Ignoring uploaded asset card mounted in gallery (no Reuse prompt menu) — still waiting for generated image...`);
          prevAsbUrls.add(pollState.foundSrc);
          continue;
        }
      }
      newAsbSrc = pollState.foundSrc;
      seenMediaUrls.add(String(newAsbSrc).split("?")[0]);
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
  await uiLock(async () => {
    if (sharedBrowser) {
      await page.bringToFront().catch(() => {});
      await sleep(200);
    }
    if (cdpSess && workerDlDir) {
      await cdpSess
        .send("Browser.setDownloadBehavior", {
          behavior: "allow",
          downloadPath: workerDlDir,
          eventsEnabled: true,
        })
        .catch(() => {});
    }
    await renameAndDownloadCardByAsbSrc(page, newAsbSrc, renameTarget, destFile, phase, workerDlDir, optCfg, job, seenMediaUrls);
    // Move mouse away immediately after download and record all current /asb/ + video URLs so hover-back never triggers false new card!
    await page.mouse.move(2, 2).catch(() => {});
    const postUrls = await page.evaluate(() => {
      const base = (u) => String(u || "").split("?")[0];
      const out = [];
      for (const i of document.querySelectorAll('img[src*="/asb/"]')) {
        if (i.src) out.push(base(i.src));
      }
      for (const v of document.querySelectorAll("video")) {
        for (const c of [v.currentSrc, v.src, v.poster]) {
          if (c) out.push(base(c));
        }
      }
      return out;
    }).catch(() => []);
    for (const u of postUrls) seenMediaUrls.add(u);
  });
  if (phase === "images" && fs.existsSync(destFile)) {
    const imgSha = crypto.createHash("sha1").update(fs.readFileSync(destFile)).digest("hex");
    const parentDir = path.dirname(destFile);
    const selfBase = path.basename(destFile);
    for (const f of fs.readdirSync(parentDir)) {
      if (!f.endsWith(".png") || f === selfBase) continue;
      const otherSha = crypto.createHash("sha1").update(fs.readFileSync(path.join(parentDir, f))).digest("hex");
      if (otherSha === imgSha) {
        fs.unlinkSync(destFile);
        throw new Error(
          `[DUPLICATE IMAGE GUARD] Downloaded PNG matches existing ${f} (sha1=${imgSha.slice(0, 12)}) — refusing duplicate save!`
        );
      }
    }
  }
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

  // Gate 0 Mandatory Pre-Flight Live Skill-Catalog Scan & Cross-Episode Quality Sync
  if (studioCfg.director_and_grid_defaults?.mandatory_pre_render_skill_sync !== false) {
    const syncArgs = [
      "run",
      "python",
      "scripts/sync_and_audit_skills.py",
      "--series",
      seriesSlug,
      "--episode",
      cli.episode,
      cli.dryCheck ? "--check-only" : "--auto-refresh",
      "--quiet",
    ];
    const syncRes = spawnSync("uv", syncArgs, {
      cwd: WORKSPACE_ROOT,
      encoding: "utf8",
    });
    const syncOut = `${syncRes.stdout || ""}\n${syncRes.stderr || ""}`.trim();
    if (syncRes.status !== 0) {
      console.error(`✘ [SKILL-SYNC GATE BLOCKED] Episode '${cli.episode}' failed latest skill sync:\n${syncOut}`);
      process.exit(1);
    }
    if (syncOut) {
      console.log(`🔄 [SKILL-SYNC GATE] ${syncOut.split(/\r?\n/).pop()}`);
    }
  }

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
    explicit_gen_res: cli.genRes || null,
    auto_per_shot_recommended_gen_res: studioCfg.omni_credit_optimizer?.auto_per_shot_recommended_gen_res !== false,
    video_download_resolution_order: dlOrder,
    forbid_paid_upscale: flowOpts.forbid_paid_upscale !== false && (studioCfg.omni_credit_optimizer?.forbid_paid_upscale !== false),
    prefer_omni_for_360p_silent: flowOpts.prefer_omni_for_360p_silent !== false,
    video_upscale_download_timeout_ms: Number(flowOpts.video_upscale_download_timeout_ms || 150000),
  };
  const cdpUrl = process.env.FLOW_CDP_URL || flowOpts.cdp_url || "http://127.0.0.1:9222";
  const projectUrl = cli.projectUrl || process.env.FLOW_PROJECT_URL || flowOpts.default_project_url || flowOpts.flow_url;
  const aspectRatio = cli.aspectRatio || manifest.aspect_ratio || flowOpts.aspect_ratio || "9:16";
  cli.videoMode = String(cli.videoMode || flowOpts.default_video_mode || "frames").trim().toLowerCase();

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

  const rawPool = (flowOpts.flow_account_pool || []).filter((a) => a.enabled !== false);
  const matchesOnlyAccount = (a) => {
    if (!cli.onlyAccounts || cli.onlyAccounts.size === 0) return !a.manual_only;
    const idLow = String(a.id || "").toLowerCase();
    const emailLow = String(a.expected_email || "").toLowerCase();
    const labelLow = String(a.label || "").toLowerCase();
    return Array.from(cli.onlyAccounts).some(
      (tok) => idLow === tok || (emailLow && emailLow === tok) || labelLow.includes(tok)
    );
  };
  const configuredPoolAll = rawPool.filter(matchesOnlyAccount);
  const proPool = configuredPoolAll.filter((a) => (a.tier || "").toLowerCase() === "pro");
  const ultraPool = configuredPoolAll.filter((a) => (a.tier || "").toLowerCase() === "ultra");
  const isProDraftMode = cli.phase === "videos" && cli.accountTier === "pro-draft";
  const requireDraftGate =
    cli.phase === "videos" &&
    !isProDraftMode &&
    (cli.accountTier === "ultra-final" ||
      (cli.accountTier === "auto" && optCfg.pro_draft_before_ultra_master !== false));

  let selectedTierPool = configuredPoolAll;
  if (cli.accountTier === "all") {
    selectedTierPool = configuredPoolAll;
  } else if (cli.accountTier === "pro-only" || isProDraftMode) {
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
    const resCounts = activeJobs.reduce(
      (acc, j) => {
        const r = cli.phase === "videos" ? resolveJobGenRes(j, optCfg) : optCfg.video_generation_resolution;
        acc[r] = (acc[r] || 0) + 1;
        return acc;
      },
      { "360p": 0, "720p": 0 }
    );
    const genResDisplay =
      cli.phase === "videos" && !optCfg.explicit_gen_res && optCfg.auto_per_shot_recommended_gen_res
        ? `auto(360p=${resCounts["360p"] || 0},720p=${resCounts["720p"] || 0})`
        : optCfg.video_generation_resolution;
    console.log(
      `✔ Zero-Token CDP & 04c Credit Shield Verified: Phase='${cli.phase}'${cli.phase === "images" ? ` | GridMode='${effectiveGridMode}'` : ` | VideoMode='${cli.videoMode}'`} | AccountTier='${cli.accountTier}' | ActiveFlowJobs=${activeJobs.length}/${jobs.length} | Skipped0Credit=${skippedZeroCredit.length} | Aspect=${aspectRatio} | GenRes=${genResDisplay} | DlOrder=${activeDlPreview} | FreeUpscaleOnly=${optCfg.forbid_paid_upscale !== false} | RequestedWorkers=${cli.workers} | ProjectsPerAcct=${cli.projects} (TierPool=${selectedTierPool.map((a) => `${a.id}:${a.tier || "default"}`).join(",")})`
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
    const simAccounts = Math.min(cli.workers, Math.max(1, selectedTierPool.length || 1));
    const simWorkers = Math.max(1, simAccounts * Math.max(1, cli.projects));
    const simPlan = assignAffinityShards(activeJobs, simWorkers, cli.phase, cli.affinityShard);
    const shardSummary = simPlan.stats.perWorkerShots
      .map((cnt, idx) => `W${idx + 1}=${cnt}sh(${simPlan.stats.perWorkerTotalChips[idx]}ch)`)
      .join(" | ");
    console.log(
      `  📦 Batch Pre-Upload & Affinity Shards (${simWorkers} virtual worker(s), batchUpload=${cli.batchUpload ? `ON(chunk<=${cli.batchUploadChunk})` : "OFF"}, separateWindows=${cli.separateWindows ? "ON" : "OFF"}): ${shardSummary} [ChipDedup: ${simPlan.stats.totalWorkerChips} vs ${simPlan.stats.roundRobinWorkerChips} round-robin (-${simPlan.stats.savedPct}%)]`
    );
    if (cli.phase === "videos" && rep.tier_breakdown) {
      console.log(
        `  💰 Credit Budget: OMNI_FLASH_DIALOGUE=${rep.tier_breakdown.OMNI_FLASH_DIALOGUE || 0} | VEO_FAST_SILENT=${rep.tier_breakdown.VEO_FAST_SILENT || 0} | REMOTION_MOTION_STILL_0CREDIT=${rep.tier_breakdown.REMOTION_MOTION_STILL_0CREDIT || 0} | REUSE_CACHED_VIDEO_0CREDIT=${rep.tier_breakdown.REUSE_CACHED_VIDEO_0CREDIT || 0} | 360p+FreeUpscale=~${rep.est_credits_default_360p || "?"}cr (Hybrid720p=~${rep.est_credits_hybrid_720p_wide || "?"}cr vs ${rep.baseline_720p_8s_credits || "?"}cr baseline, -${rep.weighted_credit_savings_pct || 0}%)`
      );
      if (Array.isArray(rep.recommended_720p_wide_shots) && rep.recommended_720p_wide_shots.length > 0) {
        console.log(
          `  🔎 Selective 720p Wide Upgrade (4-5ch only): --only ${rep.recommended_720p_wide_shots.join(",")} --gen-res 720p --force`
        );
      }
      if (skippedZeroCredit.length > 0) {
        console.log(`  ⏭ 0-Credit Skipped Shots: ${skippedZeroCredit.map((j) => `${j.shotId}[${j.videoRenderTier}]`).join(", ")}`);
      }
      const durDist = activeJobs.reduce((acc, j) => {
        const k = `${j.durationBucketSec || 6}s`;
        acc[k] = (acc[k] || 0) + 1;
        return acc;
      }, {});
      console.log(
        `  ⏱ Min-Safe Duration Buckets: ${JSON.stringify(durDist)} | Pre-Flight Prompt Firewall: PASS | StreamLocalGPU=${cli.streamPostproc ? `ON(maxRerolls=${cli.maxStreamRerolls})` : "OFF"}`
      );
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
  const existingVideoJobs = [];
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
    const destFile = job.outputRelPath
      ? path.join(epDir, job.outputRelPath)
      : path.join(epDir, outputSubdir, `${job.shotId}${ext}`);
    if (!cli.force && fs.existsSync(destFile) && fs.statSync(destFile).size > 25000) {
      console.log(`  ⏭ [${i + 1}/${activeJobs.length}] ${job.shotId} already exists in ${outputSubdir}/ (${Math.round(fs.statSync(destFile).size / 1024)} KB) — skipping.`);
      if (cli.phase === "videos") {
        existingVideoJobs.push({ job, destFile, idx: i + 1 });
      }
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

  // Build worker endpoints strictly from the resolved account-tier pool (`pro-only`, `pro-draft`, `ultra-final`, `all`, or `auto`)
  const projectsPerAccount = Math.max(1, Math.min(3, cli.projects || 1));
  const desiredAccounts = Math.min(cli.workers, Math.max(1, selectedTierPool.length || 1));

  let workerSpecs;
  if (cli.phase === "images" && cli.accountTier === "auto" && cli.workers > 1 && proPool.length > 0) {
    // Check which Pro endpoints are already reachable; if none, use selectedTierPool up to desiredAccounts
    const reachablePro = [];
    for (const pSpec of proPool) {
      if (await isCdpEndpointReady(pSpec.cdp_url)) reachablePro.push(pSpec);
    }
    workerSpecs = reachablePro.length > 0 ? reachablePro.slice(0, cli.workers) : selectedTierPool.slice(0, desiredAccounts);
  } else if (selectedTierPool.length > 0) {
    workerSpecs = selectedTierPool.slice(0, desiredAccounts);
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

  // Launch any unready Chrome profiles strictly for the resolved workerSpecs (supports 1..8 accounts cleanly!)
  if (cli.autoLaunch && flowOpts.auto_launch_isolated_chrome !== false) {
    const unreadySpecs = [];
    for (const spec of workerSpecs) {
      if (!(await isCdpEndpointReady(spec.cdp_url))) {
        unreadySpecs.push(spec);
      }
    }
    if (unreadySpecs.length > 0) {
      const customCmdSpecs = unreadySpecs.filter((s) => s.id === "acc_qt" || Boolean(s.launcher_cmd));
      const otherSpecs = unreadySpecs.filter((s) => s.id !== "acc_qt" && !s.launcher_cmd);
      let didSpawn = false;
      for (const cSpec of customCmdSpecs) {
        const relCmd = cSpec.launcher_cmd || "scripts\\open_chrome_flow_qt.cmd";
        const absCmd = path.isAbsolute(relCmd) ? relCmd : path.join(WORKSPACE_ROOT, relCmd);
        if (fs.existsSync(absCmd)) {
          console.log(`🚀 Launching ${cSpec.id} via ${absCmd}...`);
          const child = spawn("cmd.exe", ["/c", absCmd], {
            cwd: WORKSPACE_ROOT,
            detached: true,
            stdio: "ignore",
          });
          child.unref();
          didSpawn = true;
        }
      }
      if (otherSpecs.length > 0) {
        const poolScript = path.join(WORKSPACE_ROOT, "scripts", "launch_flow_chrome_pool.mjs");
        if (fs.existsSync(poolScript)) {
          const idsCsv = otherSpecs.map((s) => s.id).join(",");
          console.log(`🚀 Launching Chrome-Flow-Studio Pool for [${idsCsv}] via launch_flow_chrome_pool.mjs...`);
          const child = spawn(process.execPath, [poolScript, "--only", idsCsv, "--max", String(otherSpecs.length)], {
            cwd: WORKSPACE_ROOT,
            detached: true,
            stdio: "ignore",
          });
          child.unref();
          didSpawn = true;
        }
      }
      if (didSpawn) await sleep(3500);
    }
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

      if (projectsPerAccount > 1) {
        const probePage = context.pages()[0] || (await context.newPage());
        await verifyExpectedGoogleAccount(probePage, spec);
        const projSlots = await ensureMultiProjectPages(context, spec, projectsPerAccount, browser, cli.separateWindows);
        const readySlots = [];
        for (let si = 0; si < projSlots.length; si++) {
          const slot = projSlots[si];
          await slot.page.bringToFront().catch(() => {});
          await verifyExpectedGoogleAccount(slot.page, spec);
          const editorLoc = slot.page.locator(EDITOR_SEL);
          const ready = await editorLoc
            .first()
            .waitFor({ state: "visible", timeout: 25000 })
            .then(() => true)
            .catch(() => false);
          if (!ready) {
            console.warn(`  ⚠ [${spec.id}_p${si + 1}] Flow editor not visible on ${slot.projectUrl} — skipping project slot.`);
            continue;
          }
          const wid = `${spec.id}_p${si + 1}`;
          const workerDlDir = path.join(WORKSPACE_ROOT, ".tmp", "cdp_dl", wid);
          fs.mkdirSync(workerDlDir, { recursive: true });
          let cdpSess = null;
          try {
            cdpSess = await context.newCDPSession(slot.page);
          } catch {}
          readySlots.push({
            id: wid,
            accountId: spec.id,
            expectedEmail: spec.expected_email || spec.label || spec.id,
            tier: String(spec.tier || "ULTRA").toUpperCase(),
            hasVideoWatermark: Boolean(spec.has_video_watermark),
            isProWatermarkAccount:
              String(spec.tier || "ULTRA").toUpperCase() === "PRO" || Boolean(spec.has_video_watermark),
            browser,
            browserKey: endpoint,
            sharedBrowser: true,
            separateWindow: Boolean(slot.separateWindow),
            cdpSess,
            page: slot.page,
            dlDir: workerDlDir,
            projectUrl: slot.projectUrl,
            uploadedRegistry: new Map(),
            seenMediaUrls: new Set(),
          });
          console.log(
            `🔌 [${wid}] Ready on ${endpoint} -> ${slot.projectUrl} (0 LLM tokens, multi-project mode, window=${slot.separateWindow ? "SEPARATE" : "TAB"})`
          );
        }
        if (readySlots.length === 0) {
          await browser.close();
          continue;
        }
        const cfgEntry = (studioCfg.providers.video_image.options["google-flow-cdp"].flow_account_pool || []).find(
          (a) => a.id === spec.id
        );
        if (cfgEntry) {
          const urlsNow = readySlots.map((s) => s.projectUrl);
          if (JSON.stringify(cfgEntry.project_urls || []) !== JSON.stringify(urlsNow) || cfgEntry.project_url !== urlsNow[0]) {
            cfgEntry.project_urls = urlsNow;
            cfgEntry.project_url = urlsNow[0];
            cfgMutated = true;
          }
        }
        connectedWorkers.push(...readySlots);
        continue;
      }

      const pages = context.pages();
      const projPage =
        pages.find((p) => isFlowProjectUrl(p.url())) ||
        pages.find((p) => p.url().includes("flow.google.com")) ||
        pages[0] ||
        (await context.newPage());

      await verifyExpectedGoogleAccount(projPage, spec);

      let targetProjUrl = spec.project_url || "";
      if (!targetProjUrl && !isFlowProjectUrl(projPage.url())) {
        console.log(
          `  🆕 [${spec.id}] On Flow home (${projPage.url()}) with empty project_url — auto-opening fresh /project/ workspace...`
        );
        await createNewFlowProjectPage(context, new Set(), projPage);
      }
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
      await verifyExpectedGoogleAccount(projPage, spec);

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
      let cdpSess = null;
      try {
        cdpSess = await context.newCDPSession(projPage);
        await cdpSess.send("Browser.setDownloadBehavior", {
          behavior: "allow",
          downloadPath: workerDlDir,
          eventsEnabled: true,
        });
      } catch {}

      console.log(`🔌 [${spec.id}] Ready on ${endpoint} -> ${targetProjUrl} (0 LLM tokens)`);
      connectedWorkers.push({
        id: spec.id,
        accountId: spec.id,
        expectedEmail: spec.expected_email || spec.label || spec.id,
        tier: String(spec.tier || "ULTRA").toUpperCase(),
        hasVideoWatermark: Boolean(spec.has_video_watermark),
        isProWatermarkAccount:
          String(spec.tier || "ULTRA").toUpperCase() === "PRO" || Boolean(spec.has_video_watermark),
        browser,
        browserKey: null,
        sharedBrowser: false,
        cdpSess,
        page: projPage,
        dlDir: workerDlDir,
        projectUrl: targetProjUrl || projectUrl,
        uploadedRegistry: new Map(),
        seenMediaUrls: new Set(),
      });
    } catch (err) {
      if (String(err?.message || err).includes("[GUARDRAIL STOP]")) {
        throw err;
      }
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

  // Probe live Google Flow account credit balances once per unique account BEFORE starting batch
  const accountCreditSnapshots = new Map();
  for (const w of connectedWorkers) {
    const aid = w.accountId || w.id;
    if (accountCreditSnapshots.has(aid)) continue;
    const beforeInfo = await withBrowserUiLock(w.browserKey, () => probeFlowAccountCredits(w.page));
    const liveTierUp = String(beforeInfo?.tier || w.tier || "ULTRA").toUpperCase();
    const isProAcct =
      liveTierUp === "PRO" || String(w.tier || "").toUpperCase() === "PRO" || Boolean(w.hasVideoWatermark);
    for (const cw of connectedWorkers) {
      if ((cw.accountId || cw.id) === aid) {
        cw.liveTier = liveTierUp;
        cw.isProWatermarkAccount = isProAcct;
        cw.initialBalance = typeof beforeInfo?.balance === "number" ? beforeInfo.balance : null;
      }
    }
    accountCreditSnapshots.set(aid, { worker: w, email: w.expectedEmail || aid, before: beforeInfo, after: null });
    if (beforeInfo?.balance !== null && beforeInfo?.balance !== undefined) {
      const wmNote = isProAcct ? " · 04f Auto-Clean NEW Videos=ON" : "";
      console.log(
        `  💳 [${aid}] Live Flow balance BEFORE run: ${beforeInfo.balance.toLocaleString("vi-VN")} credits (${liveTierUp}${beforeInfo.resetInfo ? ` · ${beforeInfo.resetInfo}` : ""}${wmNote})`
      );
    }
  }

  if (cli.phase === "videos" && connectedWorkers.length > 1) {
    const fundedWorkers = connectedWorkers.filter((w) => w.initialBalance === null || w.initialBalance >= 24);
    if (fundedWorkers.length > 0 && fundedWorkers.length < connectedWorkers.length) {
      const lowCreditIds = connectedWorkers
        .filter((w) => w.initialBalance !== null && w.initialBalance < 24)
        .map((w) => `${w.id}(${w.initialBalance}cr)`);
      console.warn(
        `  ⏭ Skipping low-credit worker(s) before shard assignment (<24 cr): ${lowCreditIds.join(", ")} — using ${fundedWorkers.length} funded worker(s).`
      );
      connectedWorkers.splice(0, connectedWorkers.length, ...fundedWorkers);
    }
  }

  const staggerMs = Math.max(4000, Number(studioCfg.low_token_browser_rules?.download_stagger_ms || 4500));
  let completedCount = 0;
  let fatalStopErr = null;
  let streamSidecar = null;
  let streamOkCount = 0;
  let streamAutoRerollCount = 0;
  let inFlightStreamCount = 0;
  const streamRerollCounts = new Map();

  if (cli.phase === "videos" && cli.streamPostproc) {
    // Skill 04f: Newly generated Pro videos are auto-cleaned at download time before streaming QC,
    // so only explicit Pro-Draft mode permits watermarks during QC.
    const allowStreamWm = isProDraftMode;
    const sc = new StreamingPostprocSidecar({
      seriesSlug,
      episodeId: cli.episode,
      isDraft: isProDraftMode,
      allowWatermark: allowStreamWm,
    });
    if (await sc.start()) {
      streamSidecar = sc;
      // Pre-warm local GPU cache on already-present clips while Flow generates remaining clips!
      for (const ex of existingVideoJobs) {
        const isBr = ex.job.videoRenderTier === "VEO_BRIDGE_FIRST_LAST" || String(ex.job.shotId || "").endsWith("_bridge");
        inFlightStreamCount++;
        streamSidecar
          .processClip({
            jobId: ex.job.shotId,
            shotId: String(ex.job.shotId || "").replace(/_bridge$/, ""),
            mp4Path: ex.destFile,
            isBridge: isBr,
          })
          .then((res) => {
            if (res?.qc_pass) {
              streamOkCount++;
              if (!String(res.summary || "").includes("cache hit")) {
                console.log(`  ⚡ [STREAM-GPU PRE-LOCK] [${ex.job.shotId}] ${res.summary} (${res.elapsed_sec}s)`);
              }
            }
          })
          .catch(() => {})
          .finally(() => {
            inFlightStreamCount = Math.max(0, inFlightStreamCount - 1);
          });
      }
    }
  }

  // Skill 03h Law 4: Anchor-First Topological Wave Scheduling in Phase 1 Images
  // Ensures Room-Master Plates (`KF_<master_sid>`) finish rendering & saving to disk in Wave 1 BEFORE dependent Wave 2 jobs attach them across parallel workers!
  const jobWaves = [];
  if (cli.phase === "images" && pendingJobs.length > 1) {
    let remaining = [...pendingJobs];
    const scheduledIds = new Set();
    // Seed already-rendered keyframes on disk
    for (const j of activeJobs) {
      const p = path.join(epDir, "renders", `${j.shotId}_start.png`);
      if (fs.existsSync(p) && fs.statSync(p).size > 20000) scheduledIds.add(j.shotId);
    }
    while (remaining.length > 0) {
      const readyNow = [];
      const blocked = [];
      for (const item of remaining) {
        const kfDeps = (item.job.chips || [])
          .filter((c) => /^(V\d+)?KF_/.test(c))
          .map((c) => c.replace(/^(V\d+)?KF_/, "").replace(/_(END|EXACT|[0-9a-f]{4,8})$/i, ""));
        const unmet = kfDeps.filter((depSid) => depSid !== item.job.shotId && !scheduledIds.has(depSid));
        if (unmet.length === 0) {
          readyNow.push(item);
        } else {
          blocked.push(item);
        }
      }
      if (readyNow.length === 0) {
        // Cycle or external ref fallback: schedule remaining as final wave
        jobWaves.push(blocked);
        break;
      }
      jobWaves.push(readyNow);
      for (const r of readyNow) {
        scheduledIds.add(r.job.shotId);
        for (const mSid of r.job.shotIds || []) scheduledIds.add(mSid);
      }
      remaining = blocked;
    }
  } else {
    jobWaves.push(pendingJobs);
  }

  for (let wIdx = 0; wIdx < jobWaves.length; wIdx++) {
    const waveJobs = jobWaves[wIdx];
    if (waveJobs.length === 0 || fatalStopErr) break;
    if (jobWaves.length > 1) {
      console.log(`  🌊 [03h Anchor-First Wave ${wIdx + 1}/${jobWaves.length}] Dispatching ${waveJobs.length} image job(s)...`);
    }

    const { shards: workerShards, stats: shardStats } = assignAffinityShards(
      waveJobs,
      connectedWorkers.length,
      cli.phase,
      cli.affinityShard
    );
    if (connectedWorkers.length > 1) {
      const shardDesc = connectedWorkers
        .map((w, i) => `${w.id}=${shardStats.perWorkerShots[i]}sh(${shardStats.perWorkerTotalChips[i]}ch)`)
        .join(" | ");
      console.log(
        `  🧭 [Affinity Shards] ${shardDesc} (Cross-worker chip dedup: -${shardStats.savedPct}%, saved ${shardStats.savedUploads} upload(s))`
      );
    }

    if (cli.batchUpload) {
      await Promise.all(
        connectedWorkers.map((w, idx) =>
          batchPreUploadIngredientsForWorker(w, workerShards[idx], cli.phase, aspectRatio, optCfg, cli, seriesDir, epDir).catch(
            (err) => {
              const em = String(err?.message || err);
              if (em.includes("[GUARDRAIL STOP]") || em.includes("[FLOW UPLOAD GUARD]")) {
                fatalStopErr = err;
                return;
              }
              console.warn(`  ⚠ [${w.id}] Batch Pre-Upload warning (${em.slice(0, 140)}) — per-shot fallback remains active.`);
            }
          )
        )
      );
      if (fatalStopErr) break;
    }

    const hasPendingWaveWork = () => workerShards.some((q) => q.length > 0);
    const claimNextWaveItem = (myIdx) => {
      if (workerShards[myIdx] && workerShards[myIdx].length > 0) {
        return workerShards[myIdx].shift();
      }
      // Work-stealing spillover: steal from the tail of the sibling worker with the longest queue
      let bestDonor = -1;
      let bestLen = 0;
      for (let k = 0; k < workerShards.length; k++) {
        if (k === myIdx) continue;
        if (workerShards[k].length > bestLen) {
          bestLen = workerShards[k].length;
          bestDonor = k;
        }
      }
      if (bestDonor >= 0) {
        return workerShards[bestDonor].pop();
      }
      return null;
    };

    const pickRerollShardIdx = (jobObj) => {
      const rawChips = Array.isArray(jobObj?.chips) ? jobObj.chips : [];
      const resolved = rawChips.map((c) => resolveVersionedChip(c, seriesDir, epDir).effectiveChip);
      let bestIdx = connectedWorkers.findIndex((cw) => !cw.retiredOutOfCredits);
      if (bestIdx < 0) bestIdx = 0;
      let bestHits = -1;
      for (let i = 0; i < connectedWorkers.length; i++) {
        if (connectedWorkers[i].retiredOutOfCredits) continue;
        const reg = connectedWorkers[i].uploadedRegistry;
        const hits = resolved.reduce((acc, ch) => acc + (reg.has(ch) ? 1 : 0), 0);
        if (hits > bestHits) {
          bestHits = hits;
          bestIdx = i;
        }
      }
      return bestIdx;
    };

    function dispatchToStreamSidecar(item) {
      if (!streamSidecar || cli.phase !== "videos") return;
      const { job, destFile, idx } = item;
      const isBridge = job.videoRenderTier === "VEO_BRIDGE_FIRST_LAST" || String(job.shotId || "").endsWith("_bridge");
      inFlightStreamCount++;
      streamSidecar
        .processClip({
          jobId: job.shotId,
          shotId: String(job.shotId || "").replace(/_bridge$/, ""),
          mp4Path: destFile,
          isBridge,
        })
        .then((res) => {
          if (!res) return;
          if (res.qc_pass) {
            streamOkCount++;
            console.log(`  ⚡ [STREAM-GPU OK] [${job.shotId}] ${res.summary} (${res.elapsed_sec}s)`);
            return;
          }
          if (res.should_reroll) {
            const nReroll = (streamRerollCounts.get(job.shotId) || 0) + 1;
            const errTxt = (res.errors || []).join("; ").slice(0, 180);
            if (nReroll <= cli.maxStreamRerolls) {
              try {
                if (fs.existsSync(destFile)) fs.unlinkSync(destFile);
              } catch {}
              streamRerollCounts.set(job.shotId, nReroll);
              streamAutoRerollCount++;
              completedCount = Math.max(0, completedCount - 1);
              if (res.use_frames_fallback && !isBridge) {
                job.forceFramesMode = true;
              }
              const targetShard = pickRerollShardIdx(job);
              workerShards[targetShard].push({ job, destFile, idx });
              console.warn(
                `  🔁 [STREAM-GPU AUTO-REROLL ${nReroll}/${cli.maxStreamRerolls}] [${job.shotId}] Failed local QC/ASR (${errTxt}) -> Re-queued to ${connectedWorkers[targetShard]?.id || "Flow pool"} immediately!`
              );
            } else {
              console.error(
                `  ✘ [STREAM-GPU FAILED_QC] [${job.shotId}] Failed local QC/ASR after ${nReroll} attempt(s) (${errTxt}) — escalation stop (preserving latest MP4 on disk for inspection)!`
              );
            }
          }
        })
        .catch((e) => {
          console.warn(`  ⚠ [STREAM-GPU] [${job.shotId}] Async sidecar error: ${e?.message || e}`);
        })
        .finally(() => {
          inFlightStreamCount = Math.max(0, inFlightStreamCount - 1);
        });
    }

    async function runWorkerLoop(worker, workerSlotIdx) {
      while (!fatalStopErr && !worker.retiredOutOfCredits) {
        const nextItem = claimNextWaveItem(workerSlotIdx);
        if (!nextItem) {
          if (inFlightStreamCount > 0) {
            await sleep(1000);
            continue;
          }
          break;
        }
        const { job, destFile, idx } = nextItem;

        const shotGenResLbl = cli.phase === "videos" ? ` · ${resolveJobGenRes(job, optCfg)}` : "";
        console.log(
          `▶ [${worker.id}] [${idx}/${activeJobs.length}] Rendering ${job.shotId} [${job.videoRenderTier || cli.phase} · ${job.durationBucketSec || "-"}s${shotGenResLbl}]...`
        );
        let shotOk = false;
        for (let attempt = 1; attempt <= 2; attempt++) {
          try {
            const runJob = prepareJobForVideoMode(job, cli.phase, cli.videoMode);
            runJob._isProAccount = Boolean(worker.isProWatermarkAccount);
            runJob._workerTier = worker.liveTier || worker.tier || "ULTRA";
            const uiLock = (fn) => withBrowserUiLock(worker.browserKey, fn);
            await executeShotOnPage(worker.page, runJob, cli.phase, destFile, aspectRatio, optCfg, worker.dlDir, {
              uiLock,
              sharedBrowser: Boolean(worker.sharedBrowser),
              separateWindow: Boolean(worker.separateWindow),
              cdpSess: worker.cdpSess || null,
              uploadedRegistry: worker.uploadedRegistry,
              seenMediaUrls: worker.seenMediaUrls,
              rawChips: runJob.chips || [],
              seriesDir,
              epDir,
            });
            if (cli.phase === "images" && job.isGridJob) {
              const sliceOut = await runSliceGridScript(seriesSlug, cli.episode, job.gridId, false);
              console.log(
                `  ✂ [${worker.id}] [${job.gridId}] Auto-sliced into ${(job.shotIds || []).length} Start-Frames: ${(job.shotIds || []).join(", ")}`
              );
              if (sliceOut) console.log(`    ${sliceOut}`);
            }
            const runGenRes = cli.phase === "videos" ? (runJob._lastGenRes || resolveJobGenRes(job, optCfg)) : "2K";
            const runDur = cli.phase === "videos" ? Number(job.durationBucketSec || 6) : 0;
            const uiCr = typeof runJob._lastUiCredits === "number" ? runJob._lastUiCredits : null;
            const formulaCr =
              cli.phase === "videos"
                ? runDur * (runGenRes === "720p" ? 3 : 1)
                : Number(optCfg.image_2k_credit_cost || 0);
            const chargedCr = uiCr !== null ? uiCr : formulaCr;
            const priorRerolls = streamRerollCounts.get(job.shotId) || 0;
            appendFlowCreditEvent(epDir, seriesSlug, cli.episode, {
              phase: cli.phase,
              shot_id: job.shotId,
              account_id: worker.accountId || worker.id,
              email: worker.expectedEmail || worker.id,
              tier: worker.liveTier || worker.tier || "ULTRA",
              model:
                cli.phase === "images"
                  ? String(optCfg.keyframe_model || "Nano Banana Pro")
                  : job.videoRenderTier === "OMNI_FLASH_DIALOGUE"
                    ? "Omni 1.2 Flash"
                    : "Veo 3.1 - Fast",
              gen_res: runGenRes,
              dl_res: cli.phase === "images" ? "2K" : String(dlOrder[0] || "1080p"),
              duration_sec: runDur,
              credits_used: chargedCr,
              credit_source: uiCr !== null ? "dom_ui" : "formula",
              is_reroll: priorRerolls > 0 || Boolean(cli.force),
              attempt: priorRerolls + attempt,
              note: `worker=${worker.id}`,
            });
            shotOk = true;
            completedCount++;
            if (cli.phase === "videos") {
              // Fire-and-forget to local GPU sidecar so browser worker starts next Flow video with 0ms wait!
              dispatchToStreamSidecar({ job, destFile, idx });
            }
            break;
          } catch (err) {
            const msg = String(err?.message || err);
            let isOutOfCredits = /out of credits|không đủ tín dụng|hết tín dụng|insufficient credits/i.test(msg);
            if (!isOutOfCredits && cli.phase === "videos" && /Bắt đầu tạo|Start generation/i.test(msg)) {
              const balNow = await withBrowserUiLock(worker.browserKey, () => probeFlowAccountCredits(worker.page)).catch(() => null);
              if (typeof balNow?.balance === "number" && balNow.balance < 24) {
                isOutOfCredits = true;
              }
            }
            if (isOutOfCredits) {
              worker.retiredOutOfCredits = true;
              const liveIdx = connectedWorkers.findIndex(
                (cw, ci) => ci !== workerSlotIdx && !cw.retiredOutOfCredits
              );
              if (liveIdx >= 0) {
                const leftover = workerShards[workerSlotIdx].splice(0);
                workerShards[liveIdx].push(nextItem, ...leftover);
                console.warn(
                  `  💳 [${worker.id}] Out of credits — retiring this worker & redistributing ${1 + leftover.length} pending shot(s) to [${connectedWorkers[liveIdx].id}]!`
                );
                return;
              }
              fatalStopErr = err;
              return;
            }
            if (msg.includes("[GUARDRAIL STOP]") || msg.includes("[CREDIT SHIELD ABORT]")) {
              fatalStopErr = err;
              return;
            }
            if (attempt < 2) {
              if (msg.includes("Could not find ingredient chip")) {
                worker.uploadedRegistry.clear();
              }
              if (cli.phase === "videos" && /POLICY REJECT|WRONG CARD GUARD/i.test(msg)) {
                job.forceFramesMode = true;
                console.warn(`  🔁 [${worker.id}] [${job.shotId}] Switching retry to Frame-0 Pixel-Lock (Khung hình + Omni 1.2 Flash) to bypass uploaded-video policy / reframe drift.`);
              }
              console.warn(`  ⚠ [${worker.id}] [${job.shotId}] Attempt ${attempt} hiccup (${msg.slice(0, 120)}) — reloading & retrying once...`);
              await withBrowserUiLock(worker.browserKey, async () => {
                if (worker.sharedBrowser) await worker.page.bringToFront().catch(() => {});
                await worker.page.goto(worker.projectUrl, { waitUntil: "domcontentloaded", timeout: 60000 }).catch(() => {});
                await ensureSignedInAndProjectReady(worker.page, worker.projectUrl);
              });
              await sleep(4000);
            } else {
              console.error(`  ✘ [${worker.id}] [${job.shotId}] Failed after 2 attempts: ${msg.slice(0, 160)} — continuing!`);
            }
          }
        }
        if (shotOk && hasPendingWaveWork()) {
          await sleep(staggerMs);
        }
      }
    }

    await Promise.all(connectedWorkers.map((w, idx) => runWorkerLoop(w, idx)));
  }
  if (streamSidecar) {
    const fin = await streamSidecar.finalize();
    if (fin) {
      console.log(
        `⚡ [STREAM-GPU FINALIZED] Streamed=${streamOkCount} OK | AutoRerolls=${streamAutoRerollCount} | RVC40k=${fin.rvc_locked_count || 0} | PeakVRAM=${fin.peak_total_vram_mb || 0} MB (${fin.finalize_sec || 0}s)`
      );
    }
  }
  // Probe live Google Flow account credit balances AFTER run & refresh per-episode + series .txt reports!
  try {
    for (const [aid, snap] of accountCreditSnapshots.entries()) {
      const afterInfo = await withBrowserUiLock(snap.worker.browserKey, () => probeFlowAccountCredits(snap.worker.page));
      snap.after = afterInfo;
      recordFlowAccountSession(epDir, seriesSlug, cli.episode, cli.phase, aid, snap.email, snap.before, afterInfo);
      if (snap.before?.balance != null && afterInfo?.balance != null) {
        const spent = Math.max(0, snap.before.balance - afterInfo.balance);
        console.log(
          `  💳 [${aid}] Live Flow balance AFTER run: ${afterInfo.balance.toLocaleString("vi-VN")} credits (DOM delta: -${spent} credits)`
        );
      }
    }
    const repRes = spawnSync(
      "uv",
      ["run", "python", "scripts/report_flow_credits.py", "--series", seriesSlug, "--episode", cli.episode],
      { cwd: WORKSPACE_ROOT, encoding: "utf8" }
    );
    const repOut = `${repRes.stdout || ""}`.trim();
    if (repOut) console.log(`📊 ${repOut}`);
  } catch (e) {
    console.warn(`  ⚠ Could not update Flow credit .txt report: ${e?.message || e}`);
  }

  for (const br of new Set(connectedWorkers.map((w) => w.browser))) {
    await br.close().catch(() => {});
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
