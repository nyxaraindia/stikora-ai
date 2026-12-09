"""Discoverable vocabulary (agents call `stikora catalog --json` instead of guessing names)."""
from . import motions, wardrobe as W, face, environments as E, audio as A, rig, render, tts
from .environments import TIMES
from .camera import FRAMING

def build():
    return {
        "actions": sorted(motions.ACTIONS),
        "movers": sorted(motions.MOVERS),
        "emotions": sorted(face.EMOTIONS),
        "builds": sorted(rig.BUILDS),
        "hair": ["none", "short", "buzz", "spiky", "wild", "long", "bob", "ponytail", "bun", "curly", "afro", "pigtails"],
        "hats": ["cap", "beanie", "tophat", "cowboy", "chef", "crown", "headband", "helmet", "bow", "witch", "headscarf"],
        "tops": [t for t in W.TOPS if t != "none"], "bottoms": [t for t in W.BOTTOMS if t != "none"],
        "dresses": [t for t in W.DRESSES if t != "none"], "outer": ["cape", "poncho"], "shoes": [t for t in W.SHOES if t != "none"],
        "neck": [t for t in W.NECK if t != "none"], "back": ["backpack", "satchel"], "extras": W.EXTRAS,
        "eyewear": ["glasses", "round_glasses", "square_glasses", "sunglasses", "goggles"],
        "held_props": [t for t in W.PROPS if t != "none"],
        "environments": E.ENV_TYPES, "times": sorted(TIMES), "weather": ["rain", "storm", "snow", "fog", "dust", "embers", "fireflies"],
        "camera_moves": ["static", "push_in", "pull_out", "pan_left", "pan_right", "track", "crane_up", "crane_down"],
        "camera_framing": sorted(FRAMING), "camera_extras": ["shake", "handheld", "target", "focus(head|body|feet)", "zoom=[a,b]"],
        "sfx": sorted(A.SFX), "ambience": ["rain", "wind", "city", "forest", "night", "room", "office", "lab", "ocean", "cave", "space", "village", "crowd", "fire", "horror"],
        "music_moods": [m for m in A.MOODS if m != "none"] + ["none"],
        "fx": ["impact", "exclaim", "question", "hearts", "sparkle", "zzz", "flash", "speed_lines", "text"],
        "styles": ["cinema", "ink", "neon", "clean"], "quality": list(render.QUALITY),
        "voice_providers": ["auto", "edge", "pyttsx3", "espeak", "say", "piper", "command", "blip"],
        "voice_genders": ["female", "male", "child", "neutral"], "voice_available": tts.available(),
        "transitions": ["cut", "fade", "fade_white"],
    }
