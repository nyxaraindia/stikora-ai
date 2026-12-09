"""stikora command line. Every command is non-interactive and prints machine-friendly last lines."""
from __future__ import annotations
import argparse, json, os, sys, shutil
from . import __version__

def _load(a):
    from . import spec
    return spec.load(a)

def main(argv=None):
    ap = argparse.ArgumentParser(prog="stikora", description="STIKORA AI - procedural stickman video studio")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd")
    def P(name, help_):
        p = sub.add_parser(name, help=help_)
        return p
    p = P("doctor", "check environment"); p.add_argument("--json", action="store_true")
    p = P("catalog", "list every valid action/emotion/outfit/environment/sfx name"); p.add_argument("--json", action="store_true"); p.add_argument("--section")
    p = P("quick", "make a starter screenplay from an idea (offline template)"); p.add_argument("idea"); p.add_argument("--genre", default="comedy"); p.add_argument("--chars", default="mira,kai"); p.add_argument("-o", "--out", default="story.stk"); p.add_argument("--quality", default="standard"); p.add_argument("--language", default="en")
    p = P("new", "scaffold a project folder"); p.add_argument("name"); p.add_argument("--genre", default="comedy")
    p = P("lint", "validate a story file and print fixes"); p.add_argument("story")
    p = P("compile", "convert .stk screenplay to JSON"); p.add_argument("story"); p.add_argument("-o", "--out")
    p = P("estimate", "estimate runtime and render time"); p.add_argument("story")
    p = P("preview", "render one still frame"); p.add_argument("story"); p.add_argument("--shot"); p.add_argument("--at", type=float); p.add_argument("--quality", default="draft"); p.add_argument("-o", "--out", default="preview.png")
    p = P("sheet", "storyboard contact sheet (one frame per shot)"); p.add_argument("story"); p.add_argument("-o", "--out", default="storyboard.png"); p.add_argument("--cols", type=int, default=3)
    p = P("characters", "character reference sheet + lock file"); p.add_argument("story"); p.add_argument("-o", "--out", default="characters.png")
    p = P("render", "render the final video"); p.add_argument("story"); p.add_argument("-o", "--out", default="out"); p.add_argument("--quality", choices=["draft", "lite", "standard", "high", "ultra"]); p.add_argument("--workers", type=int); p.add_argument("--png", action="store_true"); p.add_argument("--only", help="comma separated shot ids"); p.add_argument("--fps", type=int); p.add_argument("--style")
    p = P("voices", "list installed voice providers (and edge voices when available)"); p.add_argument("--lang", default="")
    p = P("library", "list or save characters"); p.add_argument("action", choices=["list", "save"]); p.add_argument("--story"); p.add_argument("--id"); p.add_argument("--user", action="store_true")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 0
    if a.cmd == "doctor":
        from . import doctor
        r = doctor.check()
        if a.json:
            print(json.dumps(r, indent=2))
        else:
            for k, v in r.items():
                print(f"{k:>10}: {v}")
            print("READY" if r["ready"] else "NOT READY - run the fixes above")
        return 0 if r["ready"] else 1
    if a.cmd == "catalog":
        from . import catalog
        c = catalog.build()
        if a.section:
            c = {a.section: c.get(a.section)}
        print(json.dumps(c, indent=None if a.json else 2))
        return 0
    if a.cmd == "quick":
        from . import quick
        txt = quick.make(a.idea, a.genre, [c.strip() for c in a.chars.split(",")], quality=a.quality, language=a.language)
        open(a.out, "w", encoding="utf-8").write(txt)
        print(f"OUTPUT: {a.out}")
        return 0
    if a.cmd == "new":
        from . import quick
        os.makedirs(os.path.join(a.name, "characters"), exist_ok=True)
        open(os.path.join(a.name, "story.stk"), "w", encoding="utf-8").write(quick.make("My first stickman film", a.genre))
        print(f"OUTPUT: {a.name}/story.stk  (edit it, then: stikora render {a.name}/story.stk -o {a.name}/out)")
        return 0
    if a.cmd == "voices":
        from . import tts
        print(json.dumps(tts.available(), indent=2))
        try:
            import edge_tts, asyncio
            vs = asyncio.run(edge_tts.list_voices())
            for v in vs:
                if v["Locale"].lower().startswith(a.lang.lower()):
                    print(v["ShortName"], v["Gender"], v["Locale"])
        except Exception:
            print("(edge-tts not installed or offline: voice list unavailable)")
        return 0
    if a.cmd == "library":
        from . import presets
        if a.action == "list":
            print(json.dumps(presets.list_library(), indent=2))
        else:
            from . import spec
            s, _ = spec.normalize(_load(a.story))
            print("OUTPUT:", presets.save_to_library(a.id, s["characters"][a.id.lower()], user=a.user))
        return 0
    story_path = a.story
    sp = _load(story_path)
    pdir = os.path.dirname(os.path.abspath(story_path)) if os.path.exists(story_path) else None
    from . import pipeline, spec
    if a.cmd == "compile":
        out = a.out or os.path.splitext(story_path)[0] + ".json"
        json.dump(sp, open(out, "w", encoding="utf-8"), indent=2)
        print("OUTPUT:", out)
        return 0
    if a.cmd == "lint":
        s, issues = spec.normalize(sp, pdir)
        for i in issues:
            print(f"[{i['level']}] {i['where']}: {i['msg']}")
        shots = sum(len(sc["shots"]) for sc in s["scenes"])
        print(f"{len(s['characters'])} characters, {len(s['scenes'])} scenes, {shots} shots")
        print("LINT_OK" if not any(i["level"] == "error" for i in issues) else "LINT_FAILED")
        return 0 if not any(i["level"] == "error" for i in issues) else 1
    if a.cmd == "estimate":
        print(json.dumps(pipeline.estimate(sp, pdir), indent=2))
        return 0
    if a.cmd == "preview":
        pipeline.preview(sp, a.out, a.shot, a.at, a.quality, pdir)
        print("OUTPUT:", a.out)
        return 0
    if a.cmd == "sheet":
        pipeline.sheet(sp, a.out, a.cols, pdir)
        print("OUTPUT:", a.out)
        return 0
    if a.cmd == "characters":
        o, l = pipeline.character_sheet(sp, a.out, pdir)
        print("OUTPUT:", o, l)
        return 0
    if a.cmd == "render":
        st = sp.setdefault("settings", {})
        if a.quality:
            st["quality"] = a.quality
        if a.fps:
            st["fps"] = a.fps
        if a.style:
            st["style"] = a.style
        pipeline.run(sp, a.out, pdir, workers=a.workers, png=a.png, only=set(a.only.split(",")) if a.only else None)
        return 0
    return 0

if __name__ == "__main__":
    sys.exit(main())
