# JSON spec reference (same engine as .stk)

```json
{
  "title": "The Late Bus",
  "settings": {"quality": "standard", "style": "cinema", "language": "en", "letterbox": false, "subtitles": true, "music": "calm",
               "volumes": {"dialogue": 1.0, "music": 0.30, "ambience": 0.22, "sfx": 0.8, "duck": 0.55}},
  "characters": {
    "mira": "mira",
    "ravi": {
      "name": "Ravi", "line": "#17171f", "skin": "#f6f0e4", "scale": 1.0,
      "body": {"build": "male", "height": 1.0, "thickness": 1.0, "head": 1.0, "shoulders": 1.0, "hips": 1.0, "legs": 1.0, "arms": 1.0},
      "face": {"style": "eyes", "lashes": false, "freckles": false, "nose": false, "eye_color": "#17171f"},
      "hair": {"style": "spiky", "color": "#1b1b24"},
      "outfit": {"top": {"type": "hoodie", "color": "#8a4fd0", "trim": "#ffffff"}, "bottom": {"type": "jeans", "color": "#2b3a5a"},
                 "shoes": {"type": "sneakers", "color": "#d7263d"}, "hat": {"type": "beanie", "color": "#f28f3b"}, "eyewear": {"type": "glasses"},
                 "neck": {"type": "scarf", "color": "#f4d35e"}, "back": {"type": "backpack"}, "held": {"type": "phone", "hand": "near"},
                 "extras": ["headphones", {"type": "watch"}]},
      "wardrobe": {"gala": {"top": {"type": "suit", "color": "#23283a"}, "neck": {"type": "bowtie", "color": "#d7263d"}}},
      "voice": {"provider": "auto", "gender": "male", "pitch": -15, "rate": 1.0, "language": "en", "voice": "en-US-GuyNeural"}
    }
  },
  "voices": {"narrator": {"gender": "male", "rate": 0.95}},
  "scenes": [{
    "id": "sc1", "title": "Rainy stop",
    "environment": {"type": "street", "time": "night", "weather": "rain", "surface": "concrete", "wall": "#d9cdb4", "floor": "#8a6a4a"},
    "music": {"mood": "mystery", "volume": 0.3}, "ambience": ["city"],
    "costumes": {"ravi": "gala"},
    "shots": [{
      "id": "s1", "duration": 5, "fade_in": 0.5, "fade_out": 0.5,
      "camera": {"move": "push_in", "framing": "medium", "target": "mira", "focus": "head", "zoom": [1.0, 1.6], "shake": 0, "handheld": 0.3, "ease": "inout"},
      "cast": {
        "mira": {"x": 0.2, "facing": "right", "emotion": "worried", "depth": 1.0, "scale": 1.0, "look": "ravi", "gesture": "auto",
                 "actions": [{"at": 0, "do": "walk", "to": 0.45, "speed": 1.0}, {"at": 3, "do": "wave", "dur": 2}],
                 "emotions": [{"at": 2, "emotion": "scared"}], "wear": "gala", "outfit": {"hat": {"type": "crown"}}, "held": "umbrella"}
      },
      "dialogue": [{"speaker": "mira", "text": "Has the last bus passed?", "emotion": "worried", "pause": 0.3, "at": null, "rate": 1.0}],
      "sfx": [{"type": "thunder", "at": 1.2}, {"type": "footsteps", "at": 0, "dur": 3, "surface": "concrete", "pace": "walk"}],
      "fx": [{"type": "exclaim", "target": "mira", "at": 0.5, "dur": 1.0}, {"type": "impact", "x": 0.5, "y": 0.4, "text": "POW"}],
      "title": {"text": "Chapter 1", "sub": "The Late Bus", "at": 0.2, "dur": 2.5},
      "clip": null, "auto_sfx": true, "tail": 0.5
    }]
  }]
}
```

## Notes
- `characters.<id>` may be a preset name (`"mira"`), a custom object, or `{"use": "mira", ...overrides}`.
- Character lookup order: project `characters/<id>.json`, `~/.stikora/characters/<id>.json`, bundled presets.
- `wardrobe` + `cast.wear` / `scene.costumes` = per-scene costume changes. `cast.outfit` = one-shot partial override.
- `clip`: path to your own video (any AI video tool). It is scaled/padded to project size; the shot still gets the engine's audio, subtitles are not burned onto it.
- Colors: hex (`#d7263d`) or names (red, navy, gold, lavender, ...).
- Actions that move (`walk run sneak limp`) auto-set facing and sync steps to distance and floor surface.
- `x` values are fractions of stage width; `depth` 0.7-1.3 shrinks/enlarges and shifts the actor toward the camera.
- Voices: `provider` = auto|edge|pyttsx3|espeak|say|piper|command|blip. `file` = path to your own recorded WAV/MP3 for that line.
- Custom TTS command: `"voice": {"provider": "command", "command": "mytts --text {text} --out {out}"}`.
