"""Camera moves. World stage is 1920x1080; zoom >= 1 crops in."""
from __future__ import annotations
import math
from .util import ease, lerp, seeded, clamp
from .environments import SW, SH

FRAMING = {"wide": 1.0, "full": 1.25, "medium": 1.7, "close": 2.6, "extreme_close": 3.8, "over_shoulder": 1.9}

class Camera:
    def __init__(self, spec, dur, tracks, pad=1.6, ground=0.84, H=420.0, seed="cam"):
        spec = spec or {}
        if isinstance(spec, str):
            spec = {"move": spec}
        self.spec, self.dur, self.tracks, self.H = spec, max(0.1, dur), tracks, H
        self.ex = (SW * pad - SW) / 2.0 - 40
        self.move = spec.get("move", "static")
        self.ease = spec.get("ease", "inout")
        fr = spec.get("framing")
        z = spec.get("zoom")
        if z is None:
            z = FRAMING.get(fr, 1.0)
        if isinstance(z, (int, float)):
            z = [z, z]
        self.z0, self.z1 = float(z[0]), float(z[1])
        if self.move == "push_in":
            self.z1 = max(self.z1, self.z0 * 1.35) if self.z0 == self.z1 else self.z1
        elif self.move == "pull_out":
            if self.z0 == self.z1:
                self.z0, self.z1 = self.z1 * 1.4, self.z1
        self.target = spec.get("target")
        self.shake = float(spec.get("shake", 0.0))
        self.hand = float(spec.get("handheld", 0.0))
        self.rng = seeded(seed, spec.get("seed", 0))
        self.x = spec.get("x")
        self.y = spec.get("y")
        self.focus = spec.get("focus", "body")      # body | head | feet
        self.ph = [self.rng.random() * 6.28 for _ in range(6)]

    def _target_xy(self, t):
        tg = self.target
        pts = []
        names = tg if isinstance(tg, list) else [tg]
        for nm in names:
            tr = self.tracks.get(nm)
            if tr:
                st = tr.state(t)
                pts.append((st["x"], st["y"], st["H"]))
        if not pts:
            return None
        x = sum(p[0] for p in pts) / len(pts)
        y = sum(p[1] for p in pts) / len(pts)
        H = max(p[2] for p in pts)
        off = {"head": 0.82, "body": 0.52, "feet": 0.1}.get(self.focus, 0.52)
        return x, y - H * off

    def at(self, t):
        u = clamp(t / self.dur)
        k = ease(self.ease, u)
        z = lerp(self.z0, self.z1, k)
        cx, cy = SW / 2.0, SH / 2.0
        tgt = self._target_xy(t) if self.target else None
        if tgt:
            cx, cy = tgt
            if self.move in ("track", "follow"):
                pass
        if self.x is not None:
            xs = self.x if isinstance(self.x, list) else [self.x, self.x]
            cx = lerp(xs[0], xs[1], k) * SW if max(abs(xs[0]), abs(xs[1])) <= 3 else lerp(xs[0], xs[1], k)
        elif self.move == "pan_right" and not tgt:
            cx = lerp(SW * 0.35, SW * 0.65, k)
        elif self.move == "pan_left" and not tgt:
            cx = lerp(SW * 0.65, SW * 0.35, k)
        if self.y is not None:
            ys = self.y if isinstance(self.y, list) else [self.y, self.y]
            cy = lerp(ys[0], ys[1], k) * SH if max(abs(ys[0]), abs(ys[1])) <= 3 else lerp(ys[0], ys[1], k)
        elif self.move == "crane_up" and not tgt:
            cy = lerp(SH * 0.62, SH * 0.42, k)
        elif self.move == "crane_down" and not tgt:
            cy = lerp(SH * 0.42, SH * 0.62, k)
        # shakes
        if self.shake > 0:
            a = self.shake * 14
            cx += a * math.sin(t * 47 + self.ph[0]) * (1 + math.sin(t * 13))
            cy += a * math.sin(t * 53 + self.ph[1])
        if self.hand > 0:
            a = self.hand * 9
            cx += a * (math.sin(t * 1.9 + self.ph[2]) + 0.5 * math.sin(t * 4.3 + self.ph[3]))
            cy += a * (math.sin(t * 1.4 + self.ph[4]) + 0.5 * math.sin(t * 3.7 + self.ph[5]))
            z *= 1 + 0.004 * self.hand * math.sin(t * 0.9)
        z = max(1.0, z)
        vw, vh = SW / z, SH / z
        cx = clamp(cx, vw / 2 - self.ex, SW - vw / 2 + self.ex)
        cy = clamp(cy, vh / 2, SH - vh / 2)
        return cx, cy, z
