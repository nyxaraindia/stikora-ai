"""Clothing, accessories and held props, all drawn procedurally from the posed skeleton."""
from __future__ import annotations
import math
from .util import shade, mix, hex_to_rgb
from .draw import bezier, bezier3, add, sub, mul, norm, perp, lerp2

TOPS = ["tee", "longsleeve", "shirt", "tank", "hoodie", "sweater", "jacket", "coat", "trench", "labcoat", "kurta", "vest", "suit", "croptop", "blouse", "none"]
BOTTOMS = ["pants", "jeans", "shorts", "leggings", "joggers", "skirt_mini", "skirt_knee", "skirt_long", "skirt_pleated", "mundu", "none"]
DRESSES = ["sundress", "dress", "slip_dress", "gown", "saree", "kasavu_saree", "robe", "kimono_robe", "none"]
OUTER = ["cape", "poncho", "none"]
SHOES = ["sneakers", "boots", "heels", "dress_shoes", "sandals", "barefoot", "none"]
NECK = ["scarf", "tie", "bowtie", "necklace", "collar", "none"]
BACK = ["backpack", "satchel", "none"]
EXTRAS = ["headphones", "earrings", "belt", "watch", "gloves", "sash", "bracelet", "mask"]
PROPS = ["phone", "book", "umbrella", "sword", "cup", "flashlight", "suitcase", "bat", "mic", "balloon", "staff", "lantern", "camera", "flower", "wand", "bag", "magnifier", "key", "none"]

LONG_SLEEVE = {"longsleeve", "shirt", "hoodie", "sweater", "jacket", "coat", "trench", "labcoat", "kurta", "suit", "blouse"}
SHORT_SLEEVE = {"tee", "croptop"}
HEM = {"tee": -0.08, "longsleeve": -0.1, "shirt": -0.12, "tank": -0.08, "hoodie": -0.18, "sweater": -0.16, "jacket": -0.14,
       "coat": -0.62, "trench": -0.7, "labcoat": -0.6, "kurta": -0.62, "vest": -0.1, "suit": -0.2, "croptop": 0.3, "blouse": -0.08}

DEFAULT_COL = {"tee": "#3d7de0", "longsleeve": "#3d7de0", "shirt": "#f2f2f2", "tank": "#e8c34a", "hoodie": "#8a4fd0", "sweater": "#c26a4a",
               "jacket": "#2b2f3a", "coat": "#7a5a3a", "trench": "#b79a6a", "labcoat": "#f4f4f4", "kurta": "#e8c34a", "vest": "#2b6f4a",
               "suit": "#23283a", "croptop": "#e86a92", "blouse": "#f4efe6"}

def _col(item, default):
    if isinstance(item, dict):
        return item.get("color", default), item.get("trim")
    return default, None

class Ctx:
    """Everything garments need to draw one character in one frame."""
    def __init__(self, tile, J, P, f, spec, t, vel, lw, line, skin):
        self.tile, self.J, self.P, self.f, self.spec = tile, J, P, f, spec
        self.t, self.vel, self.lw, self.line, self.skin = t, vel, lw, line, skin
        self.H = P.H
        self.speed = min(1.5, math.hypot(*vel) / max(1.0, P.H))
        self.flow = max(-1.0, min(1.0, vel[0] * f / max(1.0, P.H)))   # forward speed -> trailing cloth
        o = spec.get("outfit", {})
        self.o = o

def torso_frame(C):
    J, P = C.J, C.P
    hip, chest = J["hip"], J["chest"]
    a = norm(sub(chest, hip))
    n = perp(a)
    turn = J["_pose"]["turn"]
    wsh = (P.sw * 0.5) * (1 - turn) + P.torso_w * 1.7 * turn
    whp = (P.hw * 0.5) * (1 - turn) + P.torso_w * 1.55 * turn
    L = math.hypot(chest[0] - hip[0], chest[1] - hip[1])
    return hip, a, n, L, wsh, whp

def pos(hip, a, n, L, u, s):
    return (hip[0] + a[0] * L * u + n[0] * s, hip[1] + a[1] * L * u + n[1] * s)

def hemline(pts_l, pts_r, wave, t, n=10, amp=0.0, phase=0.0):
    out = []
    for i in range(n + 1):
        k = i / n
        p = lerp2(pts_l, pts_r, k)
        out.append((p[0], p[1] + math.sin(phase + t * 5.0 + k * 7.0) * amp * (0.4 + wave)))
    return out

# ------------------------------------------------------------------ torso garments
def draw_top(C, kind, col, trim):
    T = C.tile
    hip, a, n, L, wsh, whp = torso_frame(C)
    pad = C.lw * 0.45
    ow = C.lw * 0.4
    dark = shade(col, -0.3)
    hem = HEM.get(kind, -0.1)
    wst = min(wsh, whp) * (0.82 if kind in ("blouse", "croptop", "tank") else 0.95)
    u_hem = hem
    if kind == "croptop":
        u_hem = 0.32
    stations = [(1.02, wsh + pad), (0.45, wst + pad), (0.0, whp + pad)]
    if u_hem < 0:
        flare = 1.0 + (0.25 if kind in ("coat", "trench", "labcoat", "kurta") else 0.05) * (-u_hem * 2)
        stations += [(u_hem * 0.5, (whp + pad) * (1 + (flare - 1) * 0.5)), (u_hem, (whp + pad) * flare)]
    elif u_hem > 0:
        stations = [s for s in stations if s[0] >= u_hem]
        stations.append((u_hem, wst + pad))
    sway = math.sin(C.t * 3 + 1) * C.lw * 0.15 * (0 if u_hem >= -0.2 else 1) - C.flow * C.lw * 0.8 * (1 if u_hem < -0.3 else 0)
    L_pts, R_pts = [], []
    for (u, w) in stations:
        sw_ = sway * max(0.0, -u)
        L_pts.append(pos(hip, a, n, L, u, w + sw_))
        R_pts.append(pos(hip, a, n, L, u, -w + sw_))
    shoulders_top = pos(hip, a, n, L, 1.06, 0)
    poly = [L_pts[0]] + [shoulders_top] + [R_pts[0]] + R_pts[1:] + L_pts[1:][::-1]
    T.poly(poly, col, dark, ow)
    turn = C.J["_pose"]["turn"]
    center = [pos(hip, a, n, L, u, 0) for u in (1.0, 0.0, min(0.0, u_hem))]
    if kind in ("jacket", "coat", "trench", "labcoat", "suit", "vest") and turn < 0.75:
        inner = trim or shade(col, 0.35) if kind in ("jacket", "coat", "trench", "vest") else "#dfe6f0"
        if kind == "suit":
            inner = "#f4f4f4"
        wI = (wst + pad) * 0.28 * (1 - turn)
        T.poly([pos(hip, a, n, L, 1.0, wI), pos(hip, a, n, L, u_hem, wI * 1.2), pos(hip, a, n, L, u_hem, -wI * 1.2), pos(hip, a, n, L, 1.0, -wI)], inner, dark, ow * 0.5)
        T.line([pos(hip, a, n, L, 1.0, 0), pos(hip, a, n, L, u_hem, 0)], ow * 0.7, dark)
    elif kind in ("jacket", "coat", "trench", "labcoat", "suit") and turn >= 0.75:
        T.line([pos(hip, a, n, L, 1.0, -wsh * 0.2), pos(hip, a, n, L, u_hem, -whp * 0.3)], ow * 0.8, dark)
    if kind == "hoodie":
        T.ellipse(pos(hip, a, n, L, 1.1, 0), wsh * 0.85, C.P.head_r * 0.35, shade(col, -0.08), math.degrees(math.atan2(a[0], -a[1])) * -1 + 90 * 0, dark, ow * 0.7)
        T.poly([pos(hip, a, n, L, 0.12, whp * 0.9), pos(hip, a, n, L, 0.12, -whp * 0.9), pos(hip, a, n, L, -0.02, -whp * 0.7), pos(hip, a, n, L, -0.02, whp * 0.7)], shade(col, -0.1), dark, ow * 0.5)
        for s_ in (0.2, -0.2):
            T.line([pos(hip, a, n, L, 1.0, wsh * s_), pos(hip, a, n, L, 0.65, wsh * s_ * 0.8)], ow * 0.6, "#f4f4f4")
    if kind in ("trench", "coat"):
        T.poly([pos(hip, a, n, L, 0.12, wst + pad * 1.4), pos(hip, a, n, L, 0.12, -wst - pad * 1.4), pos(hip, a, n, L, 0.04, -wst - pad * 1.4), pos(hip, a, n, L, 0.04, wst + pad * 1.4)], shade(col, -0.35), dark, ow * 0.4)
    if kind == "labcoat":
        for s_ in (0.6, -0.6):
            T.poly([pos(hip, a, n, L, -0.12, whp * s_), pos(hip, a, n, L, -0.12, whp * s_ * 1.5), pos(hip, a, n, L, -0.3, whp * s_ * 1.5), pos(hip, a, n, L, -0.3, whp * s_)], shade(col, -0.06), dark, ow * 0.4)
        T.circle(pos(hip, a, n, L, 0.78, wsh * 0.55), C.lw * 0.25, "#2b6cb0")
    if kind == "kurta" and trim:
        for u in (1.0, 0.92):
            T.line([pos(hip, a, n, L, u, wsh * 0.15), pos(hip, a, n, L, u - 0.2, wsh * 0.15)], ow * 0.6, trim)
    if kind == "tee" and trim:
        T.line([pos(hip, a, n, L, 0.9, -wsh), pos(hip, a, n, L, 0.9, wsh)], ow * 0.8, trim)
    if kind in ("shirt", "blouse"):
        for u in (0.8, 0.55, 0.3):
            T.circle(pos(hip, a, n, L, u, 0), C.lw * 0.12, dark)

def sleeve_spec(C):
    """(coverage_upper, coverage_fore, color, trim) for the top, or None"""
    o = C.o
    top = o.get("top")
    dress = o.get("dress")
    for item in (dress, top):
        k = item.get("type") if isinstance(item, dict) else item
        if k in (None, "none", "tank", "vest", "slip_dress", "sundress", "gown", "saree", "kasavu_saree") and item is not None and k not in ("saree", "kasavu_saree", "gown", "sundress"):
            continue
        if k in LONG_SLEEVE or k in ("robe", "kimono_robe"):
            c, tr = _col(item, DEFAULT_COL.get(k, "#8a4fd0"))
            return (1.0, 1.0, c, tr, 1.0)
        if k in SHORT_SLEEVE:
            c, tr = _col(item, DEFAULT_COL.get(k, "#3d7de0"))
            return (0.55, 0.0, c, tr, 1.0)
        if k in ("saree", "kasavu_saree"):
            c = o.get("blouse", "#c9a227")
            return (0.5, 0.0, c, None, 1.0)
        if k in ("gown", "sundress"):
            pass
    return None

def draw_arm(C, side, J):
    """Skin arm + sleeve + hand/glove."""
    T, P = C.tile, C.P
    sh = J["sh_" + side]
    e, w, h = J["elb_" + side], J["wri_" + side], J["hand_" + side]
    far = side == "f"
    skin = C.line
    r = P.limb
    lw = C.lw
    shade_f = -0.18 if far else 0.0
    base = shade(C.line, 0.18 + shade_f) if far else C.line
    T.capsule(sh, e, r * 1.12, r * 0.95, base)
    T.capsule(e, w, r * 0.95, r * 0.8, base)
    sp = sleeve_spec(C)
    if sp:
        cu, cf, col, trim, _ = sp
        col2 = shade(col, -0.18) if far else col
        dark = shade(col2, -0.3)
        pad = r * 0.55
        if cu > 0:
            end = lerp2(sh, e, min(1.0, cu))
            T.capsule(sh, end, r * 1.12 + pad, r * 0.95 + pad * (1.0 if cu >= 1 else 1.15), col2, dark, lw * 0.25)
        if cf > 0:
            end = lerp2(e, w, min(1.0, cf))
            T.capsule(e, end, r * 0.95 + pad, r * 0.8 + pad * 0.9, col2, dark, lw * 0.25)
            T.circle(e, r * 0.95 + pad * 0.9, col2)
        if trim and cf > 0:
            T.capsule(lerp2(e, w, 0.88), w, r * 0.8 + pad * 1.2, r * 0.8 + pad * 1.2, trim)
    glove = [x for x in C.o.get("extras", []) if (x if isinstance(x, str) else x.get("type")) == "gloves"]
    hc = base
    if glove:
        gcol = glove[0].get("color", "#2b2f3a") if isinstance(glove[0], dict) else "#2b2f3a"
        hc = gcol
    T.circle(h, r * 1.5, hc, shade(hc, -0.3) if glove else None, lw * 0.15)
    ex = [x for x in C.o.get("extras", []) if (x if isinstance(x, str) else x.get("type")) in ("watch", "bracelet")]
    if ex and side == "n":
        d = norm(sub(w, e))
        T.capsule(sub(w, mul(d, r * 0.3)), add(w, mul(d, r * 0.3)), r * 1.25, r * 1.25, "#c9a227" if (ex[0] if isinstance(ex[0], str) else ex[0].get("type")) == "bracelet" else "#2b2f3a")

# ------------------------------------------------------------------ legs
def draw_leg(C, side, J):
    T, P = C.tile, C.P
    hp = J["hp_" + side]
    k, a, t = J["knee_" + side], J["ank_" + side], J["toe_" + side]
    far = side == "f"
    r = P.limb
    lw = C.lw
    base = shade(C.line, 0.18) if far else C.line
    T.capsule(hp, k, r * 1.25, r * 1.0, base)
    T.capsule(k, a, r * 1.0, r * 0.85, base)
    o = C.o
    bot = o.get("bottom")
    bk = bot.get("type") if isinstance(bot, dict) else bot
    dress = o.get("dress")
    bcol, btrim = _col(bot, "#2b3a5a")
    bcol = shade(bcol, -0.15) if far else bcol
    dark = shade(bcol, -0.3)
    pad = r * 0.5
    if bk in ("pants", "jeans", "joggers", "leggings", "shorts", "mundu"):
        thick = {"pants": 0.65, "jeans": 0.6, "joggers": 0.9, "leggings": 0.2, "shorts": 0.7, "mundu": 0.0}[bk]
        if bk == "mundu":
            return
        end = lerp2(hp, k, 0.62) if bk == "shorts" else k
        T.capsule(hp, end, r * 1.25 + r * thick, r * 1.0 + r * thick * 0.9, bcol, dark, lw * 0.25)
        if bk != "shorts":
            T.capsule(k, lerp2(k, a, 0.97), r * 1.0 + r * thick * 0.9, r * 0.85 + r * thick, bcol, dark, lw * 0.25)
            T.circle(k, r * 1.0 + r * thick * 0.9, bcol)
        if btrim and bk == "joggers":
            T.capsule(lerp2(k, a, 0.9), a, r * 1.5, r * 1.5, btrim)
    elif dress is None and bk is None:
        pass
    draw_shoe(C, side, J, base)

def draw_shoe(C, side, J, skin):
    T, P = C.tile, C.P
    a, t = J["ank_" + side], J["toe_" + side]
    k = J["knee_" + side]
    sh = C.o.get("shoes", "sneakers")
    kind = sh.get("type") if isinstance(sh, dict) else sh
    col, trim = _col(sh, "#d7263d" if kind == "sneakers" else "#2b2f3a")
    if side == "f":
        col = shade(col, -0.15)
    r = P.limb
    lw = C.lw
    dark = shade(col, -0.35)
    if kind in (None, "none", "barefoot"):
        T.capsule(a, t, r * 0.85, r * 0.6, skin)
        return
    heel = (a[0] - (t[0] - a[0]) * 0.18, a[1] + r * 0.4)
    if kind == "sneakers":
        T.capsule(heel, t, r * 1.45, r * 1.15, col, dark, lw * 0.22)
        T.capsule((heel[0], heel[1] + r * 0.95), (t[0], t[1] + r * 0.95), r * 0.5, r * 0.5, trim or "#f4f4f4")
    elif kind == "boots":
        top = lerp2(a, k, 0.35)
        T.capsule(top, a, r * 1.55, r * 1.55, col, dark, lw * 0.22)
        T.capsule(heel, t, r * 1.5, r * 1.2, col, dark, lw * 0.22)
    elif kind == "heels":
        tt = (t[0], t[1] - r * 0.3)
        T.capsule(a, tt, r * 0.95, r * 0.7, col, dark, lw * 0.2)
        T.line([(a[0] - (t[0] - a[0]) * 0.1, a[1] + r * 0.4), (a[0] - (t[0] - a[0]) * 0.1, a[1] + r * 2.4)], r * 0.7, dark)
    elif kind == "sandals":
        T.capsule(heel, t, r * 0.8, r * 0.6, skin)
        T.line([a, t], r * 0.45, col)
    else:
        T.capsule(heel, t, r * 1.25, r * 0.95, col, dark, lw * 0.2)

# ------------------------------------------------------------------ skirts / dresses
SKIRT_LEN = {"skirt_mini": 0.40, "skirt_knee": 0.74, "skirt_long": 0.98, "skirt_pleated": 0.55, "sundress": 0.72, "dress": 0.78,
             "slip_dress": 0.9, "gown": 1.04, "saree": 1.0, "kasavu_saree": 1.0, "robe": 0.95, "kimono_robe": 0.95, "mundu": 0.98}
SKIRT_FLARE = {"skirt_mini": 2.3, "skirt_knee": 1.9, "skirt_long": 1.9, "skirt_pleated": 2.2, "sundress": 2.4, "dress": 2.1,
               "slip_dress": 1.5, "gown": 3.8, "saree": 1.55, "kasavu_saree": 1.55, "robe": 1.8, "kimono_robe": 1.6, "mundu": 1.5}

def draw_skirt(C, kind, col, trim, behind=False):
    T, P = C.tile, C.P
    J = C.J
    hip, a, n, L, wsh, whp = torso_frame(C)
    pad = C.lw * 0.45
    leg = P.thigh + P.shin
    ln = SKIRT_LEN.get(kind, 0.8) * leg
    waist_u = 0.12
    wp = whp + pad
    wL, wR = pos(hip, a, n, L, waist_u, wp), pos(hip, a, n, L, waist_u, -wp)
    kn, kf = J["knee_n"], J["knee_f"]
    mid_k = ((kn[0] + kf[0]) / 2, (kn[1] + kf[1]) / 2)
    down = norm((0.0, 1.0))
    ld = norm(sub(mid_k, hip))
    dirv = norm(lerp2(down, ld, 0.35))
    sway = -C.flow * P.s * 0.09 * (1.0 + P.thigh * 0.0)
    wc = pos(hip, a, n, L, waist_u, 0)
    hc = (wc[0] + dirv[0] * ln + C.f * sway * 0.0 + (-C.f * C.flow) * ln * 0.1 + math.sin(C.t * 2.2) * C.lw * 0.15 * (1 if ln > leg * 0.6 else 0.3),
          wc[1] + dirv[1] * ln)
    hw = wp * SKIRT_FLARE.get(kind, 1.6)
    legpush_n = (kn[0] - mid_k[0]) * 0.85
    legpush_f = (kf[0] - mid_k[0]) * 0.85
    hl = (hc[0] + hw + legpush_n, hc[1] + (kn[1] - mid_k[1]) * 0.25)
    hr_ = (hc[0] - hw + legpush_f, hc[1] + (kf[1] - mid_k[1]) * 0.25)
    # ensure hl is screen-left
    if hl[0] < hr_[0]:
        hl, hr_ = hr_, hl
    if wL[0] < wR[0]:
        pass
    left_top, right_top = (wL, wR) if wL[0] >= wR[0] else (wR, wL)
    amp = C.lw * (0.25 + 0.55 * C.speed) * (1.0 if kind in ("gown", "dress", "sundress", "saree", "kasavu_saree", "skirt_long") else 0.5)
    hem = hemline(hr_, hl, C.speed, C.t, n=14, amp=amp, phase=1.3)
    dark = shade(col, -0.32)
    bulge = hw * 0.12
    lcurve = bezier3(left_top, lerp2(left_top, hl, 0.35), (lerp2(left_top, hl, 0.7)[0] + bulge, lerp2(left_top, hl, 0.7)[1]), hem[-1], 10)
    rcurve = bezier3(hem[0], (lerp2(right_top, hr_, 0.7)[0] - bulge, lerp2(right_top, hr_, 0.7)[1]), lerp2(right_top, hr_, 0.35), right_top, 10)
    shape = lcurve + hem[::-1][1:-1] + rcurve
    T.poly(shape, col, dark, C.lw * 0.4)
    # folds
    for k in (0.2, 0.4, 0.6, 0.8):
        top = lerp2(right_top, left_top, k)
        bot = hem[int(k * (len(hem) - 1))]
        mid = (lerp2(top, bot, 0.5)[0] + (k - 0.5) * hw * 0.2, lerp2(top, bot, 0.5)[1])
        T.line(bezier(top, mid, bot, 8), C.lw * 0.14, shade(col, -0.16))
    if kind == "skirt_pleated":
        for k in [i / 9 for i in range(10)]:
            T.line([lerp2(right_top, left_top, k), hem[int(k * (len(hem) - 1))]], C.lw * 0.1, shade(col, -0.25))
    if trim:
        T.line(hem, C.lw * 0.5, trim)
    # waistband
    T.poly([left_top, right_top, (right_top[0], right_top[1] + C.lw * 0.9), (left_top[0], left_top[1] + C.lw * 0.9)], shade(col, -0.12), dark, C.lw * 0.2)
    return dict(hem=hem, left_top=left_top, right_top=right_top)

def draw_dress(C, kind, col, trim):
    T = C.tile
    hip, a, n, L, wsh, whp = torso_frame(C)
    if kind in ("saree", "kasavu_saree"):
        gold = "#d4a72c"
        body = col if kind == "saree" else "#f6efdc"
        border = trim or (gold if kind == "kasavu_saree" else shade(col, -0.35))
        g = draw_skirt(C, kind, body, border)
        blouse = C.o.get("blouse", "#c9a227" if kind == "kasavu_saree" else shade(col, 0.2))
        draw_top(C, "blouse", blouse, None)
        # pallu across chest
        J = C.J
        s_n, h_f = J["sh_n"], J["hp_f"]
        turn = J["_pose"]["turn"]
        w_ = C.lw * 2.0
        p0, p1 = pos(hip, a, n, L, 1.04, wsh * 0.7), pos(hip, a, n, L, 0.0, -whp * 0.9)
        nn = perp(norm(sub(p1, p0)))
        band = [add(p0, mul(nn, w_)), add(p1, mul(nn, w_ * 0.8)), sub(p1, mul(nn, w_ * 0.8)), sub(p0, mul(nn, w_))]
        T.poly(band, body, shade(body, -0.3), C.lw * 0.3)
        T.line([add(p0, mul(nn, w_ * 0.8)), add(p1, mul(nn, w_ * 0.65))], C.lw * 0.35, border)
        tail0 = pos(hip, a, n, L, 1.0, wsh * 0.75)
        fl = -C.f * (0.1 + 0.5 * abs(C.flow)) * C.P.H
        tail = [tail0, (tail0[0] + fl * 0.5, tail0[1] + C.P.H * 0.28), (tail0[0] + fl + math.sin(C.t * 6) * C.lw * 0.5, tail0[1] + C.P.H * 0.5)]
        T.line(tail, C.lw * 1.9, body)
        T.line([add(tail[0], (C.lw * 0.8, 0)), add(tail[2], (C.lw * 0.8, 0))], C.lw * 0.3, border)
    elif kind in ("robe", "kimono_robe"):
        draw_skirt(C, kind, col, trim)
        draw_top(C, "coat", col, trim)
        T.poly([pos(hip, a, n, L, 0.2, whp * 1.3), pos(hip, a, n, L, 0.2, -whp * 1.3), pos(hip, a, n, L, 0.08, -whp * 1.3), pos(hip, a, n, L, 0.08, whp * 1.3)], trim or "#c9a227", shade(col, -0.3), C.lw * 0.2)
    else:
        top_kind = "tank" if kind in ("sundress", "slip_dress", "gown") else "tee"
        draw_skirt(C, kind, col, trim)
        draw_top(C, top_kind if kind != "dress" else "longsleeve", col, trim)
        if kind == "gown":
            T.line([pos(hip, a, n, L, 0.22, whp * 1.1), pos(hip, a, n, L, 0.22, -whp * 1.1)], C.lw * 0.7, trim or "#e8c34a")
        elif kind in ("dress", "sundress"):
            T.line([pos(hip, a, n, L, 0.2, whp * 1.05), pos(hip, a, n, L, 0.2, -whp * 1.05)], C.lw * 0.5, trim or shade(col, -0.25))

def draw_mundu(C, col, trim):
    g = draw_skirt(C, "mundu", col or "#f6efdc", trim or "#d4a72c")
    hip, a, n, L, wsh, whp = torso_frame(C)
    C.tile.line([pos(hip, a, n, L, 0.1, -whp * 0.2), g["hem"][len(g["hem"]) // 2]], C.lw * 0.22, shade(col or "#f6efdc", -0.2))

# ------------------------------------------------------------------ back / neck / extras
def draw_cape(C, col, trim):
    T = C.tile
    J = C.J
    hip, a, n, L, wsh, whp = torso_frame(C)
    f = C.f
    s0 = pos(hip, a, n, L, 1.0, wsh * 0.9)
    s1 = pos(hip, a, n, L, 1.0, -wsh * 0.9)
    length = C.P.H * 0.62
    fl = -f * (0.12 + 0.75 * abs(C.flow)) * C.P.H * 0.55 * (1 if C.flow >= -0.05 else 0.4)
    hem = []
    for i in range(9):
        k = i / 8
        base = lerp2(s0, s1, k)
        hem.append((base[0] + fl * (0.7 + 0.5 * k) + math.sin(C.t * 5.5 + k * 6) * C.lw * (0.4 + C.speed),
                    base[1] + length * (0.9 + 0.15 * math.sin(k * 3.14))))
    pts = [s0] + hem + [s1]
    T.poly(pts, col, shade(col, -0.35), C.lw * 0.4)
    T.line(hem, C.lw * 0.45, trim or shade(col, 0.25))
    T.poly([lerp2(s0, s1, 0.5), hem[3], hem[5]], shade(col, -0.12))

def draw_neck_item(C, kind, col, trim):
    T = C.tile
    J = C.J
    r = C.P.limb
    nt, ch = J["neck_top"], J["chest"]
    base = lerp2(ch, nt, 0.35)
    if kind == "scarf":
        T.capsule(lerp2(ch, nt, 0.15), lerp2(ch, nt, 0.85), r * 2.0, r * 1.8, col, shade(col, -0.3), C.lw * 0.2)
        t0 = lerp2(ch, nt, 0.3)
        fl = -C.f * (0.2 + 0.8 * abs(C.flow)) * C.P.H * 0.2
        T.line([t0, (t0[0] + fl * 0.5, t0[1] + C.P.H * 0.1), (t0[0] + fl, t0[1] + C.P.H * 0.2 + math.sin(C.t * 6) * C.lw * 0.4)], C.lw * 1.0, col)
    elif kind == "tie":
        d = norm(sub(ch, J["hip"]))
        k0 = lerp2(ch, J["hip"], 0.06)
        T.poly([k0, add(k0, (-r * 1.2, r * 1.5)), add(k0, mul(d, -C.P.torso * 0.4)), add(k0, (r * 1.2, r * 1.5))], col, shade(col, -0.35), C.lw * 0.15)
    elif kind == "bowtie":
        k0 = lerp2(ch, nt, 0.2)
        T.poly([k0, add(k0, (-r * 2.6, -r * 1.4)), add(k0, (-r * 2.6, r * 1.4))], col, shade(col, -0.35), C.lw * 0.12)
        T.poly([k0, add(k0, (r * 2.6, -r * 1.4)), add(k0, (r * 2.6, r * 1.4))], col, shade(col, -0.35), C.lw * 0.12)
    elif kind == "necklace":
        T.line(bezier(add(ch, (-r * 2.4, -r * 0.4)), add(ch, (0, r * 3.8)), add(ch, (r * 2.4, -r * 0.4)), 10), C.lw * 0.2, col or "#d4a72c")
        T.circle(add(ch, (0, r * 2.2)), r * 0.7, trim or "#d7263d")

def draw_back_item(C, kind, col, trim):
    T = C.tile
    hip, a, n, L, wsh, whp = torso_frame(C)
    f = C.f
    r = C.P.limb
    turn = C.J["_pose"]["turn"]
    bx = -f
    if kind == "backpack":
        c0 = pos(hip, a, n, L, 0.9, 0)
        c1 = pos(hip, a, n, L, 0.25, 0)
        off = (bx * (C.P.torso_w * (1.7 + 1.2 * turn)), 0)
        pts = [add(c0, mul(off, 0.8)), add(c0, mul(off, 3.6)), add(c1, mul(off, 3.6)), add(c1, mul(off, 0.8))]
        T.poly(pts, col, shade(col, -0.35), C.lw * 0.3)
        T.line([add(c0, mul(off, 1.9)), add(c1, mul(off, 1.9))], C.lw * 0.2, shade(col, -0.3))
    elif kind == "satchel":
        s = pos(hip, a, n, L, 1.0, wsh * 0.6)
        b = pos(hip, a, n, L, 0.0, -whp * 1.3)
        T.line([s, b], C.lw * 0.3, shade(col, -0.2))
        T.poly([b, add(b, (-r * 3, 0)), add(b, (-r * 3, r * 4)), add(b, (r * 1.5, r * 4))], col, shade(col, -0.35), C.lw * 0.2)

def draw_front_extras(C, hc, hr, f, roll):
    T = C.tile
    for ex in C.o.get("extras", []):
        k = ex if isinstance(ex, str) else ex.get("type")
        col = (ex.get("color") if isinstance(ex, dict) else None)
        hip, a, n, L, wsh, whp = torso_frame(C)
        if k == "belt":
            T.poly([pos(hip, a, n, L, 0.14, whp * 1.0 + C.lw * 0.5), pos(hip, a, n, L, 0.14, -whp - C.lw * 0.5), pos(hip, a, n, L, 0.04, -whp - C.lw * 0.5), pos(hip, a, n, L, 0.04, whp + C.lw * 0.5)], col or "#4a3020", "#241810", C.lw * 0.15)
            T.circle(pos(hip, a, n, L, 0.09, 0), C.lw * 0.35, "#d4a72c")
        elif k == "sash":
            T.line([pos(hip, a, n, L, 1.0, wsh * 0.8), pos(hip, a, n, L, 0.1, -whp * 0.9)], C.lw * 1.0, col or "#d7263d")
        elif k == "mask":
            from .face import head_xf
            Tt = head_xf(hc, hr, f, roll)
            fx = 0.1 + 0.4 * C.J["_pose"]["turn"]
            T.poly([Tt((fx - 0.5, 0.18)), Tt((fx + 0.55, 0.18)), Tt((fx + 0.4, 0.78)), Tt((fx - 0.4, 0.78))], col or "#e8f1f7", "#9fb4c4", C.lw * 0.2)

def draw_headphones(C, hc, hr, f, roll, col):
    from .face import head_xf
    T = head_xf(hc, hr, f, roll)
    t = C.tile
    pts = [T((math.cos(math.radians(a)) * 1.2, math.sin(math.radians(a)) * 1.2)) for a in range(180, 361, 12)]
    t.line(pts, C.lw * 0.7, col or "#2b2f3a")
    for sx in (-1.18, 0.18):
        t.ellipse(T((sx * 1.0 if sx < 0 else 1.18, -0.0)), hr * 0.22, hr * 0.38, col or "#2b2f3a", 0, shade(col or "#2b2f3a", 0.3), C.lw * 0.2)

def draw_earrings(C, hc, hr, f, roll, col):
    from .face import head_xf
    T = head_xf(hc, hr, f, roll)
    C.tile.circle(T((-0.05, 0.62)), hr * 0.09, col or "#d4a72c")
    C.tile.circle(T((-0.05, 0.78)), hr * 0.06, col or "#d4a72c")

# ------------------------------------------------------------------ held props
def draw_prop(C, kind, hand, fore_dir, col, ang=0.0):
    """kind drawn at `hand`. fore_dir = unit vector of forearm (elbow->wrist)."""
    T = C.tile
    r = C.P.limb
    s = C.P.H
    d = fore_dir
    d = norm((d[0] * math.cos(math.radians(ang * C.f)) - d[1] * math.sin(math.radians(ang * C.f)),
              d[0] * math.sin(math.radians(ang * C.f)) + d[1] * math.cos(math.radians(ang * C.f))))
    nrm = perp(d)
    lw = C.lw
    P = lambda u, v: (hand[0] + d[0] * u * s + nrm[0] * v * s, hand[1] + d[1] * u * s + nrm[1] * v * s)
    col = col or "#8a8d96"
    dk = shade(col, -0.35)
    if kind == "phone":
        T.poly([P(0.0, -0.025), P(0.0, 0.025), P(0.07, 0.025), P(0.07, -0.025)], "#1b1b24", "#6b7280", lw * 0.12)
        T.poly([P(0.01, -0.018), P(0.01, 0.018), P(0.06, 0.018), P(0.06, -0.018)], "#7ad0ff")
    elif kind == "book":
        T.poly([P(-0.02, -0.05), P(-0.02, 0.05), P(0.1, 0.05), P(0.1, -0.05)], col, dk, lw * 0.22)
        T.line([P(-0.02, 0.0), P(0.1, 0.0)], lw * 0.2, dk)
    elif kind == "umbrella":
        T.line([P(-0.12, 0), P(0.28, 0)], lw * 0.25, "#2b2f3a")
        top = P(0.28, 0)
        T.poly([P(0.27, -0.2), P(0.27, 0.2), P(0.1, 0.17), P(0.16, 0.0), P(0.1, -0.17)], col, dk, lw * 0.3)
        T.circle(top, lw * 0.2, dk)
    elif kind == "sword":
        T.line([P(-0.04, 0), P(0.02, 0)], lw * 0.4, "#5a3a1e")
        T.line([P(0.02, -0.04), P(0.02, 0.04)], lw * 0.4, "#d4a72c")
        T.poly([P(0.03, -0.012), P(0.3, -0.006), P(0.33, 0), P(0.3, 0.006), P(0.03, 0.012)], "#dfe5ec", "#7b8794", lw * 0.12)
    elif kind == "cup":
        T.poly([P(-0.02, -0.03), P(0.06, -0.035), P(0.06, 0.035), P(-0.02, 0.03)], col, dk, lw * 0.18)
        T.circle(P(0.03, 0.05), lw * 0.35, (0, 0, 0)) if False else T.line([P(0.02, 0.03), P(0.03, 0.06), P(0.0, 0.065)], lw * 0.18, dk)
    elif kind == "flashlight":
        T.poly([P(-0.03, -0.018), P(0.1, -0.018), P(0.1, 0.018), P(-0.03, 0.018)], "#394150", "#1c212b", lw * 0.15)
        T.poly([P(0.1, -0.03), P(0.14, -0.04), P(0.14, 0.04), P(0.1, 0.03)], "#d9dee6", "#1c212b", lw * 0.12)
        T.poly([P(0.14, -0.04), P(0.55, -0.2), P(0.55, 0.2), P(0.14, 0.04)], (255, 244, 180), None, 0) if False else None
    elif kind == "suitcase":
        T.poly([P(0.15, -0.1), P(0.15, 0.1), P(0.4, 0.1), P(0.4, -0.1)], col or "#7a4b2a", shade(col or "#7a4b2a", -0.4), lw * 0.3)
        T.line([P(0.0, 0.0), P(0.15, 0.0)], lw * 0.3, "#2b2f3a")
    elif kind == "bat":
        T.poly([P(-0.04, -0.012), P(0.0, -0.012), P(0.34, -0.035), P(0.36, 0), P(0.34, 0.035), P(0.0, 0.012), P(-0.04, 0.012)], "#a6764a", "#5a3a1e", lw * 0.15)
    elif kind == "mic":
        T.line([P(-0.02, 0), P(0.08, 0)], lw * 0.3, "#2b2f3a")
        T.circle(P(0.11, 0), s * 0.025, "#9aa0a8", "#2b2f3a", lw * 0.12)
    elif kind == "balloon":
        T.line([P(0, 0), P(0.1, 0.0), P(0.4, 0.0)], lw * 0.07, "#555")
        T.ellipse(P(0.5, 0.0), s * 0.07, s * 0.085, col or "#d7263d", 0, shade(col or "#d7263d", -0.3), lw * 0.12)
    elif kind == "staff":
        T.line([P(-0.22, 0), P(0.38, 0)], lw * 0.35, "#6a4a2a")
        T.circle(P(0.4, 0), s * 0.03, col or "#7b4fd0", dk, lw * 0.12)
    elif kind == "lantern":
        T.line([P(0, 0), P(0.06, 0)], lw * 0.15, "#2b2f3a")
        T.poly([P(0.06, -0.035), P(0.06, 0.035), P(0.13, 0.035), P(0.13, -0.035)], "#ffd45e", "#5a3a1e", lw * 0.2)
    elif kind == "camera":
        T.poly([P(0.0, -0.05), P(0.0, 0.05), P(0.07, 0.05), P(0.07, -0.05)], "#2b2f3a", "#111", lw * 0.12)
        T.circle(P(0.04, 0), s * 0.022, "#8ec5ff", "#111", lw * 0.1)
    elif kind == "flower":
        T.line([P(0, 0), P(0.18, 0)], lw * 0.15, "#2e9e5b")
        for k in range(5):
            ang_ = k * 72
            T.circle(P(0.2 + 0.018 * math.cos(math.radians(ang_)), 0.018 * math.sin(math.radians(ang_))), s * 0.012, col or "#ff7aa8")
        T.circle(P(0.2, 0), s * 0.01, "#f4d35e")
    elif kind == "wand":
        T.line([P(-0.02, 0), P(0.2, 0)], lw * 0.2, "#2b2f3a")
        T.circle(P(0.21, 0), lw * 0.35, "#f4d35e")
    elif kind == "bag":
        T.line([P(0, 0), P(0.1, 0)], lw * 0.15, "#4a3020")
        T.poly([P(0.1, -0.06), P(0.1, 0.06), P(0.24, 0.07), P(0.24, -0.07)], col or "#d7263d", dk, lw * 0.2)
    elif kind == "magnifier":
        T.line([P(-0.02, 0), P(0.1, 0)], lw * 0.3, "#5a3a1e")
        T.circle(P(0.15, 0), s * 0.045, (0, 0, 0) if False else "#d6f0ff", "#5a3a1e", lw * 0.25)
    elif kind == "key":
        T.line([P(-0.01, 0), P(0.08, 0)], lw * 0.18, "#d4a72c")
        T.circle(P(0.09, 0), s * 0.014, "#d4a72c")
