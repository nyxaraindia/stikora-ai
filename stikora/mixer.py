"""Scene audio mixing: dialogue, sfx (incl. automatic footsteps/impacts), ambience, ducked music."""
from __future__ import annotations
import math
import numpy as np
from . import audio as A
from . import motions as M
from .actor import CYCLE
from .environments import SW

SR = A.SR
_SFX_CACHE = {}

def sfx_array(name, opts):
    key = (name, tuple(sorted((k, str(v)) for k, v in opts.items() if k in ("surface", "seed", "freq", "count", "dur", "bpm"))))
    if key not in _SFX_CACHE:
        fn = A.SFX.get(name)
        _SFX_CACHE[key] = fn(opts).astype(np.float32) if fn else np.zeros(1, np.float32)
    return _SFX_CACHE[key]

def put(buf, mono, t, gain=1.0, pan=0.0):
    a = int(round(t * SR))
    if a >= len(buf) or len(mono) == 0:
        return
    if a < 0:
        mono = mono[-a:]
        a = 0
    m = min(len(mono), len(buf) - a)
    ang = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi / 4.0
    buf[a:a + m, 0] += mono[:m] * gain * math.cos(ang)
    buf[a:a + m, 1] += mono[:m] * gain * math.sin(ang)

def auto_sfx(tracks, surface, fps):
    """Footsteps matching the floor + impacts/landings derived from the actors' real motion."""
    ev = []
    for cid, tr in tracks.items():
        for seg in tr.segs:
            pan_of = lambda t: (tr._x(t) / SW - 0.5) * 1.4
            if seg.do in CYCLE and seg.t1 > seg.t0 + 0.2:
                t = seg.t0
                dt = 1.0 / 60
                last = None
                i = 0
                heavy = {"walk": 0.55, "run": 0.9, "sneak": 0.22, "limp": 0.5}[seg.do]
                while t <= seg.t1:
                    ph = seg.ph0 + abs(tr._x(t) - seg.x0) / (CYCLE[seg.do] * tr.H)
                    k = math.floor(ph * 2 + 0.0)
                    if last is not None and k > last:
                        ev.append((t, "footstep", heavy * (0.85 + 0.15 * ((i % 3) / 2)), pan_of(t), dict(surface=surface, seed=i % 4)))
                        i += 1
                    last = k if last is None else max(last, k)
                    t += dt
            elif seg.do == "jump":
                ev.append((seg.t0 + seg.d * 0.2, "cloth", 0.4, pan_of(seg.t0), {}))
                ev.append((seg.t0 + seg.d * 0.82, "jump_land", 0.8, pan_of(seg.t0), dict(surface=surface)))
            elif seg.do in ("punch", "kick"):
                ev.append((seg.t0 + seg.d * 0.28, "whoosh", 0.35, pan_of(seg.t0), dict(dur=0.25)))
                ev.append((seg.t0 + seg.d * (0.47 if seg.do == "punch" else 0.5), seg.do, 0.95, pan_of(seg.t0), {}))
            elif seg.do == "hit_reaction":
                ev.append((seg.t0, "hit", 0.9, pan_of(seg.t0), {}))
            elif seg.do in ("fall_back", "fall_forward"):
                ev.append((seg.t0 + 0.6, "thud", 1.0, pan_of(seg.t0), {}))
            elif seg.do in ("sit", "crouch", "kneel"):
                ev.append((seg.t0 + 0.25, "cloth", 0.4, pan_of(seg.t0), {}))
            elif seg.do == "clap":
                for k in range(int(seg.d * 3)):
                    ev.append((seg.t0 + k / 3.0, "slap", 0.4, pan_of(seg.t0), dict(seed=k)))
    return ev

def smooth_mask(mask, attack=0.15, release=0.45):
    out = np.zeros_like(mask, dtype=np.float32)
    a_c = 1 - math.exp(-1 / (attack * SR))
    r_c = 1 - math.exp(-1 / (release * SR))
    # block-wise one-pole smoothing (vectorised via decimation to keep this fast)
    step = 441
    m = mask[::step].astype(np.float32)
    o = np.zeros_like(m)
    v = 0.0
    ac, rc = 1 - math.exp(-step / (attack * SR)), 1 - math.exp(-step / (release * SR))
    for i, x in enumerate(m):
        v += (x - v) * (ac if x > v else rc)
        o[i] = v
    out = np.interp(np.arange(len(mask)), np.arange(0, len(mask), step)[: len(o)], o).astype(np.float32)
    return out

def mix_scene(scene_dur, t_start, shots, cfg, ambience_kinds, music_stream, music_vol, weather, surface):
    """shots: list of dict(offset, dur, dialogue=[...], sfx=[...], auto=[...]). Returns stereo float32 for the scene."""
    n = int(round((t_start + scene_dur) * SR)) - int(round(t_start * SR))
    dlg = np.zeros((n, 2), np.float32)
    fx = np.zeros((n, 2), np.float32)
    mask = np.zeros(n, np.float32)
    vol = cfg.get("volumes", {})
    for sh in shots:
        off = sh["offset"]
        for ln in sh["dialogue"]:
            x, sr = A.read_wav(ln["path"])
            if sr != SR:
                x = A.resample(x, sr, SR)
            g = float(ln.get("volume", 1.0))
            pan = ln.get("pan", 0.0)
            put(dlg, x, off + ln["t0"], g, pan)
            a = int(round((off + ln["t0"]) * SR))
            mask[max(0, a): max(0, a) + len(x)] = 1.0
        for e in sh["sfx"]:
            nm = e.get("type")
            if nm == "footsteps":
                step = 0.5 if e.get("pace", "walk") == "walk" else 0.27
                t = float(e.get("at", 0))
                end = t + float(e.get("dur", 2.0))
                i = 0
                while t < end:
                    put(fx, sfx_array("footstep", dict(surface=e.get("surface", surface), seed=i % 4)), off + t, 0.5 * float(e.get("volume", 1.0)), float(e.get("pan", 0)))
                    t += step * (0.95 + 0.1 * ((i * 7) % 3) / 2)
                    i += 1
            elif nm in A.SFX:
                o = {k: v for k, v in e.items() if k not in ("type", "at", "pan", "volume")}
                put(fx, sfx_array(nm, o), off + float(e.get("at", 0)), 0.8 * float(e.get("volume", 1.0)), float(e.get("pan", 0)))
        for (t, nm, g, pan, o) in sh["auto"]:
            put(fx, sfx_array(nm, o), off + t, 0.8 * g, pan)
    bed = np.zeros((n, 2), np.float32)
    kinds = list(ambience_kinds)
    if weather in ("rain", "storm"):
        kinds.append("rain")
    if weather == "storm":
        kinds.append("wind")
    if weather == "snow":
        kinds.append("wind")
    amb_g = float(vol.get("ambience", 0.22))
    for k in kinds:
        a = A.ambience(k, n / SR, seed=hash(k) % 1000)
        bed[:, 0] += a[:n] * amb_g
        bed[:, 1] += a[:n] * amb_g
    if weather == "storm":
        t = 1.5
        while t < scene_dur:
            put(fx, sfx_array("thunder", {}), t, 0.7, 0.0)
            t += 6.5
    mus = np.zeros((n, 2), np.float32)
    if music_stream is not None and music_vol > 0:
        m = music_stream.slice(t_start, n / SR)[:n]
        mus[:, 0] = mus[:, 1] = m * music_vol
    duck = smooth_mask(mask)[:, None] if mask.any() else 0.0
    duck_amt = float(vol.get("duck", 0.55))
    out = dlg * float(vol.get("dialogue", 1.0)) + fx * float(vol.get("sfx", 0.8)) + (bed + mus) * (1.0 - duck_amt * duck)
    return out

def finalize(out):
    peak = float(np.max(np.abs(out))) if len(out) else 0
    if peak > 0.92:
        out = out * (0.92 / peak)
    return np.tanh(out * 1.05) / np.tanh(1.05)
