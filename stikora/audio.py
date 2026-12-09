"""Offline procedural sound: effects, ambience and generative music. numpy only (original, royalty-free)."""
from __future__ import annotations
import math
import numpy as np

SR = 44100

def _rng(seed):
    return np.random.default_rng(abs(hash(str(seed))) % (2 ** 32))

def t_axis(dur, sr=SR):
    return np.arange(int(dur * sr), dtype=np.float32) / sr

def filt(x, lo=None, hi=None, sr=SR):
    """FFT band filter with soft edges (lo = high-pass corner, hi = low-pass corner)."""
    n = len(x)
    if n == 0:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    m = np.ones_like(f)
    if lo:
        m *= 1.0 / (1.0 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi:
        m *= 1.0 / (1.0 + (f / hi) ** 4)
    return np.fft.irfft(X * m, n).astype(np.float32)

def noise(dur, seed=0, sr=SR):
    return _rng(seed).standard_normal(int(dur * sr)).astype(np.float32)

def adsr(n, a=0.01, d=0.1, s=0.6, r=0.1, sr=SR):
    a_, d_, r_ = int(a * sr), int(d * sr), int(r * sr)
    e = np.ones(n, dtype=np.float32) * s
    a_ = min(a_, n)
    if a_ > 0:
        e[:a_] = np.linspace(0, 1, a_)
    dd = min(d_, max(0, n - a_))
    if dd > 0:
        e[a_:a_ + dd] = np.linspace(1, s, dd)
    r_ = min(r_, n)
    if r_ > 0:
        e[n - r_:] *= np.linspace(1, 0, r_)
    return e

def expdecay(n, tau, sr=SR):
    return np.exp(-np.arange(n, dtype=np.float32) / (tau * sr))

def fit(x, dur, sr=SR):
    n = int(dur * sr)
    if len(x) >= n:
        return x[:n]
    return np.pad(x, (0, n - len(x)))

def norm(x, peak=0.9):
    m = float(np.max(np.abs(x))) if len(x) else 0
    return x * (peak / m) if m > 1e-9 else x

def loopable(x, fade=0.4, sr=SR):
    f = int(fade * sr)
    if len(x) < 2 * f + 10:
        return x
    y = x.copy()
    w = np.linspace(0, 1, f, dtype=np.float32)
    y[:f] = x[:f] * w + x[-f:] * (1 - w)
    return y[:-f]

def tile_to(x, dur, sr=SR):
    n = int(dur * sr)
    if len(x) == 0:
        return np.zeros(n, np.float32)
    reps = n // len(x) + 1
    return np.tile(x, reps)[:n]

def reverb(x, wet=0.25, tail=1.4, sr=SR, seed=3):
    n = int(tail * sr)
    ir = _rng(seed).standard_normal(n).astype(np.float32) * expdecay(n, tail / 4.0, sr)
    ir = filt(ir, 200, 6000, sr)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    size = len(x) + n
    nfft = 1 << (size - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)].astype(np.float32)
    return x * (1 - wet) + y * wet * 2.2

# ---------------------------------------------------------------- effects
SURFACE = {   # (body freq, noise hi cutoff, noise amount, decay s, gain)
    "concrete": (110, 3500, 0.55, 0.06, 1.0), "tile": (140, 5000, 0.5, 0.07, 1.0), "wood": (95, 1800, 0.35, 0.09, 1.0),
    "grass": (70, 900, 0.8, 0.10, 0.7), "gravel": (90, 4500, 1.0, 0.11, 0.9), "sand": (60, 700, 0.9, 0.12, 0.6),
    "stone": (120, 3000, 0.5, 0.08, 1.0), "snow": (55, 600, 1.0, 0.14, 0.55), "metal": (180, 7000, 0.45, 0.12, 0.9), "water": (80, 2500, 1.0, 0.18, 0.8),
}

def footstep(surface="concrete", seed=0, heavy=1.0):
    f0, hi, na, tau, g = SURFACE.get(surface, SURFACE["concrete"])
    n = int(0.28 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    r = _rng(("fs", seed))
    body = np.sin(2 * np.pi * (f0 * (1 + 0.1 * r.random())) * t * (1 - 0.4 * t)) * expdecay(n, tau * 0.8)
    nz = filt(r.standard_normal(n).astype(np.float32), 150, hi * (0.8 + 0.4 * r.random())) * expdecay(n, tau)
    return (body * (1 - na * 0.5) + nz * na) * g * heavy

def impact(kind="punch", seed=0):
    r = _rng(("imp", kind, seed))
    dur = {"punch": 0.3, "kick": 0.34, "slap": 0.22, "thud": 0.45, "hit": 0.3, "slam": 0.7, "bonk": 0.35}.get(kind, 0.3)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = {"punch": 95, "kick": 80, "slap": 220, "thud": 60, "hit": 120, "slam": 50, "bonk": 330}.get(kind, 95)
    body = np.sin(2 * np.pi * f * t * (1 - 1.2 * t)) * expdecay(n, 0.09)
    snap = filt(r.standard_normal(n).astype(np.float32), 800, 7000) * expdecay(n, 0.025 if kind != "slap" else 0.05)
    return body * 0.9 + snap * (0.8 if kind in ("punch", "slap", "hit") else 0.45)

def whoosh(dur=0.5, seed=0):
    n = int(dur * SR)
    x = noise(dur, ("wh", seed))
    sweep = np.zeros(n, np.float32)
    blocks = 14
    for i in range(blocks):
        a, b = int(n * i / blocks), int(n * (i + 1) / blocks)
        c = 400 + 3200 * math.sin(math.pi * (i + 0.5) / blocks)
        sweep[a:b] = filt(x[a:b], c * 0.5, c * 1.6)
    return sweep * np.sin(np.linspace(0, np.pi, n)) ** 1.5 * 2.0

def door(kind="close", seed=0):
    r = _rng(("door", kind, seed))
    dur = 0.9 if kind in ("open", "creak") else 0.6
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    if kind == "creak":
        f = 180 + 120 * np.sin(t * 5) + 150 * t
        return (np.sign(np.sin(np.cumsum(2 * np.pi * f / SR))) * 0.25 + noise(dur, "cr") * 0.05) * np.sin(np.linspace(0, np.pi, n)) * 0.8
    if kind == "open":
        latch = impact("hit", 1)[: int(0.1 * SR)]
        base = np.zeros(n, np.float32)
        base[: len(latch)] += latch * 0.6
        base += filt(r.standard_normal(n).astype(np.float32), 200, 1200) * np.sin(np.linspace(0, np.pi, n)) * 0.15
        return base
    slam = impact("slam", 2)
    return fit(slam, dur) + fit(filt(r.standard_normal(n).astype(np.float32), 100, 900) * expdecay(n, 0.1), dur) * 0.5

def knock(n_times=3, gap=0.22, seed=0):
    out = np.zeros(int((n_times * gap + 0.3) * SR), np.float32)
    for i in range(n_times):
        h = impact("bonk", i + seed)
        a = int(i * gap * SR)
        out[a:a + len(h)] += h * 0.9
    return out

def glass_break(seed=0):
    n = int(1.2 * SR)
    r = _rng(("glass", seed))
    x = filt(r.standard_normal(n).astype(np.float32), 2500, 12000) * expdecay(n, 0.12)
    for i in range(26):
        a = int(r.random() * 0.8 * SR)
        f = 2500 + 5000 * r.random()
        m = int(0.08 * SR)
        tt = np.arange(m, dtype=np.float32) / SR
        x[a:a + m] += np.sin(2 * np.pi * f * tt)[: n - a] * expdecay(m, 0.02)[: n - a] * 0.25
    return x

def explosion(seed=0):
    n = int(2.2 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    r = _rng(("boom", seed))
    low = filt(r.standard_normal(n).astype(np.float32), None, 220) * expdecay(n, 0.6) * 3.0
    sub = np.sin(2 * np.pi * 45 * t * (1 - 0.25 * t)) * expdecay(n, 0.5)
    crack = filt(r.standard_normal(n).astype(np.float32), 600, 8000) * expdecay(n, 0.08)
    return norm(low + sub + crack * 0.6, 0.95)

def thunder(seed=0):
    n = int(4.0 * SR)
    r = _rng(("thun", seed))
    x = filt(r.standard_normal(n).astype(np.float32), 30, 350)
    env = np.zeros(n, np.float32)
    env += (np.arange(n) < int(0.15 * SR)).astype(np.float32) * 0.0
    env = np.minimum(np.arange(n) / (0.25 * SR), 1) * expdecay(n, 1.1)
    roll = 0.6 + 0.4 * np.sin(np.arange(n) / SR * 9 + r.random() * 6)
    return norm(x * env * roll, 0.9)

def beep(freq=880, dur=0.12, n=1, gap=0.1):
    out = []
    for _ in range(n):
        t = t_axis(dur)
        out.append(np.sin(2 * np.pi * freq * t) * adsr(len(t), 0.005, 0.02, 0.8, 0.03) * 0.5)
        out.append(np.zeros(int(gap * SR), np.float32))
    return np.concatenate(out)

def bell(freq=660, dur=2.0):
    t = t_axis(dur)
    x = sum(a * np.sin(2 * np.pi * freq * r_ * t) * expdecay(len(t), d) for r_, a, d in ((1, 1, 0.8), (2.76, 0.5, 0.5), (5.4, 0.25, 0.3), (8.9, 0.12, 0.2)))
    return x * 0.4

def phone_ring(dur=2.0):
    t = t_axis(dur)
    gate = ((t % 1.0) < 0.35).astype(np.float32) * (1 if True else 0)
    ring = np.sin(2 * np.pi * 1400 * t) * 0.5 + np.sin(2 * np.pi * 1000 * t) * 0.5
    return ring * gate * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 20 * t))) * 0.35

def car_horn(dur=0.7):
    t = t_axis(dur)
    return (np.sin(2 * np.pi * 420 * t) + np.sin(2 * np.pi * 530 * t)) * adsr(len(t), 0.01, 0.02, 0.9, 0.08) * 0.3

def heartbeat(dur=4.0, bpm=70):
    out = np.zeros(int(dur * SR), np.float32)
    beat = 60.0 / bpm
    t = 0.0
    while t < dur:
        for off, g in ((0.0, 1.0), (0.22 * beat * 1.1, 0.7)):
            a = int((t + off) * SR)
            n = int(0.18 * SR)
            tt = np.arange(n, dtype=np.float32) / SR
            h = np.sin(2 * np.pi * 55 * tt) * expdecay(n, 0.05) * g
            m = min(n, len(out) - a)
            if m > 0:
                out[a:a + m] += h[:m]
        t += beat
    return out

def typing_keys(dur=2.0, seed=0):
    out = np.zeros(int(dur * SR), np.float32)
    r = _rng(("type", seed))
    t = 0.05
    while t < dur - 0.05:
        a = int(t * SR)
        n = int(0.04 * SR)
        k = filt(r.standard_normal(n).astype(np.float32), 1500, 7000) * expdecay(n, 0.01)
        out[a:a + n] += k[: len(out) - a] * (0.4 + 0.3 * r.random())
        t += 0.07 + 0.12 * r.random()
    return out

def page_flip(seed=0):
    return filt(noise(0.35, ("pg", seed)), 1500, 9000) * np.sin(np.linspace(0, np.pi, int(0.35 * SR))) ** 2 * 0.6

def splash(seed=0):
    n = int(0.9 * SR)
    return filt(noise(0.9, ("spl", seed)), 300, 6000) * (np.minimum(np.arange(n) / 600, 1) * expdecay(n, 0.25)) * 1.4

def sword_clash(seed=0):
    t = t_axis(1.2)
    x = sum(a * np.sin(2 * np.pi * f * t) * expdecay(len(t), d) for f, a, d in ((1800, 1, 0.5), (2900, 0.6, 0.35), (4300, 0.35, 0.25), (6100, 0.2, 0.2)))
    return (x * 0.35 + filt(noise(1.2, ("sw", seed)), 3000, 9000) * expdecay(len(t), 0.03) * 0.5)

def applause(dur=3.0, seed=0):
    r = _rng(("app", seed))
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    for _ in range(int(dur * 90)):
        a = int(r.random() * (n - 800))
        out[a:a + 600] += filt(r.standard_normal(600).astype(np.float32), 800, 6000) * expdecay(600, 0.004) * (0.4 + r.random() * 0.6)
    return out * np.minimum(np.linspace(0, 6, n), 1) * np.minimum(np.linspace(6, 0, n), 1) * 0.5

def camera_click():
    return np.concatenate([impact("bonk", 3)[: int(0.04 * SR)] * 0.7, np.zeros(int(0.05 * SR), np.float32), impact("bonk", 4)[: int(0.05 * SR)] * 0.5])

def jump_land(surface="concrete"):
    return footstep(surface, 11, 1.7)

def cloth(seed=0):
    return filt(noise(0.3, ("cl", seed)), 400, 3000) * np.sin(np.linspace(0, np.pi, int(0.3 * SR))) * 0.25

SFX = {
    "footstep": lambda o: footstep(o.get("surface", "concrete"), o.get("seed", 0)),
    "punch": lambda o: impact("punch", o.get("seed", 0)), "kick": lambda o: impact("kick", o.get("seed", 0)),
    "slap": lambda o: impact("slap", o.get("seed", 0)), "thud": lambda o: impact("thud", o.get("seed", 0)),
    "hit": lambda o: impact("hit", o.get("seed", 0)), "slam": lambda o: impact("slam", o.get("seed", 0)), "bonk": lambda o: impact("bonk", o.get("seed", 0)),
    "whoosh": lambda o: whoosh(o.get("dur", 0.5)), "door_open": lambda o: door("open"), "door_close": lambda o: door("close"),
    "door_creak": lambda o: door("creak"), "knock": lambda o: knock(int(o.get("count", 3))), "glass_break": lambda o: glass_break(),
    "explosion": lambda o: explosion(), "thunder": lambda o: thunder(), "beep": lambda o: beep(o.get("freq", 880), 0.12, int(o.get("count", 1))),
    "bell": lambda o: bell(o.get("freq", 660)), "phone_ring": lambda o: phone_ring(o.get("dur", 2.0)), "horn": lambda o: car_horn(),
    "heartbeat": lambda o: heartbeat(o.get("dur", 4.0), o.get("bpm", 70)), "typing": lambda o: typing_keys(o.get("dur", 2.0)),
    "page_flip": lambda o: page_flip(), "splash": lambda o: splash(), "sword_clash": lambda o: sword_clash(), "applause": lambda o: applause(o.get("dur", 3.0)),
    "camera_click": lambda o: camera_click(), "jump_land": lambda o: jump_land(o.get("surface", "concrete")), "cloth": lambda o: cloth(),
}

# ---------------------------------------------------------------- ambience (loops)
def ambience(kind, dur, seed=0):
    dur0 = min(max(dur + 1.0, 6.0), 14.0)
    n = int(dur0 * SR)
    r = noise(dur0, ("amb", kind, seed))
    t = t_axis(dur0)
    if kind == "rain":
        x = filt(r, 600, 9000) * 0.5 + filt(noise(dur0, "r2"), 80, 400) * 0.15
    elif kind == "wind":
        sweep = 0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t + 1.0) * np.sin(2 * np.pi * 0.27 * t)
        x = filt(r, 120, 1400) * (0.35 + 0.65 * sweep)
    elif kind == "city":
        x = filt(r, 60, 700) * 0.35 + filt(noise(dur0, "c2"), 700, 3000) * 0.06
        rr = _rng(("city", seed))
        for _ in range(int(dur0 / 3)):
            a = int(rr.random() * (n - SR))
            h = car_horn(0.35) * 0.15
            x[a:a + len(h)] += h[: n - a] if rr.random() < 0.25 else 0
    elif kind == "forest":
        x = filt(r, 200, 2200) * 0.08 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.08 * t))
        rr = _rng(("birds", seed))
        for _ in range(int(dur0 * 0.7)):
            a = int(rr.random() * (n - SR // 2))
            f0 = 2400 + rr.random() * 2000
            m = int((0.08 + 0.1 * rr.random()) * SR)
            tt = np.arange(m, dtype=np.float32) / SR
            chirp = np.sin(2 * np.pi * (f0 + 1500 * tt * (1 if rr.random() < 0.5 else -1)) * tt) * np.sin(np.linspace(0, np.pi, m))
            x[a:a + m] += chirp[: n - a] * 0.1
    elif kind == "night":
        x = filt(r, 100, 800) * 0.05
        x += np.sin(2 * np.pi * 4200 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 14 * t))) * 0.02 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t))
    elif kind in ("room", "office"):
        x = filt(r, 40, 400) * 0.08 + np.sin(2 * np.pi * 120 * t) * 0.01
        if kind == "office":
            x += typing_keys(dur0, 3) * 0.15
    elif kind == "lab":
        x = np.sin(2 * np.pi * 100 * t) * 0.03 + np.sin(2 * np.pi * 220 * t) * 0.012 + filt(r, 400, 3000) * 0.02
        rr = _rng(("labb", seed))
        for _ in range(int(dur0 / 2.5)):
            a = int(rr.random() * (n - SR // 4))
            b = beep(1200 + 600 * rr.random(), 0.07) * 0.18
            x[a:a + len(b)] += b[: n - a]
    elif kind == "ocean":
        sw = 0.5 + 0.5 * np.sin(2 * np.pi * 0.09 * t)
        x = filt(r, 80, 2200) * (0.15 + 0.5 * sw)
    elif kind == "cave":
        x = filt(r, 30, 200) * 0.18
        rr = _rng(("drip", seed))
        for _ in range(int(dur0 / 2)):
            a = int(rr.random() * (n - SR // 3))
            m = int(0.25 * SR)
            tt = np.arange(m, dtype=np.float32) / SR
            x[a:a + m] += (np.sin(2 * np.pi * (900 + 400 * rr.random()) * tt) * expdecay(m, 0.04) * 0.25)[: n - a]
        x = reverb(x, 0.4, 2.0)
    elif kind == "space":
        x = np.sin(2 * np.pi * 55 * t) * 0.08 + np.sin(2 * np.pi * 82.5 * t + 0.4) * 0.05 + filt(r, 20, 160) * 0.1
    elif kind == "village":
        x = filt(r, 80, 900) * 0.12
        rr = _rng(("vil", seed))
        for _ in range(int(dur0 / 4)):
            a = int(rr.random() * (n - SR))
            for k in range(2):
                b = bell(520, 0.6) * 0.07
                aa = a + k * int(0.3 * SR)
                x[aa:aa + len(b)] += b[: max(0, n - aa)] if n - aa > 0 else 0
    elif kind == "crowd":
        x = filt(r, 200, 2500) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))
    elif kind == "fire":
        x = filt(r, 80, 600) * 0.1
        rr = _rng(("fire", seed))
        for _ in range(int(dur0 * 14)):
            a = int(rr.random() * (n - 500))
            x[a:a + 400] += filt(rr.standard_normal(400).astype(np.float32), 1500, 8000) * expdecay(400, 0.004) * 0.3
    elif kind == "horror":
        x = np.sin(2 * np.pi * 43 * t) * 0.1 + np.sin(2 * np.pi * 45.5 * t) * 0.1 + filt(r, 40, 300) * 0.1
        x += np.sin(2 * np.pi * (1800 + 40 * np.sin(2 * np.pi * 0.2 * t)) * t) * 0.006
    else:
        x = filt(r, 40, 500) * 0.05
    x = loopable(x.astype(np.float32), 0.5)
    return tile_to(x, dur)

# ---------------------------------------------------------------- music
MOODS = {
    #  scale (semitones), progression (scale degrees), bpm, density, drums, bright
    "calm":     dict(root=57, scale=[0, 2, 4, 7, 9], prog=[0, 3, 4, 3], bpm=68, arp=0.5, drums=0, bright=0.5),
    "happy":    dict(root=60, scale=[0, 2, 4, 5, 7, 9, 11], prog=[0, 4, 5, 3], bpm=120, arp=1.0, drums=1, bright=0.9),
    "sad":      dict(root=57, scale=[0, 2, 3, 5, 7, 8, 10], prog=[0, 5, 3, 4], bpm=60, arp=0.5, drums=0, bright=0.3),
    "tense":    dict(root=50, scale=[0, 1, 3, 5, 6, 8, 10], prog=[0, 0, 1, 0], bpm=92, arp=0.0, drums=1, bright=0.3),
    "epic":     dict(root=50, scale=[0, 2, 3, 5, 7, 8, 10], prog=[0, 5, 2, 6], bpm=100, arp=0.5, drums=2, bright=0.8),
    "mystery":  dict(root=52, scale=[0, 2, 3, 5, 7, 9, 10], prog=[0, 3, 0, 4], bpm=76, arp=0.5, drums=0, bright=0.4),
    "comedy":   dict(root=62, scale=[0, 2, 4, 5, 7, 9, 11], prog=[0, 3, 0, 4], bpm=134, arp=1.0, drums=1, bright=1.0),
    "horror":   dict(root=40, scale=[0, 1, 3, 6, 7, 10], prog=[0, 1, 0, 3], bpm=54, arp=0.0, drums=0, bright=0.2),
    "romantic": dict(root=60, scale=[0, 2, 4, 5, 7, 9, 11], prog=[0, 5, 3, 4], bpm=72, arp=1.0, drums=0, bright=0.6),
    "action":   dict(root=45, scale=[0, 2, 3, 5, 7, 8, 10], prog=[0, 0, 5, 6], bpm=142, arp=1.0, drums=2, bright=0.8),
    "none": None,
}

def _mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)

def _note(freq, dur, kind="pluck", gain=1.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    if kind == "pluck":
        x = (np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(2 * np.pi * freq * 2 * t) * expdecay(n, 0.15) + 0.15 * np.sin(2 * np.pi * freq * 3 * t)) * expdecay(n, 0.28)
    elif kind == "pad":
        x = (np.sin(2 * np.pi * freq * t) + np.sin(2 * np.pi * freq * 1.004 * t) + 0.5 * np.sin(2 * np.pi * freq * 0.5 * t)) * adsr(n, 0.5, 0.3, 0.8, 0.8) * 0.45
    elif kind == "bass":
        x = (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)) * adsr(n, 0.01, 0.1, 0.7, 0.12)
    elif kind == "bell":
        x = sum(a * np.sin(2 * np.pi * freq * r_ * t) * expdecay(n, d) for r_, a, d in ((1, 1, 0.9), (2.76, 0.4, 0.5), (5.4, 0.2, 0.3)))
    else:
        x = np.sin(2 * np.pi * freq * t) * adsr(n, 0.02, 0.1, 0.7, 0.1)
    return x.astype(np.float32) * gain

def _place(buf, x, t):
    a = int(t * SR)
    if a >= len(buf):
        return
    m = min(len(x), len(buf) - a)
    buf[a:a + m] += x[:m]

def music(mood, dur, seed=0, bpm=None, fade=True):
    cfg = MOODS.get(mood or "calm") or MOODS["calm"]
    r = _rng(("music", mood, seed))
    bpm = bpm or cfg["bpm"]
    beat = 60.0 / bpm
    bar = beat * 4
    n = int((dur + 2.0) * SR)
    buf = np.zeros(n, np.float32)
    scale, root = cfg["scale"], cfg["root"]
    def deg(d, octave=0):
        return root + scale[d % len(scale)] + 12 * (d // len(scale)) + 12 * octave
    t, bi = 0.0, 0
    while t < dur + 1:
        d = cfg["prog"][bi % len(cfg["prog"])]
        chord = [deg(d), deg(d + 2), deg(d + 4)]
        for m in chord:
            _place(buf, _note(_mtof(m), bar * 1.05, "pad", 0.22), t)
        _place(buf, _note(_mtof(deg(d, -1)), bar * 0.9, "bass", 0.35), t)
        if mood == "tense":
            _place(buf, _note(_mtof(root - 12), bar * 1.1, "pad", 0.35), t)
        if cfg["arp"] > 0:
            steps = 8
            for s in range(steps):
                if r.random() < 0.82 * cfg["arp"] + 0.1:
                    nm = chord[(s * (2 if mood in ("action", "happy", "comedy") else 1)) % 3] + (12 if s % 4 == 3 else 0) + 12
                    _place(buf, _note(_mtof(nm), beat * 0.9, "pluck", 0.17 + 0.1 * cfg["bright"]), t + s * beat / 2)
        if mood in ("mystery", "horror", "sad") and r.random() < 0.8:
            _place(buf, _note(_mtof(deg(d + r.integers(0, 5), 2)), 2.0, "bell", 0.1), t + beat * r.integers(0, 4))
        dr = cfg["drums"]
        if dr:
            for s in range(4):
                tt = t + s * beat
                if s in (0, 2) or dr == 2:
                    k = np.sin(2 * np.pi * 52 * t_axis(0.2) * (1 - 2 * t_axis(0.2))) * expdecay(int(0.2 * SR), 0.08) * 0.7
                    _place(buf, k, tt)
                if s in (1, 3) and dr:
                    sn = filt(noise(0.14, ("sn", bi, s)), 1200, 8000) * expdecay(int(0.14 * SR), 0.05) * 0.35
                    _place(buf, sn, tt)
                hh = filt(noise(0.05, ("hh", bi, s)), 6000, 14000) * expdecay(int(0.05 * SR), 0.012) * 0.18
                _place(buf, hh, tt + beat / 2)
        if mood == "horror":
            _place(buf, heartbeat(bar, 56) * 0.35, t)
        t += bar
        bi += 1
    buf = reverb(buf, 0.22 if mood not in ("horror", "mystery", "sad") else 0.4, 1.6)
    buf = buf[: int(dur * SR)]
    fd = min(int(1.5 * SR), len(buf) // 3)
    if fade and fd > 0:
        buf[:fd] *= np.linspace(0, 1, fd)
        buf[-fd:] *= np.linspace(1, 0, fd)
    return norm(buf, 0.8)

# ---------------------------------------------------------------- io
def write_wav(path, stereo, sr=SR):
    import wave
    a = np.clip(stereo, -1, 1)
    if a.ndim == 1:
        a = np.stack([a, a], axis=1)
    data = (a * 32767).astype("<i2").tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)

def read_wav(path):
    """Read 16-bit PCM wav -> mono float32, sr."""
    import wave
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 1:
        a = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128) / 128.0
    elif sw == 4:
        a = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError("unsupported wav width")
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a, sr

def resample(x, sr_from, sr_to):
    if sr_from == sr_to or len(x) == 0:
        return x
    n = int(len(x) * sr_to / sr_from)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


class MusicStream:
    """Seamless endless music for a mood, sliced on demand (memory-light even for 10 minute films)."""
    def __init__(self, mood, seed=0, loop_s=36.0):
        raw = music(mood, loop_s + 2.0, seed, fade=False)
        self.loop = loopable(raw, 1.5)
        self.mood = mood

    def slice(self, t0, dur):
        a = int(round(t0 * SR))
        n = int(round(dur * SR))
        idx = (np.arange(a, a + n)) % len(self.loop)
        return self.loop[idx]
