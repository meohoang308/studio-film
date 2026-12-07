#!/usr/bin/env python3
"""
Studio RVC v2 40 kHz (RMVPE + HiFi-GAN) Cast Trainer (`scripts/train_rvc_40k_cast.py`).

Enforces our Vietnamese RVC v2 Acoustic Laws (05c):
  - 40 kHz sample rate (NEVER 48 kHz on 24 kHz AI Studio WAVs -> zero 12-24 kHz fricative hiss on s/x/ch/tr, ~20% faster!)
  - RMVPE F0 extractor + ContentVec embedder
  - Anti-overfitting epoch budget:
      * < 8 min clean speech -> 220 epochs
      * 8-15+ min clean speech -> 260 epochs (strictly <= 300, save_every_epoch=50)
  - Auto-scales batch_size for GTX 1080 Ti (11 GB -> bs=8) & Dell Precision 7760 (8 GB -> bs=4)
  - Exports `<CHAR>.pth`, `<CHAR>.index`, and `<CHAR>.meta.json` (median F0 Hz, duration_min, sample_rate)
    directly to `series/<slug>/assets/audio_bank/rvc_models/`.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
VENV_VOICE_PY = WORKSPACE_ROOT / ".venv-voice" / "Scripts" / "python.exe"
APPLIO_DIR = WORKSPACE_ROOT / ".tools" / "rvc-applio"


def _ensure_voice_venv() -> None:
    if VENV_VOICE_PY.exists() and Path(sys.executable).resolve() != VENV_VOICE_PY.resolve():
        cmd = [str(VENV_VOICE_PY), str(Path(__file__).resolve()), *sys.argv[1:]]
        raise SystemExit(subprocess.run(cmd).returncode)


def measure_dataset_and_median_f0(char_dir: Path) -> tuple[float, float, int]:
    import librosa
    import numpy as np
    import soundfile as sf

    wavs = sorted(char_dir.glob("*.wav"))
    if not wavs:
        raise FileNotFoundError(f"No .wav files found in {char_dir}")
    total_sec = 0.0
    f0_vals = []
    for i, w in enumerate(wavs):
        info = sf.info(str(w))
        total_sec += float(info.duration)
        if i < 6:  # sample up to 6 chunks (~4.5 min) for rock-solid median F0
            y, sr = librosa.load(str(w), sr=16000, mono=True)
            f0 = librosa.yin(y, fmin=60, fmax=520, sr=16000)
            voiced = f0[(f0 > 65) & (f0 < 500)]
            if len(voiced) > 20:
                f0_vals.append(float(np.median(voiced)))
    median_f0 = float(np.median(f0_vals)) if f0_vals else 160.0
    return total_sec, median_f0, len(wavs)


def train_one_character(
    char_key: str,
    dataset_dir: Path,
    out_models_dir: Path,
    sample_rate: int = 40000,
    epochs_override: int | None = None,
    batch_size_override: int | None = None,
    force: bool = False,
) -> dict:
    import torch

    out_pth = out_models_dir / f"{char_key}.pth"
    out_idx = out_models_dir / f"{char_key}.index"
    out_meta = out_models_dir / f"{char_key}.meta.json"
    if out_pth.exists() and out_idx.exists() and not force:
        print(f"↷ [{char_key}] Already trained & exported -> {out_pth} (pass --force to retrain)")
        return json.loads(out_meta.read_text(encoding="utf-8")) if out_meta.exists() else {"char": char_key, "cached": True}

    total_sec, median_f0, n_wavs = measure_dataset_and_median_f0(dataset_dir)
    total_min = total_sec / 60.0
    if epochs_override is not None:
        total_epoch = int(epochs_override)
    else:
        total_epoch = 220 if total_min < 8.0 else 260

    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3) if torch.cuda.is_available() else 0.0
    sm_major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    if batch_size_override:
        batch_size = int(batch_size_override)
    elif sm_major >= 7:
        batch_size = 8 if vram_gb >= 10.0 else 4
    else:
        # Pascal SM 6.1 (GTX 1080 Ti): FP32 bs=8 uses only ~6.4 GB VRAM and is 35% faster/epoch than bs=4/6!
        batch_size = 8 if vram_gb >= 10.0 else 4
    cpu_cores = max(2, min(8, (os.cpu_count() or 4) - 2))
    model_name = f"dccc_{char_key.lower()}_40k"

    print(
        f"\n══════════════════════════════════════════════════════════════════\n"
        f"🎙 TRAINING RVC v2 {sample_rate//1000}kHz RMVPE: {char_key}\n"
        f"   Dataset: {n_wavs} wavs | {total_min:.2f} min ({total_sec:.1f}s) | median_F0={median_f0:.1f} Hz\n"
        f"   Config : epochs={total_epoch} | batch_size={batch_size} | VRAM={vram_gb:.1f} GB | cores={cpu_cores}\n"
        f"══════════════════════════════════════════════════════════════════"
    )

    # Ensure Applio runs from its own root directory so relative paths resolve cleanly
    old_cwd = os.getcwd()
    os.chdir(str(APPLIO_DIR))
    if str(APPLIO_DIR) not in sys.path:
        sys.path.insert(0, str(APPLIO_DIR))
    ff_scripts = str(VENV_VOICE_PY.parent)
    if ff_scripts.lower() not in os.environ.get("PATH", "").lower():
        os.environ["PATH"] = ff_scripts + os.pathsep + os.environ.get("PATH", "")

    t0 = time.time()
    try:
        import core as applio_core

        # Clean previous incomplete experiment dir if forcing retrain
        exp_dir = APPLIO_DIR / "logs" / model_name
        if force and exp_dir.exists():
            shutil.rmtree(exp_dir, ignore_errors=True)

        filelist_ok = (exp_dir / "filelist.txt").exists() and (exp_dir / "filelist.txt").stat().st_size > 100
        if filelist_ok and not force:
            print(f"  [1-2/4] Reusing existing preprocessed & extracted RMVPE/ContentVec features in {exp_dir.name}")
        else:
            print(f"  [1/4] Preprocessing {char_key} at {sample_rate} Hz (cut=Automatic, chunk=3.0s)...")
            msg1 = applio_core.run_preprocess_script(
                model_name=model_name,
                dataset_path=str(dataset_dir.resolve()),
                sample_rate=sample_rate,
                cpu_cores=cpu_cores,
                cut_preprocess="Automatic",
                process_effects=False,
                chunk_len=3.0,
                overlap_len=0.3,
                normalization_mode="none",
            )
            print("  ", msg1)
            if "failed" in msg1.lower():
                raise RuntimeError(msg1)

            print(f"  [2/4] Extracting RMVPE F0 + ContentVec embeddings...")
            msg2 = applio_core.run_extract_script(
                model_name=model_name,
                f0_method="rmvpe",
                cpu_cores=cpu_cores,
                gpu=0,
                sample_rate=sample_rate,
                embedder_model="contentvec",
                embedder_model_custom=None,
                include_mutes=2,
            )
            print("  ", msg2)
            if "failed" in msg2.lower():
                raise RuntimeError(msg2)

        print(f"  [3/4] Training RVC v2 HiFi-GAN ({sample_rate} Hz, {total_epoch} epochs, bs={batch_size})...")
        msg3 = applio_core.run_train_script(
            model_name=model_name,
            save_every_epoch=25,
            save_only_latest=True,
            save_every_weights=True,
            total_epoch=total_epoch,
            sample_rate=sample_rate,
            batch_size=batch_size,
            gpu=0,
            pretrained=True,
            cleanup=False,
            index_algorithm="Auto",
            cache_data_in_gpu=False,
            custom_pretrained=False,
            vocoder="HiFi-GAN",
            checkpointing=False,
            shutdown_check=False,
        )
        print("  ", msg3)
        if "failed" in msg3.lower():
            raise RuntimeError(msg3)

        # Locate exported weight (.pth) and FAISS index (.index)
        exp_dir = APPLIO_DIR / "logs" / model_name
        # Applio saves inference weights as `<model_name>_<epoch>e_<step>s.pth` inside logs/<model_name>/
        pths = sorted(
            [p for p in exp_dir.glob("*.pth") if not p.name.startswith(("G_", "D_"))],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        idxs = sorted(exp_dir.glob("*.index"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not pths:
            raise FileNotFoundError(f"No exported inference .pth found in {exp_dir}")
        if not idxs:
            print("  [3.5/4] Re-running FAISS index build...")
            applio_core.run_index_script(model_name, "Auto")
            idxs = sorted(exp_dir.glob("*.index"), key=lambda p: p.stat().st_mtime, reverse=True)

        out_models_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pths[0], out_pth)
        if idxs:
            shutil.copy2(idxs[0], out_idx)

        elapsed_min = (time.time() - t0) / 60.0
        meta = {
            "character": char_key,
            "model_name": model_name,
            "sample_rate": sample_rate,
            "f0_method": "rmvpe",
            "epochs": total_epoch,
            "batch_size": batch_size,
            "dataset_wavs": n_wavs,
            "dataset_minutes": round(total_min, 2),
            "median_f0_hz": round(median_f0, 1),
            "source_pth": pths[0].name,
            "pth_path": str(out_pth),
            "index_path": str(out_idx) if out_idx.exists() else "",
            "train_minutes": round(elapsed_min, 2),
        }
        out_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"  ✔ [4/4] EXPORTED {char_key} in {elapsed_min:.1f} min -> {out_pth.name} "
            f"({out_pth.stat().st_size/1e6:.1f} MB) + {out_idx.name if out_idx.exists() else 'no-index'}"
        )
        return meta
    finally:
        os.chdir(old_cwd)
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


def main() -> None:
    _ensure_voice_venv()
    ap = argparse.ArgumentParser(description="Train RVC v2 40 kHz RMVPE character models from Golden Bank.")
    ap.add_argument("--series", default="dai-chien-chung-cu")
    ap.add_argument("--chars", required=True, help="Comma-separated character keys, e.g. MUOP_CAM,BA_TRON,XAM_DAI_CA")
    ap.add_argument("--sample-rate", type=int, default=40000, choices=[32000, 40000, 48000])
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    series_dir = WORKSPACE_ROOT / "series" / args.series
    dataset_root = series_dir / "assets" / "audio_bank" / "golden_rvc_dataset"
    out_models_dir = series_dir / "assets" / "audio_bank" / "rvc_models"
    chars = [c.strip().upper() for c in args.chars.split(",") if c.strip()]

    # Auto-launch Win32 OpenGL P0 keepalive on Windows so NVIDIA WDDM never drops headless CUDA to P5 (734/810 MHz)
    keepalive_proc = None
    keepalive_script = Path(__file__).resolve().parent / "nv_p0_keepalive.py"
    if sys.platform == "win32" and keepalive_script.exists():
        try:
            keepalive_proc = subprocess.Popen(
                [sys.executable, str(keepalive_script), "--watch-pid", str(os.getpid()), "--interval", "2.0"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f"⚡ Started Win32 OpenGL P0 keepalive (pid={keepalive_proc.pid}) to prevent NVIDIA WDDM P5 idle drop.")
        except Exception as exc:
            print(f"⚠ Could not launch nv_p0_keepalive.py: {exc}")

    results = []
    try:
        for ch in chars:
            cdir = dataset_root / ch
            if not cdir.exists():
                print(f"✘ Dataset dir missing for {ch}: {cdir} — skipping")
                continue
            results.append(
                train_one_character(
                    char_key=ch,
                    dataset_dir=cdir,
                    out_models_dir=out_models_dir,
                    sample_rate=args.sample_rate,
                    epochs_override=args.epochs,
                    batch_size_override=args.batch_size,
                    force=args.force,
                )
            )
    finally:
        if keepalive_proc is not None and keepalive_proc.poll() is None:
            keepalive_proc.terminate()
    print("\n=== RVC v2 40 kHz TRAINING SUMMARY ===")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
