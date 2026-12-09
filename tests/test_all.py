"""Smoke tests: every action, emotion, garment, environment, sfx, mood renders without error."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stikora import catalog, motions, audio, spec, pipeline
from stikora.character import Character
from stikora.draw import Tile
from stikora.face import emotion_state

def test_actions_emotions_wardrobe():
    c = catalog.build()
    outfits = []
    for t in c["tops"]:
        outfits.append({"top": {"type": t}, "bottom": {"type": "pants"}})
    for d in c["dresses"]:
        outfits.append({"dress": {"type": d}})
    for b in c["bottoms"]:
        outfits.append({"top": {"type": "tee"}, "bottom": {"type": b}})
    for h in c["hats"]:
        outfits.append({"hat": {"type": h}, "top": {"type": "tee"}})
    for p in c["held_props"]:
        outfits.append({"held": {"type": p}, "top": {"type": "tee"}})
    for s in c["shoes"]:
        outfits.append({"shoes": {"type": s}})
    for e in c["eyewear"]:
        outfits.append({"eyewear": {"type": e}})
    for n in c["neck"]:
        outfits.append({"neck": {"type": n}})
    for x in c["extras"]:
        outfits.append({"extras": [x]})
    outfits += [{"outer": {"type": "cape"}}, {"outer": {"type": "poncho"}}, {"back": {"type": "backpack"}}, {"back": {"type": "satchel"}}]
    for i, o in enumerate(outfits):
        for build in ("female", "male", "child"):
            ch = Character({"body": {"build": build}, "hair": {"style": c["hair"][i % len(c["hair"])]}, "outfit": o}, "t")
            tile = Tile(0, 0, 500, 500, 0.5)
            ch.draw(tile, (250, 450), 1 if i % 2 else -1, motions.sample("walk", 0.5, 1, {"phase": 0.3}), emotion_state("happy"), 300, t=0.5, vel=(120, 0))
    for a in c["actions"]:
        ch = Character({"outfit": {"dress": {"type": "gown"}}}, "t")
        for t in (0.0, 0.4, 1.1):
            tile = Tile(0, 0, 500, 500, 0.4)
            ch.draw(tile, (250, 450), 1, motions.sample(a, t, 1.2, {}), emotion_state("neutral"), 300)
    for e in c["emotions"]:
        tile = Tile(0, 0, 500, 500, 0.4)
        Character({}, "t").draw(tile, (250, 450), 1, motions.sample("idle", 0, 1, {}), dict(emotion_state(e), open=0.6), 300)

def test_audio():
    for k, f in audio.SFX.items():
        assert len(f({})) > 0
    for m in audio.MOODS:
        if m != "none":
            assert len(audio.music(m, 4)) > 0

def test_envs_render_and_lint():
    c = catalog.build()
    for env in c["environments"]:
        t = {"scenes": [{"environment": {"type": env, "time": "night", "weather": "storm"}, "shots": [{"id": "a", "duration": 1.0, "cast": {"stick": {"x": 0.5, "action": "idle"}}}]}], "characters": {"stick": "stick"}, "settings": {"quality": "draft"}}
        with tempfile.TemporaryDirectory() as d:
            pipeline.preview(t, os.path.join(d, "p.png"))
            assert os.path.exists(os.path.join(d, "p.png"))

def test_stk_parse():
    s = spec.parse_stk('SCENE street\n SHOT 2s\n  mira does=walk to=0.6\n  mira: "Hi" (happy)\n')
    n, issues = spec.normalize(s)
    assert any("mira" in i["msg"] for i in issues)   # undefined character is reported with a hint

if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
