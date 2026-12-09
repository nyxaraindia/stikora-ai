"""Per-shot actor tracks: position, facing, pose, emotion, blinking, gaze, mouth."""
from __future__ import annotations
import math
from . import motions as M
from .util import seeded, smooth, clamp
from .face import emotion_state, blend_emotion
from .environments import SW, SH

CYCLE = {"walk": 0.85, "run": 1.4, "sneak": 0.64, "limp": 0.6}

class Seg:
    __slots__ = ("t0", "t1", "do", "x0", "x1", "p", "face", "ph0", "emo", "d")

class ActorTrack:
    def __init__(self, cid, character, cast: dict, dur: float, ground_y: float, H: float, dialogue=None, names=None):
        self.cid, self.ch, self.cast = cid, character, cast
        self.H = H * float(cast.get("scale", 1.0))
        self.depth = float(cast.get("depth", 1.0))
        self.gy = ground_y + (self.depth - 1.0) * 90.0
        self.dur = dur
        self.names = names or {}
        x0 = float(cast.get("x", 0.5))
        face0 = cast.get("facing") or ("right" if x0 < 0.5 else "left")
        self.f0 = 1 if face0 == "right" else -1
        self.x_start = x0 * SW
        self.dialogue = dialogue or []
        self.segs: list[Seg] = []
        self._act_emos = []
        self._build(cast)
        self.emos = [(0.0, cast.get("emotion", "neutral"))] + list(self._act_emos)
        for e in cast.get("emotions", []):
            self.emos.append((float(e["at"]), e["emotion"]))
        for line in self.dialogue:
            if line.get("emotion"):
                self.emos.append((line["t0"] - 0.1, line["emotion"]))
                self.emos.append((line["t1"] + 0.35, cast.get("emotion", "neutral")))
        self.emos.sort(key=lambda a: a[0])
        rng = seeded("blink", cid)
        self.blinks, t = [], 0.6 + rng.random() * 2
        while t < dur + 5:
            self.blinks.append(t)
            t += 2.2 + rng.random() * 3.0
        self.mouth_fn = None
        self.gesture = cast.get("gesture", "auto")
        self.look = cast.get("look")

    # ------------------------------------------------------------------
    def _build(self, cast):
        acts = list(cast.get("actions") or [])
        if not acts and cast.get("action"):
            acts = [dict(do=cast["action"], at=0.0, to=cast.get("to"), dur=cast.get("dur"), speed=cast.get("speed"))]
        if not acts:
            acts = [dict(do="idle", at=0.0)]
        acts.sort(key=lambda a: float(a.get("at", 0)))
        x, f = self.x_start, self.f0
        for i, a in enumerate(acts):
            do = a.get("do") or a.get("action") or "idle"
            if do not in M.ACTIONS:
                do = "idle"
            t0 = float(a.get("at", 0))
            nxt = float(acts[i + 1].get("at", self.dur)) if i + 1 < len(acts) else self.dur
            to = a.get("to", a.get("to_x"))
            x1 = x if to is None else float(to) * SW
            dist = abs(x1 - x)
            spd = float(a.get("speed", 1.0) or 1.0)
            d = a.get("dur")
            if do in M.MOVERS and dist > 1:
                pxs = M.MOVERS[do] * self.H * spd
                d = d or dist / pxs
            elif dist > 1:
                d = d or max(0.5, dist / (0.8 * self.H))
            d = float(d or M.ACTIONS[do][2] or (nxt - t0))
            s = Seg()
            s.t0, s.t1, s.do, s.x0, s.x1, s.d = t0, t0 + d, do, x, x1, d
            s.p = dict(speed=spd, **{k: v for k, v in a.items() if k not in ("do", "at", "to", "dur", "speed", "facing")})
            fa = a.get("facing") or a.get("face")
            if fa in ("left", "right"):
                f = 1 if fa == "right" else -1
            elif fa in ("camera",):
                f = f
            elif x1 > x + 1:
                f = 1
            elif x1 < x - 1:
                f = -1
            s.face = f
            s.ph0 = 0.0
            s.emo = a.get("emotion")
            if s.emo:
                self._act_emos.append((t0, s.emo))
            self.segs.append(s)
            x = x1
        # phase continuity for movers: carry phase from previous mover segment
        ph = 0.0
        for s in self.segs:
            s.ph0 = ph
            if s.do in CYCLE:
                ph += abs(s.x1 - s.x0) / (CYCLE[s.do] * self.H)
        self.x_end = x

    # ------------------------------------------------------------------
    def _seg_at(self, t):
        cur = None
        for s in self.segs:
            if s.t0 <= t:
                cur = s
        return cur or self.segs[0]

    def _x(self, t):
        s = self._seg_at(t)
        if t >= s.t1:
            return s.x1
        k = (t - s.t0) / max(1e-6, s.d)
        if s.do in M.MOVERS:
            return s.x0 + (s.x1 - s.x0) * clamp(k)
        return s.x0 + (s.x1 - s.x0) * smooth(k)

    def _pose_in(self, s, t):
        tl = max(0.0, t - s.t0)
        p = dict(s.p)
        if s.do in CYCLE:
            dist = abs(self._x(min(t, s.t1)) - s.x0)
            p["phase"] = s.ph0 + dist / (CYCLE[s.do] * self.H)
        d = s.d if s.do not in M.MOVERS else None
        if s.t1 <= t and s.do in M.MOVERS:
            tl = s.d
        return M.sample(s.do, tl, d or s.d, p)

    def speaking(self, t):
        for l in self.dialogue:
            if l["t0"] <= t <= l["t1"]:
                return l
        return None

    def state(self, t):
        s = self._seg_at(t)
        x = self._x(t)
        idx = self.segs.index(s)
        pose = self._pose_in(s, t)
        # resting beyond the segment: idle or hold
        if t > s.t1 and s.do not in M.MOVERS and s.do not in M.HOLD_END and M.ACTIONS[s.do][1] is False:
            pose = M.sample("idle", t - s.t1, 1.0, {})
        elif t > s.t1 and s.do in M.MOVERS:
            pose = M.sample("idle", t - s.t1, 1.0, {})
        sp = self.speaking(t)
        if sp and self.gesture != "none" and s.do in ("idle", "stand_tall") and (t > s.t1 or s.do == "idle"):
            g = M.sample("talk_calm" if self.gesture == "calm" else "talk", t - sp["t0"], 1.0, {})
            pose = M.blend(pose, g, 1.0)
        bl = 0.25
        if idx > 0 and t - s.t0 < bl:
            prev = self.segs[idx - 1]
            k = smooth((t - s.t0) / bl)
            pose = M.blend(self._pose_in(prev, t), pose, k)
        f = s.face
        if idx > 0 and self.segs[idx - 1].face != s.face and t - s.t0 < 0.14:
            pose = dict(pose); pose["turn"] = pose.get("turn", 0.35) * smooth((t - s.t0) / 0.14)
        # velocity (for cloth / hair)
        vx = (self._x(t) - self._x(max(0.0, t - 0.1))) / 0.1
        # emotion
        emo_name, prev_name, t_sw = "neutral", "neutral", -9
        for (te, nm) in self.emos:
            if te <= t:
                prev_name, emo_name, t_sw = emo_name, nm, te
        e = blend_emotion(emotion_state(prev_name), emotion_state(emo_name), smooth((t - t_sw) / 0.22))
        e["blink"] = self._blink(t)
        look = self.look
        if look in ("left", "right"):
            e["look"] = (0.7 if (1 if look == "right" else -1) == f else -0.7, e["look"][1])
        elif look in self.names:
            tx = self.names[look]
            e["look"] = (0.7 if (tx - x) * f > 0 else -0.7, e["look"][1])
        elif look == "camera":
            e["look"] = (0.0, 0.0)
        if sp:
            m = self.mouth_fn(self.cid, t) if self.mouth_fn else None
            if m:
                e["open"], e["wide"] = m
        return dict(x=x, y=self.gy, f=f, pose=pose, emo=e, vel=(vx, 0.0), H=self.H, face_speaking=bool(sp))

    def _blink(self, t):
        for b in self.blinks:
            if b <= t <= b + 0.16:
                k = (t - b) / 0.16
                return 1 - abs(2 * k - 1)
            if b > t:
                break
        return 0.0
