"""Drawing surface: a supersampled RGBA tile addressed in world units."""
from __future__ import annotations
import math
from PIL import Image, ImageDraw
from .util import rgba

class Tile:
    def __init__(self, ox, oy, w, h, k):
        self.ox, self.oy, self.k = ox, oy, k
        self.W, self.Hh = w, h
        self.img = Image.new("RGBA", (max(1, int(w * k)), max(1, int(h * k))), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def P(self, p):
        return ((p[0] - self.ox) * self.k, (p[1] - self.oy) * self.k)

    # ---- primitives -------------------------------------------------
    def circle(self, c, r, fill, outline=None, ow=0.0):
        x, y = self.P(c)
        R = r * self.k
        if outline is not None and ow > 0:
            o = ow * self.k
            self.d.ellipse([x - R - o, y - R - o, x + R + o, y + R + o], fill=rgba(outline))
        self.d.ellipse([x - R, y - R, x + R, y + R], fill=rgba(fill))

    def ellipse(self, c, rx, ry, fill, angle=0.0, outline=None, ow=0.0, n=28):
        pts = []
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        for i in range(n):
            t = 2 * math.pi * i / n
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((c[0] + ex * ca - ey * sa, c[1] + ex * sa + ey * ca))
        self.poly(pts, fill, outline, ow)

    def poly(self, pts, fill, outline=None, ow=0.0):
        pp = [self.P(p) for p in pts]
        if len(pp) < 3:
            return
        if fill is not None:
            self.d.polygon(pp, fill=rgba(fill))
        if outline is not None and ow > 0:
            w = max(1, int(round(ow * self.k)))
            self.d.line(pp + [pp[0]], fill=rgba(outline), width=w, joint="curve")
            r = w / 2.0
            for (x, y) in pp:
                self.d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(outline))

    def capsule(self, p0, p1, r0, r1, fill, outline=None, ow=0.0):
        if outline is not None and ow > 0:
            self._capsule(p0, p1, r0 + ow, r1 + ow, outline)
        self._capsule(p0, p1, r0, r1, fill)

    def _capsule(self, p0, p1, r0, r1, fill):
        (x0, y0), (x1, y1) = self.P(p0), self.P(p1)
        R0, R1 = r0 * self.k, r1 * self.k
        f = rgba(fill)
        self.d.ellipse([x0 - R0, y0 - R0, x0 + R0, y0 + R0], fill=f)
        self.d.ellipse([x1 - R1, y1 - R1, x1 + R1, y1 + R1], fill=f)
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 1e-6:
            return
        nx, ny = -dy / L, dx / L
        self.d.polygon([(x0 + nx * R0, y0 + ny * R0), (x1 + nx * R1, y1 + ny * R1),
                        (x1 - nx * R1, y1 - ny * R1), (x0 - nx * R0, y0 - ny * R0)], fill=f)

    def line(self, pts, w, fill):
        """Polyline with round caps/joints, width in world units."""
        pp = [self.P(p) for p in pts]
        W = max(1, int(round(w * self.k)))
        self.d.line(pp, fill=rgba(fill), width=W, joint="curve")
        r = W / 2.0
        for (x, y) in (pp[0], pp[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(fill))

    def text(self, p, s, font, fill, anchor="mm"):
        self.d.text(self.P(p), s, font=font, fill=rgba(fill), anchor=anchor)

def bezier(p0, p1, p2, n=14):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        out.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
    return out

def bezier3(p0, p1, p2, p3, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out

def add(a, b):
    return (a[0] + b[0], a[1] + b[1])

def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])

def mul(a, s):
    return (a[0] * s, a[1] * s)

def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def norm(a):
    L = math.hypot(a[0], a[1]) or 1.0
    return (a[0] / L, a[1] / L)

def perp(a):
    return (-a[1], a[0])
