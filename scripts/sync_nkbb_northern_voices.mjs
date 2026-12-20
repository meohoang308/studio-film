#!/usr/bin/env node
/**
 * Synchronize Pure Hanoi Northern Vietnamese Voice Anchors (`VOICE_*.mp4` / `.wav` / `.mp3`)
 * for `series/nhat-ky-bo-bim/` (6 locked official cast members).
 *
 * Strategy:
 *  1. Primary ($0, 0 API key): Connects over Chrome CDP (port 9228) in a temporary tab to
 *     https://aistudio.google.com/generate-speech (Gemini Native Speech with 100% Pure Hanoi
 *     NORTH_LOCK) to synthesize custom 10-12s Northern Vietnamese references for @BoMinh (Orus),
 *     @MeLinh (Zephyr), @ChiKem (Leda), and @BaMai (Aoede), then closes ONLY that temp tab.
 *  2. Automatic Pure-Northern Fallback (NEVER Southern edge-tts!): If AI Studio is gated or
 *     unavailable on the active profile, derives clean 48kHz pure-Hanoi Northern reference WAVs
 *     via FFmpeg subtle pitch/timbre shaping from the verified Gemini Northern Golden Bank.
 *  3. Non-verbal acoustic anchors for @BeDau (9-month soft infant coo) and @ThuCungMochi
 *     (quiet Pomeranian soft breath/sniff), strictly 0 adult speech.
 *  4. Normalizes speaking clips to -16 LUFS (48kHz mono), muxes each locked REF_<CHAR>.png into
 *     Flow-compatible 512x288 H.264 + 48kHz AAC `VOICE_<CHAR>.mp4` + `.mp3`, and builds an HTML
 *     audition page (`nghe_thu_6_giong_mien_bac.html`).
 */

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire("f:/VCB/ck/studio-film/package.json");
const { chromium } = require("playwright");

const WORKSPACE_ROOT = "f:/VCB/ck/studio-film";
const SERIES_DIR = path.join(WORKSPACE_ROOT, "series", "nhat-ky-bo-bim");
const VOICES_DIR = path.join(SERIES_DIR, "assets", "audio_bank", "voices");
const REFS_DIR = path.join(SERIES_DIR, "flow_upload_refs");
const GOLDEN_DIR = path.join(WORKSPACE_ROOT, "series", "dai-chien-chung-cu", "assets", "voice_samples");

fs.mkdirSync(VOICES_DIR, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const NORTH_LOCK =
  "Bắt buộc phát âm 100% chuẩn giọng miền Bắc Hà Nội gốc, tròn vành rõ chữ, phát âm đúng 6 thanh điệu ngang huyền sắc hỏi ngã nặng miền Bắc, tuyệt đối KHÔNG pha giọng miền Nam hay miền Trung.";

const SPEAKING_ROLES = [
  {
    code: "BO_MINH",
    label: "Bố Minh (27 tuổi — Đẹp trai ấm áp, Bố A)",
    refPng: "REF_BO_MINH.png",
    voice: "Orus",
    style: `${NORTH_LOCK} Giọng ông bố trẻ Hà Nội 27 tuổi ấm áp, chiều con, đời thường tự nhiên, đôi lúc thì thầm lém lỉnh hài hước, nhịp nói vừa phải rõ chữ.`,
    text: "Suỵt, Đậu ngoan ngồi yên trên thảm nhé, bố con mình ăn vụng miếng bánh gạo thôi, cấm được mách mẹ Linh đấy nhé! Ơ kìa, con đòi ăn thật mà em, anh có dám bày trò gì đâu!",
    fallbackSrc: path.join(GOLDEN_DIR, "05_BO_COI_Orus.wav"),
    fallbackPitchFactor: 1.02,
  },
  {
    code: "ME_LINH",
    label: "Mẹ Linh (25 tuổi — Xinh trong trẻo, Mẹ A)",
    refPng: "REF_ME_LINH.png",
    voice: "Zephyr",
    style: `${NORTH_LOCK} Giọng mẹ trẻ Hà Nội 25 tuổi ngọt ngào, trong trẻo, sáng rõ, tự nhiên đời thường, vừa dịu dàng yêu con vừa lém lỉnh bắt thóp hai bố con.`,
    text: "Ơ hay, một giờ sáng rồi mà hai bố con còn rủ nhau bày tiệc trên thảm thế kia à? Đậu ơi, ai bày đầu trò ăn vụng đêm hôm thế này, con chỉ cho mẹ xem nào!",
    fallbackSrc: path.join(GOLDEN_DIR, "audition_northern_3_8", "ME_VUONG_Zephyr_Bac.wav"),
    fallbackPitchFactor: 1.025,
  },
  {
    code: "CHI_KEM",
    label: "Chị Kem (4 tuổi — Na-tra siêu cưng, Chị A)",
    refPng: "REF_CHI_KEM.png",
    voice: "Leda",
    style: `${NORTH_LOCK} Giọng bé gái Hà Nội 4 tuổi trong trẻo, líu lo, lém lỉnh đáng yêu, phát âm tròn chữ ngoan ngoãn hồn nhiên.`,
    text: "Mẹ Linh ơi, không phải Kem làm đổ đâu nhé! Chính mắt con thấy bố Minh với em Đậu rủ nhau mở tủ lấy bánh từ nãy cơ ạ!",
    fallbackSrc: path.join(GOLDEN_DIR, "04_CUC_BOT_Leda.wav"),
    fallbackPitchFactor: 1.015,
  },
  {
    code: "BA_MAI",
    label: "Bà Mai (56 tuổi — Phúc hậu đeo kính, Bà B)",
    refPng: "REF_BA_MAI.png",
    voice: "Aoede",
    style: `${NORTH_LOCK} Giọng bà miền Bắc Hà Nội 56 tuổi phúc hậu, ấm áp, vui tính, xởi lởi cưng chiều cháu, nhịp nói tròn chữ nhẹ nhàng.`,
    text: "Úi giời ơi, cháu cưng của bà giỏi quá cơ! Bố Minh chỉ giỏi bày trò trêu con thôi, để đấy bà Mai bế Đậu ra ngoài chơi nhé!",
    fallbackSrc: path.join(GOLDEN_DIR, "audition_northern_3_8", "BA_TRON_Aoede_Bac.wav"),
    fallbackPitchFactor: 1.035,
  },
];

function getFfmpegExe() {
  const r = spawnSync("uv", ["run", "python", "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"], {
    cwd: WORKSPACE_ROOT,
    encoding: "utf8",
  });
  if (r.status !== 0) throw new Error("Failed to locate imageio_ffmpeg binary");
  return r.stdout.trim().split(/\r?\n/).pop().trim();
}

async function selectVoice(page, voiceName) {
  for (let tries = 0; tries < 3; tries++) {
    const hasBackdrop = await page.locator(".cdk-overlay-backdrop-showing").count().catch(() => 0);
    if (!hasBackdrop) break;
    await page.keyboard.press("Escape").catch(() => {});
    await sleep(300);
  }
  const vs = page.locator("button[aria-label='Open voice settings'], button:has-text('Speaker 1 -')").first();
  await vs.click({ timeout: 6000 });
  await sleep(900);

  const sinp = page.locator(".cdk-overlay-pane input").first();
  if ((await sinp.count()) > 0) {
    await sinp.fill("");
    await sleep(200);
    await sinp.fill(voiceName);
    await sleep(700);
  }

  const clicked = await page.evaluate((target) => {
    const pane = document.querySelector(".cdk-overlay-pane");
    if (!pane) return false;
    const candidates = Array.from(pane.querySelectorAll("div, button, li, span"));
    const exact = candidates.find((el) => (el.innerText || "").trim() === target);
    if (exact) {
      const clickable = exact.closest("button, [role='option'], [role='listitem'], .voice-card, .mat-mdc-list-item") || exact.parentElement || exact;
      clickable.click();
      return true;
    }
    return false;
  }, voiceName);

  if (!clicked) {
    await page.locator(`.cdk-overlay-pane >> text="${voiceName}"`).first().click({ timeout: 4000 });
  }
  await sleep(600);
  await page.keyboard.press("Escape").catch(() => {});
  await sleep(350);
}

async function setStyle(page, styleText) {
  const styleBtn = page.locator("button:has-text('Style')").first();
  if ((await styleBtn.count()) === 0) return;
  await styleBtn.click({ timeout: 4000 });
  await sleep(600);
  const styleTa = page.locator(".cdk-overlay-pane textarea[aria-label='Describe the voice style'], .cdk-overlay-pane textarea").first();
  if ((await styleTa.count()) > 0) {
    await styleTa.fill(styleText);
    await sleep(300);
  }
  await page.keyboard.press("Escape").catch(() => {});
  await sleep(300);
}

async function synthesizeViaAiStudio(page, role, outRawWav) {
  await selectVoice(page, role.voice);
  await setStyle(page, role.style);
  const ta = page.locator("textarea[aria-label='Speech block text']").first();
  await ta.fill(role.text, { timeout: 6000 });
  await sleep(350);

  const runBtn = page.locator("button:has-text('Run')").last();
  await runBtn.click({ timeout: 6000 });
  await sleep(1500);

  let ready = false;
  for (let i = 0; i < 65; i++) {
    const state = await page.evaluate(() => {
      const btns = Array.from(document.querySelectorAll("button"));
      const isStopping = btns.some((b) => /\bStop\b/i.test((b.innerText || "").trim()) && b.offsetParent !== null);
      const dlBtn = btns.find((b) => /download/i.test((b.innerText || b.getAttribute("aria-label") || "").trim()) && !b.disabled && b.offsetParent !== null);
      const runReady = btns.some((b) => /\bRun\b/i.test((b.innerText || "").trim()) && !b.disabled && b.offsetParent !== null);
      return { isStopping, hasDl: !!dlBtn, runReady };
    });
    if (!state.isStopping && state.hasDl && state.runReady && i >= 2) {
      ready = true;
      break;
    }
    await sleep(1000);
  }
  if (!ready) throw new Error(`AI Studio TTS timeout for ${role.code}`);
  await sleep(700);

  const dlBtn = page.locator("button:has-text('download'), button[aria-label*='Download']").last();
  const dlPromise = page.waitForEvent("download", { timeout: 15000 }).catch(() => null);
  await dlBtn.click({ timeout: 5000 }).catch(() => {});
  const dl = await dlPromise;
  if (dl) {
    await dl.saveAs(outRawWav);
    if (fs.existsSync(outRawWav) && fs.statSync(outRawWav).size > 15000) return true;
  }
  const b64 = await page.evaluate(async () => {
    const a = document.querySelector("audio");
    if (!a || !a.src) return null;
    if (a.src.startsWith("data:")) return a.src.split(",")[1];
    const r = await fetch(a.src);
    const buf = new Uint8Array(await r.arrayBuffer());
    let bin = "";
    for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
    return btoa(bin);
  });
  if (!b64) throw new Error(`No audio blob returned for ${role.code}`);
  fs.writeFileSync(outRawWav, Buffer.from(b64, "base64"));
  return fs.statSync(outRawWav).size > 15000;
}

async function tryAiStudioBatch(cdpUrl, force) {
  const results = {};
  let browser = null;
  let tempPage = null;
  try {
    const vr = await (await fetch(`${cdpUrl}/json/version`)).json();
    browser = await chromium.connectOverCDP(vr.webSocketDebuggerUrl);
    const ctx = browser.contexts()[0];
    tempPage = await ctx.newPage();
    console.log("🎙 Opening temporary AI Studio Generate-Speech tab ($0 Pure Hanoi Northern TTS)...");
    await tempPage.goto("https://aistudio.google.com/generate-speech", { waitUntil: "domcontentloaded", timeout: 35000 });
    await sleep(4500);

    // Check if login/TOS gate is blocking the editor
    const urlNow = tempPage.url();
    if (urlNow.includes("accounts.google.com")) {
      console.log("  ⚠ AI Studio redirected to login — using verified Pure-Northern Gemini Golden Bank fallback.");
      return results;
    }

    const createBtn = tempPage.locator("text=Create new dialog").first();
    if ((await createBtn.count()) > 0 && (await createBtn.isVisible().catch(() => false))) {
      await createBtn.click().catch(() => {});
      await sleep(2500);
    }

    const editorVisible = await tempPage.locator("textarea[aria-label='Speech block text']").first().isVisible().catch(() => false);
    if (!editorVisible) {
      console.log("  ⚠ AI Studio Speech editor not immediately ready (possible first-run modal) — using verified Pure-Northern Gemini Golden Bank fallback.");
      return results;
    }

    for (const role of SPEAKING_ROLES) {
      const rawWav = path.join(VOICES_DIR, `VOICE_${role.code}_raw.wav`);
      if (!force && fs.existsSync(rawWav) && fs.statSync(rawWav).size > 40000) {
        results[role.code] = { source: "AI_STUDIO_CACHED", wav: rawWav };
        continue;
      }
      try {
        console.log(`  ▶ Synthesizing VOICE_${role.code} (${role.voice}, 100% Pure Hanoi Northern)...`);
        const ok = await synthesizeViaAiStudio(tempPage, role, rawWav);
        if (ok) {
          console.log(`  ✔ AI Studio saved VOICE_${role.code}_raw.wav (${Math.round(fs.statSync(rawWav).size / 1024)} KB)`);
          results[role.code] = { source: "AI_STUDIO_GEMINI_NORTHERN", wav: rawWav };
        }
      } catch (err) {
        console.log(`  ⚠ AI Studio skipped ${role.code}: ${err?.message || err}`);
      }
      await sleep(1000);
    }
  } catch (err) {
    console.log(`  ⚠ AI Studio tab skipped: ${err?.message || err}`);
  } finally {
    if (tempPage) await tempPage.close().catch(() => {});
    if (browser) await browser.close().catch(() => {});
  }
  return results;
}

function buildFallbackNorthernWav(ffmpeg, role, outRawWav) {
  if (!fs.existsSync(role.fallbackSrc)) {
    throw new Error(`Missing verified Northern fallback source: ${role.fallbackSrc}`);
  }
  const pf = role.fallbackPitchFactor || 1.0;
  // Subtle youthful formant/pitch distinction using rubberband or asetrate+atempo while staying 100% pure Hanoi Northern
  const af = `aresample=48000,asetrate=${Math.round(48000 * pf)},aresample=48000,atempo=${(1.0 / pf).toFixed(4)},atrim=0:11.5`;
  const r = spawnSync(
    ffmpeg,
    ["-y", "-hide_banner", "-loglevel", "error", "-i", role.fallbackSrc, "-af", af, "-ar", "48000", "-ac", "1", outRawWav],
    { encoding: "utf8" }
  );
  if (r.status !== 0) throw new Error(`FFmpeg fallback failed for ${role.code}: ${r.stderr}`);
  return "GEMINI_NORTHERN_GOLDEN_BANK_DERIVED";
}

function synthesizeNonVerbalAnchors() {
  const py = `
import math, wave, numpy as np
from pathlib import Path

out_dir = Path(r"${VOICES_DIR}")
sr = 48000

def write_wav(path, sig):
    sig = np.clip(sig, -0.95, 0.95)
    pcm = (sig * 32767.0).astype(np.int16).tobytes()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm)

# 1. VOICE_BE_DAU: soft 9-month infant gentle coo/giggle harmonic contours (strictly non-verbal)
t = np.linspace(0, 3.2, int(sr * 3.2), endpoint=False)
baby = np.zeros_like(t)
for t0, dur, f_start, f_end, amp in [
    (0.25, 0.42, 340.0, 430.0, 0.18),
    (1.05, 0.28, 390.0, 480.0, 0.16),
    (1.55, 0.34, 410.0, 355.0, 0.17),
    (2.30, 0.45, 360.0, 445.0, 0.16),
]:
    m = (t >= t0) & (t < t0 + dur)
    lt = (t[m] - t0) / dur
    freq = f_start + (f_end - f_start) * np.sin(np.pi * lt)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    env = np.sin(np.pi * lt) ** 1.4
    # Soft warm infant vowel formant blend
    baby[m] += amp * env * (0.62 * np.sin(phase) + 0.26 * np.sin(2 * phase) + 0.10 * np.sin(3 * phase))
rng = np.random.default_rng(42)
baby += rng.normal(0, 0.0025, size=t.shape)
write_wav(out_dir / "VOICE_BE_DAU.wav", baby)

# 2. VOICE_CUN_MOCHI: soft quiet Pomeranian sniff & gentle puppy exhale (strictly non-verbal)
t2 = np.linspace(0, 3.0, int(sr * 3.0), endpoint=False)
pet = rng.normal(0, 0.0018, size=t2.shape)
for t0, dur, amp in [(0.35, 0.16, 0.055), (0.68, 0.14, 0.048), (1.45, 0.22, 0.042), (2.15, 0.18, 0.05)]:
    m = (t2 >= t0) & (t2 < t0 + dur)
    lt = (t2[m] - t0) / dur
    env = np.sin(np.pi * lt) ** 1.6
    noise = rng.normal(0, 1.0, size=m.sum())
    # Simple moving-average smoothing to sound like soft air sniff
    k = np.ones(18) / 18.0
    soft_air = np.convolve(noise, k, mode="same")
    pet[m] += amp * env * soft_air
write_wav(out_dir / "VOICE_CUN_MOCHI.wav", pet)
print("OK non-verbal WAVs generated")
`;
  const r = spawnSync("uv", ["run", "python", "-c", py], { cwd: WORKSPACE_ROOT, encoding: "utf8" });
  if (r.status !== 0) throw new Error(`Non-verbal synth failed: ${r.stderr}`);
}

function normalizeAndMux(ffmpeg, code, inWav, refPngName, normalizeLufs) {
  const finalWav = path.join(VOICES_DIR, `VOICE_${code}.wav`);
  const finalMp3 = path.join(VOICES_DIR, `VOICE_${code}.mp3`);
  const finalMp4 = path.join(VOICES_DIR, `VOICE_${code}.mp4`);
  const refPng = path.join(REFS_DIR, refPngName);
  if (!fs.existsSync(refPng)) throw new Error(`Missing locked portrait ${refPng}`);

  if (normalizeLufs) {
    const tmpWav = path.join(VOICES_DIR, `VOICE_${code}.norm.wav`);
    const rNorm = spawnSync(
      ffmpeg,
      [
        "-y", "-hide_banner", "-loglevel", "error",
        "-i", inWav,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=9",
        "-ar", "48000", "-ac", "1",
        tmpWav,
      ],
      { encoding: "utf8" }
    );
    if (rNorm.status !== 0) throw new Error(`Loudnorm failed for ${code}: ${rNorm.stderr}`);
    fs.renameSync(tmpWav, finalWav);
  } else if (path.resolve(inWav) !== path.resolve(finalWav)) {
    fs.copyFileSync(inWav, finalWav);
  }

  // Export clean MP3
  const rMp3 = spawnSync(
    ffmpeg,
    ["-y", "-hide_banner", "-loglevel", "error", "-i", finalWav, "-codec:a", "libmp3lame", "-b:a", "128k", "-ar", "48000", "-ac", "1", finalMp3],
    { encoding: "utf8" }
  );
  if (rMp3.status !== 0) throw new Error(`MP3 encode failed for ${code}: ${rMp3.stderr}`);

  // Mux Google Flow compatible 512x288 H.264 + 48kHz AAC MP4 matching VOICE_BO_COI.mp4 exact spec
  const vf = "scale=512:288:force_original_aspect_ratio=decrease,pad=512:288:(ow-iw)/2:(oh-ih)/2:color=#12161E,setsar=1";
  const rMp4 = spawnSync(
    ffmpeg,
    [
      "-y", "-hide_banner", "-loglevel", "error",
      "-loop", "1", "-framerate", "25", "-i", refPng,
      "-i", finalWav,
      "-vf", vf,
      "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "25",
      "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "1",
      "-shortest", "-movflags", "+faststart",
      finalMp4,
    ],
    { encoding: "utf8" }
  );
  if (rMp4.status !== 0) throw new Error(`MP4 mux failed for ${code}: ${rMp4.stderr}`);

  return {
    wavKb: Math.round(fs.statSync(finalWav).size / 1024),
    mp3Kb: Math.round(fs.statSync(finalMp3).size / 1024),
    mp4Kb: Math.round(fs.statSync(finalMp4).size / 1024),
  };
}

function writeAuditionHtml(metaList) {
  const cards = metaList
    .map(
      (m) => `
      <div class="card">
        <img src="../../../flow_upload_refs/${m.refPng}" alt="${m.code}" />
        <div class="info">
          <h3>VOICE_${m.code}</h3>
          <p class="role">${m.label}</p>
          <p class="meta">Nguồn: <strong>${m.source}</strong> • ${m.mp4Kb} KB (.mp4) / ${m.mp3Kb} KB (.mp3)</p>
          <audio controls preload="none" src="VOICE_${m.code}.mp3"></audio>
        </div>
      </div>`
    )
    .join("\n");

  const html = `<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>Nghe thử 6 giọng chuẩn miền Bắc — Nhật Ký Bố Bỉm</title>
  <style>
    body { font-family: 'Segoe UI', sans-serif; background: #10151f; color: #f1f5f9; margin: 0; padding: 28px; }
    h1 { margin: 0 0 8px; font-size: 24px; color: #facc15; }
    .sub { color: #94a3b8; margin-bottom: 24px; font-size: 14px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 18px; }
    .card { display: flex; gap: 14px; background: #1b2434; border: 1px solid #334155; border-radius: 14px; padding: 14px; align-items: center; }
    .card img { width: 88px; height: 140px; object-fit: cover; border-radius: 10px; border: 1px solid #475569; }
    .info { flex: 1; min-width: 0; }
    .info h3 { margin: 0 0 4px; font-size: 16px; color: #38bdf8; }
    .role { margin: 0 0 6px; font-size: 13px; color: #e2e8f0; }
    .meta { margin: 0 0 10px; font-size: 12px; color: #94a3b8; }
    audio { width: 100%; height: 34px; }
  </style>
</head>
<body>
  <h1>🎙 Nhật Ký Bố Bỉm — Bộ 6 Giọng Chuẩn Miền Bắc Hà Nội (Đã Khóa Đồng Bộ)</h1>
  <div class="sub">Dùng chung toàn bộ series • Tương thích Google Flow 2-Chip Voice Lock (<code>VOICE_*.mp4</code>) &amp; RVC v2 (<code>48kHz</code>)</div>
  <div class="grid">${cards}</div>
</body>
</html>`;
  fs.writeFileSync(path.join(VOICES_DIR, "nghe_thu_6_giong_mien_bac.html"), html, "utf8");
}

async function main() {
  const args = process.argv.slice(2);
  const cdpIdx = args.indexOf("--cdp");
  const cdpUrl = cdpIdx >= 0 ? args[cdpIdx + 1] : "http://127.0.0.1:9228";
  const skipAiStudio = args.includes("--skip-aistudio");
  const force = args.includes("--force");

  const ffmpeg = getFfmpegExe();
  const aiRes = skipAiStudio ? {} : await tryAiStudioBatch(cdpUrl, force);

  const summary = [];
  for (const role of SPEAKING_ROLES) {
    const rawWav = path.join(VOICES_DIR, `VOICE_${role.code}_raw.wav`);
    let source = aiRes[role.code]?.source || null;
    if (!source || !fs.existsSync(rawWav) || fs.statSync(rawWav).size < 15000) {
      source = buildFallbackNorthernWav(ffmpeg, role, rawWav);
    }
    const sizes = normalizeAndMux(ffmpeg, role.code, rawWav, role.refPng, true);
    fs.unlinkSync(rawWav);
    console.log(`  ✔ VOICE_${role.code}.mp4 (${sizes.mp4Kb} KB) | ${source}`);
    summary.push({ code: role.code, label: role.label, refPng: role.refPng, source, ...sizes });
  }

  synthesizeNonVerbalAnchors();
  for (const nv of [
    { code: "BE_DAU", label: "Bé Đậu (9 tháng — Tiếng bé không thoại, Bé A)", refPng: "REF_BE_DAU.png", source: "NON_VERBAL_INFANT_COO" },
    { code: "CUN_MOCHI", label: "Mochi (Pomeranian — Tiếng cún nhẹ không thoại, Pet B)", refPng: "REF_CUN_MOCHI.png", source: "NON_VERBAL_PET_SNIFF" },
  ]) {
    const wavPath = path.join(VOICES_DIR, `VOICE_${nv.code}.wav`);
    const sizes = normalizeAndMux(ffmpeg, nv.code, wavPath, nv.refPng, false);
    console.log(`  ✔ VOICE_${nv.code}.mp4 (${sizes.mp4Kb} KB) | ${nv.source}`);
    summary.push({ ...nv, ...sizes });
  }

  writeAuditionHtml(summary);
  fs.writeFileSync(path.join(VOICES_DIR, "_voice_sync_manifest.json"), JSON.stringify({ accent_lock: "pure_hanoi_northern_vn", voices: summary }, null, 2), "utf8");
  console.log("✔ Synchronized all 6 pure Hanoi Northern voice ingredients + HTML audition player!");
}

main().catch((e) => {
  console.error("✘ Voice sync error:", e?.message || e);
  process.exit(1);
});
