#!/usr/bin/env node
/**
 * Stage 2: Combo A + B Metric 3D Stage & Standee Pre-Comp Engine (`scripts/render_3d_layout.mjs`).
 *
 * Implements:
 *   - Method A (`A_SCALE_LOCK_START`): Exact metric 3D room + height-calibrated RGBA character
 *     standee cards (`MUOP_CAM=0.30m < CAU_VANG=0.38m < stool=0.42m`, `BO_COI=1.51m < fridge=1.78m`)
 *     -> exports `guides_3d/<shot>_start_guide.png` as a hard scale/position blueprint for Nano Banana 3.
 *   - Method B (`B_BRIDGE_FIRST_LAST`): 3D Camera Trajectory Bridge exporting BOTH Start & End
 *     3D guides for silent pan/dolly/travel shots -> Nano Banana 3 -> Veo Frames-to-Video (First + Last).
 *
 * Usage:
 *   node scripts/render_3d_layout.mjs [--series <slug>] --episode <ep_id>
 *        [--only sh1,sh2] [--mode standee|dummy] [--preview-sheet] [--with-thumbs]
 */

import fs from "node:fs";
import http from "node:http";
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
    only: null,
    mode: "standee",
    previewSheet: false,
    withThumbs: false,
    epDir: null,
  };
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--series") out.series = args[++i];
    else if (args[i] === "--episode") out.episode = args[++i];
    else if (args[i] === "--ep-dir") out.epDir = args[++i];
    else if (args[i] === "--only") {
      out.only = new Set(
        String(args[++i] || "")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean)
      );
    } else if (args[i] === "--mode") out.mode = args[++i] || "standee";
    else if (args[i] === "--preview-sheet") out.previewSheet = true;
    else if (args[i] === "--with-thumbs") out.withThumbs = true;
  }
  if (!out.episode) {
    console.error(
      "Usage: node scripts/render_3d_layout.mjs [--series <slug>] --episode <ep_id> [--only csv] [--mode standee|dummy] [--preview-sheet]"
    );
    process.exit(1);
  }
  return out;
}

function startLocalThreeServer(standeesDir) {
  const threeModulePath = path.join(WORKSPACE_ROOT, "node_modules", "three", "build", "three.module.js");
  const threeCorePath = path.join(WORKSPACE_ROOT, "node_modules", "three", "build", "three.core.js");

  const html = `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>html, body { margin: 0; padding: 0; overflow: hidden; background: #161920; }</style>
  <script type="importmap">
    { "imports": { "three": "/three.module.js" } }
  </script>
</head>
<body>
<script type="module">
import * as THREE from "three";

const _texLoader = new THREE.TextureLoader();
const _texCache = new Map();

function loadStandeeTexture(url) {
  if (_texCache.has(url)) return _texCache.get(url);
  const p = new Promise((resolve) => {
    _texLoader.load(
      url,
      (tex) => {
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.needsUpdate = true;
        resolve(tex);
      },
      undefined,
      () => resolve(null)
    );
  });
  _texCache.set(url, p);
  return p;
}

function makeWoodPlankTexture(baseHex = "#bd8349", darkSeams = true) {
  const cv = document.createElement("canvas");
  cv.width = 512;
  cv.height = 512;
  const ctx = cv.getContext("2d");
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 512, 512);
  const tones = ["#c88f52", "#be8449", "#d1985b", "#b57b42", "#c38a4e"];
  const rows = 14;
  const plankH = 512 / rows;
  const plankW = 256;
  for (let r = 0; r < rows; r++) {
    const offX = (r % 2) * 128;
    for (let c = -1; c < 4; c++) {
      ctx.fillStyle = tones[(r * 7 + c + 10) % tones.length];
      ctx.fillRect(c * plankW + offX, r * plankH, plankW, plankH);
      if (darkSeams) {
        ctx.strokeStyle = "rgba(92, 56, 26, 0.16)";
        ctx.lineWidth = 1;
        ctx.strokeRect(c * plankW + offX + 0.5, r * plankH + 0.5, plankW - 1, plankH - 1);
      }
    }
  }
  const tex = new THREE.CanvasTexture(cv);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 4);
  tex.center.set(0.5, 0.5);
  tex.rotation = Math.PI / 2;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeCeramicTileTexture(baseHex = "#ece7dc", groutRgba = "rgba(155, 146, 134, 0.28)") {
  const cv = document.createElement("canvas");
  cv.width = 512;
  cv.height = 512;
  const ctx = cv.getContext("2d");
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 512, 512);
  const n = 8;
  const step = 512 / n;
  const c = new THREE.Color(baseHex);
  for (let r = 0; r < n; r++) {
    for (let col = 0; col < n; col++) {
      const shade = ((r * 3 + col * 5) % 3 - 1) * 0.015;
      const tileCol = c.clone().offsetHSL(0, 0, shade);
      ctx.fillStyle = "#" + tileCol.getHexString();
      ctx.fillRect(col * step, r * step, step, step);
      ctx.strokeStyle = groutRgba;
      ctx.lineWidth = 2;
      ctx.strokeRect(col * step + 1, r * step + 1, step - 2, step - 2);
    }
  }
  const tex = new THREE.CanvasTexture(cv);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 4);
  tex.center.set(0.5, 0.5);
  tex.rotation = Math.PI / 2;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeBreezeBlockTexture() {
  const cv = document.createElement("canvas");
  cv.width = 512;
  cv.height = 512;
  const ctx = cv.getContext("2d");
  ctx.clearRect(0, 0, 512, 512);
  const n = 4;
  const cell = 512 / n;
  for (let gx = 0; gx < n; gx++) {
    for (let gy = 0; gy < n; gy++) {
      const x = gx * cell;
      const y = gy * cell;
      ctx.fillStyle = "#b55d40";
      ctx.fillRect(x, y, cell, cell);
      ctx.strokeStyle = "#8a422b";
      ctx.lineWidth = 4;
      ctx.strokeRect(x + 2, y + 2, cell - 4, cell - 4);
      // Cut out diamond aperture cleanly
      ctx.save();
      ctx.globalCompositeOperation = "destination-out";
      ctx.beginPath();
      ctx.moveTo(x + cell * 0.5, y + cell * 0.16);
      ctx.lineTo(x + cell * 0.84, y + cell * 0.5);
      ctx.lineTo(x + cell * 0.5, y + cell * 0.84);
      ctx.lineTo(x + cell * 0.16, y + cell * 0.5);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }
  }
  const tex = new THREE.CanvasTexture(cv);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 4);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeSkyTexture(isNight) {
  const cv = document.createElement("canvas");
  cv.width = 256;
  cv.height = 256;
  const ctx = cv.getContext("2d");
  const grad = ctx.createLinearGradient(0, 0, 0, 256);
  if (isNight) {
    grad.addColorStop(0, "#0a1428");
    grad.addColorStop(1, "#182b4a");
  } else {
    grad.addColorStop(0, "#cfe7ff");
    grad.addColorStop(1, "#fff1d6");
  }
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 256, 256);
  if (isNight) {
    // Soft distant city building silhouettes with subtle warm lit apartment windows (NO blocky square sky stars!)
    ctx.fillStyle = "#0e1b30";
    for (let b = 0; b < 8; b++) {
      const bh = 35 + ((b * 29) % 55);
      ctx.fillRect(b * 32, 256 - bh, 28, bh);
    }
  }
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function buildRecognizableFurniture(furn, showCeladonVase, occluders, tabletopPreset = null, hideFrontChairBacks = false) {
  const g = new THREE.Group();
  const [sx, sy, sz] = furn.size_m;
  const [px, py, pz] = furn.pos_3d;
  const id = furn.id || "";

  if (id === "wooden_stool_42cm") {
    const woodMat = new THREE.MeshStandardMaterial({ color: 0xa67447, roughness: 0.72 });
    const topH = 0.045;
    const top = new THREE.Mesh(new THREE.CylinderGeometry(sx * 0.5, sx * 0.5, topH, 24), woodMat);
    top.position.set(0, sy - topH / 2, 0);
    g.add(top);
    const legH = sy - topH;
    for (let i = 0; i < 3; i++) {
      const ang = (i * Math.PI * 2) / 3;
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.016, legH, 10), woodMat);
      leg.position.set(Math.cos(ang) * sx * 0.28, legH / 2, Math.sin(ang) * sx * 0.28);
      g.add(leg);
    }
    occluders.push(top);
  } else if (id === "sheepskin_pet_cushion") {
    const rugMat = new THREE.MeshStandardMaterial({ color: 0xf4efe4, roughness: 0.96 });
    const rug = new THREE.Mesh(new THREE.CylinderGeometry(sx * 0.5, sx * 0.54, Math.min(sy, 0.045), 28), rugMat);
    rug.scale.set(1.1, 1.0, 0.86);
    rug.position.set(0, Math.min(sy, 0.045) / 2, 0);
    g.add(rug);
  } else if (id === "sofa_beige_plush") {
    const sofaMat = new THREE.MeshStandardMaterial({ color: 0xded3c1, roughness: 0.88 });
    const seatH = 0.44;
    const base = new THREE.Mesh(new THREE.BoxGeometry(sx, seatH, sz), sofaMat);
    base.position.set(0, seatH / 2, 0);
    g.add(base);
    const back = new THREE.Mesh(new THREE.BoxGeometry(sx, sy - seatH, sz * 0.24), sofaMat);
    back.position.set(0, seatH + (sy - seatH) / 2, -sz * 0.38);
    g.add(back);
    for (const side of [-1, 1]) {
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.60, sz), sofaMat);
      arm.position.set(side * (sx / 2 - 0.08), 0.30, 0);
      g.add(arm);
    }
    occluders.push(base, back);
  } else if (id === "tv_cabinet_oak") {
    const oakMat = new THREE.MeshStandardMaterial({ color: 0x9b6b3e, roughness: 0.72 });
    const legH = 0.12;
    const bodyH = sy - legH;
    const body = new THREE.Mesh(new THREE.BoxGeometry(sx, bodyH, sz), oakMat);
    body.position.set(0, legH + bodyH / 2, 0);
    g.add(body);
    for (const lx of [-sx * 0.44, sx * 0.44]) {
      for (const lz of [-sz * 0.38, sz * 0.38]) {
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.015, legH, 8), oakMat);
        leg.position.set(lx, legH / 2, lz);
        g.add(leg);
      }
    }
    if (showCeladonVase) {
      const pts = [
        new THREE.Vector2(0.0, 0.0),
        new THREE.Vector2(0.06, 0.0),
        new THREE.Vector2(0.09, 0.09),
        new THREE.Vector2(0.048, 0.17),
        new THREE.Vector2(0.06, 0.22),
        new THREE.Vector2(0.044, 0.22),
        new THREE.Vector2(0.036, 0.16),
      ];
      const vaseMat = new THREE.MeshStandardMaterial({ color: 0x9ac0a4, roughness: 0.42 });
      const vase = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), vaseMat);
      vase.position.set(0.0, sy, 0.04);
      g.add(vase);
    }
    occluders.push(body);
  } else if (id === "fridge_brushed_silver") {
    const frMat = new THREE.MeshStandardMaterial({ color: 0xbcc3ca, roughness: 0.38, metalness: 0.32 });
    const box = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), frMat);
    box.position.set(0, sy / 2, 0);
    g.add(box);
    const seam = new THREE.Mesh(
      new THREE.BoxGeometry(sx + 0.01, 0.012, sz + 0.01),
      new THREE.MeshStandardMaterial({ color: 0x626970 })
    );
    seam.position.set(0, sy * 0.62, 0);
    g.add(seam);
    occluders.push(box);
  } else if (id === "dining_table_oak_75cm") {
    const oakMat = new THREE.MeshStandardMaterial({ color: 0x9b6b3e, roughness: 0.72 });
    const top = new THREE.Mesh(new THREE.BoxGeometry(sx, 0.05, sz), oakMat);
    top.position.set(0, sy - 0.025, 0);
    g.add(top);
    for (const lx of [-sx * 0.44, sx * 0.44]) {
      for (const lz of [-sz * 0.40, sz * 0.40]) {
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.05, sy - 0.05, 0.05), oakMat);
        leg.position.set(lx, (sy - 0.05) / 2, lz);
        g.add(leg);
      }
    }
    const chMat = new THREE.MeshStandardMaterial({ color: 0xc2935b, roughness: 0.78 });
    for (const cx of [-0.36, 0.36]) {
      const cz = -sz * 0.48;
      const seat = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.04, 0.36), chMat);
      seat.position.set(cx, 0.44, cz);
      g.add(seat);
      const cback = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.30, 0.04), chMat);
      cback.position.set(cx, 0.60, cz - 0.17);
      g.add(cback);
    }
    for (const cx of [0.16, 0.56]) {
      const cz = sz * 0.44;
      const seat = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.04, 0.34), chMat);
      seat.position.set(cx, 0.44, cz);
      g.add(seat);
      if (!hideFrontChairBacks) {
        const cback = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.26, 0.04), chMat);
        cback.position.set(cx, 0.57, cz + 0.17);
        g.add(cback);
      }
    }
    if (tabletopPreset === "porridge_only") {
      // 1. White baby porridge bowl + spoon (left-front)
      const bowlGrp = new THREE.Group();
      const bowlMat = new THREE.MeshStandardMaterial({ color: 0xf7f5ef, roughness: 0.35 });
      const bowlBody = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.072, 0.075, 16), bowlMat);
      bowlBody.position.set(0, 0.0375, 0);
      bowlGrp.add(bowlBody);
      const porridgeMat = new THREE.MeshStandardMaterial({ color: 0xefe7d2, roughness: 0.55 });
      const porridgeDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.092, 0.092, 0.012, 16), porridgeMat);
      porridgeDisc.position.set(0, 0.072, 0);
      bowlGrp.add(porridgeDisc);
      const spoon = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.008, 0.11), bowlMat);
      spoon.position.set(0.055, 0.082, 0.025);
      spoon.rotation.z = -0.35;
      spoon.rotation.y = 0.4;
      bowlGrp.add(spoon);
      bowlGrp.position.set(-0.52, sy, 0.16);
      g.add(bowlGrp);

      // 2. Sleek white digital gram scale beside porridge bowl (no teapot / beef saucer yet)
      const scaleMat = new THREE.MeshStandardMaterial({ color: 0xf4f4f2, roughness: 0.38 });
      const scaleBase = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.024, 0.16), scaleMat);
      scaleBase.position.set(-0.12, sy + 0.012, 0.08);
      g.add(scaleBase);
      const scaleLcd = new THREE.Mesh(
        new THREE.BoxGeometry(0.07, 0.004, 0.032),
        new THREE.MeshStandardMaterial({ color: 0x263238, roughness: 0.3 })
      );
      scaleLcd.position.set(-0.12, sy + 0.025, 0.13);
      g.add(scaleLcd);
    } else if (tabletopPreset === "hidden_behind_teapot" || tabletopPreset === "slid_out_center") {
      // 1. White baby porridge bowl + spoon (left-front)
      const bowlGrp = new THREE.Group();
      const bowlMat = new THREE.MeshStandardMaterial({ color: 0xf7f5ef, roughness: 0.35 });
      const bowlBody = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.072, 0.075, 16), bowlMat);
      bowlBody.position.set(0, 0.0375, 0);
      bowlGrp.add(bowlBody);
      const porridgeMat = new THREE.MeshStandardMaterial({ color: 0xefe7d2, roughness: 0.55 });
      const porridgeDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.092, 0.092, 0.012, 16), porridgeMat);
      porridgeDisc.position.set(0, 0.072, 0);
      bowlGrp.add(porridgeDisc);
      const spoon = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.008, 0.11), bowlMat);
      spoon.position.set(0.055, 0.082, 0.025);
      spoon.rotation.z = -0.35;
      spoon.rotation.y = 0.4;
      bowlGrp.add(spoon);
      bowlGrp.position.set(-0.52, sy, 0.16);
      g.add(bowlGrp);

      // 2. Cream ceramic teapot (right-center)
      const potGrp = new THREE.Group();
      const potMat = new THREE.MeshStandardMaterial({ color: 0xdfd6c5, roughness: 0.45 });
      const potBody = new THREE.Mesh(new THREE.SphereGeometry(0.095, 16, 12), potMat);
      potBody.scale.set(1.0, 0.82, 1.0);
      potBody.position.set(0, 0.078, 0);
      potGrp.add(potBody);
      const potKnob = new THREE.Mesh(new THREE.SphereGeometry(0.022, 10, 8), potMat);
      potKnob.position.set(0, 0.158, 0);
      potGrp.add(potKnob);
      const potSpout = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.025, 0.09, 8), potMat);
      potSpout.position.set(-0.095, 0.095, 0.01);
      potSpout.rotation.z = 0.72;
      potGrp.add(potSpout);
      const potHandle = new THREE.Mesh(new THREE.TorusGeometry(0.042, 0.012, 8, 12), potMat);
      potHandle.position.set(0.092, 0.088, 0);
      potGrp.add(potHandle);
      potGrp.position.set(0.02, sy, -0.04);
      g.add(potGrp);

      // 3. Small dark ceramic saucer of braised beef chunks & dark gravy
      const beefGrp = new THREE.Group();
      const saucerMat = new THREE.MeshStandardMaterial({ color: 0x381d10, roughness: 0.4 });
      const saucer = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.085, 0.026, 16), saucerMat);
      saucer.position.set(0, 0.013, 0);
      beefGrp.add(saucer);
      const beefMat = new THREE.MeshStandardMaterial({ color: 0x5c2a14, roughness: 0.35 });
      for (const [bx, by, bz] of [[-0.028, 0.038, -0.018], [0.025, 0.040, -0.015], [-0.012, 0.042, 0.024], [0.028, 0.036, 0.020]]) {
        const chunk = new THREE.Mesh(new THREE.BoxGeometry(0.038, 0.026, 0.034), beefMat);
        chunk.position.set(bx, by, bz);
        chunk.rotation.set(0.2, bx * 8, 0.15);
        beefGrp.add(chunk);
      }
      if (tabletopPreset === "hidden_behind_teapot") {
        beefGrp.position.set(0.20, sy, -0.16);
      } else {
        beefGrp.position.set(-0.22, sy, 0.16);
      }
      g.add(beefGrp);
    }
    occluders.push(top);
  } else if (id === "baby_highchair_yellow") {
    const hcMat = new THREE.MeshStandardMaterial({ color: 0xf6df7f, roughness: 0.72 });
    const legGeo = new THREE.CylinderGeometry(0.016, 0.012, 0.50, 8);
    for (const [sxSign, szSign] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      const leg = new THREE.Mesh(legGeo, hcMat);
      leg.position.set(sxSign * 0.15, 0.24, szSign * 0.15);
      leg.rotation.z = sxSign * 0.14;
      leg.rotation.x = -szSign * 0.14;
      g.add(leg);
    }
    const footrest = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.024, 0.045), hcMat);
    footrest.position.set(0, 0.20, 0.14);
    g.add(footrest);
    const seat = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.04, 0.28), hcMat);
    seat.position.set(0, 0.48, 0);
    g.add(seat);
    const backrest = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.24, 0.036), hcMat);
    backrest.position.set(0, 0.61, -0.12);
    g.add(backrest);
    for (const ax of [-0.14, 0.14]) {
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.12, 0.26), hcMat);
      arm.position.set(ax, 0.55, 0);
      g.add(arm);
    }
    const tray = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.028, 0.15), hcMat);
    tray.position.set(0, 0.60, 0.12);
    g.add(tray);
    occluders.push(seat);
  } else {
    const mat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(furn.color_hex || "#8d7662"),
      roughness: 0.85,
    });
    const box = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), mat);
    box.position.set(0, sy / 2, 0);
    g.add(box);
    occluders.push(box);
  }

  g.position.set(px, py, pz);
  if (furn.rotation_deg_y) {
    g.rotation.y = (furn.rotation_deg_y * Math.PI) / 180;
  }
  return g;
}

window.renderShotScene = async function(payload) {
  const {
    width,
    height,
    roomSpec,
    characters,
    rosterMap,
    standeeManifest,
    propsDelta,
    cameraSpec,
    renderMode,
    isNight,
    showCeladonVase,
    setId,
    shotType,
    autoFramePortrait,
    camOverride,
    tabletopProps,
    floorPropPreset,
    mediumTableCloseup,
    mediumConsoleCloseup,
    macroPawVaseEdge,
    cushionUnderConsole,
    doorCrackLight,
    subgroupCamMode = "",
    rawAction = "",
  } = payload;

  if (!window._renderer) {
    window._renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    document.body.appendChild(window._renderer.domElement);
  }
  const renderer = window._renderer;
  renderer.setSize(width, height, false);
  renderer.setClearColor(isNight ? 0x101726 : 0x20242c, 1.0);

  const scene = new THREE.Scene();
  const useStandee = renderMode === "standee" && Boolean(standeeManifest?.characters);

  if (isNight) {
    scene.add(new THREE.AmbientLight(0x6c87b5, 0.72));
    const doorWedge = new THREE.SpotLight(0xffbe6b, 4.2, 12, Math.PI / 4, 0.55);
    doorWedge.position.set(2.4, 2.0, -0.2);
    doorWedge.target.position.set(-0.6, 0.0, -1.0);
    scene.add(doorWedge);
    scene.add(doorWedge.target);
    const moonRim = new THREE.DirectionalLight(0x88b4ff, 0.85);
    moonRim.position.set(-1.5, 2.2, -3.0);
    scene.add(moonRim);
  } else {
    scene.add(new THREE.AmbientLight(0xfff5e4, 0.82));
    const warmKey = new THREE.PointLight(0xffc982, 2.2, 16);
    warmKey.position.set(-1.4, 2.4, 0.4);
    scene.add(warmKey);
    const coolFill = new THREE.DirectionalLight(0xd9ecff, 0.75);
    coolFill.position.set(2.5, 2.4, 2.5);
    scene.add(coolFill);
  }

  const rw = roomSpec.dimensions_m.width || 7.2;
  const rd = roomSpec.dimensions_m.depth || 5.8;
  const rh = roomSpec.dimensions_m.height || 2.85;

  const setIdUp = String(setId || "SET_LIVING").toUpperCase();
  const isFoyerOnly = setIdUp.includes("FOYER");
  const isHallwaySet = setIdUp.includes("HALLWAY");
  const isFoyerSet = isFoyerOnly || isHallwaySet;
  const isKitchenSet = setIdUp.includes("KITCHEN");
  const isBalconySet = setIdUp.includes("BALCONY");
  const isBathroomSet = setIdUp.includes("BATHROOM");
  const isSpaSet = setIdUp.includes("SPA");
  const isNeighborSet = setIdUp.includes("NEIGHBOR");
  const isLivingSet = !isFoyerSet && !isKitchenSet && !isBalconySet && !isBathroomSet && !isSpaSet && !isNeighborSet;

  // Floor: Warm Honey-Oak Planks in living/kitchen/foyer/neighbor, matte ceramic square tiles in Spa/Bathroom/Hallway/Balcony
  if (useStandee) {
    const isTiledRoom = isSpaSet || isBathroomSet || isHallwaySet || isBalconySet;
    const floorHex = isHallwaySet ? "#dfd5c5" : isSpaSet ? "#ece7dc" : isBathroomSet ? "#e8e6df" : isBalconySet ? "#b7b2a8" : "#bd8349";
    const floorTex = isTiledRoom ? makeCeramicTileTexture(floorHex) : makeWoodPlankTexture(floorHex, true);
    const floorMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(rw, rd),
      new THREE.MeshStandardMaterial({ map: floorTex, roughness: isTiledRoom ? 0.86 : 0.78 })
    );
    floorMesh.rotation.x = -Math.PI / 2;
    scene.add(floorMesh);
  } else {
    const tileSize = roomSpec.floor_tile_size_m || 0.6;
    const cols = Math.ceil(rw / tileSize);
    const rows = Math.ceil(rd / tileSize);
    const cCanvas = document.createElement("canvas");
    cCanvas.width = 512;
    cCanvas.height = 512;
    const ctx = cCanvas.getContext("2d");
    const stepX = 512 / cols;
    const stepY = 512 / rows;
    for (let ix = 0; ix < cols; ix++) {
      for (let iy = 0; iy < rows; iy++) {
        ctx.fillStyle = (ix + iy) % 2 === 0 ? "#d9d4c7" : "#c2bcb0";
        ctx.fillRect(ix * stepX, iy * stepY, stepX, stepY);
        ctx.strokeStyle = "#8d877c";
        ctx.lineWidth = 2;
        ctx.strokeRect(ix * stepX, iy * stepY, stepX, stepY);
      }
    }
    const floorTex = new THREE.CanvasTexture(cCanvas);
    const floorMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(rw, rd),
      new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.88 })
    );
    floorMesh.rotation.x = -Math.PI / 2;
    scene.add(floorMesh);
  }

  const occluders = [];

  // Cream apartment walls + ceiling (narrower corridor in Hallway, pastel in Spa/Bathroom)
  const wallColorHex = isNight ? 0x9aa4b4 : isSpaSet ? 0xf6ebe4 : isBathroomSet ? 0xebe8e0 : isNeighborSet ? 0xdad5cc : 0xefe6d8;
  const wallMat = new THREE.MeshStandardMaterial({ color: wallColorHex, roughness: 0.92 });
  const effHalfW = useStandee && isHallwaySet ? 1.22 : rw / 2;
  const leftWall = new THREE.Mesh(new THREE.BoxGeometry(0.12, rh, rd), wallMat);
  leftWall.position.set(-effHalfW, rh / 2, 0);
  scene.add(leftWall);

  const rightWall = new THREE.Mesh(new THREE.BoxGeometry(0.12, rh, rd), wallMat);
  rightWall.position.set(effHalfW, rh / 2, 0);
  scene.add(rightWall);

  const backWall = new THREE.Mesh(new THREE.BoxGeometry(rw, rh, 0.12), wallMat);
  backWall.position.set(0, rh / 2, -rd / 2);
  scene.add(backWall);

  // Strict Per-Room 3D Architectural Isolation (dccc-8th-floor-spatial-lore: zero balcony/sofa/TV leakage into Foyer/Hallway/Kitchen/Spa/Bath/Neighbor!)
  const breezeTex = makeBreezeBlockTexture();
  if (!useStandee || isLivingSet) {
    // North Balcony Window & Sky Panel (Living Room only)
    const skyPanel = new THREE.Mesh(
      new THREE.PlaneGeometry(2.1, 2.2),
      new THREE.MeshBasicMaterial({ map: makeSkyTexture(isNight) })
    );
    skyPanel.position.set(-0.65, 1.18, -rd / 2 + 0.08);
    scene.add(skyPanel);
    const frameMat = new THREE.MeshStandardMaterial({ color: 0x2f2925, roughness: 0.55 });
    for (const fx of [-1.70, -0.65, 0.40]) {
      const mullion = new THREE.Mesh(new THREE.BoxGeometry(0.06, 2.2, 0.06), frameMat);
      mullion.position.set(fx, 1.18, -rd / 2 + 0.10);
      scene.add(mullion);
    }
    const railBar = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.05, 0.05), frameMat);
    railBar.position.set(-0.65, 0.95, -rd / 2 + 0.10);
    scene.add(railBar);

    // Canonical Terracotta Breeze-Block Lattice Divider (perpendicular partition on RIGHT in Living IN FRONT OF TV Console & BEHIND Silver Fridge, matching REF_SET_LIVING_V2)
    const breezeWall = new THREE.Mesh(
      new THREE.BoxGeometry(0.66, rh, 0.16),
      new THREE.MeshStandardMaterial({ map: breezeTex, transparent: true, alphaTest: 0.2, roughness: 0.82 })
    );
    breezeWall.position.set(1.06, rh / 2, -1.24);
    scene.add(breezeWall);
  } else if (isKitchenSet) {
    // Match REF_SET_KITCHEN.png: warm cream tile backsplash, upper/lower cream cabinets & ceiling pendant lamp
    const cabMat = new THREE.MeshStandardMaterial({ color: 0xe6dccb, roughness: 0.72 });
    const upperCab = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.72, 0.42), cabMat);
    upperCab.position.set(0.35, 2.22, -2.52);
    scene.add(upperCab);
    const lowerCounter = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.85, 0.58), cabMat);
    lowerCounter.position.set(0.35, 0.425, -2.44);
    scene.add(lowerCounter);
    const lampMat = new THREE.MeshStandardMaterial({ color: 0xfff3d4, emissive: new THREE.Color(0xffe09c), emissiveIntensity: 0.75 });
    const lampShade = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.16, 20, 1, true), lampMat);
    lampShade.position.set(0.32, 2.15, -1.45);
    scene.add(lampShade);
    // Terracotta Breeze-Block Lattice Divider on LEFT in Kitchen
    const breezeWall = new THREE.Mesh(
      new THREE.BoxGeometry(0.12, rh, 1.15),
      new THREE.MeshStandardMaterial({ map: breezeTex, transparent: true, alphaTest: 0.2, roughness: 0.82 })
    );
    breezeWall.position.set(-1.32, rh / 2, -1.15);
    scene.add(breezeWall);
  } else if (isFoyerOnly) {
    // Dedicated Entrance Foyer: oak front door 802 at center-back, cream louvered shoe rack left, low shoe stool right (ZERO sofa/TV/balcony!)
    const doorMat = new THREE.MeshStandardMaterial({ color: 0x9b6b3e, roughness: 0.72 });
    const fDoor = new THREE.Mesh(new THREE.BoxGeometry(0.96, 2.15, 0.08), doorMat);
    fDoor.position.set(0.0, 1.075, -2.42);
    scene.add(fDoor);
    const rackMat = new THREE.MeshStandardMaterial({ color: 0xe8dfd0, roughness: 0.82 });
    const rack = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.85, 0.36), rackMat);
    rack.position.set(-0.98, 0.425, -1.88);
    scene.add(rack);
    occluders.push(rack);
  } else if (isHallwaySet) {
    // Deep 8th-floor Apartment Corridor: Door 802 flush on left wall, brushed-steel elevator alcove far down the back
    const doorMat = new THREE.MeshStandardMaterial({ color: 0x9b6b3e, roughness: 0.72 });
    const hDoor = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.15, 0.94), doorMat);
    hDoor.position.set(-1.14, 1.075, -1.35);
    scene.add(hDoor);
    const elevMat = new THREE.MeshStandardMaterial({ color: 0xb7c0c8, roughness: 0.42, metalness: 0.35 });
    const elev = new THREE.Mesh(new THREE.BoxGeometry(1.15, 2.12, 0.08), elevMat);
    elev.position.set(0.15, 1.06, -2.82);
    scene.add(elev);
  } else if (isBalconySet) {
    // Open 8th-floor Balcony: full sky backdrop, steel vertical railing, potted plants, terracotta divider
    const skyPanel = new THREE.Mesh(
      new THREE.PlaneGeometry(4.2, 2.6),
      new THREE.MeshBasicMaterial({ map: makeSkyTexture(isNight) })
    );
    skyPanel.position.set(0.0, 1.35, -rd / 2 + 0.08);
    scene.add(skyPanel);
    const railMat = new THREE.MeshStandardMaterial({ color: 0x30343a, roughness: 0.55 });
    const topBar = new THREE.Mesh(new THREE.BoxGeometry(4.0, 0.06, 0.06), railMat);
    topBar.position.set(0.0, 1.02, -2.32);
    scene.add(topBar);
    for (let rx = -1.6; rx <= 1.61; rx += 0.32) {
      const post = new THREE.Mesh(new THREE.BoxGeometry(0.035, 1.02, 0.035), railMat);
      post.position.set(rx, 0.51, -2.32);
      scene.add(post);
    }
    const breezeWall = new THREE.Mesh(
      new THREE.BoxGeometry(0.12, rh, 1.0),
      new THREE.MeshStandardMaterial({ map: breezeTex, transparent: true, alphaTest: 0.2, roughness: 0.82 })
    );
    breezeWall.position.set(1.25, rh / 2, -1.65);
    scene.add(breezeWall);
  } else if (isBathroomSet) {
    const ceramicMat = new THREE.MeshStandardMaterial({ color: 0xf4f4f2, roughness: 0.38 });
    const sinkVanity = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.78, 0.48), ceramicMat);
    sinkVanity.position.set(-0.62, 0.39, -2.18);
    scene.add(sinkVanity);
    const mirror = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.82, 0.04), new THREE.MeshStandardMaterial({ color: 0xcfdbe6, roughness: 0.25 }));
    mirror.position.set(-0.62, 1.38, -2.38);
    scene.add(mirror);
    const toilet = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.48, 0.58), ceramicMat);
    toilet.position.set(0.68, 0.24, -2.05);
    scene.add(toilet);
  } else if (isSpaSet) {
    // Canonical SET_SPA matching flow_upload_refs/REF_SET_SPA.png (Skill 02c + 02d + 03j)
    const shelfMat = new THREE.MeshStandardMaterial({ color: 0xf0e7d8, roughness: 0.78 });
    const shelf = new THREE.Mesh(new THREE.BoxGeometry(0.76, 1.48, 0.34), shelfMat);
    shelf.position.set(-1.08, 0.74, -2.26);
    scene.add(shelf);
    const curtainMat = new THREE.MeshStandardMaterial({ color: 0x8b1e2d, roughness: 0.88 });
    const curtain = new THREE.Mesh(new THREE.BoxGeometry(0.56, 2.28, 0.14), curtainMat);
    curtain.position.set(-0.44, 1.14, -2.28);
    scene.add(curtain);
    const doorFrameMat = new THREE.MeshStandardMaterial({ color: 0x7a5130, roughness: 0.74 });
    const backDoor = new THREE.Mesh(new THREE.BoxGeometry(0.82, 2.08, 0.08), doorFrameMat);
    backDoor.position.set(1.16, 1.04, -2.42);
    scene.add(backDoor);
    const tubMat = new THREE.MeshStandardMaterial({ color: 0xc2ccd4, roughness: 0.42, metalness: 0.35 });
    const tub = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.64, 0.52), tubMat);
    tub.position.set(0.86, 0.32, -1.78);
    scene.add(tub);
    const foamTop = new THREE.Mesh(
      new THREE.BoxGeometry(0.78, 0.08, 0.46),
      new THREE.MeshStandardMaterial({ color: 0xf7f9fb, roughness: 0.92 })
    );
    foamTop.position.set(0.86, 0.66, -1.78);
    scene.add(foamTop);
    const rawSgPre = String(subgroupCamMode || "").toUpperCase();
    if (rawSgPre !== "HUMAN_WAIST_UP" && rawSgPre !== "PET_FLOOR_CLOSEUP") {
      const topMat = new THREE.MeshStandardMaterial({ color: 0xf2bec8, roughness: 0.72 });
      const tableTop = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.08, 0.56), topMat);
      tableTop.position.set(0.04, 0.70, -1.48);
      scene.add(tableTop);
      const legMat = new THREE.MeshStandardMaterial({ color: 0xb08253, roughness: 0.82 });
      for (const [lx, lz] of [[-0.40, -1.24], [0.48, -1.24], [-0.40, -1.72], [0.48, -1.72]]) {
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.68, 0.06), legMat);
        leg.position.set(lx, 0.34, lz);
        scene.add(leg);
      }
    }
  } else if (isNeighborSet) {
    // Unit 804: narrow 2m faux-gold livestream backdrop hiding cardboard noodle boxes
    const goldMat = new THREE.MeshStandardMaterial({ color: 0xd4af37, roughness: 0.52, metalness: 0.22 });
    const goldPanel = new THREE.Mesh(new THREE.BoxGeometry(2.05, 2.25, 0.08), goldMat);
    goldPanel.position.set(0.0, 1.125, -2.28);
    scene.add(goldPanel);
    const boxMat = new THREE.MeshStandardMaterial({ color: 0xb88c58, roughness: 0.9 });
    const noodleBox = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.34, 0.36), boxMat);
    noodleBox.position.set(1.22, 0.17, -1.92);
    scene.add(noodleBox);
  }

  const hasXamInKitchen = useStandee && isKitchenSet && characters.some((c) => c.id === "char_xam_dai_ca");
  const rawSubgroupCamMode = String(subgroupCamMode || "").toUpperCase();
  const hasHumanInPayload = characters.some((c) =>
    ["char_ba_tron", "char_me_vuong", "char_bo_coi", "char_cuc_bot", "char_ga_nhon"].includes(c.id)
  );
  const hasFloorPetInPayload = characters.some(
    (c) => ["char_cau_vang", "char_muop_cam", "char_xam_dai_ca"].includes(c.id) && Number(c.active_pos_3d?.[1] || 0) < 0.25
  );
  const effectiveSubgroupCamMode =
    rawSubgroupCamMode === "AUTO"
      ? characters.length === 0 && floorPropPreset === "broken_vase_shards"
        ? "MACRO_FLOOR_SHARDS"
        : !hasHumanInPayload && characters.length >= 1
        ? "PET_FLOOR_CLOSEUP"
        : isKitchenSet && hasHumanInPayload && !hasFloorPetInPayload
        ? "TABLETOP_WAIST_UP"
        : hasHumanInPayload && !hasFloorPetInPayload
        ? "HUMAN_WAIST_UP"
        : ""
      : rawSubgroupCamMode === "HUMAN_WAIST_UP" && hasFloorPetInPayload
      ? ""
      : rawSubgroupCamMode;

  // Room Furniture from apartment_unit_spec.json
  // Only add furniture belonging to the active room set so Foyer/Hallway/Balcony/Bath/Spa/Neighbor never leak living-room props!
  for (const furn of roomSpec.furniture || []) {
    if (useStandee && !isLivingSet && !isKitchenSet && !isFoyerOnly) {
      continue;
    }
    if (useStandee && isFoyerOnly) {
      if (furn.id !== "wooden_stool_42cm") continue;
      const foyerStool = { ...furn, pos_3d: [0.85, 0.0, -1.75] };
      scene.add(buildRecognizableFurniture(foyerStool, false, occluders, null));
      continue;
    }
    if (!isFoyerSet && (furn.id === "front_entrance_door_802" || furn.id === "foyer_louvered_shoe_rack_85cm")) {
      continue;
    }
    if (useStandee && furn.id === "sheepskin_pet_cushion") {
      // Permanently removed white sheepskin rug from Unit 802 living room per user canon (bare front-to-back honey-oak planks!)
      continue;
    }
    if (useStandee && !isFoyerSet && furn.id === "wooden_stool_42cm") {
      // Permanently removed round wooden/bamboo stool from living room & kitchen per series spatial canon
      continue;
    }
    if (useStandee && isKitchenSet && (furn.id === "sheepskin_pet_cushion" || furn.id === "sofa_beige_plush" || (furn.id === "tv_cabinet_oak" && !hasXamInKitchen))) {
      continue;
    }
    if (useStandee && isKitchenSet && (effectiveSubgroupCamMode === "PET_FLOOR_CLOSEUP" || effectiveSubgroupCamMode === "PET_TABLE_EDGE_PUSH" || effectiveSubgroupCamMode === "MACRO_TABLETOP_SCREW" || effectiveSubgroupCamMode === "HUMAN_WAIST_UP") && furn.id === "baby_highchair_yellow") {
      continue;
    }
    if (useStandee && isKitchenSet && effectiveSubgroupCamMode === "HUMAN_WAIST_UP" && furn.id === "dining_table_oak_75cm") {
      continue;
    }
    if (useStandee && !isKitchenSet && (furn.id === "dining_table_oak_75cm" || furn.id === "baby_highchair_yellow")) {
      continue;
    }
    let useFurn = furn;
    if (useStandee && isKitchenSet) {
      if (furn.id === "fridge_brushed_silver") useFurn = { ...furn, pos_3d: [-0.90, 0.0, -1.95] };
      else if (furn.id === "dining_table_oak_75cm") useFurn = { ...furn, pos_3d: [0.68, 0.0, -1.62] };
      else if (furn.id === "tv_cabinet_oak" && hasXamInKitchen) {
        useFurn = { ...furn, size_m: [0.82, 0.54, 0.40], pos_3d: [-1.04, 0.0, -0.88], rotation_deg_y: 90 };
      } else if (furn.id === "baby_highchair_yellow") {
        if (effectiveSubgroupCamMode === "TABLETOP_WAIST_UP") {
          const hasBa = characters.some((c) => c.id === "char_ba_tron");
          const hasMe = characters.some((c) => c.id === "char_me_vuong");
          const hcPos = hasBa && hasMe ? [0.0, 0.0, -1.24] : hasMe ? [0.06, 0.0, -1.24] : [0.04, 0.0, -1.22];
          useFurn = { ...furn, pos_3d: hcPos, rotation_deg_y: 32 };
        } else {
          useFurn = { ...furn, pos_3d: [0.04, 0.0, -0.96], rotation_deg_y: 32 };
        }
      }
    } else if (useStandee && isLivingSet) {
      if (furn.id === "sofa_beige_plush") {
        // Canonical REF_SET_LIVING_V2: beige sofa strictly parallel to LEFT wall facing RIGHT
        useFurn = { ...furn, size_m: [1.95, 0.80, 0.82], pos_3d: [-1.18, 0.0, -1.68], rotation_deg_y: 90 };
      } else if (furn.id === "tv_cabinet_oak") {
        // Skill 02d: Deep back-right corner strictly BETWEEN balcony glass (-2.85m) and perpendicular terracotta partition (-1.24m), matching REF_SET_LIVING_V2
        useFurn = { ...furn, size_m: [1.18, 0.50, 0.40], pos_3d: [0.74, 0.0, -2.08], rotation_deg_y: 90 };
      } else if (furn.id === "fridge_brushed_silver") {
        useFurn = { ...furn, pos_3d: [1.34, 0.0, -0.78] };
      } else if (furn.id === "sheepskin_pet_cushion" && cushionUnderConsole) {
        useFurn = { ...furn, pos_3d: [0.16, 0.0, -1.18] };
      } else if (furn.id === "sheepskin_pet_cushion" && effectiveSubgroupCamMode === "MACRO_FLOOR_SHARDS") {
        useFurn = { ...furn, pos_3d: [-0.22, 0.0, -0.78] };
      } else if (furn.id === "sheepskin_pet_cushion" && floorPropPreset === "broken_vase_shards" && effectiveSubgroupCamMode !== "PET_FLOOR_CLOSEUP") {
        continue;
      }
    }
    if (useStandee) {
      scene.add(
        buildRecognizableFurniture(
          useFurn,
          showCeladonVase,
          occluders,
          useFurn.id === "dining_table_oak_75cm" ? tabletopProps : null,
          effectiveSubgroupCamMode === "PET_TABLE_EDGE_PUSH"
        )
      );
    } else {
      const [sx, sy, sz] = useFurn.size_m;
      const [px, py, pz] = useFurn.pos_3d;
      const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(useFurn.color_hex || "#7d6b5d"), roughness: 0.85 });
      const box = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), mat);
      box.position.set(px, py + sy / 2, pz);
      if (useFurn.rotation_deg_y) box.rotation.y = (useFurn.rotation_deg_y * Math.PI) / 180;
      scene.add(box);
      occluders.push(box);
    }
  }

  // Off-camera foreground-right bedroom hallway warm golden light wedge on honey-oak floor (NEVER draws a door over the silver kitchen fridge!)
  if (useStandee && isNight && doorCrackLight && isLivingSet) {
    const wedgeGeo = new THREE.PlaneGeometry(1.15, 2.15);
    const wedgeMat = new THREE.MeshBasicMaterial({
      color: 0xffc46b,
      transparent: true,
      opacity: 0.38,
      depthWrite: false,
    });
    const wedge = new THREE.Mesh(wedgeGeo, wedgeMat);
    wedge.rotation.x = -Math.PI / 2;
    wedge.rotation.z = 0.52;
    wedge.position.set(0.65, 0.008, -0.25);
    scene.add(wedge);
  }

  // Persistent Hero Props (#00FF66) - shown only in raw dummy mode so standee pre-comps stay clean for Nano Banana 3
  if (useStandee && floorPropPreset === "broken_vase_shards") {
    const shardCluster = new THREE.Group();
    const shardMat = new THREE.MeshStandardMaterial({ color: 0x9ac0a4, roughness: 0.42 });
    const noteMat = new THREE.MeshStandardMaterial({ color: 0x87ceeb, roughness: 0.65 });
    for (const [sx, sz, rotY, sc] of [
      [-0.08, 0.04, 0.4, 1.0],
      [0.06, -0.04, -0.7, 0.85],
      [-0.02, -0.07, 1.1, 0.78],
      [0.10, 0.06, -0.2, 0.92],
    ]) {
      const shard = new THREE.Mesh(new THREE.CylinderGeometry(0.045 * sc, 0.032 * sc, 0.018, 6, 1, false, 0, Math.PI * 0.9), shardMat);
      shard.position.set(sx, 0.01, sz);
      shard.rotation.set(0.25, rotY, 0.15);
      shardCluster.add(shard);
    }
    for (const [nx, nz, ry] of [
      [0.14, 0.02, 0.2],
      [0.18, -0.03, -0.4],
      [0.12, -0.05, 0.65],
    ]) {
      const note = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.004, 0.055), noteMat);
      note.position.set(nx, 0.004, nz);
      note.rotation.y = ry;
      shardCluster.add(note);
    }
    shardCluster.position.set(0.02, 0.0, -0.78);
    scene.add(shardCluster);
  }
  if (!useStandee) {
    for (const prop of propsDelta || []) {
      const [sx, sy, sz] = prop.size_m;
      const [px, py, pz] = prop.pos_3d;
      const pMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(prop.dummy_hex || "#00FF66"),
        roughness: 0.45,
        emissive: new THREE.Color(prop.dummy_hex || "#00FF66"),
        emissiveIntensity: 0.18,
      });
      const pBox = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), pMat);
      pBox.position.set(px, py + sy / 2, pz);
      scene.add(pBox);
    }
  }

  // Camera initialization + 9:16 Portrait Smart-Framing Guard
  const initCam = camOverride || cameraSpec;
  let camPos = new THREE.Vector3(...initCam.pos);
  let camLook = new THREE.Vector3(...initCam.lookAt);
  let fov = initCam.fov || 38;
  if (width < height && !effectiveSubgroupCamMode) {
    const lensMm = initCam.lens_mm || 35;
    let minPortraitFov = lensMm <= 28 ? 64 : lensMm <= 35 ? 54 : 46;
    if (useStandee && isKitchenSet) minPortraitFov = Math.max(minPortraitFov, 54);
    fov = Math.max(fov, minPortraitFov);
  }
  const charEntries = [];
  // Skill 03h: Auto-infer conversational 3/4 / side facing when facing_view is not explicitly overridden
  const speakerIdx = characters.findIndex((c) => c.mouth_state === "speaking");
  const findConversationalTargetIdx = (idx) => {
    if (characters.length < 2) return -1;
    const self = characters[idx];
    const [selfX] = self.active_pos_3d;
    if (idx === speakerIdx) {
      const dlg = String(self.dialogue_vi || "").toLowerCase();
      const cueMap = [
        ["anh xám", "char_xam_dai_ca"],
        ["đại ca", "char_xam_dai_ca"],
        ["cục bột", "char_cuc_bot"],
        ["chó quê", "char_cau_vang"],
        ["cậu vàng", "char_cau_vang"],
        ["bác mướp", "char_muop_cam"],
        ["mướp", "char_muop_cam"],
        ["em vào", "char_me_vuong"],
        ["vợ ơi", "char_me_vuong"],
        ["hả con", "char_me_vuong"],
        ["mẹ nhớ", "char_ba_tron"],
        ["mẹ ơi", "char_ba_tron"],
      ];
      for (const [kw, targetId] of cueMap) {
        if (dlg.includes(kw)) {
          const found = characters.findIndex((c, j) => j !== idx && c.id === targetId);
          if (found >= 0) return found;
        }
      }
      // Otherwise face nearest active conversational co-star (prefer non-Tier-3 first)
      let bestJ = -1;
      let bestScore = Infinity;
      for (let j = 0; j < characters.length; j++) {
        if (j === idx) continue;
        const tierPenalty = Number(characters[j].ensemble_tier || 1) === 3 ? 2.5 : 0.0;
        const dist = Math.abs(characters[j].active_pos_3d[0] - selfX) + tierPenalty;
        if (dist < bestScore) {
          bestScore = dist;
          bestJ = j;
        }
      }
      return bestJ;
    }
    if (speakerIdx >= 0) return speakerIdx;
    // Silent multi-character beat: face toward group horizontal centroid
    let bestJ = -1;
    let bestDist = -1;
    for (let j = 0; j < characters.length; j++) {
      if (j === idx) continue;
      const d = Math.abs(characters[j].active_pos_3d[0] - selfX);
      if (d > bestDist) {
        bestDist = d;
        bestJ = j;
      }
    }
    return bestJ;
  };

  const sanityStats = { grounded: 0, boosted: 0, antiOccluded: 0 };
  const healedPositions = {};
  const rawActionStr = String(rawAction || "");
  const hasAdultsInFrame = characters.some((c) =>
    ["char_ba_tron", "char_me_vuong", "char_bo_coi", "char_ga_nhon"].includes(c.id)
  );
  const shotTypePre = String(shotType || "").toUpperCase();
  const isWide4Plus =
    characters.length >= 4 &&
    !shotTypePre.includes("OTS") &&
    !shotTypePre.includes("WORM") &&
    !shotTypePre.includes("REACTION");

  for (let idx = 0; idx < characters.length; idx++) {
    const ch = characters[idx];
    const sMeta = standeeManifest?.characters?.[ch.id];
    const rMeta = rosterMap[ch.id] || {};
    let totalH = sMeta?.visual_height_m || (rMeta.height_cm || 75) / 100.0;
    let [cx, cy, cz] = ch.active_pos_3d;
    const isPetChar =
      ch.id === "char_cau_vang" || ch.id === "char_muop_cam" || ch.id === "char_xam_dai_ca";
    const isAdultHumanChar =
      ch.id === "char_bo_coi" ||
      ch.id === "char_ga_nhon" ||
      ch.id === "char_me_vuong" ||
      ch.id === "char_ba_tron";

    // 3A. Automated 3D Physics Anti-Floating Grounding Guard (validates y > 0 against actual room surfaces)
    const isIntentionalRailingHang =
      ch.id === "char_cau_vang" &&
      /dangling|hanging|railing|lơ lửng|móc vào lan can/i.test(rawActionStr);
    if (useStandee && !isIntentionalRailingHang) {
      // Deleted 9cm sheepskin pet cushion offset -> always ground cleanly to floor y = 0.0
      if (cy > 0.02 && cy <= 0.14) {
        cy = 0.0;
        sanityStats.grounded += 1;
      }
      // Legacy @XamDaiCa TV-console coordinates [1.45, 0.54, -1.05]
      if (ch.id === "char_xam_dai_ca") {
        if (isLivingSet && (cy >= 0.30 || cx > 0.90)) {
          cx = 0.68;
          cy = 0.50;
          cz = -2.04;
        } else if (isKitchenSet && (cx < -0.75 || cy >= 0.30)) {
          cx = -0.90;
          cy = 0.54;
          cz = -0.86;
        } else if (isKitchenSet && cx > 1.10) {
          cx = 0.86;
          cy = cy >= 0.30 ? 0.75 : 0.0;
          cz = -1.32;
        } else if (!isLivingSet && !isKitchenSet && !isSpaSet) {
          // SET_NEIGHBOR / SET_BALCONY / SET_HALLWAY / SET_BATHROOM have NO oak TV console mesh at [1.45, 0.54, -1.05]:
          // snap floating y >= 0.30 solidly onto floor y = 0.0 and pull cleanly inside visible frame!
          if (cy >= 0.25) {
            cy = 0.0;
            sanityStats.grounded += 1;
          }
          if (cx > 1.0) {
            cx = 0.46;
          } else {
            cx = Math.max(-0.55, Math.min(0.58, cx));
          }
          if (cz < -0.62) {
            cz = Math.max(cz, -0.58);
          }
        }
      }
      // Legacy @CucBot 45cm kitchen highchair offset outside SET_KITCHEN
      if (ch.id === "char_cuc_bot" && !isKitchenSet && Math.abs(cy - 0.45) < 0.09) {
        if (isBathroomSet && /step-stool|stool/i.test(rawActionStr)) {
          cy = 0.22;
          const stoolMesh = new THREE.Mesh(
            new THREE.BoxGeometry(0.32, 0.22, 0.26),
            new THREE.MeshStandardMaterial({ color: 0xf6d860, roughness: 0.72 })
          );
          stoolMesh.position.set(cx, 0.11, cz);
          scene.add(stoolMesh);
          sanityStats.grounded += 1;
        } else if (!/highchair|sofa|couch/i.test(rawActionStr)) {
          cy = 0.0;
          if (cz < -1.20) cz = -1.12;
          sanityStats.grounded += 1;
        }
      }
    }

    // Compact housecat-to-140cm-console scale lock: perched cats on the 0.50m-0.54m oak TV console stay compact (~0.22-0.23m)
    if (useStandee && (isLivingSet || isKitchenSet) && cy >= 0.45 && (ch.id === "char_xam_dai_ca" || (isLivingSet && ch.id === "char_muop_cam"))) {
      totalH = Math.min(totalH, isKitchenSet ? 0.22 : 0.23);
    }

    // 3B. Chunky floor-pet scale & depth auto-boost across ALL 3 pets (@CauVang, @MuopCam, @XamDaiCa) & ALL sets
    if (useStandee && isPetChar && cy < 0.2) {
      if (hasAdultsInFrame) {
        if (isWide4Plus) {
          totalH *= 1.34;
          if (cz < -0.56) {
            cz = Math.max(cz, -0.50);
          }
        } else {
          totalH *= 1.22;
          if (cz < -0.85) {
            cz = -0.76;
          }
        }
        sanityStats.boosted += 1;
      } else if (
        !effectiveSubgroupCamMode &&
        !shotTypePre.includes("MACRO") &&
        !shotTypePre.includes("TOP_DOWN")
      ) {
        totalH *= 1.24;
        if (cz < -0.72) {
          cz = -0.62;
        }
        sanityStats.boosted += 1;
      }
    }

    // 3C. Living-Room Terracotta Breeze-Block Anti-Occlusion Guard (prevents vis < 0.85 on right-side standing adults)
    if (useStandee && isLivingSet && isAdultHumanChar && cz > -1.65 && cx > 0.46) {
      cx = 0.44;
      sanityStats.antiOccluded += 1;
    }

    healedPositions[ch.id] = [
      Number(cx.toFixed(3)),
      Number(cy.toFixed(3)),
      Number(cz.toFixed(3)),
    ];

    let viewName = ch.facing_view || "front";
    let desiredFacingDir = 0; // +1 = screen-right (+X), -1 = screen-left (-X), 0 = front
    if (!ch.facing_view && useStandee && characters.length >= 2) {
      const targetIdx = findConversationalTargetIdx(idx);
      const isCenteredHighchairBaby = ch.id === "char_cuc_bot" && characters.length >= 3 && idx !== speakerIdx;
      const isTier3Observer = Number(ch.ensemble_tier || 1) === 3 && idx !== speakerIdx;
      // Skill 03h-SPEAKER-FACE-VISIBLE: keep active speaker on 'front' standee (both eyes & mouth visible for lip-sync!)
      // while silent listeners turn 'side' toward the speaker.
      if (targetIdx >= 0 && idx !== speakerIdx && !isCenteredHighchairBaby && !isTier3Observer) {
        const dx = characters[targetIdx].active_pos_3d[0] - cx;
        if (Math.abs(dx) >= 0.14 && sMeta?.views?.side) {
          viewName = "side";
          desiredFacingDir = dx >= 0 ? 1 : -1;
        }
      }
    } else if (ch.facing_dir === "left" || ch.facing_dir === "right") {
      desiredFacingDir = ch.facing_dir === "right" ? 1 : -1;
    }

    const viewInfo = sMeta?.views?.[viewName] || sMeta?.views?.front;
    const nativeDir = viewInfo?.native_facing === "left" || ch.id === "char_xam_dai_ca" ? -1 : 1;
    const flipX = viewName === "side" && desiredFacingDir !== 0 && desiredFacingDir !== nativeDir;
    const aspect = viewInfo?.aspect || 0.55;
    const cardW = totalH * aspect;
    charEntries.push({ ch, sMeta, viewName, viewInfo, flipX, desiredFacingDir, totalH, cardW, cx, cy, cz });
  }

  // Anti-overlap standee separation guard: keep multi-character pairs from colliding or occluding Cuc Bot in highchair
  if (useStandee && charEntries.length >= 2) {
    const byX = [...charEntries].sort((a, b) => a.cx - b.cx);
    for (let i = 0; i < byX.length - 1; i++) {
      const a = byX[i];
      const b = byX[i + 1];
      const minSep = (a.cardW + b.cardW) * 0.48;
      const dx = Math.abs(b.cx - a.cx);
      if (dx < minSep) {
        const push = minSep - dx;
        if (b.ch.id === "char_cuc_bot") {
          a.cx -= push;
        } else if (a.ch.id === "char_cuc_bot") {
          b.cx += push;
        } else {
          a.cx -= push * 0.5;
          b.cx += push * 0.5;
        }
      }
    }
  }

  // Skill 03c + 03h: Deterministic Locked Multi-Cam Rig & Episode-1A Dynamic Camera Presets
  const shotTypeUp = String(shotType || "").toUpperCase();
  const isDiagonal3Q = shotTypeUp === "OTS_LOW" || shotTypeUp === "REACTION_CUTAWAY";
  const meanCharX = charEntries.length > 0 ? charEntries.reduce((acc, c) => acc + c.cx, 0) / charEntries.length : 0;
  const meanCharZ = charEntries.length > 0 ? charEntries.reduce((acc, c) => acc + c.cz, 0) / charEntries.length : -1.25;
  const activeSpEntry = speakerIdx >= 0 ? charEntries[speakerIdx] : null;
  const hasHumanInShot = charEntries.some((ce) =>
    ["char_ba_tron", "char_me_vuong", "char_bo_coi", "char_cuc_bot", "char_ga_nhon"].includes(ce.ch.id)
  );
  // Shift camera >=25-30 deg horizontally on OTS_LOW / REACTION_CUTAWAY while keeping locked focal depth
  const diagShiftX = isDiagonal3Q
    ? activeSpEntry && activeSpEntry.cx <= meanCharX
      ? 0.48
      : -0.48
    : 0.0;

  let lockedRoomCam = false;
  if (!camOverride && useStandee && effectiveSubgroupCamMode === "MACRO_FLOOR_SHARDS") {
    // Tight overhead-angled macro floor zoom directly onto broken celadon shards & 500k VND banknotes
    lockedRoomCam = true;
    camPos.set(0.05, 0.52, -0.18);
    camLook.set(0.05, 0.03, -0.78);
    fov = 38;
  } else if (!camOverride && useStandee && effectiveSubgroupCamMode === "PET_FLOOR_CLOSEUP") {
    // Tight low floor-level direct zoom onto 1-3 pets (matching #12 pet-to-chair/table height ratio in SET_KITCHEN, or towel-shelf/crimson-curtain corner in SET_SPA!)
    lockedRoomCam = true;
    const petCx = isKitchenSet ? 0.76 : isSpaSet ? -0.58 : -0.14;
    const petCz = isKitchenSet ? -0.92 : isSpaSet ? -1.18 : -0.63;
    if (isKitchenSet || isSpaSet) {
      const pScale = isKitchenSet ? 1.42 : 1.38;
      for (const ce of charEntries) {
        ce.totalH *= pScale;
        ce.cardW *= pScale;
      }
    }
    const halfSep = isKitchenSet ? 0.18 : isSpaSet ? 0.22 : 0.14;
    if (charEntries.length === 3) {
      charEntries[0].cx = petCx - halfSep * 1.25;
      charEntries[0].cz = petCz - 0.08;
      charEntries[1].cx = petCx;
      charEntries[1].cz = petCz;
      charEntries[2].cx = petCx + halfSep * 1.25;
      charEntries[2].cz = petCz - 0.06;
    } else if (charEntries.length === 2) {
      charEntries[0].cx = petCx - halfSep;
      charEntries[0].cz = petCz;
      charEntries[1].cx = petCx + halfSep;
      charEntries[1].cz = petCz;
    } else if (charEntries.length === 1) {
      charEntries[0].cx = petCx;
      charEntries[0].cz = petCz;
    }
    if (isKitchenSet) {
      camPos.set(petCx, 0.52, 0.36);
      camLook.set(petCx, 0.42, petCz);
      fov = 46;
    } else if (isSpaSet) {
      camPos.set(petCx, 0.46, 0.18);
      camLook.set(petCx, 0.36, petCz);
      fov = 46;
    } else {
      camPos.set(petCx, 0.38, petCz + 0.98);
      camLook.set(petCx, 0.20, petCz);
      fov = 46;
    }
  } else if (!camOverride && useStandee && isSpaSet && (effectiveSubgroupCamMode === "SPA_GROOMING_TABLE" || effectiveSubgroupCamMode === "SPA_TUB_CLOSEUP")) {
    // Tight direct zoom on SET_SPA pastel-pink grooming table and/or stainless herbal bubble tub
    lockedRoomCam = true;
    const isTubFocus = effectiveSubgroupCamMode === "SPA_TUB_CLOSEUP";
    const ceCauTub = charEntries.find((ce) => ce.ch.id === "char_cau_vang" && ce.cy > 0.15);
    const ceMuopTbl = charEntries.find((ce) => ce.ch.id === "char_muop_cam");
    if (ceCauTub && !hasHumanInShot) {
      if (ceMuopTbl) {
        ceMuopTbl.totalH *= 1.32;
        ceMuopTbl.cardW *= 1.32;
        ceMuopTbl.cx = 0.04;
        ceMuopTbl.cy = 0.72;
        ceMuopTbl.cz = -1.48;
      }
      ceCauTub.totalH *= 1.24;
      ceCauTub.cardW *= 1.24;
      ceCauTub.cx = 0.73;
      ceCauTub.cy = 0.52;
      ceCauTub.cz = -1.78;
      if (isTubFocus) {
        camPos.set(0.42, 1.02, 0.62);
        camLook.set(0.42, 0.72, -1.62);
        fov = 50;
      } else {
        camPos.set(0.36 + diagShiftX * 0.10, 1.02, 0.68);
        camLook.set(0.38, 0.74, -1.62);
        fov = 50;
      }
    } else {
      for (const ce of charEntries) {
        if (!["char_ba_tron", "char_me_vuong", "char_bo_coi", "char_cuc_bot", "char_ga_nhon"].includes(ce.ch.id)) {
          ce.totalH *= 1.32;
          ce.cardW *= 1.32;
        }
      }
      if (isTubFocus) {
        camPos.set(0.54, 1.06, -0.05);
        camLook.set(0.46, 0.72, -1.62);
        fov = 46;
      } else {
        camPos.set(0.08 + diagShiftX * 0.22, 1.06, 0.12);
        camLook.set(0.06, 0.78, -1.48);
        fov = 46;
      }
    }
  } else if (!camOverride && useStandee && (effectiveSubgroupCamMode === "PET_TABLE_EDGE_PUSH" || effectiveSubgroupCamMode === "MACRO_TABLETOP_SCREW")) {
    // Tight direct tabletop-edge zoom: either @MuopCam pushing braised beef bowl + @CauVang panicking, OR @XamDaiCa inspecting tabletop porridge/screw!
    lockedRoomCam = true;
    const ceMuop = charEntries.find((ce) => ce.ch.id === "char_muop_cam");
    const ceCau = charEntries.find((ce) => ce.ch.id === "char_cau_vang");
    const ceXam = charEntries.find((ce) => ce.ch.id === "char_xam_dai_ca");
    if (ceXam && !ceMuop) {
      ceXam.totalH *= 1.45;
      ceXam.cardW *= 1.45;
      ceXam.cx = 0.36;
      ceXam.cy = 0.75;
      ceXam.cz = -1.42;
      if (effectiveSubgroupCamMode === "MACRO_TABLETOP_SCREW") {
        camPos.set(0.28, 1.32, -0.78);
        camLook.set(0.24, 0.76, -1.44);
        fov = 40;
      } else {
        camPos.set(0.28, 1.12, -0.36);
        camLook.set(0.26, 0.84, -1.44);
        fov = 44;
      }
    } else {
      if (ceMuop) {
        ceMuop.totalH *= 1.36;
        ceMuop.cardW *= 1.36;
        ceMuop.cx = 0.72;
        ceMuop.cy = 0.46;
        ceMuop.cz = -1.14;
      }
      if (ceCau) {
        ceCau.totalH *= 1.42;
        ceCau.cardW *= 1.42;
        ceCau.cx = 0.96;
        ceCau.cy = 0.0;
        ceCau.cz = -0.96;
      }
      camPos.set(0.68, 1.10, 0.46);
      camLook.set(0.62, 0.62, -1.32);
      fov = 50;
    }
  } else if (!camOverride && useStandee && effectiveSubgroupCamMode === "HUMAN_WAIST_UP") {
    // Tight waist-up direct 1-2 human close-up (centered on chibi adult chest/head; ZERO floor, pets, or TV console!)
    lockedRoomCam = true;
    const hasGaNhon = charEntries.some((ce) => ce.ch.id === "char_ga_nhon");
    const baseHumanX = isKitchenSet ? 0.66 : isSpaSet && hasGaNhon ? 1.02 : 0.0;
    const baseHumanZ = isSpaSet && hasGaNhon ? -1.72 : -1.30;
    if (charEntries.length === 2) {
      charEntries[0].cx = baseHumanX - 0.22;
      charEntries[0].cz = baseHumanZ;
      charEntries[1].cx = baseHumanX + 0.22;
      charEntries[1].cz = baseHumanZ;
    } else if (charEntries.length === 1) {
      charEntries[0].cx = baseHumanX;
      charEntries[0].cz = baseHumanZ;
    }
    camPos.set(baseHumanX + diagShiftX * 0.22, 1.04, baseHumanZ + 1.54);
    camLook.set(baseHumanX, 0.98, baseHumanZ);
    fov = 42;
  } else if (!camOverride && useStandee && effectiveSubgroupCamMode === "TABLETOP_WAIST_UP") {
    // Tight kitchen dining-table waist-up direct zoom (cuts cleanly at 0.72m oak tabletop / highchair tray; ZERO floor or pets!)
    lockedRoomCam = true;
    const ceBa = charEntries.find((ce) => ce.ch.id === "char_ba_tron");
    const ceCuc = charEntries.find((ce) => ce.ch.id === "char_cuc_bot");
    const ceMe = charEntries.find((ce) => ce.ch.id === "char_me_vuong");
    if (ceMe && !ceBa) {
      if (ceCuc) {
        ceCuc.cx = 0.06;
        ceCuc.cy = 0.40;
        ceCuc.cz = -1.24;
      }
      ceMe.cx = 0.50;
      ceMe.cy = 0.16;
      ceMe.cz = -1.82;
      camPos.set(0.28, 1.24, 0.28);
      camLook.set(0.28, 1.05, -1.55);
      fov = 40;
    } else if (ceBa && !ceMe) {
      ceBa.cx = -0.40;
      ceBa.cy = 0.12;
      ceBa.cz = -1.48;
      if (ceCuc) {
        ceCuc.cx = 0.04;
        ceCuc.cy = 0.40;
        ceCuc.cz = -1.22;
      }
      camPos.set(-0.20, 1.18, 0.30);
      camLook.set(-0.16, 1.03, -1.40);
      fov = 40;
    } else {
      if (ceBa) {
        ceBa.cx = -0.44;
        ceBa.cy = 0.12;
        ceBa.cz = -1.52;
      }
      if (ceCuc) {
        ceCuc.cx = 0.0;
        ceCuc.cy = 0.40;
        ceCuc.cz = -1.24;
      }
      if (ceMe) {
        ceMe.cx = 0.46;
        ceMe.cy = 0.16;
        ceMe.cz = -1.82;
      }
      camPos.set(0.02, 1.26, 0.56);
      camLook.set(0.02, 1.07, -1.55);
      fov = 42;
    }
  } else if (!camOverride && useStandee && macroPawVaseEdge) {
    // Tight macro tabletop corner edge framing ONLY the celadon vase edge on the single oak TV console
    lockedRoomCam = true;
    camPos.set(-0.08, 0.72, -1.55);
    camLook.set(0.62, 0.62, -1.88);
    fov = 40;
  } else if (!camOverride && useStandee && mediumConsoleCloseup) {
    // Medium TV-console + sleeping-dog-below camera (clear ~12%-22% tall cats on console + floor below!)
    lockedRoomCam = true;
    camPos.set(-0.42, 0.88, 0.24);
    camLook.set(0.46, 0.44, -1.68);
    fov = 56;
  } else if (!camOverride && useStandee && shotTypeUp.includes("TOP_DOWN")) {
    // Overhead 90-degree flat-lay insert matching ep01a #21 & ep01b #26
    lockedRoomCam = true;
    const tx = isKitchenSet ? 0.55 : meanCharX;
    const tz = isKitchenSet ? -1.55 : Math.min(-0.85, meanCharZ);
    camPos.set(tx, 1.95, tz + 0.16);
    camLook.set(tx, 0.42, tz);
    fov = 48;
  } else if (!camOverride && useStandee && shotTypeUp.includes("PERCH") && isSpaSet) {
    // High perch on SET_SPA back-left cream towel shelf beside rolled white towels and deep crimson velvet curtain
    lockedRoomCam = true;
    const ceXamPerch = charEntries.find((ce) => ce.ch.id === "char_xam_dai_ca");
    if (ceXamPerch) {
      ceXamPerch.totalH *= 1.38;
      ceXamPerch.cardW *= 1.38;
      ceXamPerch.cx = -0.96;
      ceXamPerch.cy = 0.88;
      ceXamPerch.cz = -2.02;
    }
    camPos.set(-0.56, 1.24, -0.58);
    camLook.set(-0.92, 1.04, -2.04);
    fov = 46;
  } else if (!camOverride && useStandee && shotTypeUp.includes("PERCH") && isLivingSet) {
    // Full 3-bay 140cm oak TV console framing for ALL HIGH_ANGLE_PERCH shots (1-char OR multi-char) showing terracotta divider on right + smooth honey-oak planks below!
    lockedRoomCam = true;
    const ceXamPerch = charEntries.find((ce) => ce.ch.id === "char_xam_dai_ca");
    if (ceXamPerch) {
      ceXamPerch.totalH *= 1.34;
      ceXamPerch.cardW *= 1.34;
    }
    camPos.set(-0.46, 0.84, 0.12);
    camLook.set(0.62, 0.44, -1.92);
    fov = 50;
  } else if (!camOverride && useStandee && shotTypeUp.includes("WORMS_EYE")) {
    // Pet-height low floor angle tilting gently upward (matching ep01a #03, #09)
    lockedRoomCam = true;
    const wx = Math.max(-0.55, Math.min(0.55, meanCharX + (activeSpEntry && activeSpEntry.cx <= meanCharX ? 0.30 : -0.30)));
    camPos.set(wx, 0.34, 1.48);
    camLook.set(meanCharX, hasHumanInShot ? 0.62 : 0.28, Math.min(-0.95, meanCharZ));
    fov = 56;
  } else if (!camOverride && useStandee && shotTypeUp.includes("MACRO") && !mediumTableCloseup) {
    // Closer detail framing isolating focal character/prop action (matching ep01a #07, #10, #27)
    lockedRoomCam = true;
    const fx = activeSpEntry ? activeSpEntry.cx : meanCharX;
    const fz = activeSpEntry ? activeSpEntry.cz : meanCharZ;
    camPos.set(fx + 0.18, hasHumanInShot ? 0.92 : 0.46, Math.max(0.45, fz + 1.55));
    camLook.set(fx, hasHumanInShot ? 0.72 : 0.24, fz);
    fov = 46;
  } else if (!camOverride && useStandee && isKitchenSet) {
    lockedRoomCam = true;
    if (hasXamInKitchen) {
      camPos.set(-0.14, 1.18, 2.42);
      camLook.set(-0.04, 0.54, -1.22);
      fov = 60;
    } else if (mediumTableCloseup) {
      camPos.set(0.16, 1.15, 1.78);
      camLook.set(0.12, 0.64, -1.35);
      fov = 58;
    } else if (isDiagonal3Q) {
      camPos.set(-0.08 + diagShiftX, 1.06, 1.92);
      camLook.set(0.06, 0.56, -1.28);
      fov = 55;
    } else {
      camPos.set(-0.08, 1.18, 2.28);
      camLook.set(0.02, 0.52, -1.25);
      fov = 58;
    }
  } else if (!camOverride && useStandee && isFoyerSet) {
    lockedRoomCam = true;
    if (isDiagonal3Q) {
      camPos.set(0.0 + diagShiftX * 0.78, hasHumanInShot ? 1.02 : 0.72, 1.88);
      camLook.set(0.0, hasHumanInShot ? 0.72 : 0.34, -1.25);
      fov = 55;
    } else {
      camPos.set(0.0, 1.08, 2.32);
      camLook.set(0.0, 0.74, -1.20);
      fov = 58;
    }
  } else if (!camOverride && useStandee && !isLivingSet) {
    // Balcony / Bathroom / Spa / Neighbor locked standee framing
    lockedRoomCam = true;
    if (shotTypeUp.includes("PERCH") && !isSpaSet && !isKitchenSet && !hasHumanInShot) {
      camPos.set(meanCharX, 0.56, Math.max(0.55, meanCharZ + 1.45));
      camLook.set(meanCharX, 0.24, meanCharZ);
      fov = 48;
    } else if (isDiagonal3Q) {
      camPos.set(diagShiftX * 0.8, hasHumanInShot ? 0.98 : 0.68, 1.78);
      camLook.set(meanCharX * 0.5, hasHumanInShot ? 0.66 : 0.34, -1.35);
      fov = 55;
    } else {
      camPos.set(0.0, 1.05, 2.25);
      camLook.set(0.0, 0.68, -1.35);
      fov = 58;
    }
  } else if (!camOverride && useStandee && isLivingSet) {
    // Living-room Master-Cam vs 30-deg OTS_LOW/REACTION_CUTAWAY conversational step-in (matching ep01a #11 vs #12/#13)
    lockedRoomCam = true;
    if (isDiagonal3Q) {
      camPos.set(-0.22 + diagShiftX, hasHumanInShot ? 1.02 : 0.74, 1.82);
      camLook.set(Math.max(-0.4, Math.min(0.45, meanCharX * 0.6 + 0.10)), hasHumanInShot ? 0.68 : 0.36, -1.22);
      fov = 56;
    } else {
      camPos.set(-0.35, 1.05, 2.45);
      camLook.set(0.14, 0.76, -1.15);
      fov = 64;
    }
  }

  const camera = new THREE.PerspectiveCamera(fov, width / height, 0.08, 40);
  camera.position.copy(camPos);
  camera.lookAt(camLook);
  camera.updateMatrixWorld(true);

  if (autoFramePortrait && !camOverride && !mediumTableCloseup && !effectiveSubgroupCamMode && width < height && charEntries.length > 0) {
    if (lockedRoomCam) {
      // Skill 03h Law 2: Keep camera.fov & camera.position 100% LOCKED! Gently pull only edge-overflowing standees inward into safe stage frustum.
      for (let step = 0; step < 10; step++) {
        let moved = false;
        for (const ce of charEntries) {
          if (ce.ch.id === "char_xam_dai_ca" && (isKitchenSet || isLivingSet)) continue;
          const hw = ce.cardW * 0.52;
          const leftNdc = new THREE.Vector3(ce.cx - hw, ce.cy + ce.totalH * 0.5, ce.cz).project(camera);
          const rightNdc = new THREE.Vector3(ce.cx + hw, ce.cy + ce.totalH * 0.5, ce.cz).project(camera);
          const topNdc = new THREE.Vector3(ce.cx, ce.cy + ce.totalH, ce.cz).project(camera);
          const sxL = (leftNdc.x + 1) / 2;
          const sxR = (rightNdc.x + 1) / 2;
          const syT = (-topNdc.y + 1) / 2;
          if (sxL < 0.06) {
            ce.cx += 0.08;
            moved = true;
          } else if (sxR > 0.94) {
            ce.cx -= 0.08;
            moved = true;
          }
          if (syT < 0.06 && ce.cz > -1.4) {
            ce.cz -= 0.1;
            moved = true;
          }
        }
        if (!moved) break;
      }
    } else {
      for (let step = 0; step < 12; step++) {
        let overflow = false;
        for (const ce of charEntries) {
          const hw = ce.cardW * 0.52;
          const corners = [
            new THREE.Vector3(ce.cx - hw, ce.cy, ce.cz),
            new THREE.Vector3(ce.cx + hw, ce.cy, ce.cz),
            new THREE.Vector3(ce.cx - hw, ce.cy + ce.totalH, ce.cz),
            new THREE.Vector3(ce.cx + hw, ce.cy + ce.totalH, ce.cz),
          ];
          for (const pt of corners) {
            const ndc = pt.clone().project(camera);
            const sx = (ndc.x + 1) / 2;
            const sy = (-ndc.y + 1) / 2;
            if (ndc.z > 1.0 || sx < 0.05 || sx > 0.95 || sy < 0.06 || sy > 0.95) {
              overflow = true;
              break;
            }
          }
          if (overflow) break;
        }
        if (!overflow) break;
        const backDir = camera.position.clone().sub(camLook);
        if (camera.position.z < 2.25 && backDir.length() < 3.9) {
          camera.position.addScaledVector(backDir.normalize(), 0.22);
        } else {
          camera.fov = Math.min(72, camera.fov + 4);
          camera.updateProjectionMatrix();
        }
        camera.lookAt(camLook);
        camera.updateMatrixWorld(true);
      }
    }
  }

  // Skill 03i: Non-occluding 3-Layer Diorama Foreground Corner Repoussoir (outer 8%-13% corner margin only!)
  if (
    useStandee &&
    lockedRoomCam &&
    !effectiveSubgroupCamMode &&
    !isDiagonal3Q &&
    !mediumTableCloseup &&
    !mediumConsoleCloseup &&
    !macroPawVaseEdge &&
    !doorCrackLight &&
    !shotTypeUp.includes("PERCH") &&
    !shotTypeUp.includes("MACRO") &&
    !shotTypeUp.includes("TOP_DOWN") &&
    !shotTypeUp.includes("WORMS_EYE")
  ) {
    const charBoxesScreen = charEntries.map((ce) => {
      const hw = ce.cardW * 0.55;
      const pL = new THREE.Vector3(ce.cx - hw, ce.cy, ce.cz).project(camera);
      const pR = new THREE.Vector3(ce.cx + hw, ce.cy + ce.totalH, ce.cz).project(camera);
      const pB = new THREE.Vector3(ce.cx, ce.cy, ce.cz).project(camera);
      return {
        minX: Math.min((pL.x + 1) / 2, (pR.x + 1) / 2),
        maxX: Math.max((pL.x + 1) / 2, (pR.x + 1) / 2),
        maxY: Math.max((-pL.y + 1) / 2, (-pB.y + 1) / 2),
      };
    });
    if (isLivingSet) {
      // Stray foreground brown dining-chair repoussoir removed per 02d zero-layout-drift & user review
    } else if (isKitchenSet) {
      // Extreme bottom-left terracotta partition / sofa-arm corner edge in Kitchen (outer 9%-13% corner)
      const cornerBlocked = charBoxesScreen.some((b) => b.minX < 0.18 && b.maxY > 0.70);
      if (!cornerBlocked) {
        const repMat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(isNight ? "#6a3a28" : "#9e563c"),
          roughness: 0.88,
        });
        const repMesh = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.30, 0.06), repMat);
        repMesh.position.set(camera.position.x - 0.28, 0.52, camera.position.z - 0.95);
        repMesh.rotation.y = 0.24;
        scene.add(repMesh);
      }
    }
  }

  // Place Characters (Metric RGBA Standee Cards OR Fallback Mannequins)
  const charMeshes = [];
  for (const ce of charEntries) {
    const { ch, viewInfo, flipX, totalH, cardW, cx, cy, cz } = ce;
    const headRadius = totalH * 0.155;
    const bodyHeight = totalH - headRadius * 2.0;
    const bodyRadius = totalH * 0.14;

    const group = new THREE.Group();
    let headMesh = null;

    if (useStandee && viewInfo?.file) {
      const tex = await loadStandeeTexture("/standees/" + viewInfo.file);
      if (tex) {
        const cardGeo = new THREE.PlaneGeometry(cardW, totalH);
        if (flipX) {
          const uv = cardGeo.attributes.uv;
          for (let k = 0; k < uv.count; k++) {
            uv.setX(k, 1.0 - uv.getX(k));
          }
          uv.needsUpdate = true;
        }
        const cardMat = new THREE.MeshStandardMaterial({
          map: tex,
          emissive: new THREE.Color(isNight ? 0x263244 : 0x554d42),
          emissiveMap: tex,
          emissiveIntensity: isNight ? 0.42 : 0.55,
          roughness: 0.88,
          metalness: 0.0,
          transparent: true,
          alphaTest: 0.18,
          side: THREE.DoubleSide,
        });
        const cardMesh = new THREE.Mesh(cardGeo, cardMat);
        const isSleepingDog =
          ch.id === "char_cau_vang" &&
          (Boolean(ch.is_sleeping_on_floor) || /sleeps|curled asleep|sleeping/i.test(ch.physical_acting_beat || ""));
        if (isSleepingDog) {
          cardMesh.rotation.z = -Math.PI / 2;
          cardMesh.position.y = Math.max(0.11, cardW * 0.46);
        } else {
          cardMesh.position.y = totalH / 2;
        }
        group.add(cardMesh);

        // Contact ground shadow disc strictly under feet
        const shMesh = new THREE.Mesh(
          new THREE.CircleGeometry(Math.max(0.08, cardW * 0.42), 20),
          new THREE.MeshBasicMaterial({ color: 0x090807, transparent: true, opacity: 0.34, depthWrite: false })
        );
        shMesh.rotation.x = -Math.PI / 2;
        shMesh.position.y = 0.005;
        group.add(shMesh);

        headMesh = new THREE.Object3D();
        headMesh.position.y = Math.max(0.05, totalH - headRadius);
        group.add(headMesh);
      }
    }

    if (!headMesh) {
      const dummyColor = new THREE.Color(ch.dummy_hex);
      const cMat = new THREE.MeshStandardMaterial({
        color: dummyColor,
        roughness: 0.55,
        emissive: dummyColor,
        emissiveIntensity: 0.12,
      });
      const torso = new THREE.Mesh(new THREE.CylinderGeometry(bodyRadius * 0.88, bodyRadius, bodyHeight, 24), cMat);
      torso.position.y = bodyHeight / 2;
      group.add(torso);
      const head = new THREE.Mesh(new THREE.SphereGeometry(headRadius, 24, 18), cMat);
      head.position.y = bodyHeight + headRadius;
      group.add(head);
      headMesh = head;
    }

    group.position.set(cx, cy, cz);
    // Horizontal Y-axis billboard toward camera so character cards stay upright and never tilt
    group.lookAt(camera.position.x, cy, camera.position.z);
    group.updateMatrixWorld(true);
    scene.add(group);

    charMeshes.push({ ch, head: headMesh, totalH, cardW, headRadius, cx, cy, cz });
  }

  renderer.render(scene, camera);

  // Project 2D Head + Full-Body Bounding Boxes & Raycast Visibility Ratio
  const raycaster = new THREE.Raycaster();
  const projected = {};
  const projectedBody = {};

  for (const item of charMeshes) {
    const headWorldPos = new THREE.Vector3();
    item.head.getWorldPosition(headWorldPos);

    const r = item.headRadius * 1.35;
    const offsets = [
      new THREE.Vector3(-r, -r, -r),
      new THREE.Vector3(r, -r, -r),
      new THREE.Vector3(-r, r, r),
      new THREE.Vector3(r, r, r),
      new THREE.Vector3(0, r, 0),
      new THREE.Vector3(0, -r, 0),
    ];

    let minX = width, minY = height, maxX = 0, maxY = 0;
    for (const off of offsets) {
      const pt = headWorldPos.clone().add(off).project(camera);
      const sx = ((pt.x + 1) / 2) * width;
      const sy = ((-pt.y + 1) / 2) * height;
      minX = Math.min(minX, sx);
      maxX = Math.max(maxX, sx);
      minY = Math.min(minY, sy);
      maxY = Math.max(maxY, sy);
    }

    const hw = item.cardW * 0.5;
    let bMinY = height, bMaxY = 0;
    for (const bp of [
      new THREE.Vector3(item.cx, item.cy, item.cz),
      new THREE.Vector3(item.cx, item.cy + item.totalH, item.cz),
      new THREE.Vector3(item.cx - hw, item.cy + item.totalH * 0.5, item.cz),
      new THREE.Vector3(item.cx + hw, item.cy + item.totalH * 0.5, item.cz),
    ]) {
      const pt = bp.project(camera);
      const sy = ((-pt.y + 1) / 2) * height;
      bMinY = Math.min(bMinY, sy);
      bMaxY = Math.max(bMaxY, sy);
    }

    const sampleTargets = [
      headWorldPos,
      headWorldPos.clone().add(new THREE.Vector3(r * 0.5, 0, 0)),
      headWorldPos.clone().add(new THREE.Vector3(-r * 0.5, 0, 0)),
      headWorldPos.clone().add(new THREE.Vector3(0, r * 0.5, 0)),
      headWorldPos.clone().add(new THREE.Vector3(0, -item.headRadius * 1.5, 0)),
    ];

    let visibleHits = 0;
    for (const st of sampleTargets) {
      const dir = st.clone().sub(camera.position);
      const dist = dir.length();
      raycaster.set(camera.position, dir.normalize());
      const hits = raycaster.intersectObjects(occluders, false);
      if (hits.length === 0 || hits[0].distance >= dist - 0.05) {
        visibleHits += 1;
      }
    }

    const clampedX = Math.max(0, Math.min(width - 1, Math.round(minX)));
    const clampedY = Math.max(0, Math.min(height - 1, Math.round(minY)));
    const clampedW = Math.max(12, Math.min(width - clampedX, Math.round(maxX - minX)));
    const clampedH = Math.max(12, Math.min(height - clampedY, Math.round(maxY - minY)));
    const centerNormX = Number((((minX + maxX) / 2) / width).toFixed(4));

    projected[item.ch.id] = {
      x: clampedX,
      y: clampedY,
      width: clampedW,
      height: clampedH,
      visibility_ratio: Number((visibleHits / sampleTargets.length).toFixed(2)),
      screen_center_x: centerNormX,
    };
    projectedBody[item.ch.id] = {
      body_height_pct: Number((Math.max(0, bMaxY - bMinY) / height * 100).toFixed(1)),
      visual_height_m: Number(item.totalH.toFixed(3)),
    };
  }

  return {
    projected,
    projectedBody,
    healedPositions,
    sanityStats,
    usedCamera: {
      pos: [Number(camera.position.x.toFixed(3)), Number(camera.position.y.toFixed(3)), Number(camera.position.z.toFixed(3))],
      lookAt: [Number(camLook.x.toFixed(3)), Number(camLook.y.toFixed(3)), Number(camLook.z.toFixed(3))],
      fov: Number(camera.fov.toFixed(1)),
      lens_mm: initCam.lens_mm || 35,
    },
  };
};
</script>
</body>
</html>`;

  const server = http.createServer((req, res) => {
    const cleanUrl = (req.url || "/").split("?")[0];
    if (cleanUrl === "/three.module.js") {
      res.writeHead(200, { "Content-Type": "application/javascript" });
      fs.createReadStream(threeModulePath).pipe(res);
    } else if (cleanUrl === "/three.core.js") {
      res.writeHead(200, { "Content-Type": "application/javascript" });
      fs.createReadStream(threeCorePath).pipe(res);
    } else if (cleanUrl.startsWith("/standees/")) {
      const fname = path.basename(cleanUrl);
      const fpath = path.join(standeesDir, fname);
      if (fs.existsSync(fpath)) {
        res.writeHead(200, { "Content-Type": "image/png" });
        fs.createReadStream(fpath).pipe(res);
      } else {
        res.writeHead(404);
        res.end("Not found");
      }
    } else {
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
      res.end(html);
    }
  });

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      resolve({ server, url: `http://127.0.0.1:${addr.port}/` });
    });
  });
}

async function buildPreviewContactSheet(browser, epDir, previewItems, outPngPath) {
  if (!previewItems.length) return;
  const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  try {
    const enriched = previewItems.map((it) => {
      const startB64 = "data:image/png;base64," + fs.readFileSync(path.join(epDir, it.startRel)).toString("base64");
      const endB64 = it.endRel
        ? "data:image/png;base64," + fs.readFileSync(path.join(epDir, it.endRel)).toString("base64")
        : null;
      return { ...it, startB64, endB64 };
    });

    const dataUris = await page.evaluate(async (items) => {
      const loadImg = (src) =>
        new Promise((res) => {
          const im = new Image();
          im.onload = () => res(im);
          im.src = src;
        });

      const panelW = 340;
      const panelH = 604;
      const hdrH = 64;
      const pad = 18;
      const cells = [];
      for (const it of items) {
        if (it.mode === "B_BRIDGE_FIRST_LAST" && it.endB64) {
          cells.push({ imgSrc: it.startB64, title: `${it.shotId} [START]`, sub: it.label, badge: "METHOD B (BRIDGE)", color: "#ffb74d" });
          cells.push({ imgSrc: it.endB64, title: `${it.shotId} [END]`, sub: it.endLabel || it.label, badge: "BRIDGE END", color: "#ffb74d" });
        } else {
          cells.push({ imgSrc: it.startB64, title: `${it.shotId} [START]`, sub: it.label, badge: "METHOD A (SCALE LOCK)", color: "#69f0ae" });
        }
      }

      const perPage = 8;
      const out = [];
      for (let p0 = 0; p0 < cells.length; p0 += perPage) {
        const chunk = cells.slice(p0, p0 + perPage);
        const cols = Math.min(4, Math.max(2, chunk.length));
        const rows = Math.ceil(chunk.length / cols);
        const cv = document.createElement("canvas");
        cv.width = cols * panelW + (cols + 1) * pad;
        cv.height = rows * (hdrH + panelH) + (rows + 1) * pad + 54;
        const ctx = cv.getContext("2d");

        ctx.fillStyle = "#12151c";
        ctx.fillRect(0, 0, cv.width, cv.height);
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 22px Segoe UI, sans-serif";
        const pageNum = Math.floor(p0 / perPage) + 1;
        const totPages = Math.ceil(cells.length / perPage);
        const pageTag = totPages > 1 ? ` [PAGE ${pageNum}/${totPages}]` : "";
        ctx.fillText(`COMBO A+B: 3D METRIC STANDEE PRE-COMP & BRIDGE AI PREVIEW${pageTag}`, pad, 34);

        for (let i = 0; i < chunk.length; i++) {
          const c = chunk[i];
          const col = i % cols;
          const row = Math.floor(i / cols);
          const x = pad + col * (panelW + pad);
          const y = 54 + pad + row * (hdrH + panelH + pad);

          ctx.fillStyle = "#1e232e";
          ctx.fillRect(x, y, panelW, hdrH + panelH);
          ctx.fillStyle = c.color;
          ctx.font = "bold 14px Segoe UI, sans-serif";
          ctx.fillText(c.badge, x + 10, y + 20);
          ctx.fillStyle = "#ffffff";
          ctx.font = "bold 15px Segoe UI, sans-serif";
          ctx.fillText(c.title, x + 10, y + 40);
          ctx.fillStyle = "#b8c2d6";
          ctx.font = "12px Segoe UI, sans-serif";
          ctx.fillText(c.sub.slice(0, 48), x + 10, y + 57);

          const im = await loadImg(c.imgSrc);
          ctx.drawImage(im, x, y + hdrH, panelW, panelH);
        }
        out.push(cv.toDataURL("image/png"));
      }
      return out;
    }, enriched);

    if (dataUris.length === 1) {
      fs.writeFileSync(outPngPath, Buffer.from(dataUris[0].replace(/^data:image\/png;base64,/, ""), "base64"));
      console.log(`✔ Preview sheet saved -> ${outPngPath}`);
    } else {
      const parsed = path.parse(outPngPath);
      const savedPages = [];
      for (let pi = 0; pi < dataUris.length; pi++) {
        const pagePath = path.join(parsed.dir, `${parsed.name}_p${String(pi + 1).padStart(2, "0")}${parsed.ext}`);
        fs.writeFileSync(pagePath, Buffer.from(dataUris[pi].replace(/^data:image\/png;base64,/, ""), "base64"));
        savedPages.push(pagePath);
      }
      console.log(`✔ Preview sheets (${savedPages.length} pages) saved -> ${savedPages.join(", ")}`);
    }
  } finally {
    await page.close();
  }
}

async function updatePipelineGate(statePath, shotId, episodeGate = null) {
  const raw = JSON.parse(fs.readFileSync(statePath, "utf8"));
  const now = new Date().toISOString();
  if (shotId && raw.shots[shotId]) {
    const s = raw.shots[shotId];
    if (!s.passed_gates.includes("BLOCKOUT_3D_READY")) {
      s.passed_gates.push("BLOCKOUT_3D_READY");
    }
    s.status = "BLOCKOUT_3D_READY";
    s.updated_at = now;
  }
  if (episodeGate && !raw.episode_gates_passed.includes(episodeGate)) {
    raw.episode_gates_passed.push(episodeGate);
  }
  fs.writeFileSync(statePath, JSON.stringify(raw, null, 2), "utf8");
}

async function main() {
  const t0 = Date.now();
  const cli = parseArgs();

  const studioCfg = JSON.parse(
    fs.readFileSync(path.join(WORKSPACE_ROOT, "config", "studio.config.json"), "utf8")
  );
  const seriesSlug = cli.series || studioCfg.active_series;
  const seriesDir = path.join(WORKSPACE_ROOT, "series", seriesSlug);
  const epDir = cli.epDir ? path.resolve(cli.epDir) : path.join(seriesDir, "episodes", cli.episode);
  const standeesDir = path.join(seriesDir, "assets", "standees");
  const standeeManPath = path.join(standeesDir, "standee_manifest.json");
  const standeeManifest = fs.existsSync(standeeManPath)
    ? JSON.parse(fs.readFileSync(standeeManPath, "utf8"))
    : null;
  const effectiveMode = cli.mode === "standee" && standeeManifest ? "standee" : "dummy";

  const roomSpec = JSON.parse(
    fs.readFileSync(path.join(seriesDir, "assets", "world_3d", "apartment_unit_spec.json"), "utf8")
  );
  const rosterData = JSON.parse(
    fs.readFileSync(path.join(seriesDir, "assets", "characters", "character_roster.json"), "utf8")
  );
  const rosterMap = Object.fromEntries((rosterData.characters || []).map((c) => [c.id, c]));

  const deltaPath = path.join(epDir, ".harness", "scene_state_delta.json");
  const deltaData = fs.existsSync(deltaPath)
    ? JSON.parse(fs.readFileSync(deltaPath, "utf8"))
    : { persistent_props: [] };

  const sbPath = path.join(epDir, "compiled_storyboard.json");
  const sb = JSON.parse(fs.readFileSync(sbPath, "utf8"));
  const guidesDir = path.join(epDir, "guides_3d");
  fs.mkdirSync(guidesDir, { recursive: true });

  const flowAspect = studioCfg.providers?.video_image?.options?.["google-flow-cdp"]?.aspect_ratio || "9:16";
  const [width, height] = flowAspect === "9:16"
    ? [756, 1344]
    : (studioCfg.video_standards?.preview_resolution || [1920, 1080]);
  const poolSize = Math.max(1, Number(studioCfg.concurrency?.threejs_browser_tabs || 6));

  const targetShots = cli.only
    ? sb.shots.filter((s) => cli.only.has(s.shot_id))
    : sb.shots;
  if (targetShots.length === 0) {
    console.warn("No matching shots found.");
    return;
  }

  const { server, url } = await startLocalThreeServer(standeesDir);
  const launchArgs = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"];
  let browser;
  try {
    browser = await chromium.launch({ headless: true, args: launchArgs });
  } catch {
    browser = await chromium.launch({ channel: "chrome", headless: true, args: launchArgs });
  }

  try {
    const pages = await Promise.all(
      Array.from({ length: Math.min(poolSize, targetShots.length + 2) }, async () => {
        const p = await browser.newPage({ viewport: { width, height } });
        await p.goto(url, { waitUntil: "networkidle" });
        return p;
      })
    );

    const warnings = [];
    let totalGrounded = 0;
    let totalBoosted = 0;
    let totalAntiOccluded = 0;
    const previewResults = new Array(targetShots.length);
    const epOpenTxt = JSON.stringify(sb.shots[0] || {}).toLowerCase();
    const isPostVaseBreakEp = /^ep0[2-9]|^ep1\d/i.test(cli.episode);
    const epVaseAlreadyBroken =
      epOpenTxt.includes("zero unbroken vase") ||
      epOpenTxt.includes("already shattered") ||
      epOpenTxt.includes("completely empty");
    let cursor = 0;

    async function workerLoop(page) {
      while (cursor < targetShots.length) {
        const idx = cursor++;
        const shot = targetShots[idx];
        const shotId = shot.shot_id;
        const rz = (shot.room_zone || "").toLowerCase();
        const csl = (shot.color_script_lighting || "").toUpperCase();
        const isNight = rz.includes("night") || csl.includes("MIDNIGHT");
        const pTxt = `${shot.raw_action_detail || ""} ${shot.prompts?.nano_banana_start_prompt || ""}`.toLowerCase();
        const hasVaseProp = (shot.active_prop_ids || []).some((p) => String(p).toLowerCase().includes("binh_gom"));
        const showCeladonVase =
          (!isPostVaseBreakEp || hasVaseProp) &&
          !epVaseAlreadyBroken &&
          !pTxt.includes("completely empty") &&
          !pTxt.includes("zero unbroken vase") &&
          !pTxt.includes("shattered");

        const hasSpeaker = shot.characters_left_to_right.some((c) => c.mouth_state === "speaking");
        const hasCharTravel = shot.characters_left_to_right.some(
          (c) => Array.isArray(c.end_pos_3d) && JSON.stringify(c.end_pos_3d) !== JSON.stringify(c.pos_3d)
        );
        const camMotion = shot.camera_3d?.camera_motion || "locked_static_wes_anderson";
        const hasTabletopDelta = Boolean(shot.tabletop_props_end && shot.tabletop_props_end !== shot.tabletop_props);
        const isMediumTableCloseup = Boolean(shot.medium_table_closeup || shot.camera_shot_type === "MACRO_INSERT");
        const isBridgeB =
          Boolean(shot.force_bridge_b) ||
          (!hasSpeaker && (Boolean(shot.camera_3d_end) || camMotion !== "locked_static_wes_anderson" || hasCharTravel || hasTabletopDelta));
        shot.combo_3d_mode = isBridgeB ? "B_BRIDGE_FIRST_LAST" : "A_SCALE_LOCK_START";

        const activeProps = (deltaData.persistent_props || []).filter(
          (p) => !p.cleaned_at_shot || p.cleaned_at_shot > shotId
        );

        const startChars = shot.characters_left_to_right.map((c) => ({
          ...c,
          active_pos_3d: c.pos_3d,
        }));
        const startRes = await page.evaluate(
          (p) => window.renderShotScene(p),
          {
            width,
            height,
            roomSpec,
            characters: startChars,
            rosterMap,
            standeeManifest,
            propsDelta: activeProps,
            cameraSpec: shot.camera_3d,
            renderMode: effectiveMode,
            isNight,
            showCeladonVase,
            setId: shot.set_id,
            shotType: shot.camera_shot_type,
            autoFramePortrait: !isMediumTableCloseup,
            camOverride: null,
            tabletopProps: shot.tabletop_props || null,
            floorPropPreset: shot.floor_prop_preset || null,
            mediumTableCloseup: isMediumTableCloseup,
            mediumConsoleCloseup: Boolean(shot.medium_console_closeup),
            macroPawVaseEdge: Boolean(shot.macro_paw_vase_edge),
            cushionUnderConsole: Boolean(shot.cushion_under_console),
            doorCrackLight: rz.includes("door_crack"),
            subgroupCamMode: shot.subgroup_cam_mode || (shot.subgroup_shot ? "AUTO" : ""),
            rawAction: shot.raw_action_detail || "",
          }
        );
        const startRel = `guides_3d/${shotId}_start_guide.png`;
        await page.screenshot({ path: path.join(epDir, startRel) });
        totalGrounded += Number(startRes.sanityStats?.grounded || 0);
        totalBoosted += Number(startRes.sanityStats?.boosted || 0);
        totalAntiOccluded += Number(startRes.sanityStats?.antiOccluded || 0);

        // End camera builds seamlessly from auto-framed Start camera
        const baseCam = startRes.usedCamera || shot.camera_3d;
        let endCam = { ...baseCam };
        if (shot.camera_3d_end) {
          endCam = { ...shot.camera_3d_end };
        } else if (camMotion !== "locked_static_wes_anderson") {
          const [cx, cy, cz] = baseCam.pos;
          const [lx, ly, lz] = baseCam.lookAt;
          const factor = isBridgeB ? 0.22 : 0.12;
          endCam.pos = [cx + (lx - cx) * factor, cy + (ly - cy) * (factor * 0.5), cz + (lz - cz) * factor];
        }

        const endChars = shot.characters_left_to_right.map((c) => ({
          ...c,
          active_pos_3d: c.end_pos_3d || c.pos_3d,
        }));
        const endRes = await page.evaluate(
          (p) => window.renderShotScene(p),
          {
            width,
            height,
            roomSpec,
            characters: endChars,
            rosterMap,
            standeeManifest,
            propsDelta: activeProps,
            cameraSpec: shot.camera_3d,
            renderMode: effectiveMode,
            isNight,
            showCeladonVase,
            setId: shot.set_id,
            shotType: shot.camera_shot_type,
            autoFramePortrait: false,
            camOverride: endCam,
            tabletopProps: shot.tabletop_props_end || shot.tabletop_props || null,
            floorPropPreset: shot.floor_prop_preset || null,
            mediumTableCloseup: isMediumTableCloseup,
            mediumConsoleCloseup: Boolean(shot.medium_console_closeup),
            macroPawVaseEdge: Boolean(shot.macro_paw_vase_edge),
            cushionUnderConsole: Boolean(shot.cushion_under_console),
            doorCrackLight: rz.includes("door_crack"),
            subgroupCamMode: shot.subgroup_cam_mode || (shot.subgroup_shot ? "AUTO" : ""),
            rawAction: shot.raw_action_detail || "",
          }
        );
        const endRel = `guides_3d/${shotId}_end_guide.png`;
        await page.screenshot({ path: path.join(epDir, endRel) });

        let prevX = -1;
        for (const ch of shot.characters_left_to_right) {
          const bStart = startRes.projected[ch.id];
          const bEnd = endRes.projected[ch.id];
          if (startRes.healedPositions?.[ch.id]) {
            ch.healed_pos_3d = startRes.healedPositions[ch.id];
          }
          ch.projected_head_bbox_start = bStart;
          ch.projected_head_bbox_end = bEnd;
          ch.projected_body_height_pct_start = startRes.projectedBody?.[ch.id]?.body_height_pct;
          ch.projected_body_height_pct_end = endRes.projectedBody?.[ch.id]?.body_height_pct;

          if (ch.mouth_state === "speaking" && bStart.visibility_ratio < 0.6) {
            warnings.push(
              `[${shotId}] Speaker ${ch.handle_pascal} visibility_ratio=${bStart.visibility_ratio} (< 0.60 occluded)`
            );
          }
          if (bStart.screen_center_x < prevX - 0.02) {
            warnings.push(
              `[${shotId}] Left-to-Right order violated at ${ch.handle_pascal} (screen_x=${bStart.screen_center_x} < ${prevX})`
            );
          }
          prevX = bStart.screen_center_x;
        }

        shot.artifacts = {
          ...shot.artifacts,
          guide_start_png: startRel,
          guide_end_png: endRel,
        };

        const lbl = shot.characters_left_to_right
          .map((c) => `${c.canonical_code || c.id.replace("char_", "").toUpperCase()}:${c.projected_body_height_pct_start}%`)
          .join(" ");
        const endLbl = shot.characters_left_to_right
          .map((c) => `${c.canonical_code || c.id.replace("char_", "").toUpperCase()}:${c.projected_body_height_pct_end}%`)
          .join(" ");
        previewResults[idx] = {
          shotId,
          mode: shot.combo_3d_mode,
          startRel,
          endRel,
          label: lbl,
          endLabel: endLbl,
        };
      }
    }

    await Promise.all(pages.map((p) => workerLoop(p)));

    const thumbs = !cli.only || cli.withThumbs ? (sb.thumbnail_variants || []) : [];
    await Promise.all(
      thumbs.map(async (tv, i) => {
        const p = pages[i % pages.length];
        const focusChar = rosterMap[tv.focus_character_id]
          ? [{ id: tv.focus_character_id, dummy_hex: "#FF007F", active_pos_3d: [0.0, 0.0, -0.8] }]
          : [];
        await p.evaluate(
          (payload) => window.renderShotScene(payload),
          {
            width,
            height,
            roomSpec,
            characters: focusChar,
            rosterMap,
            standeeManifest,
            propsDelta: deltaData.persistent_props || [],
            cameraSpec: tv.camera_3d,
            renderMode: effectiveMode,
            isNight: false,
            showCeladonVase: true,
            autoFramePortrait: true,
            camOverride: null,
          }
        );
        const thumbGuideRel = `guides_3d/thumb_${tv.variant_id}_guide.png`;
        await p.screenshot({ path: path.join(epDir, thumbGuideRel) });
      })
    );

    if (cli.previewSheet) {
      await buildPreviewContactSheet(
        browser,
        epDir,
        previewResults.filter(Boolean),
        path.join(guidesDir, "preview_3d_combo_ab.png")
      );
    }

    fs.writeFileSync(sbPath, JSON.stringify(sb, null, 2), "utf8");

    const statePath = path.join(epDir, ".harness", "pipeline_state.json");
    if (fs.existsSync(statePath) && !cli.only) {
      for (const s of sb.shots) {
        await updatePipelineGate(statePath, s.shot_id);
      }
      await updatePipelineGate(statePath, null, "BLOCKOUT_3D_READY");
    }

    const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
    console.log(
      `✔ Stage 2 BLOCKOUT_3D_READY (${effectiveMode}): Rendered ${targetShots.length * 2} shot guides + ${thumbs.length} thumbnail guides across ${pages.length} tabs in ${elapsed}s | [3D-SANITY] grounded=${totalGrounded}, boosted=${totalBoosted}, anti_occluded=${totalAntiOccluded}`
    );
    if (warnings.length > 0) {
      console.warn("⚠ Spatial Advisories:\n  " + warnings.join("\n  "));
    }
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error("✘ render_3d_layout.mjs failed:", err);
  process.exit(1);
});
