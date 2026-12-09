"""Bundled character presets + character library lookup (project, user, bundled)."""
from __future__ import annotations
import os, json, glob

PRESETS = {
    "mira": {"name": "Mira", "body": {"build": "female"}, "hair": {"style": "ponytail", "color": "#3a2418"}, "face": {"lashes": True},
             "outfit": {"dress": {"type": "sundress", "color": "#d7263d", "trim": "#ffffff"}, "shoes": {"type": "sneakers", "color": "#f4f4f4"}, "extras": ["earrings"]},
             "voice": {"gender": "female"}},
    "kai": {"name": "Kai", "body": {"build": "male"}, "hair": {"style": "spiky", "color": "#1b1b24"},
            "outfit": {"top": {"type": "hoodie", "color": "#8a4fd0"}, "bottom": {"type": "jeans", "color": "#2b3a5a"}, "shoes": {"type": "sneakers", "color": "#d7263d"}, "extras": ["headphones"]},
            "voice": {"gender": "male"}},
    "vale": {"name": "Professor Vale", "body": {"build": "elder"}, "hair": {"style": "wild", "color": "#dcdcdc"},
             "outfit": {"top": {"type": "labcoat"}, "bottom": {"type": "pants", "color": "#3a3d46"}, "eyewear": {"type": "glasses"}, "neck": {"type": "bowtie", "color": "#d7263d"}, "shoes": {"type": "dress_shoes"}},
             "voice": {"gender": "male", "pitch": 10}},
    "nova": {"name": "Nova", "body": {"build": "heroic"}, "hair": {"style": "long", "color": "#c2188f"},
             "outfit": {"top": {"type": "tee", "color": "#1a9aa0"}, "bottom": {"type": "leggings", "color": "#23283a"}, "outer": {"type": "cape", "color": "#7b1e2b"}, "shoes": {"type": "boots", "color": "#23283a"}},
             "voice": {"gender": "female", "pitch": -10}},
    "devi": {"name": "Devi", "body": {"build": "female"}, "hair": {"style": "bun", "color": "#1b1b24"}, "face": {"lashes": True},
             "outfit": {"dress": {"type": "kasavu_saree"}, "extras": ["earrings"], "shoes": {"type": "sandals", "color": "#8a5a2a"}}, "voice": {"gender": "female"}},
    "noor": {"name": "Detective Noor", "body": {"build": "slim"}, "hair": {"style": "bob", "color": "#6d1a2b"},
             "outfit": {"top": {"type": "trench", "color": "#b79a6a"}, "bottom": {"type": "pants", "color": "#23283a"}, "hat": {"type": "cowboy", "color": "#7a4b2a"}, "held": {"type": "magnifier"}},
             "voice": {"gender": "female", "pitch": -15}},
    "bruno": {"name": "Chef Bruno", "body": {"build": "stocky"}, "hair": {"style": "none"},
              "outfit": {"top": {"type": "shirt", "color": "#f4f4f4"}, "bottom": {"type": "pants", "color": "#3a3d46"}, "hat": {"type": "chef", "color": "#ffffff"}, "neck": {"type": "scarf", "color": "#d7263d"}},
              "voice": {"gender": "male", "pitch": -10}},
    "pixel": {"name": "Pixel", "body": {"build": "child"}, "hair": {"style": "pigtails", "color": "#f2a33c"},
              "outfit": {"top": {"type": "tee", "color": "#2e9e5b"}, "bottom": {"type": "shorts", "color": "#2b3a5a"}, "back": {"type": "backpack", "color": "#d7263d"}, "shoes": {"type": "sneakers", "color": "#f4d35e"}},
              "voice": {"gender": "child"}},
    "zen": {"name": "Zen", "body": {"build": "neutral"}, "hair": {"style": "none"},
            "outfit": {"dress": {"type": "robe", "color": "#d98a2b", "trim": "#8a4b12"}, "shoes": "barefoot", "extras": [{"type": "sash", "color": "#8a2b12"}]},
            "voice": {"gender": "male", "pitch": -20}},
    "sora": {"name": "Sora", "body": {"build": "slim"}, "hair": {"style": "curly", "color": "#2b1d14"}, "face": {"lashes": True, "freckles": True},
             "outfit": {"top": {"type": "sweater", "color": "#c26a4a"}, "bottom": {"type": "skirt_pleated", "color": "#2b3a5a"}, "neck": {"type": "scarf", "color": "#f4d35e"}, "eyewear": {"type": "round_glasses"}, "shoes": {"type": "boots", "color": "#5a3a22"}},
             "voice": {"gender": "female", "pitch": 5}},
    "rex": {"name": "Rex", "body": {"build": "heroic"}, "hair": {"style": "short", "color": "#3a2b1a"},
            "outfit": {"top": {"type": "suit", "color": "#23283a"}, "bottom": {"type": "pants", "color": "#23283a"}, "neck": {"type": "tie", "color": "#d7263d"}, "eyewear": {"type": "sunglasses"}, "shoes": {"type": "dress_shoes"}},
            "voice": {"gender": "male", "pitch": -25}},
    "stick": {"name": "Stick", "body": {"build": "neutral"}, "hair": {"style": "none"}, "outfit": {"shoes": "none"}, "voice": {"gender": "neutral"}},
}

def library_dirs(project_dir=None):
    dirs = []
    if project_dir:
        dirs.append(os.path.join(project_dir, "characters"))
    dirs.append(os.path.join(os.path.expanduser("~"), ".stikora", "characters"))
    dirs.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "characters"))
    return dirs

def load_named(name, project_dir=None):
    key = str(name).lower()
    for d in library_dirs(project_dir):
        p = os.path.join(d, key + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    return PRESETS.get(key)

def list_library(project_dir=None):
    out = {k: "bundled preset" for k in PRESETS}
    for d in library_dirs(project_dir):
        for p in glob.glob(os.path.join(d, "*.json")):
            out[os.path.splitext(os.path.basename(p))[0]] = d
    return out

def save_to_library(cid, spec, project_dir=None, user=False):
    d = os.path.join(os.path.expanduser("~"), ".stikora", "characters") if user or not project_dir else os.path.join(project_dir, "characters")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, cid.lower() + ".json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2)
    return p

def deep_merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out
