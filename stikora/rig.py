"""Skeleton: proportions, pose defaults and forward kinematics with auto-grounding."""
from __future__ import annotations
import math
from .util import rot

# Relative proportions (fractions of a standing height of 1.0, before normalisation)
BASE = dict(head_r=0.118, neck=0.03, torso=0.30, thigh=0.235, shin=0.235,
            upper=0.165, fore=0.155, hand=0.03, foot=0.08,
            sw=0.20, hw=0.125, limb=0.0175, torso_w=0.026)

BUILDS = {
    "neutral": dict(head=1.00, torso=1.00, legs=1.00, arms=1.00, thick=1.00, sw=1.00, hw=1.00, h=1.00),
    "male":    dict(head=0.96, torso=1.03, legs=1.00, arms=1.05, thick=1.10, sw=1.22, hw=0.95, h=1.04),
    "female":  dict(head=1.00, torso=0.97, legs=1.06, arms=0.96, thick=0.94, sw=0.88, hw=1.18, h=0.96),
    "slim":    dict(head=1.00, torso=1.00, legs=1.06, arms=1.04, thick=0.80, sw=0.90, hw=0.90, h=1.02),
    "stocky":  dict(head=1.08, torso=0.96, legs=0.88, arms=0.92, thick=1.45, sw=1.25, hw=1.25, h=0.92),
    "heroic":  dict(head=0.90, torso=1.06, legs=1.08, arms=1.08, thick=1.18, sw=1.40, hw=0.95, h=1.10),
    "child":   dict(head=1.55, torso=0.78, legs=0.70, arms=0.78, thick=1.05, sw=0.85, hw=0.85, h=0.62),
    "chibi":   dict(head=2.00, torso=0.70, legs=0.58, arms=0.70, thick=1.10, sw=0.85, hw=0.85, h=0.70),
    "elder":   dict(head=1.00, torso=0.96, legs=0.92, arms=0.98, thick=0.95, sw=0.95, hw=1.00, h=0.94),
}

POSE_DEFAULT = dict(
    torso=0.0, neck=0.0, head_roll=0.0,
    nu=6.0, nf=-8.0, fu=-4.0, ff=-8.0,          # near/far upper + fore arm
    nt=2.0, ns=-2.0, ft=-2.0, fs=-2.0,          # near/far thigh + shin
    nfoot=0.0, ffoot=0.0,
    dx=0.0, dy=0.0, air=0.0, turn=0.35, rot=0.0, squash=1.0,
)

class Proportions:
    def __init__(self, body: dict, H: float):
        b = dict(BUILDS.get(body.get("build", "neutral"), BUILDS["neutral"]))
        for key in ("head", "torso", "legs", "arms", "sw", "hw"):
            if key in body:
                b[key] = b[key] * float(body[key])
        b["thick"] = b["thick"] * float(body.get("thickness", 1.0))
        b["h"] = b["h"] * float(body.get("height", 1.0))
        B = BASE
        raw = dict(
            head_r=B["head_r"] * b["head"], neck=B["neck"] * b["head"], torso=B["torso"] * b["torso"],
            thigh=B["thigh"] * b["legs"], shin=B["shin"] * b["legs"],
            upper=B["upper"] * b["arms"], fore=B["fore"] * b["arms"], hand=B["hand"], foot=B["foot"] * b["legs"],
        )
        total = raw["torso"] + raw["thigh"] + raw["shin"] + raw["neck"] + raw["head_r"] * 2
        s = H * b["h"] / total          # normalise so standing height == H * build height
        self.s = s
        for k, v in raw.items():
            setattr(self, k, v * s)
        self.sw = B["sw"] * b["sw"] * s
        self.hw = B["hw"] * b["hw"] * s
        self.limb = B["limb"] * b["thick"] * s * 1.0
        self.torso_w = B["torso_w"] * b["thick"] * s
        self.H = H * b["h"]
        self.b = b

def _dir(angle_deg, f):
    """Unit vector for a limb angle (0 = straight down, + = forward)."""
    a = math.radians(angle_deg)
    return (f * math.sin(a), math.cos(a))

def solve(P: Proportions, pose: dict, f: int, anchor):
    """Return dict of joint positions (world px). anchor = ground point under the character."""
    p = dict(POSE_DEFAULT)
    p.update(pose)
    turn = p["turn"]
    J = {}
    hip = (0.0, 0.0)
    ta = p["torso"]
    up = (f * math.sin(math.radians(ta)), -math.cos(math.radians(ta)))
    chest = (hip[0] + up[0] * P.torso, hip[1] + up[1] * P.torso)
    ha = ta + p["neck"]
    hup = (f * math.sin(math.radians(ha)), -math.cos(math.radians(ha)))
    neck_top = (chest[0] + hup[0] * P.neck, chest[1] + hup[1] * P.neck)
    head = (neck_top[0] + hup[0] * P.head_r * 0.92, neck_top[1] + hup[1] * P.head_r * 0.92)
    # lateral spread perpendicular to torso axis, visible in front views
    px, py = -up[1], up[0]
    spread = (1.0 - turn)
    def side(c, w, sgn):
        return (c[0] + px * w * 0.5 * spread * sgn * (-f), c[1] + py * w * 0.5 * spread * sgn * (-f))
    sh_n, sh_f = side(chest, P.sw, 1), side(chest, P.sw, -1)
    hp_n, hp_f = side(hip, P.hw, 1), side(hip, P.hw, -1)
    def arm(sh, ua, fa):
        e = (sh[0] + _dir(ua, f)[0] * P.upper, sh[1] + _dir(ua, f)[1] * P.upper)
        w_ = (e[0] + _dir(ua + fa, f)[0] * P.fore, e[1] + _dir(ua + fa, f)[1] * P.fore)
        h_ = (w_[0] + _dir(ua + fa, f)[0] * P.hand, w_[1] + _dir(ua + fa, f)[1] * P.hand)
        return e, w_, h_
    J["elb_n"], J["wri_n"], J["hand_n"] = arm(sh_n, p["nu"], p["nf"])
    J["elb_f"], J["wri_f"], J["hand_f"] = arm(sh_f, p["fu"], p["ff"])
    def leg(hp, th, sh, ft):
        k = (hp[0] + _dir(th, f)[0] * P.thigh, hp[1] + _dir(th, f)[1] * P.thigh)
        a = (k[0] + _dir(th + sh, f)[0] * P.shin, k[1] + _dir(th + sh, f)[1] * P.shin)
        fa = math.radians(ft)
        t = (a[0] + f * math.cos(fa) * P.foot, a[1] - math.sin(fa) * P.foot)
        return k, a, t
    J["knee_n"], J["ank_n"], J["toe_n"] = leg(hp_n, p["nt"], p["ns"], p["nfoot"])
    J["knee_f"], J["ank_f"], J["toe_f"] = leg(hp_f, p["ft"], p["fs"], p["ffoot"])
    J.update(hip=hip, chest=chest, neck_top=neck_top, head=head, sh_n=sh_n, sh_f=sh_f, hp_n=hp_n, hp_f=hp_f)
    # whole-body rotation about the hip (lying down, flips, falls)
    if abs(p["rot"]) > 1e-6:
        for k, v in list(J.items()):
            J[k] = rot(v[0], v[1], p["rot"] * f)
    # auto-ground: lowest extent touches the ground, then lift by `air`
    lows = [J["ank_n"][1] + 0.0, J["ank_f"][1], J["toe_n"][1], J["toe_f"][1], J["hip"][1] + P.limb,
            J["hand_n"][1] + P.limb * 1.5, J["hand_f"][1] + P.limb * 1.5, J["head"][1] + P.head_r,
            J["knee_n"][1] + P.limb, J["knee_f"][1] + P.limb, J["chest"][1] + P.limb]
    lows[0] += P.limb * 0.9
    lows[1] += P.limb * 0.9
    lows[2] += P.limb * 0.3
    lows[3] += P.limb * 0.3
    low = max(lows)
    ox = anchor[0] + p["dx"] * P.H
    oy = anchor[1] - low - p["air"] * P.H + p["dy"] * P.H
    for k, v in list(J.items()):
        J[k] = (v[0] + ox, v[1] + oy)
    J["_ground"] = (anchor[0], anchor[1] - p["air"] * P.H)
    J["_pose"] = p
    J["_f"] = f
    return J
