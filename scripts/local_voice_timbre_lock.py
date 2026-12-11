"""
Skill 05c: Studio Local Voice Architecture (`scripts/local_voice_timbre_lock.py`)
Pipeline:
  Google Flow Native (48 kHz lip-synced acting)
    -> Stage 1: BS-RoFormer (12.97 SDR) Vocal Stem Separation (strips room rumble / Foley / echo)
    -> Stage 2: Auto-F0 Median Pitch Alignment (fixes cross-gender Flow drifts automatically)
    -> Stage 3: Trained RVC v2 40 kHz (RMVPE + HiFi-GAN + FAISS Index, ~0.3s/clip, ~1.4 GB VRAM)
       [Fallback: Seed-VC 44.1 kHz RMVPE-F0 when a guest character has no trained .pth yet]
    -> Stage 4: Exact 0.0ms Sample-Count Lip-Sync Lock + 48 kHz -14.5 LUFS Broadcast Master
    -> Stage 5: faster-whisper Vietnamese ASR Verification (sequential -> <= 3.8 GB Peak VRAM!)

Dual-GPU Compatible (<= 3.8 GB Peak VRAM, $0 API):
- Desktop: NVIDIA GTX 1080 Ti (11 GB VRAM, Pascal SM 6.1, CUDA 12.1 + PyTorch 2.5.1+cu121)
- Laptop:  Dell Precision 7760 (8 GB VRAM, Ampere SM 8.6)
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import re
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
SEED_VC_DIR = WORKSPACE_ROOT / ".tools" / "seed-vc"
APPLIO_DIR = WORKSPACE_ROOT / ".tools" / "rvc-applio"
SEP_MODELS_DIR = WORKSPACE_ROOT / ".tools" / "audio_separator_models"
VENV_VOICE_PY = WORKSPACE_ROOT / ".venv-voice" / "Scripts" / "python.exe"

# Seamless auto-delegation if launched from PyTorch-free main .venv
if __name__ == "__main__":
    try:
        import torch  # noqa: F401
    except ImportError:
        if VENV_VOICE_PY.exists():
            res = subprocess.run([str(VENV_VOICE_PY), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
            sys.exit(res.returncode)
        raise SystemExit(
            f"[05c] PyTorch not found in {sys.executable} and isolated .venv-voice missing at {VENV_VOICE_PY}"
        )

# Ensure .venv-voice Scripts (ffmpeg.exe shim) and torch\lib DLLs are on PATH for audio-separator, Applio & faster-whisper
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

import numpy as np
import scipy.fftpack
import torch
import torchaudio
import yaml

sys.path.insert(0, str(WORKSPACE_ROOT))
from scripts.media_utils import get_episode_dir, get_ffmpeg_bin, get_series_dir, load_studio_config


# ---------------------------------------------------------------------------
# Fast 16 kHz MFCC + F0 Helpers
# ---------------------------------------------------------------------------
def measure_vocal_signature(audio_path: Path, ffmpeg_bin: str) -> Optional[Tuple[np.ndarray, float, float, float]]:
    """Returns `(mfcc_12_median, f0_med, f0_1st_half, f0_2nd_half)` on 16kHz mono PCM."""
    proc = subprocess.run(
        [ffmpeg_bin, "-y", "-hide_banner", "-v", "error", "-t", "15", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0 or len(proc.stdout) < 512 * 4 * 4:
        return None
    y = np.frombuffer(proc.stdout, dtype=np.float32)
    sr = 16000
    fl, hop = 512, 160
    if len(y) < fl * 4:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(y, fl)[::hop]
    rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    thr = max(float(np.percentile(rms, 60)) * 0.45, 0.015)
    act_idx = np.where(rms > thr)[0]
    if len(act_idx) < 5:
        act_idx = np.arange(len(frames))
    act = frames[act_idx]
    spec = np.abs(np.fft.rfft(act * np.hanning(fl), axis=1)) + 1e-9
    fmin, fmax = 80.0, 7600.0
    mels = np.linspace(2595.0 * np.log10(1.0 + fmin / 700.0), 2595.0 * np.log10(1.0 + fmax / 700.0), 26)
    hz = 700.0 * (10.0 ** (mels / 2595.0) - 1.0)
    bins = np.floor((fl + 1) * hz / sr).astype(int)
    fb = np.zeros((24, spec.shape[1]), dtype=np.float32)
    for m in range(1, 25):
        f0_b, f1_b, f2_b = bins[m - 1], bins[m], bins[m + 1]
        if f1_b > f0_b:
            fb[m - 1, f0_b:f1_b] = (np.arange(f0_b, f1_b) - f0_b) / float(f1_b - f0_b)
        if f2_b > f1_b:
            fb[m - 1, f1_b:f2_b] = (f2_b - np.arange(f1_b, f2_b)) / float(f2_b - f1_b)
    logmel = np.log(spec @ fb.T + 1e-9)
    mfcc = scipy.fftpack.dct(logmel, type=2, axis=1, norm="ortho")[:, 1:13]
    vec = np.median(mfcc, axis=0).astype(np.float32)

    def _f0_subset(indices: np.ndarray) -> float:
        f0s: List[float] = []
        min_l, max_l = int(sr / 480), int(sr / 75)
        for idx in indices[::2]:
            fr0 = frames[idx] - float(np.mean(frames[idx]))
            ac = np.correlate(fr0, fr0, mode="full")[len(fr0) - 1 :]
            if ac[0] <= 1e-9:
                continue
            seg = ac[min_l:max_l]
            if len(seg) == 0:
                continue
            pk = int(np.argmax(seg)) + min_l
            if ac[pk] / ac[0] >= 0.28:
                f0s.append(sr / float(pk))
        return float(np.median(f0s)) if f0s else 0.0

    f0_med = _f0_subset(act_idx)
    mid = max(1, len(act_idx) // 2)
    f0_1 = _f0_subset(act_idx[:mid])
    f0_2 = _f0_subset(act_idx[mid:])
    return vec, f0_med, f0_1, f0_2


def cos_sim(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def finalize_sample_locked_master(
    converted_wav: Path,
    target_n_samples_48k: int,
    out_media: Path,
    ffmpeg_bin: str,
) -> Tuple[float, float]:
    """Sample-exact 48 kHz resampling (0.0ms lip-sync drift) + broadcast -14.5 LUFS encode."""
    wav_t, sr = torchaudio.load(str(converted_wav))
    if wav_t.shape[0] > 1:
        wav_t = wav_t.mean(dim=0, keepdim=True)
    raw_dur = wav_t.shape[-1] / float(sr)
    in_dur = target_n_samples_48k / 48000.0
    raw_drift_ms = (raw_dur - in_dur) * 1000.0

    if sr != 48000:
        out_48k = torchaudio.functional.resample(wav_t.float(), sr, 48000)
    else:
        out_48k = wav_t.float()

    if out_48k.shape[-1] != target_n_samples_48k:
        if abs(out_48k.shape[-1] - target_n_samples_48k) <= 4800:
            out_48k = torch.nn.functional.interpolate(
                out_48k.unsqueeze(0), size=target_n_samples_48k, mode="linear", align_corners=False
            ).squeeze(0)
        if out_48k.shape[-1] > target_n_samples_48k:
            out_48k = out_48k[:, :target_n_samples_48k]
        elif out_48k.shape[-1] < target_n_samples_48k:
            out_48k = torch.nn.functional.pad(out_48k, (0, target_n_samples_48k - out_48k.shape[-1]))

    out_48k = torch.clamp(out_48k, -0.98, 0.98)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        torchaudio.save(str(tmp_wav), out_48k, 48000)
        out_media.parent.mkdir(parents=True, exist_ok=True)
        sp_dur = target_n_samples_48k / 48000.0
        fo_st = max(0.05, sp_dur - 0.030)
        codec_args = ["-c:a", "libmp3lame", "-b:a", "192k"] if out_media.suffix.lower() == ".mp3" else ["-c:a", "pcm_s16le"]
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-hide_banner", "-v", "error",
                "-i", str(tmp_wav),
                "-af", (
                    "highpass=f=85,"
                    "aresample=48000,"
                    "loudnorm=I=-14.5:TP=-1.0:LRA=8.0,"
                    "afade=t=in:st=0:d=0.010,"
                    f"afade=t=out:st={fo_st:.3f}:d=0.030"
                ),
                "-ar", "48000", "-ac", "1", *codec_args, str(out_media),
            ],
            check=True,
        )
    finally:
        tmp_wav.unlink(missing_ok=True)

    return round(raw_drift_ms, 1), round((out_48k.shape[-1] / 48000.0 - in_dur) * 1000.0, 2)


# ---------------------------------------------------------------------------
# Speech Island Extraction (40ms RMS window matching score_episode_audio.py)
# ---------------------------------------------------------------------------
def extract_trimmed_speech_wav(
    src_media: Path,
    out_wav: Path,
    ffmpeg_bin: str,
    pause_margin_sec: float = 0.06,
) -> Tuple[float, float, int]:
    """Extracts trimmed active speech at 48kHz mono PCM WAV -> `(speech_dur_sec, trim_start_sec, n_samples)`."""
    if src_media.suffix.lower() in (".wav", ".mp3", ".flac"):
        p = subprocess.run(
            [ffmpeg_bin, "-y", "-hide_banner", "-v", "error", "-i", str(src_media), "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
            capture_output=True,
            check=True,
        )
        y = np.frombuffer(p.stdout, dtype=np.float32)
        t_tensor = torch.from_numpy(y.copy()).unsqueeze(0)
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        torchaudio.save(str(out_wav), t_tensor, 48000)
        return round(len(y) / 48000.0, 4), 0.0, int(len(y))

    proc = subprocess.run(
        [ffmpeg_bin, "-y", "-hide_banner", "-v", "error", "-i", str(src_media), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    y16 = np.frombuffer(proc.stdout, dtype=np.float32)
    win = int(0.04 * 16000)
    rms = np.array([float(np.sqrt(np.mean(y16[i : i + win] ** 2) + 1e-12)) for i in range(0, max(1, len(y16) - win), win)])
    peak = float(np.max(rms)) if len(rms) else 0.0
    if peak > 0.015:
        act = np.where(rms > max(peak * 0.14, 0.012))[0]
    else:
        act = np.array([], dtype=np.int64)
    if len(act) > 0:
        t0 = max(0.0, float(act[0]) * 0.04 - pause_margin_sec)
        t1 = min(len(y16) / 16000.0, float(act[-1] + 1) * 0.04 + 0.18)
    else:
        t0 = 0.0
        t1 = min(6.5, len(y16) / 16000.0)
    dur = max(1.0, min(7.2, t1 - t0))
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            ffmpeg_bin, "-y", "-hide_banner", "-v", "error",
            "-ss", f"{t0:.3f}", "-i", str(src_media), "-t", f"{dur:.3f}",
            "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_f32le", str(out_wav),
        ],
        check=True,
    )
    wav_t, sr = torchaudio.load(str(out_wav))
    return round(wav_t.shape[-1] / float(sr), 4), round(t0, 3), int(wav_t.shape[-1])


# ---------------------------------------------------------------------------
# Stage 1: BS-RoFormer (12.97 SDR) Vocal Stem Separator (~1.5 GB VRAM)
# ---------------------------------------------------------------------------
class VocalStemSeparator:
    def __init__(self, work_dir: Path, model_filename: str = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"):
        from audio_separator.separator import Separator

        SEP_MODELS_DIR.mkdir(parents=True, exist_ok=True)
        self.work_dir = work_dir
        self.work_dir.mkdir(parents=True, exist_ok=True)
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        self.sep = Separator(
            model_file_dir=str(SEP_MODELS_DIR),
            output_dir=str(self.work_dir),
            output_format="WAV",
            output_single_stem="Vocals",
        )
        self.sep.load_model(model_filename=model_filename)

    def separate_vocals(self, in_wav: Path, out_vocal_wav: Path) -> Path:
        files = self.sep.separate(str(in_wav))
        if not files:
            shutil.copy2(in_wav, out_vocal_wav)
            return out_vocal_wav
        # audio-separator returns filenames relative to output_dir or absolute paths
        cand = Path(files[0])
        if not cand.is_absolute():
            cand = self.work_dir / cand
        if cand.exists():
            shutil.move(str(cand), str(out_vocal_wav))
        else:
            shutil.copy2(in_wav, out_vocal_wav)
        return out_vocal_wav

    def get_peak_vram_mb(self) -> float:
        return round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0

    def unload(self) -> None:
        del self.sep
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


# ---------------------------------------------------------------------------
# Stage 3A (PRIMARY): Trained RVC v2 40 kHz (RMVPE + HiFi-GAN, ~1.4 GB VRAM)
# ---------------------------------------------------------------------------
class LocalRVC40kLocker:
    def __init__(
        self,
        rvc_models_dir: Path,
        index_rate: float = 0.58,
        protect: float = 0.38,
        volume_envelope: float = 0.25,
    ):
        if not APPLIO_DIR.exists():
            raise RuntimeError(f"Applio RVC v2 checkout not found at {APPLIO_DIR}")
        self.prev_cwd = os.getcwd()
        os.chdir(str(APPLIO_DIR))
        if str(APPLIO_DIR) not in sys.path:
            sys.path.insert(0, str(APPLIO_DIR))
        from rvc.infer.infer import VoiceConverter

        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        self.vc = VoiceConverter()
        self.models_dir = rvc_models_dir
        self.index_rate = float(index_rate)
        self.protect = float(protect)
        self.volume_envelope = float(volume_envelope)
        self._meta_cache: Dict[str, Dict[str, Any]] = {}

    def has_model(self, char_code: str) -> bool:
        return (self.models_dir / f"{char_code.upper()}.pth").exists()

    def get_target_median_f0(self, char_code: str) -> float:
        c = char_code.upper()
        if c not in self._meta_cache:
            mp = self.models_dir / f"{c}.meta.json"
            self._meta_cache[c] = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
        return float(self._meta_cache[c].get("median_f0_hz") or 0.0)

    def compute_auto_pitch(self, src_f0_hz: float, char_code: str) -> int:
        tgt_f0 = self.get_target_median_f0(char_code)
        if src_f0_hz <= 40.0 or tgt_f0 <= 40.0:
            return 0
        raw_semi = 12.0 * math.log2(tgt_f0 / src_f0_hz)
        # Keep natural acting dynamics when already within +/-1.5 semitones of target actor!
        if abs(raw_semi) <= 1.5:
            return 0
        # Clamp safely to [-12, +12] (handles cross-gender Flow drifts like female Flow -> male MUOP_CAM!)
        return int(max(-12, min(12, round(raw_semi))))

    def convert_clip(
        self,
        src_wav_clean: Path,
        char_code: str,
        target_n_samples_48k: int,
        out_media: Path,
        ffmpeg_bin: str,
        pitch_shift: int = 0,
    ) -> Tuple[float, float]:
        c = char_code.upper()
        pth_path = (self.models_dir / f"{c}.pth").resolve()
        idx_path = (self.models_dir / f"{c}.index").resolve()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            rvc_out_wav = Path(tf.name)
        try:
            self.vc.convert_audio(
                audio_input_path=str(src_wav_clean.resolve()),
                audio_output_path=str(rvc_out_wav.resolve()),
                model_path=str(pth_path),
                index_path=str(idx_path) if idx_path.exists() else "",
                pitch=int(pitch_shift),
                f0_method="rmvpe",
                index_rate=self.index_rate if idx_path.exists() else 0.0,
                volume_envelope=self.volume_envelope,
                protect=self.protect,
                split_audio=False,
                f0_autotune=False,
                f0_autotune_strength=1.0,
                embedder_model="contentvec",
                embedder_model_custom=None,
                export_format="WAV",
                sid=0,
            )
            return finalize_sample_locked_master(rvc_out_wav, target_n_samples_48k, out_media, ffmpeg_bin)
        finally:
            rvc_out_wav.unlink(missing_ok=True)

    def get_peak_vram_mb(self) -> float:
        return round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0

    def unload(self) -> None:
        try:
            os.chdir(self.prev_cwd)
        except Exception:
            pass
        del self.vc
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


# ---------------------------------------------------------------------------
# Stage 3B (FALLBACK): Seed-VC 44.1 kHz RMVPE F0-Conditioned (~2.5 GB VRAM)
# ---------------------------------------------------------------------------
class LocalSeedVC44kF0Fallback:
    def __init__(self, diffusion_steps: int = 20, cfg_rate: float = 0.7):
        if not SEED_VC_DIR.exists():
            raise RuntimeError(f"Seed-VC checkout not found at {SEED_VC_DIR}")
        ckpt_dir = SEED_VC_DIR / "checkpoints"
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        os.environ["HF_HUB_CACHE"] = str(ckpt_dir / "hf_cache")
        os.environ["HF_HOME"] = str(ckpt_dir / "hf_cache")

        self.prev_cwd = os.getcwd()
        os.chdir(str(SEED_VC_DIR))
        if str(SEED_VC_DIR) not in sys.path:
            sys.path.insert(0, str(SEED_VC_DIR))

        from huggingface_hub import hf_hub_download
        from modules.commons import build_model, load_checkpoint, recursive_munch
        from modules.campplus.DTDNN import CAMPPlus
        from modules.bigvgan import bigvgan
        from modules.audio import mel_spectrogram
        from modules.rmvpe import RMVPE
        from transformers import AutoFeatureExtractor, WhisperModel

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.diffusion_steps = diffusion_steps
        self.cfg_rate = cfg_rate
        if self.device.type == "cuda":
            torch.cuda.reset_peak_memory_stats()

        dit_ckpt = hf_hub_download(
            repo_id="Plachta/Seed-VC",
            filename="DiT_seed_v2_uvit_whisper_base_f0_44k_bigvgan_pruned_ft_ema_v2.pth",
            cache_dir=str(ckpt_dir),
        )
        dit_cfg = hf_hub_download(
            repo_id="Plachta/Seed-VC",
            filename="config_dit_mel_seed_uvit_whisper_base_f0_44k.yml",
            cache_dir=str(ckpt_dir),
        )
        with open(dit_cfg, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        model_params = recursive_munch(config["model_params"])
        model_params.dit_type = "DiT"
        self.model = build_model(model_params, stage="DiT")
        self.sr = int(config["preprocess_params"]["sr"])  # 44100
        self.hop_length = int(config["preprocess_params"]["spect_params"]["hop_length"])
        self.model, _, _, _ = load_checkpoint(
            self.model, None, dit_ckpt, load_only_params=True, ignore_modules=[], is_distributed=False
        )
        for k in self.model:
            self.model[k].eval().to(self.device)
        self.model.cfm.estimator.setup_caches(max_batch_size=1, max_seq_length=8192)

        camp_ckpt = hf_hub_download(repo_id="funasr/campplus", filename="campplus_cn_common.bin", cache_dir=str(ckpt_dir))
        self.campplus = CAMPPlus(feat_dim=80, embedding_size=192)
        self.campplus.load_state_dict(torch.load(camp_ckpt, map_location="cpu", weights_only=True))
        self.campplus.eval().to(self.device)

        self.vocoder = bigvgan.BigVGAN.from_pretrained(model_params.vocoder.name, use_cuda_kernel=False)
        self.vocoder.remove_weight_norm()
        self.vocoder = self.vocoder.eval().to(self.device)

        w_name = model_params.speech_tokenizer.name
        w_dtype = torch.float16 if self.device.type == "cuda" else torch.float32
        self.whisper_model = WhisperModel.from_pretrained(w_name, torch_dtype=w_dtype).to(self.device)
        del self.whisper_model.decoder
        self.whisper_fe = AutoFeatureExtractor.from_pretrained(w_name)

        rmvpe_path = hf_hub_download(repo_id="lj1995/VoiceConversionWebUI", filename="rmvpe.pt", cache_dir=str(ckpt_dir))
        self.rmvpe = RMVPE(rmvpe_path, is_half=(self.device.type == "cuda"), device=self.device)

        self.mel_fn_args = {
            "n_fft": config["preprocess_params"]["spect_params"]["n_fft"],
            "win_size": config["preprocess_params"]["spect_params"]["win_length"],
            "hop_size": self.hop_length,
            "num_mels": config["preprocess_params"]["spect_params"]["n_mels"],
            "sampling_rate": self.sr,
            "fmin": config["preprocess_params"]["spect_params"].get("fmin", 0),
            "fmax": None if config["preprocess_params"]["spect_params"].get("fmax", "None") == "None" else self.sr // 2,
            "center": False,
        }
        self._mel_fn = mel_spectrogram
        self._ref_cache: Dict[str, Any] = {}

    @torch.no_grad()
    def _semantic(self, waves_16k: torch.Tensor) -> torch.Tensor:
        ori = self.whisper_fe([waves_16k.squeeze(0).cpu().numpy()], return_tensors="pt", return_attention_mask=True)
        inp = self.whisper_model._mask_input_features(ori.input_features, attention_mask=ori.attention_mask).to(self.device)
        out = self.whisper_model.encoder(inp.to(self.whisper_model.encoder.dtype), return_dict=True)
        return out.last_hidden_state.to(torch.float32)[:, : waves_16k.size(-1) // 320 + 1]

    @torch.no_grad()
    def convert_to_reference(
        self, src_wav: Path, ref_path: Path, target_n_samples_48k: int, out_media: Path, ffmpeg_bin: str
    ) -> Tuple[float, float]:
        wav_in, orig_sr = torchaudio.load(str(src_wav))
        if wav_in.shape[0] > 1:
            wav_in = wav_in.mean(dim=0, keepdim=True)
        src_sr = torchaudio.functional.resample(wav_in.to(self.device).float(), orig_sr, self.sr)
        src_16k = torchaudio.functional.resample(src_sr, self.sr, 16000)

        key = str(ref_path.resolve())
        if key not in self._ref_cache:
            proc = subprocess.run(
                [ffmpeg_bin, "-y", "-hide_banner", "-v", "error", "-i", key, "-vn", "-ac", "1", "-ar", str(self.sr), "-f", "f32le", "-"],
                capture_output=True, check=True,
            )
            ref_t = torch.tensor(np.frombuffer(proc.stdout, dtype=np.float32)[: self.sr * 15].copy()).unsqueeze(0).float().to(self.device)
            ref_16k = torchaudio.functional.resample(ref_t, self.sr, 16000)
            S_ori = self._semantic(ref_16k)
            mel2 = self._mel_fn(ref_t, **self.mel_fn_args)
            f0_ori = torch.from_numpy(self.rmvpe.infer_from_audio(ref_16k[0].cpu().numpy(), thred=0.03)).to(self.device).float()
            f0_ori_med = float(torch.median(f0_ori[f0_ori > 1])) if (f0_ori > 1).any() else 160.0
            feat2 = torchaudio.compliance.kaldi.fbank(ref_16k, num_mel_bins=80, dither=0, sample_frequency=16000)
            feat2 = feat2 - feat2.mean(dim=0, keepdim=True)
            style2 = self.campplus(feat2.unsqueeze(0))
            prompt_cond, _, _, _, _ = self.model.length_regulator(S_ori, ylens=torch.LongTensor([mel2.size(2)]).to(self.device), n_quantizers=3, f0=f0_ori.unsqueeze(0))
            self._ref_cache[key] = (mel2, style2, prompt_cond, f0_ori_med)
        mel2, style2, prompt_cond, f0_ori_med = self._ref_cache[key]

        S_alt = self._semantic(src_16k[:, : 16000 * 30])
        mel = self._mel_fn(src_sr, **self.mel_fn_args)
        f0_alt = torch.from_numpy(self.rmvpe.infer_from_audio(src_16k[0].cpu().numpy(), thred=0.03)).to(self.device).float()
        if (f0_alt > 1).any():
            f0_alt_med = float(torch.median(f0_alt[f0_alt > 1]))
            ratio = max(0.5, min(2.0, f0_ori_med / max(1.0, f0_alt_med)))
            f0_alt = torch.where(f0_alt > 1, f0_alt * ratio, f0_alt)
        cond, _, _, _, _ = self.model.length_regulator(S_alt, ylens=torch.LongTensor([mel.size(2)]).to(self.device), n_quantizers=3, f0=f0_alt.unsqueeze(0))
        cat_cond = torch.cat([prompt_cond, cond], dim=1)
        use_fp16 = self.device.type == "cuda"
        with torch.autocast(device_type=self.device.type, dtype=torch.float16 if use_fp16 else torch.float32):
            vc_tgt = self.model.cfm.inference(
                cat_cond, torch.LongTensor([cat_cond.size(1)]).to(self.device), mel2, style2, None, self.diffusion_steps, inference_cfg_rate=self.cfg_rate
            )
            vc_tgt = vc_tgt[:, :, mel2.size(-1) :]
        vc_wave = self.vocoder(vc_tgt.float()).squeeze()[None, :].cpu()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            tmp_44k = Path(tf.name)
        try:
            torchaudio.save(str(tmp_44k), vc_wave, self.sr)
            return finalize_sample_locked_master(tmp_44k, target_n_samples_48k, out_media, ffmpeg_bin)
        finally:
            tmp_44k.unlink(missing_ok=True)

    def get_peak_vram_mb(self) -> float:
        return round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if self.device.type == "cuda" else 0.0

    def unload(self) -> None:
        try:
            os.chdir(self.prev_cwd)
        except Exception:
            pass
        self._ref_cache.clear()
        del self.model, self.campplus, self.vocoder, self.whisper_model, self.rmvpe
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


# ---------------------------------------------------------------------------
# Stage 5: PhoWhisper-medium / Faster-Whisper Vietnamese ASR Quality Check
# ---------------------------------------------------------------------------
def _select_safe_torch_dtype() -> Tuple[str, torch.dtype]:
    """Dual-GPU safe dtype selector: SM>=7.0 (RTX A4000) -> fp16; SM<7.0 (GTX 1080 Ti) -> fp32; else CPU fp32."""
    if not torch.cuda.is_available():
        return "cpu", torch.float32
    major, _ = torch.cuda.get_device_capability(0)
    return ("cuda", torch.float16) if major >= 7 else ("cuda", torch.float32)


def _decode_audio_16k_f32(audio_path: Path, ffmpeg_bin: str) -> np.ndarray:
    proc = subprocess.run(
        [ffmpeg_bin, "-y", "-hide_banner", "-v", "error", "-t", "20", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0 or len(proc.stdout) < 64:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def measure_vocal_snr_db(before_wav: Path, clean_wav: Path, ffmpeg_bin: str) -> Optional[float]:
    """Measures BS-RoFormer vocal-to-residual SNR (dB) between raw trimmed audio and clean separated stem."""
    if not before_wav.exists() or not clean_wav.exists():
        return None
    y_bef = _decode_audio_16k_f32(before_wav, ffmpeg_bin)
    y_cln = _decode_audio_16k_f32(clean_wav, ffmpeg_bin)
    n = min(len(y_bef), len(y_cln))
    if n < 1600:
        return None
    v = y_cln[:n]
    noise = y_bef[:n] - v
    rms_v = float(np.sqrt(np.mean(v * v) + 1e-12))
    rms_n = float(np.sqrt(np.mean(noise * noise) + 1e-12))
    return round(20.0 * math.log10(max(rms_v, 1e-6) / max(rms_n, 1e-6)), 2)


def _compute_asr_metrics(
    expected_vi: str,
    text_out: str,
    audio_16k: np.ndarray,
    engine_name: str,
    min_overlap: float,
    max_len_ratio: float,
) -> Dict[str, Any]:
    exp_tokens = re.sub(r"[^\w\sÀ-ỹ]", " ", expected_vi.lower()).split()
    got_tokens = re.sub(r"[^\w\sÀ-ỹ]", " ", text_out.lower()).split()
    exp_set = set(exp_tokens)
    got_set = set(got_tokens)
    overlap = len(exp_set & got_set) / max(1, len(exp_set))
    len_ratio = len(got_tokens) / max(1, len(exp_tokens))

    speech_start = 0.0
    speech_end = 0.0
    if len(audio_16k) >= 320:
        hop = 160  # 10ms @ 16kHz
        n_hops = len(audio_16k) // hop
        if n_hops > 0:
            framed = audio_16k[: n_hops * hop].reshape(n_hops, hop)
            rms = np.sqrt(np.mean(framed * framed, axis=1) + 1e-12)
            thr = max(float(np.percentile(rms, 60)) * 0.4, 0.012)
            act = np.where(rms > thr)[0]
            if len(act) > 0:
                speech_start = round(float(act[0]) * 0.01, 2)
                speech_end = round(float(act[-1] + 1) * 0.01, 2)

    eff_min = 0.55 if len(exp_tokens) <= 4 else min_overlap
    warnings_list: List[str] = []
    if not text_out.strip():
        warnings_list.append("empty_asr_transcript")
    elif overlap < eff_min:
        warnings_list.append(f"low_word_overlap:{overlap:.2f}<{eff_min:.2f}")
    if len_ratio > max_len_ratio and len(got_tokens) >= len(exp_tokens) + 4:
        warnings_list.append(f"tail_repeat_hallucination:ratio={len_ratio:.2f}>{max_len_ratio:.2f}")

    return {
        "asr_engine": engine_name,
        "asr_text": text_out.strip(),
        "word_overlap": round(overlap, 2),
        "len_ratio": round(len_ratio, 2),
        "expected_words": len(exp_tokens),
        "asr_words": len(got_tokens),
        "speech_start_sec": speech_start,
        "speech_end_sec": speech_end,
        "asr_pass": len(warnings_list) == 0,
        "asr_warnings": warnings_list,
    }


def run_whisper_asr_check(
    items: List[Tuple[str, Path, str]],
    ffmpeg_bin: str = "ffmpeg",
    asr_engine: str = "phowhisper-medium",
    phowhisper_model_id: str = "vinai/PhoWhisper-medium",
    model_size: str = "small",
    compute_type: str = "int8",
    qc_cache_dir: Optional[Path] = None,
    min_overlap: float = 0.72,
    max_len_ratio: float = 1.55,
) -> Tuple[Dict[str, Dict[str, Any]], float, str]:
    hf_cache = (qc_cache_dir or (WORKSPACE_ROOT / ".tools" / "qc_models")) / "hf_cache"
    hf_cache.mkdir(parents=True, exist_ok=True)
    results: Dict[str, Dict[str, Any]] = {}

    if "phowhisper" in asr_engine.lower():
        dev, dtype = _select_safe_torch_dtype()
        processor = None
        model = None
        try:
            from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

            if dev == "cuda":
                torch.cuda.reset_peak_memory_stats()
            processor = AutoProcessor.from_pretrained(phowhisper_model_id, cache_dir=str(hf_cache))
            model = AutoModelForSpeechSeq2Seq.from_pretrained(
                phowhisper_model_id,
                torch_dtype=dtype,
                cache_dir=str(hf_cache),
            ).to(dev).eval()
            for sid, apath, expected_vi in items:
                audio_16k = _decode_audio_16k_f32(apath, ffmpeg_bin)
                if len(audio_16k) < 320:
                    results[sid] = _compute_asr_metrics(expected_vi, "", audio_16k, phowhisper_model_id, min_overlap, max_len_ratio)
                    continue
                inputs = processor(audio_16k, sampling_rate=16000, return_tensors="pt")
                feats = inputs["input_features"].to(device=dev, dtype=dtype)
                with torch.inference_mode():
                    pred_ids = model.generate(feats, max_new_tokens=160)
                text_out = processor.batch_decode(pred_ids, skip_special_tokens=True)[0].strip()
                results[sid] = _compute_asr_metrics(expected_vi, text_out, audio_16k, phowhisper_model_id, min_overlap, max_len_ratio)

            peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if dev == "cuda" else 0.0
            del model, processor
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            return results, peak_mb, phowhisper_model_id
        except Exception as exc:
            print(f"[05c] PhoWhisper unavailable/error ({exc}) — falling back to faster-whisper-{model_size}...")
            results.clear()
            del model, processor
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {}, 0.0, "unavailable"

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    else:
        compute_type = "int8"

    ckpt_cache = str(hf_cache)
    asr = None
    engine_label = f"faster-whisper-{model_size}"
    try:
        asr = WhisperModel(model_size, device=device, compute_type=compute_type, download_root=ckpt_cache)
        for sid, apath, expected_vi in items:
            segs, _ = asr.transcribe(str(apath), language="vi", initial_prompt="Phim hoạt hình tiếng Việt giọng Hà Nội chuẩn.", beam_size=5)
            text_out = " ".join(s.text.strip() for s in segs).strip()
            audio_16k = _decode_audio_16k_f32(apath, ffmpeg_bin)
            results[sid] = _compute_asr_metrics(expected_vi, text_out, audio_16k, engine_label, min_overlap, max_len_ratio)
    except Exception as exc:
        if device == "cuda":
            print(f"[05c] Whisper CUDA unavailable ({exc}) — falling back cleanly to CPU int8...")
            device = "cpu"
            results.clear()
            asr = WhisperModel(model_size, device="cpu", compute_type="int8", download_root=ckpt_cache)
            for sid, apath, expected_vi in items:
                segs, _ = asr.transcribe(str(apath), language="vi", initial_prompt="Phim hoạt hình tiếng Việt giọng Hà Nội chuẩn.", beam_size=5)
                text_out = " ".join(s.text.strip() for s in segs).strip()
                audio_16k = _decode_audio_16k_f32(apath, ffmpeg_bin)
                results[sid] = _compute_asr_metrics(expected_vi, text_out, audio_16k, f"{engine_label}-cpu", min_overlap, max_len_ratio)
        else:
            raise

    peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device == "cuda" else 0.0
    del asr
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return results, peak_mb, engine_label


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Skill 05c: Flow -> BS-RoFormer Stem -> RVC v2 40kHz RMVPE Voice Lock")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--source-dir", default="", help="Defaults to renders_draft when --demo-shots, else audio_tts *_vocal.mp3")
    parser.add_argument("--out-dir", default="", help="Output folder for locked audio (in-place audio_tts if empty)")
    parser.add_argument("--demo-shots", default="")
    parser.add_argument("--only-shots", default="")
    parser.add_argument("--index-rate", type=float, default=0.58)
    parser.add_argument("--protect", type=float, default=0.38)
    parser.add_argument("--volume-envelope", type=float, default=0.25)
    parser.add_argument("--no-stem-sep", action="store_true", help="Disable BS-RoFormer vocal stem separation")
    parser.add_argument("--force", action="store_true", help="Ignore SHA-1 conversion cache")
    parser.add_argument("--no-asr", action="store_true")
    parser.add_argument("--asr-only", action="store_true", help="Only run PhoWhisper/Whisper ASR check on existing audio_tts *_vocal.mp3 without re-converting")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    vcfg = cfg.get("audio_standards", {}).get("voice_timbre_lock", {})
    series_slug = cfg["active_series"]
    sdir = get_series_dir(series_slug)
    ep_dir = get_episode_dir(series_slug, args.episode)
    voices_dir = sdir / "assets" / "audio_bank" / "voices"
    rvc_models_dir = sdir / "assets" / "audio_bank" / "rvc_models"
    ffmpeg_bin = get_ffmpeg_bin()

    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    demo_set = {x.strip() for x in args.demo_shots.split(",") if x.strip()}
    only_set = {x.strip() for x in args.only_shots.split(",") if x.strip()}
    out_dir = Path(args.out_dir) if args.out_dir else (WORKSPACE_ROOT / ".tmp" / "rvc_demo" / args.episode if demo_set else ep_dir / "audio_tts")
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = out_dir / ".vc_sha1_cache.json"
    sha_cache: Dict[str, Any] = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}

    # Measure canonical voice reference signatures (prefer northern 3.8 auditions or VOICE_*.mp3)
    ref_sigs: Dict[str, np.ndarray] = {}
    for vf in voices_dir.glob("VOICE_*.mp3"):
        sig = measure_vocal_signature(vf, ffmpeg_bin)
        if sig is not None:
            ref_sigs[vf.stem.replace("VOICE_", "").upper()] = sig[0]

    # Collect spoken shot jobs
    jobs: List[Dict[str, Any]] = []
    for sh in sb.get("shots", []):
        sid = sh["shot_id"]
        if demo_set and sid not in demo_set:
            continue
        if only_set and sid not in only_set:
            continue
        sp = next((c for c in sh.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"), None)
        if not sp:
            continue
        code = sp["id"].replace("char_", "").upper()
        ref_path = voices_dir / f"VOICE_{code}.mp3"
        has_rvc = (rvc_models_dir / f"{code}.pth").exists()
        if not has_rvc and not ref_path.exists():
            continue
        if args.source_dir:
            src_media = Path(args.source_dir) / f"{sid}_raw.mp4"
            if not src_media.exists():
                src_media = Path(args.source_dir) / f"{sid}_vocal.mp3"
        elif demo_set:
            src_media = ep_dir / "renders_draft" / f"{sid}_raw.mp4"
        else:
            # Always prefer original pre-VC raw backup or raw video so repeated runs never double-convert!
            pre_vc = ep_dir / "audio_tts" / f"{sid}_vocal_pre_vc.mp3"
            src_media = pre_vc if pre_vc.exists() else (ep_dir / "audio_tts" / f"{sid}_vocal.mp3")
            if not src_media.exists():
                src_media = ep_dir / "renders" / f"{sid}_raw.mp4"
        if not src_media.exists():
            continue
        jobs.append({
            "shot_id": sid,
            "code": code,
            "dialogue_vi": sp.get("dialogue_vi", ""),
            "ref_path": ref_path,
            "has_rvc": has_rvc,
            "src_media": src_media,
        })

    if not jobs:
        print("[05c] No eligible spoken shots found to convert.")
        return

    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    total_vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3) if torch.cuda.is_available() else 0.0
    n_rvc = sum(1 for j in jobs if j["has_rvc"])
    n_fb = len(jobs) - n_rvc
    print(
        f"[05c] Studio Voice Pipeline on {gpu_name} ({total_vram_gb:.1f} GB VRAM) | "
        f"{len(jobs)} shot(s): RVC_40k={n_rvc}, SeedVC_44kF0={n_fb} | StemSep={'ON (BS-RoFormer)' if not args.no_stem_sep else 'OFF'}"
    )
    t0_all = time.time()
    qc_cache_rel = str(vcfg.get("qc_cache_dir", ".tools/qc_models"))
    qc_cache_dir = Path(qc_cache_rel) if Path(qc_cache_rel).is_absolute() else (WORKSPACE_ROOT / qc_cache_rel)
    asr_engine = str(vcfg.get("asr_engine", "phowhisper-medium"))
    pho_model_id = str(vcfg.get("phowhisper_model_id", "vinai/PhoWhisper-medium"))
    asr_min_overlap = float(vcfg.get("asr_min_word_overlap", 0.72))
    asr_max_len_ratio = float(vcfg.get("asr_max_len_ratio", 1.55))

    if args.asr_only:
        rep_path = ep_dir / ".harness" / "voice_timbre_lock_report.json"
        existing = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else {}
        by_sid = {it["shot_id"]: dict(it) for it in existing.get("items", []) if "shot_id" in it}
        asr_inputs_only: List[Tuple[str, Path, str]] = []
        for j in jobs:
            sid = j["shot_id"]
            ap = out_dir / f"{sid}_vocal.mp3"
            if not ap.exists():
                continue
            asr_inputs_only.append((sid, ap, j["dialogue_vi"]))
            if sid not in by_sid:
                by_sid[sid] = {"shot_id": sid, "speaker": j["code"], "locked_file": str(ap)}
        if not asr_inputs_only:
            print("[05c --asr-only] No existing audio_tts/*_vocal.mp3 files found.")
            return
        print(f"[05c --asr-only] Running {asr_engine} on {len(asr_inputs_only)} vocal clip(s) on {gpu_name}...")
        asr_res, peak_whisper_mb, engine_used = run_whisper_asr_check(
            asr_inputs_only,
            ffmpeg_bin=ffmpeg_bin,
            asr_engine=asr_engine,
            phowhisper_model_id=pho_model_id,
            model_size=str(vcfg.get("whisper_model", "small")),
            compute_type=str(vcfg.get("whisper_compute_type", "int8")),
            qc_cache_dir=qc_cache_dir,
            min_overlap=asr_min_overlap,
            max_len_ratio=asr_max_len_ratio,
        )
        for sid, ar in asr_res.items():
            if sid in by_sid:
                by_sid[sid]["asr"] = ar
            mark = "OK" if ar["asr_pass"] else "WARN"
            print(f"  {mark:4s} {sid:16s} | ov={ar['word_overlap']:.2f} | len={ar['len_ratio']:.2f}x | {ar['asr_text'][:70]}")
        ordered_items = [by_sid[s["shot_id"]] for s in sb.get("shots", []) if s["shot_id"] in by_sid]
        merged_rep = {
            **existing,
            "episode_id": args.episode,
            "gpu": gpu_name,
            "asr_engine_used": engine_used,
            "peak_whisper_vram_mb": peak_whisper_mb,
            "peak_total_vram_mb": max(float(existing.get("peak_total_vram_mb", 0.0)), peak_whisper_mb),
            "fits_dell_7760_8gb_vram": peak_whisper_mb <= 7600.0,
            "under_target_budget_mb": peak_whisper_mb <= float(vcfg.get("max_vram_mb", 3800)),
            "items": ordered_items,
        }
        rep_path.parent.mkdir(parents=True, exist_ok=True)
        rep_path.write_text(json.dumps(merged_rep, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[05c --asr-only DONE] engine={engine_used} | Peak VRAM={peak_whisper_mb:.1f} MB | elapsed={round(time.time() - t0_all, 1)}s -> {rep_path}")
        return

    report_items: List[Dict[str, Any]] = []
    asr_inputs: List[Tuple[str, Path, str]] = []
    peak_stem_mb = 0.0
    peak_rvc_mb = 0.0
    peak_seedvc_mb = 0.0

    with tempfile.TemporaryDirectory(prefix="voice_lock_work_") as tmp:
        tmp_dir = Path(tmp)

        # Phase 1: Extract active speech & check SHA-1 cache
        pending_jobs: List[Dict[str, Any]] = []
        for j in jobs:
            sid = j["shot_id"]
            code = j["code"]
            out_audio = out_dir / (f"{sid}_RVC40K_LOCKED.wav" if demo_set else f"{sid}_vocal.mp3")
            pth_file = rvc_models_dir / f"{code}.pth"
            model_sig = f"rvc40k:{pth_file.stat().st_mtime_ns}:{args.index_rate}:{args.protect}" if j["has_rvc"] else f"seedvc44k:{ref_path_mtime(j['ref_path'])}"
            cache_key = f"{sha1_file(j['src_media'])}|{model_sig}|stem={not args.no_stem_sep}"
            j["out_audio"] = out_audio
            j["cache_key"] = cache_key

            if (
                not args.force
                and not demo_set
                and out_audio.exists()
                and sha_cache.get(sid, {}).get("key") == cache_key
                and sha_cache.get(sid, {}).get("out_sha1") == sha1_file(out_audio)
            ):
                cached_row = sha_cache[sid]["row"]
                report_items.append(cached_row)
                asr_inputs.append((sid, out_audio, j["dialogue_vi"]))
                print(f"  ↷ {sid:16s} | {code:10s} | SHA-1 cache hit (0.0s)")
                continue

            before_wav = (out_dir / f"{sid}_BEFORE.wav") if demo_set else (tmp_dir / f"{sid}_before.wav")
            dur_s, trim_s, n_samples_48k = extract_trimmed_speech_wav(j["src_media"], before_wav, ffmpeg_bin)
            j["before_wav"] = before_wav
            j["dur_s"] = dur_s
            j["n_samples_48k"] = n_samples_48k
            j["sig_before"] = measure_vocal_signature(before_wav, ffmpeg_bin)
            # Preserve pre-VC original audio backup before overwriting in-place
            if not demo_set and out_audio.exists():
                bak = out_dir / f"{sid}_vocal_pre_vc.mp3"
                if not bak.exists():
                    shutil.copy2(out_audio, bak)
            pending_jobs.append(j)

        # Phase 2: Sequential BS-RoFormer Stem Separation (unload immediately after -> keeps VRAM <= 2 GB!)
        if pending_jobs and not args.no_stem_sep:
            print(f"[05c] Stage 1/3: BS-RoFormer 12.97 SDR Vocal Stem Separation on {len(pending_jobs)} clip(s)...")
            sep = VocalStemSeparator(tmp_dir / "stems")
            for j in pending_jobs:
                clean_wav = tmp_dir / f"{j['shot_id']}_stem_vocal.wav"
                sep.separate_vocals(j["before_wav"], clean_wav)
                j["clean_wav"] = clean_wav
                j["vocal_snr_db"] = measure_vocal_snr_db(j["before_wav"], clean_wav, ffmpeg_bin)
            peak_stem_mb = sep.get_peak_vram_mb()
            sep.unload()
            print(f"  ✔ BS-RoFormer done | Peak VRAM={peak_stem_mb:.0f} MB (unloaded)")
        else:
            for j in pending_jobs:
                j["clean_wav"] = j["before_wav"]

        # Phase 3A: Primary RVC v2 40 kHz (RMVPE) Conversion
        rvc_jobs = [j for j in pending_jobs if j["has_rvc"]]
        if rvc_jobs:
            print(f"[05c] Stage 2/3: RVC v2 40 kHz (RMVPE) on {len(rvc_jobs)} clip(s)...")
            rvc_locker = LocalRVC40kLocker(
                rvc_models_dir=rvc_models_dir,
                index_rate=args.index_rate,
                protect=args.protect,
                volume_envelope=args.volume_envelope,
            )
            for j in rvc_jobs:
                sid = j["shot_id"]
                code = j["code"]
                sig_clean = measure_vocal_signature(j["clean_wav"], ffmpeg_bin) or j["sig_before"]
                src_f0 = sig_clean[1] if sig_clean else 0.0
                pitch_shift = rvc_locker.compute_auto_pitch(src_f0, code)
                raw_drift_ms, final_drift_ms = rvc_locker.convert_clip(
                    src_wav_clean=j["clean_wav"],
                    char_code=code,
                    target_n_samples_48k=j["n_samples_48k"],
                    out_media=j["out_audio"],
                    ffmpeg_bin=ffmpeg_bin,
                    pitch_shift=pitch_shift,
                )
                row = _build_row(j, "rvc_v2_40k_rmvpe", pitch_shift, raw_drift_ms, final_drift_ms, ref_sigs, ffmpeg_bin, bool(demo_set))
                report_items.append(row)
                asr_inputs.append((sid, j["out_audio"], j["dialogue_vi"]))
                sha_cache[sid] = {"key": j["cache_key"], "out_sha1": sha1_file(j["out_audio"]), "row": row}
                _print_row(row)
            peak_rvc_mb = rvc_locker.get_peak_vram_mb()
            rvc_locker.unload()

        # Phase 3B: Fallback Seed-VC 44.1 kHz RMVPE-F0 (for characters without trained .pth)
        fb_jobs = [j for j in pending_jobs if not j["has_rvc"]]
        if fb_jobs:
            print(f"[05c] Stage 2b/3: Fallback Seed-VC 44.1 kHz RMVPE-F0 on {len(fb_jobs)} clip(s)...")
            fb_locker = LocalSeedVC44kF0Fallback()
            for j in fb_jobs:
                sid = j["shot_id"]
                raw_drift_ms, final_drift_ms = fb_locker.convert_to_reference(
                    src_wav=j["clean_wav"],
                    ref_path=j["ref_path"],
                    target_n_samples_48k=j["n_samples_48k"],
                    out_media=j["out_audio"],
                    ffmpeg_bin=ffmpeg_bin,
                )
                row = _build_row(j, "seedvc_44k_rmvpe_f0", 0, raw_drift_ms, final_drift_ms, ref_sigs, ffmpeg_bin, bool(demo_set))
                report_items.append(row)
                asr_inputs.append((sid, j["out_audio"], j["dialogue_vi"]))
                sha_cache[sid] = {"key": j["cache_key"], "out_sha1": sha1_file(j["out_audio"]), "row": row}
                _print_row(row)
            peak_seedvc_mb = fb_locker.get_peak_vram_mb()
            fb_locker.unload()

    cache_path.write_text(json.dumps(sha_cache, indent=2, ensure_ascii=False), encoding="utf-8")

    # Phase 4: Sequential PhoWhisper-medium / Faster-Whisper Vietnamese ASR Check
    peak_whisper_mb = 0.0
    asr_engine_used = "disabled"
    if not args.no_asr and vcfg.get("enable_whisper_asr_qc", True):
        asr_res, peak_whisper_mb, asr_engine_used = run_whisper_asr_check(
            asr_inputs,
            ffmpeg_bin=ffmpeg_bin,
            asr_engine=asr_engine,
            phowhisper_model_id=pho_model_id,
            model_size=str(vcfg.get("whisper_model", "small")),
            compute_type=str(vcfg.get("whisper_compute_type", "int8")),
            qc_cache_dir=qc_cache_dir,
            min_overlap=asr_min_overlap,
            max_len_ratio=asr_max_len_ratio,
        )
        for row in report_items:
            ar = asr_res.get(row["shot_id"])
            if ar:
                row["asr"] = ar

    elapsed = round(time.time() - t0_all, 1)
    peak_vc_mb = max(peak_rvc_mb, peak_seedvc_mb, peak_stem_mb)
    peak_total_mb = max(peak_vc_mb, peak_whisper_mb)
    max_vram_limit = float(vcfg.get("max_vram_mb", 3800))

    summary = {
        "episode_id": args.episode,
        "gpu": gpu_name,
        "asr_engine_used": asr_engine_used,
        "peak_stem_vram_mb": peak_stem_mb,
        "peak_rvc_vram_mb": peak_rvc_mb,
        "peak_seedvc_vram_mb": peak_vc_mb,
        "peak_whisper_vram_mb": peak_whisper_mb,
        "peak_total_vram_mb": peak_total_mb,
        "fits_dell_7760_8gb_vram": peak_total_mb <= 7600.0,
        "under_target_budget_mb": peak_total_mb <= max_vram_limit,
        "elapsed_sec": elapsed,
        "items": report_items,
    }
    rep_path = ep_dir / ".harness" / "voice_timbre_lock_report.json"
    rep_path.parent.mkdir(parents=True, exist_ok=True)
    if only_set and rep_path.exists():
        prev = json.loads(rep_path.read_text(encoding="utf-8"))
        merged = {it["shot_id"]: it for it in prev.get("items", [])}
        for it in report_items:
            merged[it["shot_id"]] = it
        ordered_ids = [s["shot_id"] for s in sb.get("shots", []) if s["shot_id"] in merged]
        summary["items"] = [merged[sid] for sid in ordered_ids]
        summary["peak_total_vram_mb"] = max(float(prev.get("peak_total_vram_mb", 0)), peak_total_mb)
    rep_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[05c DONE] {len(report_items)} shot(s) in {elapsed}s | "
        f"Peak VRAM: Stem={peak_stem_mb:.0f} MB, RVC40k={peak_rvc_mb:.0f} MB, Whisper={peak_whisper_mb:.0f} MB "
        f"(Dell 7760 8GB SAFE={summary['fits_dell_7760_8gb_vram']}) -> {rep_path}"
    )


def ref_path_mtime(p: Path) -> int:
    return p.stat().st_mtime_ns if p.exists() else 0


def _build_row(
    j: Dict[str, Any],
    engine: str,
    pitch_shift: int,
    raw_drift_ms: float,
    final_drift_ms: float,
    ref_sigs: Dict[str, np.ndarray],
    ffmpeg_bin: str,
    is_demo: bool,
) -> Dict[str, Any]:
    sig_before = j["sig_before"]
    sig_after = measure_vocal_signature(j["out_audio"], ffmpeg_bin)
    ref_vec = ref_sigs.get(j["code"])
    c_ref_b = round(cos_sim(ref_vec, sig_before[0]), 3) if (ref_vec is not None and sig_before is not None) else 0.0
    c_ref_a = round(cos_sim(ref_vec, sig_after[0]), 3) if (ref_vec is not None and sig_after is not None) else 0.0
    return {
        "shot_id": j["shot_id"],
        "speaker": j["code"],
        "engine": engine,
        "pitch_shift_semi": pitch_shift,
        "speech_dur_sec": j["dur_s"],
        "raw_seedvc_drift_ms": raw_drift_ms,
        "final_lip_drift_ms": final_drift_ms,
        "vocal_snr_db": j.get("vocal_snr_db"),
        "before": {
            "cos_ref": c_ref_b,
            "f0_med": round(sig_before[1], 1) if sig_before else 0.0,
            "f0_swing": round((sig_before[3] - sig_before[2]), 1) if sig_before else 0.0,
        },
        "after": {
            "cos_ref": c_ref_a,
            "f0_med": round(sig_after[1], 1) if sig_after else 0.0,
            "f0_1st": round(sig_after[2], 1) if sig_after else 0.0,
            "f0_2nd": round(sig_after[3], 1) if sig_after else 0.0,
            "f0_swing": round((sig_after[3] - sig_after[2]), 1) if sig_after else 0.0,
        },
        "locked_file": str(j["out_audio"]),
        "before_file": str(j["before_wav"]) if is_demo else None,
    }


def _print_row(row: Dict[str, Any]) -> None:
    print(
        f"  OK {row['shot_id']:16s} | {row['speaker']:10s} | {row['engine']:16s} | "
        f"pitch={row['pitch_shift_semi']:+2d}st | lip={row['final_lip_drift_ms']:+.2f}ms | "
        f"f0 {row['before']['f0_med']:.0f}Hz -> {row['after']['f0_med']:.0f}Hz"
    )


if __name__ == "__main__":
    main()
