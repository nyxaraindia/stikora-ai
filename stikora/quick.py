"""Offline story scaffold generator (no LLM). Gives small models / quick tests a valid, filmable base to edit."""
from __future__ import annotations
import random, re
from .util import seeded

GENRES = {
    "comedy": dict(env=("park", "day"), music="comedy", beats=[
        ("{a} walks in, very confident.", "{a}", "smug", "Today is going to be perfect. I can feel it."),
        ("{b} appears with a problem.", "{b}", "worried", "Um... about {idea}. It is not going well."),
        ("{a} stops. Everything freezes.", "{a}", "surprised", "Wait. WHAT?"),
        ("{b} explains the disaster.", "{b}", "scared", "It started small. Then it got bigger. Then it got... louder."),
        ("{a} panics, then gets an idea.", "{a}", "thinking", "Okay. Okay. I have a plan. A terrible, brilliant plan."),
        ("They try the plan.", "{b}", "determined", "This will never work."),
        ("It works by accident.", "{a}", "joy", "I knew it! I never doubted it. Not once."),
        ("{b} sighs and smiles.", "{b}", "happy", "Next time, we ask for help first."),
    ]),
    "mystery": dict(env=("street", "night"), music="mystery", beats=[
        ("{a} arrives at the scene.", "{a}", "thinking", "Something about {idea} does not add up."),
        ("{b} reports the facts.", "{b}", "worried", "Nobody saw anything. Nobody heard anything."),
        ("{a} studies a clue.", "{a}", "determined", "Somebody wanted us to think that."),
        ("{b} notices a sound.", "{b}", "scared", "Did you hear that?"),
        ("A shadow moves.", "{a}", "surprised", "Stay behind me."),
        ("The truth is close.", "{a}", "smug", "It was never about the first clue. It was the last one."),
        ("{b} understands.", "{b}", "surprised", "Then the answer was in front of us all along."),
        ("Quiet ending.", "{a}", "tired", "Case closed. For tonight."),
    ]),
    "adventure": dict(env=("forest", "morning"), music="epic", beats=[
        ("{a} sets out at dawn.", "{a}", "determined", "{idea}. That is where we are going."),
        ("{b} follows, unsure.", "{b}", "worried", "Are you sure about this path?"),
        ("They cross rough ground.", "{a}", "determined", "Keep moving. The hard part is just the middle."),
        ("A obstacle blocks the way.", "{b}", "surprised", "That was not on the map."),
        ("{a} finds a way.", "{a}", "thinking", "If we climb here, we can cross there."),
        ("They succeed together.", "{b}", "joy", "We did it!"),
        ("Sunset victory.", "{a}", "happy", "{idea}. Worth every step."),
    ]),
    "scifi": dict(env=("lab", "indoor_night"), music="tense", beats=[
        ("{a} powers up the machine.", "{a}", "determined", "Initializing {idea}. Stand back."),
        ("{b} watches the readings.", "{b}", "worried", "Those numbers should not be rising."),
        ("Alarms.", "{a}", "scared", "Shut it down. Shut it down now!"),
        ("{b} races to the controls.", "{b}", "scared", "I am trying. It is not responding."),
        ("Silence. Lights return.", "{a}", "surprised", "It stopped. It actually stopped."),
        ("Wonder.", "{b}", "happy", "Do you realize what we just built?"),
    ]),
    "motivation": dict(env=("rooftop", "sunset"), music="calm", beats=[
        ("{a} looks over the city.", "{a}", "tired", "Some days {idea} feels impossible."),
        ("{b} sits beside {a}.", "{b}", "happy", "Impossible things are just unfinished things."),
        ("{a} breathes.", "{a}", "thinking", "One small step. Then another."),
        ("{a} stands up.", "{a}", "determined", "Tomorrow, I start again."),
        ("Sun sets. Hope.", "{b}", "joy", "And I will be right here."),
    ]),
}

def make(idea: str, genre="comedy", chars=("mira", "kai"), seed=0, quality="standard", language="en") -> str:
    g = GENRES.get(genre, GENRES["comedy"])
    a, b = (list(chars) + ["kai", "mira"])[:2]
    env, tod = g["env"]
    idea_s = re.sub(r"\s+", " ", idea.strip().rstrip(".")) or "the plan"
    title = idea_s[:48].title()
    out = [f"TITLE {title}", f"QUALITY {quality}", "STYLE cinema", f"LANGUAGE {language}", f"CHARACTER {a} preset={a}", f"CHARACTER {b} preset={b}", ""]
    out.append(f"SCENE {env} time={tod} music={g['music']}")
    rng = seeded("quick", idea, genre, seed)
    for i, (desc, spk, emo, line) in enumerate(g["beats"]):
        spk_ = spk.format(a=a, b=b)
        other = b if spk_ == a else a
        frame = rng.choice(["medium", "wide", "close", "medium"]) if i else "wide"
        move = rng.choice(["static", "push_in", "pan_right", "static"])
        out.append(f"  # {desc.format(a=a, b=b, idea=idea_s)}")
        out.append(f"  SHOT {frame} camera={move} target={spk_}")
        out.append(f"    {a} x=0.3 facing=right emotion={emo if spk_ == a else 'neutral'}")
        out.append(f"    {b} x=0.7 facing=left emotion={emo if spk_ == b else 'neutral'}")
        if i == 0:
            out.append(f"    {a} does=walk to=0.38 at=0")
        out.append(f'    {spk_}: "{line.format(a=a, b=b, idea=idea_s)}" ({emo})')
    return "\n".join(out) + "\n"
