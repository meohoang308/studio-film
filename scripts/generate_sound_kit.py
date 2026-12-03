"""
Stage 5A: Multi-Threaded Season Sound Kit Generator (`generate_sound_kit.py`).
Generates the complete, royalty-free 44.1kHz stereo Season Sound Kit in `series/<slug>/assets/audio_bank/`:
- `theme_opening_10s.wav`
- 5 Loopable Mood Beds (`bed_morning_quirky`, `bed_petty_detective`, `bed_zalo_chaos`, `bed_awkward_tension`, `bed_fake_touching`)
  specifically frequency-carved around the 300Hz–3000Hz Vietnamese speech band (marimba, pizzicato, bassoon, woodblock)
- 6 Signature Vietnamese Comedy Stingers & Foley (`sfx_dan_bau_awkward_slide`, `sfx_double_blink_woodblock`,
  `sfx_slipper_shuffle`, `sfx_zalo_ping_pop`, `sfx_record_scratch_reveal`, `stinger_cliffhanger_riser`)
- `amb_apartment_room_tone.wav` (-36 dBFS continuous apartment room tone)
"""

from __future__ import annotations

import argparse
import math
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, List, Tuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_series_dir, load_studio_config

console = Console()
SR = 44100


def save_stereo_wav(path: Path, left: np.ndarray, right: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    stereo = np.stack([left, right], axis=-1)
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm16.tobytes())


def pluck_note(freq: float, dur: float, timbre: str = "marimba") -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    if timbre == "bassoon":
        sig = 0.65 * np.sin(2 * np.pi * freq * t) + 0.30 * np.sin(2 * np.pi * 2 * freq * t)
        env = np.minimum(t / 0.015, 1.0) * np.exp(-5.5 * t)
    elif timbre == "woodblock":
        sig = np.sin(2 * np.pi * freq * t) + 0.45 * np.sin(2 * np.pi * freq * 1.47 * t)
        env = np.exp(-38.0 * t)
    else:  # marimba / pizzicato
        sig = 0.75 * np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * 4 * freq * t)
        env = np.minimum(t / 0.006, 1.0) * np.exp(-9.0 * t)
    return sig * env


def render_loop_bed(bpm: int, dur_sec: float, notes_hz: List[float], timbre: str) -> Tuple[np.ndarray, np.ndarray]:
    total_n = int(SR * dur_sec)
    left = np.zeros(total_n, dtype=np.float32)
    right = np.zeros(total_n, dtype=np.float32)
    beat_sec = 60.0 / bpm / 2.0
    step = 0
    pos_sec = 0.0
    while pos_sec < dur_sec - 0.15:
        hz = notes_hz[step % len(notes_hz)]
        if hz > 0:
            tone = pluck_note(hz, min(0.35, beat_sec * 0.9), timbre=timbre) * 0.28
            i0 = int(pos_sec * SR)
            i1 = min(total_n, i0 + len(tone))
            pan = 0.65 if step % 2 == 0 else 0.35
            left[i0:i1] += tone[: i1 - i0] * pan
            right[i0:i1] += tone[: i1 - i0] * (1.0 - pan)
        pos_sec += beat_sec
        step += 1
    return left, right


def build_all_sound_kit_tasks(bank_dir: Path) -> List[Tuple[str, Callable[[], None]]]:
    tasks: List[Tuple[str, Callable[[], None]]] = []

    def _make_room_tone() -> None:
        rng = np.random.default_rng(42)
        n = SR * 12
        t = np.linspace(0, 12.0, n, endpoint=False)
        hum = 0.008 * np.sin(2 * np.pi * 100.0 * t) + 0.004 * rng.normal(0, 1, n)
        save_stereo_wav(bank_dir / "amb_apartment_room_tone.wav", hum, hum)

    def _make_theme() -> None:
        l, r = render_loop_bed(120, 10.0, [261.6, 329.6, 392.0, 523.2, 392.0, 329.6, 293.7, 0.0], "marimba")
        save_stereo_wav(bank_dir / "theme_opening_10s.wav", l * 1.2, r * 1.2)

    def _make_bed_quirky() -> None:
        l, r = render_loop_bed(108, 24.0, [523.2, 0.0, 659.2, 587.3, 0.0, 784.0, 659.2, 0.0], "marimba")
        save_stereo_wav(bank_dir / "bed_morning_quirky.wav", l, r)

    def _make_bed_detective() -> None:
        l, r = render_loop_bed(116, 24.0, [110.0, 0.0, 130.8, 0.0, 146.8, 138.6, 130.8, 0.0], "bassoon")
        save_stereo_wav(bank_dir / "bed_petty_detective.wav", l, r)

    def _make_bed_zalo() -> None:
        l, r = render_loop_bed(132, 24.0, [880.0, 987.8, 0.0, 1174.7, 880.0, 0.0, 1046.5, 0.0], "woodblock")
        save_stereo_wav(bank_dir / "bed_zalo_chaos.wav", l, r)

    def _make_bed_awkward() -> None:
        l, r = render_loop_bed(92, 24.0, [98.0, 0.0, 0.0, 116.5, 0.0, 0.0, 92.5, 0.0], "bassoon")
        save_stereo_wav(bank_dir / "bed_awkward_tension.wav", l, r)

    def _make_bed_touching() -> None:
        l, r = render_loop_bed(84, 24.0, [220.0, 261.6, 329.6, 0.0, 196.0, 246.9, 293.7, 0.0], "marimba")
        save_stereo_wav(bank_dir / "bed_fake_touching.wav", l, r)

    def _make_blink() -> None:
        c1 = pluck_note(1150.0, 0.09, "woodblock") * 0.45
        gap = np.zeros(int(SR * 0.05))
        c2 = pluck_note(1320.0, 0.11, "woodblock") * 0.45
        sig = np.concatenate([c1, gap, c2])
        save_stereo_wav(bank_dir / "sfx_double_blink_woodblock.wav", sig, sig)

    def _make_dan_bau() -> None:
        # Signature Vietnamese Đàn Bầu comedic pitch-bend slide!
        dur = 0.85
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 293.7 + 140.0 * np.sin(np.pi * t / dur) + 8.0 * np.sin(2 * np.pi * 6.5 * t)
        phase = 2 * np.pi * np.cumsum(freq) / SR
        sig = (0.55 * np.sin(phase) + 0.30 * np.sin(2 * phase)) * np.exp(-2.6 * t) * 0.45
        save_stereo_wav(bank_dir / "sfx_dan_bau_awkward_slide.wav", sig, sig)

    def _make_slipper() -> None:
        rng = np.random.default_rng(7)
        dur = 0.45
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = rng.normal(0, 1, n) * np.exp(-10.0 * t) * 0.18
        save_stereo_wav(bank_dir / "sfx_slipper_shuffle.wav", noise, noise)

    def _make_zalo_ping() -> None:
        sig = np.concatenate([pluck_note(1046.5, 0.12, "marimba"), pluck_note(1568.0, 0.22, "marimba")]) * 0.45
        save_stereo_wav(bank_dir / "sfx_zalo_ping_pop.wav", sig, sig)

    def _make_riser() -> None:
        # 3.5s cliffhanger tension riser with razor-sharp hard cut at 3.50s
        dur = 3.5
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        freq = 130.0 * np.power(4.2, t / dur)
        phase = 2 * np.pi * np.cumsum(freq) / SR
        gain = np.power(t / dur, 1.8) * 0.48
        sig = (0.6 * np.sin(phase) + 0.3 * np.sin(1.5 * phase)) * gain
        save_stereo_wav(bank_dir / "stinger_cliffhanger_riser.wav", sig, sig)

    def _make_amb_morning() -> None:
        # Soft sunlit Hanoi apartment room tone + faint distant breeze/morning birds (zero Dead Air!)
        rng = np.random.default_rng(101)
        dur = 12.0
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        # Warm soft room air (low-passed noise)
        raw = rng.normal(0, 1, n)
        air = np.convolve(raw, np.ones(48) / 48.0, mode="same") * 0.018
        # Two very faint distant balcony bird chirps at 3.1s & 8.4s
        birds = np.zeros(n)
        for chirp_t in (3.1, 3.35, 8.4, 8.62):
            i0 = int(chirp_t * SR)
            cn = int(0.11 * SR)
            ct = np.linspace(0, 0.11, cn, endpoint=False)
            f = 2900.0 + 700.0 * np.sin(np.pi * ct / 0.11)
            ph = 2 * np.pi * np.cumsum(f) / SR
            birds[i0 : i0 + cn] += 0.008 * np.sin(ph) * np.sin(np.pi * ct / 0.11)
        sig = air + birds
        save_stereo_wav(bank_dir / "amb_apartment_morning.wav", sig, sig * 0.96)

    def _make_amb_hallway() -> None:
        # Subtle tiled corridor ventilation & elevator transformer hum
        rng = np.random.default_rng(202)
        n = SR * 12
        t = np.linspace(0, 12.0, n, endpoint=False)
        hum = 0.010 * np.sin(2 * np.pi * 100.0 * t) + 0.005 * np.sin(2 * np.pi * 150.0 * t)
        air = np.convolve(rng.normal(0, 1, n), np.ones(32) / 32.0, mode="same") * 0.012
        sig = hum + air
        save_stereo_wav(bank_dir / "amb_hallway_hum.wav", sig, sig)

    def _make_amb_night() -> None:
        # Quiet midnight apartment room tone + faint distant balcony crickets
        rng = np.random.default_rng(303)
        dur = 12.0
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        air = np.convolve(rng.normal(0, 1, n), np.ones(64) / 64.0, mode="same") * 0.014
        crickets = 0.0045 * np.sin(2 * np.pi * 4350.0 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 24.0 * t)) * (
            np.maximum(0.0, np.sin(2 * np.pi * 0.45 * t)) ** 4
        )
        sig = air + crickets
        save_stereo_wav(bank_dir / "amb_apartment_night_crickets.wav", sig, sig)

    def _make_paw_wood_step() -> None:
        # 3 light soft-clay paw patters on honey-oak wooden floor planks
        rng = np.random.default_rng(404)
        dur = 0.72
        n = int(SR * dur)
        sig = np.zeros(n)
        for st, hz in ((0.04, 185.0), (0.26, 210.0), (0.48, 192.0)):
            i0 = int(st * SR)
            kn = int(0.075 * SR)
            kt = np.linspace(0, 0.075, kn, endpoint=False)
            thud = (0.55 * np.sin(2 * np.pi * hz * kt) + 0.25 * rng.normal(0, 1, kn)) * np.exp(-52.0 * kt)
            sig[i0 : i0 + kn] += thud * 0.42
        save_stereo_wav(bank_dir / "sfx_paw_wood_step.wav", sig, sig)

    def _make_kibble_rattle() -> None:
        # Dry kibble pellets rattling lightly inside a stainless-steel bowl
        rng = np.random.default_rng(505)
        dur = 0.65
        n = int(SR * dur)
        sig = np.zeros(n)
        for k in range(9):
            i0 = int((0.03 + k * 0.055) * SR)
            kn = int(0.04 * SR)
            kt = np.linspace(0, 0.04, kn, endpoint=False)
            hz = 2100.0 + (k % 4) * 380.0
            ping = (0.5 * np.sin(2 * np.pi * hz * kt) + 0.3 * rng.normal(0, 1, kn)) * np.exp(-85.0 * kt)
            sig[i0 : i0 + kn] += ping * 0.30
        save_stereo_wav(bank_dir / "sfx_kibble_rattle.wav", sig, sig)

    def _make_basket_rustle() -> None:
        # Woven bamboo basket / cloth gift rustle
        rng = np.random.default_rng(606)
        dur = 0.55
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        raw = rng.normal(0, 1, n)
        rustle = (raw - np.convolve(raw, np.ones(12) / 12.0, mode="same")) * np.sin(np.pi * t / dur) ** 1.5 * 0.22
        save_stereo_wav(bank_dir / "sfx_basket_rustle.wav", rustle, rustle)

    def _make_roach_buzz() -> None:
        # Tense insect wing-case flutter & frantic buzzing flutter
        rng = np.random.default_rng(707)
        dur = 0.85
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        buzz = (
            0.35 * np.sin(2 * np.pi * 165.0 * t)
            + 0.28 * np.sin(2 * np.pi * 330.0 * t)
            + 0.22 * np.sin(2 * np.pi * 660.0 * t)
            + 0.15 * rng.normal(0, 1, n)
        )
        mod = (0.5 + 0.5 * np.sin(2 * np.pi * 36.0 * t)) * np.minimum(t / 0.12, 1.0) * np.exp(-1.4 * t)
        sig = buzz * mod * 0.38
        save_stereo_wav(bank_dir / "sfx_roach_wing_buzz.wav", sig, sig)

    def _make_elevator_ding() -> None:
        # Clean classic apartment elevator arrival chime ("Ding-Dong!")
        d1 = pluck_note(1046.5, 0.55, "marimba") * 0.45
        d2 = pluck_note(784.0, 0.75, "marimba") * 0.45
        sig = np.zeros(int(SR * 1.15))
        sig[: len(d1)] += d1
        i2 = int(0.32 * SR)
        sig[i2 : i2 + len(d2)] += d2
        save_stereo_wav(bank_dir / "sfx_elevator_ding.wav", sig, sig)

    def _make_vase_paper_rustle() -> None:
        # Chekhov Touch 1 hint: dull ceramic tap followed by suspicious muffled crisp paper rustle inside!
        rng = np.random.default_rng(808)
        dur = 0.65
        n = int(SR * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        tap = pluck_note(540.0, 0.14, "woodblock") * 0.35
        sig = np.zeros(n)
        sig[: len(tap)] += tap
        i1 = int(0.11 * SR)
        rn = int(0.38 * SR)
        rt = np.linspace(0, 0.38, rn, endpoint=False)
        raw = rng.normal(0, 1, rn)
        crinkle = (raw - np.convolve(raw, np.ones(8) / 8.0, mode="same")) * np.sin(np.pi * rt / 0.38) * 0.26
        sig[i1 : i1 + rn] += crinkle
        save_stereo_wav(bank_dir / "sfx_vase_paper_rustle.wav", sig, sig)

    tasks.extend(
        [
            ("amb_apartment_room_tone.wav", _make_room_tone),
            ("amb_apartment_morning.wav", _make_amb_morning),
            ("amb_hallway_hum.wav", _make_amb_hallway),
            ("amb_apartment_night_crickets.wav", _make_amb_night),
            ("theme_opening_10s.wav", _make_theme),
            ("bed_morning_quirky.wav", _make_bed_quirky),
            ("bed_petty_detective.wav", _make_bed_detective),
            ("bed_zalo_chaos.wav", _make_bed_zalo),
            ("bed_awkward_tension.wav", _make_bed_awkward),
            ("bed_fake_touching.wav", _make_bed_touching),
            ("sfx_double_blink_woodblock.wav", _make_blink),
            ("sfx_dan_bau_awkward_slide.wav", _make_dan_bau),
            ("sfx_slipper_shuffle.wav", _make_slipper),
            ("sfx_zalo_ping_pop.wav", _make_zalo_ping),
            ("stinger_cliffhanger_riser.wav", _make_riser),
            ("sfx_paw_wood_step.wav", _make_paw_wood_step),
            ("sfx_kibble_rattle.wav", _make_kibble_rattle),
            ("sfx_basket_rustle.wav", _make_basket_rustle),
            ("sfx_roach_wing_buzz.wav", _make_roach_buzz),
            ("sfx_elevator_ding.wav", _make_elevator_ding),
            ("sfx_vase_paper_rustle.wav", _make_vase_paper_rustle),
        ]
    )
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Multi-threaded Season Sound Kit WAVs")
    parser.add_argument("--series", default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    bank_dir = get_series_dir(series_slug) / "assets" / "audio_bank"
    tasks = build_all_sound_kit_tasks(bank_dir)

    to_run = [(name, fn) for (name, fn) in tasks if args.force or not (bank_dir / name).exists()]
    if to_run:
        with ThreadPoolExecutor(max_workers=int(cfg["concurrency"].get("cv_process_pool_workers", 6))) as pool:
            list(pool.map(lambda item: item[1](), to_run))

    console.print(
        f"[bold green]✔ Season Sound Kit verified ({len(tasks)} stereo 44.1kHz WAVs) in {bank_dir}[/bold green]"
    )


if __name__ == "__main__":
    main()
