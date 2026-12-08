# STIKORA AI v2.0

A portable Agent Skill for directing cinematic stickman videos through compatible AI agents and the media tools they can access.

## What this package does

- Conversational creative briefing
- At least two different script options when a story is needed
- Character and wardrobe bibles for visual continuity
- Background, lighting, camera, and style planning
- Scene-by-scene storyboards and generation prompts
- Voice profiles and dialogue planning
- Scene-specific sound-effect and ambience cue sheets
- Editing, synchronization, subtitle, and quality-control workflow
- Planning for videos up to 10 minutes

## Important limitation

This is a skill package, not a standalone video-generation engine. It does not contain proprietary image/video/audio models, model weights, API keys, credits, or an MP4 renderer. Actual generation requires the host AI application to expose compatible image, video, voice/audio, and editing tools or integrations. A skill cannot make an unsupported app support those tools.

The package tells an agent how to coordinate available tools and how to produce fallback production documents when a tool is missing. It cannot guarantee character consistency, lip-sync, sound generation, export quality, render time, or cost.

## Windows installation

1. Download `stikora-ai-v2.zip`.
2. Extract it.
3. Keep the master folder at `C:\\AI-Skills\\stikora-ai`.
4. Copy the `stikora-ai` folder into the skills directory supported by your AI agent.
5. Restart or reload that agent, then ask it to use STIKORA AI.

Common locations (these vary by app/version and may require enabling skills):

- Codex: `%USERPROFILE%\\.agents\\skills\\stikora-ai`
- Claude Code: `%USERPROFILE%\\.claude\\skills\\stikora-ai`
- Gemini CLI: `%USERPROFILE%\\.gemini\\skills\\stikora-ai` or project `.agents\\skills\\stikora-ai`
- Cursor: project `.agents\\skills\\stikora-ai` or the app's configured skills location
- GitHub Copilot: project `.github\\skills\\stikora-ai`

Do not assume ChatGPT consumer chat, every mobile chatbot, or every AI app can import Agent Skills directly. Check that app's current documentation. You can still paste `SKILL.md` into a custom-instructions feature where supported, but that is not the same as installing a skill.

## Start using it

Try:
- "Use STIKORA AI. Make a 60-second funny stickman short about a student who oversleeps."
- "Create two cinematic story options for a 5-minute stickman mystery."
- "Build a character bible for three stickman characters and keep them visually consistent."
- "Prepare a 10-minute production plan with dialogue, voice profiles, and sound cues."

## Package contents

- `SKILL.md` — main agent instructions
- `references/production-workflow.md` — detailed end-to-end workflow
- `references/prompt-engineering.md` — image/video/audio prompt guidance
- `templates/storyboard-template.md` — shot planning template
- `templates/production-checklist.md` — production and QC checklist
- `integrations/provider-capability-matrix.md` — how to map the workflow to tools available in a host app
- `agents/openai.yaml` — optional interface metadata for compatible agent environments

## Version

2.0.0 — expanded production workflow and templates. Integrations remain dependent on the host agent and connected providers.
