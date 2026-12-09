# Paste-in prompt for agents WITHOUT skill support (works for small/free models)

You can make stickman videos by writing a text file and running a command. You never draw anything.

RULES
1. Work inside the stikora-ai folder. Commands start with: python scripts/stikora.py
2. First time: `setup` then `doctor` (must say READY).
3. Make a story file `story.stk`. Easiest start: `quick "IDEA" --genre comedy -o story.stk`, then edit the text.
4. Line formats:
   CHARACTER name preset=mira            (presets: mira kai vale nova devi noor bruno pixel zen sora rex stick)
   SCENE street time=night music=tense   (street park forest room lab beach stage rooftop ...)
   SHOT 4s medium camera=push_in target=mira
   mira x=0.3 does=walk to=0.6 emotion=happy
   mira: "Hello!" (happy)
5. Check names with `catalog --json`. Fix everything `lint story.stk` prints.
6. Render: `render story.stk -o out --quality draft` then `--quality standard`.
7. Tell the user the path printed after OUTPUT:. Do not invent paths.
8. Be honest: stickman style (not realistic). The beep voice is not real speech; suggest `pip install edge-tts` for real voices.
