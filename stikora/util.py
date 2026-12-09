"""Small shared helpers: colors, easing, math, deterministic randomness."""
from __future__ import annotations
import math, random, hashlib, json

NAMED = {
    "black": "#16161d", "white": "#f7f5ef", "ink": "#1b1b24", "paper": "#f1ead9",
    "red": "#d7263d", "crimson": "#a4133c", "pink": "#ff7aa8", "rose": "#e86a92", "magenta": "#c2188f",
    "orange": "#f28f3b", "amber": "#ffb000", "yellow": "#f4d35e", "gold": "#d4a72c",
    "green": "#2e9e5b", "lime": "#9bc53d", "mint": "#6fd3b0", "forest": "#1f5f3f", "olive": "#6b705c",
    "teal": "#1a9aa0", "cyan": "#3ec6e0", "sky": "#6ab7ff", "blue": "#2f6fed", "navy": "#1b2a5c",
    "indigo": "#4a3fb5", "purple": "#7b4fd0", "violet": "#9b6bdc", "lavender": "#b9a7ee",
    "brown": "#7a4b2a", "tan": "#c9a27a", "cream": "#efe3c8", "beige": "#d9c9a8", "maroon": "#6d1a2b",
    "gray": "#8a8d96", "grey": "#8a8d96", "silver": "#c4c7cf", "charcoal": "#3a3d46", "skin": "#f2d3b3",
}

def hex_to_rgb(c):
    if isinstance(c, (tuple, list)):
        return tuple(int(v) for v in c[:3])
    c = NAMED.get(str(c).lower(), str(c))
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        raise ValueError(f"bad color: {c!r}")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))

def rgba(c, a=255):
    r, g, b = hex_to_rgb(c)
    return (r, g, b, int(a))

def mix(c1, c2, t):
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

def shade(c, amt):
    """amt>0 lighten toward white, amt<0 darken toward black."""
    return mix(c, "#ffffff", amt) if amt >= 0 else mix(c, "#000000", -amt)

def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v

def lerp(a, b, t):
    return a + (b - a) * t

def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)

def ease(name, t):
    t = clamp(t)
    if name in (None, "linear"):
        return t
    if name == "in":
        return t * t
    if name == "out":
        return 1 - (1 - t) ** 2
    if name == "inout" or name == "smooth":
        return smooth(t)
    if name == "back":
        c = 1.70158
        return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
    return smooth(t)

def seeded(*parts):
    h = hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()
    return random.Random(int(h[:12], 16))

def stable_hash(obj):
    return hashlib.sha1(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]

def rot(x, y, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return x * c - y * s, x * s + y * c
