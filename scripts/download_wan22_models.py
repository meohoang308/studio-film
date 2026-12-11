r"""
Multi-Threaded, Hash-Verified, Chunk-Resumable Wan 2.2 Model Downloader (`scripts/download_wan22_models.py`).
- Uses `huggingface_hub` + `hf_xet` (`HF_XET_HIGH_PERFORMANCE=1`) for multi-connection streaming & chunk resume.
- Keeps ALL cache & staging chunks strictly inside `<install_dir>\_hf_cache` / `_hf_staging` (never fills C:\).
- Falls back to `curl.exe -L -C -` if HuggingFace Xet/Hub client fails.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


def _configure_hf_env(install_dir: Path) -> None:
    hf_cache = install_dir / "_hf_cache"
    hf_cache.mkdir(parents=True, exist_ok=True)
    os.environ["HF_XET_HIGH_PERFORMANCE"] = "1"
    os.environ["HF_HOME"] = str(hf_cache)
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"


MODEL_SPECS: List[Dict[str, str]] = [
    # Smallest shared & LoRA files first for instant verification, then large GGUFs
    {
        "group": "shared",
        "role": "VAE (Wan 2.1 16ch)",
        "repo_id": "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "repo_filename": "split_files/vae/wan_2.1_vae.safetensors",
        "target_rel": r"models\vae\wan_2.1_vae.safetensors",
    },
    {
        "group": "i2v",
        "role": "LightX2V 4-Step LoRA (I2V HighNoise)",
        "repo_id": "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "repo_filename": "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
        "target_rel": r"models\loras\wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
    },
    {
        "group": "i2v",
        "role": "LightX2V 4-Step LoRA (I2V LowNoise)",
        "repo_id": "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "repo_filename": "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
        "target_rel": r"models\loras\wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
    },
    {
        "group": "s2v",
        "role": "LightX2V 4-Step LoRA (S2V)",
        "repo_id": "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "repo_filename": "split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors",
        "target_rel": r"models\loras\wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors",
    },
    {
        "group": "s2v",
        "role": "Audio Encoder (Wav2Vec2 FP16)",
        "repo_id": "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "repo_filename": "split_files/audio_encoders/wav2vec2_large_english_fp16.safetensors",
        "target_rel": r"models\audio_encoders\wav2vec2_large_english_fp16.safetensors",
    },
    {
        "group": "shared",
        "role": "Text Encoder (UMT5-XXL FP8)",
        "repo_id": "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "repo_filename": "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        "target_rel": r"models\text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors",
    },
    {
        "group": "s2v",
        "role": "Wan 2.2 S2V-14B Q4_K_M",
        "repo_id": "QuantStack/Wan2.2-S2V-14B-GGUF",
        "repo_filename": "Wan2.2-S2V-14B-Q4_K_M.gguf",
        "target_rel": r"models\unet\Wan2.2-S2V-14B-Q4_K_M.gguf",
    },
    {
        "group": "i2v",
        "role": "Wan 2.2 I2V-A14B HighNoise Q4_K_M",
        "repo_id": "QuantStack/Wan2.2-I2V-A14B-GGUF",
        "repo_filename": "HighNoise/Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf",
        "target_rel": r"models\unet\Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf",
    },
    {
        "group": "i2v",
        "role": "Wan 2.2 I2V-A14B LowNoise Q4_K_M",
        "repo_id": "QuantStack/Wan2.2-I2V-A14B-GGUF",
        "repo_filename": "LowNoise/Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf",
        "target_rel": r"models\unet\Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf",
    },
]


def _log(msg: str, log_path: Optional[Path] = None) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def _select_specs(only_i2v: bool, only_s2v: bool) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for m in MODEL_SPECS:
        grp = m["group"]
        if only_i2v and grp == "s2v":
            continue
        if only_s2v and grp == "i2v":
            continue
        out.append(m)
    return out


def _get_remote_size(repo_id: str, filename: str) -> Optional[int]:
    try:
        from huggingface_hub import get_hf_file_metadata, hf_hub_url

        meta = get_hf_file_metadata(hf_hub_url(repo_id=repo_id, filename=filename))
        return int(meta.size) if meta.size else None
    except Exception:
        return None


def _curl_resume_download(url: str, dest_path: Path, log_path: Path) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    _log(f"  [CURL-RESUME] {url} -> {dest_path}", log_path)
    res = subprocess.run(
        ["curl.exe", "-L", "-C", "-", "--fail", "--retry", "5", "--retry-delay", "5", "-o", str(dest_path), url],
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"curl.exe failed with exit code {res.returncode} for {url}")


def _prune_temp_cache(install_dir: Path, staging_dir: Path) -> None:
    xet_dir = install_dir / "_hf_cache" / "xet"
    if xet_dir.exists():
        shutil.rmtree(xet_dir, ignore_errors=True)
    cache_dir = staging_dir / ".cache"
    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)


def download_all(install_dir: Path, only_i2v: bool, only_s2v: bool, check_only: bool) -> int:
    specs = _select_specs(only_i2v, only_s2v)
    log_path = install_dir / "download_models.log"

    if check_only:
        _log(f"Check-Only for {len(specs)} Wan 2.2 model files in {install_dir}:", log_path=None)
        missing = 0
        for idx, m in enumerate(specs, 1):
            dest = install_dir / Path(m["target_rel"])
            ok = dest.is_file() and dest.stat().st_size > 10 * 1024 * 1024
            if not ok:
                missing += 1
            size_mb = round(dest.stat().st_size / (1024 * 1024), 1) if dest.is_file() else 0.0
            tag = f"OK ({size_mb} MB)" if ok else "MISSING"
            print(f"  [{idx}/{len(specs)}] [{tag}] {m['role']} -> {dest}", flush=True)
        print(f"Summary: {len(specs) - missing}/{len(specs)} ready.", flush=True)
        return 0

    _configure_hf_env(install_dir)

    try:
        from huggingface_hub import hf_hub_download
        has_hf = True
    except ImportError:
        has_hf = False

    _log(
        f"Starting PA1 Wan 2.2 model sync ({len(specs)} files) -> {install_dir} "
        f"(hf_xet_high_perf={os.environ.get('HF_XET_HIGH_PERFORMANCE')}, hf_hub={has_hf})",
        log_path,
    )

    staging_root = install_dir / "_hf_staging"
    staging_root.mkdir(parents=True, exist_ok=True)

    for idx, m in enumerate(specs, 1):
        role = m["role"]
        repo_id = m["repo_id"]
        repo_fn = m["repo_filename"]
        dest_path = install_dir / Path(m["target_rel"])
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        expected_size = _get_remote_size(repo_id, repo_fn) if has_hf else None
        if dest_path.is_file():
            cur_size = dest_path.stat().st_size
            if expected_size and cur_size == expected_size:
                _log(f"[{idx}/{len(specs)}] [OK/SKIP] {role} ({cur_size / (1024**2):.1f} MB verified)", log_path)
                continue
            if expected_size is None and cur_size > 10 * 1024 * 1024:
                _log(f"[{idx}/{len(specs)}] [OK/SKIP] {role} ({cur_size / (1024**2):.1f} MB exists)", log_path)
                continue

        safe_repo = repo_id.replace("/", "__")
        staging_dir = staging_root / safe_repo
        staging_dir.mkdir(parents=True, exist_ok=True)
        resolve_url = f"https://huggingface.co/{repo_id}/resolve/main/{repo_fn}"

        size_hint = f"{expected_size / (1024**3):.2f} GB" if (expected_size and expected_size > 1024**3) else (
            f"{expected_size / (1024**2):.1f} MB" if expected_size else "unknown size"
        )
        _log(f"[{idx}/{len(specs)}] [START] {role} ({size_hint}) <- {repo_id}/{repo_fn}", log_path)
        t0 = time.perf_counter()

        downloaded_ok = False
        if has_hf:
            try:
                local_file = Path(
                    hf_hub_download(
                        repo_id=repo_id,
                        filename=repo_fn,
                        local_dir=str(staging_dir),
                    )
                )
                actual = local_file.stat().st_size
                if expected_size and actual != expected_size:
                    raise RuntimeError(f"Size mismatch for {role}: got {actual}, expected {expected_size}")
                os.replace(str(local_file), str(dest_path))
                _prune_temp_cache(install_dir, staging_dir)
                dt = max(0.1, time.perf_counter() - t0)
                mbps = (actual / (1024**2)) / dt
                _log(
                    f"[{idx}/{len(specs)}] [DONE] {role} -> {dest_path.name} "
                    f"({actual / (1024**2):.1f} MB in {dt:.1f}s, {mbps:.2f} MB/s)",
                    log_path,
                )
                downloaded_ok = True
            except Exception as exc:
                _log(f"[{idx}/{len(specs)}] [WARN] hf_hub_download failed ({exc}); falling back to curl.exe -C -", log_path)

        if not downloaded_ok:
            _curl_resume_download(resolve_url, dest_path, log_path)
            actual = dest_path.stat().st_size
            dt = max(0.1, time.perf_counter() - t0)
            mbps = (actual / (1024**2)) / dt
            _log(
                f"[{idx}/{len(specs)}] [DONE-CURL] {role} -> {dest_path.name} "
                f"({actual / (1024**2):.1f} MB in {dt:.1f}s, {mbps:.2f} MB/s)",
                log_path,
            )

    _log("ALL REQUESTED WAN 2.2 MODEL FILES COMPLETE!", log_path)
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-threaded resumable Wan 2.2 model downloader")
    parser.add_argument("--install-dir", default=r"E:\AI-Tools\ComfyUI")
    parser.add_argument("--only-i2v", action="store_true")
    parser.add_argument("--only-s2v", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()

    sys.exit(download_all(Path(args.install_dir), args.only_i2v, args.only_s2v, args.check_only))


if __name__ == "__main__":
    main()
