# Production workflow

## 1. Creative brief
Capture: premise, audience, genre, mood, language, duration, platform, aspect ratio, visual style, and any must-include/must-avoid details. Confirm a short brief before production.

## 2. Script development
When the user has only an idea, create two or three distinct directions:
- A: straightforward / accessible
- B: unexpected / emotional / comedic (choose what fits)
- C: optional experimental direction

For each, show title, logline, hook, conflict, turning point, ending, runtime estimate, and why it differs. Once chosen, create a complete script. Include narration, dialogue, pauses, and visual-only beats.

Approximate narration planning: use the language's natural speaking rate and leave room for acting pauses. Treat word-count calculations as estimates; actual runtime depends on delivery and action.

## 3. Character continuity bible
Use a unique stable ID such as `CHAR_01`. Store:
- silhouette and proportions
- head/body/limb geometry
- line weight and color
- face design
- clothing, accessories, props
- gait, gesture vocabulary, emotional pose language
- voice profile
- continuity invariants
- allowed changes (e.g. jacket removed only after a specified scene)

Every prompt that contains the character repeats the strongest identity anchors. If image/video reference inputs are supported, attach the approved reference asset. Track approved assets and versions.

## 4. World bible
Define location IDs, spatial layout, time of day, weather, palette, lighting direction, recurring objects, and geography. Keep screen direction consistent where possible. Record changes explicitly.

## 5. Storyboard
Plan scene > shot > beat. Keep each shot centered on one readable action. Use duration estimates and ensure the sum of shot durations aligns with target runtime. Add transitions only when they improve clarity.

## 6. Asset production
Generate reference sheets first, then backgrounds/keyframes, then animation clips. Review assets before using them downstream. If a provider only supports text prompts, compensate with repeated anchors and simpler shot design. Never promise perfect character identity across generations.

## 7. Audio
Maintain separate dialogue, music, ambience, and effects tracks where possible. Give each speaker a stable voice profile. Add cue timing and intensity. Use original, licensed, or user-owned audio.

## 8. Editing
Assembly order follows the storyboard. Add dialogue first, then sync visual beats, then effects, ambience, music, titles, and subtitles. Mix speech clearly above background audio. Check fades, cuts, pacing, and total runtime.

## 9. Review gates
Gate A: approve script.
Gate B: approve character/world references.
Gate C: approve storyboard and voice direction.
Gate D: review representative generated shots.
Gate E: review rough cut.
Gate F: approve final export.

For costly generation, do not proceed beyond a gate without user approval.

## 10. Delivery
Deliver the actual file only after a successful export. Also provide a short manifest: filename, duration, aspect ratio, resolution, frame rate, audio tracks, subtitle status, and known limitations. If no renderer is connected, deliver the project documents and exact next steps rather than pretending a video exists.
