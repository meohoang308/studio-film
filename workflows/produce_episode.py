"""
Zero-LLM-Token Antigravity Workflow Orchestrator (`workflows/produce_episode.py`).

Run via Antigravity's `run_workflow` tool:
  run_workflow(
      ScriptPath="e:/CK/studio-film/workflows/produce_episode.py",
      Args={"episode": "ep01a_khach_que_bam_chuong_802", "grid_mode": "hybrid", "dry_run": False},
  )

IMPORTANT (Zero-Token Improvement #4):
  Instead of spawning 6 redundant LLM `await agent(...)` subagents just to shell out
  deterministic CLI commands, this workflow delegates directly to `scripts/run_episode_pipeline.py`
  phase-by-phase inside the workflow Python process — consuming **0 LLM coordination tokens**
  while still surfacing clean phase cards and logs in the Workflow UI!
"""

import subprocess

series = args.get("series", None)
episode = args.get("episode", "ep01_chiec_dep_to_ong")
provider = args.get("provider", None)
grid_mode = args.get("grid_mode", "auto")
flow_orchestrator = args.get("flow_orchestrator", "auto-reroll-04d")
workers = args.get("workers", None)
max_retries = args.get("max_retries", 2)
skip_pro_draft = bool(args.get("skip_pro_draft", False))
skip_master_qc = bool(args.get("skip_master_qc", False))
upscale_4k = bool(args.get("upscale_4k", False))
dry_run = bool(args.get("dry_run", False))
from_stage = args.get("from_stage", None)
to_stage = args.get("to_stage", None)

STAGE_GROUPS = [
    ("1. Story, Pre-Vis & 3D Blockout", "story", "blockout"),
    ("2. Clay Prompts, Hybrid 2x2 Grid & Macro Export", "prompts", "director-grid"),
    ("3. Phase 1 Hybrid 2x2 Keyframes & 04d Auto-Reroll", "keyframes", "keyframes"),
    ("4. Phase 2 Videos (Pro-Draft -> Ultra-Final / Local Hybrid)", "video-draft", "video-final"),
    ("5. Acoustic Scoring, Remotion NLE & -14 LUFS Master", "audio", "master"),
]

ALL_STAGES = [
    "story",
    "previs",
    "blockout",
    "prompts",
    "director-grid",
    "keyframes",
    "video-draft",
    "video-final",
    "audio",
    "nle",
    "master",
]

start_bound = ALL_STAGES.index(from_stage) if from_stage in ALL_STAGES else 0
end_bound = ALL_STAGES.index(to_stage) if to_stage in ALL_STAGES else len(ALL_STAGES) - 1


def _run_pipeline_slice(g_from: str, g_to: str) -> str:
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/run_episode_pipeline.py",
        "--episode",
        str(episode),
        "--grid-mode",
        str(grid_mode),
        "--flow-orchestrator",
        str(flow_orchestrator),
        "--max-retries",
        str(max_retries),
        "--from-stage",
        g_from,
        "--to-stage",
        g_to,
    ]
    if series:
        cmd.extend(["--series", str(series)])
    if provider:
        cmd.extend(["--provider", str(provider)])
    if workers is not None:
        cmd.extend(["--workers", str(workers)])
    if skip_pro_draft:
        cmd.append("--skip-pro-draft")
    if skip_master_qc:
        cmd.append("--skip-master-qc")
    if upscale_4k:
        cmd.append("--upscale-4k")
    if dry_run:
        cmd.append("--dry-run")

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0:
        raise RuntimeError(
            f"Pipeline slice {g_from}..{g_to} failed (exit={proc.returncode}):\nSTDOUT:\n{out}\nSTDERR:\n{err}"
        )
    return out


summary_lines = []
for label, g_start, g_end in STAGE_GROUPS:
    i0 = max(start_bound, ALL_STAGES.index(g_start))
    i1 = min(end_bound, ALL_STAGES.index(g_end))
    if i0 > i1:
        continue
    eff_from, eff_to = ALL_STAGES[i0], ALL_STAGES[i1]
    phase(label)
    res_text = _run_pipeline_slice(eff_from, eff_to)
    log(f"✔ {label} ({eff_from}..{eff_to}) completed [0 LLM tokens]")
    if res_text:
        summary_lines.append(res_text)

print("\n".join(summary_lines[-2:]) if summary_lines else "✔ Zero-LLM-Token workflow completed.")
