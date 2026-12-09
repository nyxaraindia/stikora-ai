# STIKORA AI v3 - stickman video studio for any AI agent

Write a story idea. Your agent (even a small free model in **opencode**) writes a short screenplay file. The built-in Python engine renders a finished stickman video: custom characters with dresses/sarees/hoodies/capes, generated backgrounds, camera moves, voices, lip-sync, sound effects, music, subtitles, MP4 up to 10 minutes.

No paid video API. Works offline (voices upgrade when you add edge-tts / espeak-ng / piper).

![characters](examples/preview_characters.png)
![environments](examples/preview_environments.png)

## Why it works with every agent
The model never draws, never writes code, never makes images. It writes plain text (`story.stk`) and runs one command. Any agent that can read files and run a shell can use it. Skill format = `SKILL.md` (agent-skills standard) + `AGENTS.md` + a paste-in prompt for agents with neither.
(`agents/openai.yaml` is only optional Codex UI metadata - opencode ignores it.)

## Install (pick one)

**A. npm (recommended)**
```bash
npx stikora-ai install --setup          # opencode + claude + ~/.agents (Codex & others), then venv + deps
npx stikora-ai install --agent opencode --project   # only this project: ./.opencode/skills/stikora-ai
npx stikora-ai list                     # see where it is installed
```
From the tarball: `npm install -g ./stikora-ai-3.0.0.tgz` then `stikora-ai install --setup`.

**B. Manual copy** - copy this whole folder (it must be named `stikora-ai`) into your agent's skills folder:

| Agent | Global folder | Project folder |
|---|---|---|
| opencode | `~/.config/opencode/skills/` | `.opencode/skills/` |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex, others reading the shared standard | `~/.agents/skills/` | `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.gemini/skills/` |
| GitHub Copilot | `~/.copilot/skills/` | `.github/skills/` |
(Windows: `%USERPROFILE%` instead of `~`. Folder locations follow each tool's docs as of this release - check your version.)
No skill support at all? Put `AGENTS.md` in your project, or paste `prompts/universal-system-prompt.md` into the agent.

**C. pip** - `pip install .` gives a `stikora` command (`stikora render story.stk`).

## Use
```bash
python scripts/stikora.py setup          # once
python scripts/stikora.py doctor         # READY?
python scripts/stikora.py quick "a robot learns to dance" --genre comedy -o story.stk
python scripts/stikora.py lint story.stk
python scripts/stikora.py sheet story.stk -o storyboard.png
python scripts/stikora.py render story.stk -o out --quality draft
```
Or just tell your agent: *"Use the stikora-ai skill: make a 1-minute funny stickman video about a girl who missed the last bus. Give me 3 script options first."*

## What is real vs what needs an add-on
| Feature | Status |
|---|---|
| Video generation | Implemented: procedural 2D renderer, 100% consistent characters. Not generative/photoreal |
| Voice | Implemented with fallback chain. Natural speech needs edge-tts (online) or espeak-ng/piper (offline); otherwise built-in retro "blip" voice |
| Lip-sync | Implemented: audio-driven mouth shapes (not phoneme-exact) |
| Sound effects, ambience, music | Implemented, procedural, royalty-free |
| Editing/export | Implemented: ffmpeg MP4, SRT/VTT, fades, caching, parallel shots |
| Longer videos / episodes | Up to 10 min per film; episodes via library + one file each |
| Test coverage in this build | Rendering, audio, lip-sync, export tested on Linux; edge-tts, espeak, piper, pyttsx3, Windows paths are written to spec but could not be run in the build sandbox |

## Folder map
`SKILL.md` `AGENTS.md` | `stikora/` engine | `scripts/` launcher | `references/` | `templates/` | `examples/` (demo story, draft mp4, characters, episode) | `prompts/` | `bin/` npm installer | `tests/`
