"""Heads: faces, emotions, visemes, hair, hats, eyewear."""
from __future__ import annotations
import math
from .util import shade, mix, hex_to_rgb, seeded
from .draw import bezier, bezier3

# tilt >0 : inner brow end lowered (angry); <0 : inner end raised (sad / worried)
EMOTIONS = {
    "neutral":   dict(tilt=0,   by=0.0,  eye=1.0,  curve=0.15, mouth=None),
    "happy":     dict(tilt=-4,  by=0.12, eye=0.95, curve=0.85, mouth=None, blush=1),
    "joy":       dict(tilt=-6,  by=0.2,  eye=0.2,  curve=1.0,  mouth="open_smile", blush=1),
    "laughing":  dict(tilt=-8,  by=0.25, eye=0.1,  curve=1.0,  mouth="open_smile_big", blush=1),
    "sad":       dict(tilt=-16, by=-0.02, eye=0.7, curve=-0.7, mouth=None, look=(0, 0.35)),
    "crying":    dict(tilt=-18, by=0.0,  eye=0.5,  curve=-0.9, mouth="open_frown", tear=1),
    "angry":     dict(tilt=20,  by=-0.1, eye=0.8,  curve=-0.45, mouth="clench"),
    "furious":   dict(tilt=26,  by=-0.14, eye=0.75, curve=-0.7, mouth="open_frown", vein=1),
    "surprised": dict(tilt=0,   by=0.42, eye=1.35, curve=0.0,  mouth="o"),
    "scared":    dict(tilt=-12, by=0.38, eye=1.3,  curve=-0.2, mouth="open_wobble", sweat=1),
    "thinking":  dict(tilt=6,   by=0.1,  eye=0.9,  curve=0.0,  mouth="side", look=(0.5, -0.6), asym=1),
    "confused":  dict(tilt=-6,  by=0.15, eye=1.0,  curve=-0.15, mouth="side", asym=1),
    "smug":      dict(tilt=8,   by=0.0,  eye=0.65, curve=0.6,  mouth="smirk", asym=1),
    "tired":     dict(tilt=-6,  by=-0.12, eye=0.45, curve=-0.1, mouth=None),
    "determined": dict(tilt=14, by=-0.06, eye=0.9, curve=0.0,  mouth="clench"),
    "shy":       dict(tilt=-10, by=0.05, eye=0.8,  curve=0.35, mouth=None, blush=1, look=(-0.4, 0.4)),
    "love":      dict(tilt=-6,  by=0.15, eye=1.0,  curve=0.8,  mouth=None, blush=1, hearts=1),
    "sleeping":  dict(tilt=-4,  by=-0.05, eye=0.0, curve=0.2,  mouth=None),
    "worried":   dict(tilt=-14, by=0.12, eye=1.05, curve=-0.3, mouth=None),
    "disgusted": dict(tilt=10,  by=-0.05, eye=0.6, curve=-0.6, mouth="side"),
    "evil":      dict(tilt=22,  by=-0.1, eye=0.7,  curve=0.8,  mouth="open_smile", asym=0),
}

def _rd(v):
    return v

def head_xf(hc, hr, f, roll):
    """Local (facing-right, units of hr) -> world."""
    a = math.radians(roll * f)
    ca, sa = math.cos(a), math.sin(a)
    def T(p):
        x, y = p[0] * f * hr, p[1] * hr
        return (hc[0] + x * ca - y * sa, hc[1] + x * sa + y * ca)
    return T

def arc_pts(r, t0, t1, n=14):
    return [(r * math.cos(math.radians(t0 + (t1 - t0) * i / n)),
             r * math.sin(math.radians(t0 + (t1 - t0) * i / n))) for i in range(n + 1)]

# ---------------------------------------------------------------- hair
def hair_layers(style, T, hair, sway, rng, hr, tile, lw):
    """Return (back_draw, front_draw) callables for the style."""
    dark = shade(hair, -0.28)
    def poly(pts, col=None, outline=True):
        tile.poly([T(p) for p in pts], col or hair, dark if outline else None, lw * 0.55)
    cap = arc_pts(1.1, 158, 380 - 20, 16)       # back-low -> over top -> front
    def fringe_cap(depth=0.55, sweep=0.0):
        pts = list(cap)
        pts += [(0.98, -0.30), (0.78, -0.55 + sweep * 0.1), (0.35, -0.72 + depth * 0.1), (-0.15, -0.66), (-0.6, -0.48), (-0.95, -0.12)]
        return pts
    back = lambda: None
    front = lambda: None
    sw = sway
    if style in (None, "none", "bald"):
        return back, front
    if style == "short":
        front = lambda: poly(fringe_cap())
    elif style == "buzz":
        def front():
            tile.poly([T(p) for p in cap + [(0.9, -0.55), (-0.9, -0.3)]], shade(hair, 0.0), None, 0)
    elif style == "spiky":
        def front():
            pts = []
            n = 9
            for i in range(n):
                t = 170 + (360 - 170 + 10) * i / n
                pts.append((1.05 * math.cos(math.radians(t)), 1.05 * math.sin(math.radians(t))))
                t2 = 170 + (360 - 170 + 10) * (i + 0.5) / n
                rr = 1.55 + 0.3 * rng.random()
                pts.append((rr * math.cos(math.radians(t2)), rr * math.sin(math.radians(t2))))
            pts += [(1.0, -0.2), (0.7, -0.45), (0.1, -0.6), (-0.6, -0.4), (-0.95, -0.1)]
            poly(pts)
    elif style == "wild":
        def front():
            pts = []
            n = 16
            for i in range(n):
                t = 150 + (400 - 150) * i / n
                pts.append((1.0 * math.cos(math.radians(t)), 1.0 * math.sin(math.radians(t))))
                t2 = 150 + (400 - 150) * (i + 0.5) / n
                rr = 1.5 + 0.55 * rng.random()
                pts.append((rr * math.cos(math.radians(t2)), rr * math.sin(math.radians(t2))))
            pts += [(0.95, -0.2), (0.6, -0.5), (0, -0.55), (-0.7, -0.35)]
            poly(pts)
    elif style == "long":
        def back():
            s = sw * 0.55
            pts = [(-0.2, -1.0), (-1.0, -0.5), (-1.15, 0.3), (-1.2 + s * 0.2, 1.6), (-1.1 + s * 0.8, 2.9), (-0.5 + s * 1.1, 3.3),
                   (0.1 + s, 2.9), (0.0 + s * 0.6, 1.3), (0.55, 0.3), (0.95, -0.2), (0.4, -1.0)]
            poly(pts)
        front = lambda: poly(fringe_cap(sweep=1))
    elif style == "bob":
        def back():
            poly([(-0.2, -1.0), (-1.1, -0.4), (-1.25, 0.5), (-1.0 + sw * 0.1, 1.15), (0.3, 1.0), (0.8, 0.1), (0.4, -1.0)])
        front = lambda: poly(fringe_cap(sweep=1))
    elif style == "ponytail":
        def back():
            s = sw * 0.9
            p0, p1 = T((-0.85, -0.55)), T((-1.45 + s * 0.2, 0.05 + abs(s) * 0.05))
            p2 = T((-1.55 + s * 0.7, 1.15 + abs(s) * 0.15))
            p3 = T((-1.3 + s * 0.9, 2.2))
            tile.capsule(p0, p1, hr * 0.2, hr * 0.3, hair, dark, lw * 0.4)
            tile.capsule(p1, p2, hr * 0.3, hr * 0.26, hair, dark, lw * 0.4)
            tile.capsule(p2, p3, hr * 0.26, hr * 0.06, hair, dark, lw * 0.4)
        def front():
            poly(fringe_cap())
            tile.circle(T((-0.9, -0.5)), hr * 0.17, shade(hair, -0.35))
    elif style == "bun":
        def front():
            tile.circle(T((-0.1, -1.28)), hr * 0.42, hair, dark, lw * 0.55)
            poly(fringe_cap())
    elif style == "curly":
        def front():
            for i in range(11):
                t = 160 + (400 - 160) * i / 10
                c = (1.05 * math.cos(math.radians(t)), 1.05 * math.sin(math.radians(t)))
                tile.circle(T(c), hr * 0.34, hair, dark, lw * 0.5)
            poly(fringe_cap(), None) if False else tile.poly([T(p) for p in [(0.9, -0.3), (0.3, -0.7), (-0.4, -0.6), (-0.9, -0.2), (0, -1.0)]], hair)
    elif style == "afro":
        def back():
            tile.circle(T((-0.1, -0.35)), hr * 1.5, hair, dark, lw * 0.55)
        def front():
            tile.poly([T(p) for p in [(0.98, -0.3), (0.6, -0.6), (0, -0.7), (-0.6, -0.5), (-0.9, -0.15), (0, -1.1)]], hair)
    elif style == "pigtails":
        def back():
            for sgn in (1, -1):
                tile.capsule(T((0.2 * sgn, -0.6)), T((1.2 * sgn - 0.1 * sw, 0.3)), hr * 0.22, hr * 0.32, hair, dark, lw * 0.5)
                tile.capsule(T((1.2 * sgn - 0.1 * sw, 0.3)), T((1.35 * sgn + 0.3 * sw, 1.6)), hr * 0.32, hr * 0.1, hair, dark, lw * 0.5)
        front = lambda: poly(fringe_cap())
    else:
        front = lambda: poly(fringe_cap())
    return back, front

# ---------------------------------------------------------------- hats
def draw_hat(kind, T, col, trim, hr, tile, lw, f):
    if not kind or kind == "none":
        return
    dark = shade(col, -0.3)
    ow = lw * 0.6
    P = lambda pts: [T(p) for p in pts]
    if kind == "cap":
        dome = arc_pts(1.14, 180, 360, 14) + [(1.0, -0.28), (-1.0, -0.28)]
        tile.poly(P(dome), col, dark, ow)
        tile.poly(P([(0.9, -0.34), (2.0, -0.2), (2.0, -0.06), (0.8, -0.2)]), shade(col, -0.12), dark, ow)
        tile.circle(T((-0.02, -1.14)), hr * 0.08, trim or dark)
    elif kind == "beanie":
        tile.poly(P(arc_pts(1.16, 180, 360, 14) + [(1.0, -0.22), (-1.0, -0.22)]), col, dark, ow)
        tile.poly(P([(-1.08, -0.42), (1.08, -0.42), (1.08, -0.15), (-1.08, -0.15)]), trim or shade(col, 0.2), dark, ow)
        tile.circle(T((0, -1.28)), hr * 0.22, trim or shade(col, 0.3), dark, ow)
    elif kind == "tophat":
        tile.poly(P([(-0.75, -0.9), (0.75, -0.9), (0.68, -2.3), (-0.68, -2.3)]), col, dark, ow)
        tile.poly(P([(-0.74, -1.0), (0.74, -1.0), (0.74, -0.8), (-0.74, -0.8)]), trim or "#b0273a", dark, ow)
        tile.ellipse(T((0, -0.85)), hr * 1.35, hr * 0.2, col, 0, dark, ow)
    elif kind == "cowboy":
        tile.poly(P([(-0.7, -0.95), (0.7, -0.95), (0.62, -1.7), (0.2, -1.5), (-0.2, -1.5), (-0.62, -1.7)]), col, dark, ow)
        tile.ellipse(T((0, -0.85)), hr * 1.9, hr * 0.28, shade(col, 0.08), 0, dark, ow)
    elif kind == "chef":
        for c, r in (((-0.55, -1.5), 0.5), ((0.0, -1.75), 0.58), ((0.55, -1.5), 0.5)):
            tile.circle(T(c), hr * r, col, dark, ow)
        tile.poly(P([(-0.85, -1.4), (0.85, -1.4), (0.8, -0.8), (-0.8, -0.8)]), col, dark, ow)
    elif kind == "crown":
        tile.poly(P([(-0.8, -0.95), (-0.8, -1.7), (-0.4, -1.35), (0, -1.9), (0.4, -1.35), (0.8, -1.7), (0.8, -0.95)]), "#e8c34a", "#8d6a12", ow)
        tile.circle(T((0, -1.2)), hr * 0.12, "#d7263d")
    elif kind == "headband":
        tile.poly(P([(-1.1, -0.55), (1.1, -0.55), (1.1, -0.32), (-1.1, -0.32)]), col, dark, ow * 0.6)
    elif kind == "helmet":
        tile.poly(P(arc_pts(1.22, 170, 370, 16) + [(1.0, -0.2), (-1.0, -0.2)]), col, dark, ow)
        tile.poly(P([(-0.2, -1.2), (0.2, -1.2), (0.2, -0.3), (-0.2, -0.3)]), trim or shade(col, 0.25))
    elif kind == "bow":
        tile.poly(P([(0.2, -1.15), (-0.5, -1.55), (-0.5, -0.8)]), col, dark, ow)
        tile.poly(P([(0.2, -1.15), (0.9, -1.55), (0.9, -0.8)]), col, dark, ow)
        tile.circle(T((0.2, -1.15)), hr * 0.18, shade(col, -0.2))
    elif kind == "witch":
        tile.ellipse(T((0, -0.85)), hr * 1.8, hr * 0.22, col, 0, dark, ow)
        tile.poly(P([(-0.8, -0.9), (0.8, -0.9), (0.15, -2.6), (-0.1, -2.5)]), col, dark, ow)

def draw_eyewear(kind, T, ex, ey, er, hr, tile, lw, col, f, spacing):
    if not kind or kind == "none":
        return
    c = col or "#222"
    R = er * 1.55
    if kind in ("glasses", "round_glasses", "square_glasses"):
        for e in ex:
            if kind == "square_glasses":
                tile.poly([T((e[0] - er * 1.4, e[1] - er * 1.2)), T((e[0] + er * 1.4, e[1] - er * 1.2)),
                           T((e[0] + er * 1.4, e[1] + er * 1.2)), T((e[0] - er * 1.4, e[1] + er * 1.2))], None, c, lw * 0.5)
            else:
                tile.circle(T(e), hr * R * 0.78, (0, 0, 0, 0)[:3] if False else "#ffffff", c, lw * 0.5)
        tile.line([T((ex[0][0] + er * 1.3, ex[0][1])), T((ex[1][0] - er * 1.3, ex[1][1]))], lw * 0.5, c)
    elif kind in ("sunglasses", "shades"):
        for e in ex:
            tile.poly([T((e[0] - er * 1.5, e[1] - er * 1.1)), T((e[0] + er * 1.5, e[1] - er * 1.1)),
                       T((e[0] + er * 1.2, e[1] + er * 1.5)), T((e[0] - er * 1.2, e[1] + er * 1.5))], "#101018", "#000000", lw * 0.4)
        tile.line([T((ex[0][0] + er * 1.4, ex[0][1] - er * 0.6)), T((ex[1][0] - er * 1.4, ex[1][1] - er * 0.6))], lw * 0.5, "#000")
    elif kind == "goggles":
        tile.poly([T((-1.15, ey - 0.35)), T((1.15, ey - 0.35)), T((1.15, ey + 0.3)), T((-1.15, ey + 0.3))], "#9fd8ee", "#2b3a4a", lw * 0.7)

# ---------------------------------------------------------------- face
def blend_emotion(a: dict, b: dict, t: float) -> dict:
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        if isinstance(va, (int, float)) or isinstance(vb, (int, float)):
            va = va if isinstance(va, (int, float)) else 0
            vb = vb if isinstance(vb, (int, float)) else 0
            out[k] = va + (vb - va) * t
        elif k == "look":
            va = va or (0, 0)
            vb = vb or (0, 0)
            out[k] = (va[0] + (vb[0] - va[0]) * t, va[1] + (vb[1] - va[1]) * t)
        else:
            out[k] = vb if t >= 0.5 else va
    return out

def emotion_state(name):
    e = dict(EMOTIONS.get(name or "neutral", EMOTIONS["neutral"]))
    e.setdefault("look", (0.0, 0.0))
    for k in ("blush", "tear", "sweat", "vein", "hearts", "asym"):
        e.setdefault(k, 0)
    return e

def _heart(tile, c, r, col):
    pts = []
    for i in range(24):
        t = math.pi * 2 * i / 24
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((c[0] + x * r / 17.0, c[1] + y * r / 17.0))
    tile.poly(pts, col)

def draw_face(tile, hc, hr, f, roll, turn, fs, lw, line, face_col, style="eyes", lashes=False,
              eyewear=None, eyewear_col=None, freckles=False, nose=False, eye_col=None):
    T = head_xf(hc, hr, f, roll)
    fx = 0.10 + 0.40 * turn
    half = 0.38 * (1 - 0.3 * turn)
    ey = -0.04
    er = 0.19
    ink = line
    eyes = [(fx - half, ey), (fx + half, ey)]   # [near, far] in local coords
    blink = fs.get("blink", 0.0)
    openness = max(0.0, min(1.4, fs.get("eye", 1.0) * (1 - blink)))
    lx, ly = fs.get("look", (0, 0))
    lwf = lw * 0.30
    if style != "none":
        for idx, (cx, cy) in enumerate(eyes):
            if idx == 1 and turn > 0.85:
                continue
            if openness < 0.2:
                up = fs.get("curve", 0) > 0.5
                a, b_, c = T((cx - er * 1.0, cy + (0.05 if up else -0.03))), T((cx, cy + (-0.2 if up else 0.18))), T((cx + er * 1.0, cy + (0.05 if up else -0.03)))
                tile.line(bezier(a, b_, c, 8), lwf * 1.15, ink)
            elif style == "dots":
                tile.ellipse(T((cx, cy)), hr * er * 0.62, hr * er * 0.62 * min(1.2, openness + 0.1), ink)
            else:
                ry = er * min(1.15, openness)
                tile.ellipse(T((cx, cy)), hr * er * 1.02, hr * ry * 1.02, "#ffffff", 0, ink, lwf * 0.8)
                pr = er * 0.58
                px, py = cx + lx * er * 0.45, cy + ly * er * 0.4 * min(1, openness)
                if fs.get("hearts", 0) > 0.5:
                    _heart(tile, T((px, py)), hr * 0.17, "#e8416a")
                else:
                    tile.ellipse(T((px, py)), hr * pr, hr * min(pr, ry * 0.95), eye_col or ink)
                    tile.circle(T((px + 0.05, py - 0.05)), hr * 0.035, "#ffffff")
            if lashes and openness > 0.2:
                outer = -1 if idx == 0 else 1
                for k in (-0.35, 0.0, 0.35):
                    base = (cx + outer * er * 0.9, cy - er * 0.6 + k * 0.1)
                    tile.line([T(base), T((base[0] + outer * 0.12, base[1] - 0.12 + k * 0.1))], lwf * 0.7, ink)
        # brows
        tilt = fs.get("tilt", 0.0)
        by = fs.get("by", 0.0)
        for idx, (cx, cy) in enumerate(eyes):
            if idx == 1 and turn > 0.85:
                continue
            inner_dir = 1 if idx == 0 else -1          # toward face centre
            dy = math.tan(math.radians(tilt)) * 0.17
            raise_ = by * 0.3 + (0.12 * fs.get("asym", 0) if idx == 1 else 0)
            yb = cy - 0.36 - raise_
            a = (cx - inner_dir * 0.17, yb - dy)       # outer end
            b_ = (cx + inner_dir * 0.17, yb + dy)      # inner end
            tile.line([T(a), T(b_)], lwf * 1.1, ink)
    # nose (optional small hook in profile)
    if nose:
        tile.line([T((fx + 0.02, 0.05)), T((fx + 0.1 + 0.15 * turn, 0.22)), T((fx + 0.0, 0.25))], lwf * 0.7, ink)
    # cheeks / marks
    if fs.get("blush", 0) > 0.05:
        bc = mix(face_col, "#ff6f8f", 0.45 * min(1, fs["blush"]))
        for cx in (fx - half * 1.15, fx + half * 1.15):
            tile.ellipse(T((cx, 0.28)), hr * 0.16, hr * 0.09, bc)
    if freckles:
        for dx_, dy_ in ((-0.1, 0.18), (0.05, 0.22), (0.2, 0.17), (0.4, 0.2), (0.55, 0.16)):
            tile.circle(T((fx - 0.25 + dx_, dy_ + 0.08)), hr * 0.022, "#b9825b")
    # mouth
    mx, my = fx + 0.05 * turn, 0.46
    mw = 0.30 * (1 - 0.3 * turn)
    o = fs.get("open", 0.0)
    wid = fs.get("wide", 1.0)
    curve = fs.get("curve", 0.0)
    shape = fs.get("mouth")
    dark = shade(ink, 0.0)
    inner = "#2b1418"
    tongue = "#e0707e"
    mlw = lwf * 1.05
    if o > 0.05 and shape not in ("clench",):
        rx = mw * (0.55 + 0.45 * wid)
        ry = 0.03 + 0.20 * o
        tile.ellipse(T((mx, my + ry * 0.4)), hr * rx, hr * ry, inner, 0, ink, lwf * 0.6)
        if o > 0.45:
            tile.ellipse(T((mx, my + ry * 0.9)), hr * rx * 0.55, hr * ry * 0.4, tongue)
    elif shape in ("open_smile", "open_smile_big"):
        h = 0.26 if shape == "open_smile" else 0.38
        w = mw * 1.1
        pts = [T((mx - w, my - 0.03)), T((mx + w, my - 0.03))] + bezier3(T((mx + w, my - 0.03)), T((mx + w * 0.8, my + h * 1.45)), T((mx - w * 0.8, my + h * 1.45)), T((mx - w, my - 0.03)), 12)
        tile.d.polygon([tile.P(p) for p in pts], fill=(*hex_to_rgb(inner), 255))
        tile.line(pts + [pts[0]], mlw, ink)
        tile.ellipse(T((mx, my + h * 0.9)), hr * w * 0.55, hr * h * 0.28, tongue)
    elif shape == "open_frown":
        w = mw
        pts = bezier3(T((mx - w, my + 0.22)), T((mx - w * 0.7, my - 0.18)), T((mx + w * 0.7, my - 0.18)), T((mx + w, my + 0.22)), 12)
        tile.d.polygon([tile.P(p) for p in pts], fill=(*hex_to_rgb(inner), 255))
        tile.line(pts + [pts[0]], mlw, ink)
    elif shape == "o":
        tile.ellipse(T((mx, my + 0.08)), hr * 0.13, hr * 0.17, inner, 0, ink, lwf * 0.7)
    elif shape == "open_wobble":
        tile.ellipse(T((mx, my + 0.06)), hr * 0.2, hr * 0.14, inner, 0, ink, lwf * 0.7)
    elif shape == "clench":
        w = mw * 0.9
        tile.poly([T((mx - w, my - 0.04)), T((mx + w, my - 0.04)), T((mx + w, my + 0.1)), T((mx - w, my + 0.1))], "#ffffff", ink, lwf * 0.7)
        for k in (-0.5, 0, 0.5):
            tile.line([T((mx + w * k, my - 0.04)), T((mx + w * k, my + 0.1))], lwf * 0.4, ink)
    elif shape == "side":
        tile.line([T((mx - mw * 0.8, my + 0.05)), T((mx + mw * 0.2, my + 0.0)), T((mx + mw * 0.8, my - 0.06))], mlw, ink)
    elif shape == "smirk":
        pts = bezier3(T((mx - mw * 0.8, my + 0.04)), T((mx - mw * 0.2, my + 0.1)), T((mx + mw * 0.4, my + 0.06)), T((mx + mw * 0.9, my - 0.1)), 10)
        tile.line(pts, mlw, ink)
    else:
        c_ = curve * 0.19
        a, b_, c2 = T((mx - mw, my - c_ * 0.3)), T((mx, my + c_ + 0.04)), T((mx + mw, my - c_ * 0.3))
        tile.line(bezier(a, b_, c2, 12), mlw, ink)
    if fs.get("tear", 0) > 0.5:
        for cx in (fx - half, fx + half):
            tile.ellipse(T((cx, 0.28)), hr * 0.06, hr * 0.12, "#6ec6ff")
    if fs.get("sweat", 0) > 0.5:
        tile.ellipse(T((0.95, -0.5)), hr * 0.08, hr * 0.14, "#7fd0ff", 0, "#2b6c91", lwf * 0.3)
    if fs.get("vein", 0) > 0.5:
        c = T((0.7, -0.78))
        for a_, b_ in ((-0.1, 0.0), (0.0, 0.1)):
            tile.line([(c[0] - hr * 0.1, c[1] + a_ * hr), (c[0] + hr * 0.1, c[1] + b_ * hr)], lwf * 0.8, "#d7263d")
    draw_eyewear(eyewear, T, eyes, ey, er, hr, tile, lw, eyewear_col, f, half)
