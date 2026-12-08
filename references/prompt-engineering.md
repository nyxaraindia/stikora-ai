# Prompt engineering guide

## Image prompt structure
1. Shot purpose
2. Character ID + identity anchors
3. Pose and expression
4. Clothing and props
5. Environment and background
6. Camera framing and composition
7. Lighting, palette, atmosphere
8. Style and technical target
9. Continuity constraints
10. Negative constraints

## Video prompt structure
Describe:
- starting pose and spatial position
- one primary action
- motion path and timing
- ending pose
- camera movement
- secondary motion (hair/clothing/props) only when needed
- environment motion
- character identity anchors and reference inputs
- continuity constraints

Prefer one action per clip. Avoid asking for several unrelated actions in one generation. Specify whether the camera is locked, tracking, panning, tilting, or dollying.

## Stickman style anchors
A useful baseline is: clean expressive stick-figure character, consistent circular head, controlled line thickness, readable joints and hands, intentional pose silhouettes, polished cinematic composition, carefully designed lighting and depth. Customize these anchors to the user's chosen style; do not force a single aesthetic.

## Sound prompt structure
Specify source, action, material, environment, distance, duration, intensity, perspective, and timing. Example: "Two quick rubber-soled footsteps on a hollow wooden hallway floor, close perspective, slight room echo, synced to the second and third steps, no music."

## Voice direction
Specify language, accent (if supported), vocal presentation, age impression only when appropriate, pace, pitch range, emotion, articulation, and consistency. Do not use a real person's voice without authorization. Do not imply a provider supports a language/voice until verified.

## Negative constraints
Use concise exclusions relevant to the shot: no extra characters, no costume changes, no altered head shape, no extra limbs, no text, no logos, no flicker, no camera jump. Negative prompts are provider-dependent and may not be supported.

## Avoid
- conflicting style descriptions
- vague "make it cinematic" without camera/light detail
- several major actions in one shot
- identity references that are not attached or described
- impossible camera instructions
- long dialogue embedded in a visual-generation prompt
