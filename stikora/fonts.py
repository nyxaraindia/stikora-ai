"""Font discovery that works on Windows, macOS and Linux, with a Pillow fallback."""
from __future__ import annotations
import os, glob
from PIL import ImageFont

CANDIDATES = [
    r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
]
_cache = {}

def find_font_path(custom=None):
    if custom and os.path.exists(custom):
        return custom
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")
    for g in glob.glob(os.path.join(here, "*.ttf")) + glob.glob(os.path.join(here, "*.otf")):
        return g
    for c in CANDIDATES:
        if os.path.exists(c):
            return c
    for g in glob.glob("/usr/share/fonts/**/*Bold*.ttf", recursive=True)[:1]:
        return g
    return None

def get_font(size, custom=None):
    key = (int(size), custom)
    if key in _cache:
        return _cache[key]
    path = find_font_path(custom)
    try:
        f = ImageFont.truetype(path, int(size)) if path else ImageFont.load_default(int(size))
    except Exception:
        f = ImageFont.load_default(int(size)) if hasattr(ImageFont, "load_default") else ImageFont.load_default()
    _cache[key] = f
    return f

def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines
