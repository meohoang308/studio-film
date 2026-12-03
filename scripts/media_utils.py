"""
Shared utilities for multi-series configuration loading, thread-safe state updates,
world SHA-256 hash verification, and portable FFmpeg binary resolution on Windows.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(WORKSPACE_ROOT / ".env")

_STATE_LOCK = threading.Lock()


def load_studio_config(series_slug: Optional[str] = None) -> Dict[str, Any]:
    """Load global config/studio.config.json merged with series/<slug>/series.config.json."""
    cfg_path = WORKSPACE_ROOT / "config" / "studio.config.json"
    with cfg_path.open("r", encoding="utf-8") as f:
        studio_cfg = json.load(f)

    env_series = os.getenv("STUDIO_ACTIVE_SERIES")
    active = series_slug or env_series or studio_cfg.get("active_series", "dai-chien-chung-cu")
    studio_cfg["active_series"] = active

    series_cfg_path = get_series_dir(active) / "series.config.json"
    if series_cfg_path.exists():
        with series_cfg_path.open("r", encoding="utf-8") as f:
            series_cfg = json.load(f)
        # Merge provider overrides if specified at series level
        if "providers_override" in series_cfg:
            for domain, override_obj in series_cfg["providers_override"].items():
                if domain in studio_cfg.get("providers", {}) and isinstance(override_obj, dict):
                    studio_cfg["providers"][domain].update(override_obj)
        studio_cfg["series_meta"] = series_cfg

    return studio_cfg


def get_series_dir(series_slug: str) -> Path:
    return WORKSPACE_ROOT / "series" / series_slug


def get_episode_dir(series_slug: str, episode_id: str) -> Path:
    return get_series_dir(series_slug) / "episodes" / episode_id


def get_ffmpeg_bin() -> str:
    """Return system ffmpeg if on PATH, otherwise portable imageio-ffmpeg binary."""
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def compute_world_lock_hash(series_slug: str) -> str:
    """Compute canonical SHA-256 over series 3D room spec and character height/voice roster."""
    sdir = get_series_dir(series_slug)
    hasher = hashlib.sha256()
    for rel in [
        Path("assets/world_3d/apartment_unit_spec.json"),
        Path("assets/characters/character_roster.json"),
    ]:
        target = sdir / rel
        if target.exists():
            # Canonical JSON serialization so whitespace edits don't break lock
            data = json.loads(target.read_text(encoding="utf-8"))
            canonical = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
            hasher.update(canonical)
    return hasher.hexdigest()


def verify_world_lock(series_slug: str) -> str:
    sdir = get_series_dir(series_slug)
    lock_path = sdir / ".harness" / "lock.json"
    current_hash = compute_world_lock_hash(series_slug)
    if lock_path.exists():
        lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
        expected = lock_data.get("world_lock_sha256")
        if expected and expected != current_hash:
            raise RuntimeError(
                f"[WORLD LOCK VIOLATION] Series '{series_slug}' 3D world/character spec drifted "
                f"(expected {expected[:12]}..., got {current_hash[:12]}...). "
                f"Revert unauthorized edits or run: uv run python scripts/studio_ctl.py lock-world --series {series_slug}"
            )
    return current_hash


def load_or_init_pipeline_state(series_slug: str, episode_id: str, shot_ids: list[str]) -> Dict[str, Any]:
    ep_dir = get_episode_dir(series_slug, episode_id)
    harness_dir = ep_dir / ".harness"
    harness_dir.mkdir(parents=True, exist_ok=True)
    state_path = harness_dir / "pipeline_state.json"

    world_hash = verify_world_lock(series_slug)
    now_iso = datetime.now(timezone.utc).isoformat()

    with _STATE_LOCK:
        if state_path.exists():
            state = json.loads(state_path.read_text(encoding="utf-8"))
        else:
            state = {
                "series_slug": series_slug,
                "episode_id": episode_id,
                "world_lock_sha256": world_hash,
                "episode_gates_passed": [],
                "shots": {},
            }

        state["world_lock_sha256"] = world_hash
        for sid in shot_ids:
            if sid not in state["shots"]:
                state["shots"][sid] = {
                    "shot_id": sid,
                    "status": "PENDING",
                    "qc_retries": 0,
                    "passed_gates": [],
                    "last_error": None,
                    "updated_at": now_iso,
                }
        state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        return state


def update_pipeline_gate(
    series_slug: str,
    episode_id: str,
    *,
    episode_gate: Optional[str] = None,
    shot_id: Optional[str] = None,
    shot_gate: Optional[str] = None,
    new_status: Optional[str] = None,
    error_msg: Optional[str] = None,
    increment_retry: bool = False,
) -> None:
    """Thread-safe atomic gate stamper for concurrent shot workers."""
    state_path = get_episode_dir(series_slug, episode_id) / ".harness" / "pipeline_state.json"
    now_iso = datetime.now(timezone.utc).isoformat()

    with _STATE_LOCK:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if episode_gate and episode_gate not in state["episode_gates_passed"]:
            state["episode_gates_passed"].append(episode_gate)

        if shot_id:
            rec = state["shots"].setdefault(
                shot_id,
                {
                    "shot_id": shot_id,
                    "status": "PENDING",
                    "qc_retries": 0,
                    "passed_gates": [],
                    "last_error": None,
                    "updated_at": now_iso,
                },
            )
            if shot_gate and shot_gate not in rec["passed_gates"]:
                rec["passed_gates"].append(shot_gate)
            if new_status:
                rec["status"] = new_status
            if increment_retry:
                rec["qc_retries"] = int(rec.get("qc_retries", 0)) + 1
            rec["last_error"] = error_msg
            rec["updated_at"] = now_iso

        tmp_path = state_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp_path.replace(state_path)
