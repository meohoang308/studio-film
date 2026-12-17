#!/usr/bin/env node
/**
 * Scalable Multi-Account Isolated Chrome CDP Pool Launcher (`scripts/launch_flow_chrome_pool.mjs`).
 *
 * Reads `config/studio.config.json` -> `providers.video_image.options["google-flow-cdp"].flow_account_pool`
 * and launches 1..8 isolated Chrome profiles (`--user-data-dir`) with anti-background-throttling flags
 * and tiled non-minimized windows (`--new-window`) so multi-account Pro/Ultra pools run with 0 uiLock contention.
 *
 * Usage:
 *   node scripts/launch_flow_chrome_pool.mjs [--tier all|pro|ultra] [--only acc2,acc3,acc4] [--max 8] [--dry-run] [url1 url2 ...]
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WORKSPACE_ROOT = path.resolve(__dirname, "..");

function expandEnvVarsWin(str) {
  return String(str || "").replace(/%([^%]+)%/g, (_, name) => process.env[name] || `%${name}%`);
}

function findChromeExe() {
  const candidates = [
    process.env.CHROME_EXE,
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  return candidates[0] || "chrome.exe";
}

function parsePoolArgs(argv = process.argv.slice(2)) {
  const out = {
    tier: "all",
    only: null,
    max: 8,
    dryRun: false,
    positionalUrls: [],
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--tier") out.tier = String(argv[++i] || "all").toLowerCase();
    else if (a === "--only" || a === "--only-accounts") {
      out.only = new Set(
        String(argv[++i] || "")
          .split(",")
          .map((s) => s.trim().toLowerCase())
          .filter(Boolean)
      );
    } else if (a === "--max" || a === "--workers") {
      out.max = Math.max(1, Math.min(8, Number(argv[++i] || 8)));
    } else if (a === "--dry-run" || a === "--dry-check") {
      out.dryRun = true;
    } else if (/^https?:\/\//i.test(a)) {
      out.positionalUrls.push(a);
    }
  }
  return out;
}

function extractPort(cdpUrl) {
  const m = String(cdpUrl || "").match(/:(\d+)/);
  return m ? Number(m[1]) : null;
}

function assertIsolatedProfileDir(profileDir, accountId) {
  const expanded = path.resolve(expandEnvVarsWin(profileDir));
  const defaultUserData = path.resolve(expandEnvVarsWin("%LOCALAPPDATA%\\Google\\Chrome\\User Data"));
  if (!profileDir || expanded.toLowerCase() === defaultUserData.toLowerCase()) {
    throw new Error(
      `[GUARDRAIL STOP] Account '${accountId}' points to Chrome Default User Data ('${expanded}'). Dedicated isolated profile_dir is required!`
    );
  }
  return expanded;
}

async function isPortReady(port) {
  try {
    const res = await fetch(`http://127.0.0.1:${port}/json/version`, {
      signal: AbortSignal.timeout(1200),
    });
    return res.ok;
  } catch {
    return false;
  }
}

export function selectPoolAccounts(poolList, opts) {
  const enabled = (poolList || []).filter((a) => a && a.enabled !== false);
  const filtered = enabled.filter((a) => {
    if (opts.only && opts.only.size > 0) {
      const idLow = String(a.id || "").toLowerCase();
      const emailLow = String(a.expected_email || "").toLowerCase();
      const labelLow = String(a.label || "").toLowerCase();
      return Array.from(opts.only).some(
        (tok) => idLow === tok || (emailLow && emailLow === tok) || labelLow.includes(tok)
      );
    }
    if (a.manual_only) return false;
    if (opts.tier && opts.tier !== "all") {
      return String(a.tier || "").toLowerCase() === opts.tier;
    }
    return true;
  });
  return filtered.slice(0, Math.max(1, Math.min(8, Number(opts.max || 8))));
}

async function main() {
  const opts = parsePoolArgs();
  const cfgPath = path.join(WORKSPACE_ROOT, "config", "studio.config.json");
  const cfg = JSON.parse(fs.readFileSync(cfgPath, "utf8"));
  const flowOpts = cfg?.providers?.video_image?.options?.["google-flow-cdp"] || {};
  const pool = flowOpts.flow_account_pool || [];
  const selected = selectPoolAccounts(pool, opts);

  if (selected.length === 0) {
    console.warn("⚠ No matching enabled accounts found in config/studio.config.json flow_account_pool.");
    process.exit(0);
  }

  const chromeExe = findChromeExe();
  console.log(
    `🚀 Chrome-Flow-Studio Pool Launcher (${selected.length} account(s), tier=${opts.tier}, max=${opts.max}${opts.dryRun ? ", DRY-RUN" : ""})`
  );

  let launched = 0;
  let alreadyActive = 0;
  for (let i = 0; i < selected.length; i++) {
    const acc = selected[i];
    const port = extractPort(acc.cdp_url);
    if (!port) {
      console.warn(`  ⚠ [${acc.id}] Invalid cdp_url '${acc.cdp_url}' — skipping.`);
      continue;
    }
    const profileDir = assertIsolatedProfileDir(acc.profile_dir, acc.id);
    const targetUrl = opts.positionalUrls[i] || acc.project_url || "https://flow.google.com";
    const winX = 40 + (i % 4) * 220;
    const winY = 30 + (i % 3) * 40;
    const chromeArgs = [
      `--remote-debugging-port=${port}`,
      `--user-data-dir=${profileDir}`,
      "--new-window",
      `--window-position=${winX},${winY}`,
      "--window-size=1040,900",
      "--no-first-run",
      "--no-default-browser-check",
      "--disable-background-timer-throttling",
      "--disable-backgrounding-occluded-windows",
      "--disable-renderer-backgrounding",
      targetUrl,
    ];

    if (opts.dryRun) {
      console.log(
        `  [DRY-RUN] ${acc.id} [${acc.tier || "std"}] port=${port} profile="${profileDir}" url="${targetUrl}"`
      );
      console.log(`            flags: ${chromeArgs.slice(2, -1).join(" ")}`);
      continue;
    }

    if (await isPortReady(port)) {
      console.log(`  [OK] ${acc.id} [${acc.tier || "std"}] already active on CDP port ${port}.`);
      alreadyActive++;
      continue;
    }

    console.log(`  [LAUNCH] ${acc.id} [${acc.tier || "std"}] on CDP port ${port} -> ${profileDir}`);
    const child = spawn(chromeExe, chromeArgs, {
      detached: true,
      stdio: "ignore",
    });
    child.unref();
    launched++;
  }

  if (!opts.dryRun) {
    console.log(
      `\n[READY] Chrome-Flow-Studio Pool: ${alreadyActive} already active, ${launched} newly launched (${selected.length} total, ports ${selected.map((a) => extractPort(a.cdp_url)).join(", ")}).`
    );
    console.log(
      "  - Run with up to 8 parallel accounts: node scripts/flow_browser_zero_token.mjs --episode <ep_id> --phase videos --workers <1..8>"
    );
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error("✘ launch_flow_chrome_pool.mjs error:", err?.message || err);
    process.exit(1);
  });
}
