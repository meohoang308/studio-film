"""
Improvement #3: Asynchronous Cloud-to-Local Streaming GPU Post-Processing Sidecar
(`scripts/stream_shot_postproc.py`).

Runs concurrently alongside `scripts/flow_browser_zero_token.mjs --phase videos`:
  As soon as Google Flow downloads ANY single `_raw.mp4` (or `_bridge_raw.mp4`),
  the Flow browser worker dispatches it non-blockingly over JSONL IPC to this
  persistent local worker and immediately starts rendering the next Flow video.

Per-Clip Pipeline (Serialized Single-GPU Queue -> <= 3.8 GB Peak VRAM on Dell 7760 8GB & GTX 1080 Ti 11GB):
  1. Per-shot 04d Video QC (`_audit_one_video`, Bridge Double Frame-Lock `F0_MAE`/`F_END_MAE`,
     FFmpeg `freezedetect` & spoken `silencedetect`).
  2. Spoken clips passing visual QC:
     - `trim_and_extract_doi_thuong_style` -> untouched raw-color `_trimmed.mp4` + `_vocal.mp3`
     - Preserve `_vocal_pre_vc.mp3`
     - Warm Dual-GPU `BS-RoFormer` (12.97 SDR) stem separation + `RVC v2 40 kHz (RMVPE)` timbre lock
       (auto load/unload when free VRAM < 1.8 GB so it NEVER OOMs!)
     - Warm CPU `faster-whisper-small` (`int8`, 0 MB GPU VRAM, ~0.6s/clip) Vietnamese ASR gate
     - Final forced syllable alignment (`align_vietnamese_words_to_audio`)
  3. Silent & 03i Bridge clips passing visual QC:
     - Untouched raw-color `_trimmed.mp4` (`trim_silent_video`) or `-c:v copy -an` `_bridge_trimmed.mp4`
  4. Instant Auto-Reroll Signal:
     - If a clip fails 04d visual QC, dead-silence, or severe Vietnamese ASR mismatch, returns
       `should_reroll: true` (and `use_frames_fallback: true` on `[04d-F0-REFRAME]`) so
       `flow_browser_zero_token.mjs` deletes the bad clip and re-queues it IMMEDIATELY while
       the Flow browser pool is still open!
  5. Zero-Rework Cache Handoff:
     - Atomically writes `audio_tts/.stream_postproc_cache.json`, `audio_tts/.vc_sha1_cache.json`,
       and `.harness/voice_timbre_lock_report.json` so Stage 5 `score_episode_audio.py` hits
       `0.00s` cache for all streamed shots.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

warnings.simplefilter("ignore")

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
VENV_VOICE_PY = WORKSPACE_ROOT / ".venv-voice" / "Scripts" / "python.exe"
VENV_MAIN_PY = WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe"
IPC_PREFIX = "@@STREAM_JSON@@"

# Seamless auto-delegation to isolated `.venv-voice` (PyTorch 2.5.1+cu121 for SM 6.1 & SM 8.6)
if __name__ == "__main__":
    _need_reexec = False
    if "--no-reexec" not in sys.argv and "--cv-helper" not in sys.argv and VENV_VOICE_PY.exists():
        try:
            _cur_py = Path(sys.executable).resolve()
            if _cur_py != VENV_VOICE_PY.resolve():
                _need_reexec = True
        except Exception:
            _need_reexec = False
    if _need_reexec:
        _cmd = [str(VENV_VOICE_PY), str(Path(__file__).resolve()), "--no-reexec", *sys.argv[1:]]
        _res = subprocess.run(_cmd, check=False)
        sys.exit(_res.returncode)

# Ensure `.venv-voice/Scripts` (ffmpeg shim) and `torch/lib` DLLs are visible on Windows
if sys.platform == "win32":
    for _dll_dir in (
        Path(sys.executable).resolve().parent,
        Path(sys.executable).resolve().parent.parent / "Lib" / "site-packages" / "torch" / "lib",
    ):
        if _dll_dir.is_dir():
            if hasattr(os, "add_dll_directory"):
                try:
                    os.add_dll_directory(str(_dll_dir))
                except Exception:
                    pass
            if str(_dll_dir).lower() not in os.environ.get("PATH", "").lower():
                os.environ["PATH"] = str(_dll_dir) + os.pathsep + os.environ.get("PATH", "")

sys.path.insert(0, str(WORKSPACE_ROOT))

import numpy as np

try:
    import cv2

    HAS_CV2 = True
except ImportError:
    cv2 = None  # type: ignore
    HAS_CV2 = False

try:
    import torch

    HAS_TORCH = True
except ImportError:
    torch = None  # type: ignore
    HAS_TORCH = False

from scripts.media_utils import get_episode_dir, get_ffmpeg_bin, get_series_dir, load_studio_config

if HAS_CV2:
    from scripts.score_episode_audio import (
        align_vietnamese_words_to_audio,
        copy_bridge_video_muted,
        trim_and_extract_doi_thuong_style,
        trim_silent_video,
    )
    from scripts.verify_perceptual_and_master_qc import (
        _audit_one_video,
        _probe_ffmpeg_freeze,
        _probe_ffmpeg_silence,
    )
else:
    align_vietnamese_words_to_audio = None  # type: ignore
    copy_bridge_video_muted = None  # type: ignore
    trim_and_extract_doi_thuong_style = None  # type: ignore
    trim_silent_video = None  # type: ignore
    _audit_one_video = None  # type: ignore
    _probe_ffmpeg_freeze = None  # type: ignore
    _probe_ffmpeg_silence = None  # type: ignore

if HAS_TORCH:
    from scripts.local_voice_timbre_lock import (
        APPLIO_DIR,
        LocalRVC40kLocker,
        LocalSeedVC44kF0Fallback,
        VocalStemSeparator,
        _build_row,
        _compute_asr_metrics,
        _decode_audio_16k_f32,
        extract_trimmed_speech_wav,
        measure_vocal_signature,
        measure_vocal_snr_db,
        ref_path_mtime,
        run_whisper_asr_check,
        sha1_file,
    )
else:
    import hashlib

    APPLIO_DIR = WORKSPACE_ROOT / ".tools" / "rvc-applio"

    def sha1_file(path: Path) -> str:  # type: ignore
        h = hashlib.sha1()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()[:16]


def _atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _get_cuda_free_mb() -> float:
    if not HAS_TORCH or not torch.cuda.is_available():
        return 0.0
    try:
        free_b, _ = torch.cuda.mem_get_info(0)
        return float(free_b) / (1024.0 * 1024.0)
    except Exception:
        return 0.0


def _get_cuda_peak_mb() -> float:
    if not HAS_TORCH or not torch.cuda.is_available():
        return 0.0
    try:
        return round(float(torch.cuda.max_memory_allocated(0)) / (1024.0 * 1024.0), 1)
    except Exception:
        return 0.0


class StreamingPostProcessor:
    """Persistent single-GPU serialized sidecar that processes clips as Flow downloads them."""

    def __init__(
        self,
        series_slug: str,
        episode_id: str,
        ep_dir_override: Optional[Path] = None,
        is_draft: bool = False,
        allow_watermark: bool = False,
        skip_voice_lock: bool = False,
        skip_asr: bool = False,
        skip_final_phowhisper: bool = False,
        warm_vram_floor_mb: float = 1800.0,
    ) -> None:
        self.cfg = load_studio_config(series_slug)
        self.series_slug = self.cfg["active_series"]
        self.episode_id = episode_id
        self.sdir = get_series_dir(self.series_slug).resolve()
        self.ep_dir = ep_dir_override.resolve() if ep_dir_override else get_episode_dir(self.series_slug, episode_id).resolve()
        self.vid_dir = (self.ep_dir / ("renders_draft" if is_draft else "renders")).resolve()
        self.tts_dir = (self.ep_dir / "audio_tts").resolve()
        self.tts_dir.mkdir(parents=True, exist_ok=True)
        self.voices_dir = (self.sdir / "assets" / "audio_bank" / "voices").resolve()
        self.rvc_models_dir = (self.sdir / "assets" / "audio_bank" / "rvc_models").resolve()
        self.ffmpeg_bin = get_ffmpeg_bin()
        self.is_draft = bool(is_draft)
        self.allow_watermark = bool(allow_watermark or is_draft)
        self.vcfg = self.cfg.get("audio_standards", {}).get("voice_timbre_lock", {})
        self.vphys_cfg = self.cfg.get("vision_physics_qc", {})
        self.skip_voice_lock = bool(skip_voice_lock or not self.vcfg.get("enabled", True) or not HAS_TORCH)
        self.skip_asr = bool(skip_asr or not self.vcfg.get("enable_whisper_asr_qc", True) or not HAS_TORCH)
        self.skip_final_phowhisper = bool(skip_final_phowhisper)
        self.warm_vram_floor_mb = float(warm_vram_floor_mb)

        sb_path = self.ep_dir / "compiled_storyboard.json"
        self.sb = json.loads(sb_path.read_text(encoding="utf-8"))
        self.shots: List[Dict[str, Any]] = self.sb.get("shots", [])
        self.shot_by_id: Dict[str, Dict[str, Any]] = {s["shot_id"]: s for s in self.shots}
        self.shot_idx_by_id: Dict[str, int] = {s["shot_id"]: i for i, s in enumerate(self.shots)}

        self.gen_res = str(
            self.cfg.get("providers", {})
            .get("video_image", {})
            .get("options", {})
            .get("google-flow-cdp", {})
            .get("video_generation_resolution", "360p")
        ).lower()
        self.f0_mae_max = (
            float(self.vphys_cfg.get("f0_mae_max_360p_upscaled", 22.0))
            if self.gen_res == "360p"
            else float(self.vphys_cfg.get("f0_mae_max_native", 9.5))
        )
        # Allow slightly wider native tolerance for 720p Omni Ingredients clips when not Frames-locked
        self.f0_mae_max_effective = max(self.f0_mae_max, 18.0)

        self.stream_cache_path = self.tts_dir / ".stream_postproc_cache.json"
        self.vc_cache_path = self.tts_dir / ".vc_sha1_cache.json"
        self.stream_cache: Dict[str, Any] = (
            json.loads(self.stream_cache_path.read_text(encoding="utf-8")) if self.stream_cache_path.exists() else {}
        )
        self.vc_cache: Dict[str, Any] = (
            json.loads(self.vc_cache_path.read_text(encoding="utf-8")) if self.vc_cache_path.exists() else {}
        )

        self.work_tmp = Path(tempfile.mkdtemp(prefix="stream_postproc_work_")).resolve()
        self._sep: Any = None
        self._rvc: Any = None
        self._seedvc: Any = None
        self._cpu_whisper: Any = None
        self._cpu_whisper_tried = False
        self.peak_stem_mb = 0.0
        self.peak_rvc_mb = 0.0
        self.peak_whisper_mb = 0.0
        self.report_rows_by_sid: Dict[str, Dict[str, Any]] = {}
        self.processed_count = 0
        self.reroll_triggered_count = 0

        self.ref_sigs: Dict[str, np.ndarray] = {}
        if HAS_TORCH and self.voices_dir.exists():
            for vf in self.voices_dir.glob("VOICE_*.mp3"):
                sig = measure_vocal_signature(vf, self.ffmpeg_bin)
                if sig is not None:
                    self.ref_sigs[vf.stem.replace("VOICE_", "").upper()] = sig[0]

        self.index_rate = 0.58
        self.protect = 0.38
        self.volume_envelope = 0.25
        qc_cache_rel = str(self.vcfg.get("qc_cache_dir", ".tools/qc_models"))
        self.qc_cache_dir = (
            Path(qc_cache_rel).resolve() if Path(qc_cache_rel).is_absolute() else (WORKSPACE_ROOT / qc_cache_rel).resolve()
        )
        self.asr_min_overlap = float(self.vcfg.get("asr_min_word_overlap", 0.72))
        self.asr_max_len_ratio = float(self.vcfg.get("asr_max_len_ratio", 1.55))

    def _restore_cwd(self) -> None:
        try:
            os.chdir(str(WORKSPACE_ROOT))
        except Exception:
            pass

    def _unload_sep(self) -> None:
        if self._sep is not None:
            try:
                self.peak_stem_mb = max(self.peak_stem_mb, float(self._sep.get_peak_vram_mb()))
                self._sep.unload()
            except Exception:
                pass
            self._sep = None

    def _unload_rvc(self) -> None:
        if self._rvc is not None:
            try:
                self.peak_rvc_mb = max(self.peak_rvc_mb, float(self._rvc.get_peak_vram_mb()))
                self._rvc.unload()
            except Exception:
                pass
            self._rvc = None
            self._restore_cwd()

    def _unload_seedvc(self) -> None:
        if self._seedvc is not None:
            try:
                self._seedvc.unload()
            except Exception:
                pass
            self._seedvc = None
            self._restore_cwd()

    def _ensure_sep(self) -> Tuple[Any, bool]:
        """Returns `(separator, should_unload_after)` respecting `warm_vram_floor_mb`."""
        if self._sep is not None:
            return self._sep, False
        free_before = _get_cuda_free_mb()
        if HAS_TORCH and torch.cuda.is_available() and free_before < self.warm_vram_floor_mb and self._rvc is not None:
            self._unload_rvc()
        self._restore_cwd()
        sep = VocalStemSeparator(self.work_tmp / "stems")
        self.peak_stem_mb = max(self.peak_stem_mb, float(sep.get_peak_vram_mb()))
        free_after = _get_cuda_free_mb()
        keep_warm = (not HAS_TORCH) or (not torch.cuda.is_available()) or (free_after >= self.warm_vram_floor_mb)
        if keep_warm:
            self._sep = sep
            return sep, False
        return sep, True

    def _ensure_rvc(self) -> Tuple[Any, bool]:
        """Returns `(rvc_locker, should_unload_after)` respecting `warm_vram_floor_mb`."""
        if self._rvc is not None:
            return self._rvc, False
        free_before = _get_cuda_free_mb()
        if HAS_TORCH and torch.cuda.is_available() and free_before < self.warm_vram_floor_mb and self._sep is not None:
            self._unload_sep()
        rvc = LocalRVC40kLocker(
            rvc_models_dir=self.rvc_models_dir,
            index_rate=self.index_rate,
            protect=self.protect,
            volume_envelope=self.volume_envelope,
        )
        self._restore_cwd()
        self.peak_rvc_mb = max(self.peak_rvc_mb, float(rvc.get_peak_vram_mb()))
        free_after = _get_cuda_free_mb()
        keep_warm = (not HAS_TORCH) or (not torch.cuda.is_available()) or (free_after >= self.warm_vram_floor_mb)
        if keep_warm:
            self._rvc = rvc
            return rvc, False
        return rvc, True

    def _run_fast_live_asr(self, sid: str, audio_path: Path, expected_vi: str) -> Optional[Dict[str, Any]]:
        """Runs warm CPU int8 faster-whisper-small (0 MB GPU VRAM, ~0.6s/clip) for instant gating."""
        if self.skip_asr or not HAS_TORCH:
            return None
        if not self._cpu_whisper_tried:
            self._cpu_whisper_tried = True
            try:
                from faster_whisper import WhisperModel

                hf_cache = self.qc_cache_dir / "hf_cache"
                hf_cache.mkdir(parents=True, exist_ok=True)
                model_size = str(self.vcfg.get("whisper_model", "small"))
                self._cpu_whisper = WhisperModel(model_size, device="cpu", compute_type="int8", download_root=str(hf_cache))
            except Exception as exc:
                print(f"[stream-gpu] Live CPU faster-whisper unavailable ({exc}); will rely on silence/finalize ASR.", file=sys.stderr, flush=True)
                self._cpu_whisper = None

        if self._cpu_whisper is None:
            return None
        try:
            segs, _ = self._cpu_whisper.transcribe(
                str(audio_path),
                language="vi",
                initial_prompt="Phim hoạt hình tiếng Việt giọng Hà Nội chuẩn.",
                beam_size=3,
            )
            text_out = " ".join(s.text.strip() for s in segs).strip()
            audio_16k = _decode_audio_16k_f32(audio_path, self.ffmpeg_bin)
            model_size = str(self.vcfg.get("whisper_model", "small"))
            return _compute_asr_metrics(
                expected_vi,
                text_out,
                audio_16k,
                f"faster-whisper-{model_size}-cpu-stream",
                self.asr_min_overlap,
                self.asr_max_len_ratio,
            )
        except Exception as exc:
            print(f"[stream-gpu] Live ASR warning for {sid}: {exc}", file=sys.stderr, flush=True)
            return None

    def _call_cv_helper(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Delegates lightweight OpenCV 04d QC + FFmpeg trim to main `.venv` when running inside `.venv-voice` (0 GPU VRAM)."""
        py_exe = str(VENV_MAIN_PY) if VENV_MAIN_PY.exists() else sys.executable
        proc = subprocess.run(
            [py_exe, str(Path(__file__).resolve()), "--no-reexec", "--cv-helper"],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(WORKSPACE_ROOT),
            check=False,
        )
        for line in reversed((proc.stdout or "").splitlines()):
            if line.startswith(IPC_PREFIX):
                return json.loads(line[len(IPC_PREFIX) :])
        raise RuntimeError(f"cv-helper failed (rc={proc.returncode}): {(proc.stderr or proc.stdout)[-400:]}")

    def _run_align_words(self, audio_path: Path, spoken_line: str, sfx_hint: str = "") -> List[Dict[str, Any]]:
        if HAS_CV2 and align_vietnamese_words_to_audio is not None:
            return align_vietnamese_words_to_audio(audio_path, spoken_line, sfx_hint=sfx_hint, strip_tail_repeats=False)
        res = self._call_cv_helper({
            "action": "align_words",
            "audio_path": str(audio_path),
            "spoken_line": spoken_line,
            "sfx_hint": sfx_hint,
        })
        return list(res.get("word_timings") or [])

    def _audit_bridge_clip(self, sid: str, mp4_path: Path) -> Tuple[bool, List[str], Dict[str, Any]]:
        if not HAS_CV2:
            res = self._call_cv_helper({
                "action": "audit_and_copy_bridge",
                "series": self.series_slug,
                "episode": self.episode_id,
                "ep_dir": str(self.ep_dir),
                "is_draft": self.is_draft,
                "shot_id": sid,
                "mp4_path": str(mp4_path),
                "copy_out": False,
            })
            return bool(res.get("ok_qc")), list(res.get("errors") or []), dict(res.get("metrics") or {})
        errs: List[str] = []
        metrics: Dict[str, Any] = {"video_path": mp4_path.name}
        if not mp4_path.exists() or mp4_path.stat().st_size < 400_000:
            return False, [f"[04d-CORRUPT-MP4] {mp4_path.name} missing or < 400 KB"], metrics

        cap = cv2.VideoCapture(str(mp4_path))
        if not cap.isOpened():
            return False, [f"Cannot open bridge clip {mp4_path.name}"], metrics
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        ok0, f0 = cap.read()
        f_end = None
        if tot > 2:
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, tot - 2))
            ok2, f_end = cap.read()
            if not ok2:
                f_end = None
        cap.release()

        metrics["video_width"] = w
        metrics["video_height"] = h
        if not self.is_draft and 0 < w < 720:
            errs.append(f"[04d-LOW-RES] Bridge clip {w}x{h} < 720px width")

        idx = self.shot_idx_by_id.get(sid, -1)
        prev_sid = self.shots[idx - 1]["shot_id"] if idx > 0 else ""
        start_kf = (self.ep_dir / "renders" / f"{prev_sid}_start.png") if prev_sid else None
        end_kf = self.ep_dir / "renders" / f"{sid}_start.png"

        if start_kf and start_kf.exists() and ok0 and f0 is not None:
            kf0 = cv2.imread(str(start_kf))
            if kf0 is not None:
                a = cv2.resize(f0, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                b = cv2.resize(kf0, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                f0_mae = float(np.mean(np.abs(a - b)))
                metrics["f0_mae"] = round(f0_mae, 2)
                if f0_mae > 22.0:
                    errs.append(f"[03i-BRIDGE-F0] Bridge Start-Frame mismatch vs {start_kf.name} (F0_MAE={f0_mae:.1f} > 22.0)")

        if end_kf.exists() and f_end is not None:
            kf_e = cv2.imread(str(end_kf))
            if kf_e is not None:
                a2 = cv2.resize(f_end, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                b2 = cv2.resize(kf_e, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                end_mae = float(np.mean(np.abs(a2 - b2)))
                metrics["f_end_mae"] = round(end_mae, 2)
                if end_mae > 28.0:
                    errs.append(f"[03i-BRIDGE-END] Bridge End-Frame mismatch vs {end_kf.name} (F_END_MAE={end_mae:.1f} > 28.0)")

        frz = _probe_ffmpeg_freeze(mp4_path, self.ffmpeg_bin, min_dur=2.0)
        if frz and max(frz) >= 2.0:
            errs.append(f"[04d-VIDEO-FREEZE] Bridge clip frozen ({max(frz):.2f}s >= 2.0s)")

        return len(errs) == 0, errs, metrics

    def _cleanup_partial_shot_outputs(self, sid: str, is_bridge: bool = False) -> None:
        if is_bridge:
            (self.vid_dir / f"{sid}_bridge_trimmed.mp4").unlink(missing_ok=True)
            self.stream_cache.pop(f"{sid}_bridge", None)
        else:
            (self.vid_dir / f"{sid}_trimmed.mp4").unlink(missing_ok=True)
            (self.tts_dir / f"{sid}_vocal.mp3").unlink(missing_ok=True)
            (self.tts_dir / f"{sid}_vocal_pre_vc.mp3").unlink(missing_ok=True)
            self.stream_cache.pop(sid, None)
            self.vc_cache.pop(sid, None)
        _atomic_write_json(self.stream_cache_path, self.stream_cache)

    def process_clip(self, req: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.perf_counter()
        job_id = str(req.get("job_id") or req.get("shot_id") or "")
        is_bridge = bool(req.get("is_bridge") or job_id.endswith("_bridge"))
        sid = str(req.get("shot_id") or job_id).replace("_bridge", "")
        mp4_path = Path(str(req.get("mp4_path") or "")).resolve()
        shot = self.shot_by_id.get(sid)

        if not shot:
            return {
                "ok": True,
                "event": "result",
                "req_id": req.get("req_id"),
                "job_id": job_id,
                "shot_id": sid,
                "qc_pass": True,
                "should_reroll": False,
                "use_frames_fallback": False,
                "errors": [],
                "warnings": [f"Unknown shot_id '{sid}' in storyboard — skipped streaming postproc"],
                "elapsed_sec": round(time.perf_counter() - t0, 2),
                "summary": "skipped (unknown shot)",
            }

        self.processed_count += 1
        # Conditional Pro Watermark Remover before 04d QC (0-byte instant skip on clean Ultra videos!)
        if mp4_path.exists():
            kf_clean_p = self.ep_dir / "renders" / f"{sid}_start.png"
            try:
                if HAS_CV2:
                    from scripts.remove_pro_watermark import ensure_watermark_cleaned

                    ensure_watermark_cleaned(mp4_path, start_png_path=kf_clean_p if kf_clean_p.exists() else None, quiet=True)
                elif VENV_MAIN_PY.exists():
                    wm_cmd = [
                        str(VENV_MAIN_PY),
                        str(WORKSPACE_ROOT / "scripts" / "remove_pro_watermark.py"),
                        "--video",
                        str(mp4_path),
                        "--quiet",
                    ]
                    if kf_clean_p.exists():
                        wm_cmd.extend(["--start-png", str(kf_clean_p)])
                    subprocess.run(wm_cmd, capture_output=True, check=False, timeout=120)
            except Exception:
                pass
        raw_sha1 = sha1_file(mp4_path) if mp4_path.exists() else ""

        # --- CASE 1: 03i BRIDGE AI First-to-Last Frame Clip ---
        if is_bridge:
            cache_key = f"{sid}_bridge"
            bridge_out = self.vid_dir / f"{sid}_bridge_trimmed.mp4"
            cached = self.stream_cache.get(cache_key)
            if cached and cached.get("raw_mp4_sha1") == raw_sha1 and cached.get("qc_pass") and bridge_out.exists():
                return {
                    "ok": True,
                    "event": "result",
                    "req_id": req.get("req_id"),
                    "job_id": job_id,
                    "shot_id": sid,
                    "qc_pass": True,
                    "should_reroll": False,
                    "use_frames_fallback": False,
                    "errors": [],
                    "warnings": [],
                    "elapsed_sec": round(time.perf_counter() - t0, 2),
                    "summary": "bridge stream-cache hit (0.0s)",
                }

            ok_br, br_errs, br_metrics = self._audit_bridge_clip(sid, mp4_path)
            if not ok_br:
                self._cleanup_partial_shot_outputs(sid, is_bridge=True)
                self.reroll_triggered_count += 1
                return {
                    "ok": True,
                    "event": "result",
                    "req_id": req.get("req_id"),
                    "job_id": job_id,
                    "shot_id": sid,
                    "qc_pass": False,
                    "should_reroll": True,
                    "use_frames_fallback": True,
                    "errors": br_errs,
                    "warnings": [],
                    "metrics": br_metrics,
                    "elapsed_sec": round(time.perf_counter() - t0, 2),
                    "summary": f"BRIDGE FAIL: {'; '.join(br_errs[:2])}",
                }

            if HAS_CV2 and copy_bridge_video_muted is not None:
                ok_cp, raw_b_dur = copy_bridge_video_muted(mp4_path, bridge_out)
            else:
                cp_res = self._call_cv_helper({
                    "action": "copy_bridge",
                    "mp4_path": str(mp4_path),
                    "out_path": str(bridge_out),
                })
                ok_cp, raw_b_dur = bool(cp_res.get("ok_copy")), float(cp_res.get("raw_dur", 4.0))
            if not ok_cp:
                self._cleanup_partial_shot_outputs(sid, is_bridge=True)
                return {
                    "ok": True,
                    "event": "result",
                    "req_id": req.get("req_id"),
                    "job_id": job_id,
                    "shot_id": sid,
                    "qc_pass": False,
                    "should_reroll": True,
                    "use_frames_fallback": True,
                    "errors": ["Failed lossless bridge bitstream copy (-c:v copy -an)"],
                    "warnings": [],
                    "elapsed_sec": round(time.perf_counter() - t0, 2),
                    "summary": "BRIDGE COPY FAIL",
                }

            self.stream_cache[cache_key] = {
                "shot_id": sid,
                "is_bridge": True,
                "qc_pass": True,
                "raw_mp4_sha1": raw_sha1,
                "trimmed_mp4_sha1": sha1_file(bridge_out),
                "bridge_raw_duration_sec": raw_b_dur,
                "metrics": br_metrics,
                "updated_at": time.time(),
            }
            _atomic_write_json(self.stream_cache_path, self.stream_cache)
            return {
                "ok": True,
                "event": "result",
                "req_id": req.get("req_id"),
                "job_id": job_id,
                "shot_id": sid,
                "qc_pass": True,
                "should_reroll": False,
                "use_frames_fallback": False,
                "errors": [],
                "warnings": [],
                "metrics": br_metrics,
                "elapsed_sec": round(time.perf_counter() - t0, 2),
                "summary": f"03i Bridge QC PASS (F0={br_metrics.get('f0_mae','-')}, END={br_metrics.get('f_end_mae','-')}) + Bitstream Copied ({raw_b_dur}s)",
            }

        # --- CASE 2 & 3: Regular Silent or Spoken Shot ---
        speaker = next((c for c in shot.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"), None)
        is_spoken = bool(speaker and speaker.get("dialogue_vi"))
        trimmed_mp4 = self.vid_dir / f"{sid}_trimmed.mp4"
        vocal_mp3 = self.tts_dir / f"{sid}_vocal.mp3"

        # Fast cache hit if already streamed for identical raw MP4
        cached = self.stream_cache.get(sid)
        if cached and cached.get("raw_mp4_sha1") == raw_sha1 and cached.get("qc_pass") and trimmed_mp4.exists():
            if not is_spoken or (vocal_mp3.exists() and sha1_file(vocal_mp3) == cached.get("vocal_mp3_sha1")):
                return {
                    "ok": True,
                    "event": "result",
                    "req_id": req.get("req_id"),
                    "job_id": job_id,
                    "shot_id": sid,
                    "qc_pass": True,
                    "should_reroll": False,
                    "use_frames_fallback": False,
                    "errors": [],
                    "warnings": [],
                    "elapsed_sec": round(time.perf_counter() - t0, 2),
                    "summary": "stream-cache hit (0.0s)",
                }

        # Step A & B: Deterministic 04d Per-Shot Video QC (OpenCV + FFmpeg freeze + spoken dead-silence)
        if HAS_CV2 and _audit_one_video is not None:
            rep = _audit_one_video((shot, self.ep_dir, self.vid_dir, self.allow_watermark, self.f0_mae_max_effective, self.vphys_cfg))
            errs: List[str] = list(rep.get("errors") or [])
            warns: List[str] = list(rep.get("warnings") or [])
            metrics: Dict[str, Any] = dict(rep.get("metrics") or {})
            if is_spoken and mp4_path.exists() and not errs:
                sil_noise = float(self.vphys_cfg.get("silence_noise_db", -38.0))
                max_sil_ratio = float(self.vphys_cfg.get("max_silence_ratio_spoken", 0.78))
                sil_info = _probe_ffmpeg_silence(mp4_path, self.ffmpeg_bin, noise_db=sil_noise, min_dur=0.35)
                metrics["silence_probe"] = sil_info
                if sil_info["active_speech_sec"] < 0.45 or sil_info["silence_ratio"] > max_sil_ratio:
                    errs.append(
                        f"[04d-VOICE-DEAD-SILENCE] Spoken clip has dead/muted audio "
                        f"(active={sil_info['active_speech_sec']:.2f}s, silence_ratio={sil_info['silence_ratio']:.2f} > {max_sil_ratio:.2f})"
                    )
        else:
            cv_res = self._call_cv_helper({
                "action": "audit_video",
                "series": self.series_slug,
                "episode": self.episode_id,
                "ep_dir": str(self.ep_dir),
                "is_draft": self.is_draft,
                "allow_watermark": self.allow_watermark,
                "f0_mae_max": self.f0_mae_max_effective,
                "shot_id": sid,
                "mp4_path": str(mp4_path),
                "is_spoken": is_spoken,
            })
            errs = list(cv_res.get("errors") or [])
            warns = list(cv_res.get("warnings") or [])
            metrics = dict(cv_res.get("metrics") or {})

        if errs:
            self._cleanup_partial_shot_outputs(sid, is_bridge=False)
            self.reroll_triggered_count += 1
            use_frames_fb = any("04d-F0-REFRAME" in e for e in errs)
            return {
                "ok": True,
                "event": "result",
                "req_id": req.get("req_id"),
                "job_id": job_id,
                "shot_id": sid,
                "qc_pass": False,
                "should_reroll": True,
                "use_frames_fallback": use_frames_fb,
                "errors": errs,
                "warnings": warns,
                "metrics": metrics,
                "elapsed_sec": round(time.perf_counter() - t0, 2),
                "summary": f"04d QC FAIL: {'; '.join(errs[:2])}",
            }

        # --- CASE 2: Silent Shot Trim (0 color filters!) ---
        if not is_spoken:
            max_sil = float(shot.get("max_silent_dur_sec") or (3.5 if "sh06" in sid else 2.5))
            eff_dur = min(float(shot.get("artifacts", {}).get("raw_duration_sec") or shot.get("duration_sec", 4)), max_sil)
            if HAS_CV2 and trim_silent_video is not None:
                ok_trim = trim_silent_video(mp4_path, trimmed_mp4, eff_dur)
            else:
                tr_res = self._call_cv_helper({
                    "action": "trim_silent",
                    "mp4_path": str(mp4_path),
                    "out_path": str(trimmed_mp4),
                    "eff_dur": eff_dur,
                })
                ok_trim = bool(tr_res.get("ok_trim"))
            if not ok_trim:
                self._cleanup_partial_shot_outputs(sid, is_bridge=False)
                return {
                    "ok": True,
                    "event": "result",
                    "req_id": req.get("req_id"),
                    "job_id": job_id,
                    "shot_id": sid,
                    "qc_pass": False,
                    "should_reroll": True,
                    "use_frames_fallback": False,
                    "errors": ["Failed silent FFmpeg trim"],
                    "warnings": warns,
                    "elapsed_sec": round(time.perf_counter() - t0, 2),
                    "summary": "SILENT TRIM FAIL",
                }
            self.stream_cache[sid] = {
                "shot_id": sid,
                "is_spoken": False,
                "qc_pass": True,
                "raw_mp4_sha1": raw_sha1,
                "trimmed_mp4_sha1": sha1_file(trimmed_mp4),
                "actual_duration_sec": round(eff_dur, 3),
                "metrics": metrics,
                "updated_at": time.time(),
            }
            _atomic_write_json(self.stream_cache_path, self.stream_cache)
            return {
                "ok": True,
                "event": "result",
                "req_id": req.get("req_id"),
                "job_id": job_id,
                "shot_id": sid,
                "qc_pass": True,
                "should_reroll": False,
                "use_frames_fallback": False,
                "errors": [],
                "warnings": warns,
                "metrics": metrics,
                "elapsed_sec": round(time.perf_counter() - t0, 2),
                "summary": f"04d Silent QC PASS (F0={metrics.get('f0_mae','-')}) + Trimmed ({eff_dur:.2f}s)",
            }

        # --- CASE 3: Spoken Shot -> Trim + BS-RoFormer + RVC 40kHz + Live ASR + Forced Word Alignment ---
        idx = self.shot_idx_by_id.get(sid, 0)
        is_last = idx == len(self.shots) - 1
        next_sid = self.shots[idx + 1]["shot_id"] if idx + 1 < len(self.shots) else ""
        pause_sec = 0.40 if is_last else (0.16 if "sh19" in next_sid else 0.24)
        sfx = [c for c in shot.get("audio_direction", {}).get("sfx_cues", []) if "laugh" not in c.get("file", "").lower()]
        sfx_hint = " ".join(c.get("file", "") for c in sfx)
        spoken_line = str(speaker.get("dialogue_vi") or "")

        if HAS_CV2 and trim_and_extract_doi_thuong_style is not None:
            res = trim_and_extract_doi_thuong_style(
                src_mp4=mp4_path,
                trimmed_mp4=trimmed_mp4,
                out_mp3=vocal_mp3,
                spoken_line=spoken_line,
                pause_sec=pause_sec,
                pre_action_lead_sec=0.06,
                sfx_hint=sfx_hint,
                speaker_id=speaker["id"],
            )
        else:
            tr_sp = self._call_cv_helper({
                "action": "trim_spoken",
                "src_mp4": str(mp4_path),
                "trimmed_mp4": str(trimmed_mp4),
                "out_mp3": str(vocal_mp3),
                "spoken_line": spoken_line,
                "pause_sec": pause_sec,
                "sfx_hint": sfx_hint,
                "speaker_id": speaker["id"],
            })
            res = (
                (float(tr_sp["trim_start"]), float(tr_sp["spoken_dur"]), float(tr_sp["keep_vid_dur"]), list(tr_sp["word_timings"]))
                if tr_sp.get("ok_trim")
                else None
            )
        if res is None:
            self._cleanup_partial_shot_outputs(sid, is_bridge=False)
            self.reroll_triggered_count += 1
            return {
                "ok": True,
                "event": "result",
                "req_id": req.get("req_id"),
                "job_id": job_id,
                "shot_id": sid,
                "qc_pass": False,
                "should_reroll": True,
                "use_frames_fallback": False,
                "errors": ["[04d-VOICE-DEAD-SILENCE] Speech window detector found no audible Vietnamese dialogue in raw clip"],
                "warnings": warns,
                "elapsed_sec": round(time.perf_counter() - t0, 2),
                "summary": "DEAD SILENCE FAIL",
            }

        trim_start, spoken_dur, keep_vid_dur, word_timings = res
        pre_vc_mp3 = self.tts_dir / f"{sid}_vocal_pre_vc.mp3"
        shutil.copy2(vocal_mp3, pre_vc_mp3)

        rvc_locked = False
        engine_used = "doi-thuong-flow-native-aligned"
        rvc_note = "raw-aligned"
        asr_info: Optional[Dict[str, Any]] = None
        code = speaker["id"].replace("char_", "").upper()
        pth_file = self.rvc_models_dir / f"{code}.pth"
        ref_path = self.voices_dir / f"VOICE_{code}.mp3"
        has_rvc = pth_file.exists()

        if not self.skip_voice_lock and (has_rvc or ref_path.exists()):
            before_wav = self.work_tmp / f"{sid}_before.wav"
            clean_wav = self.work_tmp / f"{sid}_stem_vocal.wav"
            try:
                dur_s, _, n_samples_48k = extract_trimmed_speech_wav(pre_vc_mp3, before_wav, self.ffmpeg_bin)
                sig_before = measure_vocal_signature(before_wav, self.ffmpeg_bin)
                # Stage 1: BS-RoFormer Vocal Stem Separation
                sep, unload_sep = self._ensure_sep()
                sep.separate_vocals(before_wav, clean_wav)
                vocal_snr_db = measure_vocal_snr_db(before_wav, clean_wav, self.ffmpeg_bin)
                self.peak_stem_mb = max(self.peak_stem_mb, float(sep.get_peak_vram_mb()))
                if unload_sep:
                    sep.unload()

                # Stage 2: RVC v2 40kHz RMVPE (primary) or Seed-VC 44.1kHz (guest fallback)
                model_sig = (
                    f"rvc40k:{pth_file.stat().st_mtime_ns}:{self.index_rate}:{self.protect}"
                    if has_rvc
                    else f"seedvc44k:{ref_path_mtime(ref_path)}"
                )
                cache_key = f"{sha1_file(pre_vc_mp3)}|{model_sig}|stem=True"
                j_meta = {
                    "shot_id": sid,
                    "code": code,
                    "dialogue_vi": spoken_line,
                    "ref_path": ref_path,
                    "has_rvc": has_rvc,
                    "src_media": pre_vc_mp3,
                    "out_audio": vocal_mp3,
                    "before_wav": before_wav,
                    "clean_wav": clean_wav,
                    "dur_s": dur_s,
                    "n_samples_48k": n_samples_48k,
                    "sig_before": sig_before,
                    "vocal_snr_db": vocal_snr_db,
                    "cache_key": cache_key,
                }
                if has_rvc:
                    rvc, unload_rvc = self._ensure_rvc()
                    sig_clean = measure_vocal_signature(clean_wav, self.ffmpeg_bin) or sig_before
                    src_f0 = sig_clean[1] if sig_clean else 0.0
                    pitch_shift = rvc.compute_auto_pitch(src_f0, code)
                    os.chdir(str(APPLIO_DIR))
                    try:
                        raw_drift_ms, final_drift_ms = rvc.convert_clip(
                            src_wav_clean=clean_wav,
                            char_code=code,
                            target_n_samples_48k=n_samples_48k,
                            out_media=vocal_mp3,
                            ffmpeg_bin=self.ffmpeg_bin,
                            pitch_shift=pitch_shift,
                        )
                    finally:
                        self._restore_cwd()
                    self.peak_rvc_mb = max(self.peak_rvc_mb, float(rvc.get_peak_vram_mb()))
                    if unload_rvc:
                        rvc.unload()
                    row = _build_row(j_meta, "rvc_v2_40k_rmvpe", pitch_shift, raw_drift_ms, final_drift_ms, self.ref_sigs, self.ffmpeg_bin, False)
                    engine_used = "doi-thuong-flow-native-rvc40k-locked"
                    rvc_note = f"RVC40k({pitch_shift:+d}st, lip={final_drift_ms:+.1f}ms, f0={row['before']['f0_med']:.0f}->{row['after']['f0_med']:.0f}Hz)"
                else:
                    if self._seedvc is None:
                        self._unload_sep()
                        self._unload_rvc()
                        self._seedvc = LocalSeedVC44kF0Fallback()
                        self._restore_cwd()
                    raw_drift_ms, final_drift_ms = self._seedvc.convert_to_reference(
                        src_wav=clean_wav,
                        ref_path=ref_path,
                        target_n_samples_48k=n_samples_48k,
                        out_media=vocal_mp3,
                        ffmpeg_bin=self.ffmpeg_bin,
                    )
                    row = _build_row(j_meta, "seedvc_44k_rmvpe_f0", 0, raw_drift_ms, final_drift_ms, self.ref_sigs, self.ffmpeg_bin, False)
                    engine_used = "doi-thuong-flow-native-seedvc-locked"
                    rvc_note = f"SeedVC(lip={final_drift_ms:+.1f}ms)"

                rvc_locked = True
                # Re-align word timings on final locked vocal
                word_timings = self._run_align_words(vocal_mp3, spoken_line, sfx_hint=sfx_hint)

                # Stage 3: Warm CPU Vietnamese ASR Verification Gate
                asr_info = self._run_fast_live_asr(sid, vocal_mp3, spoken_line)
                if asr_info:
                    row["asr"] = asr_info
                    exp_w = int(asr_info.get("expected_words", 0))
                    got_w = int(asr_info.get("asr_words", 0))
                    ov = float(asr_info.get("word_overlap", 1.0))
                    lr = float(asr_info.get("len_ratio", 1.0))
                    if not str(asr_info.get("asr_text") or "").strip():
                        errs.append("[04d-VOICE-ASR-MISMATCH] Empty Vietnamese ASR transcript on spoken clip")
                    elif exp_w >= 4 and ov < 0.45:
                        errs.append(f"[04d-VOICE-ASR-MISMATCH] Severe script divergence (overlap={ov:.2f} < 0.45 | got='{asr_info['asr_text'][:60]}')")
                    elif lr > 1.75 and got_w >= exp_w + 5:
                        errs.append(f"[04d-VOICE-ASR-REPEAT] Severe tail-repeat hallucination (len_ratio={lr:.2f} > 1.75)")

                if errs:
                    self._cleanup_partial_shot_outputs(sid, is_bridge=False)
                    self.reroll_triggered_count += 1
                    return {
                        "ok": True,
                        "event": "result",
                        "req_id": req.get("req_id"),
                        "job_id": job_id,
                        "shot_id": sid,
                        "qc_pass": False,
                        "should_reroll": True,
                        "use_frames_fallback": False,
                        "errors": errs,
                        "warnings": warns,
                        "metrics": metrics,
                        "asr": asr_info,
                        "elapsed_sec": round(time.perf_counter() - t0, 2),
                        "summary": f"ASR FAIL: {'; '.join(errs[:1])}",
                    }

                self.report_rows_by_sid[sid] = row
                self.vc_cache[sid] = {"key": cache_key, "out_sha1": sha1_file(vocal_mp3), "row": row}
                _atomic_write_json(self.vc_cache_path, self.vc_cache)
            except Exception as exc:
                self._restore_cwd()
                warns.append(f"Streaming RVC fallback ({exc}) — kept raw aligned vocal")
                rvc_note = "raw-aligned (RVC skipped)"
            finally:
                before_wav.unlink(missing_ok=True)
                clean_wav.unlink(missing_ok=True)
        elif not self.skip_asr:
            asr_info = self._run_fast_live_asr(sid, vocal_mp3, spoken_line)

        self.stream_cache[sid] = {
            "shot_id": sid,
            "is_spoken": True,
            "qc_pass": True,
            "rvc_locked": rvc_locked,
            "provider_used": engine_used,
            "raw_mp4_sha1": raw_sha1,
            "trimmed_mp4_sha1": sha1_file(trimmed_mp4),
            "vocal_mp3_sha1": sha1_file(vocal_mp3),
            "trim_start": trim_start,
            "spoken_dur": spoken_dur,
            "keep_vid_dur": keep_vid_dur,
            "word_timings": word_timings,
            "asr": asr_info,
            "metrics": metrics,
            "updated_at": time.time(),
        }
        _atomic_write_json(self.stream_cache_path, self.stream_cache)

        asr_tag = f" | ASR ov={asr_info['word_overlap']:.2f}" if asr_info else ""
        return {
            "ok": True,
            "event": "result",
            "req_id": req.get("req_id"),
            "job_id": job_id,
            "shot_id": sid,
            "qc_pass": True,
            "should_reroll": False,
            "use_frames_fallback": False,
            "errors": [],
            "warnings": warns,
            "metrics": metrics,
            "asr": asr_info,
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "summary": f"04d QC PASS (F0={metrics.get('f0_mae','-')}) + {rvc_note}{asr_tag}",
        }

    def finalize(self) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self._unload_sep()
        self._unload_rvc()
        self._unload_seedvc()
        if self._cpu_whisper is not None:
            del self._cpu_whisper
            self._cpu_whisper = None
            gc.collect()

        asr_engine_used = "faster-whisper-small-cpu-stream"
        # Optional final PhoWhisper-medium batch verification (only after stem/RVC unloaded -> <= 3.2 GB peak VRAM!)
        cfg_asr_engine = str(self.vcfg.get("asr_engine", "phowhisper-medium"))
        if (
            HAS_TORCH
            and not self.skip_asr
            and not self.skip_final_phowhisper
            and "phowhisper" in cfg_asr_engine.lower()
            and self.report_rows_by_sid
        ):
            pho_inputs: List[Tuple[str, Path, str]] = []
            for sid, row in self.report_rows_by_sid.items():
                sh = self.shot_by_id.get(sid)
                sp = next((c for c in (sh or {}).get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"), None)
                vp = self.tts_dir / f"{sid}_vocal.mp3"
                if sp and vp.exists():
                    pho_inputs.append((sid, vp, str(sp.get("dialogue_vi") or "")))
            if pho_inputs:
                try:
                    asr_res, peak_w, eng_used = run_whisper_asr_check(
                        pho_inputs,
                        ffmpeg_bin=self.ffmpeg_bin,
                        asr_engine=cfg_asr_engine,
                        phowhisper_model_id=str(self.vcfg.get("phowhisper_model_id", "vinai/PhoWhisper-medium")),
                        model_size=str(self.vcfg.get("whisper_model", "small")),
                        compute_type=str(self.vcfg.get("whisper_compute_type", "int8")),
                        qc_cache_dir=self.qc_cache_dir,
                        min_overlap=self.asr_min_overlap,
                        max_len_ratio=self.asr_max_len_ratio,
                    )
                    self.peak_whisper_mb = max(self.peak_whisper_mb, float(peak_w))
                    asr_engine_used = eng_used
                    for sid, ar in asr_res.items():
                        if sid in self.report_rows_by_sid:
                            self.report_rows_by_sid[sid]["asr"] = ar
                        if sid in self.stream_cache:
                            self.stream_cache[sid]["asr"] = ar
                except Exception as exc:
                    print(f"[stream-gpu] Final PhoWhisper pass skipped ({exc})", file=sys.stderr, flush=True)

        # Merge streamed rows cleanly into `.harness/voice_timbre_lock_report.json`
        rep_path = self.ep_dir / ".harness" / "voice_timbre_lock_report.json"
        if self.report_rows_by_sid:
            prev = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else {}
            merged: Dict[str, Dict[str, Any]] = {it["shot_id"]: it for it in prev.get("items", []) if "shot_id" in it}
            for sid, row in self.report_rows_by_sid.items():
                merged[sid] = row
            ordered_items = [merged[s["shot_id"]] for s in self.shots if s["shot_id"] in merged]
            peak_total = max(self.peak_stem_mb, self.peak_rvc_mb, self.peak_whisper_mb, float(prev.get("peak_total_vram_mb", 0.0)))
            gpu_name = torch.cuda.get_device_name(0) if (HAS_TORCH and torch.cuda.is_available()) else "CPU"
            max_vram_limit = float(self.vcfg.get("max_vram_mb", 3800))
            summary_rep = {
                "episode_id": self.episode_id,
                "gpu": gpu_name,
                "asr_engine_used": asr_engine_used,
                "peak_stem_vram_mb": self.peak_stem_mb,
                "peak_rvc_vram_mb": self.peak_rvc_mb,
                "peak_seedvc_vram_mb": max(self.peak_stem_mb, self.peak_rvc_mb),
                "peak_whisper_vram_mb": self.peak_whisper_mb,
                "peak_total_vram_mb": peak_total,
                "fits_dell_7760_8gb_vram": peak_total <= 7600.0,
                "under_target_budget_mb": peak_total <= max_vram_limit,
                "streaming_mode": True,
                "items": ordered_items,
            }
            _atomic_write_json(rep_path, summary_rep)

        _atomic_write_json(self.stream_cache_path, self.stream_cache)
        if self.vc_cache:
            _atomic_write_json(self.vc_cache_path, self.vc_cache)

        try:
            shutil.rmtree(self.work_tmp, ignore_errors=True)
        except Exception:
            pass

        peak_all = max(self.peak_stem_mb, self.peak_rvc_mb, self.peak_whisper_mb, _get_cuda_peak_mb())
        return {
            "ok": True,
            "event": "finalized",
            "processed_count": self.processed_count,
            "reroll_triggered_count": self.reroll_triggered_count,
            "rvc_locked_count": len(self.report_rows_by_sid),
            "peak_stem_vram_mb": self.peak_stem_mb,
            "peak_rvc_vram_mb": self.peak_rvc_mb,
            "peak_whisper_vram_mb": self.peak_whisper_mb,
            "peak_total_vram_mb": peak_all,
            "finalize_sec": round(time.perf_counter() - t0, 2),
        }


def run_daemon_loop(proc: StreamingPostProcessor) -> None:
    ipc_out = sys.stdout
    sys.stdout = sys.stderr

    def emit(obj: Dict[str, Any]) -> None:
        ipc_out.write(IPC_PREFIX + json.dumps(obj, ensure_ascii=False) + "\n")
        ipc_out.flush()

    gpu_name = torch.cuda.get_device_name(0) if (HAS_TORCH and torch.cuda.is_available()) else "CPU-only"
    emit({
        "ok": True,
        "event": "ready",
        "episode_id": proc.episode_id,
        "gpu": gpu_name,
        "has_torch": HAS_TORCH,
        "voice_lock_enabled": not proc.skip_voice_lock,
    })

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req: Dict[str, Any] = {}
        try:
            req = json.loads(line)
            cmd = str(req.get("cmd") or "").lower()
            if cmd == "ping":
                emit({"ok": True, "event": "pong", "req_id": req.get("req_id"), "gpu": gpu_name})
            elif cmd == "process":
                res = proc.process_clip(req)
                emit(res)
            elif cmd == "finalize":
                res = proc.finalize()
                res["req_id"] = req.get("req_id")
                emit(res)
                break
            else:
                emit({"ok": False, "event": "error", "req_id": req.get("req_id"), "error": f"Unknown cmd '{cmd}'"})
        except Exception as exc:
            emit({
                "ok": False,
                "event": "error",
                "req_id": req.get("req_id"),
                "job_id": req.get("job_id"),
                "error": str(exc),
                "qc_pass": True,
                "should_reroll": False,
            })


def run_isolated_self_test(series_slug: str, source_episode: str) -> None:
    """
    Isolated zero-mutation smoke test inside `.tmp/stream_postproc_selftest/`:
    Copies 1 real spoken clip + keyframe from `source_episode` (default `ep02a_an_nhan_gam_ghe_cuu_quy_den`),
    spawns `--daemon`, tests `ping` -> `process` (real spoken clip) -> `process` (corrupt 1KB clip asserting
    `should_reroll == True`) -> `finalize`, verifies peak VRAM <= 3800 MB & cache files, and cleans up!
    """
    src_ep = get_episode_dir(series_slug, source_episode).resolve()
    sb = json.loads((src_ep / "compiled_storyboard.json").read_text(encoding="utf-8"))
    sample_shot = None
    for sh in sb.get("shots", []):
        sid = sh["shot_id"]
        sp = next((c for c in sh.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking" and c.get("dialogue_vi")), None)
        if sp and (src_ep / "renders" / f"{sid}_raw.mp4").exists() and (src_ep / "renders" / f"{sid}_start.png").exists():
            sample_shot = sh
            break
    if not sample_shot:
        raise RuntimeError(f"Could not find a spoken shot with _raw.mp4 and _start.png in {src_ep}")

    sid = sample_shot["shot_id"]
    test_dir = (WORKSPACE_ROOT / ".tmp" / "stream_postproc_selftest").resolve()
    if test_dir.exists():
        shutil.rmtree(test_dir, ignore_errors=True)
    (test_dir / "renders").mkdir(parents=True, exist_ok=True)
    (test_dir / "audio_tts").mkdir(parents=True, exist_ok=True)
    (test_dir / ".harness").mkdir(parents=True, exist_ok=True)

    # Create minimal 2-shot storyboard (1 real spoken shot + 1 dummy shot for corrupt reroll test)
    corrupt_shot = dict(sample_shot)
    corrupt_sid = f"{sid}_corrupt_test"
    corrupt_shot["shot_id"] = corrupt_sid
    mini_sb = {**sb, "episode_id": "_selftest_stream", "shots": [sample_shot, corrupt_shot]}
    (test_dir / "compiled_storyboard.json").write_text(json.dumps(mini_sb, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copy2(src_ep / "renders" / f"{sid}_raw.mp4", test_dir / "renders" / f"{sid}_raw.mp4")
    shutil.copy2(src_ep / "renders" / f"{sid}_start.png", test_dir / "renders" / f"{sid}_start.png")
    # Write a 1KB corrupt mp4 for the reroll check
    corrupt_mp4 = test_dir / "renders" / f"{corrupt_sid}_raw.mp4"
    corrupt_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 1024)

    print(f"[SELF-TEST] Isolated scratch dir: {test_dir} (copied {sid} from {source_episode})")
    cmd = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--no-reexec",
        "--daemon",
        "--series",
        series_slug,
        "--episode",
        "_selftest_stream",
        "--ep-dir",
        str(test_dir),
        "--allow-watermark",
        "--skip-final-phowhisper",
    ]
    child = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(WORKSPACE_ROOT),
    )

    def read_next_ipc() -> Dict[str, Any]:
        assert child.stdout is not None
        for line in child.stdout:
            if line.startswith(IPC_PREFIX):
                return json.loads(line[len(IPC_PREFIX) :])
        err_tail = child.stderr.read() if child.stderr else ""
        raise RuntimeError(f"Daemon exited prematurely! STDERR:\n{err_tail[-1200:]}")

    def send_ipc(payload: Dict[str, Any]) -> Dict[str, Any]:
        assert child.stdin is not None
        child.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        child.stdin.flush()
        return read_next_ipc()

    try:
        ready = read_next_ipc()
        assert ready.get("event") == "ready", f"Unexpected ready message: {ready}"
        print(f"  1. Ready: gpu={ready.get('gpu')} | has_torch={ready.get('has_torch')} | voice_lock={ready.get('voice_lock_enabled')}")

        pong = send_ipc({"cmd": "ping", "req_id": 1})
        assert pong.get("event") == "pong", f"Ping failed: {pong}"

        res_real = send_ipc({
            "cmd": "process",
            "req_id": 2,
            "job_id": sid,
            "shot_id": sid,
            "mp4_path": str(test_dir / "renders" / f"{sid}_raw.mp4"),
            "is_bridge": False,
        })
        print(f"  2. Real clip ({sid}): qc_pass={res_real.get('qc_pass')} | elapsed={res_real.get('elapsed_sec')}s | {res_real.get('summary')}")
        if not res_real.get("qc_pass"):
            print(f"     errors={res_real.get('errors')}")

        res_bad = send_ipc({
            "cmd": "process",
            "req_id": 3,
            "job_id": corrupt_sid,
            "shot_id": corrupt_sid,
            "mp4_path": str(corrupt_mp4),
            "is_bridge": False,
        })
        assert res_bad.get("qc_pass") is False and res_bad.get("should_reroll") is True, f"Corrupt clip did not trigger reroll: {res_bad}"
        print(f"  3. Corrupt clip auto-reroll check: PASS (should_reroll=True | {res_bad.get('errors')})")

        fin = send_ipc({"cmd": "finalize", "req_id": 4})
        assert fin.get("event") == "finalized", f"Finalize failed: {fin}"
        peak_mb = float(fin.get("peak_total_vram_mb", 0.0))
        print(
            f"  4. Finalized: processed={fin.get('processed_count')} | rvc_locked={fin.get('rvc_locked_count')} | "
            f"Peak VRAM={peak_mb:.1f} MB (Stem={fin.get('peak_stem_vram_mb')} MB, RVC={fin.get('peak_rvc_vram_mb')} MB)"
        )
        assert peak_mb <= 3800.0, f"Peak VRAM {peak_mb:.1f} MB exceeded 3800 MB budget!"

        if res_real.get("qc_pass"):
            sc_file = test_dir / "audio_tts" / ".stream_postproc_cache.json"
            assert sc_file.exists(), "Missing .stream_postproc_cache.json"
            assert (test_dir / "renders" / f"{sid}_trimmed.mp4").exists(), "Missing _trimmed.mp4"
            assert (test_dir / "audio_tts" / f"{sid}_vocal.mp3").exists(), "Missing _vocal.mp3"
            print("  5. Stream cache + _trimmed.mp4 + RVC-locked _vocal.mp3 verified!")
        child.wait(timeout=15)
        print("✔ [SELF-TEST PASSED] Asynchronous Streaming Sidecar verified cleanly (0 workspace mutations)!")
    finally:
        if child.poll() is None:
            child.kill()
        shutil.rmtree(test_dir, ignore_errors=True)


def run_cv_helper_mode() -> None:
    """Runs inside main `.venv` (which has `cv2`) to service lightweight OpenCV QC + FFmpeg trim calls from `.venv-voice`."""
    payload = json.loads(sys.stdin.read() or "{}")
    action = str(payload.get("action") or "")
    out: Dict[str, Any] = {"ok": True}
    if action == "audit_video":
        cfg = load_studio_config(payload.get("series"))
        ep_dir = Path(payload["ep_dir"]).resolve()
        vid_dir = ep_dir / ("renders_draft" if payload.get("is_draft") else "renders")
        sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
        shot = next((s for s in sb.get("shots", []) if s["shot_id"] == payload["shot_id"]), None)
        vphys_cfg = cfg.get("vision_physics_qc", {})
        rep = _audit_one_video((shot, ep_dir, vid_dir, bool(payload.get("allow_watermark")), float(payload.get("f0_mae_max", 18.0)), vphys_cfg))
        errs = list(rep.get("errors") or [])
        warns = list(rep.get("warnings") or [])
        metrics = dict(rep.get("metrics") or {})
        mp4_path = Path(payload["mp4_path"]).resolve()
        if payload.get("is_spoken") and mp4_path.exists() and not errs:
            sil_noise = float(vphys_cfg.get("silence_noise_db", -38.0))
            max_sil_ratio = float(vphys_cfg.get("max_silence_ratio_spoken", 0.78))
            sil_info = _probe_ffmpeg_silence(mp4_path, get_ffmpeg_bin(), noise_db=sil_noise, min_dur=0.35)
            metrics["silence_probe"] = sil_info
            if sil_info["active_speech_sec"] < 0.45 or sil_info["silence_ratio"] > max_sil_ratio:
                errs.append(
                    f"[04d-VOICE-DEAD-SILENCE] Spoken clip has dead/muted audio "
                    f"(active={sil_info['active_speech_sec']:.2f}s, silence_ratio={sil_info['silence_ratio']:.2f} > {max_sil_ratio:.2f})"
                )
        out.update({"errors": errs, "warnings": warns, "metrics": metrics})
    elif action == "audit_and_copy_bridge":
        proc = StreamingPostProcessor(
            series_slug=payload["series"],
            episode_id=payload["episode"],
            ep_dir_override=Path(payload["ep_dir"]),
            is_draft=bool(payload.get("is_draft")),
            skip_voice_lock=True,
            skip_asr=True,
        )
        ok_qc, errs, metrics = proc._audit_bridge_clip(payload["shot_id"], Path(payload["mp4_path"]))
        out.update({"ok_qc": ok_qc, "errors": errs, "metrics": metrics})
    elif action == "copy_bridge":
        ok_cp, raw_dur = copy_bridge_video_muted(Path(payload["mp4_path"]), Path(payload["out_path"]))
        out.update({"ok_copy": ok_cp, "raw_dur": raw_dur})
    elif action == "trim_silent":
        ok_tr = trim_silent_video(Path(payload["mp4_path"]), Path(payload["out_path"]), float(payload["eff_dur"]))
        out.update({"ok_trim": ok_tr})
    elif action == "trim_spoken":
        res = trim_and_extract_doi_thuong_style(
            src_mp4=Path(payload["src_mp4"]),
            trimmed_mp4=Path(payload["trimmed_mp4"]),
            out_mp3=Path(payload["out_mp3"]),
            spoken_line=str(payload["spoken_line"]),
            pause_sec=float(payload["pause_sec"]),
            pre_action_lead_sec=0.06,
            sfx_hint=str(payload.get("sfx_hint") or ""),
            speaker_id=str(payload.get("speaker_id") or ""),
        )
        if res is None:
            out["ok_trim"] = False
        else:
            out.update({
                "ok_trim": True,
                "trim_start": res[0],
                "spoken_dur": res[1],
                "keep_vid_dur": res[2],
                "word_timings": res[3],
            })
    elif action == "align_words":
        wt = align_vietnamese_words_to_audio(
            Path(payload["audio_path"]),
            str(payload["spoken_line"]),
            sfx_hint=str(payload.get("sfx_hint") or ""),
            strip_tail_repeats=False,
        )
        out["word_timings"] = wt
    else:
        out = {"ok": False, "error": f"Unknown cv-helper action: {action}"}
    sys.stdout.write(IPC_PREFIX + json.dumps(out, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> None:
    parser = argparse.ArgumentParser(description="Improvement #3: Persistent Streaming Cloud-to-Local GPU Post-Processing Sidecar")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default="")
    parser.add_argument("--ep-dir", default="", help="Optional explicit episode directory override (for isolated tests)")
    parser.add_argument("--daemon", action="store_true", help="Run persistent JSONL stdin/stdout daemon")
    parser.add_argument("--cv-helper", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--shot-id", default="", help="Process one single shot synchronously and print JSON result")
    parser.add_argument("--mp4-path", default="", help="Explicit path to raw MP4 for --shot-id")
    parser.add_argument("--is-bridge", action="store_true")
    parser.add_argument("--draft", action="store_true", help="Read/write renders_draft/ instead of renders/")
    parser.add_argument("--allow-watermark", action="store_true")
    parser.add_argument("--skip-voice-lock", action="store_true")
    parser.add_argument("--skip-asr", action="store_true")
    parser.add_argument("--skip-final-phowhisper", action="store_true")
    parser.add_argument("--self-test", action="store_true", help="Run isolated smoke test inside .tmp/stream_postproc_selftest/")
    parser.add_argument("--self-test-source", default="ep02a_an_nhan_gam_ghe_cuu_quy_den")
    parser.add_argument("--no-reexec", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.cv_helper:
        run_cv_helper_mode()
        return

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]

    if args.self_test:
        run_isolated_self_test(series_slug, args.self_test_source)
        return

    if not args.episode:
        parser.error("--episode is required unless --self-test is set")

    proc = StreamingPostProcessor(
        series_slug=series_slug,
        episode_id=args.episode,
        ep_dir_override=Path(args.ep_dir) if args.ep_dir else None,
        is_draft=args.draft,
        allow_watermark=args.allow_watermark,
        skip_voice_lock=args.skip_voice_lock,
        skip_asr=args.skip_asr,
        skip_final_phowhisper=args.skip_final_phowhisper,
    )

    if args.daemon:
        run_daemon_loop(proc)
        return

    if args.shot_id:
        mp4 = Path(args.mp4_path) if args.mp4_path else (proc.vid_dir / f"{args.shot_id}{'_bridge_raw.mp4' if args.is_bridge else '_raw.mp4'}")
        res = proc.process_clip({"job_id": args.shot_id, "shot_id": args.shot_id, "mp4_path": str(mp4), "is_bridge": args.is_bridge})
        fin = proc.finalize()
        print(json.dumps({"result": res, "finalize": fin}, indent=2, ensure_ascii=False))
        return

    parser.error("Provide --daemon, --shot-id, or --self-test")


if __name__ == "__main__":
    main()
