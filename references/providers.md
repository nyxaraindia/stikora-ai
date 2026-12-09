# Providers and honest capability matrix

| Capability | Built in (no install) | Upgrades |
|---|---|---|
| Video generation | Procedural 2D stickman renderer (deterministic, consistent) | Bring your own AI clips per shot via `clip` |
| Voice | blip (retro talking sound) | edge-tts (neural, online) - espeak-ng / piper (offline) - pyttsx3 (Windows SAPI) - macOS say - custom command - your own recordings (`file`) |
| Lip-sync | Audio-driven mouth shapes | Same, works with any voice provider |
| Sound effects | 29 procedural effects + 15 ambiences | Not needed |
| Music | 10 generative moods (original, royalty free) | Add your own track by mixing `out/audio.wav` externally |
| Editing / export | ffmpeg (H.264 + AAC), subtitles, fades | - |

Works with: opencode (free models included), Claude Code, Codex, Gemini CLI, Cursor, Copilot, aider, any agent that can read a file and run a shell command. The agent needs only to write text. The model never has to produce images, audio or code.
