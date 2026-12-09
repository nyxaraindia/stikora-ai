"""Frame renderer: camera, background, actors, weather, FX, grading, captions."""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .util import seeded, clamp, lerp, smooth, hex_to_rgb, rgba
from .draw import Tile
from . import environments as E
from .environments import SW, SH
from .fonts import get_font, wrap

QUALITY = {
    "draft":    dict(width=640,  height=360,  fps=12, ss=1.0),
    "lite":     dict(width=854,  height=480,  fps=15, ss=1.5),
    "standard": dict(width=1280, height=720,  fps=24, ss=2.0),
    "high":     dict(width=1920, height=1080, fps=24, ss=2.0),
    "ultra":    dict(width=1920, height=1080, fps=30, ss=3.0),
}
BASE_H = 400.0     # standing height (world px) of a scale=1.0 character

class Post:
    """Pre-computed grading buffers for a given output size."""
    def __init__(self, w, h, style, seed=1):
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        self.vig = (1.0 - 0.34 * np.clip(d - 0.55, 0, 1) ** 1.6)[..., None].astype(np.float32)
        rng = np.random.default_rng(seed)
        self.grain = [(rng.standard_normal((h, w, 1)) * (3.2 if style != "ink" else 6.0)).astype(np.float32) for _ in range(6)]
        if style in ("clean",):
            self.vig = np.ones_like(self.vig)

def _tint_arr(c):
    return np.array(hex_to_rgb(c), dtype=np.float32)

class FrameRenderer:
    def __init__(self, shot, scene, tracks, camera, cfg, post, subs=None, fx=None, title=None, drawing_chars=None):
        self.shot, self.scene, self.tracks, self.camera = shot, scene, tracks, camera
        self.cfg, self.post = cfg, post
        self.W, self.Hh, self.ss = cfg["width"], cfg["height"], cfg["ss"]
        self.subs = subs or []
        self.fx = fx or []
        self.title = title
        self.chars = drawing_chars
        self.style = cfg.get("style", "cinema")
        self.dur = shot["duration"]
        self.rng = seeded("weather", shot["id"])
        self.weather = scene.weather
        n = int(260 * (self.W * self.Hh) / (1280 * 720))
        self.drops = [(self.rng.random(), self.rng.random(), 0.7 + self.rng.random() * 0.6) for _ in range(n)]
        self.flashes = []
        if self.weather == "storm":
            t = 1.0 + self.rng.random() * 2
            while t < self.dur + 3:
                self.flashes.append(t)
                t += 3.5 + self.rng.random() * 5
        for f in self.shot.get("flashes", []):
            self.flashes.append(float(f))

    # ------------------------------------------------------------ actors
    def _draw_actor(self, img, tr, t, cam):
        cx, cy, z = cam
        k = z * self.W / SW
        st = tr.state(t)
        H = st["H"]
        ax, ay = st["x"], st["y"]
        ox, oy = ax - 1.25 * H, ay - 1.85 * H
        w, h = 2.5 * H, 2.05 * H
        x0, y0 = cx - SW / z / 2, cy - SH / z / 2
        px, py = (ox - x0) * k, (oy - y0) * k
        if px > self.W or py > self.Hh or px + w * k < 0 or py + h * k < 0:
            return st
        tile = Tile(ox, oy, w, h, k * self.ss)
        ch = tr.ch
        ch.draw(tile, (ax, ay), st["f"], st["pose"], st["emo"], H, t=t, vel=st["vel"])
        small = tile.img
        if self.ss != 1.0:
            small = small.resize((max(1, int(round(small.width / self.ss))), max(1, int(round(small.height / self.ss)))), Image.BOX)
        img.alpha_composite(small, (int(round(px)), int(round(py))), ) if px >= 0 and py >= 0 else self._paste_neg(img, small, int(round(px)), int(round(py)))
        return st

    @staticmethod
    def _paste_neg(img, small, px, py):
        sx, sy = max(0, -px), max(0, -py)
        if sx >= small.width or sy >= small.height:
            return
        crop = small.crop((sx, sy, small.width, small.height))
        img.alpha_composite(crop, (max(0, px), max(0, py)))

    # ------------------------------------------------------------ overlays
    def _weather(self, img, t):
        if not self.weather:
            return
        W, H = img.size
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        wt = self.weather
        s = H / 720.0
        if wt in ("rain", "storm"):
            for (a, b, v) in self.drops:
                x = (a * W + t * 120 * s * v) % W
                y = (b * H + t * 1500 * s * v) % H
                L = 26 * s * v
                d.line([x, y, x - L * 0.18, y - L], fill=(205, 220, 245, int(90 + 70 * v)), width=max(1, int(1.6 * s)))
            if wt == "storm":
                ov2 = Image.new("RGBA", (W, H), (10, 16, 36, 60))
                ov.alpha_composite(ov2)
        elif wt == "snow":
            for (a, b, v) in self.drops[: int(len(self.drops) * 0.7)]:
                x = (a * W + math.sin(t * 0.9 * v + a * 20) * 28 * s) % W
                y = (b * H + t * 90 * s * v) % H
                r = (1.6 + 2.4 * v) * s
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 215))
        elif wt in ("fog", "mist"):
            gy = int(H * self.scene.ground)
            for i in range(0, 10):
                yy = gy - 40 * s * (5 - i)
                d.rectangle([0, yy, W, yy + 40 * s], fill=(225, 232, 240, 22))
        elif wt in ("dust", "embers", "fireflies"):
            col = {"dust": (240, 230, 200, 130), "embers": (255, 150, 60, 200), "fireflies": (230, 255, 120, 210)}[wt]
            for (a, b, v) in self.drops[:60]:
                x = (a * W + math.sin(t * 0.6 * v + a * 30) * 40 * s) % W
                y = (b * H - t * 30 * s * v * (2 if wt == "embers" else 0.4)) % H
                r = (1.4 + 2.2 * v) * s * (1.5 if wt == "fireflies" else 1)
                pulse = 0.6 + 0.4 * math.sin(t * 3 + a * 50) if wt == "fireflies" else 1
                d.ellipse([x - r, y - r, x + r, y + r], fill=(col[0], col[1], col[2], int(col[3] * pulse)))
        img.alpha_composite(ov)
        for ft in self.flashes:
            if 0 <= t - ft < 0.28:
                a = int(200 * (1 - (t - ft) / 0.28) ** 2)
                img.alpha_composite(Image.new("RGBA", (W, H), (235, 240, 255, a)))

    def _fx(self, img, t, cam, states):
        if not self.fx:
            return
        W, H = img.size
        cx, cy, z = cam
        k = z * W / SW
        x0, y0 = cx - SW / z / 2, cy - SH / z / 2
        d = ImageDraw.Draw(img, "RGBA")
        S = H / 720.0
        for fx in self.fx:
            a = float(fx.get("at", 0))
            du = float(fx.get("dur", 0.9))
            if not (a <= t <= a + du):
                continue
            u = (t - a) / du
            typ = fx.get("type")
            tgt = states.get(fx.get("target"))
            if tgt:
                hx, hy = (tgt["x"] - x0) * k, (tgt["y"] - tgt["H"] * 1.12 - y0) * k
            else:
                hx, hy = float(fx.get("x", 0.5)) * W, float(fx.get("y", 0.4)) * H
            if typ == "flash":
                d.rectangle([0, 0, W, H], fill=(255, 255, 255, int(230 * (1 - u) ** 2)))
            elif typ == "speed_lines":
                rng = seeded("sl", fx.get("at", 0))
                for _ in range(26):
                    y = rng.random() * H
                    x = rng.random() * W
                    L = (0.2 + rng.random() * 0.4) * W
                    d.line([x, y, x - L, y], fill=(255, 255, 255, 110), width=max(1, int(2 * S)))
            elif typ == "impact":
                r = (0.6 + 0.6 * smooth(min(1, u * 3))) * 110 * S
                pts = []
                for i in range(20):
                    rr = r if i % 2 == 0 else r * 0.55
                    ang = math.pi * 2 * i / 20 + 0.1
                    pts.append((hx + rr * math.cos(ang), hy + rr * math.sin(ang)))
                d.polygon(pts, fill=(255, 220, 60, 235), outline=(30, 20, 20, 255))
                d.line(pts + [pts[0]], fill=(30, 20, 20, 255), width=max(2, int(4 * S)))
                f = get_font(34 * S)
                d.text((hx, hy), fx.get("text", "POW"), font=f, fill=(210, 30, 50, 255), anchor="mm", stroke_width=max(1, int(3 * S)), stroke_fill=(30, 20, 20, 255))
            elif typ in ("exclaim", "question"):
                f = get_font(80 * S)
                bob = math.sin(u * 10) * 6 * S
                d.text((hx, hy - 20 * S + bob), "!" if typ == "exclaim" else "?", font=f, fill=(215, 38, 61, 255) if typ == "exclaim" else (60, 110, 220, 255),
                       anchor="mm", stroke_width=max(2, int(4 * S)), stroke_fill=(255, 255, 255, 255))
            elif typ == "hearts":
                for i in range(5):
                    p = (u + i * 0.2) % 1.0
                    xx = hx + math.sin(p * 6 + i) * 40 * S
                    yy = hy - p * 120 * S
                    f = get_font(30 * S)
                    d.text((xx, yy), "\u2665", font=f, fill=(235, 70, 110, int(255 * (1 - p))), anchor="mm")
            elif typ == "sparkle":
                for i in range(6):
                    ang = i * 1.05
                    xx, yy = hx + math.cos(ang) * 70 * S, hy + math.sin(ang) * 55 * S
                    s_ = (6 + 8 * abs(math.sin(u * 9 + i))) * S
                    d.polygon([(xx, yy - s_), (xx + s_ * 0.25, yy - s_ * 0.25), (xx + s_, yy), (xx + s_ * 0.25, yy + s_ * 0.25), (xx, yy + s_), (xx - s_ * 0.25, yy + s_ * 0.25), (xx - s_, yy), (xx - s_ * 0.25, yy - s_ * 0.25)], fill=(255, 246, 170, 240))
            elif typ == "zzz":
                for i in range(3):
                    p = (u + i * 0.3) % 1.0
                    f = get_font((22 + i * 10) * S)
                    d.text((hx + 30 * S + i * 26 * S, hy - p * 90 * S), "Z", font=f, fill=(90, 120, 200, int(255 * (1 - p))), anchor="mm")
            elif typ == "text":
                f = get_font(float(fx.get("size", 46)) * S)
                d.text((hx, hy), fx.get("text", ""), font=f, fill=hex_to_rgb(fx.get("color", "#ffffff")) + (int(255 * min(1, 4 * (1 - u))),), anchor="mm", stroke_width=max(2, int(3 * S)), stroke_fill=(20, 20, 30, 255))

    def _title(self, img, t):
        tt = self.title
        if not tt:
            return
        W, H = img.size
        a = float(tt.get("at", 0.2))
        du = float(tt.get("dur", self.dur - 0.4))
        if not (a <= t <= a + du):
            return
        k = min(1, (t - a) / 0.5, (a + du - t) / 0.5)
        k = smooth(max(0.0, k))
        if tt.get("dim", True):
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(110 * k))))
        d = ImageDraw.Draw(img, "RGBA")
        S = H / 720.0
        f = get_font(float(tt.get("size", 78)) * S)
        yoff = (1 - k) * 18 * S
        col = hex_to_rgb(tt.get("color", "#ffffff"))
        d.text((W / 2, H * (0.45 if tt.get("sub") else 0.5) + yoff), tt.get("text", ""), font=f, fill=col + (int(255 * k),), anchor="mm", stroke_width=max(2, int(4 * S)), stroke_fill=(10, 10, 20, int(255 * k)))
        if tt.get("sub"):
            f2 = get_font(float(tt.get("sub_size", 34)) * S)
            d.text((W / 2, H * 0.58 + yoff), tt["sub"], font=f2, fill=(235, 235, 240, int(230 * k)), anchor="mm", stroke_width=max(1, int(2 * S)), stroke_fill=(10, 10, 20, int(230 * k)))

    def _subs(self, img, t):
        if self.cfg.get("subtitles", True) is False:
            return
        W, H = img.size
        for (t0, t1, text, who) in self.subs:
            if t0 <= t <= t1:
                d = ImageDraw.Draw(img, "RGBA")
                S = H / 720.0
                f = get_font(26 * S)
                lines = wrap(d, text, f, W * 0.78)
                lh = 34 * S
                total = lh * len(lines)
                y = H * (0.88 if not self.cfg.get("letterbox") else 0.84) - total / 2
                bw = max(d.textlength(l, font=f) for l in lines) + 36 * S
                d.rounded_rectangle([W / 2 - bw / 2, y - 10 * S, W / 2 + bw / 2, y + total + 6 * S], radius=12 * S, fill=(8, 8, 14, 150))
                for i, l in enumerate(lines):
                    d.text((W / 2, y + lh * i + lh / 2), l, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=max(1, int(1.5 * S)), stroke_fill=(0, 0, 0, 255))
                break

    # ------------------------------------------------------------ post
    def _grade(self, img, t):
        arr = np.asarray(img.convert("RGB"), dtype=np.float32)
        meta = self.scene.meta
        tint = _tint_arr(meta["tint"])
        ts, dark = meta["tstr"], meta["dark"]
        st = self.style
        if st == "ink":
            g = arr.mean(axis=2, keepdims=True)
            arr = arr * 0.18 + g * 0.82
            arr = 255 - (255 - arr) * 0.78
            arr = arr * np.array([1.0, 0.975, 0.92], dtype=np.float32)
        else:
            if ts:
                arr = arr * (1 - ts) + tint * ts
            if dark:
                arr = arr * (1 - dark * 0.8) * np.array([0.92, 0.96, 1.08], dtype=np.float32) ** (dark * 2)
            if st == "neon":
                arr = arr * 0.55
                bright = np.clip(arr - 120, 0, 255)
                big = Image.fromarray(bright.astype(np.uint8)).resize((self.W // 4, self.Hh // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((self.W, self.Hh), Image.BILINEAR)
                arr = arr + np.asarray(big, dtype=np.float32) * 1.6
            if st == "cinema":
                arr = (arr - 128) * 1.06 + 128
        arr = arr * self.post.vig
        arr = arr + self.post.grain[int(t * self.cfg["fps"]) % len(self.post.grain)]
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        if self.cfg.get("letterbox"):
            d = ImageDraw.Draw(out)
            bar = int(self.Hh * 0.115)
            d.rectangle([0, 0, self.W, bar], fill=(0, 0, 0))
            d.rectangle([0, self.Hh - bar, self.W, self.Hh], fill=(0, 0, 0))
        return out

    def _fade(self, out, t):
        sh = self.shot
        ti, to = float(sh.get("fade_in", 0.0)), float(sh.get("fade_out", 0.0))
        a = 1.0
        if ti > 0 and t < ti:
            a = min(a, t / ti)
        if to > 0 and t > self.dur - to:
            a = min(a, (self.dur - t) / to)
        if a >= 0.999:
            return out
        col = (255, 255, 255) if sh.get("fade_color") == "white" else (0, 0, 0)
        return Image.blend(Image.new("RGB", out.size, col), out, max(0.0, a))

    # ------------------------------------------------------------ frame
    def frame(self, t: float) -> Image.Image:
        cam = self.camera.at(t)
        cx, cy, z = cam
        bg = E.compose_bg(self.scene, cx, cy, z, self.W, self.Hh)
        order = sorted(self.tracks.values(), key=lambda tr: tr.gy)
        states = {}
        for tr in order:
            states[tr.cid] = self._draw_actor(bg, tr, t, cam)
        for L in self.scene.fg:
            pass
        self._weather(bg, t)
        self._fx(bg, t, cam, states)
        self._title(bg, t)
        out = self._grade(bg, t)
        o2 = out.convert("RGBA")
        self._subs(o2, t)
        out = o2.convert("RGB")
        return self._fade(out, t)
