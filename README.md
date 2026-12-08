<div align="center">

# STIKORA AI

### Your idea, directed into a stickman story.

**A portable AI-agent skill for planning cinematic stickman videos—from the first story idea to a production-ready storyboard.**

[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nyxaraindia/stikora-ai?style=social)](https://github.com/nyxaraindia/stikora-ai/stargazers)

[Get started](#-get-started) · [See what it does](#-what-you-can-create) · [Contribute](#-contributing)

</div>

---

## What is STIKORA AI?

STIKORA AI is a reusable **Agent Skill** that helps compatible AI agents direct the creative planning and production workflow for stickman videos. Give it a premise and it can help develop story options, define characters, plan scenes, and prepare prompts and production documents for the tools available in your agent environment.

It is designed for creators, educators, storytellers, and developers who want a clearer path from **idea → script → storyboard → production plan**.

> **What it is not:** STIKORA AI is not a standalone video generator. It does not include AI models, model weights, API keys, generation credits, or an MP4 renderer. Media generation and editing depend on the tools and providers available to your host agent.

## What you can create

- **Story concepts and scripts** — explore at least two distinct directions when you need a story.
- **Character bibles** — document character identity, proportions, colors, wardrobe, props, and continuity rules.
- **Visual direction** — plan locations, backgrounds, lighting, palettes, framing, and camera language.
- **Storyboards and shot lists** — break a script into actionable scenes with movement, dialogue, sound, and prompts.
- **Voice and sound plans** — prepare speaker profiles, dialogue, ambience, and sound-effect cue sheets.
- **Production and editing documents** — organize generation, synchronization, subtitles, assembly, and quality checks.
- **Long-form planning** — structure projects targeting up to 10 minutes; actual output duration and generation limits depend on connected tools.

STIKORA AI is designed to be tool-aware: it should be honest about what the host environment can do and provide useful production documents when a required tool is unavailable.

## How the workflow works

1. **Brief** — describe the story, audience, tone, language, platform, and target duration.
2. **Develop** — compare story concepts or work from your existing script.
3. **Define** — build character and visual references to guide continuity.
4. **Storyboard** — organize scenes and shots, including action, camera, dialogue, and sound.
5. **Produce** — use the image, video, audio, and editing tools available in your agent environment.
6. **Review** — check continuity, pacing, audio, subtitles, and the final assembly.

The skill can help plan the workflow, but it does not guarantee consistent generated characters, lip-sync, media quality, or a finished render.

## Get started

### 1. Get the skill

Clone this repository:

```bash
git clone https://github.com/nyxaraindia/stikora-ai.git
```

Or download the repository as a ZIP from GitHub and extract it.

### 2. Install it in a compatible agent

Copy the `stikora-ai` folder into the skills directory supported by your agent, then reload or restart the agent if required. Common locations include:

| Agent environment | Example skills location |
| --- | --- |
| Codex | `%USERPROFILE%\.agents\skills\stikora-ai` |
| Claude Code | `%USERPROFILE%\.claude\skills\stikora-ai` |
| Gemini CLI | `%USERPROFILE%\.gemini\skills\stikora-ai` or project `.agents\skills\stikora-ai` |
| Cursor | Project `.agents\skills\stikora-ai` or the location configured by the app |
| GitHub Copilot | Project `.github\skills\stikora-ai` |

Skill discovery and directory conventions can change between products and versions. Check your agent's current documentation to confirm the supported location and whether skills need to be enabled. Not every chatbot or mobile AI app can load Agent Skills directly.

### 3. Try a prompt

Once the skill is available, try asking your agent:

- “Use STIKORA AI to develop two concepts for a 60-second funny stickman short about a student who oversleeps.”
- “Create a character bible and storyboard for a short stickman mystery set in a library.”
- “Turn my script into a shot list with camera direction, dialogue, and sound cues.”
- “Plan a 5-minute educational stickman video and estimate the runtime.”

## What's included

```text
.
├── SKILL.md                              # Main agent instructions
├── agents/
│   └── openai.yaml                       # Optional interface metadata
├── integrations/
│   └── provider-capability-matrix.md     # Map the workflow to available tools
├── references/
│   ├── production-workflow.md            # End-to-end production guidance
│   └── prompt-engineering.md              # Prompt construction guidance
└── templates/
    ├── production-checklist.md            # Production and quality-control checklist
    └── storyboard-template.md              # Shot-planning template
```

## Requirements and limitations

- A compatible AI agent that can load or use the skill instructions.
- For actual media generation or editing, separate compatible tools or providers may be needed.
- Provider access, pricing, usage limits, supported formats, and results are controlled by those providers.
- STIKORA AI does not bundle proprietary AI models, credentials, or generation credits.
- Planning for videos up to 10 minutes is supported; it is not a promise that a provider can generate or render a video of that length in one operation.

Never put API keys, passwords, or other private credentials in prompts or project files. Review each provider's terms and privacy practices before sending it project material.

## Contributing

Contributions and thoughtful feedback are welcome. You can help by improving the instructions, templates, documentation, or compatibility guidance.

1. Open an issue describing a bug or proposed change.
2. For larger changes, discuss the approach before beginning work.
3. Submit a pull request with a clear summary and examples where useful.

Please keep documentation accurate: distinguish between what the skill can plan and what depends on external tools.

## License

STIKORA AI is released under the [MIT License](LICENSE).

## About

Built by **NYXARA INDIA** to make creative video planning more approachable and organized.

**STIKORA AI — imagine the story, plan the scenes, and bring your tools to the production.**

If this project is useful, consider [starring the repository](https://github.com/nyxaraindia/stikora-ai) and sharing it with another creator.
