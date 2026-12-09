"""Procedural motion library. Every action returns pose overrides for local time t.
Angles: limbs 0=down, +forward. Torso 0=up, +forward.  rot<0 falls backwards."""
from __future__ import annotations
import math
from .util import clamp, smooth, lerp
from .rig import POSE_DEFAULT

TAU = 2 * math.pi
S = math.sin

def _walk(ph, A, K, B, lean, turn, bob=0.0, fore=-18):
    th = TAU * ph
    s, c = S(th), math.cos(th)
    nt, ft = A * s, -A * s
    def knee(cc):
        return -(6 + K * max(0.0, cc - 0.1))
    p = dict(nt=nt, ft=ft, ns=knee(c), fs=knee(-c), nu=-B * s, fu=B * s, nf=fore - 6 * max(0, s), ff=fore - 6 * max(0, -s),
             torso=lean, turn=turn, nfoot=max(0.0, -nt * 0.55), ffoot=max(0.0, -ft * 0.55), head_roll=1.2 * s, neck=-lean * 0.5)
    p["air"] = bob * max(0.0, S(2 * th + 1.2))
    return p

# ---- looping / continuous --------------------------------------------------
def idle(t, d, p):
    b = S(TAU * 0.28 * t)
    return dict(torso=0.6 * b, neck=0.5 * S(TAU * 0.17 * t), nu=7 + 1.5 * b, fu=-5 - 1.5 * b, nf=-9 + 1.5 * b, ff=-9, head_roll=1.4 * S(TAU * 0.12 * t), dx=0.003 * S(TAU * 0.1 * t))

def walk(t, d, p):
    ph = p.get("phase", t * 0.95 * p.get("speed", 1.0))
    return _walk(ph, 27, 38, 24, 3, 0.85)

def run(t, d, p):
    ph = p.get("phase", t * 1.5 * p.get("speed", 1.0))
    q = _walk(ph, 46, 85, 52, 14, 0.9, bob=0.045, fore=-70)
    return q

def sneak(t, d, p):
    ph = p.get("phase", t * 0.7)
    q = _walk(ph, 20, 55, 10, 20, 0.85, fore=-30)
    q["nt"] += 22; q["ft"] += 22
    q["ns"] -= 30; q["fs"] -= 30
    return q

def limp(t, d, p):
    ph = p.get("phase", t * 0.7)
    q = _walk(ph, 22, 30, 14, 10, 0.85)
    q["neck"] = 8; q["head_roll"] = 6
    return q

def talk(t, d, p):
    g = S(TAU * 0.75 * t + 1.0)
    return dict(torso=1.5, neck=2.5 * S(TAU * 1.7 * t), nu=22 + 18 * g, nf=-62 + 25 * S(TAU * 0.75 * t + 0.4), fu=-6 + 4 * g, ff=-14,
                turn=0.3, head_roll=2.0 * S(TAU * 0.9 * t))

def talk_calm(t, d, p):
    q = talk(t, d, p)
    q.update(nu=10 + 6 * S(TAU * 0.5 * t), nf=-30 + 10 * S(TAU * 0.5 * t))
    return q

def wave(t, d, p):
    return dict(nu=158 + 6 * S(TAU * 0.5 * t), nf=-22 + 32 * S(TAU * 2.2 * t), torso=-2, turn=0.15, neck=-3, head_roll=3)

def point(t, d, p):
    u = smooth(t / 0.3)
    return dict(nu=lerp(8, 86, u), nf=lerp(-10, -4, u), torso=4, turn=0.55)

def point_up(t, d, p):
    u = smooth(t / 0.3)
    return dict(nu=lerp(8, 165, u), nf=-4, torso=-2, neck=-6, turn=0.3)

def shrug(t, d, p):
    u = S(math.pi * clamp(t / max(d, 0.1))) if d else 1
    return dict(nu=34 * u + 6, nf=-70 * u - 9, fu=34 * u - 4, ff=-70 * u - 9, head_roll=9 * u, neck=0, torso=0, turn=0.1)

def think(t, d, p):
    return dict(nu=38, nf=-128, torso=3, neck=6, head_roll=7 + 1.5 * S(TAU * 0.3 * t), turn=0.5, fu=-8, ff=-22)

def nod(t, d, p):
    q = idle(t, d, p); q["neck"] = 9 * S(TAU * 1.8 * t); return q

def shake_head(t, d, p):
    q = idle(t, d, p); q["head_roll"] = 12 * S(TAU * 2.2 * t); return q

def clap(t, d, p):
    k = 0.5 + 0.5 * S(TAU * 3 * t)
    return dict(nu=46, nf=-70 + 28 * k, fu=46, ff=-70 + 28 * k, torso=2, turn=0.15, neck=-2)

def cheer(t, d, p):
    k = S(TAU * 1.2 * t)
    return dict(nu=150 + 10 * k, nf=-8, fu=150 - 10 * k, ff=-8, torso=-4, neck=-8, air=0.05 * max(0, k), nt=6 + 10 * max(0, -k), ns=-8 - 20 * max(0, -k), turn=0.1)

def dance(t, d, p):
    k = S(TAU * 1.6 * t)
    c = math.cos(TAU * 1.6 * t)
    return dict(nu=90 + 70 * k, nf=-30, fu=90 - 70 * k, ff=-30, nt=12 * c + 12, ft=-12 * c + 12, ns=-20 - 15 * abs(k), fs=-20 - 15 * abs(c),
                torso=5 * k, dx=0.02 * c, head_roll=8 * k, turn=0.3, air=0.02 * abs(c))

def shiver(t, d, p):
    q = scared(t, d, p); q["dx"] = 0.004 * S(TAU * 14 * t); return q

def scared(t, d, p):
    u = smooth(t / 0.25)
    return dict(nu=lerp(7, 62, u), nf=lerp(-9, -128, u), fu=lerp(-4, 72, u), ff=lerp(-8, -120, u), torso=14 * u, nt=14 * u, ns=-18 * u, ft=6 * u, fs=-12 * u,
                head_roll=-6 * u, neck=-4 * u, turn=0.4)

def cry(t, d, p):
    return dict(nu=58, nf=-135, fu=52, ff=-130, torso=9 + 1.5 * S(TAU * 3.2 * t), neck=14, head_roll=4, turn=0.3)

def laugh(t, d, p):
    k = S(TAU * 4 * t)
    return dict(torso=-6 + 2 * k, neck=-12 + 3 * k, nu=30, nf=-95, fu=16, ff=-30, nt=3, ft=-3, dy=0.004 * k, turn=0.3)

def angry(t, d, p):
    return dict(torso=8, neck=6, nu=18, nf=-105, fu=14, ff=-100, nt=14, ft=-14, turn=0.5, head_roll=-3)

def stand_tall(t, d, p):
    return dict(torso=-1, neck=-3, nu=4, nf=-8, fu=-2, ff=-8, turn=0.2)

def look_around(t, d, p):
    q = idle(t, d, p)
    q["turn"] = 0.55 + 0.4 * S(TAU * 0.5 * t); q["head_roll"] = 7 * S(TAU * 0.5 * t); q["neck"] = 4 * S(TAU * 0.5 * t)
    return q

def bow(t, d, p):
    u = S(math.pi * clamp(t / max(d, 0.1)))
    return dict(torso=48 * u, neck=-18 * u, nu=-8 + 10 * u, nf=-14, turn=0.7)

def hands_up(t, d, p):
    u = smooth(t / 0.25)
    return dict(nu=lerp(7, 145, u), nf=lerp(-9, -30, u), fu=lerp(-4, 145, u), ff=lerp(-8, -30, u), torso=-2, neck=-3, turn=0.2, dy=0)

def drink(t, d, p):
    u = S(math.pi * clamp(t / max(d, 0.1)))
    return dict(nu=34 + 24 * u, nf=-92 - 32 * u, neck=-6 * u, torso=-2 * u)

def phone_call(t, d, p):
    return dict(nu=30, nf=-132, torso=1, head_roll=-5, turn=0.5, fu=-5, ff=-12)

def read(t, d, p):
    return dict(nu=40, nf=-80, fu=40, ff=-80, neck=14, torso=5, turn=0.4)

def type_(t, d, p):
    k = S(TAU * 6 * t)
    return dict(nu=58, nf=-52 + 7 * k, fu=58, ff=-52 - 7 * k, neck=10, torso=8, turn=0.6)

# ---- postures ---------------------------------------------------------------
def sit(t, d, p):
    u = smooth(t / 0.4)
    return dict(nt=lerp(2, 88, u), ns=lerp(-2, -88, u), ft=lerp(-2, 82, u), fs=lerp(-2, -84, u), nu=lerp(6, 28, u), nf=lerp(-8, -78, u), fu=lerp(-4, 22, u), ff=lerp(-8, -78, u), torso=3 * u, turn=0.75, nfoot=0, ffoot=0)

def sit_slump(t, d, p):
    q = sit(t, d, p); q.update(torso=16, neck=14, nu=14, nf=-30, fu=10, ff=-30); return q

def crouch(t, d, p):
    u = smooth(t / 0.35)
    return dict(nt=lerp(2, 62, u), ns=lerp(-2, -118, u), ft=lerp(-2, 52, u), fs=lerp(-2, -112, u), torso=26 * u, neck=-18 * u, nu=40 * u, nf=-20, fu=30 * u, ff=-20, nfoot=10 * u, ffoot=10 * u)

def kneel(t, d, p):
    u = smooth(t / 0.4)
    return dict(nt=lerp(2, 12, u), ns=lerp(-2, -130, u), ft=lerp(-2, 62, u), fs=lerp(-2, -82, u), torso=2, nu=12, nf=-28, turn=0.75)

def lie_down(t, d, p):
    u = smooth(t / 0.7)
    return dict(rot=-88 * u, nu=lerp(6, 22, u), nf=-14, fu=lerp(-4, 14, u), ff=-12, nt=3, ft=-3, ns=-4, fs=-4, turn=0.9)

def sleep(t, d, p):
    q = lie_down(max(t, 10), d, p)
    q["torso"] = 0.8 * S(TAU * 0.22 * t)
    return q

def fall_back(t, d, p):
    u = smooth(t / 0.6)
    return dict(rot=-88 * u, air=0.08 * S(math.pi * clamp(t / 0.6)), nu=lerp(7, 120, u * (1 - u) * 4 if u < 1 else 0) if False else 100 * S(math.pi * clamp(t / 0.6)) + 12, nf=-20, fu=90 * S(math.pi * clamp(t / 0.6)) + 12, ff=-20, nt=lerp(2, 20, u), ft=-6, turn=0.8)

def fall_forward(t, d, p):
    q = fall_back(t, d, p); q["rot"] = -q["rot"] * 0.95; return q

def jump(t, d, p):
    d = max(d or 0.9, 0.5)
    u = clamp(t / d)
    if u < 0.22:
        k = smooth(u / 0.22)
        return dict(nt=50 * k, ns=-100 * k, ft=44 * k, fs=-96 * k, torso=22 * k, nu=-30 * k, fu=-30 * k, nf=-10, ff=-10, turn=0.5)
    if u < 0.82:
        k = (u - 0.22) / 0.6
        return dict(air=0.36 * 4 * k * (1 - k), nt=26, ns=-52, ft=8, fs=-38, nu=140, fu=130, nf=-10, ff=-10, torso=-6, neck=-6, turn=0.5)
    k = smooth((u - 0.82) / 0.18)
    return dict(nt=40 * (1 - k) + 4, ns=-80 * (1 - k) - 2, ft=36 * (1 - k) - 2, fs=-74 * (1 - k) - 2, torso=16 * (1 - k), nu=30 * (1 - k) + 7, fu=30 * (1 - k) - 4, turn=0.5)

# ---- combat -------------------------------------------------------------------
def fight_stance(t, d, p):
    return dict(nt=22, ns=-18, ft=-28, fs=-10, torso=7, nu=36, nf=-108, fu=50, ff=-112, turn=0.9, neck=-3, dx=0.004 * S(TAU * 1.8 * t))

def punch(t, d, p):
    d = max(d or 0.7, 0.4)
    u = clamp(t / d)
    if u < 0.3:
        k = smooth(u / 0.3)
        return dict(nt=22, ns=-18, ft=-28, fs=-10, torso=lerp(7, -4, k), nu=lerp(36, 20, k), nf=-110, fu=50, ff=-112, turn=0.9)
    if u < 0.5:
        k = smooth((u - 0.3) / 0.2)
        return dict(nt=26, ns=-14, ft=-32, fs=-10, torso=lerp(-4, 18, k), nu=lerp(20, 88, k), nf=lerp(-110, -2, k), fu=50, ff=-112, turn=0.95, dx=0.03 * k)
    k = smooth((u - 0.5) / 0.5)
    return dict(nt=22, ns=-18, ft=-28, fs=-10, torso=lerp(18, 7, k), nu=lerp(88, 36, k), nf=lerp(-2, -108, k), fu=50, ff=-112, turn=0.9, dx=0.03 * (1 - k))

def kick(t, d, p):
    d = max(d or 0.8, 0.5)
    u = clamp(t / d)
    k = S(math.pi * u)
    return dict(nt=lerp(4, 88, k), ns=lerp(-4, -6, k), nfoot=lerp(0, 40, k), ft=-6, fs=-6, torso=-14 * k, nu=-30 * k + 7, fu=60 * k, nf=-30, ff=-60, turn=0.95, neck=4 * k)

def block(t, d, p):
    return dict(nu=70, nf=-130, fu=80, ff=-130, torso=10, nt=18, ns=-20, ft=-22, fs=-12, turn=0.9, neck=8)

def hit_reaction(t, d, p):
    d = max(d or 0.5, 0.3)
    k = S(math.pi * clamp(t / d))
    return dict(torso=-24 * k, neck=-12 * k, nu=60 * k + 7, fu=40 * k, nf=-30, ff=-30, dx=-0.05 * k, nt=-8 * k, turn=0.7)

def throw(t, d, p):
    d = max(d or 0.8, 0.5)
    u = clamp(t / d)
    k = smooth(u / 0.5) if u < 0.5 else 1 - smooth((u - 0.5) / 0.5) * 0.0
    back = 150 * (1 - smooth(u / 0.45)) if u < 0.45 else 0
    return dict(nu=lerp(160, 30, smooth((u - 0.4) / 0.2)) if u > 0.4 else 160 + 0 * back, nf=-30, torso=lerp(-14, 22, smooth(u / 0.6)), turn=0.9, nt=lerp(-10, 24, smooth(u / 0.6)))

ACTIONS = {
    "idle": (idle, True, 2.0), "walk": (walk, True, None), "run": (run, True, None), "sneak": (sneak, True, None), "limp": (limp, True, None),
    "talk": (talk, True, 2.0), "talk_calm": (talk_calm, True, 2.0), "wave": (wave, True, 2.0), "point": (point, False, 1.5), "point_up": (point_up, False, 1.5),
    "shrug": (shrug, False, 1.2), "think": (think, True, 2.0), "nod": (nod, True, 1.2), "shake_head": (shake_head, True, 1.2), "clap": (clap, True, 2.0),
    "cheer": (cheer, True, 2.0), "dance": (dance, True, 3.0), "shiver": (shiver, True, 2.0), "scared": (scared, True, 2.0), "cry": (cry, True, 3.0),
    "laugh": (laugh, True, 2.0), "angry": (angry, True, 2.0), "stand_tall": (stand_tall, True, 2.0), "look_around": (look_around, True, 3.0),
    "bow": (bow, False, 1.6), "hands_up": (hands_up, True, 2.0), "drink": (drink, False, 2.0), "phone_call": (phone_call, True, 3.0), "read": (read, True, 3.0),
    "type": (type_, True, 3.0), "sit": (sit, True, 2.0), "sit_slump": (sit_slump, True, 2.0), "crouch": (crouch, True, 2.0), "kneel": (kneel, True, 2.0),
    "lie_down": (lie_down, True, 2.0), "sleep": (sleep, True, 3.0), "fall_back": (fall_back, False, 1.0), "fall_forward": (fall_forward, False, 1.0),
    "jump": (jump, False, 0.9), "fight_stance": (fight_stance, True, 2.0), "punch": (punch, False, 0.7), "kick": (kick, False, 0.9), "block": (block, True, 1.5),
    "hit_reaction": (hit_reaction, False, 0.6), "throw": (throw, False, 0.9),
}
HOLD_END = {"sit", "sit_slump", "crouch", "kneel", "lie_down", "sleep", "fall_back", "fall_forward", "point", "point_up", "hands_up", "scared", "cry", "think"}
MOVERS = {"walk": 0.8, "run": 2.2, "sneak": 0.45, "limp": 0.4}   # speed in body-heights / second

def sample(action, t, dur, params=None):
    fn = ACTIONS.get(action, ACTIONS["idle"])[0]
    base = dict(POSE_DEFAULT)
    base.update(idle(t, dur, params or {}))
    base.update(fn(t, dur, params or {}))
    return base

def blend(a, b, k):
    out = {}
    for key in set(a) | set(b):
        va, vb = a.get(key, POSE_DEFAULT.get(key, 0.0)), b.get(key, POSE_DEFAULT.get(key, 0.0))
        out[key] = va + (vb - va) * k
    return out
