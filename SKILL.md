---
name: stikora-ai
description: Turn any story idea into a finished stickman video (up to 10 minutes) with consistent custom characters (dresses, sarees, hoodies, capes, hats, props), generated backgrounds, camera moves, voices, lip-sync, sound effects, music, subtitles and MP4 export. Runs locally with Python (Pillow + numpy + ffmpeg), no paid video API, and works with any coding agent or small/free model because the agent only writes a short screenplay file and a CLI does all rendering. Use when the user asks for a stickman animation, animated explainer, story video, cartoon short, episode, or storyboard.
license: MIT
compatibility: Needs Python 3.9+ with pillow and numpy, and ffmpeg (pip install imageio-ffmpeg provides it). Optional edge-tts, espeak-ng, piper, pyttsx3 for natural voices. Works offline.
metadata:
  version: "3.0.0"
  author: NYXARA_IN
  agents: opencode, claude-code, codex, gemini-cli, cursor, copilot, any shell-capable agent
---

# STIKORA AI - stickman video studio

You (the agent) do NOT draw or animate. You write a short story file; the `stikora` CLI renders it.
Every command below is run from the skill folder (the folder that contains this SKILL.md). Call it as:

    python scripts/stikora.py <command>        # works on Windows, macOS, Linux, no PATH needed

First run in a new machine: `python scripts/stikora.py setup` (creates .venv, installs pillow, numpy, imageio-ffmpeg), then `python scripts/stikora.py doctor`. If doctor prints READY, continue.

## The 7-step workflow (follow in order, do not skip)

1. UNDERSTAND the idea. Write 4 lines in chat: goal, audience, tone, target length. If something blocks the story (who? where?) ask ONE question, otherwise assume and state your assumptions. See `references/story-craft.md`.
2. SCRIPT options. Write 2-5 short script outlines (3-6 lines each) with different angles. Let the user pick, or pick the best yourself and say why. Do not render before a script is chosen unless the user said "just make it".
3. CAST. Choose characters from presets (`mira kai vale nova devi noor bruno pixel zen sora rex stick`) or design new ones (build, hair, outfit). Run `python scripts/stikora.py catalog --json` to see every valid name. Never invent names.
4. WRITE the screenplay as `story.stk` (format below). If you are a small model, start from `python scripts/stikora.py quick "<idea>" --genre comedy -o story.stk` and edit the lines.
5. CHECK. Run in this order, fix every message before moving on:
   - `python scripts/stikora.py lint story.stk`      (prints exact fixes, e.g. "Did you mean: walk?")
   - `python scripts/stikora.py sheet story.stk -o storyboard.png`       (one frame per shot; look at it)
   - `python scripts/stikora.py characters story.stk -o characters.png`  (reference sheet + lock file)
   - `python scripts/stikora.py estimate story.stk`   (video length + render time)
6. RENDER a draft first: `python scripts/stikora.py render story.stk -o out --quality draft`. Show the user the result path. Then final: `--quality standard` (720p) or `high` (1080p).
7. DELIVER: path of the .mp4, `subtitles.srt`, `manifest.json`, and a 3-line summary. Tell the truth about voices (see "Honesty rules").

## Screenplay format (.stk) - one command per line

```
TITLE The Late Bus
QUALITY draft            # draft | lite | standard | high | ultra
STYLE cinema             # cinema | ink | neon | clean
CHARACTER mira preset=mira
CHARACTER ravi build=male hair=spiky:black top=hoodie:purple bottom=jeans:navy shoes=sneakers:red hat=beanie:orange glasses=round_glasses extras=headphones held=phone
CHARACTER anu build=female hair=long:brown dress=gown:#6a4fb0:gold shoes=heels back=none
VOICE mira female
VOICE ravi male pitch=-15

SCENE street time=night weather=rain music=mystery        # environment + options
  SHOT 5s wide camera=pan_right                             # length, framing, camera move
    mira x=0.12 does=walk to=0.45 at=0 emotion=worried      # actor line: where, what, when
    ravi x=0.85 facing=left look=mira
    mira: "Has the last bus passed?" (worried)              # dialogue (emotion)
    ravi: "An hour ago." (smug)
    sfx thunder at=1.2
    fx exclaim target=mira at=0.5
  SHOT medium camera=push_in target=mira
    mira does=talk emotion=scared
    mira: "My whole night is ruined!" (scared)
```

Rules that make renders work the first time:
- `x` is screen position 0.0 (left) to 1.0 (right). Two actors: use 0.3 and 0.7.
- `does=` takes any action from the catalog (walk run sit jump wave punch cry laugh dance think ...). Moving actions need `to=`.
- Shot length is optional: it auto-extends to fit dialogue. Give `5s` only for silent/action shots.
- Keep each dialogue line under 25 words. 1 shot = 1 idea. 8-12 shots per minute of video.
- Vary framing: start `wide`, use `medium` for dialogue, `close` for emotion peaks.
- Scene-level costume change: add JSON-style wardrobe in the character (see `references/spec-reference.md`) or use `CHARACTER` again with a new id.
- Full JSON format (more control: wardrobe, costumes per scene, external clips) is in `references/spec-reference.md`. Both formats render identically.

## What exists (all implemented locally, no API keys)

| Stage | How it works here |
|---|---|
| Idea understanding, scripts, storyboard | You (the agent) following `references/story-craft.md`; `sheet` draws the storyboard |
| Character generation + lock | Procedural rig: 9 body builds, 12 hairstyles, 15 tops, 10 bottoms, 8 dresses/sarees, hats, props. A character is a fingerprint: identical in every shot and episode (`characters.lock.json`) |
| Costumes and backgrounds | Per-scene wardrobe; 20 environments x 12 times of day x weather; parallax layers |
| Animation | 45 motions (walk cycle matched to travel distance, run, fight, sit, fall, dance...), hair/dress/cape physics, blinking, emotions, camera moves, FX |
| Voice | edge-tts / espeak-ng / piper / pyttsx3 / macOS say / custom command; automatic fallback to built-in blip voice |
| Lip-sync | Mouth shapes driven by the real audio (loudness + brightness) per frame |
| Sound | Procedural footsteps that match the floor surface, punches, doors, rain, wind, thunder, engines, ambience, 10 music moods, auto-ducking under dialogue |
| Editing + export | Parallel shot rendering, resume/caching, fades, burned subtitles, SRT/VTT, H.264 + AAC MP4, up to 10 minutes (`estimate` checks) |

## Honesty rules (always follow)

- This makes stylised 2D stickman films. It is NOT photoreal or generative-AI video. Say so if asked for realism.
- If doctor shows no TTS provider, the built-in "blip" voice is used: it is a retro talking sound, not real speech. Tell the user and suggest `pip install edge-tts` (online neural voices) or espeak-ng/piper (offline).
- Lip-sync is audio-driven mouth movement, not phoneme-exact.
- Do not claim a file exists until the CLI printed `OUTPUT: <path>`. Do not claim quality you did not look at: open the storyboard/preview PNG before saying it looks right.
- Videos longer than 10 minutes: split into episodes (`references/production-workflow.md`).

## Useful extras

- Single frame check: `preview story.stk --shot s3 --at 1.5 -o frame.png`
- Re-render one shot: `render story.stk -o out --only s3` (others stay cached)
- Frames only (no ffmpeg): `render ... --png`
- Characters library: `library save --story story.stk --id mira --user` then `CHARACTER mira preset=mira` in any episode.
- Bring your own clip (e.g. from any AI video tool) into a shot: JSON `"clip": "file.mp4"` (see spec reference).
- Troubleshooting: `references/troubleshooting.md`

## Files in this skill

`scripts/stikora.py` launcher - `stikora/` engine - `references/` docs - `templates/` starters - `examples/` demo story + mp4 - `prompts/` paste-in prompts for agents without skill support
