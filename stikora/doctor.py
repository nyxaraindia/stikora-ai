"""Environment check with actionable fixes."""
from __future__ import annotations
import sys, os, shutil, platform
from . import tts, __version__
from .fonts import find_font_path

def check():
    r = dict(version=__version__, python=sys.version.split()[0], platform=platform.platform(), cpu_cores=os.cpu_count())
    def mod(n):
        try:
            m = __import__(n)
            return getattr(m, "__version__", "ok")
        except Exception:
            return None
    r["pillow"], r["numpy"] = mod("PIL"), mod("numpy")
    ff = tts.ffmpeg_exe()
    r["ffmpeg"] = ff
    r["font"] = find_font_path() or "Pillow default (ok)"
    r["voices"] = tts.available()
    fixes = []
    if not r["pillow"] or not r["numpy"]:
        fixes.append("pip install pillow numpy   (required)")
    if not ff:
        fixes.append("pip install imageio-ffmpeg   (or install ffmpeg) -> needed for MP4 export")
    if not (r["voices"]["edge-tts"] or r["voices"]["espeak-ng"] or r["voices"]["pyttsx3"] or r["voices"]["piper"] or r["voices"]["say(macOS)"]):
        fixes.append("optional: pip install edge-tts   (natural neural voices, needs internet) | or install espeak-ng / piper for offline speech. Without them the built-in 'blip' voice is used.")
    r["ready"] = bool(r["pillow"] and r["numpy"] and ff)
    r["fixes"] = fixes
    return r
