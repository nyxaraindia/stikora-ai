# Troubleshooting

| Symptom | Fix |
|---|---|
| `doctor` says ffmpeg missing | `pip install imageio-ffmpeg` (bundled binary) or install ffmpeg; or use `--png` for frames + audio.wav |
| Voice sounds like retro beeps | That is the built-in blip voice. `pip install edge-tts` (online, natural) or install espeak-ng / piper (offline) |
| edge-tts fails | Needs internet. Offline, it falls back automatically. List voices: `stikora voices --lang en` |
| Wrong voice for a language | Set `VOICE name female language=ml` (hi, ta, te, kn, bn, es, fr, de, ja, ko, zh, ar ...) or `voice=<ShortName>` |
| Subtitle letters show as boxes | Font lacks those glyphs. Put a Unicode .ttf in `assets/fonts/`. Complex scripts (Malayalam, Devanagari) need Pillow built with Raqm |
| Render is slow | `--quality draft|lite`, fewer actors/shots, `--workers N`, check `estimate` first |
| `lint` error unknown action | Use the suggestion printed, or `catalog --section actions` |
| Character off-screen | `x` must be 0-1; camera `target` must be in that shot's cast |
| Characters clipping props | Props attach to the near hand; `held` in `CHARACTER` or per shot |
| Windows path problems | Use quotes around paths; run `python scripts\stikora.py ...` |
| Want to reset caches | Delete `out/clips` and `out/cache` |
