# STIKORA AI - instructions for any coding agent (opencode, Codex, Cursor, Gemini CLI, Copilot, Claude Code...)

If your agent supports skills, it will read `SKILL.md`. If it only reads AGENTS.md, follow this file.

When the user wants a stickman video / animation / story video:

1. Never draw frames yourself. Write a screenplay `story.stk` and let the CLI render it.
2. First time only: `python scripts/stikora.py setup`, then `python scripts/stikora.py doctor` (must print READY).
3. Discover valid names: `python scripts/stikora.py catalog --json`.
4. Small/free model? Start with `python scripts/stikora.py quick "<idea>" --genre comedy -o story.stk` and edit it.
5. Validate: `lint` -> `sheet` -> `characters` -> `estimate`. Fix every printed message.
6. Render: `python scripts/stikora.py render story.stk -o out --quality draft`, then `--quality standard`.
7. Report only paths printed as `OUTPUT:`. Be honest: stylised 2D stickman, not photoreal; "blip" voice is not real speech.

Full instructions, screenplay format and rules: `SKILL.md`. Reference: `references/`.
