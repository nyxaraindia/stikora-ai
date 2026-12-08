<div align="center">

# STIKORA AI

### Universal AI-agent skill for professional stickman video production

**Turn an idea into scripts, consistent characters, cinematic storyboards, voice plans, and a production-ready workflow for stickman videos up to 10 minutes.**

[![MIT License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nyxaraindia/stikora-ai?style=social)](https://github.com/nyxaraindia/stikora-ai/stargazers)
[![Open issues](https://img.shields.io/github/issues/nyxaraindia/stikora-ai)](https://github.com/nyxaraindia/stikora-ai/issues)
[![Built by NYXARA INDIA](https://img.shields.io/badge/Built%20by-NYXARA%20INDIA-purple)](https://nyxaraindia.github.io/NYXARA-INDIA/)

[Overview](#overview) · [Proof of Output](#proof-of-output) · [Features](#features) · [Installation](#installation) · [Usage](#usage) · [Documentation](#documentation) · [Contributing](#contributing)

</div>

---

## Overview

**STIKORA AI** is a portable, model-agnostic **AI Agent Skill** for planning and directing the complete stickman video workflow.

It helps compatible AI agents move from a raw concept to organized, production-ready documents:

```text
Idea → Script → Character Bible → Visual Direction → Storyboard → Audio Plan → Production Checklist
```

Designed for creators, educators, storytellers, animators, developers, and teams, STIKORA AI can structure short-form and long-form projects while making the skills and tools available in the host agent explicit.

> [!IMPORTANT]
> STIKORA AI is an instruction and production-planning skill, not a standalone video renderer. It does not bundle AI models, API keys, generation credits, or media-editing software. Final animation, voice, sound, and assembly require compatible external tools.

---

## Proof of Output

The following visual examples demonstrate the creative direction, branding, characters, scenes, and complete production workflow represented by STIKORA AI.

### From Idea to Animation

> A complete AI-assisted stickman video production journey—from concept development to the final animated output.

<p align="center">
  <img src="Assets/Stikora%20AI_%20From%20Idea%20to%20Animation.png" alt="STIKORA AI - From Idea to Animation" width="100%">
</p>

### Animate Your Vision

> A professional visual showcase of character design, world-building, animation planning, and creative storytelling with STIKORA AI.

<p align="center">
  <img src="Assets/STIKORA%20AI_%20Animate%20Your%20Vision.png" alt="STIKORA AI - Animate Your Vision" width="100%">
</p>

---

## Features

- **Script development** — Explore multiple story directions or refine an existing screenplay.
- **Character continuity** — Create character bibles covering identity, proportions, wardrobe, props, expressions, and design rules.
- **Visual design** — Define locations, backgrounds, lighting, color palettes, composition, and camera language.
- **Storyboard creation** — Convert scripts into scene and shot lists with timing, action, dialogue, and camera notes.
- **Voice and sound planning** — Prepare speaker profiles, dialogue delivery notes, ambience, and sound-effect cues.
- **Production planning** — Organize image, animation, audio, subtitle, export, and assembly workflows.
- **Quality control** — Verify pacing, continuity, readability, synchronization, captions, and final presentation.
- **Provider awareness** — Adapt recommendations to the tools available in the host environment.
- **Long-form support** — Plan projects of up to 10 minutes, while respecting provider and editing-tool limits.

---

## How It Works

| Stage | Purpose | Typical output |
| --- | --- | --- |
| **1. Brief** | Capture the premise, audience, tone, language, format, and duration | Creative brief |
| **2. Develop** | Explore concepts or structure an existing story | Script directions and screenplay |
| **3. Define** | Establish repeatable character and visual references | Character bibles and style guide |
| **4. Storyboard** | Break the story into actionable scenes and shots | Shot list, prompts, and timing |
| **5. Produce** | Generate media with tools available in the agent environment | Images, animation, voice, and sound |
| **6. Review** | Check continuity, quality, pacing, captions, and assembly | Production-ready final video |

STIKORA AI does not guarantee character consistency, lip synchronization, media quality, or a finished render. External tool capabilities and provider limits determine the final result.

---

## Installation

### Prerequisites

- A compatible AI coding or agent environment
- The ability to load local skills or project instructions
- Optional: image, video, audio, and editing providers for actual media production

### 1. Clone the repository

```bash
git clone https://github.com/nyxaraindia/stikora-ai.git
cd stikora-ai
```

Alternatively, download the repository as a ZIP archive from GitHub and extract it locally.

### 2. Install the skill

Copy the repository folder to a skills location supported by your agent, then restart or reload the agent if required.

| Agent environment | Example location |
| --- | --- |
| Codex | `%USERPROFILE%\.agents\skills\stikora-ai` |
| Claude Code | `%USERPROFILE%\.claude\skills\stikora-ai` |
| Gemini CLI | `%USERPROFILE%\.gemini\skills\stikora-ai` or `.agents\skills\stikora-ai` |
| Cursor | Project `.agents\skills\stikora-ai` or the location configured by the app |
| GitHub Copilot | Project `.github\skills\stikora-ai` |

> [!NOTE]
> Skill discovery, enablement, and directory conventions vary by agent and version. Consult the agent's current documentation to confirm the supported location.

---

## Usage

Once STIKORA AI is available to your agent, make a request in natural language.

### Script ideas

```text
Use STIKORA AI to develop two distinct concepts for a 60-second comedy
about a student who oversleeps. Include one concise script direction for each.
```

### Character and visual continuity

```text
Create a character bible and visual style guide for a stickman mystery
set in an old library. Include proportions, wardrobe, expressions, lighting,
and continuity rules.
```

### Storyboard and shot planning

```text
Turn this script into a detailed storyboard with scene numbers, shot timing,
camera movement, action, dialogue, and sound cues:

[Paste your script here]
```

### Long-form production

```text
Plan a 5-minute educational stickman video about renewable energy.
Create the script structure, estimated runtime, shot plan, voice direction,
and production checklist.
```

---

## Project Structure

```text
.
├── Assets/
│   ├── Stikora AI_ From Idea to Animation.png
│   └── STIKORA AI_ Animate Your Vision.png
├── SKILL.md                              # Core agent instructions
├── CHANGELOG.md                          # Release history
├── CONTRIBUTING.md                       # Contribution guidelines
├── CODE_OF_CONDUCT.md                    # Community standards
├── SECURITY.md                           # Security policy
├── agents/
│   └── openai.yaml                       # Optional agent interface metadata
├── integrations/
│   └── provider-capability-matrix.md     # Provider and capability mapping
├── references/
│   ├── production-workflow.md            # End-to-end production guidance
│   └── prompt-engineering.md             # Prompt construction guidance
└── templates/
    ├── production-checklist.md            # Production and quality-control checklist
    └── storyboard-template.md             # Scene and shot planning template
```

---

## Documentation

- [`SKILL.md`](SKILL.md) — main agent skill instructions
- [`references/production-workflow.md`](references/production-workflow.md) — end-to-end workflow guidance
- [`references/prompt-engineering.md`](references/prompt-engineering.md) — prompt and brief construction
- [`integrations/provider-capability-matrix.md`](integrations/provider-capability-matrix.md) — host tool and provider capability mapping
- [`templates/storyboard-template.md`](templates/storyboard-template.md) — reusable storyboard format
- [`templates/production-checklist.md`](templates/production-checklist.md) — final production checklist
- [`CHANGELOG.md`](CHANGELOG.md) — notable changes and releases

---

## Compatibility and Limitations

- Requires a compatible agent environment capable of loading instructions or skills.
- Actual media generation requires separate tools or providers.
- Provider pricing, API access, usage limits, supported formats, and results vary.
- Project plans may target up to 10 minutes; provider support for generating or rendering the full duration in one operation is not guaranteed.
- Never place API keys, passwords, or private credentials inside prompts or project files.
- Review provider terms and privacy practices before sending scripts, characters, or proprietary material to external services.

---

## Contributing

Contributions are welcome. Help improve the instructions, templates, documentation, provider guidance, and creative workflows.

1. Read [`CONTRIBUTING.md`](CONTRIBUTING.md).
2. Open an issue to report a bug or propose a change.
3. Discuss substantial changes before implementation when appropriate.
4. Submit a pull request with a clear summary, rationale, and testing or example prompts.

Please distinguish between capabilities supported by STIKORA AI itself and behavior that depends on external agents or providers.

Before submitting, also review the [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) and [`SECURITY.md`](SECURITY.md).

---

## Security

Do not include secrets in prompts, generated assets, or committed project files.

To report a vulnerability or disclose a security concern, see [`SECURITY.md`](SECURITY.md).

---

## License

STIKORA AI is released under the [MIT License](LICENSE).

---

## About

Built by **NYXARA INDIA** to make professional stickman video planning more accessible, structured, and repeatable.

**STIKORA AI — imagine the story, plan the scenes, and bring your tools to production.**

If this project is useful, consider [starring the repository](https://github.com/nyxaraindia/stikora-ai) or sharing it with a creator or team.
