#!/usr/bin/env node
/**
 * Native Antigravity PreToolUse Gatekeeper Hook.
 * Hard-blocks expensive Veo 3.1 video rendering or final YouTube mastering
 * if upstream deterministic Verification Gates have not passed in pipeline_state.json.
 */
import fs from "node:fs";
import path from "node:path";

async function readStdin() {
  const chunks = [];
  for await (const chunk of process.stdin) {
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}

function allow() {
  process.stdout.write(JSON.stringify({ decision: "allow" }));
  process.exit(0);
}

function deny(reason) {
  process.stdout.write(JSON.stringify({ decision: "deny", reason }));
  process.exit(0);
}

try {
  const raw = await readStdin();
  if (!raw.trim()) allow();

  const payload = JSON.parse(raw);
  const cmd = payload?.toolCall?.args?.CommandLine || "";
  const workspaceRoot = payload?.cwd || path.resolve(process.cwd(), "..");

  const isVeoStage =
    (cmd.includes("flow_driver.py") && cmd.includes("--stage veo")) ||
    cmd.includes("flow scene ");
  const isFinalMasterStage =
    cmd.includes("render_episode_nle.mjs") && cmd.includes("--mode production-master");

  if (!isVeoStage && !isFinalMasterStage) {
    allow();
  }

  // Extract --series and --episode if present, else read active_series from studio.config.json
  const configPath = path.join(workspaceRoot, "config", "studio.config.json");
  let seriesSlug = "dai-chien-chung-cu";
  if (fs.existsSync(configPath)) {
    const cfg = JSON.parse(fs.readFileSync(configPath, "utf8"));
    seriesSlug = cfg.active_series || seriesSlug;
  }
  const seriesMatch = cmd.match(/--series\s+([a-z0-9_-]+)/i);
  if (seriesMatch) seriesSlug = seriesMatch[1];

  const epMatch = cmd.match(/--episode\s+([a-z0-9_-]+)/i);
  if (!epMatch) allow();
  const episodeId = epMatch[1];

  const statePath = path.join(
    workspaceRoot,
    "series",
    seriesSlug,
    "episodes",
    episodeId,
    ".harness",
    "pipeline_state.json"
  );

  if (!fs.existsSync(statePath)) {
    deny(
      `[HARNESS GATE BLOCKED] Missing pipeline_state.json at ${statePath}. Run Gate 1 & Gate 2 audits first.`
    );
  }

  const state = JSON.parse(fs.readFileSync(statePath, "utf8"));
  const epGates = new Set(state.episode_gates_passed || []);

  if (!epGates.has("STORY_AUDIT_PASS") || !epGates.has("DRAMATURGY_AUDIT_PASS")) {
    deny(
      `[HARNESS GATE BLOCKED] Episode '${episodeId}' has not passed both STORY_AUDIT_PASS and DRAMATURGY_AUDIT_PASS.`
    );
  }

  const shots = Object.values(state.shots || {});
  if (isVeoStage) {
    const unverified = shots.filter(
      (s) => !(s.passed_gates || []).includes("KEYFRAME_QC_PASS")
    );
    if (unverified.length > 0) {
      deny(
        `[HARNESS GATE BLOCKED] Cannot invoke Veo 3.1 video generation: ${unverified.length} shot(s) lack KEYFRAME_QC_PASS (${unverified
          .map((s) => s.shot_id)
          .join(", ")}). Run verify_continuity_gate.py --mode keyframe first.`
      );
    }
  }

  if (isFinalMasterStage) {
    const unfinished = shots.filter(
      (s) => !(s.passed_gates || []).includes("VIDEO_QC_PASS")
    );
    if (unfinished.length > 0) {
      deny(
        `[HARNESS GATE BLOCKED] Cannot run production master export: ${unfinished.length} shot(s) lack VIDEO_QC_PASS.`
      );
    }
  }

  allow();
} catch {
  // Never brick normal developer commands on unexpected parse edge cases
  allow();
}
