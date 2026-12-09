"""Procedural environments: layered parallax backgrounds, props, time-of-day grading, weather."""
from __future__ import annotations
import math
from PIL import Image, ImageDraw, ImageFilter
from .util import hex_to_rgb, mix, shade, seeded, rgba, clamp, lerp

SW, SH = 1920, 1080           # stage reference size (world units)
GROUND = 0.84                  # default ground line (fraction of stage height)

TIMES = {   # sky top, sky bottom, ambient tint, tint strength, darkness
    "dawn":    ("#5b6fb5", "#f6b48a", "#ffb58a", 0.12, 0.05),
    "morning": ("#6bb6ff", "#dff1ff", "#fff3d6", 0.05, 0.0),
    "day":     ("#4aa3f0", "#cfe9ff", "#ffffff", 0.0, 0.0),
    "noon":    ("#3d97ee", "#c5e4ff", "#ffffff", 0.0, 0.0),
    "sunset":  ("#4b3b8f", "#ff9a5a", "#ff8f5a", 0.16, 0.08),
    "dusk":    ("#2a2f6b", "#c4658a", "#a86cc0", 0.16, 0.18),
    "night":   ("#0b1030", "#2b3a7a", "#5b78d8", 0.14, 0.38),
    "midnight": ("#04061a", "#15204f", "#4864c0", 0.14, 0.5),
    "overcast": ("#8d9aa8", "#c9d1d8", "#b8c4cf", 0.08, 0.1),
    "indoor_day": ("#f3ead8", "#f3ead8", "#fff0cf", 0.04, 0.0),
    "indoor_night": ("#1d1a2b", "#1d1a2b", "#ffb86b", 0.12, 0.3),
    "horror":  ("#07080c", "#1a1d26", "#5a0f18", 0.22, 0.55),
}

ENV_TYPES = ["street", "city", "room", "bedroom", "kitchen", "classroom", "office", "forest", "mountains", "lab", "park", "beach", "desert", "space",
             "rooftop", "school_corridor", "village", "temple", "cave", "stage", "void", "custom"]

def _grad(w, h, top, bot):
    top, bot = hex_to_rgb(top), hex_to_rgb(bot)
    im = Image.new("RGB", (1, h))
    px = im.load()
    for y in range(h):
        k = y / max(1, h - 1)
        px[0, y] = tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3))
    return im.resize((w, h))

class Layer:
    def __init__(self, img, depth):
        self.img, self.depth = img, depth        # depth: 0 = fixed to camera, 1 = moves with the world

class Scene:
    """Result of building an environment: layers + metadata used by renderer & audio."""
    def __init__(self):
        self.layers: list[Layer] = []
        self.ground = GROUND
        self.fg: list[Layer] = []                  # drawn in front of characters
        self.time = "day"
        self.weather = None
        self.indoor = False
        self.surface = "concrete"
        self.ambience = []
        self.props = {}                            # name -> world x for anchor (e.g. chair)
        self.palette = {}
        self.pad = 1.0

def _rgba(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))

def _sky(w, h, tkey, ground_y, stars=True, seed=1):
    top, bot, *_ = TIMES.get(tkey, TIMES["day"])
    im = _grad(w, int(h), top, bot).convert("RGBA")
    d = ImageDraw.Draw(im)
    rng = seeded("sky", seed)
    if tkey in ("night", "midnight", "horror") and stars:
        for _ in range(int(w * h / 9000)):
            x, y = rng.random() * w, rng.random() * h * 0.6
            r = rng.choice([1, 1, 1.5, 2])
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 240, int(120 + rng.random() * 135)))
        mx, my = w * (0.72 if tkey == "night" else 0.3), h * 0.18
        d.ellipse([mx - 70, my - 70, mx + 70, my + 70], fill=(245, 244, 225, 255))
        d.ellipse([mx - 28, my - 38, mx + 10, my - 6], fill=(228, 226, 206, 255))
        d.ellipse([mx + 20, my + 8, mx + 48, my + 34], fill=(228, 226, 206, 255))
    elif tkey in ("sunset", "dusk", "dawn"):
        sx, sy = w * 0.62, h * (0.52 if tkey != "dusk" else 0.6)
        glow = _rgba(w, int(h))
        gd = ImageDraw.Draw(glow)
        for r, a in ((260, 40), (180, 60), (110, 110)):
            gd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 220, 160, a))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
        d.ellipse([sx - 62, sy - 62, sx + 62, sy + 62], fill=(255, 238, 190, 255))
    elif tkey in ("day", "noon", "morning"):
        sx, sy = w * 0.8, h * 0.14
        glow = _rgba(w, int(h))
        gd = ImageDraw.Draw(glow)
        gd.ellipse([sx - 140, sy - 140, sx + 140, sy + 140], fill=(255, 250, 220, 70))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26)))
        d.ellipse([sx - 55, sy - 55, sx + 55, sy + 55], fill=(255, 247, 205, 255))
    return im

def _clouds(im, rng, n, col=(255, 255, 255, 190), y0=0.05, y1=0.35):
    d = ImageDraw.Draw(im)
    w, h = im.size
    for _ in range(n):
        cx, cy = rng.random() * w, h * (y0 + rng.random() * (y1 - y0))
        s = 60 + rng.random() * 90
        for k in range(5):
            ox, oy = (k - 2) * s * 0.55, math.sin(k * 1.7) * s * 0.18
            d.ellipse([cx + ox - s * 0.7, cy + oy - s * 0.4, cx + ox + s * 0.7, cy + oy + s * 0.4], fill=col)

def _ground_fill(d, w, y0, y1, col, edge=None):
    d.rectangle([0, y0, w, y1], fill=rgba(col))
    if edge:
        d.line([0, y0, w, y0], fill=rgba(edge), width=4)

def _window_grid(d, x, y, w, h, rng, on_prob, lit, dark):
    cols, rows = max(1, int(w // 34)), max(1, int(h // 44))
    for cx in range(cols):
        for ry in range(rows):
            wx, wy = x + 10 + cx * (w - 20) / cols, y + 12 + ry * (h - 24) / rows
            on = rng.random() < on_prob
            d.rectangle([wx, wy, wx + (w - 20) / cols - 8, wy + (h - 24) / rows - 12], fill=rgba(lit if on else dark))

def build(kind: str, opts: dict | None = None, W: int = SW, H: int = SH, seed: int = 7) -> Scene:
    """Return a Scene. Layers are RGBA at (W*pad, H) where pad gives room for camera pans."""
    opts = dict(opts or {})
    kind = opts.get("type", kind) or "street"
    tkey = opts.get("time") or ("indoor_day" if kind in ("room", "bedroom", "kitchen", "classroom", "office", "lab", "school_corridor") else "day")
    if kind in ("room", "bedroom", "kitchen", "classroom", "office", "lab", "school_corridor", "temple") and tkey in ("day", "morning", "noon"):
        tkey = "indoor_day"
    if kind in ("room", "bedroom", "kitchen", "classroom", "office", "lab", "school_corridor") and tkey in ("night", "midnight"):
        tkey = "indoor_night"
    pad = float(opts.get("pan_room", 1.6))
    PW = int(W * pad)
    sc = Scene()
    sc.pad, sc.time, sc.weather = pad, tkey, opts.get("weather")
    sc.indoor = kind in ("room", "bedroom", "kitchen", "classroom", "office", "lab", "school_corridor", "cave", "temple", "stage")
    ground = float(opts.get("ground", GROUND))
    sc.ground = ground
    gy = int(H * ground)
    rng = seeded("env", kind, seed, opts.get("seed", 0))
    top, bot, tint, tstr, dark = TIMES.get(tkey, TIMES["day"])
    night = tkey in ("night", "midnight", "horror")
    pal = dict(wall=opts.get("wall", "#d9cdb4"), floor=opts.get("floor", "#8a6a4a"), accent=opts.get("accent", "#c26a4a"))
    sc.palette = pal
    lit = "#ffe08a"
    unlit = mix("#2b3350", "#0f1428", 0.5 if night else 0.0) if night else "#5a6478"

    if kind in ("street", "city", "village", "rooftop"):
        sky = _sky(PW, H, tkey, gy, seed=seed)
        _clouds(sky, rng, 5 if not night else 2, (255, 255, 255, 170 if not night else 40))
        sc.layers.append(Layer(sky, 0.05))
        far = _rgba(PW, H)
        d = ImageDraw.Draw(far)
        x = 0
        while x < PW:
            bw, bh = rng.randint(90, 170), rng.randint(220, 520) if kind != "village" else rng.randint(90, 180)
            col = mix(unlit if night else "#8fa3bd", bot, 0.25)
            d.rectangle([x, gy - bh, x + bw, gy], fill=rgba(mix(col, top, 0.35)))
            if kind != "village":
                _window_grid(d, x, gy - bh, bw, bh, rng, 0.45 if night else 0.08, lit, mix(col, "#000000", 0.2))
            x += bw + rng.randint(0, 20)
        sc.layers.append(Layer(far, 0.25))
        mid = _rgba(PW, H)
        d = ImageDraw.Draw(mid)
        x = -50
        while x < PW:
            bw, bh = rng.randint(170, 300), rng.randint(300, 560) if kind != "village" else rng.randint(150, 260)
            base = rng.choice(["#b56d58", "#7d8fa8", "#c8b08a", "#8a7aa8", "#6f9a8a"]) if not night else rng.choice(["#2a2f4a", "#33284a", "#243448"])
            if kind == "village":
                base = rng.choice(["#e8d5a8", "#c9a27a", "#d9876a", "#9cc2a8"]) if not night else rng.choice(["#3a3550", "#2f3a4a"])
                d.polygon([(x - 10, gy - bh), (x + bw / 2, gy - bh - 80), (x + bw + 10, gy - bh)], fill=rgba(shade(base, -0.35)))
            d.rectangle([x, gy - bh, x + bw, gy], fill=rgba(base), outline=rgba(shade(base, -0.35)), width=3)
            _window_grid(d, x, gy - bh, bw, bh - 90, rng, 0.55 if night else 0.18, lit, mix(base, "#9bc7e8" if not night else "#0f1428", 0.5))
            d.rectangle([x + bw / 2 - 22, gy - 76, x + bw / 2 + 22, gy], fill=rgba(shade(base, -0.4)))
            x += bw + rng.randint(30, 120)
        sc.layers.append(Layer(mid, 0.6))
        near = _rgba(PW, H)
        d = ImageDraw.Draw(near)
        road = "#3a3d46" if kind != "village" else "#b89b72"
        _ground_fill(d, PW, gy, H, "#8f9099" if kind != "village" else "#a98a5a")
        d.rectangle([0, gy + 70, PW, H], fill=rgba(road))
        for lx in range(0, PW, 260):
            d.rectangle([lx, gy + 70 + (H - gy - 70) // 2 - 6, lx + 120, gy + 70 + (H - gy - 70) // 2 + 6], fill=rgba("#e8e4d0"))
        d.line([0, gy + 70, PW, gy + 70], fill=rgba("#6b6f78"), width=6)
        for px in range(180, PW, 640):
            d.line([px, gy, px, gy - 330], fill=rgba("#2b2f3a"), width=10)
            d.line([px, gy - 330, px + 60, gy - 330], fill=rgba("#2b2f3a"), width=8)
            if night or tkey in ("dusk", "sunset"):
                glow = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
                ImageDraw.Draw(glow).ellipse([30, 30, 230, 230], fill=(255, 224, 140, 70))
                near.alpha_composite(glow.filter(ImageFilter.GaussianBlur(24)), (px + 20 - 130, gy - 330 - 130))
            d.ellipse([px + 46, gy - 342, px + 74, gy - 322], fill=rgba(lit if night else "#d8d4c0"))
        if kind == "rooftop":
            d.rectangle([0, gy - 6, PW, H], fill=rgba("#4a4f5a"))
            d.rectangle([0, gy - 60, PW, gy - 6], fill=rgba("#2b2f3a"))
        sc.layers.append(Layer(near, 1.0))
        sc.surface = "concrete" if kind != "village" else "gravel"
        sc.ambience = ["city"] if kind in ("street", "city") else ["village"]
    elif kind in ("forest", "park", "mountains", "beach", "desert", "cave"):
        sky = _sky(PW, H, tkey, gy, seed=seed)
        _clouds(sky, rng, 6 if not night else 1, (255, 255, 255, 170 if not night else 30))
        if kind == "cave":
            sky = _grad(PW, H, "#0a0a12", "#1c1a26").convert("RGBA")
        sc.layers.append(Layer(sky, 0.05))
        def ridge(col, base, amp, depth, snow=False, step=60):
            im = _rgba(PW, H)
            d = ImageDraw.Draw(im)
            pts = [(0, H)]
            x, ph = 0, rng.random() * 9
            while x <= PW + step:
                y = base - amp * (0.5 + 0.5 * math.sin(x / 210.0 + ph) * math.sin(x / 530.0 + ph * 0.7)) - rng.random() * amp * 0.25
                pts.append((x, y))
                x += step
            pts.append((PW, H))
            d.polygon(pts, fill=rgba(col))
            if snow:
                for (x, y), (x2, y2) in zip(pts[1:-1], pts[2:-1]):
                    if y < base - amp * 0.62:
                        d.polygon([(x, y), (x2, y2), ((x + x2) / 2, y + 40)], fill=(244, 248, 252, 255))
            sc.layers.append(Layer(im, depth))
        mcol = lambda c, k: mix(c, bot, k)
        if kind == "mountains":
            ridge(mcol("#7f93b8" if not night else "#1c2448", 0.3), gy - 120, 520, 0.12, snow=True)
            ridge(mcol("#5f7a9a" if not night else "#161d3a", 0.2), gy - 40, 380, 0.3, snow=True)
            ridge(mcol("#3f6a5a" if not night else "#10223a", 0.1), gy + 10, 240, 0.5)
        elif kind == "desert":
            ridge(mcol("#e3b97a", 0.2), gy - 60, 260, 0.2, step=90)
            ridge(mcol("#d4a35e", 0.1), gy, 170, 0.5, step=90)
        elif kind == "beach":
            sea = _rgba(PW, H)
            d = ImageDraw.Draw(sea)
            d.rectangle([0, gy - 190, PW, gy + 10], fill=rgba(mix("#2f8fd8", bot, 0.25 if not night else 0.0) if not night else "#10285a"))
            for yy in range(gy - 180, gy, 28):
                for xx in range(int(rng.random() * 80), PW, 140):
                    d.line([xx, yy, xx + 50, yy], fill=(255, 255, 255, 120), width=3)
            sc.layers.append(Layer(sea, 0.2))
        else:
            ridge(mcol("#6a8a6a" if not night else "#16283a", 0.3), gy - 90, 260, 0.15)
        if kind in ("forest", "park"):
            for depth, col, n, sz in ((0.35, "#2f6b4a", 16, 0.9), (0.7, "#1f5a3a", 12, 1.15)):
                im = _rgba(PW, H)
                d = ImageDraw.Draw(im)
                c0 = mix(col, bot, 0.25) if not night else mix(col, "#05080f", 0.6)
                for i in range(n * 2):
                    x = (i + rng.random() * 0.8) * PW / (n * 2)
                    th = rng.randint(300, 540) * sz
                    tw = 26 * sz
                    d.rectangle([x - tw / 2, gy - th * 0.5, x + tw / 2, gy], fill=rgba(mix("#5a3a22", "#000000", 0.4 if night else 0.0)))
                    if rng.random() < 0.5 or kind == "forest":
                        for k in range(4):
                            yy = gy - th * 0.35 - k * th * 0.18
                            ww = (4 - k) * 55 * sz
                            d.polygon([(x - ww, yy), (x + ww, yy), (x, yy - th * 0.32)], fill=rgba(c0))
                    else:
                        d.ellipse([x - 130 * sz, gy - th * 0.9, x + 130 * sz, gy - th * 0.3], fill=rgba(c0))
                sc.layers.append(Layer(im, depth))
            if sc.weather is None and not night and kind == "forest":
                pass
        near = _rgba(PW, H)
        d = ImageDraw.Draw(near)
        gcol = {"forest": "#3b7a4a", "park": "#5fae5a", "mountains": "#4e7a58", "beach": "#e6d3a0", "desert": "#d9ad68", "cave": "#2a2733"}[kind]
        gcol = mix(gcol, "#050810", 0.55) if night else gcol
        d.rectangle([0, gy, PW, H], fill=rgba(gcol))
        for _ in range(int(PW / 22)):
            x, y = rng.random() * PW, gy + rng.random() * (H - gy)
            d.line([x, y, x + rng.randint(-5, 5), y - rng.randint(8, 22)], fill=rgba(shade(gcol, -0.16)), width=3)
        if kind == "park":
            d.rectangle([0, gy + 40, PW, gy + 90], fill=rgba("#cdbf9a"))
        sc.layers.append(Layer(near, 1.0))
        sc.surface = {"forest": "grass", "park": "grass", "mountains": "gravel", "beach": "sand", "desert": "sand", "cave": "stone"}[kind]
        sc.ambience = {"forest": ["forest"], "park": ["forest"], "mountains": ["wind"], "beach": ["ocean"], "desert": ["wind"], "cave": ["cave"]}[kind]
    elif kind == "space":
        bg = _grad(PW, H, "#02030a", "#0b0f2a").convert("RGBA")
        d = ImageDraw.Draw(bg)
        for _ in range(900):
            x, y, r = rng.random() * PW, rng.random() * H, rng.choice([1, 1, 1, 2, 2, 3])
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(90 + rng.random() * 165)))
        d.ellipse([PW * 0.7 - 160, H * 0.25 - 160, PW * 0.7 + 160, H * 0.25 + 160], fill=(70, 110, 190, 255))
        sc.layers.append(Layer(bg, 0.05))
        near = _rgba(PW, H)
        d = ImageDraw.Draw(near)
        d.rectangle([0, gy, PW, H], fill=rgba("#6d6b73"))
        for _ in range(60):
            x, y = rng.random() * PW, gy + rng.random() * (H - gy)
            r = rng.randint(10, 40)
            d.ellipse([x - r, y - r * 0.4, x + r, y + r * 0.4], outline=rgba("#4e4c55"), width=3)
        sc.layers.append(Layer(near, 1.0))
        sc.surface = "stone"
        sc.ambience = ["space"]
    elif kind in ("void", "stage", "custom"):
        c1 = opts.get("top", "#f1ead9") if kind != "stage" else "#14101f"
        c2 = opts.get("bottom", "#d9cfb8") if kind != "stage" else "#2b2140"
        bg = _grad(PW, H, c1, c2).convert("RGBA")
        sc.layers.append(Layer(bg, 0.0))
        near = _rgba(PW, H)
        d = ImageDraw.Draw(near)
        gcol = opts.get("floor", "#cabda0" if kind != "stage" else "#3a2a55")
        d.rectangle([0, gy, PW, H], fill=rgba(gcol))
        d.line([0, gy, PW, gy], fill=rgba(shade(gcol, -0.2)), width=4)
        if kind == "stage":
            for k in range(7):
                x = PW * (k + 0.5) / 7
                beam = _rgba(PW, H)
                ImageDraw.Draw(beam).polygon([(x, 0), (x - 160, gy), (x + 160, gy)], fill=(255, 240, 200, 36))
                near.alpha_composite(beam)
        sc.layers.append(Layer(near, 1.0))
        sc.surface = "wood"
        sc.ambience = ["room"]
    else:   # indoor rooms
        wall = _rgba(PW, H)
        d = ImageDraw.Draw(wall)
        wcol = {"bedroom": "#c9b8d9", "kitchen": "#e9e1c4", "classroom": "#dfe6d0", "office": "#d6dde6", "lab": "#e4ebef", "school_corridor": "#d8d2c0", "temple": "#c8a878", "room": pal["wall"]}.get(kind, pal["wall"])
        wcol = opts.get("wall", wcol)
        if tkey == "indoor_night":
            wcol = mix(wcol, "#10121e", 0.55)
        if tkey == "horror":
            wcol = mix(wcol, "#05060a", 0.8)
        d.rectangle([0, 0, PW, H], fill=rgba(wcol))
        for x in range(0, PW, 120):
            d.line([x, 0, x, gy], fill=rgba(shade(wcol, -0.05)), width=2)
        d.rectangle([0, gy - 36, PW, gy], fill=rgba(shade(wcol, -0.18)))
        sc.layers.append(Layer(wall, 0.0))
        mid = _rgba(PW, H)
        d = ImageDraw.Draw(mid)
        # window + moon/sun light
        for wx in (PW * 0.28, PW * 0.74):
            ww, wh = 300, 330
            skyc = ("#1a2650", "#2d3f7a") if "night" in tkey else ("#8fd0ff", "#dff3ff")
            d.rectangle([wx - ww / 2 - 14, 180 - 14, wx + ww / 2 + 14, 180 + wh + 14], fill=rgba(shade(wcol, -0.4)))
            d.rectangle([wx - ww / 2, 180, wx + ww / 2, 180 + wh], fill=rgba(skyc[1]))
            d.rectangle([wx - ww / 2, 180, wx + ww / 2, 180 + wh * 0.5], fill=rgba(skyc[0]))
            d.line([wx, 180, wx, 180 + wh], fill=rgba(shade(wcol, -0.4)), width=8)
            d.line([wx - ww / 2, 180 + wh / 2, wx + ww / 2, 180 + wh / 2], fill=rgba(shade(wcol, -0.4)), width=8)
        # floor
        fcol = {"lab": "#c9d3da", "classroom": "#9b8566", "kitchen": "#b8a98a", "office": "#7d8794", "school_corridor": "#b8ad92", "temple": "#7a5a3a"}.get(kind, pal["floor"])
        fcol = opts.get("floor", fcol)
        if tkey in ("indoor_night", "horror"):
            fcol = mix(fcol, "#05060a", 0.5)
        d.rectangle([0, gy, PW, H], fill=rgba(fcol))
        for x in range(0, PW, 150):
            d.line([x, gy, x - 90 + int((x - PW / 2) * 0.15), H], fill=rgba(shade(fcol, -0.12)), width=3)
        d.line([0, gy, PW, gy], fill=rgba(shade(fcol, -0.3)), width=5)
        if kind == "lab":
            for bx in (PW * 0.15, PW * 0.5, PW * 0.85):
                d.rectangle([bx - 170, gy - 150, bx + 170, gy - 18], fill=rgba("#a7b4bf"), outline=rgba("#6b7782"), width=4)
                d.rectangle([bx - 190, gy - 168, bx + 190, gy - 148], fill=rgba("#2b3a4a"))
                for i, c in enumerate(("#d7263d", "#2e9e5b", "#3ec6e0", "#f4d35e")):
                    fx = bx - 120 + i * 80
                    d.polygon([(fx - 8, gy - 172), (fx + 8, gy - 172), (fx + 8, gy - 200), (fx + 26, gy - 232), (fx - 26, gy - 232), (fx - 8, gy - 200)], fill=rgba(mix("#dfe9ef", c, 0.5)), outline=rgba("#6b7782"), width=3)
                    d.rectangle([fx - 20, gy - 190, fx + 20, gy - 172], fill=rgba(c))
            d.rectangle([PW * 0.62, 150, PW * 0.62 + 280, 340], fill=rgba("#0f1a24"), outline=rgba("#6b7782"), width=6)
            for i in range(6):
                d.line([PW * 0.62 + 20 + i * 40, 320 - rng.randint(20, 120), PW * 0.62 + 20 + i * 40 + 30, 320 - rng.randint(20, 150)], fill=rgba("#44e0a0"), width=5)
            sc.ambience = ["lab"]
        elif kind == "bedroom":
            d.rectangle([PW * 0.55, gy - 130, PW * 0.55 + 520, gy - 20], fill=rgba("#6a5aa0"), outline=rgba("#3a2f66"), width=5)
            d.rectangle([PW * 0.55, gy - 190, PW * 0.55 + 90, gy - 20], fill=rgba("#8d7cc0"), outline=rgba("#3a2f66"), width=5)
            d.rectangle([PW * 0.55 + 90, gy - 130, PW * 0.55 + 300, gy - 100], fill=rgba("#f0ebe0"))
            sc.props["bed"] = PW * 0.55 + 280
            sc.ambience = ["room"]
        elif kind == "kitchen":
            d.rectangle([PW * 0.1, gy - 170, PW * 0.1 + 620, gy - 18], fill=rgba("#a99577"), outline=rgba("#5a4a33"), width=5)
            d.rectangle([PW * 0.1, gy - 190, PW * 0.1 + 620, gy - 166], fill=rgba("#2b2f3a"))
            d.rectangle([PW * 0.1 + 40, 280, PW * 0.1 + 580, 460], fill=rgba("#b8a98a"), outline=rgba("#5a4a33"), width=5)
            sc.ambience = ["room"]
        elif kind == "classroom":
            d.rectangle([PW * 0.3, 160, PW * 0.3 + 620, 440], fill=rgba("#1f3a2f"), outline=rgba("#7a5a3a"), width=10)
            for i in range(3):
                x = PW * 0.12 + i * 430
                d.rectangle([x, gy - 90, x + 200, gy - 70], fill=rgba("#a6784a"), outline=rgba("#5a3a22"), width=4)
                d.line([x + 20, gy - 70, x + 20, gy + 40], fill=rgba("#5a3a22"), width=8)
                d.line([x + 180, gy - 70, x + 180, gy + 40], fill=rgba("#5a3a22"), width=8)
            sc.ambience = ["room"]
        elif kind == "office":
            d.rectangle([PW * 0.55, gy - 170, PW * 0.55 + 440, gy - 140], fill=rgba("#6b5a45"), outline=rgba("#3a2f22"), width=4)
            d.rectangle([PW * 0.55 + 20, gy - 140, PW * 0.55 + 50, gy], fill=rgba("#3a2f22"))
            d.rectangle([PW * 0.55 + 390, gy - 140, PW * 0.55 + 420, gy], fill=rgba("#3a2f22"))
            d.rectangle([PW * 0.55 + 130, gy - 320, PW * 0.55 + 300, gy - 172], fill=rgba("#15202c"), outline=rgba("#6b7782"), width=6)
            sc.ambience = ["office"]
        elif kind == "temple":
            for px in range(200, PW, 520):
                d.rectangle([px, 120, px + 70, gy], fill=rgba("#a67c4a"), outline=rgba("#5a3a22"), width=4)
                d.polygon([(px - 20, 120), (px + 90, 120), (px + 35, 70)], fill=rgba("#7a5a3a"))
            for px in range(330, PW, 520):
                d.line([px, 160, px, 230], fill=rgba("#5a3a22"), width=4)
                d.ellipse([px - 16, 230, px + 16, 262], fill=rgba("#ffd45e"))
            sc.ambience = ["room"]
        elif kind == "school_corridor":
            for px in range(100, PW, 300):
                d.rectangle([px, gy - 330, px + 110, gy], fill=rgba("#8a7a5a"), outline=rgba("#4a3f2a"), width=4)
                d.rectangle([px + 70, gy - 170, px + 82, gy - 150], fill=rgba("#d4a72c"))
            sc.ambience = ["room"]
        else:
            d.rectangle([PW * 0.08, 360, PW * 0.08 + 190, 560], fill=rgba("#7a5a3a"), outline=rgba("#4a3320"), width=5)
            d.rectangle([PW * 0.08 + 14, 374, PW * 0.08 + 176, 546], fill=rgba("#7bb2d9"))
            d.rectangle([PW * 0.45, gy - 150, PW * 0.45 + 120, gy - 20], fill=rgba("#a6784a"), outline=rgba("#5a3a22"), width=4)
            d.rectangle([PW * 0.45 + 10, gy - 300, PW * 0.45 + 110, gy - 150], fill=rgba("#e9e1c4"), outline=rgba("#5a3a22"), width=4)
            sc.ambience = ["room"]
        sc.layers.append(Layer(mid, 1.0))
        sc.surface = {"classroom": "wood", "temple": "stone", "lab": "tile", "kitchen": "tile", "school_corridor": "tile"}.get(kind, "wood")
    sc.meta = dict(kind=kind, tint=tint, tstr=tstr, dark=dark, tkey=tkey)
    return sc

def compose_bg(sc: Scene, cam_x: float, cam_y: float, zoom: float, out_w: int, out_h: int) -> Image.Image:
    """Compose parallax layers for a camera (center in world units, zoom>=1) into an out_w x out_h image."""
    PW = sc.layers[0].img.width
    scale_x = PW / (SW * sc.pad)
    out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 255))
    vw, vh = SW / zoom, SH / zoom
    for L in sc.layers:
        im = L.img
        w_, h_ = im.size
        # horizontal offset so depth=1 tracks world exactly (world x is centred in the padded layer)
        shift = (w_ - SW) / 2.0
        ccx = (cam_x - SW / 2.0) * L.depth + SW / 2.0 + shift
        x0 = ccx - vw / 2.0
        y0 = cam_y - vh / 2.0
        x0 = max(0.0, min(w_ - vw, x0))
        y0 = max(0.0, min(h_ - vh, y0))
        crop = im.crop((int(x0), int(y0), int(x0 + vw) + 1, int(y0 + vh) + 1))
        crop = crop.resize((out_w, out_h), Image.BILINEAR)
        out.alpha_composite(crop)
    return out

def world_to_layer_x(sc: Scene, wx: float) -> float:
    return wx
