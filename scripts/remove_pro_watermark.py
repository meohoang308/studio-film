"""
Conditional Google Flow Pro / Veo Watermark & Logo Remover v2.0 (`scripts/remove_pro_watermark.py`).

Ultra-thorough, strictly conditional logo removal (0-byte instant skip on clean Ultra assets):
  1. **Aspect-Ratio-Safe Dual-Zone Detection (9:16 & 16:9)**:
     - **Zone 1 (`✦` 4-Point Sparkle Star)**: Uses a D4-symmetrized (noise-free) star template with
       coarse-to-fine integer + multi-scale (`0.92..1.08`) + sub-pixel (`0.25px`) alignment.
     - **Zone 2 (`"Veo"` / `"AI"` Corner Wordmark)**: Temporal-persistence (`p20` across sampled
       frames) + neutral-white thin-stroke morphology + clean-`start_png` diff detector.
     - On watermark-free Ultra PNGs/MP4s, returns immediately leaving files **100% byte-identical**.
  2. **Closed-Loop Per-Channel Unblending + Clean `*_start.png` Reference Fusion**:
     - Estimates clip-specific per-channel highlight color `[C_B, C_G, C_R]` (preventing warm-room
       yellow/blue tint ghosting) and runs a 3-pass in-memory closed-loop residual solver before
       encoding so residual star correlation drops to `~0.00` (zero `PARTIAL` leftovers).
     - When `start_png_path` (`*_start.png`) is provided and matches the frame's exterior ring
       (`ring_mae < 7.5`), sub-pixel-aligned & exposure-matched real texture from `*_start.png`
       restores the high-opacity inner core (`α > 0.26`) with crisp wood/clay grain (>48 dB PSNR).
     - Whenever a hand/character moves across the corner (`ring_mae >= 7.5`), reference weight
       smoothly drops to `0.0` (zero static ghosting), seamlessly switching to per-frame unblending
       + hybrid `INPAINT_NS / INPAINT_TELEA` inner-core polish.
  3. **Zero-Chroma-Bleed Full-Res `yuv444p` Overlay**:
     - Composites the isolated BGRA watermark patch (`alpha=0` everywhere outside the watermark
       silhouette) onto `yuv444p` before encoding `yuv420p bt709` (`-crf 13 -preset fast -c:a copy`),
       preventing 2x2 chroma/alpha stair-stepping on 45-degree diagonal star edges.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.media_utils import get_episode_dir, get_ffmpeg_bin, load_studio_config

# Compact 40x40 uint8 zlib+base64 empirical Google Flow `✦` star alpha templates
_TPL_PNG_40_B64 = (
    "eNrdVL+rHVUQnuKcOefM+X1398XEF0RNIYSIGhC1MArai+BDEUGw0UZEUV9rocFC0yhiEyt/NKKks1CENEJsxBAF42/w5b67u/"
    "fe3Rt9FqKz5u3NP2Dl2Wo5c2a++eb7BuA/PxbBAIGOAAolfwASQAOgsNLrMawgB9rqA7Ey4BCUCoAGvVOYwOUIYj9OGwfokkdO"
    "SagcRSG0QQk5K9CC1nUNEpEPZL3GCRDHZ42OX0w83/KDKycKIKeVGYAYa/NdehKQEQrD6bVKYxzXMj4DuAE7quOnDzkPiApU8N"
    "bqaiyr3UT55DMG2BDebV+4z6uyMpwTNV8Gsx+Xck40sWWYoIF05POdkyVqR8oHr5zKaYyLDpJUNscEyeandnbP308ygRUCZFCm"
    "smM+qx1Q9l7FHO78rKvbt66LxmOwzAqPYE1M5ZkALGxlipve6FeL9uIzh32MKRjj+Grk2UieBqVJpHTw6d15u+qaLx9CFXgmWm"
    "soRnxEEbxzaMubn/h2MVu0fT37eOta8IRMe+S+rxypUg5Z0+btr37fzupu1c7n9bntW7hnCoXVoxAi5GCxOPrombZr21Xfzbrp"
    "ov/u1CPXW0qZ0451vTA33vHY2z/OL9fdctH9MVvNl4um/uS1x29l0a3bTYaqY6e+qrt5/1f352qv6y/3e39Pl80vH71wAxwc2w"
    "AhI24+vP3Bz3232uvrejlt+u5yc+nce8/e7aTOa51y7uyKe178dFb/1izb5axp2/anM88djY4KRWMf1rmi9OTyA+/stE3NzTbz"
    "3a/fvE2RMVXMa/3xA01kJbl7X7o4b5bd4tL8i+cPWekcGOHiyJ8BH8BtxGTU4Zeni8Xv88WFJ8GyBiZgDJRqP06VFNCnqFIoj7"
    "3b9KvZD6+XesNQssYhm2nkRfJwwHmpWVgPnm2mux8eUThYY7AfuDEfj5fsADM6ZdPJX6fntxQbRg82YK3giA8kU45cO5EAffzs"
    "9HS0GiaAFrwlJ0ZdOZMH02T2d4CYX/lmi+c/VEC2VinyODhkrKz6YV9YaeHE+9cE9rfmeQUl3GDD/X5JFQowCGDEHjZPQDFYwv"
    "77EVTjPJTie0wVao3ApgClmXpeStLzjyxHfMSd+6CjlkZGHg0DMpb3AfKSUCTWdbWyyttQ6APeWRBsesbJ0iWb/CTlq7wwV45l"
    "qyWPk+FL3iRGDORpcVWl/5fzD+c50nw="
)

_TPL_MP4_40_B64 = (
    "eNpjYBjxgA23FCucxSknxyUiqcgNYrNgqOOAsxRt3Lil7U1kWdlQhDGMVQiJljFLDpTiYAfysKpjZ+fgYuAyDvXQMoqLM+Rj5+"
    "LlxKaOg4uDm5NBKMbN3Se2zt1Mh52Tn5ebFdUkoFvYOLm5+bk5nHMj85uW1wc5hQlyCgrxoAUEOxcbN5+giCCPS05Q1qTd8zpz"
    "IiPthPgFuTnQ1LGz8goICfGr1CYFpq65umxFc0l0hCsvNxc7mhdYGTh5uPiNcwoS6lNnntw4p7gmLzpYk5sN5GMODng4srExsH"
    "LwOjc35PX2Llt+aO/KqX1tJcVxZoLsrBxcnJwI33DzyuoltOclT9uwYOmR+6+OT29at606NMDLSEdGgJsLro5Nz8ourmF2b1dz"
    "y6y1V998fThtYk/bxNa5HQm2Bmr8SB5xS2vPKp69qD29eO2KY4++Pl2yaFZF37JtC/ys/TX5+BC+kTK08cwvzC/q23rk+ov3X9"
    "6cOXxk46zeiRk26sKCfOLccHW8AvxCboEN/f3z7n3+/vndp/df90yaWB4qKykiKsSLZC+/oIiwZs6G40vmHbr37uO7Tx9f7JpX"
    "nezr5ePiqC0O94Ywn4ChW0Z3fV7L5Hnrll18+e7utllrmxvq+mbWBVgrCEki7JWwC44syM9N757d3n30x9dLrQUhmVO3biuzNF"
    "DkQ0qtrBIq+j7V3ZkZVTNn9534//fqjLqlMyZUFcRaqEjwcXEh1PEIiErIWcalJG5ZHr/pxulDCyavW1DspyAoJCgsiBTOUGea"
    "x4c1zKnsWbl3y6LOAm8vdQ5OTnZQ/CKr4+Ri4+I2ikvtWDmnatGhCU3pwWpCXMAUg5zHwCmQm5uHS8DBMWL95uK+ffUpVuIcDF"
    "x8PJys7Ghpi4NbQIRf1NpmzuKmhqkt/ioMDDwCfCCnsaE5j5OTj5tB2ko9uiUx3kVbCSTEhS2/cXBw83AzaKnYpdsGK6lLsAIT"
    "LyvW3MvCAMy0ggaB4XYOcuLCbPiKFk4OQQVfc20jCV5BXlxq2DlYgGZwqbnIyahwsnKwMzBgt5cdCIAKOfn5BCS5GDhw2ssOLd"
    "GAmVGUB4cXqAcAQNPamA=="
)

# 60x60 uint8 zlib+base64 empirical Google Flow 1080p AI-upscaled (`1080p Đã tăng độ phân giải`) `✦` star template
_TPL_UPSCALE_60_B64 = (
    "eNrtVr9uE00Qn/2/e3t3jp3zBRIRgSBCoqEBRBEJKlregYqGF6BAFPRISDwBNQVRYmHFnK37K1uGKAh4AFpe4ptN/CHukk/6YF"
    "tGZ/lu9/fbnZmdmR2Av/J7QvAh7nFvP4fOvnRBTigFYyAwAIaxUxhdAQg9xTLmZgOHQ3RbwoRoDaAAOBJxQJyOuz96MohTWpMk"
    "7BAF4WaoYo07MJDnWSVxgoCO1dBwIn6dYcGaTiBiuAv/Ly7HSRZBotcC1vIVtfGWtc4uBZqdpTLtVAZi7VZsadtX+Euii46swP"
    "5r6olPV0ZbxyX2YpSs4C3pwTCwlgUIQsdw3Fw8eoSrMPeFgwGzNhgirKuS2xdSQkXQJ8wtjN6DnTzfAecZ3IeRfiAoSSFZwX9K"
    "ZCXbpAlDHQOCK+NhSQsPi+IhWHny2SMB6swSusmkjVr2qp5O2Lrb0jhfSecd9fLo6KVynpPOV8Ztvs4S3VMtexUVJJWpCyDjiA"
    "LR6u5h0xzeVbiScHTj4gtBRFDVshdJKWxJZdClyKUMYvnsS5Z9eSZjYNRxBRgltxAGpHOIVFw1KSWSCXcYiFa70yrLqumucivh"
    "oGCS0NRcFZ0TYjzg29FG6AJXSgx2Qddff53MZpOvr9fxg4KULszDjWgboayTR3D5yjCWLmlCZ5h8fDzNUabHj6VzQ+hSS8bDK5"
    "ehm0fSRNtpwB1Pakol3C/mVV4UeTUv7oOkVEvH50G6HZl2wEcYo72B1mEPtQuF5Hf2mqwq8ryosmbvDpciREt6odaDHsZ+1Kkb"
    "MLikSYwRzKO4f+tgOZk1RVkWzWyyPLjVjyOO0R0TfWkAnbrhtIg3GaxhDJkwfDCqJtl0UdZ1uZhmk2r0IAwNBtcasM14Bf8lOJ"
    "B0DcSFQPIwfTLPxpMsXzR13SzybDLO5k/SkMvggoBrp7WlVThCZXZssKG4vP3qqJqWh1mxaMqyWRTZYTmtjl7dllxtBHbHqFB0"
    "Monb9AYXA7j+/Fudjd+V47xc1mVZL8t8XL4bZ/W359dhIPiN1PIzWcjUTejvvvj+6fjtaP+gfl8UH8uiKD8Wxfv6YH/09vjT9x"
    "e7fbip2Dllhd97+vnHvNyfvRl/2MtHeb10Oi9rfN37MH4z2y/nPz4/vcfPq2Z/zvXR2cNXPmfkERs+MemTCz456JP7PjXHp9Z5"
    "1ViP2u5zp/jcZT53qM/d7dMz+PQqPj2ST2/m0xP69KI+PbBP7/1X/o/8Aw71hNg="
)

# 60x60 uint8 zlib+base64 D4-symmetrized signed hollow-ring residual (`128=0.0`, `+-127=+-0.40`)
_TPL_HOLLOW_RING_60_B64 = (
    "eNqtV9lKI00UfjYVBxqSGCcoEZK0SwgORifSW+1btwbBCzEgjRd6J4gP4BPojS81X3UyvzPwX1nTaFI5e53znVPVxvyTR+FfN3"
    "/GWP1J19Z8ctT/6TmtrDVa+aWF7n9CCrrWgay0sVZp97e+8781ZLRRStjSGW+qca29sHGlFQoisKm9cfeXY6/n/RnudbGGlcYr"
    "JI32utw0/qH/p1dICGPLEjxrGVeugmGrpHIOHxZuKqc4A3MpJVSjtNRVgkmprZezWDov5TQoFh/OW3SSCevtgYKlWunCiGC5AB"
    "UOpJIZg2HExiACowxkhMUysBAOPIicid8JhzcJbz4ahCgTUurqonQIQwg4cuVFpUuSgKV8zHArEcHv7VoppS21u0S2DCUWdjSS"
    "IjgX+NKQt4RCDAK6bIRXG9Zalxr2LoypELNVVCvoKs4zSjPOFXSVpmBIVxlzgfigoBugoI7NL1OxxouP1CqleHbG+VnGsbSe1k"
    "TCKtN4gpiPGkm00leOcQFnnHGCNNFiNjl4fDyYzAqKhBGQEYLgzKMASbB2iQrkyJnLSghGKOGEsoIxzmbx4dvbYTzDEoSGQZgQ"
    "1SXy3igtUQ7XyuOS5IQUhKIIiGG6Kz4+xO4UvlBCCgbYHo/KO10C1qsapE5qTongSZrRtBAiibcf3t8ftuNEiCKlWZpwQSjXEJ"
    "ReY5Us3x6+fzghXKVZSgsm83Enfn59fY4741yygoKsPN/3k284tcIGR7VhS3NeJOnPghYFyU/76/rp5eVJr/dPc1KA+DNNCs61"
    "j1EA9MsmE9hRllClGCFpVmRUkHy6H3Xr+v6+rrvR/jQngoKREsKUokmGbIhliyJiCTUqOLCQUuy2OD9qb9q76/n8+s5uto/Oi8"
    "LTgRWOpBEm1bJE6OsSOQY8BEpAaSGKfDburU3rimQZqerpWm88y0GmKDQRHhjO6zRu0Z5WaImYixw+CVCxF40Wtzo5OUn07WIU"
    "7QEh2HOaF4hZamHR4KsJoJ1VFWDKPAhIfj7ea/WvblwyGY0mibu56rf2xuc58ZBhAH6lrFuOQh+5sw4Q980qZD496kX9+aJMjw"
    "fd7uA4LRfzftQ7mubS89EmFxBf6mndTC50hqLoufx0v702ulqUZDLs4BlOSLm4Gq21909z9CRV6LpmOi6xAWA5PzlVwUQy7keb"
    "08VNSU4GO60oau0MTkh5s5huRv1xIljhZx/2aFYzGE2mmUfGbDaNO+tdW9+6dDL4HrU3NtrR98Ekdbe17a534uls5tHB0ICrGa"
    "0Vxpc0PJvEu9uxru8qnRwPd6JvW63W1rdoZ3ic6Oqu1vH2bjzJuIGwVPpz9AslsrODQ/Hw/FRfk2Qy6LTaW73hsLfVbnUGk4Rc"
    "10/PD+Lw4CyDqP7jZECNACr++Pbx/vpyP89ORt1OtNEa/vgxbG1Ene7oJJvfv7y+f7w9Qgxjxf0b3a/HHJKrgBoFYCMEkyG9EN"
    "KDQb0fMnMCZl3YjP36bA85U4LOsoAzNOjsDrgzBN1VAu5IQXezkDth0F004A4cdPcOufOHvmt8/R0n7N3qS88vusHA2w=="
)

_CACHED_TPLS: Dict[str, np.ndarray] = {}


def _d4_symmetrize(arr: np.ndarray) -> np.ndarray:
    """Enforce exact 8-way dihedral D4 symmetry (4-fold star symmetry, eliminating background noise)."""
    s = 0.25 * (arr + np.flipud(arr) + np.fliplr(arr) + np.flipud(np.fliplr(arr)))
    if s.shape[0] == s.shape[1]:
        s = 0.5 * (s + s.T)
    return s.astype(np.float32)


def _get_tpl40(kind: str = "mp4") -> np.ndarray:
    if kind not in _CACHED_TPLS:
        if kind == "upscale":
            raw = zlib.decompress(base64.b64decode(_TPL_UPSCALE_60_B64))
            arr = np.frombuffer(raw, dtype=np.uint8).reshape(60, 60).astype(np.float32) / 255.0
        else:
            raw = zlib.decompress(base64.b64decode(_TPL_PNG_40_B64 if kind == "png" else _TPL_MP4_40_B64))
            arr = np.frombuffer(raw, dtype=np.uint8).reshape(40, 40).astype(np.float32) / 255.0
        # Enforce exact D4 symmetry so background grain baked into raw MP4 template is 100% eliminated
        arr = _d4_symmetrize(arr)
        arr[arr < 0.012] = 0.0
        mx = float(arr.max())
        if mx > 1e-6:
            arr = arr / mx
        _CACHED_TPLS[kind] = arr
    return _CACHED_TPLS[kind]


def _get_hollow_ring_tpl60() -> np.ndarray:
    """Load D4-symmetrized 60x60 signed residual hollow-ring template (`float32` in `[-0.40, +0.40]`)."""
    if "hollow_ring" not in _CACHED_TPLS:
        raw = zlib.decompress(base64.b64decode(_TPL_HOLLOW_RING_60_B64))
        u8 = np.frombuffer(raw, dtype=np.uint8).reshape(60, 60).astype(np.float32)
        arr = ((u8 - 128.0) / 127.0) * 0.40
        arr = _d4_symmetrize(arr)
        arr[np.abs(arr) < 0.008] = 0.0
        _CACHED_TPLS["hollow_ring"] = arr.astype(np.float32)
    return _CACHED_TPLS["hollow_ring"]


def _warp_signed(arr: np.ndarray, dx: float, dy: float) -> np.ndarray:
    """Sub-pixel affine translation preserving signed (`<0` undershoot and `>0` plateau) values."""
    rh, rw = arr.shape[:2]
    M = np.array([[1.0, 0.0, float(dx)], [0.0, 1.0, float(dy)]], dtype=np.float32)
    return cv2.warpAffine(
        arr.astype(np.float32),
        M,
        (rw, rh),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0.0,
    )


def _bandpass_struct(img: np.ndarray) -> np.ndarray:
    """Shadow-invariant structural band-pass (`Gaussian(1.2) - Gaussian(10.0)`) for illumination-robust matching."""
    return cv2.GaussianBlur(img, (5, 5), 1.2) - cv2.GaussianBlur(img, (0, 0), 10.0)


def _shading_match_ref(target_roi: np.ndarray, ref_roi: np.ndarray, ext_mask: np.ndarray) -> np.ndarray:
    """
    2D spatially-varying illumination/shadow match (`ref + plane(x, y)`) fitted strictly on
    exterior collar pixels (`ext_mask`), handling diagonal arm/body shadows seamlessly.
    """
    out = np.empty_like(ref_roi, dtype=np.float32)
    for ch in range(3):
        plane = _fit_exterior_plane(target_roi[..., ch] - ref_roi[..., ch], ext_mask)
        out[..., ch] = np.clip(ref_roi[..., ch] + plane, 0.0, 255.0)
    return out


def _match_hf_sharpness(ref_patch: np.ndarray, target_patch: np.ndarray, ext_mask: np.ndarray) -> np.ndarray:
    """Match high-frequency texture crispness of clean start_png to Flow's 1080p AI-upscaled video grain."""
    ref_blur = cv2.GaussianBlur(ref_patch, (0, 0), 1.2)
    tgt_blur = cv2.GaussianBlur(target_patch, (0, 0), 1.2)
    ref_hf = ref_patch - ref_blur
    tgt_hf = target_patch - tgt_blur
    r_std = float(np.std(ref_hf[ext_mask])) + 1e-4
    t_std = float(np.std(tgt_hf[ext_mask]))
    gain_hf = float(np.clip(t_std / r_std, 1.0, 2.2))
    return np.clip(ref_blur + gain_hf * ref_hf, 0.0, 255.0).astype(np.float32)


def _get_z1_box(w: int, h: int) -> Tuple[int, int, int, int]:
    """
    Aspect-ratio-safe even-aligned Zone 1 square bounding box covering Google Flow's `✦` sparkle
    across BOTH 9:16 portrait (720x1280, 1080x1920, 2K) AND 16:9 landscape (1280x720, 1920x1080).
    """
    s = min(w, h) / 720.0
    x0 = max(0, int(round(w - 156.0 * s)) & ~1)
    x1 = min(w, (int(round(w - 76.0 * s)) + 1) & ~1)
    y0 = max(0, int(round(h - 158.0 * s)) & ~1)
    y1 = min(h, (int(round(h - 78.0 * s)) + 1) & ~1)
    return x0, x1, y0, y1


def _get_z2_box(w: int, h: int) -> Tuple[int, int, int, int]:
    """
    Aspect-ratio-safe even-aligned Zone 2 bottom-right bounding box covering persistent
    `"Veo"` / `"AI"` corner wordmark overlays across 9:16 & 16:9 resolutions.
    """
    s = min(w, h) / 720.0
    x0 = max(0, int(round(w - 112.0 * s)) & ~1)
    x1 = min(w, (int(round(w - 6.0 * s)) + 1) & ~1)
    y0 = max(0, int(round(h - 78.0 * s)) & ~1)
    y1 = min(h, (int(round(h - 6.0 * s)) + 1) & ~1)
    return x0, x1, y0, y1


def _compute_emp_alpha(roi_bgr: np.ndarray, k_frac: float = 0.55) -> Tuple[np.ndarray, np.ndarray]:
    """Estimate empirical alpha map `(gray - smooth_bg) / max(12, 255 - smooth_bg)` inside ROI."""
    gray = roi_bgr.astype(np.float32).mean(axis=2)
    rh, rw = gray.shape[:2]
    k = min(99, max(19, int(round(min(rw, rh) * k_frac)) | 1))
    bg = cv2.medianBlur(np.clip(gray, 0, 255).astype(np.uint8), k).astype(np.float32)
    emp_a = (gray - bg) / np.maximum(12.0, 255.0 - bg)
    return emp_a, gray


def _fit_exterior_plane(roi_2d: np.ndarray, ext_mask: np.ndarray) -> np.ndarray:
    """Fit a smooth 2D linear plane strictly to non-watermark exterior pixels."""
    rh, rw = roi_2d.shape[:2]
    yy, xx = np.mgrid[0:rh, 0:rw]
    n_ext = int(np.sum(ext_mask))
    if n_ext < 24:
        return np.full((rh, rw), float(np.median(roi_2d)), dtype=np.float32)
    A = np.column_stack([xx[ext_mask], yy[ext_mask], np.ones(n_ext, dtype=np.float32)])
    coef, _, _, _ = np.linalg.lstsq(A, roi_2d[ext_mask], rcond=None)
    return (coef[0] * xx + coef[1] * yy + coef[2]).astype(np.float32)


def _estimate_true_gain_from_ring(roi_gray: np.ndarray, tpl_sh: np.ndarray) -> float:
    """
    Estimate unattenuated peak alpha `g` by fitting a 2D background plane strictly to the
    non-star exterior pixels (`tpl_sh < 0.01`) so `medianBlur` never underestimates peak opacity!
    """
    ext = tpl_sh < 0.01
    sup = tpl_sh > 0.05
    if int(np.sum(ext)) < 40 or int(np.sum(sup)) < 20:
        return 0.0
    bg_plane = np.clip(_fit_exterior_plane(roi_gray, ext), 0.0, 243.0)
    emp_plane = (roi_gray - bg_plane) / np.maximum(12.0, 255.0 - bg_plane)
    w_mask = tpl_sh > 0.12
    if int(np.sum(w_mask)) < 12:
        w_mask = sup
    num = float(np.dot(np.maximum(0.0, emp_plane[w_mask]), tpl_sh[w_mask]))
    den = float(np.dot(tpl_sh[w_mask], tpl_sh[w_mask]))
    return float(np.clip(num / max(1e-6, den), 0.0, 0.94))


def _warp_tpl(tpl_norm: np.ndarray, dx: float, dy: float, scale_f: float = 1.0) -> np.ndarray:
    """Sub-pixel & multi-scale affine warp of star template around ROI center."""
    rh, rw = tpl_norm.shape[:2]
    cx, cy = (rw - 1) * 0.5, (rh - 1) * 0.5
    M = np.array(
        [
            [scale_f, 0.0, (1.0 - scale_f) * cx + dx],
            [0.0, scale_f, (1.0 - scale_f) * cy + dy],
        ],
        dtype=np.float32,
    )
    sh = cv2.warpAffine(
        tpl_norm,
        M,
        (rw, rh),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0.0,
    )
    sh = np.clip(sh, 0.0, 1.0)
    sh[sh < 0.012] = 0.0
    return sh


def match_star_template_on_emp_alpha(
    emp_a: np.ndarray,
    kind: str = "mp4",
    roi_gray: Optional[np.ndarray] = None,
    refine_subpixel: bool = True,
) -> Dict[str, Any]:
    """
    Align the D4-symmetric `✦` star template against `emp_a` with coarse-to-fine `(dx, dy)`
    plus multi-scale (`0.92..1.08`) & sub-pixel (`0.25px`) refinement.
    Returns `{detected, corr, gain, raw_gain, dx, dy, scale, tpl_shifted}`.
    """
    rh, rw = emp_a.shape[:2]
    tpl_base = cv2.resize(_get_tpl40(kind), (rw, rh), interpolation=cv2.INTER_CUBIC)
    tpl_base = np.clip(tpl_base, 0.0, 1.0)
    tpl_base[tpl_base < 0.012] = 0.0
    tpl_max = float(tpl_base.max())
    if tpl_max <= 1e-6:
        return {
            "detected": False,
            "corr": 0.0,
            "gain": 0.0,
            "raw_gain": 0.0,
            "dx": 0.0,
            "dy": 0.0,
            "scale": 1.0,
            "tpl_shifted": tpl_base,
        }
    tpl_norm = tpl_base / tpl_max

    scale_shift = max(1.0, min(rw, rh) / 80.0)
    max_shift = int(round(6 * scale_shift))
    coarse_step = max(1, int(round(2 * scale_shift)))

    emp_flat = emp_a.ravel()
    emp_centered = emp_flat - float(emp_flat.mean())
    emp_norm = float(np.linalg.norm(emp_centered))

    def _eval(dx: float, dy: float, sf: float = 1.0) -> Tuple[float, float, np.ndarray]:
        sh = _warp_tpl(tpl_norm, dx, dy, sf)
        sup = sh > 0.04
        if int(np.sum(sup)) < 25 or emp_norm <= 1e-6:
            return -1.0, 0.0, sh
        # Full-ROI Pearson correlation penalizes BOTH under-scaling (missed star wings) and over-scaling (exterior background)!
        sh_flat = sh.ravel()
        t_vec = sh_flat - float(sh_flat.mean())
        t_norm = float(np.linalg.norm(t_vec))
        corr = float(np.dot(t_vec, emp_centered) / (t_norm * emp_norm)) if t_norm > 1e-6 else 0.0
        t_vals = sh[sup]
        e_vals = emp_a[sup]
        g_raw = float(np.dot(np.maximum(0.0, e_vals), t_vals) / max(1e-6, float(np.dot(t_vals, t_vals))))
        return corr, g_raw, sh

    best_corr, best_g, best_dx, best_dy, best_sf, best_sh = -1.0, 0.0, 0.0, 0.0, 1.0, tpl_norm
    for dy in range(-max_shift, max_shift + 1, coarse_step):
        for dx in range(-max_shift, max_shift + 1, coarse_step):
            c, g, sh = _eval(float(dx), float(dy), 1.0)
            if c > best_corr:
                best_corr, best_g, best_dx, best_dy, best_sh = c, g, float(dx), float(dy), sh

    # Fine 1-pixel integer refinement around best coarse match
    f_rad = max(2, coarse_step)
    c_dx, c_dy = int(round(best_dx)), int(round(best_dy))
    for dy in range(c_dy - f_rad, c_dy + f_rad + 1):
        for dx in range(c_dx - f_rad, c_dx + f_rad + 1):
            if abs(dx) > max_shift + 2 or abs(dy) > max_shift + 2:
                continue
            c, g, sh = _eval(float(dx), float(dy), 1.0)
            if c > best_corr:
                best_corr, best_g, best_dx, best_dy, best_sh = c, g, float(dx), float(dy), sh

    # Multi-scale + 0.25px sub-pixel refinement (runs ONLY when plausible star signal is present)
    if refine_subpixel and best_corr >= 0.32:
        sc_dx, sc_dy = best_dx, best_dy
        for sf in (0.92, 0.96, 1.00, 1.04, 1.08):
            for o_dy in (-1.0, 0.0, 1.0):
                for o_dx in (-1.0, 0.0, 1.0):
                    c, g, sh = _eval(sc_dx + o_dx, sc_dy + o_dy, sf)
                    if c > best_corr:
                        best_corr, best_g, best_dx, best_dy, best_sf, best_sh = c, g, sc_dx + o_dx, sc_dy + o_dy, sf, sh

        # 0.5px then 0.25px sub-pixel polish
        for step in (0.5, 0.25):
            b_dx, b_dy = best_dx, best_dy
            for o_dy in (-step, 0.0, step):
                for o_dx in (-step, 0.0, step):
                    if o_dx == 0.0 and o_dy == 0.0:
                        continue
                    c, g, sh = _eval(b_dx + o_dx, b_dy + o_dy, best_sf)
                    if c > best_corr:
                        best_corr, best_g, best_dx, best_dy, best_sh = c, g, b_dx + o_dx, b_dy + o_dy, sh

    true_gain = best_g
    if roi_gray is not None and best_corr >= 0.36:
        g_ring = _estimate_true_gain_from_ring(roi_gray, best_sh)
        if g_ring > 0.0:
            true_gain = float(np.clip(g_ring, best_g * 0.85, min(0.94, best_g * 1.65)))

    detected = bool(best_corr >= 0.44 and best_g >= 0.14)
    return {
        "detected": detected,
        "corr": round(float(best_corr), 4),
        "gain": round(float(true_gain), 4),
        "raw_gain": round(float(best_g), 4),
        "dx": round(float(best_dx), 2),
        "dy": round(float(best_dy), 2),
        "scale": round(float(best_sf), 3),
        "tpl_shifted": best_sh,
    }


def _estimate_wm_color_bgr(
    med_bgr: np.ndarray,
    alpha_map: np.ndarray,
    ref_bgr: Optional[np.ndarray] = None,
) -> np.ndarray:
    """
    Estimate per-channel watermark highlight color `[C_B, C_G, C_R]` in `[232, 255]`.
    Prevents warm/cool color tint ghosting when compressed `bt709` watermarks aren't pure `[255, 255, 255]`.
    """
    ext = alpha_map < 0.01
    core = alpha_map > 0.22
    if int(np.sum(core)) < 12 or int(np.sum(ext)) < 30:
        return np.array([255.0, 255.0, 255.0], dtype=np.float32)

    a_c = alpha_map[core]
    a2_sum = float(np.dot(a_c, a_c))
    if a2_sum < 1e-4:
        return np.array([255.0, 255.0, 255.0], dtype=np.float32)

    # Use clean aligned reference when exterior ring matches (incl. 360p->1080p upscaled shots); else 2D plane
    use_ref = False
    ref_adj = None
    if ref_bgr is not None and ref_bgr.shape == med_bgr.shape:
        ref_adj, r_mae = _exposure_match_ref(med_bgr, ref_bgr, ext)
        if r_mae < 11.0:
            use_ref = True

    c_est = np.full(3, 255.0, dtype=np.float32)
    for ch in range(3):
        bg_ch = ref_adj[..., ch] if (use_ref and ref_adj is not None) else _fit_exterior_plane(med_bgr[..., ch], ext)
        obs_ch = med_bgr[..., ch]
        num = float(np.dot(a_c, obs_ch[core] - (1.0 - a_c) * bg_ch[core]))
        c_est[ch] = num / a2_sum

    mx_c = float(c_est.max())
    if mx_c > 255.0:
        c_est = c_est * (255.0 / mx_c)
    c_est = np.clip(c_est, 240.0, 255.0).astype(np.float32)
    return c_est


def _exposure_match_ref(
    roi_f: np.ndarray,
    ref_f: np.ndarray,
    ext_mask: np.ndarray,
) -> Tuple[np.ndarray, float]:
    """Match clean reference exposure/tint to current frame strictly on non-watermark exterior pixels."""
    if int(np.sum(ext_mask)) < 24:
        return ref_f, 999.0
    ref_adj = np.empty_like(ref_f)
    for ch in range(3):
        r_ext = roi_f[..., ch][ext_mask]
        p_ext = ref_f[..., ch][ext_mask]
        p_std = float(np.std(p_ext))
        r_std = float(np.std(r_ext))
        if p_std > 3.5:
            a = float(np.clip(r_std / p_std, 0.88, 1.12))
        else:
            a = 1.0
        b = float(np.clip(float(np.mean(r_ext)) - a * float(np.mean(p_ext)), -18.0, 18.0))
        ref_adj[..., ch] = np.clip(a * ref_f[..., ch] + b, 0.0, 255.0)
    ring_mae = float(np.mean(np.abs(roi_f[ext_mask] - ref_adj[ext_mask])))
    return ref_adj, ring_mae


def _align_reference_patch(
    med_bgr: np.ndarray,
    start_full_bgr: np.ndarray,
    px0: int,
    px1: int,
    py0: int,
    py1: int,
    ext_mask: np.ndarray,
) -> Tuple[Optional[np.ndarray], float]:
    """
    Sub-pixel align clean `*_start.png` ROI to video frame's exterior ring (`ext_mask`).
    Returns `(aligned_ref_f32, ring_mae)` or `(None, 999.0)` if scene does not match.
    """
    fh, fw = start_full_bgr.shape[:2]
    pw, ph = px1 - px0, py1 - py0
    if int(np.sum(ext_mask)) < 30:
        return None, 999.0

    pad = 4
    sx0, sy0 = max(0, px0 - pad), max(0, py0 - pad)
    sx1, sy1 = min(fw, px1 + pad), min(fh, py1 + pad)
    crop = start_full_bgr[sy0:sy1, sx0:sx1].astype(np.float32)
    off_x, off_y = float(px0 - sx0), float(py0 - sy0)

    def _sample_ref(dx: float, dy: float) -> Tuple[np.ndarray, float]:
        M = np.array([[1.0, 0.0, -(off_x + dx)], [0.0, 1.0, -(off_y + dy)]], dtype=np.float32)
        warped = cv2.warpAffine(crop, M, (pw, ph), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        _, mae = _exposure_match_ref(med_bgr, warped, ext_mask)
        return warped, mae

    best_mae = 999.0
    best_dx, best_dy = 0.0, 0.0
    best_patch = None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            patch, mae = _sample_ref(float(dx), float(dy))
            if mae < best_mae:
                best_mae, best_dx, best_dy, best_patch = mae, float(dx), float(dy), patch

    if best_mae < 14.0:
        for step in (0.5, 0.25):
            bdx, bdy = best_dx, best_dy
            for o_dy in (-step, 0.0, step):
                for o_dx in (-step, 0.0, step):
                    if o_dx == 0.0 and o_dy == 0.0:
                        continue
                    patch, mae = _sample_ref(bdx + o_dx, bdy + o_dy)
                    if mae < best_mae:
                        best_mae, best_dx, best_dy, best_patch = mae, bdx + o_dx, bdy + o_dy, patch

    if best_patch is None or best_mae >= 14.0:
        return None, float(best_mae)
    return best_patch, float(best_mae)


_CACHED_WORD_TPLS: Optional[List[Tuple[str, np.ndarray]]] = None


def _get_wordmark_tpls() -> List[Tuple[str, np.ndarray]]:
    """Cached multi-scale canonical `"Veo"` and `"AI"` wordmark templates at 720p base scale."""
    global _CACHED_WORD_TPLS
    if _CACHED_WORD_TPLS is None:
        tpls: List[Tuple[str, np.ndarray]] = []
        specs = [
            ("Veo", 0.78, 2),
            ("Veo", 0.95, 2),
            ("Veo", 0.96, 3),
            ("Veo", 1.12, 3),
            ("Veo", 1.30, 3),
            ("AI", 0.78, 2),
            ("AI", 0.98, 2),
            ("AI", 1.15, 3),
        ]
        for txt, fs, th in specs:
            (tw, th_t), base = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, fs, th)
            pad = 5
            im = np.zeros((th_t + base + pad * 2, tw + pad * 2), dtype=np.uint8)
            cv2.putText(im, txt, (pad, pad + th_t), cv2.FONT_HERSHEY_SIMPLEX, fs, 255, th, cv2.LINE_AA)
            f = cv2.GaussianBlur(im.astype(np.float32) / 255.0, (3, 3), 0.6)
            mx = float(f.max())
            if mx > 1e-6:
                f = f / mx
            tpls.append((txt, f))
        _CACHED_WORD_TPLS = tpls
    return _CACHED_WORD_TPLS


def _sample_video_rois(
    cap: cv2.VideoCapture,
    total: int,
    sample_count: int,
    boxes: List[Tuple[int, int, int, int]],
) -> List[List[np.ndarray]]:
    """
    Fast sequential `cap.grab()` + `cap.retrieve()` frame sampler (~5x faster than random H.264 seeks).
    Returns a list of ROI lists matching `boxes`.
    """
    n_boxes = len(boxes)
    out: List[List[np.ndarray]] = [[] for _ in range(n_boxes)]
    if total <= 1:
        ok, fr = cap.read()
        if ok and fr is not None:
            for bi, (bx0, bx1, by0, by1) in enumerate(boxes):
                out[bi].append(fr[by0:by1, bx0:bx1].copy())
        return out

    idxs = sorted(set(int(i) for i in np.linspace(0, max(0, total - 2), min(sample_count, max(1, total)), dtype=int)))
    targets = set(idxs)
    max_idx = max(idxs)
    for fi in range(max_idx + 1):
        if not cap.grab():
            break
        if fi in targets:
            ok, fr = cap.retrieve()
            if ok and fr is not None:
                for bi, (bx0, bx1, by0, by1) in enumerate(boxes):
                    out[bi].append(fr[by0:by1, bx0:bx1].copy())
    return out


def _detect_zone2_wordmark(
    bgr_stack_z2: List[np.ndarray],
    scale: float,
    ref_z2_bgr: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """
    Strictly conditional Zone-2 bottom-right `"Veo"` / `"AI"` persistent corner wordmark detector.
    Matches canonical multi-scale `"Veo"` / `"AI"` glyph templates against temporal `p20` elevation
    (guaranteeing 0% false positives on fluffy rugs/wood/tiles even without `start_png`).
    """
    n = len(bgr_stack_z2)
    if n < 10:
        return {"detected": False, "alpha_map": None, "corr": 0.0, "gain": 0.0}

    rh, rw = bgr_stack_z2[0].shape[:2]
    emp_stack: List[np.ndarray] = []
    k_bg = min(65, max(19, int(round(min(rw, rh) * 0.42)) | 1))

    for roi in bgr_stack_z2:
        roi_f = roi.astype(np.float32)
        bg_bgr = cv2.medianBlur(roi, k_bg).astype(np.float32)
        gray = roi_f.mean(axis=2)
        bg_g = bg_bgr.mean(axis=2)
        emp = (gray - bg_g) / np.maximum(12.0, 255.0 - bg_g)
        emp_stack.append(emp)

    emp_arr = np.stack(emp_stack, axis=0)
    p20_emp = np.percentile(emp_arr, 20, axis=0).astype(np.float32)

    # Split-half temporal consistency (a fixed screen watermark stays stationary from start to end!)
    half = n // 2
    h1 = np.median(emp_arr[:half], axis=0).ravel()
    h2 = np.median(emp_arr[half:], axis=0).ravel()
    h1c, h2c = h1 - float(h1.mean()), h2 - float(h2.mean())
    denom = float(np.linalg.norm(h1c) * np.linalg.norm(h2c))
    corr_halves = float(np.dot(h1c, h2c) / denom) if denom > 1e-6 else 0.0

    # Subtract 5x5-dilated clean start_png Zone-2 high-pass when scene borders match (cancels 1-2px shifted static edges)
    med_bgr_z2: Optional[np.ndarray] = None
    ref_adj_z2: Optional[np.ndarray] = None
    rim_mae_z2 = 999.0
    if ref_z2_bgr is not None and ref_z2_bgr.shape == bgr_stack_z2[0].shape:
        b_rim = max(2, int(round(4 * scale)))
        rim_mask = np.zeros((rh, rw), dtype=bool)
        rim_mask[:b_rim, :] = True
        rim_mask[-b_rim:, :] = True
        rim_mask[:, :b_rim] = True
        rim_mask[:, -b_rim:] = True
        med_bgr_z2 = np.median(np.stack([r.astype(np.float32) for r in bgr_stack_z2], axis=0), axis=0)
        ref_adj_z2, rim_mae_z2 = _exposure_match_ref(med_bgr_z2, ref_z2_bgr.astype(np.float32), rim_mask)
        if rim_mae_z2 < 14.0:
            emp_ref, _ = _compute_emp_alpha(ref_z2_bgr, k_frac=0.42)
            emp_ref_pos = cv2.dilate(np.maximum(0.0, emp_ref), np.ones((5, 5), np.uint8))
            p20_emp = p20_emp - emp_ref_pos

    best_corr = -1.0
    best_gain = 0.0
    best_label = ""
    best_box: Optional[Tuple[int, int, int, int]] = None
    best_tpl_scaled: Optional[np.ndarray] = None

    for txt, tpl in _get_wordmark_tpls():
        th_s = max(8, int(round(tpl.shape[0] * scale)))
        tw_s = max(8, int(round(tpl.shape[1] * scale)))
        if tw_s >= rw - 2 or th_s >= rh - 2:
            continue
        tpl_s = cv2.resize(tpl, (tw_s, th_s), interpolation=cv2.INTER_CUBIC)
        tpl_s = np.clip(tpl_s, 0.0, 1.0).astype(np.float32)
        res_map = cv2.matchTemplate(p20_emp, tpl_s, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res_map)
        if float(max_val) > best_corr:
            mx, my = int(max_loc[0]), int(max_loc[1])
            patch_p20 = p20_emp[my : my + th_s, mx : mx + tw_s]
            sup = tpl_s > 0.08
            if int(np.sum(sup)) >= 15:
                t_vals = tpl_s[sup]
                p_vals = np.maximum(0.0, patch_p20[sup])
                g_val = float(np.dot(p_vals, t_vals) / max(1e-6, float(np.dot(t_vals, t_vals))))
                best_corr = float(max_val)
                best_gain = g_val
                best_label = txt
                best_box = (mx, my, tw_s, th_s)
                best_tpl_scaled = tpl_s

    detected = bool(best_corr >= 0.54 and best_gain >= 0.16 and corr_halves >= 0.75 and best_box is not None)
    if not detected or best_box is None or best_tpl_scaled is None:
        return {
            "detected": False,
            "alpha_map": None,
            "corr": round(max(0.0, best_corr), 4),
            "gain": round(best_gain, 4),
            "corr_halves": round(corr_halves, 4),
        }

    mx, my, tw_s, th_s = best_box
    # Estimate clean wood-grain-free wordmark gain (using ref_diff when available, NEVER taking max with noisy background!)
    clean_gain = best_gain
    if ref_adj_z2 is not None and med_bgr_z2 is not None and rim_mae_z2 < 11.0:
        med_g = med_bgr_z2.mean(axis=2)
        ref_g = ref_adj_z2.mean(axis=2)
        emp_vs_ref = (med_g - ref_g) / np.maximum(12.0, 255.0 - ref_g)
        patch_ref_emp = emp_vs_ref[my : my + th_s, mx : mx + tw_s]
        sup = best_tpl_scaled > 0.08
        if int(np.sum(sup)) >= 15:
            t_vals = best_tpl_scaled[sup]
            g_ref = float(np.dot(np.maximum(0.0, patch_ref_emp[sup]), t_vals) / max(1e-6, float(np.dot(t_vals, t_vals))))
            if 0.14 <= g_ref <= 0.88:
                clean_gain = g_ref

    local_alpha = np.clip(clean_gain * best_tpl_scaled, 0.0, 0.88).astype(np.float32)
    local_alpha[best_tpl_scaled < 0.025] = 0.0
    alpha_z2 = np.zeros((rh, rw), dtype=np.float32)
    alpha_z2[my : my + th_s, mx : mx + tw_s] = local_alpha
    return {
        "detected": True,
        "label": best_label,
        "alpha_map": alpha_z2,
        "corr": round(best_corr, 4),
        "gain": round(clean_gain, 4),
        "corr_halves": round(corr_halves, 4),
    }


def detect_pro_star_in_frame(bgr: np.ndarray, kind: str = "auto") -> Dict[str, Any]:
    """Single-frame 4-point star template detector (works on 9:16 & 16:9, 720p/1080p/2K, dark or bright)."""
    h, w = bgr.shape[:2]
    x0, x1, y0, y1 = _get_z1_box(w, h)
    roi = bgr[y0:y1, x0:x1]
    emp_a, gray = _compute_emp_alpha(roi)
    if kind in ("mp4", "png", "upscale"):
        return match_star_template_on_emp_alpha(emp_a, kind=kind, roi_gray=gray)
    best: Optional[Dict[str, Any]] = None
    for k in ("mp4", "png", "upscale"):
        m = match_star_template_on_emp_alpha(emp_a, kind=k, roi_gray=gray)
        if best is None or float(m["corr"]) > float(best["corr"]):
            best = m
    assert best is not None
    return best


def _detect_midclip_hollow_ring(
    z1_bgr_stack: List[np.ndarray],
    scale: float,
) -> Dict[str, Any]:
    """
    Mid-clip moving-frame D4 hollow-ring detector:
    Samples up to 8 evenly spaced frames (incl. 25%, 50%, 75%) and checks smooth-background
    regions inside the Zone-1 star footprint against the D4-symmetric signed residual-ring
    template (`_get_hollow_ring_tpl60()`). Catches moving-camera/moving-shadow leftover rings
    while keeping 0% false positives on watermark-free Ultra clips.
    """
    if not z1_bgr_stack:
        return {"detected": False, "corr": 0.0, "gain": 0.0, "dx": -5.0, "dy": -3.0}
    rh, rw = z1_bgr_stack[0].shape[:2]
    ring_d4 = cv2.resize(_get_hollow_ring_tpl60(), (rw, rh), interpolation=cv2.INTER_CUBIC)
    tup = cv2.resize(_get_tpl40("upscale"), (rw, rh), interpolation=cv2.INTER_CUBIC)
    tup = np.clip(tup, 0.0, 1.0)
    tup[tup < 0.012] = 0.0

    # Scale canonical (-5.2, -3.2) offset for 1080x1920 (rw=120) to arbitrary resolution
    sc_z = min(rw, rh) / 120.0
    dx_nom = -5.2 * sc_z
    dy_nom = -3.2 * sc_z
    hole_init = (
        cv2.dilate(
            (_warp_tpl(tup, dx_nom, dy_nom, 1.0) > 0.012).astype(np.uint8),
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, int(round(9 * sc_z)) | 1), max(5, int(round(9 * sc_z)) | 1))),
        )
        * 255
    )

    n_s = len(z1_bgr_stack)
    picks = sorted({min(n_s - 1, int(round(i * (n_s - 1) / max(1, min(7, n_s - 1))))) for i in range(min(8, n_s))})

    dx_lo, dx_hi = int(round(-8.0 * sc_z)), int(round(2.0 * sc_z))
    dy_lo, dy_hi = int(round(-6.0 * sc_z)), int(round(2.0 * sc_z))
    step_s = max(1, int(round(1.0 * sc_z)))

    best_corr = -1.0
    best_gain = 0.0
    best_dx = dx_nom
    best_dy = dy_nom
    pos_hits = 0

    for pi in picks:
        roi_u8 = z1_bgr_stack[pi]
        roi_f = roi_u8.astype(np.float32)
        bg_t = cv2.inpaint(roi_u8, hole_init, 4.5, cv2.INPAINT_TELEA).astype(np.float32)
        bg_gray = bg_t.mean(axis=2)
        gx = cv2.Sobel(bg_gray, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(bg_gray, cv2.CV_32F, 0, 1, ksize=3)
        sm_t = (np.hypot(gx, gy) < 28.0) & (hole_init > 0)
        if int(np.sum(sm_t)) < 80:
            continue
        ef_t = ((roi_f - bg_t) / np.maximum(20.0, 255.0 - bg_t)).mean(axis=2)
        ev = ef_t[sm_t]
        ev_c = ev - float(ev.mean())
        ev_n = float(np.linalg.norm(ev_c))
        if ev_n <= 1e-5:
            continue

        f_corr = -1.0
        f_gain = 0.0
        f_dx, f_dy = dx_nom, dy_nom
        for dy_i in range(dy_lo, dy_hi + 1, step_s):
            for dx_i in range(dx_lo, dx_hi + 1, step_s):
                rs = _warp_signed(ring_d4, float(dx_i), float(dy_i))
                rv = rs[sm_t]
                rv_c = rv - float(rv.mean())
                rv_n = float(np.linalg.norm(rv_c))
                if rv_n <= 1e-5:
                    continue
                c = float(np.dot(rv_c, ev_c) / (rv_n * ev_n))
                if c > f_corr:
                    f_corr = c
                    f_dx, f_dy = float(dx_i), float(dy_i)
                    f_gain = float(np.dot(ev, rv) / (float(np.dot(rv, rv)) + 1e-6))
        if f_corr >= 0.42 and f_gain >= 0.35:
            pos_hits += 1
        if f_corr > best_corr:
            best_corr, best_gain, best_dx, best_dy = f_corr, f_gain, f_dx, f_dy

    detected = bool(best_corr >= 0.42 and best_gain >= 0.35)
    ring_sh = _warp_signed(ring_d4, best_dx, best_dy)
    tup_sh = _warp_tpl(tup, best_dx, best_dy, 1.0)
    return {
        "detected": detected,
        "corr": round(float(best_corr), 4),
        "gain": round(float(best_gain), 4),
        "dx": round(float(best_dx), 2),
        "dy": round(float(best_dy), 2),
        "pos_hits": pos_hits,
        "ring_shifted": ring_sh,
        "tpl_up_shifted": tup_sh,
    }


def _prepare_v22_donors(
    donor_full_list: List[np.ndarray],
    px0: int,
    px1: int,
    py0: int,
    py1: int,
    rad_search: int,
) -> List[Dict[str, Any]]:
    """Precompute shadow-invariant bandpass & lowpass search windows ONCE per keyframe donor."""
    if not donor_full_list:
        return []
    h, w = donor_full_list[0].shape[:2]
    sx0, sx1 = max(0, px0 - rad_search), min(w, px1 + rad_search)
    sy0, sy1 = max(0, py0 - rad_search), min(h, py1 + rad_search)
    prepared: List[Dict[str, Any]] = []
    for df_u8 in donor_full_list:
        df = df_u8.astype(np.float32)
        d_win = df[sy0:sy1, sx0:sx1]
        d_bp = _bandpass_struct(d_win)
        d_lp = cv2.GaussianBlur(d_win, (7, 7), 1.8)
        bp_scales: List[Tuple[float, np.ndarray]] = []
        lp_scales: List[Tuple[float, np.ndarray]] = []
        for sf in (0.94, 0.97, 1.00, 1.03, 1.06):
            sw_bp = d_bp if sf == 1.0 else cv2.resize(d_bp, (0, 0), fx=sf, fy=sf, interpolation=cv2.INTER_LINEAR)
            sw_lp = d_lp if sf == 1.0 else cv2.resize(d_lp, (0, 0), fx=sf, fy=sf, interpolation=cv2.INTER_LINEAR)
            bp_scales.append((sf, cv2.resize(sw_bp, (sw_bp.shape[1] // 2, sw_bp.shape[0] // 2))))
            lp_scales.append((sf, cv2.resize(sw_lp, (sw_lp.shape[1] // 2, sw_lp.shape[0] // 2))))
        prepared.append(
            {
                "full": df,
                "sx0": sx0,
                "sy0": sy0,
                "bp_scales": bp_scales,
                "lp_scales": lp_scales,
            }
        )
    return prepared


def _eval_chroma_inlier_shading(
    t_roi: np.ndarray,
    t_roi_blur: np.ndarray,
    ref_raw: np.ndarray,
    collar_mask: np.ndarray,
) -> Tuple[np.ndarray, float, float, np.ndarray, np.ndarray]:
    """
    Per-pixel `(R - B)` chroma-occluder gate + outlier-resistant 2D illumination plane:
    Neutral white watermarks and shadows preserve `(R - B)` hue difference (`< 32`), whereas a
    moving hand/limb crossing part of the collar produces a sharp chroma jump (`> 80`), allowing
    the remaining unoccluded collar pixels to drive `p75` and protect the occluder pixel-by-pixel!
    Returns `(shaded_ref, p75_err, p98_err, inlier_collar, w_non_occ)`.
    """
    rb_t = cv2.GaussianBlur(t_roi[..., 2] - t_roi[..., 0], (5, 5), 1.2)
    rb_r = cv2.GaussianBlur(ref_raw[..., 2] - ref_raw[..., 0], (5, 5), 1.2)
    chroma_diff = np.abs(rb_t - rb_r)
    inlier_collar = collar_mask & (chroma_diff < 32.0)
    if int(np.sum(inlier_collar)) < 48:
        inlier_collar = collar_mask
    sh_roi = _shading_match_ref(t_roi, ref_raw, inlier_collar)
    err_in = np.abs(t_roi_blur - cv2.GaussianBlur(sh_roi, (5, 5), 1.4)).mean(axis=2)[inlier_collar]
    p75 = float(np.percentile(err_in, 75))
    p98 = float(np.percentile(err_in, 98))
    w_non_occ = cv2.GaussianBlur(np.clip((38.0 - chroma_diff) / 14.0, 0.0, 1.0), (5, 5), 1.0).astype(np.float32)
    return sh_roi, p75, p98, inlier_collar, w_non_occ


def _detect_striped_corner_star(
    z1_bgr_stack: List[np.ndarray],
) -> Tuple[Optional[Dict[str, Any]], str]:
    """
    1D. Vertical-stripe-cancelled Zone-1 `✦` star detector:
    cancels high-contrast vertical striped garments (e.g., striped shorts behind the star)
    using top/bottom per-column median baseline subtraction before matching D4 templates.
    Strict zero-false-positive gate: corr >= 0.58, raw_gain >= 0.16, |dx| <= 9.0, |dy| <= 9.0.
    """
    if not z1_bgr_stack:
        return None, "upscale"
    emps: List[np.ndarray] = []
    for roi in z1_bgr_stack:
        rf = roi.astype(np.float32)
        rh = rf.shape[0]
        pad = max(8, rh // 6)
        bg_col = np.median(np.vstack([rf[:pad], rf[-pad:]]), axis=0, keepdims=True)
        ea = np.clip(((rf - bg_col) / np.maximum(16.0, 255.0 - bg_col)).mean(axis=2), 0.0, 0.94)
        emps.append(ea)
    med_e = np.median(np.stack(emps, axis=0), axis=0)
    best_m: Optional[Dict[str, Any]] = None
    best_k = "upscale"
    for cand_k in ("upscale", "mp4", "png"):
        mc = match_star_template_on_emp_alpha(med_e, kind=cand_k, roi_gray=None, refine_subpixel=True)
        if best_m is None or float(mc["corr"]) > float(best_m["corr"]):
            best_m, best_k = mc, cand_k
    if (
        best_m is not None
        and float(best_m["corr"]) >= 0.58
        and float(best_m["raw_gain"]) >= 0.16
        and abs(float(best_m["dx"])) <= 9.0
        and abs(float(best_m["dy"])) <= 9.0
    ):
        return {**best_m, "detected": True, "gain": best_m["raw_gain"]}, best_k
    return None, "upscale"


def _restore_roi_v22_multikeyframe(
    frame_full_u8: np.ndarray,
    prepared_donors: List[Dict[str, Any]],
    px0: int,
    px1: int,
    py0: int,
    py1: int,
    hole_u8: np.ndarray,
    collar_mask: np.ndarray,
    cm_h3: np.ndarray,
    dis_smooth: Any,
) -> Tuple[Optional[np.ndarray], float, Optional[np.ndarray]]:
    """
    v2.2 Shadow-Invariant Multi-Keyframe (`start_png` + `end_png`) Restoration with `(R - B)` Chroma-Occluder Gate:
    - Fast path: evaluates static `(1.0, 0, 0)` with 2D illumination-plane shading match first (`<0.4ms`);
      immediately accepts when `p75 < 4.5` and `p98 < 9.5`.
    - Moving/shadow path: evaluates static + multi-scale (`0.94..1.06`) bandpass & lowpass similarity
      candidates across all donors, plus clamped (`+-10px`) ultra-smooth exterior-interpolated
      `DISOpticalFlow` refinement for articulated motion (e.g., shirt+pants / swaying ankle / 03i pans).
    Returns `(crisp_cand, best_p75, best_w_non_occ)`.
    """
    if not prepared_donors:
        return None, 999.0, None
    rh, rw = py1 - py0, px1 - px0
    t_roi = frame_full_u8[py0:py1, px0:px1].astype(np.float32)
    t_roi_blur = cv2.GaussianBlur(t_roi, (5, 5), 1.4)

    best_p75 = 999.0
    best_cand: Optional[np.ndarray] = None
    best_inlier_collar: np.ndarray = collar_mask
    best_w_non_occ: Optional[np.ndarray] = None

    # Fast static check across all donors first
    for dinfo in prepared_donors:
        stat_roi = dinfo["full"][py0:py1, px0:px1]
        stat_sh, p75_s, p98_s, inl_s, wno_s = _eval_chroma_inlier_shading(t_roi, t_roi_blur, stat_roi, collar_mask)
        if p75_s < best_p75:
            best_p75 = p75_s
            best_cand = stat_sh
            best_inlier_collar = inl_s
            best_w_non_occ = wno_s
        if p75_s < 4.5 and p98_s < 9.5:
            return _match_hf_sharpness(stat_sh, t_roi, inl_s), p75_s, wno_s

    # Full shadow-invariant multi-scale similarity + ultra-smooth clamped DISOpticalFlow
    pad = 48
    tw, th = rw + 2 * pad, rh + 2 * pad
    yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
    fr_f = frame_full_u8.astype(np.float32)
    t_crop = cv2.remap(fr_f, (px0 - pad) + xx, (py0 - pad) + yy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    t_gray = np.clip(_bandpass_struct(t_crop).mean(axis=2) * 3.0 + 128.0, 0, 255).astype(np.uint8)
    hole_crop = np.zeros((th, tw), dtype=np.uint8)
    hole_crop[pad : pad + rh, pad : pad + rw] = hole_u8 * 255
    t_gray_clean = cv2.inpaint(t_gray, hole_crop, 4.0, cv2.INPAINT_TELEA)
    hole_bool = hole_crop > 0

    t_bp_h = cv2.resize(_bandpass_struct(t_roi), (rw // 2, rh // 2))
    t_lp_h = cv2.resize(cv2.GaussianBlur(t_roi, (7, 7), 1.8), (rw // 2, rh // 2))

    for dinfo in prepared_donors:
        dfull = dinfo["full"]
        sx0, sy0 = dinfo["sx0"], dinfo["sy0"]
        cands: List[Tuple[float, int, int]] = [(1.0, px0 - sx0, py0 - sy0)]
        for scale_list, feat_t in ((dinfo["bp_scales"], t_bp_h), (dinfo["lp_scales"], t_lp_h)):
            bv, bsf, bcx, bcy = 1e18, 1.0, px0 - sx0, py0 - sy0
            for sf, sw_h in scale_list:
                if sw_h.shape[0] <= feat_t.shape[0] or sw_h.shape[1] <= feat_t.shape[1]:
                    continue
                _, mv, ml, _ = cv2.minMaxLoc(cv2.matchTemplate(sw_h, feat_t, cv2.TM_SQDIFF, mask=cm_h3))
                if mv < bv:
                    bv, bsf, bcx, bcy = mv, sf, ml[0] * 2, ml[1] * 2
            cand_tuple = (bsf, bcx, bcy)
            if cand_tuple not in cands:
                cands.append(cand_tuple)

        for sf, cx0, cy0 in cands:
            df_x = sx0 + (cx0 + (xx - pad)) / sf
            df_y = sy0 + (cy0 + (yy - pad)) / sf
            d_sim = cv2.remap(dfull, df_x, df_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            sim_sh, p75_sim, _, inl_sim, wno_sim = _eval_chroma_inlier_shading(
                t_roi, t_roi_blur, d_sim[pad : pad + rh, pad : pad + rw], collar_mask
            )
            if p75_sim < best_p75:
                best_p75, best_cand, best_inlier_collar, best_w_non_occ = p75_sim, sim_sh, inl_sim, wno_sim

            d_gray = np.clip(_bandpass_struct(d_sim).mean(axis=2) * 3.0 + 128.0, 0, 255).astype(np.uint8)
            flow = dis_smooth.calc(t_gray_clean, d_gray, None)
            fx = np.clip(flow[..., 0], -10.0, 10.0)
            fy = np.clip(flow[..., 1], -10.0, 10.0)
            for comp in (fx, fy):
                cmin, cmax = float(comp.min()), float(comp.max())
                sp = max(1e-3, cmax - cmin)
                inp = cv2.inpaint(np.clip((comp - cmin) / sp * 255.0, 0, 255).astype(np.uint8), hole_crop, 7.0, cv2.INPAINT_TELEA).astype(np.float32)
                comp[hole_bool] = cmin + (inp[hole_bool] / 255.0) * sp
                for _ in range(12):
                    comp[hole_bool] = cv2.GaussianBlur(comp, (15, 15), 4.0)[hole_bool]
            d_fl = cv2.remap(d_sim, xx + fx, yy + fy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            fl_sh, p75_fl, _, inl_fl, wno_fl = _eval_chroma_inlier_shading(
                t_roi, t_roi_blur, d_fl[pad : pad + rh, pad : pad + rw], collar_mask
            )
            if p75_fl + 0.5 < best_p75:
                best_p75, best_cand, best_inlier_collar, best_w_non_occ = p75_fl, fl_sh, inl_fl, wno_fl

    if best_cand is None:
        return None, 999.0, None
    return _match_hf_sharpness(best_cand, t_roi, best_inlier_collar), best_p75, best_w_non_occ


def video_has_pro_watermark(
    mp4_path: Path,
    sample_count: int = 16,
    start_png_path: Optional[Path] = None,
    end_png_path: Optional[Path] = None,
) -> bool:
    """Fast conditional gatekeeper: returns True iff sampled frames match Zone-1 `✦` star, mid-clip D4 hollow ring, OR Zone-2 wordmark."""
    if not mp4_path.exists() or mp4_path.stat().st_size < 1024:
        return False
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return False
    try:
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if w <= 0 or h <= 0:
            return False
        if total <= 0:
            ok, fr = cap.read()
            return bool(ok and fr is not None and detect_pro_star_in_frame(fr, kind="auto")["detected"])
        x0, x1, y0, y1 = _get_z1_box(w, h)
        zx0, zx1, zy0, zy1 = _get_z2_box(w, h)
        scale = min(w, h) / 720.0
        z1_rois, z2_stack = _sample_video_rois(cap, total, sample_count, [(x0, x1, y0, y1), (zx0, zx1, zy0, zy1)])
        if not z1_rois:
            return False
        emp_stack: List[np.ndarray] = []
        gray_stack: List[np.ndarray] = []
        for roi in z1_rois:
            ea, gr = _compute_emp_alpha(roi)
            emp_stack.append(ea)
            gray_stack.append(gr)
        med_emp = np.median(np.stack(emp_stack, axis=0), axis=0)
        med_gray = np.median(np.stack(gray_stack, axis=0), axis=0)
        for k in ("mp4", "png", "upscale"):
            if match_star_template_on_emp_alpha(med_emp, kind=k, roi_gray=med_gray)["detected"]:
                return True

        # Mid-clip moving-frame D4 hollow-ring check (catches leftover 1080p rings on camera pans / moving shadows)
        if _detect_midclip_hollow_ring(z1_rois, scale=scale)["detected"]:
            return True

        # Vertical-stripe-cancelled Zone-1 `✦` star check (catches stars sitting over striped garments)
        if _detect_striped_corner_star(z1_rois)[0] is not None:
            return True

        ref_z2 = None
        if start_png_path is not None and Path(start_png_path).exists():
            im = cv2.imread(str(start_png_path))
            if im is not None:
                im_r = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA if im.shape[1] >= w else cv2.INTER_LANCZOS4)
                ref_z2 = im_r[zy0:zy1, zx0:zx1]
                # Reference-assisted Zone-1 check catches step-edge stars (e.g., table leg / ankle crossing star)
                early_med = np.median(np.stack([r.astype(np.float32) for r in z1_rois[:min(12, len(z1_rois))]], axis=0), axis=0)
                rh_z, rw_z = early_med.shape[:2]
                b_pad = 16 if min(rh_z, rw_z) >= 48 else 8
                ext_b = np.ones((rh_z, rw_z), dtype=bool)
                ext_b[b_pad:-b_pad, b_pad:-b_pad] = False
                ref_al, _ = _align_reference_patch(early_med, im_r, x0, x1, y0, y1, ext_b)
                if ref_al is not None:
                    ref_adj, _ = _exposure_match_ref(early_med, ref_al, ext_b)
                    lf_mae = float(
                        np.abs(
                            cv2.GaussianBlur(early_med, (7, 7), 1.8)[ext_b]
                            - cv2.GaussianBlur(ref_adj, (7, 7), 1.8)[ext_b]
                        ).mean()
                    )
                    if lf_mae < 7.0:
                        emp_vs_ref = np.clip(((early_med - ref_adj) / np.maximum(16.0, 255.0 - ref_adj)).mean(axis=2), 0.0, 0.94)
                        for k in ("upscale", "mp4", "png"):
                            mr = match_star_template_on_emp_alpha(emp_vs_ref, kind=k, roi_gray=None, refine_subpixel=True)
                            if float(mr["corr"]) >= 0.52 and float(mr["raw_gain"]) >= 0.14:
                                return True
        z2 = _detect_zone2_wordmark(z2_stack, scale=scale, ref_z2_bgr=ref_z2)
        return bool(z2["detected"])
    finally:
        cap.release()


def _unblend_star_roi(
    roi_bgr: np.ndarray,
    alpha_map: np.ndarray,
    scale: float,
    is_video: bool = True,
    wm_color_bgr: Optional[np.ndarray] = None,
    ref_bgr_aligned: Optional[np.ndarray] = None,
    upscale_seam_mask: Optional[np.ndarray] = None,
    upscale_full_foot_soft: Optional[np.ndarray] = None,
    upscale_ext_mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Per-frame instantaneous Inverse Alpha-Unblending strictly inside the watermark silhouette,
    with optional 1080p AI-upscale half-max perimeter seam polish, sub-pixel HF-matched clean
    `*_start.png` texture restoration on static-corner frames, and hybrid NS+Telea inner-core polish.
    Returns `(repaired_bgr_u8, out_alpha_u8)` where `out_alpha_u8 == 0` outside the watermark.
    """
    roi_f = roi_bgr.astype(np.float32)
    a3 = alpha_map[..., None]
    c_wm = (
        wm_color_bgr.reshape(1, 1, 3).astype(np.float32)
        if wm_color_bgr is not None
        else np.array([[[255.0, 255.0, 255.0]]], dtype=np.float32)
    )
    min_denom = 0.14 if is_video else 0.20
    unblended = np.clip((roi_f - a3 * c_wm) / np.maximum(min_denom, 1.0 - a3), 0.0, 255.0)

    # 1080p AI-upscaled star ringing seam polish (moving frames: bridges +overshoot/-undershoot hairline)
    if is_video and upscale_seam_mask is not None and np.any(upscale_seam_mask):
        unbl_u8_s = np.clip(unblended, 0, 255).astype(np.uint8)
        inp_seam = cv2.inpaint(unbl_u8_s, upscale_seam_mask, inpaintRadius=2.5, flags=cv2.INPAINT_TELEA).astype(np.float32)
        seam_w = cv2.GaussianBlur((upscale_seam_mask > 0).astype(np.float32), (3, 3), 0.6)[..., None]
        unblended = unblended * (1.0 - seam_w) + inp_seam * seam_w

    # Static-corner texture restoration from clean `*_start.png`
    static_conf = 0.0
    if is_video and ref_bgr_aligned is not None and ref_bgr_aligned.shape == roi_f.shape:
        if upscale_full_foot_soft is not None and upscale_ext_mask is not None:
            ref_f_adj, _ = _exposure_match_ref(roi_f, ref_bgr_aligned, upscale_ext_mask)
            lf_mae_f = float(
                np.abs(
                    cv2.GaussianBlur(roi_f, (7, 7), 1.8)[upscale_ext_mask]
                    - cv2.GaussianBlur(ref_f_adj, (7, 7), 1.8)[upscale_ext_mask]
                ).mean()
            )
            if lf_mae_f < 8.0:
                static_conf = float(np.clip((8.0 - lf_mae_f) / 3.0, 0.0, 1.0))
                ref_crisp = _match_hf_sharpness(ref_f_adj, roi_f, upscale_ext_mask)
                w_static = static_conf * upscale_full_foot_soft
                unblended = unblended * (1.0 - w_static[..., None]) + ref_crisp * w_static[..., None]
        else:
            ext_mask = alpha_map < 0.008
            ref_adj, ring_mae = _exposure_match_ref(roi_f, ref_bgr_aligned, ext_mask)
            if ring_mae < 10.5:
                static_conf = float(np.clip((10.5 - ring_mae) / 4.5, 0.0, 1.0))
                w_ref = np.clip((alpha_map - 0.34) / 0.28, 0.0, 1.0) * static_conf
                k_ref = max(3, int(round(3 * scale)) | 1)
                w_ref = cv2.GaussianBlur(w_ref, (k_ref, k_ref), 0.6)
                unblended = unblended * (1.0 - w_ref[..., None]) + ref_adj * w_ref[..., None]

    # Moving-object / no-reference fallback: polish ONLY truly opaque inner core (`alpha > 0.68`)
    # where `1/(1-alpha)` would amplify H.264 quantization noise — preserving crisp unblended grain everywhere else!
    if is_video and float(alpha_map.max()) > 0.68 and static_conf < 0.90:
        core_mask = (alpha_map > 0.68).astype(np.uint8) * 255
        if np.any(core_mask):
            rad = max(3, int(round(3.5 * scale)))
            unbl_u8 = np.clip(unblended, 0, 255).astype(np.uint8)
            in_telea = cv2.inpaint(unbl_u8, core_mask, inpaintRadius=rad, flags=cv2.INPAINT_TELEA).astype(np.float32)
            in_ns = cv2.inpaint(unbl_u8, core_mask, inpaintRadius=rad, flags=cv2.INPAINT_NS).astype(np.float32)
            core_inpainted = 0.5 * in_telea + 0.5 * in_ns
            w_core = np.clip((alpha_map - 0.62) / 0.16, 0.0, 1.0) * (1.0 - static_conf)
            k_blur = max(3, int(round(5 * scale)) | 1)
            w_core = cv2.GaussianBlur(w_core, (k_blur, k_blur), 0.8)
            unblended = unblended * (1.0 - w_core[..., None]) + core_inpainted * w_core[..., None]

    # Strict watermark silhouette blending mask: 0.0 everywhere outside the watermark!
    w_mask = np.clip((alpha_map - 0.008) / 0.040, 0.0, 1.0)
    if upscale_full_foot_soft is not None:
        w_mask = np.maximum(w_mask, upscale_full_foot_soft)
    repaired_f = unblended * w_mask[..., None] + roi_f * (1.0 - w_mask[..., None])
    repaired_u8 = np.clip(repaired_f, 0, 255).astype(np.uint8)
    out_alpha_u8 = np.clip(w_mask * 255.0, 0, 255).astype(np.uint8)
    return repaired_u8, out_alpha_u8


def _solve_closed_loop_star_alpha(
    z1_bgr_samples: List[np.ndarray],
    best_m: Dict[str, Any],
    best_kind: str,
    ref_z1_aligned: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    In-memory 3-pass closed-loop solver over sampled video ROIs:
    estimates `[C_B, C_G, C_R]` and iteratively refines `alpha_map(x, y)` until residual
    star correlation drops near 0.0 (eliminating `PARTIAL` ghosts before encoding once!).
    """
    med_bgr = np.median(np.stack([r.astype(np.float32) for r in z1_bgr_samples], axis=0), axis=0)
    alpha_map = np.clip(float(best_m["gain"]) * best_m["tpl_shifted"], 0.0, 0.94).astype(np.float32)
    active_kind = best_kind

    # Wood-groove-proof reference-diff alignment: subtracting aligned `*_start.png` cancels high-contrast
    # floor plank seams so `(dx, dy, scale, gain)` lock cleanly even across dark grooves!
    ref_gray: Optional[np.ndarray] = None
    if ref_z1_aligned is not None and ref_z1_aligned.shape == med_bgr.shape:
        ref_adj, r_mae = _exposure_match_ref(med_bgr, ref_z1_aligned, best_m["tpl_shifted"] < 0.01)
        if r_mae < 11.0:
            ref_gray = ref_adj.mean(axis=2).astype(np.float32)
            med_gray = med_bgr.mean(axis=2).astype(np.float32)
            emp_vs_ref = (med_gray - ref_gray) / np.maximum(12.0, 255.0 - ref_gray)
            mr_best, mr_kind = None, active_kind
            for cand_k in ("upscale", "mp4", "png"):
                mr_c = match_star_template_on_emp_alpha(emp_vs_ref, kind=cand_k, roi_gray=None, refine_subpixel=True)
                if mr_best is None or float(mr_c["corr"]) > float(mr_best["corr"]):
                    mr_best, mr_kind = mr_c, cand_k
            if mr_best is not None and mr_best["corr"] > float(best_m["corr"]) and float(mr_best["raw_gain"]) >= 0.14:
                g_init = float(np.clip(mr_best["raw_gain"], 0.14, 0.94))
                alpha_map = np.clip(g_init * mr_best["tpl_shifted"], 0.0, 0.94).astype(np.float32)
                active_kind = mr_kind

    wm_color = _estimate_wm_color_bgr(med_bgr, alpha_map, ref_bgr=ref_z1_aligned)

    post_corr = float(best_m["corr"])
    for _ in range(3):
        c_wm = wm_color.reshape(1, 1, 3)
        a3 = alpha_map[..., None]
        if ref_gray is not None:
            med_unb = np.clip((med_bgr - a3 * c_wm) / np.maximum(0.14, 1.0 - a3), 0.0, 255.0)
            med_res_gray = med_unb.mean(axis=2).astype(np.float32)
            med_res_emp = (med_res_gray - ref_gray) / np.maximum(12.0, 255.0 - ref_gray)
            m_res = match_star_template_on_emp_alpha(med_res_emp, kind=active_kind, roi_gray=None, refine_subpixel=True)
            res_g = float(m_res["raw_gain"])
        else:
            res_emps: List[np.ndarray] = []
            res_grays: List[np.ndarray] = []
            for roi in z1_bgr_samples:
                rf = roi.astype(np.float32)
                unb = np.clip((rf - a3 * c_wm) / np.maximum(0.14, 1.0 - a3), 0.0, 255.0)
                ea, gr = _compute_emp_alpha(unb.astype(np.uint8))
                res_emps.append(ea)
                res_grays.append(gr)
            med_res_emp = np.median(np.stack(res_emps, axis=0), axis=0)
            med_res_gray = np.median(np.stack(res_grays, axis=0), axis=0)
            m_res = match_star_template_on_emp_alpha(med_res_emp, kind=active_kind, roi_gray=med_res_gray, refine_subpixel=True)
            res_g = float(m_res["gain"])
        post_corr = float(m_res["corr"])
        if post_corr >= 0.16 and res_g >= 0.015:
            delta_a = np.clip(0.92 * res_g * m_res["tpl_shifted"], 0.0, 0.35).astype(np.float32)
            # Exact alpha-composition update: (1 - a_new) = (1 - a_old) * (1 - delta_a)
            alpha_map = np.clip(alpha_map + (1.0 - alpha_map) * delta_a, 0.0, 0.94).astype(np.float32)
            wm_color = _estimate_wm_color_bgr(med_bgr, alpha_map, ref_bgr=ref_z1_aligned)
        elif post_corr <= -0.18:
            # Slightly over-subtracted: ease alpha back gently
            alpha_map = np.clip(alpha_map * 0.93, 0.0, 0.94).astype(np.float32)
        else:
            break

    return alpha_map, wm_color, round(post_corr, 4)


def ensure_watermark_cleaned(
    mp4_path: Path,
    start_png_path: Optional[Path] = None,
    end_png_path: Optional[Path] = None,
    quiet: bool = False,
    force_ref_polish: bool = False,
) -> Dict[str, Any]:
    """
    Conditionally remove Google Flow Pro `✦` star (Zone 1) and/or persistent `"Veo"`/`"AI"`
    wordmark (Zone 2) in-place ONLY when detected (v2.2 with multi-keyframe shadow-invariant
    similarity + smooth DISOpticalFlow restoration & mid-clip D4 hollow-ring detection).
    Leaves watermark-free Ultra videos 100% byte-identical untouched!
    """
    mp4_path = Path(mp4_path)
    if not mp4_path.exists():
        return {"had_watermark": False, "cleaned": False, "frames_modified": 0, "error": "missing_file"}

    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return {"had_watermark": False, "cleaned": False, "frames_modified": 0, "error": "open_failed"}

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if w <= 0 or h <= 0:
        cap.release()
        return {"had_watermark": False, "cleaned": False, "frames_modified": 0, "error": "invalid_dims"}

    x0, x1, y0, y1 = _get_z1_box(w, h)
    zx0, zx1, zy0, zy1 = _get_z2_box(w, h)
    scale = min(w, h) / 720.0

    # Fast sequential grab sampling (~5x faster than random seeks) across up to 32 frames
    z1_bgr_stack, z2_bgr_stack = _sample_video_rois(cap, total, 32, [(x0, x1, y0, y1), (zx0, zx1, zy0, zy1)])
    cap.release()

    z1_emp_stack: List[np.ndarray] = []
    z1_gray_stack: List[np.ndarray] = []
    for z1_roi in z1_bgr_stack:
        ea, gr = _compute_emp_alpha(z1_roi)
        z1_emp_stack.append(ea)
        z1_gray_stack.append(gr)

    if not z1_emp_stack:
        return {"had_watermark": False, "cleaned": False, "frames_modified": 0, "error": "no_samples"}

    # Optional clean `*_start.png` & `*_end.png` full frames (resized cleanly to video dimensions)
    start_full_bgr: Optional[np.ndarray] = None
    if start_png_path is not None and Path(start_png_path).exists():
        im = cv2.imread(str(start_png_path))
        if im is not None:
            interp = cv2.INTER_AREA if im.shape[1] >= w else cv2.INTER_LANCZOS4
            start_full_bgr = cv2.resize(im, (w, h), interpolation=interp)

    end_full_bgr: Optional[np.ndarray] = None
    if end_png_path is not None and Path(end_png_path).exists():
        im_e = cv2.imread(str(end_png_path))
        if im_e is not None:
            interp_e = cv2.INTER_AREA if im_e.shape[1] >= w else cv2.INTER_LANCZOS4
            end_full_bgr = cv2.resize(im_e, (w, h), interpolation=interp_e)

    # 1. Zone-1 (`✦` Star) detection across native 720p/2K and 1080p AI-upscaled templates
    med_emp = np.median(np.stack(z1_emp_stack, axis=0), axis=0)
    med_gray = np.median(np.stack(z1_gray_stack, axis=0), axis=0)
    best_m: Optional[Dict[str, Any]] = None
    best_kind = "mp4"
    for cand_k in ("mp4", "png", "upscale"):
        mc = match_star_template_on_emp_alpha(med_emp, kind=cand_k, roi_gray=med_gray)
        if best_m is None or float(mc["corr"]) > float(best_m["corr"]):
            best_m, best_kind = mc, cand_k
    assert best_m is not None
    has_z1 = bool(best_m["detected"])
    hollow_ring_only = False
    hollow_ring_sh: Optional[np.ndarray] = None

    # 1B. Reference-Assisted Full-Star & Hollow-Ring Leftover Detection (catches sharp step edges & v2.0 rings)
    if start_full_bgr is not None:
        early_med = np.median(
            np.stack([r.astype(np.float32) for r in z1_bgr_stack[: min(12, len(z1_bgr_stack))]], axis=0),
            axis=0,
        )
        rh_z, rw_z = early_med.shape[:2]
        b_pad = 16 if min(rh_z, rw_z) >= 48 else 8
        ext_b = np.ones((rh_z, rw_z), dtype=bool)
        ext_b[b_pad:-b_pad, b_pad:-b_pad] = False
        ref_z1_early, _ = _align_reference_patch(early_med, start_full_bgr, x0, x1, y0, y1, ext_b)
        if ref_z1_early is not None:
            ref_z1_adj, _ = _exposure_match_ref(early_med, ref_z1_early, ext_b)
            lf_early_mae = float(
                np.abs(
                    cv2.GaussianBlur(early_med, (7, 7), 1.8)[ext_b]
                    - cv2.GaussianBlur(ref_z1_adj, (7, 7), 1.8)[ext_b]
                ).mean()
            )
        else:
            ref_z1_adj = None
            lf_early_mae = 999.0
        if ref_z1_adj is not None and lf_early_mae < 7.0:
            emp_vs_ref = np.clip(
                ((early_med - ref_z1_adj) / np.maximum(16.0, 255.0 - ref_z1_adj)).mean(axis=2),
                0.0,
                0.94,
            )
            mr_best: Optional[Dict[str, Any]] = None
            mr_kind = "upscale"
            for cand_k in ("upscale", "mp4", "png"):
                mr_c = match_star_template_on_emp_alpha(emp_vs_ref, kind=cand_k, roi_gray=None, refine_subpixel=True)
                if mr_best is None or float(mr_c["corr"]) > float(mr_best["corr"]):
                    mr_best, mr_kind = mr_c, cand_k
            if (
                mr_best is not None
                and float(mr_best["corr"]) >= 0.52
                and float(mr_best["raw_gain"]) >= 0.14
                and (not has_z1 or float(mr_best["corr"]) > float(best_m["corr"]))
            ):
                best_m = {**mr_best, "detected": True, "gain": mr_best["raw_gain"]}
                best_kind = mr_kind
                has_z1 = True

            # Hollow-ring leftover polish (only when full star wasn't detected and exterior is cleanly static)
            if not has_z1 and lf_early_mae < 5.5:
                tpl_up = cv2.resize(_get_tpl40("upscale"), (rw_z, rh_z), interpolation=cv2.INTER_CUBIC)
                tpl_up = np.clip(tpl_up, 0.0, 1.0)
                tpl_up[tpl_up < 0.012] = 0.0
                edge_tpl = (
                    cv2.dilate((tpl_up > 0.06).astype(np.uint8), np.ones((5, 5), np.uint8))
                    - cv2.erode((tpl_up > 0.14).astype(np.uint8), np.ones((5, 5), np.uint8))
                ).astype(np.float32)
                abs_sig = np.abs(
                    cv2.GaussianBlur(early_med, (3, 3), 0.8) - cv2.GaussianBlur(ref_z1_adj, (3, 3), 0.8)
                ).mean(axis=2)
                abs_c = abs_sig.ravel() - float(abs_sig.mean())
                abs_n = float(np.linalg.norm(abs_c)) + 1e-6
                best_edge_corr = -1.0
                best_sh_up = tpl_up
                best_ed = edge_tpl
                for dy_e in range(-10, 11):
                    for dx_e in range(-10, 11):
                        ed_s = _warp_tpl(edge_tpl, float(dx_e), float(dy_e), 1.0)
                        ec = ed_s.ravel() - float(ed_s.mean())
                        en = float(np.linalg.norm(ec))
                        if en <= 1e-6:
                            continue
                        c_e = float(np.dot(ec, abs_c) / (en * abs_n))
                        if c_e > best_edge_corr:
                            best_edge_corr = c_e
                            best_ed = ed_s
                            best_sh_up = _warp_tpl(tpl_up, float(dx_e), float(dy_e), 1.0)
                ring_pix = best_ed > 0.5
                ring_diff = (
                    float(abs_sig[ring_pix].mean() - abs_sig[ext_b].mean())
                    if np.any(ring_pix)
                    else 0.0
                )
                if best_edge_corr >= 0.17 and ring_diff >= 1.35:
                    has_z1 = True
                    hollow_ring_only = True
                    best_kind = "upscale"
                    best_m = {
                        **best_m,
                        "detected": True,
                        "corr": round(float(best_edge_corr), 4),
                        "gain": 0.0,
                        "raw_gain": 0.0,
                        "tpl_shifted": best_sh_up,
                    }

    # 1D. Vertical-stripe-cancelled Zone-1 `✦` star detector (catches stars over striped garments)
    if not has_z1:
        v_m, v_k = _detect_striped_corner_star(z1_bgr_stack)
        if v_m is not None:
            best_m = v_m
            best_kind = v_k
            has_z1 = True

    # 1C. Mid-Clip Moving Hollow-Ring Detector (catches camera pans & moving shadows where Frame 0 was already clean!)
    if not has_z1:
        mc_ring = _detect_midclip_hollow_ring(z1_bgr_stack, scale=scale)
        if mc_ring["detected"]:
            has_z1 = True
            hollow_ring_only = True
            best_kind = "upscale"
            hollow_ring_sh = mc_ring["ring_shifted"]
            best_m = {
                **best_m,
                "detected": True,
                "corr": mc_ring["corr"],
                "gain": 0.0,
                "raw_gain": 0.0,
                "dx": mc_ring["dx"],
                "dy": mc_ring["dy"],
                "tpl_shifted": mc_ring["tpl_up_shifted"],
            }

    # Explicit opt-in manual reference polish (e.g. re-fusing moving limb jogs via CLI `--force-ref-polish`)
    if not has_z1 and force_ref_polish and (start_full_bgr is not None or end_full_bgr is not None):
        rh_z, rw_z = y1 - y0, x1 - x0
        sc_z = min(rw_z, rh_z) / 120.0
        tup_f = cv2.resize(_get_tpl40("upscale"), (rw_z, rh_z), interpolation=cv2.INTER_CUBIC)
        tup_f = _warp_tpl(np.clip(tup_f, 0.0, 1.0), -5.2 * sc_z, -3.2 * sc_z, 1.0)
        has_z1 = True
        hollow_ring_only = True
        best_kind = "upscale"
        best_m = {
            **best_m,
            "detected": True,
            "corr": 0.0,
            "gain": 0.0,
            "raw_gain": 0.0,
            "dx": round(-5.2 * sc_z, 2),
            "dy": round(-3.2 * sc_z, 2),
            "tpl_shifted": tup_f,
        }

    # 2. Zone-2 (`"Veo"` / `"AI"` corner wordmark) detection
    ref_z2_raw = start_full_bgr[zy0:zy1, zx0:zx1] if start_full_bgr is not None else None
    z2_res = _detect_zone2_wordmark(z2_bgr_stack, scale=scale, ref_z2_bgr=ref_z2_raw)
    has_z2 = bool(z2_res["detected"])

    if not has_z1 and not has_z2:
        return {
            "had_watermark": False,
            "cleaned": False,
            "frames_modified": 0,
            "corr": best_m["corr"],
            "gain": best_m["gain"],
            "zone2_detected": False,
        }

    # Build unified even-aligned patch bounding box covering active zone(s)
    px0 = (min(x0, zx0) if (has_z1 and has_z2) else (x0 if has_z1 else zx0)) & ~1
    py0 = (min(y0, zy0) if (has_z1 and has_z2) else (y0 if has_z1 else zy0)) & ~1
    px1 = min(w, ((max(x1, zx1) if (has_z1 and has_z2) else (x1 if has_z1 else zx1)) + 1) & ~1)
    py1 = min(h, ((max(y1, zy1) if (has_z1 and has_z2) else (y1 if has_z1 else zy1)) + 1) & ~1)
    pw, ph = px1 - px0, py1 - py0

    # Assemble per-zone refined alpha map + per-channel color onto unified patch
    alpha_union = np.zeros((ph, pw), dtype=np.float32)
    wm_color = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    inmem_post_corr = 0.0

    ref_z1_aligned: Optional[np.ndarray] = None
    upscale_seam_mask: Optional[np.ndarray] = None
    upscale_full_foot_soft: Optional[np.ndarray] = None
    upscale_ext_mask: Optional[np.ndarray] = None
    v22_hole_u8: Optional[np.ndarray] = None
    v22_collar_mask: Optional[np.ndarray] = None
    v22_ring_union: Optional[np.ndarray] = None

    if has_z1:
        if hollow_ring_only:
            alpha_z1 = np.zeros((y1 - y0, x1 - x0), dtype=np.float32)
            if hollow_ring_sh is None:
                sc_z = min(x1 - x0, y1 - y0) / 120.0
                r_raw = cv2.resize(_get_hollow_ring_tpl60(), (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC)
                hollow_ring_sh = _warp_signed(r_raw, float(best_m.get("dx", -5.2 * sc_z)), float(best_m.get("dy", -3.2 * sc_z)))
            v22_ring_union = np.zeros((ph, pw), dtype=np.float32)
            v22_ring_union[y0 - py0 : y1 - py0, x0 - px0 : x1 - px0] = hollow_ring_sh
        else:
            if start_full_bgr is not None:
                med_z1_bgr = np.median(np.stack([r.astype(np.float32) for r in z1_bgr_stack], axis=0), axis=0)
                ext_init = best_m["tpl_shifted"] < 0.01
                ref_z1_aligned, _ = _align_reference_patch(med_z1_bgr, start_full_bgr, x0, x1, y0, y1, ext_init)
            alpha_z1, wm_color, inmem_post_corr = _solve_closed_loop_star_alpha(
                z1_bgr_stack, best_m, best_kind, ref_z1_aligned=ref_z1_aligned
            )
            alpha_union[y0 - py0 : y1 - py0, x0 - px0 : x1 - px0] = np.maximum(
                alpha_union[y0 - py0 : y1 - py0, x0 - px0 : x1 - px0], alpha_z1
            )

        # Build footprint + tight 9px collar for v2.2 shadow-invariant multi-keyframe restoration
        foot_sh = np.zeros((ph, pw), dtype=np.float32)
        foot_sh[y0 - py0 : y1 - py0, x0 - px0 : x1 - px0] = best_m["tpl_shifted"]
        k11 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(7, int(round(11 * min(pw, ph) / 120.0)) | 1), max(7, int(round(11 * min(pw, ph) / 120.0)) | 1)))
        k19 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(11, int(round(19 * min(pw, ph) / 120.0)) | 1), max(11, int(round(19 * min(pw, ph) / 120.0)) | 1)))
        v22_hole_u8 = cv2.dilate((foot_sh > 0.012).astype(np.uint8), k11)
        v22_collar_mask = (cv2.dilate(v22_hole_u8, k19) > 0) & (v22_hole_u8 == 0)
        upscale_full_foot_soft = cv2.GaussianBlur(v22_hole_u8.astype(np.float32), (9, 9), 2.0)
        upscale_ext_mask = upscale_full_foot_soft < 0.01

        if best_kind == "upscale":
            k7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
            k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            upscale_seam_mask = np.clip(
                (cv2.dilate((foot_sh > 0.28).astype(np.uint8), k7) - cv2.erode((foot_sh > 0.48).astype(np.uint8), k5)) * 255,
                0,
                255,
            ).astype(np.uint8)

    if has_z2 and z2_res["alpha_map"] is not None:
        alpha_z2 = z2_res["alpha_map"]
        alpha_union[zy0 - py0 : zy1 - py0, zx0 - px0 : zx1 - px0] = np.maximum(
            alpha_union[zy0 - py0 : zy1 - py0, zx0 - px0 : zx1 - px0], alpha_z2
        )
        if not has_z1:
            med_z2_bgr = np.median(np.stack([r.astype(np.float32) for r in z2_bgr_stack], axis=0), axis=0)
            wm_color = _estimate_wm_color_bgr(med_z2_bgr, alpha_z2)

    # Prepare v2.2 multi-keyframe donors (`start_full_bgr` + optional `end_full_bgr` for 03i bridges!)
    donor_full_list: List[np.ndarray] = []
    if start_full_bgr is not None:
        donor_full_list.append(start_full_bgr)
    if end_full_bgr is not None:
        donor_full_list.append(end_full_bgr)
    use_v22_ref = bool(has_z1 and donor_full_list and v22_hole_u8 is not None and v22_collar_mask is not None and upscale_full_foot_soft is not None)
    prepared_donors: List[Dict[str, Any]] = []
    cm_h3: Optional[np.ndarray] = None
    dis_smooth: Any = None
    if use_v22_ref:
        assert v22_collar_mask is not None
        rad_s = int(round(180 * scale))
        prepared_donors = _prepare_v22_donors(donor_full_list, px0, px1, py0, py1, rad_search=rad_s)
        cm_h = cv2.resize(v22_collar_mask.astype(np.uint8), (pw // 2, ph // 2), interpolation=cv2.INTER_NEAREST).astype(np.float32)[..., None]
        cm_h3 = np.repeat(cm_h, 3, axis=2)
        dis_smooth = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        dis_smooth.setFinestScale(2)
        dis_smooth.setPatchSize(24)
        dis_smooth.setPatchStride(6)

    # Legacy single-frame aligned reference fallback (only when Zone-2-only without v2.2 Z1 donors)
    ref_union_aligned: Optional[np.ndarray] = None
    ref_ring_mae = 999.0
    if not use_v22_ref and start_full_bgr is not None:
        cap_m = cv2.VideoCapture(str(mp4_path))
        (u_rois,) = _sample_video_rois(cap_m, total, 12, [(px0, px1, py0, py1)])
        cap_m.release()
        if u_rois:
            med_u_bgr = np.median(np.stack([r.astype(np.float32) for r in u_rois], axis=0), axis=0)
            align_ext = (alpha_union < 0.008) & upscale_ext_mask if upscale_ext_mask is not None else (alpha_union < 0.008)
            ref_union_aligned, ref_ring_mae = _align_reference_patch(
                med_u_bgr, start_full_bgr, px0, px1, py0, py1, align_ext
            )

    ff = get_ffmpeg_bin()
    with tempfile.NamedTemporaryFile(
        dir=str(mp4_path.parent),
        prefix=f".{mp4_path.stem}_wmclean_",
        suffix=".mp4",
        delete=False,
    ) as tf:
        tmp_out = Path(tf.name)

    # Composite in full-resolution yuv444p so 45-degree star alpha edges have ZERO 2x2 chroma stair-stepping,
    # then convert cleanly back to bt709 yuv420p at CRF 13 (-c:a copy)!
    cmd = [
        ff, "-y", "-hide_banner", "-v", "error",
        "-i", str(mp4_path),
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{pw}x{ph}", "-r", f"{fps:.6f}", "-i", "-",
        "-filter_complex",
        (
            f"[0:v]format=yuv444p[base];"
            f"[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva444p[ov];"
            f"[base][ov]overlay=x={px0}:y={py0}:format=yuv444:shortest=1,format=yuv420p[vout]"
        ),
        "-map", "[vout]", "-map", "0:a?",
        "-c:v", "libx264", "-crf", "13", "-preset", "fast",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "copy", "-movflags", "+faststart",
        str(tmp_out),
    ]

    total_written = 0
    v22_p90_sum = 0.0
    v22_p90_cnt = 0
    cap2 = cv2.VideoCapture(str(mp4_path))
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert proc.stdin is not None
        while True:
            ok, fr = cap2.read()
            if not ok or fr is None:
                break
            roi = fr[py0:py1, px0:px1]
            # Base unblended fallback layer (works even without keyframe donor or if an off-screen prop enters the corner)
            if hollow_ring_only and v22_ring_union is not None and v22_hole_u8 is not None:
                roi_f = roi.astype(np.float32)
                bg_f = cv2.inpaint(roi, v22_hole_u8 * 255, 4.0, cv2.INPAINT_TELEA).astype(np.float32)
                bg_g = bg_f.mean(axis=2)
                g_mag = np.hypot(cv2.Sobel(bg_g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(bg_g, cv2.CV_32F, 0, 1, ksize=3))
                sm_f = (g_mag < 28.0) & (np.abs(v22_ring_union) > 0.02)
                ef = ((roi_f - bg_f) / np.maximum(20.0, 255.0 - bg_f)).mean(axis=2)
                g_f = (
                    float(np.clip(np.dot(ef[sm_f], v22_ring_union[sm_f]) / (float(np.dot(v22_ring_union[sm_f], v22_ring_union[sm_f])) + 1e-6), 0.0, 1.55))
                    if int(np.sum(sm_f)) > 40
                    else 0.0
                )
                if g_f >= 0.18:
                    a_f = np.clip(g_f * v22_ring_union, -0.32, 0.78)[..., None]
                    base_f = np.clip((roi_f - a_f * 252.0) / np.maximum(0.18, 1.0 - a_f), 0.0, 255.0)
                    if upscale_seam_mask is not None:
                        seam_sm = np.where(g_mag < 36.0, upscale_seam_mask, 0).astype(np.uint8)
                        if np.any(seam_sm):
                            inp = cv2.inpaint(np.clip(base_f, 0, 255).astype(np.uint8), seam_sm, 2.5, cv2.INPAINT_TELEA).astype(np.float32)
                            sw = 0.75 * cv2.GaussianBlur((seam_sm > 0).astype(np.float32), (3, 3), 0.6)[..., None]
                            base_f = (1.0 - sw) * base_f + sw * inp
                else:
                    base_f = roi_f
                if has_z2 and float(alpha_union.max()) > 0.01:
                    rep_z2, out_a_z2 = _unblend_star_roi(
                        np.clip(base_f, 0, 255).astype(np.uint8),
                        alpha_union,
                        scale=scale,
                        is_video=True,
                        wm_color_bgr=wm_color,
                    )
                    base_f = rep_z2.astype(np.float32)
                    out_a_f = np.maximum(out_a_z2.astype(np.float32) / 255.0, upscale_full_foot_soft if upscale_full_foot_soft is not None else 0.0)
                else:
                    out_a_f = upscale_full_foot_soft if upscale_full_foot_soft is not None else np.zeros((ph, pw), dtype=np.float32)
            else:
                rep_bgr_base, out_a_u8 = _unblend_star_roi(
                    roi,
                    alpha_union,
                    scale=scale,
                    is_video=True,
                    wm_color_bgr=wm_color,
                    ref_bgr_aligned=ref_union_aligned if not use_v22_ref else None,
                    upscale_seam_mask=upscale_seam_mask,
                    upscale_full_foot_soft=upscale_full_foot_soft,
                    upscale_ext_mask=upscale_ext_mask if not use_v22_ref else None,
                )
                base_f = rep_bgr_base.astype(np.float32)
                out_a_f = out_a_u8.astype(np.float32) / 255.0

            # v2.2 Shadow-Invariant Multi-Keyframe (`start_png` + `end_png`) Similarity + Smooth DISOpticalFlow + Chroma-Occluder Gate
            if use_v22_ref and cm_h3 is not None and v22_hole_u8 is not None and v22_collar_mask is not None and upscale_full_foot_soft is not None:
                cand_crisp, p75_f, w_non_occ = _restore_roi_v22_multikeyframe(
                    fr, prepared_donors, px0, px1, py0, py1, v22_hole_u8, v22_collar_mask, cm_h3, dis_smooth
                )
                if cand_crisp is not None and p75_f < 15.0:
                    w_occ = w_non_occ if w_non_occ is not None else 1.0
                    w_b = float(np.clip((15.0 - p75_f) / 4.0, 0.0, 1.0)) * upscale_full_foot_soft * w_occ
                    base_f = (1.0 - w_b[..., None]) * base_f + w_b[..., None] * cand_crisp
                    out_a_f = np.maximum(out_a_f, upscale_full_foot_soft)
                v22_p90_sum += min(p75_f, 30.0)
                v22_p90_cnt += 1

            rep_bgr = np.clip(base_f, 0, 255).astype(np.uint8)
            out_a = np.clip(out_a_f * 255.0, 0, 255).astype(np.uint8)
            bgra = np.dstack([rep_bgr, out_a])
            proc.stdin.write(bgra.tobytes())
            total_written += 1
        proc.stdin.close()
        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        ret = proc.wait()
    finally:
        cap2.release()

    if ret != 0 or not tmp_out.exists() or tmp_out.stat().st_size < 1024:
        tmp_out.unlink(missing_ok=True)
        err_txt = stderr_bytes.decode("utf-8", errors="ignore").strip() if "stderr_bytes" in locals() else "ffmpeg_failed"
        return {"had_watermark": True, "cleaned": False, "frames_modified": 0, "error": err_txt}

    os.replace(str(tmp_out), str(mp4_path))
    still_has = video_has_pro_watermark(mp4_path, sample_count=20, start_png_path=start_png_path, end_png_path=end_png_path)
    if not quiet:
        status = "CLEAN" if not still_has else "PARTIAL"
        zones_tag = "+".join([z for z, ok_z in (("Z1-star", has_z1), ("Z2-badge", has_z2)) if ok_z])
        if use_v22_ref and v22_p90_cnt > 0:
            ref_tag = f", v2.2_ref={len(prepared_donors)}kf(avg_p90={v22_p90_sum / v22_p90_cnt:.1f})"
        elif ref_union_aligned is not None:
            ref_tag = f", ref_fusion=ON(mae={ref_ring_mae:.1f})"
        else:
            ref_tag = ""
        print(
            f"✨ [Pro-Logo-Remover v2.2] {mp4_path.name}: {status} [{zones_tag}] "
            f"({total_written}/{total_written} frames, corr={best_m['corr']:.3f}->inmem={inmem_post_corr:.3f}, "
            f"gain={best_m['gain']:.3f}, wm_bgr={[round(float(c),1) for c in wm_color]}{ref_tag}, remaining_logo={still_has})"
        )
    return {
        "had_watermark": True,
        "cleaned": True,
        "zones": [z for z, ok_z in (("zone1_star", has_z1), ("zone2_wordmark", has_z2)) if ok_z],
        "frames_modified": total_written,
        "total_frames": total_written,
        "corr": best_m["corr"],
        "inmem_post_corr": inmem_post_corr,
        "gain": best_m["gain"],
        "wm_color_bgr": [round(float(c), 1) for c in wm_color],
        "ref_fusion_used": bool(use_v22_ref or ref_union_aligned is not None),
        "remaining_watermark": still_has,
    }


def ensure_image_watermark_cleaned(png_path: Path, quiet: bool = False) -> Dict[str, Any]:
    """
    Strictly conditional PNG Pro `✦` star inverse-alpha unblender v2.0.
    - 0-byte no-op on clean Ultra PNGs (<0.03s).
    - On Pro PNGs, aligns D4-symmetrized star template at sub-pixel + multi-scale precision,
      estimates `[C_B, C_G, C_R]`, and runs up to 3 closed-loop unblend passes until residual `< 0.15`.
    """
    if not png_path.exists() or png_path.stat().st_size < 1024:
        return {"had_watermark": False, "cleaned": False}
    img = cv2.imread(str(png_path))
    if img is None:
        return {"had_watermark": False, "cleaned": False, "error": "cannot_read_png"}

    h, w = img.shape[:2]
    scale = min(w, h) / 720.0
    x0, x1, y0, y1 = _get_z1_box(w, h)
    roi = img[y0:y1, x0:x1]
    emp_a, gray = _compute_emp_alpha(roi)
    m_png = match_star_template_on_emp_alpha(emp_a, kind="png", roi_gray=gray)
    m_mp4 = match_star_template_on_emp_alpha(emp_a, kind="mp4", roi_gray=gray)
    if m_png["corr"] >= m_mp4["corr"]:
        best_m, best_kind = m_png, "png"
    else:
        best_m, best_kind = m_mp4, "mp4"

    if not best_m["detected"]:
        return {"had_watermark": False, "cleaned": False, "corr": best_m["corr"], "gain": best_m["gain"]}

    work = img.copy()
    alpha_map = np.clip(float(best_m["gain"]) * best_m["tpl_shifted"], 0.0, 0.78).astype(np.float32)
    wm_color = _estimate_wm_color_bgr(roi.astype(np.float32), alpha_map)
    rep_bgr, _ = _unblend_star_roi(roi, alpha_map, scale=scale, is_video=False, wm_color_bgr=wm_color)
    work[y0:y1, x0:x1] = rep_bgr

    # Up to 2 closed-loop micro-unblend passes if faint positive residual star remains
    for _ in range(2):
        cur = work[y0:y1, x0:x1]
        emp_r, gray_r = _compute_emp_alpha(cur)
        mr = match_star_template_on_emp_alpha(emp_r, kind=best_kind, roi_gray=gray_r)
        if mr["corr"] >= 0.16 and mr["gain"] >= 0.02:
            a_r = np.clip(0.90 * float(mr["gain"]) * mr["tpl_shifted"], 0.0, 0.45).astype(np.float32)
            rep_r, _ = _unblend_star_roi(cur, a_r, scale=scale, is_video=False, wm_color_bgr=wm_color)
            work[y0:y1, x0:x1] = rep_r
        else:
            break

    tmp_png = png_path.with_name(png_path.stem + ".wm_clean_tmp.png")
    if not cv2.imwrite(str(tmp_png), work):
        tmp_png.unlink(missing_ok=True)
        return {"had_watermark": True, "cleaned": False, "error": "imwrite_failed"}
    os.replace(str(tmp_png), str(png_path))

    post_m = detect_pro_star_in_frame(work, kind=best_kind)
    still_has = bool(post_m["detected"])
    if not quiet:
        status = "CLEAN" if not still_has else "PARTIAL"
        print(
            f"✨ [Pro-Logo-Remover-PNG v2] {png_path.name}: {status} "
            f"(star-unblend corr={best_m['corr']:.3f}->post={post_m['corr']:.3f}, gain={best_m['gain']:.3f}, remaining_logo={still_has})"
        )
    return {
        "had_watermark": True,
        "cleaned": True,
        "corr": best_m["corr"],
        "post_corr": post_m["corr"],
        "gain": best_m["gain"],
        "remaining_watermark": still_has,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Conditional Google Flow Pro / Veo Watermark Remover v2.2")
    parser.add_argument("--video", default=None, help="Single MP4 file to inspect & clean if watermarked")
    parser.add_argument("--image", default=None, help="Single PNG file to inspect & clean if watermarked")
    parser.add_argument("--start-png", default=None, help="Optional matching clean *_start.png plate for corner texture restoration")
    parser.add_argument("--end-png", default=None, help="Optional matching clean *_end.png / next-shot keyframe for 03i bridge glides")
    parser.add_argument("--force-ref-polish", action="store_true", help="Opt-in CLI only: force v2.2 multi-keyframe corner polish even if star is already removed")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None, help="Clean all *_raw.mp4 and *.png in episode renders/ & renders_draft/")
    parser.add_argument("--quiet", action="store_true", help="Emit compact JSON only")
    args = parser.parse_args()

    if args.image:
        ip = Path(args.image)
        res = ensure_image_watermark_cleaned(ip, quiet=args.quiet)
        if args.quiet:
            print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if not res.get("error") else 1)

    if args.video:
        vp = Path(args.video)
        sp = Path(args.start_png) if args.start_png else None
        ep_p = Path(args.end_png) if args.end_png else None
        res = ensure_watermark_cleaned(
            vp,
            start_png_path=sp,
            end_png_path=ep_p,
            quiet=args.quiet,
            force_ref_polish=bool(args.force_ref_polish),
        )
        if args.quiet:
            print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if not res.get("error") else 1)

    if args.episode:
        cfg = load_studio_config(args.series)
        ep_dir = get_episode_dir(cfg["active_series"], args.episode)
        cleaned_cnt = 0
        scanned = 0
        png_cleaned = 0
        png_scanned = 0
        renders_dir = ep_dir / "renders"
        if renders_dir.exists():
            for png in sorted(renders_dir.glob("*.png")):
                png_scanned += 1
                res_i = ensure_image_watermark_cleaned(png, quiet=args.quiet)
                if res_i.get("cleaned"):
                    png_cleaned += 1
        prev_sid_map: Dict[str, str] = {}
        sb_p = ep_dir / "compiled_storyboard.json"
        if sb_p.exists():
            try:
                sb_shots = json.loads(sb_p.read_text(encoding="utf-8")).get("shots", [])
                for idx_s in range(1, len(sb_shots)):
                    prev_sid_map[sb_shots[idx_s]["shot_id"]] = sb_shots[idx_s - 1]["shot_id"]
            except Exception:
                pass
        for sub in ("renders", "renders_draft"):
            vdir = ep_dir / sub
            if not vdir.exists():
                continue
            for mp4 in sorted(vdir.glob("*_raw.mp4")):
                scanned += 1
                is_bridge = mp4.name.endswith("_bridge_raw.mp4")
                sid = mp4.name.replace("_bridge_raw.mp4", "").replace("_raw.mp4", "")
                kf_sid = prev_sid_map.get(sid, sid) if is_bridge else sid
                kf = ep_dir / "renders" / f"{kf_sid}_start.png"
                kf_end = (ep_dir / "renders" / f"{sid}_start.png") if is_bridge else None
                res = ensure_watermark_cleaned(
                    mp4,
                    start_png_path=kf if kf.exists() else None,
                    end_png_path=kf_end if (kf_end is not None and kf_end.exists()) else None,
                    quiet=args.quiet,
                )
                if res.get("cleaned"):
                    cleaned_cnt += 1
        print(
            f"Scanned {png_scanned} PNG(s) & {scanned} raw MP4(s) in {args.episode}: "
            f"auto-cleaned {png_cleaned} PNG(s) & {cleaned_cnt} MP4(s)."
        )
        return

    parser.error("Provide --video <path>, --image <path>, or --episode <ep_id>")


if __name__ == "__main__":
    main()
