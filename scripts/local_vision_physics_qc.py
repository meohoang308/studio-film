"""
04d Dual-GPU Local Vision Physics QC Engine (`scripts/local_vision_physics_qc.py`).

Sequential low-VRAM PyTorch/Transformers vision verification ($0 API cost):
  Stage 1: `facebook/dinov2-small` (~0.2 GB VRAM) -> Frame-to-frame clay texture & identity cosine stability.
  Stage 2: `google/owlv2-base-patch16-ensemble` (~0.9 GB VRAM) -> Zero-shot physical object counting
           (catches duplicated props like 2 vases or disappearing characters mid-clip).

Dual-GPU Compatibility (<= 3.8 GB Peak VRAM):
  - Laptop Dell Precision 7760 (RTX A4000 8 GB, Ampere SM 8.6): `torch.float16`
  - Desktop PC GTX 1080 Ti (11 GB, Pascal SM 6.1): `torch.float32` (never bfloat16 / flash_attn)
  - CPU fallback if CUDA unavailable; graceful `skipped` status if offline without local cache.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import subprocess
import sys
import time
import warnings
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

warnings.simplefilter("ignore")

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
VENV_VOICE_PY = WORKSPACE_ROOT / ".venv-voice" / "Scripts" / "python.exe"

# Seamless auto-delegation if invoked from PyTorch-free main .venv
if __name__ == "__main__":
    try:
        import torch  # noqa: F401
    except ImportError:
        if VENV_VOICE_PY.exists():
            res = subprocess.run([str(VENV_VOICE_PY), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
            sys.exit(res.returncode)
        raise SystemExit(
            f"[04d-VISION-PHYSICS] PyTorch not found in {sys.executable} and .venv-voice missing at {VENV_VOICE_PY}"
        )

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
import torch
from PIL import Image

QUERY_MAP: Dict[str, str] = {
    "vase": "ceramic vase",
    "cat": "cartoon cat",
    "dog": "cartoon dog",
    "person": "cartoon person",
}


def _select_device_and_dtype() -> Tuple[str, torch.dtype, str]:
    """Selects Dual-GPU safe device + precision (SM>=7.0 -> fp16, SM<7.0 GTX 1080 Ti -> fp32)."""
    if not torch.cuda.is_available():
        return "cpu", torch.float32, "CPU"
    major, minor = torch.cuda.get_device_capability(0)
    cc_str = f"SM {major}.{minor}"
    if major >= 7:
        return "cuda", torch.float16, cc_str
    return "cuda", torch.float32, cc_str


def _nms_boxes_xyxy(boxes: np.ndarray, scores: np.ndarray, iou_thresh: float = 0.45) -> List[int]:
    """Pure-NumPy greedy NMS returning kept box indices."""
    if len(boxes) == 0:
        return []
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    order = np.argsort(-scores)
    keep: List[int] = []
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        if order.size == 1:
            break
        rest = order[1:]
        xx1 = np.maximum(x1[i], x1[rest])
        yy1 = np.maximum(y1[i], y1[rest])
        xx2 = np.minimum(x2[i], x2[rest])
        yy2 = np.minimum(y2[i], y2[rest])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        union = areas[i] + areas[rest] - inter + 1e-6
        iou = inter / union
        order = rest[iou <= iou_thresh]
    return keep


def run_dinov2_pass(
    clips: List[Dict[str, Any]],
    model_id: str,
    cache_dir: Path,
    dev: str,
    dtype: torch.dtype,
    out_clips: Dict[str, Dict[str, Any]],
) -> Tuple[str, float]:
    """Computes temporal DINOv2 CLS cosine similarity across sampled clip frames."""
    from transformers import AutoImageProcessor, AutoModel

    processor = None
    model = None
    peak_mb = 0.0
    try:
        if dev == "cuda":
            torch.cuda.reset_peak_memory_stats()
        processor = AutoImageProcessor.from_pretrained(model_id, cache_dir=str(cache_dir))
        model = AutoModel.from_pretrained(
            model_id,
            torch_dtype=dtype,
            cache_dir=str(cache_dir),
        ).to(dev).eval()

        for clip in clips:
            sid = clip["shot_id"]
            frame_paths = [Path(p) for p in clip.get("frame_paths", []) if Path(p).exists()]
            if len(frame_paths) < 2:
                continue
            imgs = [Image.open(p).convert("RGB") for p in frame_paths]
            inputs = processor(images=imgs, return_tensors="pt")
            pixel_values = inputs["pixel_values"].to(device=dev, dtype=dtype)
            with torch.inference_mode():
                outputs = model(pixel_values=pixel_values)
                feats = outputs.last_hidden_state[:, 0].float()
                feats = torch.nn.functional.normalize(feats, p=2, dim=-1).cpu()
            cos_vs_f0 = [round(float((feats[0] * feats[i]).sum()), 4) for i in range(1, feats.shape[0])]
            adj_cos = [round(float((feats[i] * feats[i + 1]).sum()), 4) for i in range(feats.shape[0] - 1)]
            entry = out_clips.setdefault(sid, {})
            entry["dino_cos_vs_f0"] = cos_vs_f0
            entry["dino_min_cos_vs_f0"] = min(cos_vs_f0) if cos_vs_f0 else 1.0
            entry["dino_min_adj_cos"] = min(adj_cos) if adj_cos else 1.0

        peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if dev == "cuda" else 0.0
        status = "ok"
    except Exception as exc:
        status = f"skipped:{type(exc).__name__}:{exc}"
    finally:
        del model, processor
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    return status, peak_mb


def run_owlv2_pass(
    clips: List[Dict[str, Any]],
    model_id: str,
    cache_dir: Path,
    dev: str,
    dtype: torch.dtype,
    threshold: float,
    out_clips: Dict[str, Dict[str, Any]],
    dog_min_ar: float = 1.44,
) -> Tuple[str, float]:
    """Counts physical props/cast per sampled frame using zero-shot OWLv2 + checks bipedal dog h/w ratio."""
    from transformers import Owlv2ForObjectDetection, Owlv2Processor

    processor = None
    model = None
    peak_mb = 0.0
    try:
        if dev == "cuda":
            torch.cuda.reset_peak_memory_stats()
        processor = Owlv2Processor.from_pretrained(model_id, cache_dir=str(cache_dir))
        model = Owlv2ForObjectDetection.from_pretrained(
            model_id,
            torch_dtype=dtype,
            cache_dir=str(cache_dir),
        ).to(dev).eval()

        for clip in clips:
            sid = clip["shot_id"]
            check_bipedal_dog = bool(clip.get("check_bipedal_dog", False))
            expected: Dict[str, int] = {k: int(v) for k, v in (clip.get("expected_counts") or {}).items() if int(v) > 0}
            if check_bipedal_dog and "dog" not in expected:
                expected["dog"] = 1
            if not expected:
                continue
            frame_paths = [Path(p) for p in clip.get("frame_paths", []) if Path(p).exists()]
            if not frame_paths:
                continue
            # Sample up to 3 keyframes (start, mid, end) for clean speed + coverage
            n = len(frame_paths)
            pick_idxs = sorted(set([0, n // 2, n - 1]))
            picked = [frame_paths[i] for i in pick_idxs]
            keys = [k for k in expected.keys() if k in QUERY_MAP]
            if not keys:
                continue
            text_queries = [[QUERY_MAP[k] for k in keys]]
            frame_counts: List[Dict[str, int]] = []
            max_scores_by_label: Dict[str, List[float]] = {k: [] for k in keys}
            dog_ars: List[float] = []
            dog_h_pcts: List[float] = []

            # Process 1 frame at a time to keep Peak VRAM <= ~1.0 GB (fp16) / ~1.8 GB (fp32 GTX 1080 Ti)
            for p_img in picked:
                im = Image.open(p_img).convert("RGB")
                target_sizes = torch.tensor([[im.height, im.width]])
                inputs = processor(text=text_queries, images=[im], return_tensors="pt", padding=True)
                model_inputs = {
                    k_in: (val.to(device=dev, dtype=dtype) if k_in == "pixel_values" else val.to(device=dev))
                    for k_in, val in inputs.items()
                }
                with torch.inference_mode():
                    outputs = model(**model_inputs)

                safe_outputs = SimpleNamespace(
                    logits=outputs.logits.float().cpu(),
                    pred_boxes=outputs.pred_boxes.float().cpu(),
                )
                pred = processor.post_process_object_detection(
                    outputs=safe_outputs,
                    threshold=threshold,
                    target_sizes=target_sizes,
                )[0]

                img_area = float(im.width * im.height)
                boxes_np = pred["boxes"].numpy() if len(pred["boxes"]) else np.zeros((0, 4), dtype=np.float32)
                scores_np = pred["scores"].numpy() if len(pred["scores"]) else np.zeros((0,), dtype=np.float32)
                labels_np = pred["labels"].numpy() if len(pred["labels"]) else np.zeros((0,), dtype=np.int64)

                counts_f: Dict[str, int] = {k: 0 for k in keys}
                for cls_idx, label_key in enumerate(keys):
                    cls_mask = labels_np == cls_idx
                    if not np.any(cls_mask):
                        continue
                    c_boxes = boxes_np[cls_mask]
                    c_scores = scores_np[cls_mask]
                    areas = np.maximum(0.0, c_boxes[:, 2] - c_boxes[:, 0]) * np.maximum(0.0, c_boxes[:, 3] - c_boxes[:, 1])
                    valid = (areas >= 0.0020 * img_area) & (areas <= 0.85 * img_area)
                    c_boxes = c_boxes[valid]
                    c_scores = c_scores[valid]
                    kept = _nms_boxes_xyxy(c_boxes, c_scores, iou_thresh=0.45)
                    counts_f[label_key] = len(kept)
                    for ki in kept:
                        max_scores_by_label[label_key].append(round(float(c_scores[ki]), 3))
                    if label_key == "dog" and kept:
                        top_i = kept[0]
                        x1, y1, x2, y2 = c_boxes[top_i]
                        bw = max(1.0, float(x2 - x1))
                        bh = max(1.0, float(y2 - y1))
                        dog_ars.append(round(bh / bw, 3))
                        dog_h_pcts.append(round(bh / max(1.0, float(im.height)) * 100.0, 1))
                frame_counts.append(counts_f)

            max_counts = {k: max((fc[k] for fc in frame_counts), default=0) for k in keys}
            min_counts = {k: min((fc[k] for fc in frame_counts), default=0) for k in keys}
            exceed_frames = {
                k: sum(1 for fc in frame_counts if fc[k] > expected[k])
                for k in keys
            }
            anomalies: List[str] = []
            min_exceed = min(2, len(picked))
            if "vase" in keys and expected.get("vase", 0) == 1 and exceed_frames.get("vase", 0) >= min_exceed:
                anomalies.append(f"DUPLICATE_VASE:expected=1,max={max_counts['vase']}")
            dog_min_ar_seen = min(dog_ars) if dog_ars else None
            if check_bipedal_dog and dog_min_ar_seen is not None and dog_min_ar_seen < dog_min_ar:
                anomalies.append(f"QUADRUPED_DOG:ar={dog_min_ar_seen:.2f}<{dog_min_ar:.2f}")
            entry = out_clips.setdefault(sid, {})
            entry["expected_counts"] = expected
            entry["owl_frame_counts"] = frame_counts
            entry["owl_max_counts"] = max_counts
            entry["owl_min_counts"] = min_counts
            entry["owl_frames_exceeding"] = exceed_frames
            entry["owl_top_scores"] = {k: sorted(v, reverse=True)[:4] for k, v in max_scores_by_label.items() if v}
            if dog_ars:
                entry["owl_dog_ars"] = dog_ars
                entry["owl_dog_min_ar"] = dog_min_ar_seen
                entry["owl_dog_max_h_pct"] = max(dog_h_pcts)
            entry["owl_anomalies"] = anomalies

        peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if dev == "cuda" else 0.0
        status = "ok"
    except Exception as exc:
        status = f"skipped:{type(exc).__name__}:{exc}"
    finally:
        del model, processor
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    return status, peak_mb


def main() -> None:
    parser = argparse.ArgumentParser(description="04d Dual-GPU Vision Physics QC (DINOv2 + OWLv2)")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--cache-dir", default=str(WORKSPACE_ROOT / ".tools" / "qc_models" / "hf_cache"))
    parser.add_argument("--dinov2-model", default="facebook/dinov2-small")
    parser.add_argument("--owlv2-model", default="google/owlv2-base-patch16-ensemble")
    parser.add_argument("--owl-threshold", type=float, default=0.26)
    parser.add_argument("--dog-min-ar", type=float, default=1.44)
    parser.add_argument("--max-vram-mb", type=float, default=3800.0)
    parser.add_argument("--no-dinov2", action="store_true")
    parser.add_argument("--no-owlv2", action="store_true")
    args = parser.parse_args()

    t0 = time.time()
    in_payload = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    clips: List[Dict[str, Any]] = in_payload.get("clips", [])
    cache_dir = Path(args.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    dev, dtype, cc_str = _select_device_and_dtype()
    gpu_name = torch.cuda.get_device_name(0) if dev == "cuda" else "CPU"
    out_clips: Dict[str, Dict[str, Any]] = {}

    dino_status, peak_dino_mb = ("disabled", 0.0)
    if not args.no_dinov2 and clips:
        dino_status, peak_dino_mb = run_dinov2_pass(clips, args.dinov2_model, cache_dir, dev, dtype, out_clips)

    owl_status, peak_owl_mb = ("disabled", 0.0)
    if not args.no_owlv2 and clips:
        owl_status, peak_owl_mb = run_owlv2_pass(
            clips, args.owlv2_model, cache_dir, dev, dtype, args.owl_threshold, out_clips, dog_min_ar=args.dog_min_ar
        )

    peak_total = max(peak_dino_mb, peak_owl_mb)
    report = {
        "gpu": gpu_name,
        "compute_capability": cc_str,
        "dtype": str(dtype).replace("torch.", ""),
        "peak_dinov2_vram_mb": peak_dino_mb,
        "peak_owlv2_vram_mb": peak_owl_mb,
        "peak_total_vram_mb": peak_total,
        "fits_dual_gpu_budget": peak_total <= args.max_vram_mb,
        "dinov2_status": dino_status,
        "owlv2_status": owl_status,
        "elapsed_sec": round(time.time() - t0, 2),
        "clips": out_clips,
    }
    out_path = Path(args.output_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[04d-VISION-PHYSICS] {len(clips)} clip(s) on {gpu_name} ({cc_str}, {report['dtype']}) | "
        f"DINO={dino_status} ({peak_dino_mb:.0f}MB) | OWL={owl_status} ({peak_owl_mb:.0f}MB) | "
        f"Peak={peak_total:.0f}MB in {report['elapsed_sec']}s"
    )


if __name__ == "__main__":
    main()
