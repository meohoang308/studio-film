#!/usr/bin/env node
/**
 * Stage 2: Multi-Tab Parallel Headless Three.js Spatial & Prop Blockout Engine.
 * - Spawns ONE Chromium browser with a reusable Worker Tab Pool (`threejs_browser_tabs`)
 * - Builds exact Euclidean (X,Y,Z) room geometry from `apartment_unit_spec.json`
 *   (0.6m x 0.6m checkerboard floor grid, walls, kitchen island, sofa, fridge, corridor)
 * - Places persistent Hero Props (`#00FF66`) from `scene_state_delta.json`
 * - Places Left-to-Right Color-Coded Character Dummies (cylinder body + sphere head + nose cone)
 * - Performs Raycast occlusion & 2D screen-space BBox projection (`projected_head_bbox_start/end`)
 * - Also renders 3D base guides for the 3 YouTube Test & Compare Thumbnail Variants!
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
  const out = { series: null, episode: null };
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--series") out.series = args[++i];
    if (args[i] === "--episode") out.episode = args[++i];
  }
  if (!out.episode) {
    console.error("Usage: node scripts/render_3d_layout.mjs [--series <slug>] --episode <ep_id>");
    process.exit(1);
  }
  return out;
}

function startLocalThreeServer() {
  const threeModulePath = path.join(WORKSPACE_ROOT, "node_modules", "three", "build", "three.module.js");
  const threeCorePath = path.join(WORKSPACE_ROOT, "node_modules", "three", "build", "three.core.js");

  const html = `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>html, body { margin: 0; padding: 0; overflow: hidden; background: #1a1d24; }</style>
  <script type="importmap">
    {
      "imports": {
        "three": "/three.module.js"
      }
    }
  </script>
</head>
<body>
<script type="module">
import * as THREE from "three";

window.renderShotScene = function(payload) {
  const { width, height, roomSpec, characters, rosterMap, propsDelta, cameraSpec } = payload;

  if (!window._renderer) {
    window._renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    document.body.appendChild(window._renderer.domElement);
  }
  const renderer = window._renderer;
  renderer.setSize(width, height, false);
  renderer.setClearColor(0x20242c, 1.0);

  const scene = new THREE.Scene();

  // Warm + Cool studio guide lights so 3D form & floor grid read clearly for Nano Banana Pro
  const amb = new THREE.AmbientLight(0xffffff, 0.72);
  scene.add(amb);
  const warmKey = new THREE.PointLight(0xffb76b, 1.35, 16);
  warmKey.position.set(-1.8, 2.5, 0.2);
  scene.add(warmKey);
  const coolFill = new THREE.DirectionalLight(0x9ecbff, 0.85);
  coolFill.position.set(3.2, 2.4, 2.8);
  scene.add(coolFill);

  // 0.6m x 0.6m Checkerboard Floor Grid
  const rw = roomSpec.dimensions_m.width || 6.6;
  const rd = roomSpec.dimensions_m.depth || 5.4;
  const rh = roomSpec.dimensions_m.height || 2.85;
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

  const occluders = [];

  // Back & Side Walls (semi-matte neutral tones distinct from dummy RGB colors)
  const wallMat = new THREE.MeshStandardMaterial({ color: 0xe6dfd3, roughness: 0.92 });
  const backWall = new THREE.Mesh(new THREE.BoxGeometry(rw, rh, 0.12), wallMat);
  backWall.position.set(0, rh / 2, -rd / 2);
  scene.add(backWall);

  const leftWall = new THREE.Mesh(new THREE.BoxGeometry(0.12, rh, rd), wallMat);
  leftWall.position.set(-rw / 2, rh / 2, 0);
  scene.add(leftWall);

  // Room Furniture Blocks from apartment_unit_spec.json
  for (const furn of (roomSpec.furniture || [])) {
    const [sx, sy, sz] = furn.size_m;
    const [px, py, pz] = furn.pos_3d;
    const mat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(furn.color_hex || "#7d6b5d"),
      roughness: 0.85,
    });
    const box = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), mat);
    box.position.set(px, py + sy / 2, pz);
    if (furn.rotation_deg_y) {
      box.rotation.y = (furn.rotation_deg_y * Math.PI) / 180;
    }
    scene.add(box);
    occluders.push(box);
  }

  // Persistent Hero Props (#00FF66)
  for (const prop of (propsDelta || [])) {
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

  const camera = new THREE.PerspectiveCamera(cameraSpec.fov || 38, width / height, 0.08, 40);
  camera.position.set(...cameraSpec.pos);
  camera.lookAt(...cameraSpec.lookAt);
  camera.updateMatrixWorld(true);

  // Character Color-Coded Mannequins
  const charMeshes = [];
  for (const ch of characters) {
    const meta = rosterMap[ch.id] || {};
    const totalH = (meta.height_cm || 75) / 100.0;
    const headRadius = totalH * 0.155;
    const bodyHeight = totalH - headRadius * 2.0;
    const bodyRadius = totalH * 0.14;

    const group = new THREE.Group();
    const dummyColor = new THREE.Color(ch.dummy_hex);
    const cMat = new THREE.MeshStandardMaterial({
      color: dummyColor,
      roughness: 0.55,
      emissive: dummyColor,
      emissiveIntensity: 0.12,
    });

    const torso = new THREE.Mesh(
      new THREE.CylinderGeometry(bodyRadius * 0.88, bodyRadius, bodyHeight, 24),
      cMat
    );
    torso.position.y = bodyHeight / 2;
    group.add(torso);

    const head = new THREE.Mesh(new THREE.SphereGeometry(headRadius, 24, 18), cMat);
    head.position.y = bodyHeight + headRadius;
    group.add(head);

    // Nose pointer cone oriented toward camera or center conversation point
    const nose = new THREE.Mesh(
      new THREE.ConeGeometry(headRadius * 0.28, headRadius * 0.65, 12),
      new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4 })
    );
    nose.rotation.x = Math.PI / 2;
    nose.position.set(0, bodyHeight + headRadius, headRadius * 0.95);
    group.add(nose);

    const [cx, cy, cz] = ch.active_pos_3d;
    group.position.set(cx, cy, cz);
    group.lookAt(cameraSpec.pos[0], cy, cameraSpec.pos[2]);
    group.updateMatrixWorld(true);
    scene.add(group);

    charMeshes.push({ ch, head, torso, totalH, headRadius, bodyHeight });
  }

  renderer.render(scene, camera);

  // Compute 2D Head Bounding Boxes & Raycast Visibility Ratio
  const raycaster = new THREE.Raycaster();
  const projected = {};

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

    // Raycast 5 sample points around head/upper-chest to detect furniture/wall occlusion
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
  }

  return { projected };
};
</script>
</body>
</html>`;

  const server = http.createServer((req, res) => {
    if (req.url === "/three.module.js") {
      res.writeHead(200, { "Content-Type": "application/javascript" });
      fs.createReadStream(threeModulePath).pipe(res);
    } else if (req.url === "/three.core.js") {
      res.writeHead(200, { "Content-Type": "application/javascript" });
      fs.createReadStream(threeCorePath).pipe(res);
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
  const epDir = path.join(seriesDir, "episodes", cli.episode);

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

  const { server, url } = await startLocalThreeServer();
  const browser = await chromium.launch({
    headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"],
  });

  try {
    // Initialize Multi-Tab Worker Pool
    const pages = await Promise.all(
      Array.from({ length: Math.min(poolSize, sb.shots.length + 3) }, async () => {
        const p = await browser.newPage({ viewport: { width, height } });
        await p.goto(url, { waitUntil: "networkidle" });
        return p;
      })
    );

    const warnings = [];
    let cursor = 0;

    async function workerLoop(page) {
      while (cursor < sb.shots.length) {
        const idx = cursor++;
        const shot = sb.shots[idx];
        const shotId = shot.shot_id;

        // Filter persistent props active at this shot
        const activeProps = (deltaData.persistent_props || []).filter(
          (p) => !p.cleaned_at_shot || p.cleaned_at_shot > shotId
        );

        // Render START frame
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
            propsDelta: activeProps,
            cameraSpec: shot.camera_3d,
          }
        );
        const startRel = `guides_3d/${shotId}_start_guide.png`;
        await page.screenshot({ path: path.join(epDir, startRel) });

        // Render END frame (supporting slight character translation or dolly-in camera shift)
        const endCam = { ...shot.camera_3d };
        if (shot.camera_3d.camera_motion === "imperceptibly_slow_dolly_in") {
          const [cx, cy, cz] = shot.camera_3d.pos;
          const [lx, ly, lz] = shot.camera_3d.lookAt;
          endCam.pos = [
            cx + (lx - cx) * 0.12,
            cy + (ly - cy) * 0.06,
            cz + (lz - cz) * 0.12,
          ];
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
            propsDelta: activeProps,
            cameraSpec: endCam,
          }
        );
        const endRel = `guides_3d/${shotId}_end_guide.png`;
        await page.screenshot({ path: path.join(epDir, endRel) });

        // Validate Raycast Occlusion & Left-to-Right X Ordering
        let prevX = -1;
        for (const ch of shot.characters_left_to_right) {
          const bStart = startRes.projected[ch.id];
          const bEnd = endRes.projected[ch.id];
          ch.projected_head_bbox_start = bStart;
          ch.projected_head_bbox_end = bEnd;

          if (ch.mouth_state === "speaking" && bStart.visibility_ratio < 0.6) {
            warnings.push(
              `[${shotId}] Speaker ${ch.handle_pascal} visibility_ratio=${bStart.visibility_ratio} (< 0.60 occluded by furniture/wall)`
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
      }
    }

    await Promise.all(pages.map((p) => workerLoop(p)));

    // Render 3D Thumbnail Base Guides in parallel as well
    const thumbs = sb.thumbnail_variants || [];
    await Promise.all(
      thumbs.map(async (tv, i) => {
        const p = pages[i % pages.length];
        const focusChar = rosterMap[tv.focus_character_id]
          ? [
              {
                id: tv.focus_character_id,
                dummy_hex: "#FF007F",
                active_pos_3d: [0.0, 0.0, -0.8],
              },
            ]
          : [];
        await p.evaluate(
          (payload) => window.renderShotScene(payload),
          {
            width,
            height,
            roomSpec,
            characters: focusChar,
            rosterMap,
            propsDelta: deltaData.persistent_props || [],
            cameraSpec: tv.camera_3d,
          }
        );
        const thumbGuideRel = `guides_3d/thumb_${tv.variant_id}_guide.png`;
        await p.screenshot({ path: path.join(epDir, thumbGuideRel) });
      })
    );

    fs.writeFileSync(sbPath, JSON.stringify(sb, null, 2), "utf8");

    const statePath = path.join(epDir, ".harness", "pipeline_state.json");
    if (fs.existsSync(statePath)) {
      for (const s of sb.shots) {
        await updatePipelineGate(statePath, s.shot_id);
      }
      await updatePipelineGate(statePath, null, "BLOCKOUT_3D_READY");
    }

    const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
    console.log(
      `✔ Stage 2 BLOCKOUT_3D_READY: Rendered ${sb.shots.length * 2} shot guides + ${thumbs.length} thumbnail guides across ${pages.length} parallel WebGL tabs in ${elapsed}s`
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
