# Provider capability mapping

This file is deliberately provider-neutral. A host agent should inspect its actual available tools and map them to these capabilities. Tool names, APIs, model availability, limits, pricing, and output formats change; verify them at runtime or in current provider documentation.

| Capability | Needed for | If unavailable |
|---|---|---|
| Image generation | Character sheets, backgrounds, keyframes | Produce prompts and asset briefs |
| Reference-image input | Character continuity | Repeat identity anchors; simplify shots; warn about drift |
| Video generation | Animated clips | Produce shot prompts and storyboard only |
| Text-to-speech / voice generation | Narration and dialogue | Produce voice sheet and recording script |
| Sound generation / audio library | SFX and ambience | Produce cue sheet and source guidance |
| Lip-sync | Mouth/dialogue synchronization | Use off-screen dialogue or manual edit instructions |
| Video editor / timeline | Assembly, subtitles, transitions, mix | Produce edit decision list |
| File export | MP4 or other deliverable | Deliver production package, not a fake video link |

## Runtime discovery checklist
1. List the tools the host agent is actually allowed to call.
2. Identify each tool's input schema, output type, limits, and cost.
3. Check whether reference images can be passed between calls.
4. Check clip duration and aspect-ratio limits.
5. Check audio generation, voice selection, and language support.
6. Check whether editing/export is available.
7. Tell the user which stages can be executed and which remain manual.
8. Never infer access from a provider's brand name alone.

## Integration boundary
Do not hard-code API keys, tokens, or private credentials into this skill. Do not fabricate HTTP endpoints. If a provider integration is needed, use the host application's official connector/plugin or user-configured integration and request explicit authorization before external or paid actions.
