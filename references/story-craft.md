# Story craft for agents (idea -> scripts -> storyboard)

## 1. Idea understanding (write this in chat, 4 lines)
Goal (what should the viewer feel/learn) | Audience | Tone (funny, tense, warm, educational) | Length (shots = 8-12 per minute).
Ask at most ONE blocking question. Otherwise state assumptions and continue.

## 2. Multiple scripts (2-5 outlines, 3-6 lines each)
Give each a different angle: (A) straight story, (B) comedy twist, (C) emotional, (D) educational explainer, (E) silent/visual. One line "Why this works". Let the user choose; if they say "you pick", choose the one with the clearest conflict and say why.

## 3. Structure that renders well
Hook (shot 1, <5 s) -> setup -> problem -> escalation -> turn -> resolution -> button. One idea per shot. Every dialogue line moves the story or reveals character. Under 25 words per line. Avoid long monologues; split with reaction shots.

## 4. Storyboard rules
- Alternate framing: wide (place) -> medium (talk) -> close (emotion) -> wide (action).
- Camera moves have purposes: push_in = tension, pull_out = reveal/loneliness, pan = travel, handheld/shake = chaos.
- Emotions on faces change BEFORE the line (use `(emotion)` on dialogue).
- Use silent shots (3-4 s) for beats; add `sfx` and `fx` for jokes (exclaim, question, impact, hearts).
- Environment tells the mood: night + rain + mystery music; sunset + calm; stage + night for performances; lab for sci-fi.
- Costume = personality. Give every character one silhouette feature (cape, wild hair, saree, hat, scarf).

## 5. Pacing and length
Short (30-60 s): 5-8 shots. Standard (2-3 min): 20-30 shots. Max 10 min: ~100 shots. Use `estimate` before rendering.
For series: keep a character library (`library save`), one `.stk` per episode, same `CHARACTER ... preset=` lines, recap shot at the start.

## 6. Quality checklist before rendering
[ ] lint prints LINT_OK  [ ] storyboard looks varied  [ ] each speaker is on screen in their shot  [ ] first shot has a hook  [ ] last shot has a button (joke, image, line)  [ ] estimate within expectations
