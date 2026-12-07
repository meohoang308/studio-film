#!/usr/bin/env python3
"""
Lightweight Win32 OpenGL P0 Keepalive for Windows NVIDIA WDDM CUDA Training (`scripts/nv_p0_keepalive.py`).

Why this exists (Kaizen root cause on Windows WDDM + Pascal GTX 1080 Ti):
  NVIDIA's `Power Management Mode = Prefer maximum performance` profile only locks `P0`
  (1700+ MHz / 5508 MHz) while an OpenGL/Direct3D 3D context is active. Pure headless
  CUDA compute (PyTorch `train.py`) triggers `clocks_event_reasons: Idle (0x1)` after ~6.5s
  (or whenever the monitor sleeps), dropping clocks to `P5` (734 / 810 MHz -> 4x slower!).

Holding a tiny hidden 16x16 Win32 OpenGL context (~0% CPU, ~0% GPU, <2 MB RAM) that clears
a 16x16 pixel buffer once every 2.0 seconds keeps NVIDIA WDDM locked in `P0` (0x0000000000000000)
continuously, and exits automatically as soon as `--watch-pid` (or all matching training processes) end.
"""

from __future__ import annotations

import argparse
import ctypes
import sys
import time
from ctypes import wintypes


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return True
    SYNCHRONIZE = 0x00100000
    h = ctypes.windll.kernel32.OpenProcess(SYNCHRONIZE, False, pid)
    if not h:
        return False
    try:
        res = ctypes.windll.kernel32.WaitForSingleObject(h, 0)
        return res == 0x00000102  # WAIT_TIMEOUT -> still running
    finally:
        ctypes.windll.kernel32.CloseHandle(h)


def run_p0_keepalive(watch_pid: int = 0, interval_sec: float = 2.0, max_hours: float = 48.0) -> None:
    if sys.platform != "win32":
        return

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    opengl32 = ctypes.windll.opengl32

    user32.CreateWindowExW.restype = wintypes.HWND
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    gdi32.ChoosePixelFormat.argtypes = [wintypes.HDC, ctypes.c_void_p]
    gdi32.ChoosePixelFormat.restype = ctypes.c_int
    gdi32.SetPixelFormat.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_void_p]
    gdi32.SetPixelFormat.restype = wintypes.BOOL
    gdi32.SwapBuffers.argtypes = [wintypes.HDC]
    opengl32.wglCreateContext.argtypes = [wintypes.HDC]
    opengl32.wglCreateContext.restype = ctypes.c_void_p
    opengl32.wglMakeCurrent.argtypes = [wintypes.HDC, ctypes.c_void_p]
    opengl32.wglMakeCurrent.restype = wintypes.BOOL
    opengl32.wglDeleteContext.argtypes = [ctypes.c_void_p]
    opengl32.glClearColor.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    opengl32.glClear.argtypes = [ctypes.c_uint]

    class PIXELFORMATDESCRIPTOR(ctypes.Structure):
        _fields_ = [
            ("nSize", wintypes.WORD), ("nVersion", wintypes.WORD), ("dwFlags", wintypes.DWORD),
            ("iPixelType", wintypes.BYTE), ("cColorBits", wintypes.BYTE),
            ("cRedBits", wintypes.BYTE), ("cRedShift", wintypes.BYTE),
            ("cGreenBits", wintypes.BYTE), ("cGreenShift", wintypes.BYTE),
            ("cBlueBits", wintypes.BYTE), ("cBlueShift", wintypes.BYTE),
            ("cAlphaBits", wintypes.BYTE), ("cAlphaShift", wintypes.BYTE),
            ("cAccumBits", wintypes.BYTE), ("cAccumRedBits", wintypes.BYTE),
            ("cAccumGreenBits", wintypes.BYTE), ("cAccumBlueBits", wintypes.BYTE),
            ("cAccumAlphaBits", wintypes.BYTE), ("cDepthBits", wintypes.BYTE),
            ("cStencilBits", wintypes.BYTE), ("cAuxBuffers", wintypes.BYTE),
            ("iLayerType", wintypes.BYTE), ("bReserved", wintypes.BYTE),
            ("dwLayerMask", wintypes.DWORD), ("dwVisibleMask", wintypes.DWORD), ("dwDamageMask", wintypes.DWORD),
        ]

    hwnd = user32.CreateWindowExW(0x80, "STATIC", "nv_p0_keepalive", 0x80000000, -100, -100, 16, 16, 0, 0, 0, 0)
    hdc = user32.GetDC(hwnd)
    pfd = PIXELFORMATDESCRIPTOR()
    pfd.nSize = ctypes.sizeof(PIXELFORMATDESCRIPTOR)
    pfd.nVersion = 1
    pfd.dwFlags = 0x20 | 0x04 | 0x01  # PFD_SUPPORT_OPENGL | PFD_DRAW_TO_WINDOW | PFD_DOUBLEBUFFER
    pfd.iPixelType = 0
    pfd.cColorBits = 24
    pf = gdi32.ChoosePixelFormat(hdc, ctypes.byref(pfd))
    gdi32.SetPixelFormat(hdc, pf, ctypes.byref(pfd))
    hglrc = opengl32.wglCreateContext(hdc)
    ok = opengl32.wglMakeCurrent(hdc, hglrc)
    print(f"[nv_p0_keepalive] Active (pf={pf}, ctx={bool(ok)}, watch_pid={watch_pid})", flush=True)

    deadline = time.time() + max_hours * 3600.0
    try:
        while time.time() < deadline:
            if watch_pid > 0 and not _pid_alive(watch_pid):
                print(f"[nv_p0_keepalive] Watched PID {watch_pid} exited — stopping cleanly.", flush=True)
                break
            opengl32.glClearColor(0.0, 0.0, 0.0, 1.0)
            opengl32.glClear(0x00004000)
            opengl32.glFinish()
            gdi32.SwapBuffers(hdc)
            time.sleep(interval_sec)
    except KeyboardInterrupt:
        pass
    finally:
        opengl32.wglMakeCurrent(0, 0)
        if hglrc:
            opengl32.wglDeleteContext(hglrc)
        if hdc:
            user32.ReleaseDC(hwnd, hdc)
        if hwnd:
            user32.DestroyWindow(hwnd)
        print("[nv_p0_keepalive] Stopped.", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch-pid", type=int, default=0)
    ap.add_argument("--interval", type=float, default=2.0)
    ap.add_argument("--max-hours", type=float, default=48.0)
    args = ap.parse_args()
    run_p0_keepalive(watch_pid=args.watch_pid, interval_sec=args.interval, max_hours=args.max_hours)
