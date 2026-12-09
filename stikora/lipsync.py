"""Audio-driven mouth animation (amplitude + spectral shape). Real, local, deterministic."""
from __future__ import annotations
import numpy as np

def analyze(x: np.ndarray, sr: int, fps: float):
    """Return list of (open, wide) per video frame. open 0..1, wide 0.5 (round) .. 1.5 (wide)."""
    hop = sr / fps
    n = int(len(x) / hop) + 1
    win = int(hop * 1.6)
    env = np.zeros(n, np.float32)
    cen = np.zeros(n, np.float32)
    freqs = np.fft.rfftfreq(max(win, 64), 1.0 / sr)
    for i in range(n):
        a = int(i * hop - win * 0.3)
        seg = x[max(0, a): max(0, a) + win]
        if len(seg) < 16:
            continue
        env[i] = float(np.sqrt(np.mean(seg ** 2)))
        if env[i] > 1e-4:
            S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), max(win, 64)))
            cen[i] = float((S * freqs[: len(S)]).sum() / (S.sum() + 1e-9))
    ref = np.percentile(env[env > 1e-4], 92) if np.any(env > 1e-4) else 1.0
    e = np.clip(env / (ref + 1e-9), 0, 1.2)
    out = []
    o_prev = 0.0
    for i in range(n):
        target = float(np.clip(e[i] ** 0.65 * 1.05, 0, 1))
        if target < 0.09:
            target = 0.0
        o = o_prev + (target - o_prev) * (0.75 if target > o_prev else 0.45)
        o_prev = o
        c = cen[i]
        wide = 1.0 if c == 0 else float(np.clip(0.55 + (c - 700) / 1800.0, 0.55, 1.5))
        out.append((o, wide))
    return out
