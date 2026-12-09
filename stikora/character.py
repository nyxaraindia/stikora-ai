"""Character model: spec normalisation, draw order, locking fingerprint."""
from __future__ import annotations
import copy, math
from .util import hex_to_rgb, shade, stable_hash, seeded
from .rig import Proportions, solve
from .draw import Tile, add, sub, mul, norm, lerp2
from . import wardrobe as W
from . import face as F

def _hexify(c, default):
    try:
        r, g, b = hex_to_rgb(c if c is not None else default)
        return "#%02x%02x%02x" % (r, g, b)
    except Exception:
        return default

def _item(v):
    if v is None or v == "none":
        return None
    if isinstance(v, str):
        return {"type": v}
    d = dict(v)
    return d

def normalize(spec: dict) -> dict:
    s = copy.deepcopy(spec or {})
    s.setdefault("name", "Stick")
    s["line"] = _hexify(s.get("line"), "#17171f")
    s["skin"] = _hexify(s.get("skin"), "#f6f0e4")
    s.setdefault("body", {})
    if isinstance(s["body"], str):
        s["body"] = {"build": s["body"]}
    s.setdefault("face", {})
    s["face"].setdefault("style", "eyes")
    h = s.get("hair")
    if isinstance(h, str):
        h = {"style": h}
    s["hair"] = h or {"style": "none"}
    s["hair"]["color"] = _hexify(s["hair"].get("color"), "#2b1d14")
    o = s.get("outfit", {}) or {}
    out = {}
    for slot in ("top", "bottom", "dress", "outer", "shoes", "hat", "eyewear", "neck", "back", "held"):
        it = _item(o.get(slot))
        if it:
            if "color" in it:
                it["color"] = _hexify(it["color"], "#888888")
            if it.get("trim"):
                it["trim"] = _hexify(it["trim"], "#ffffff")
            out[slot] = it
    out["extras"] = [(_item(e)) for e in o.get("extras", []) if e]
    if o.get("blouse"):
        out["blouse"] = _hexify(o["blouse"], "#c9a227")
    out.setdefault("shoes", {"type": "sneakers"})
    s["outfit"] = out
    s["scale"] = float(s.get("scale", 1.0))
    return s

def fingerprint(spec: dict) -> str:
    return stable_hash(normalize(spec))

class Character:
    def __init__(self, spec: dict, cid: str = "char"):
        self.id = cid
        self.spec = normalize(spec)
        self.fp = stable_hash(self.spec)

    @property
    def name(self):
        return self.spec["name"]

    def props(self, H):
        return Proportions(self.spec["body"], H * self.spec["scale"])

    def draw(self, tile: Tile, anchor, f, pose, emo, H, t=0.0, vel=(0.0, 0.0), shadow=True):
        sp = self.spec
        P = self.props(H)
        J = solve(P, pose, f, anchor)
        lw = P.limb * 2.0
        line, skin = sp["line"], sp["skin"]
        o = sp["outfit"]
        C = W.Ctx(tile, J, P, f, sp, t, vel, lw, line, skin)
        T = tile
        # ground shadow
        if shadow:
            gx, gy = J["_ground"]
            air = max(0.0, (anchor[1] - gy)) / max(1.0, P.H)
            sc = 1.0 / (1.0 + air * 2.2)
            T.d.ellipse([*T.P((J["hip"][0] - P.H * 0.17 * sc, anchor[1] - P.H * 0.022 * sc)), *T.P((J["hip"][0] + P.H * 0.17 * sc, anchor[1] + P.H * 0.022 * sc))], fill=(0, 0, 0, 70))
        hc, hr = J["head"], P.head_r
        roll = J["_pose"]["head_roll"]
        # ---- back layer
        rng = seeded(self.fp, "hair")
        flow = C.flow
        sway = max(-1.3, min(1.3, -flow * 1.1)) + math.sin(t * 2.4) * 0.18 + J["_pose"].get("hair_sway", 0.0)
        hair_style = sp["hair"].get("style")
        hcol = sp["hair"]["color"]
        Th = F.head_xf(hc, hr, f, roll)
        hair_back, hair_front = F.hair_layers(hair_style, Th, hcol, sway, rng, hr, T, lw)
        outer = o.get("outer")
        if outer and outer["type"] == "cape":
            W.draw_cape(C, outer.get("color", "#7b1e2b"), outer.get("trim"))
        if o.get("back"):
            b = o["back"]
            W.draw_back_item(C, b["type"], b.get("color", "#2f6f4f"), b.get("trim"))
        hat = o.get("hat")
        if hat and hat["type"] in ("headscarf", "hijab"):
            col = hat.get("color", "#6a4fb0")
            T.circle(hc, hr * 1.22, col, shade(col, -0.3), lw * 0.4)
            T.poly([add(hc, (-hr * 1.1, 0)), add(hc, (hr * 1.1, 0)), add(J["chest"], (hr * 1.15, hr * 0.7)), add(J["chest"], (-hr * 1.15, hr * 0.7))], col, shade(col, -0.3), lw * 0.4)
        hair_back()
        # ---- arms/legs far
        W.draw_arm(C, "f", J)
        W.draw_leg(C, "f", J)
        W.draw_leg(C, "n", J)
        # ---- torso
        T.capsule(J["hip"], J["chest"], P.torso_w * 1.05, P.torso_w * 1.05, line)
        dress = o.get("dress")
        top = o.get("top")
        bot = o.get("bottom")
        if dress and dress["type"] != "none":
            W.draw_dress(C, dress["type"], dress.get("color", "#d7263d"), dress.get("trim"))
        else:
            if bot:
                bk = bot["type"]
                if bk.startswith("skirt"):
                    W.draw_skirt(C, bk, bot.get("color", "#6a4fb0"), bot.get("trim"))
                elif bk == "mundu":
                    W.draw_mundu(C, bot.get("color"), bot.get("trim"))
            if top and top["type"] != "none":
                W.draw_top(C, top["type"], top.get("color", W.DEFAULT_COL.get(top["type"], "#3d7de0")), top.get("trim"))
        if outer and outer["type"] == "poncho":
            col = outer.get("color", "#b5651d")
            hip, a, n, L, wsh, whp = W.torso_frame(C)
            T.poly([W.pos(hip, a, n, L, 1.06, wsh * 1.2), W.pos(hip, a, n, L, 1.06, -wsh * 1.2), W.pos(hip, a, n, L, -0.2, -whp * 2.1), W.pos(hip, a, n, L, -0.2, whp * 2.1)], col, shade(col, -0.3), lw * 0.4)
        if o.get("neck"):
            nk = o["neck"]
            W.draw_neck_item(C, nk["type"], nk.get("color", "#d7263d"), nk.get("trim"))
        # ---- head
        T.capsule(J["chest"], J["neck_top"], P.limb * 0.95, P.limb * 0.9, line)
        T.circle(hc, hr, skin, line, lw * 0.55)
        if hat and hat["type"] in ("headscarf", "hijab"):
            col = hat.get("color", "#6a4fb0")
            T.poly([Th(p) for p in F.arc_pts(1.18, 170, 370, 14)] + [Th((1.0, -0.3)), Th((0.4, -0.5)), Th((-0.3, -0.45)), Th((-1.0, -0.2))], col, shade(col, -0.3), lw * 0.3)
        fs = dict(emo)
        face = sp["face"]
        F.draw_face(T, hc, hr, f, roll, J["_pose"]["turn"], fs, lw, line, skin, face.get("style", "eyes"), face.get("lashes", False),
                    (o.get("eyewear") or {}).get("type"), (o.get("eyewear") or {}).get("color"), face.get("freckles", False), face.get("nose", False),
                    face.get("eye_color"))
        hair_front()
        for ex in o.get("extras", []):
            if ex and ex["type"] == "earrings":
                W.draw_earrings(C, hc, hr, f, roll, ex.get("color"))
        if hat and hat["type"] not in ("headscarf", "hijab"):
            F.draw_hat(hat["type"], Th, hat.get("color", "#2b2f3a"), hat.get("trim"), hr, T, lw, f)
        W.draw_front_extras(C, hc, hr, f, roll)
        for ex in o.get("extras", []):
            if ex and ex["type"] == "headphones":
                W.draw_headphones(C, hc, hr, f, roll, ex.get("color"))
        # ---- near arm (+ prop)
        held = o.get("held")
        hand_side = (held or {}).get("hand", "near")
        side = "n" if hand_side != "far" else "f"
        W.draw_arm(C, "n", J)
        if held and held["type"] != "none":
            e, w = J["elb_" + side], J["wri_" + side]
            W.draw_prop(C, held["type"], J["hand_" + side], norm(sub(w, e)), held.get("color"), J["_pose"].get("prop_angle", 0.0))
        return J
